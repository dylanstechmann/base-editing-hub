"""Offline deterministic longevity/aging independent-organism evidence accounting.

The module inventories declared human/animal records without fitting survival,
frailty, recovery, hazard, or composite-score models. Exact decimals, conserved
allocation/risk sets, native schedules, iterative canonical JSON, and fail-closed
research-completeness gates are used. Declared provenance is never authenticated.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

from . import _empirical_core, _strict_json

SCHEMA_ID = "baseevidence-longevity-aging-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-longevity-aging-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_longevity_aging_independent_unit_evidence_accounting"

PREFIX = "longevity_aging_empirical"
D1 = f"{PREFIX}.full_survival_and_lifespan"
D2 = f"{PREFIX}.longitudinal_healthspan_and_frailty"
D3 = f"{PREFIX}.challenge_specific_resilience_and_recovery"
D4 = f"{PREFIX}.late_life_pathology_and_cause_of_death"
D5 = f"{PREFIX}.post_withdrawal_durability_with_survival_and_pathology"
EMPIRICAL_DOMAINS = (D1, D2, D3, D4, D5)
DOMAIN_CODES = {f"D{index}": domain for index, domain in enumerate(EMPIRICAL_DOMAINS, 1)}
DOMAIN_BY_CODE = dict(DOMAIN_CODES)
DOMAIN_LEDGER_KEYS = {
    D1: "full_survival_and_lifespan",
    D2: "longitudinal_healthspan_and_frailty",
    D3: "challenge_specific_resilience_and_recovery",
    D4: "late_life_pathology_and_cause_of_death",
    D5: "post_withdrawal_durability_with_survival_and_pathology",
}
CORE_DOMAINS = frozenset({D1, D2, D4})
REQUIRED_ROLES = {
    D1: frozenset({
        "all_cause_event_and_censor_record", "last_known_alive_reconciliation",
        "full_survival_risk_distribution",
    }),
    D2: frozenset({"direct_function", "disability_or_adl_iadl", "native_frailty"}),
    D3: frozenset({"challenge_specific_response_and_recovery"}),
    D4: frozenset({
        "prespecified_disease_onset", "organ_pathology", "cause_of_death",
        "joint_morbidity_and_ascertainment",
    }),
    D5: frozenset(),
}
PROXY_ROLES = frozenset({
    "clock_proxy", "expression_proxy", "body_weight_or_mass_proxy", "cytokine_proxy",
    "histology_proxy", "editing_proxy", "black_box_frailty_score_proxy",
})
MODEL_CLASSES = frozenset({"human", "animal"})
CONTROL_KINDS = frozenset({
    "untreated", "mock", "vehicle", "sham", "route", "editor_null", "vector_only",
    "positive_hazard", "young_reference",
})
NEGATIVE_CONTROL_KINDS = CONTROL_KINDS - {"positive_hazard", "young_reference"}
TERMINAL_CATEGORIES = frozenset({
    "death", "censor", "destructive_sampling", "valid_exclusion", "loss", "unknown",
})
DEATH_KINDS = frozenset({"natural", "humane_endpoint", "accidental", "unknown"})
CENSOR_KINDS = frozenset({"scheduled_sacrifice", "administrative", "unknown"})
ARTIFACT_KINDS = frozenset({
    "none", "visit", "section", "assay", "cage", "litter", "run", "site",
    "technical_replicate", "timepoint",
})
MULTI_ORGAN_KINDS = frozenset({
    "liver", "kidney", "pancreas", "gut", "lung", "skin", "brain", "hematopoietic",
})
HUMAN_COLLECTION_MODES = frozenset({
    "clinical", "registry", "clinical_tissue", "independent_death_specialty",
})
ANIMAL_COLLECTION_MODES = frozenset({"longitudinal", "terminal_necropsy", "clinical_veterinary"})

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_JSON_NODES = 1_000_000
MAX_JSON_INTEGER_DIGITS = 4000
MAX_DECIMAL_DIGITS = 4000
MAX_ARMS = 128
MAX_STRATA = 128
MAX_COMPONENTS = 4096
MAX_UNITS = 4096
MAX_DISPOSITIONS = 4096
MAX_RISK_INTERVALS = 65_536
MAX_SOURCE_AGGREGATES = 4096
MAX_CHALLENGES = 128
MAX_PATHOLOGY_RECORDS = 65_536
MAX_REQUIREMENTS = 4096
MAX_ASSAYS = 4096
MAX_QC_RECORDS = 65_536
MAX_OBSERVATIONS = 65_536
MAX_OBSERVATIONS_PER_UNIT = 4096
MAX_SCHEDULE_ASSESSMENTS = 128
MAX_FRAILTY_ITEMS = 512
MAX_REQUIRED_COMBINATIONS = 1_000_000
MAX_CANDIDATE_SCOPES = 1_000_000
MAX_GRAPH_WORK = 1_000_000
MAX_BLOCKING_REASONS = 20_000
MAX_GAPS_RETAINED = 512
MAX_NATIVE_NUMBER = Decimal("1e300")

READINESS_KEYS = frozenset({
    "biological_validation_established", "lifespan_extension_established",
    "healthspan_extension_established", "frailty_improvement_established",
    "resilience_or_recovery_established", "durable_benefit_established",
    "rejuvenation_established", "pathology_safety_established",
    "clinical_efficacy_established", "clinical_safety_established", "clinical_ready",
    "human_relevance_established", "intervention_authorized",
})
NONCLAIMS = {
    "accounting_not_survival_or_frailty_model": "The tool conserves native records and risk sets; it fits no Kaplan-Meier, hazard, frailty, recovery, or composite-score model.",
    "independent_organisms_only": "Visits, sections, assays, cages, litters, runs, sites, and technical repeats never inflate independent organism n.",
    "independence_floor_not_power": "Two independent organisms and assignment/husbandry components per required arm/stratum are a completeness floor, never statistical power.",
    "right_censoring_and_time_origin_retained": "Post-entry survival cannot become birth-to-death lifespan; death, destructive sampling, loss, exclusions, unknowns, and right censoring remain distinct.",
    "direct_function_not_proxy": "Clocks, expression, body weight/mass, cytokines, histology, and editing never substitute for direct function, disability, ADL-IADL, frailty components, or animal equivalents.",
    "acute_nadir_not_recovery": "An acute nadir, rechallenge, young reference, or positive-hazard reference cannot substitute for native final recovery or support general-resilience transfer.",
    "terminal_lesions_not_incidence_or_cause": "Terminal lesions are not incidence or cause-specific mortality; unknown/autolysis/missing tissue/selective necropsy remains unknown, not absence.",
    "withdrawal_not_single_dose_exemption": "Single administration does not exempt post-withdrawal survival, pathology, or claimed durable-benefit mirrors; ongoing exposure is distinct from administration cessation.",
    "negative_outcomes_retained": "Shorter survival, worse recovery, increased pathology, rebound, nonresponse, and loss remain measured outcomes and imply neither benefit nor safety.",
    "unknown_null_not_zero": "Unknown, null, unevaluable, conflicting, below-bound, and 0/0 records never become observed zero, absence, survival, or healthy missingness.",
    "declared_provenance_unverified": "Dataset, unit, allocation, husbandry, assay, observation, pathology, review, schedule, and QC declarations are inventoried, not authenticated.",
    "no_cross_scope_conversion_or_pooling": "No cross-species, progeroid-to-ordinary-aging, xenograft-to-normal-lifespan, animal-to-human, age conversion, or cross-domain composite offset is performed.",
    "scoped_review_only": "Complete applicable-domain research accounting permits at most eligible_for_scoped_human_review and no biological, clinical, efficacy, safety, or readiness claim.",
}
LIMITATIONS = (
    "Deterministic standard-library accounting of declared native records only; no survival, hazard, frailty, recovery, incidence, or composite model is run.",
    "All provenance, identity, allocation, housing, husbandry, assay, QC, pathology, adjudication, schedule, and source declarations remain unauthenticated.",
    "Positive and negative measured findings remain observations; research completeness is not lifespan extension, healthspan, resilience, durability, efficacy, safety, or readiness.",
    "Missing, null, unknown, conflicting, unevaluable, synthetic, derived, model, and QC-only records fail closed and never become zero or measured evidence.",
    "Two genuinely independent organisms and independent assignment/husbandry components per exact arm/stratum are only a completeness floor, never power.",
    "One report binds one species/model/intervention/native time unit/time origin; no age conversion or cross-species/model/lifespan transfer is made.",
)
QC_BY_DOMAIN = {
    D1: frozenset({"survival_identity", "risk_set_conservation", "terminal_disposition_validity"}),
    D2: frozenset({"longitudinal_identity", "frailty_item_validity", "competing_outcome_ascertainment"}),
    D3: frozenset({"challenge_dose_run_validity", "recovery_horizon_validity", "challenge_mortality_ascertainment"}),
    D4: frozenset({"organ_identity", "blinded_qualified_review", "cause_adjudication", "necropsy_coverage"}),
    D5: frozenset({"withdrawal_time_validity", "mirror_identity", "durability_outcome_validity"}),
}
BASE_QC_COMPONENTS = frozenset({
    "specificity", "sensitivity", "positive_controls", "negative_controls", "provenance_chain",
})
QUANT_QC_COMPONENTS = frozenset({"precision", "lod", "matrix", "stability"})
QC_COMPONENTS = BASE_QC_COMPONENTS | QUANT_QC_COMPONENTS | frozenset().union(*QC_BY_DOMAIN.values())


class _Issues(_empirical_core.Issues):
    def __init__(self, budget: _WorkBudget | None = None) -> None:
        super().__init__(
            budget,
            max_reasons=MAX_BLOCKING_REASONS,
            max_reason_bytes=1 << 60,
            max_reason_text_bytes=1 << 30,
        )

    def add(self, code: str, message: str) -> None:
        if message not in self._reason_set:
            if self.budget is not None:
                self.budget.charge_blocking(1)
            elif len(self.reasons) + 1 > MAX_BLOCKING_REASONS:
                raise ValueError(f"blocking reasons exceed the graph-wide budget of {MAX_BLOCKING_REASONS}")
            self._reason_set.add(message)
            self.reasons.append(message)
        if code not in self._code_set:
            self._code_set.add(code)
            self.codes.append(code)


class _Gaps(_empirical_core.Gaps):
    def __init__(self) -> None:
        super().__init__(max_retained=MAX_GAPS_RETAINED, sort_key=_canonical_json)

    def add(self, gap: dict[str, Any]) -> None:
        self.max_retained = MAX_GAPS_RETAINED
        super().add(gap)


class _WorkBudget:
    def __init__(self) -> None:
        self.required = 0
        self.candidates = 0
        self.graph = 0
        self.index = 0
        self.blocking_reasons = 0
        self.by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}
        self.candidates_by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}

    def charge_required(self, domain: str, count: int) -> None:
        if self.required + count > MAX_REQUIRED_COMBINATIONS:
            raise ValueError(f"required observation work exceeds the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS}")
        self.required += count
        self.by_domain[domain] += count

    def charge_candidates(self, domain: str, count: int) -> None:
        if self.candidates + count > MAX_CANDIDATE_SCOPES:
            raise ValueError(f"candidate scope graph exceeds the pre-probe work budget of {MAX_CANDIDATE_SCOPES}")
        self.candidates += count
        self.candidates_by_domain[domain] += count

    def charge_graph(self, count: int) -> None:
        if self.graph + count > MAX_GRAPH_WORK:
            raise ValueError(f"independence graph exceeds the pre-traversal work budget of {MAX_GRAPH_WORK}")
        self.graph += count

    def charge_index(self, count: int) -> None:
        if self.index + count > MAX_GRAPH_WORK:
            raise ValueError(f"registry indexing exceeds the pre-index work budget of {MAX_GRAPH_WORK}")
        self.index += count

    def charge_blocking(self, count: int) -> None:
        if self.blocking_reasons + count > MAX_BLOCKING_REASONS:
            raise ValueError(f"blocking reasons exceed the graph-wide budget of {MAX_BLOCKING_REASONS}")
        self.blocking_reasons += count


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    return _empirical_core.require_mapping(value, name)


def _sequence(value: Any, name: str) -> Sequence[Any]:
    return _empirical_core.require_sequence(value, name)


def _keys(value: Mapping[str, Any], *, required: set[str], name: str) -> None:
    _empirical_core.require_keys(value, required=required, name=name)


def _text(value: Any, name: str, *, maximum: int = 200) -> str:
    return _empirical_core.require_text(value, name, maximum=maximum)


def _nullable_text(value: Any, name: str, *, maximum: int = 4000) -> str | None:
    return _empirical_core.require_nullable_text(value, name, maximum=maximum)


def _boolean(value: Any, name: str) -> bool:
    return _empirical_core.require_boolean(value, name)


def _nullable_boolean(value: Any, name: str) -> bool | None:
    return _empirical_core.require_nullable_boolean(value, name)


def _decimal(value: Any, name: str, *, nullable: bool = False, nonnegative: bool = False, positive: bool = False) -> Decimal | None:
    return _empirical_core.require_decimal(
        value,
        name,
        nullable=nullable,
        nonnegative=nonnegative,
        positive=positive,
        max_digits=MAX_DECIMAL_DIGITS,
        max_number=MAX_NATIVE_NUMBER,
    )


def _exact_sum(values: Sequence[tuple[Decimal, int]]) -> tuple[int, int]:
    """Return coefficient/exponent for an exact signed sum without decimal context."""
    scaled = []
    for value, sign in values:
        if sign not in (-1, 1):
            raise ValueError("exact decimal sum coefficients must be -1 or 1")
        parts = value.as_tuple()
        coefficient = int("".join(str(digit) for digit in parts.digits)) or 0
        scaled.append(((-coefficient if parts.sign else coefficient) * sign, parts.exponent))
    exponent = min(item[1] for item in scaled)
    return sum(coefficient * (10 ** (item_exponent - exponent)) for coefficient, item_exponent in scaled), exponent


def _exact_sum_equal(left: Sequence[tuple[Decimal, int]], right: Sequence[tuple[Decimal, int]]) -> bool:
    """Compare exact signed decimal sums independently of precision and traps."""
    left_coefficient, left_exponent = _exact_sum(left)
    right_coefficient, right_exponent = _exact_sum(right)
    exponent = min(left_exponent, right_exponent)
    return (
        left_coefficient * (10 ** (left_exponent - exponent))
        == right_coefficient * (10 ** (right_exponent - exponent))
    )


def _integer(value: Any, name: str, *, positive: bool = False, nullable: bool = False) -> int | None:
    return _empirical_core.require_integer(
        value,
        name,
        nullable=nullable,
        positive=positive,
        max_number=MAX_NATIVE_NUMBER,
    )


def _ids(value: Any, name: str, *, maximum: int = 4096) -> list[str]:
    items = [_text(item, f"{name}[{index}]") for index, item in enumerate(_sequence(value, name))]
    if len(items) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    if len(set(items)) != len(items):
        raise ValueError(f"{name} must contain unique IDs")
    return sorted(items)


def _times(value: Any, name: str) -> list[Decimal]:
    raw = _sequence(value, name)
    if len(raw) > MAX_SCHEDULE_ASSESSMENTS:
        raise ValueError(f"{name} exceeds {MAX_SCHEDULE_ASSESSMENTS} entries")
    result = [_decimal(item, f"{name}[{index}]", nonnegative=True) for index, item in enumerate(raw)]
    if len(set(result)) != len(result):
        raise ValueError(f"{name} must contain unique exact times")
    return sorted(result)


def _provenance(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(item, required={"record_kind", "source_description", "source_locator"}, name=name)
    if item["record_kind"] not in ("measured", "synthetic", "derived", "model", "qc_only"):
        raise ValueError(f"{name}.record_kind must be measured, synthetic, derived, model, or qc_only")
    return {
        "record_kind": item["record_kind"],
        "source_description": _text(item["source_description"], f"{name}.source_description", maximum=4000),
        "source_locator": _text(item["source_locator"], f"{name}.source_locator", maximum=4000),
    }


def _direct_flags(item: Mapping[str, Any], name: str) -> dict[str, bool]:
    return {
        "direct_empirical": _boolean(item["direct_empirical"], f"{name}.direct_empirical"),
        "direct_measurement": _boolean(item["direct_measurement"], f"{name}.direct_measurement"),
    }


def _status(value: Any, name: str) -> str:
    if value not in ("not_assessed", "insufficient", "sufficient_for_research_evidence"):
        raise ValueError(f"{name} must be not_assessed, insufficient, or sufficient_for_research_evidence")
    return value


def _design(value: Any, name: str) -> dict[str, str]:
    item = _mapping(value, name)
    _keys(item, required={"mode", "description"}, name=name)
    if item["mode"] not in ("parallel_independent", "paired_within_unit"):
        raise ValueError(f"{name}.mode must be parallel_independent or paired_within_unit")
    return {"mode": item["mode"], "description": _text(item["description"], f"{name}.description", maximum=4000)}


def _registry(value: Any, name: str, id_field: str, maximum: int) -> list[Mapping[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    items = [_mapping(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    ids = [_text(item.get(id_field), f"{name}[{index}].{id_field}") for index, item in enumerate(items)]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{name} contains duplicate {id_field} values")
    return items


def load_longevity_aging_empirical_input(path: str | Path) -> dict[str, Any]:
    """Load bounded strict regular-file UTF-8 JSON with exact decimals/integers."""
    raw = _strict_json.read_regular_bounded(path, MAX_INPUT_BYTES, "longevity/aging empirical input")
    document = _strict_json.parse_bounded_json(
        raw,
        "longevity/aging empirical input",
        max_nesting=MAX_JSON_NESTING,
        max_nodes=MAX_JSON_NODES,
        max_int_digits=MAX_JSON_INTEGER_DIGITS,
        max_decimal_digits=MAX_DECIMAL_DIGITS,
        max_native_number=MAX_NATIVE_NUMBER,
        parse_mode="decimal",
        count_leaf_depth=True,
    )
    if not isinstance(document, dict):
        raise ValueError("longevity/aging empirical input must be a JSON object")
    return document


def _canonical_number(value: int | float | Decimal) -> str:
    return _strict_json.canonical_number(value)


class _CanonicalWriter(_strict_json.CanonicalWriter):
    """Counting canonical sink; overflow retains at most the configured ceiling."""

    def __init__(self, limit: int | None = None) -> None:
        super().__init__(limit, ensure_ascii=False, indent=None, label="longevity/aging empirical report")


def _emit_canonical(value: Any, writer: _CanonicalWriter) -> None:
    """Iterator-frame canonical streaming with bounded depth and pending work."""
    _strict_json.emit_canonical(value, writer, max_nesting=MAX_JSON_NESTING)


def _canonical_json(value: Any) -> bytes:
    return _strict_json.encode_canonical_json(
        value,
        ensure_ascii=False,
        indent=None,
        max_nesting=MAX_JSON_NESTING,
        label="longevity/aging empirical report",
    )


def _json_exact_equal(left: Any, right: Any) -> bool:
    return _strict_json.json_exact_equal(left, right, max_nesting=MAX_JSON_NESTING)


def _normalize_applicability(value: Any) -> dict[str, Any]:
    raw = _mapping(value, "research_scope.domain_applicability")
    _keys(raw, required=set(DOMAIN_CODES), name="research_scope.domain_applicability")
    result = {}
    for code, domain in DOMAIN_CODES.items():
        name = f"research_scope.domain_applicability.{code}"
        item = _mapping(raw[code], name)
        fields = {"applicable", "rationale", "arm_ids", "stratum_ids", "challenge_ids", "durable_domain_codes"}
        _keys(item, required=fields, name=name)
        applicable = _boolean(item["applicable"], f"{name}.applicable")
        durable = _ids(item["durable_domain_codes"], f"{name}.durable_domain_codes", maximum=4)
        if any(member not in DOMAIN_CODES or member == "D5" for member in durable):
            raise ValueError(f"{name}.durable_domain_codes may contain only D1 through D4")
        normalized = {
            "applicable": applicable,
            "rationale": _text(item["rationale"], f"{name}.rationale", maximum=4000),
            "arm_ids": _ids(item["arm_ids"], f"{name}.arm_ids", maximum=MAX_ARMS),
            "stratum_ids": _ids(item["stratum_ids"], f"{name}.stratum_ids", maximum=MAX_STRATA),
            "challenge_ids": _ids(item["challenge_ids"], f"{name}.challenge_ids", maximum=MAX_CHALLENGES),
            "durable_domain_codes": durable,
        }
        if not applicable and any(normalized[field] for field in ("arm_ids", "stratum_ids", "challenge_ids", "durable_domain_codes")):
            raise ValueError(f"{name} not-applicable scope requires empty arm/stratum/challenge/durable lists")
        if code not in ("D3", "D5") and normalized["challenge_ids"]:
            raise ValueError(f"{name} only D3 and D5 durable-challenge mirrors may declare challenge scopes")
        if code == "D5" and bool(normalized["challenge_ids"]) != ("D3" in durable):
            raise ValueError(f"{name} D5 challenge mirrors and declared durable D3 scope must be both present or both absent")
        if code != "D5" and durable:
            raise ValueError(f"{name} only D5 may declare durable benefit domains")
        if code == "D5" and applicable and not {"D1", "D4"}.issubset(durable):
            raise ValueError("D5 applicability requires mandatory D1 survival and D4 pathology mirrors")
        if code == "D3" and applicable and not normalized["challenge_ids"]:
            raise ValueError("D3 applicability requires at least one exact named challenge")
        result[code] = normalized
    return result


def _normalize_disposition(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    fields = {
        "unit_id", "terminal_category", "death_kind", "censor_kind", "event_age", "event_time",
        "last_known_alive_age", "last_known_alive_time", "terminal_prescheduled", "reason",
        "provenance", "description",
    }
    _keys(item, required=fields, name=name)
    category = item["terminal_category"]
    if category not in TERMINAL_CATEGORIES:
        raise ValueError(f"{name}.terminal_category is unsupported")
    death_kind = _nullable_text(item["death_kind"], f"{name}.death_kind", maximum=100)
    censor_kind = _nullable_text(item["censor_kind"], f"{name}.censor_kind", maximum=100)
    if death_kind is not None and death_kind not in DEATH_KINDS:
        raise ValueError(f"{name}.death_kind is unsupported")
    if censor_kind is not None and censor_kind not in CENSOR_KINDS and censor_kind != "loss":
        raise ValueError(f"{name}.censor_kind is unsupported")
    expected_death = category == "death"
    if (death_kind is not None) != expected_death or (censor_kind is not None) != (category in {"censor", "loss"}):
        raise ValueError(f"{name} death/censor kinds must exactly match the authoritative terminal category")
    if category == "loss" and censor_kind != "loss" or category == "censor" and censor_kind == "loss":
        raise ValueError(f"{name} loss and other censoring cannot be relabeled")
    if category == "destructive_sampling" and (death_kind is not None or censor_kind is not None):
        raise ValueError(f"{name} destructive sampling is neither death nor ordinary censoring")
    normalized = {
        "unit_id": _text(item["unit_id"], f"{name}.unit_id"),
        "terminal_category": category, "death_kind": death_kind, "censor_kind": censor_kind,
        "event_age": _decimal(item["event_age"], f"{name}.event_age", nullable=True, nonnegative=True),
        "event_time": _decimal(item["event_time"], f"{name}.event_time", nullable=True, nonnegative=True),
        "last_known_alive_age": _decimal(item["last_known_alive_age"], f"{name}.last_known_alive_age", nullable=True, nonnegative=True),
        "last_known_alive_time": _decimal(item["last_known_alive_time"], f"{name}.last_known_alive_time", nullable=True, nonnegative=True),
        "terminal_prescheduled": _nullable_boolean(item["terminal_prescheduled"], f"{name}.terminal_prescheduled"),
        "reason": _nullable_text(item["reason"], f"{name}.reason"),
        "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        "description": _text(item["description"], f"{name}.description", maximum=4000),
    }
    if category != "unknown":
        if normalized["event_time"] is None or normalized["event_age"] is None:
            raise ValueError(f"{name} nonunknown disposition requires exact event age/time")
        if normalized["last_known_alive_time"] != normalized["event_time"] or normalized["last_known_alive_age"] != normalized["event_age"]:
            raise ValueError(f"{name} last-known-alive reconciliation must exactly match its terminal event/censor")
    if category == "valid_exclusion" and not normalized["reason"]:
        raise ValueError(f"{name} valid exclusion requires a native reason")
    if category in {"loss", "unknown"} and not normalized["reason"]:
        raise ValueError(f"{name} loss/unknown requires an explicit reason")
    if category in {"censor", "destructive_sampling"} and censor_kind == "scheduled_sacrifice" or category == "destructive_sampling":
        if normalized["terminal_prescheduled"] is not True:
            raise ValueError(f"{name} scheduled sacrifice/destructive sampling must be explicitly prescheduled")
    return normalized


def _normalize_base_registries(document: Mapping[str, Any]) -> dict[str, Any]:
    species_id = document["species_id"]
    taxonomic_class = document["taxonomic_class"]
    model_class = document["model_class"]
    time_origin = document["time_origin"]
    strata = []
    for index, item in enumerate(_registry(document["strata"], "strata", "stratum_id", MAX_STRATA)):
        name = f"strata[{index}]"
        fields = {
            "stratum_id", "species_id", "taxonomic_class", "site_id", "sex", "strain_or_model_id",
            "disease_or_progeroid_class", "start_age", "time_origin", "provenance", "description",
        }
        _keys(item, required=fields, name=name)
        if item["species_id"] != species_id or item["taxonomic_class"] != taxonomic_class or item["time_origin"] != time_origin:
            raise ValueError(f"{name} cannot pool or convert species, taxonomic class, or time origin")
        strata.append({
            "stratum_id": item["stratum_id"], "species_id": species_id, "taxonomic_class": taxonomic_class,
            "site_id": _text(item["site_id"], f"{name}.site_id"),
            "sex": _text(item["sex"], f"{name}.sex"),
            "strain_or_model_id": _text(item["strain_or_model_id"], f"{name}.strain_or_model_id"),
            "disease_or_progeroid_class": _text(item["disease_or_progeroid_class"], f"{name}.disease_or_progeroid_class"),
            "start_age": _decimal(item["start_age"], f"{name}.start_age", nonnegative=True),
            "time_origin": time_origin, "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    strata.sort(key=lambda item: item["stratum_id"])
    stratum_map = {item["stratum_id"]: item for item in strata}

    units = []
    for index, item in enumerate(_registry(document["independent_units"], "independent_units", "unit_id", MAX_UNITS)):
        name = f"independent_units[{index}]"
        fields = {
            "unit_id", "stratum_id", "arm_id", "assignment_component_id", "cage_id", "litter_id",
            "husbandry_id", "site_id", "challenge_id", "challenge_condition", "challenge_run_id",
            "entry_age", "entry_time", "enrolled", "allocated", "provenance", "description",
        }
        _keys(item, required=fields, name=name)
        if item["stratum_id"] not in stratum_map:
            raise ValueError(f"{name} references an undeclared stratum")
        stratum = stratum_map[item["stratum_id"]]
        if item["site_id"] != stratum["site_id"] or item["entry_age"] != stratum["start_age"]:
            raise ValueError(f"{name} site/start-age contradicts its exact native stratum")
        challenge_condition = item["challenge_condition"]
        if challenge_condition not in ("sham", "challenge", "not_applicable"):
            raise ValueError(f"{name}.challenge_condition is unsupported")
        cage_id = _nullable_text(item["cage_id"], f"{name}.cage_id")
        litter_id = _nullable_text(item["litter_id"], f"{name}.litter_id")
        husbandry_id = _nullable_text(item["husbandry_id"], f"{name}.husbandry_id")
        challenge_run_id = _nullable_text(item["challenge_run_id"], f"{name}.challenge_run_id")
        if model_class == "human" and any(value is not None for value in (cage_id, litter_id, husbandry_id, challenge_run_id)):
            raise ValueError(f"{name} human records cannot acquire fabricated animal cage/litter/husbandry/run metadata")
        if model_class == "animal" and any(value is None for value in (cage_id, litter_id, husbandry_id)):
            raise ValueError(f"{name} animal cage/litter/husbandry identities are mandatory and remain confounding dimensions")
        challenge_id = _nullable_text(item["challenge_id"], f"{name}.challenge_id")
        if (challenge_condition == "not_applicable") != (challenge_id is None):
            raise ValueError(f"{name} challenge identity and not_applicable condition must agree")
        units.append({
            "unit_id": item["unit_id"], "stratum_id": item["stratum_id"],
            "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
            "assignment_component_id": _text(item["assignment_component_id"], f"{name}.assignment_component_id"),
            "cage_id": cage_id, "litter_id": litter_id, "husbandry_id": husbandry_id,
            "site_id": item["site_id"], "challenge_id": challenge_id,
            "challenge_condition": challenge_condition, "challenge_run_id": challenge_run_id,
            "entry_age": _decimal(item["entry_age"], f"{name}.entry_age", nonnegative=True),
            "entry_time": _decimal(item["entry_time"], f"{name}.entry_time", nonnegative=True),
            "enrolled": _boolean(item["enrolled"], f"{name}.enrolled"),
            "allocated": _boolean(item["allocated"], f"{name}.allocated"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    units.sort(key=lambda item: item["unit_id"])
    unit_map = {item["unit_id"]: item for item in units}

    components = []
    for index, item in enumerate(_registry(document["assignment_components"], "assignment_components", "component_id", MAX_COMPONENTS)):
        name = f"assignment_components[{index}]"
        fields = {"component_id", "arm_id", "stratum_id", "component_kind", "provenance", "description"}
        _keys(item, required=fields, name=name)
        if item["stratum_id"] not in stratum_map:
            raise ValueError(f"{name} references an undeclared stratum")
        components.append({
            "component_id": item["component_id"], "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
            "stratum_id": item["stratum_id"], "component_kind": _text(item["component_kind"], f"{name}.component_kind"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    components.sort(key=lambda item: item["component_id"])
    component_map = {item["component_id"]: item for item in components}

    arms = []
    allocated_owner: dict[str, str] = {}
    enrolled_owner: dict[str, str] = {}
    for index, item in enumerate(_registry(document["arms"], "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        fields = {
            "arm_id", "role", "control_kind", "formulation_id", "enrolled_unit_ids", "allocated_unit_ids",
            "provenance", "description",
        }
        _keys(item, required=fields, name=name)
        if item["role"] not in ("treated", "comparator"):
            raise ValueError(f"{name}.role must be treated or comparator")
        control_kind = _nullable_text(item["control_kind"], f"{name}.control_kind")
        if item["role"] == "treated" and control_kind is not None:
            raise ValueError(f"{name}.control_kind must be null for treated arms")
        if item["role"] == "comparator" and control_kind not in CONTROL_KINDS:
            raise ValueError(f"{name}.control_kind is unsupported")
        enrolled = _ids(item["enrolled_unit_ids"], f"{name}.enrolled_unit_ids", maximum=MAX_UNITS)
        allocated = _ids(item["allocated_unit_ids"], f"{name}.allocated_unit_ids", maximum=MAX_UNITS)
        if not set(allocated).issubset(enrolled) or any(unit_id not in unit_map for unit_id in enrolled):
            raise ValueError(f"{name} enrolled/allocated IDs must be declared and allocation must be a subset of enrollment")
        for unit_id in enrolled:
            unit = unit_map[unit_id]
            if unit_id in enrolled_owner:
                raise ValueError(f"independent unit {unit_id} is enrolled in multiple arms; paired designs cannot double-count it")
            if unit["arm_id"] != item["arm_id"] or not unit["enrolled"]:
                raise ValueError(f"{name} enrollment contradicts the unit registry")
            enrolled_owner[unit_id] = item["arm_id"]
        for unit_id in allocated:
            unit = unit_map[unit_id]
            if not unit["allocated"]:
                raise ValueError(f"{name} allocation contradicts the unit registry")
            if unit_id in allocated_owner:
                raise ValueError(f"independent unit {unit_id} is allocated to multiple arms; paired designs cannot double-count it")
            allocated_owner[unit_id] = item["arm_id"]
        arms.append({
            "arm_id": item["arm_id"], "role": item["role"], "control_kind": control_kind,
            "formulation_id": _text(item["formulation_id"], f"{name}.formulation_id"),
            "enrolled_unit_ids": enrolled, "allocated_unit_ids": allocated,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    arms.sort(key=lambda item: item["arm_id"])
    arm_map = {item["arm_id"]: item for item in arms}
    globally_allocated = {item["unit_id"] for item in units if item["allocated"]}
    if set(allocated_owner) != globally_allocated:
        raise ValueError("global allocated-unit ownership must exactly equal every unit registry entry with allocated=true")
    for arm in arms:
        exact_allocated = {
            item["unit_id"] for item in units if item["arm_id"] == arm["arm_id"] and item["allocated"]
        }
        if set(arm["allocated_unit_ids"]) != exact_allocated:
            raise ValueError(f"arm {arm['arm_id']} allocated_unit_ids must exactly equal its unit-registry allocated=true members; omissions and cross-arm assignments are invalid")
    if set(enrolled_owner) != set(unit_map) or any(not item["enrolled"] for item in units):
        raise ValueError("every declared organism must have exactly one structured enrolled arm")
    for unit in units:
        component = component_map.get(unit["assignment_component_id"])
        arm = arm_map.get(unit["arm_id"])
        if component is None or arm is None or component["arm_id"] != unit["arm_id"] or component["stratum_id"] != unit["stratum_id"]:
            raise ValueError(f"unit {unit['unit_id']} has an orphan or cross-scope arm/assignment component")

    dispositions = []
    for index, item in enumerate(_registry(document["terminal_dispositions"], "terminal_dispositions", "unit_id", MAX_DISPOSITIONS)):
        name = f"terminal_dispositions[{index}]"
        if item["unit_id"] not in unit_map:
            raise ValueError(f"{name} references an undeclared organism")
        dispositions.append(_normalize_disposition(item, name))
    dispositions.sort(key=lambda item: item["unit_id"])
    if {item["unit_id"] for item in dispositions} != set(unit_map):
        raise ValueError("exactly one authoritative terminal disposition is required for every declared organism")

    risk_intervals = []
    for index, item in enumerate(_registry(document["risk_intervals"], "risk_intervals", "interval_id", MAX_RISK_INTERVALS)):
        name = f"risk_intervals[{index}]"
        fields = {
            "interval_id", "domain", "mirrors_interval_id", "arm_id", "stratum_id", "interval_index", "start_time", "end_time",
            "prior_risk_unit_ids", "new_entrant_unit_ids", "death_unit_ids", "censor_unit_ids",
            "destructive_sampling_unit_ids", "valid_exclusion_unit_ids", "loss_unit_ids", "unknown_unit_ids",
            "next_risk_unit_ids", "provenance", "description",
        }
        _keys(item, required=fields, name=name)
        if item["arm_id"] not in arm_map or item["stratum_id"] not in stratum_map:
            raise ValueError(f"{name} references an undeclared arm or stratum")
        normalized = {
            "interval_id": item["interval_id"], "domain": _text(item["domain"], f"{name}.domain"),
            "mirrors_interval_id": _nullable_text(item["mirrors_interval_id"], f"{name}.mirrors_interval_id"),
            "arm_id": item["arm_id"], "stratum_id": item["stratum_id"],
            "interval_index": _integer(item["interval_index"], f"{name}.interval_index"),
            "start_time": _decimal(item["start_time"], f"{name}.start_time", nonnegative=True),
            "end_time": _decimal(item["end_time"], f"{name}.end_time", positive=True),
        }
        for field in (
            "prior_risk_unit_ids", "new_entrant_unit_ids", "death_unit_ids", "censor_unit_ids",
            "destructive_sampling_unit_ids", "valid_exclusion_unit_ids", "loss_unit_ids", "unknown_unit_ids",
            "next_risk_unit_ids",
        ):
            normalized[field] = _ids(item[field], f"{name}.{field}", maximum=MAX_UNITS)
            if any(unit_id not in unit_map for unit_id in normalized[field]):
                raise ValueError(f"{name}.{field} contains an orphan organism ID")
        if normalized["end_time"] <= normalized["start_time"]:
            raise ValueError(f"{name} requires end_time greater than start_time")
        if normalized["domain"] not in (D1, D5) or (normalized["domain"] == D5) != (normalized["mirrors_interval_id"] is not None):
            raise ValueError(f"{name} risk intervals must be primary D1 or exactly mirrored D5 records")
        normalized["provenance"] = _provenance(item["provenance"], f"{name}.provenance")
        normalized["description"] = _text(item["description"], f"{name}.description", maximum=4000)
        risk_intervals.append(normalized)
    risk_intervals.sort(key=lambda item: (item["arm_id"], item["stratum_id"], item["interval_index"], item["interval_id"]))

    source_aggregates = []
    for index, item in enumerate(_registry(document["source_aggregates"], "source_aggregates", "aggregate_id", MAX_SOURCE_AGGREGATES)):
        name = f"source_aggregates[{index}]"
        fields = {"aggregate_id", "arm_id", "stratum_id", "kind", "native_value", "native_unit", "provenance", "description"}
        _keys(item, required=fields, name=name)
        if item["arm_id"] not in arm_map or item["stratum_id"] not in stratum_map:
            raise ValueError(f"{name} references an undeclared arm or stratum")
        source_aggregates.append({
            "aggregate_id": item["aggregate_id"], "arm_id": item["arm_id"], "stratum_id": item["stratum_id"],
            "kind": _text(item["kind"], f"{name}.kind"),
            "native_value": _decimal(item["native_value"], f"{name}.native_value", nullable=True, nonnegative=True),
            "native_unit": _nullable_text(item["native_unit"], f"{name}.native_unit", maximum=100),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    source_aggregates.sort(key=lambda item: item["aggregate_id"])

    challenges = []
    for index, item in enumerate(_registry(document["challenges"], "challenges", "challenge_id", MAX_CHALLENGES)):
        name = f"challenges[{index}]"
        fields = {
            "challenge_id", "stratum_id", "design_class", "dose", "intensity", "route", "duration", "run_ids",
            "treated_sham_arm_id", "treated_challenge_arm_id", "comparator_sham_arm_id", "comparator_challenge_arm_id",
            "baseline_time", "acute_time", "recovery_times", "final_recovery_horizon", "provenance", "description",
        }
        _keys(item, required=fields, name=name)
        if item["stratum_id"] not in stratum_map or item["design_class"] not in ("experimental", "observational"):
            raise ValueError(f"{name} has an undeclared stratum or unsupported design class")
        recovery_times = _times(item["recovery_times"], f"{name}.recovery_times")
        final_horizon = _decimal(item["final_recovery_horizon"], f"{name}.final_recovery_horizon", positive=True)
        cell_ids = {}
        for field in ("treated_sham_arm_id", "treated_challenge_arm_id", "comparator_sham_arm_id", "comparator_challenge_arm_id"):
            cell_ids[field] = _nullable_text(item[field], f"{name}.{field}")
            if cell_ids[field] is not None and cell_ids[field] not in arm_map:
                raise ValueError(f"{name}.{field} references an undeclared factorial arm")
        challenges.append({
            "challenge_id": item["challenge_id"], "stratum_id": item["stratum_id"], "design_class": item["design_class"],
            "dose": _text(item["dose"], f"{name}.dose", maximum=1000),
            "intensity": _text(item["intensity"], f"{name}.intensity", maximum=1000),
            "route": _text(item["route"], f"{name}.route", maximum=1000),
            "duration": _decimal(item["duration"], f"{name}.duration", positive=True),
            "run_ids": _ids(item["run_ids"], f"{name}.run_ids", maximum=MAX_COMPONENTS), **cell_ids,
            "baseline_time": _decimal(item["baseline_time"], f"{name}.baseline_time", nonnegative=True),
            "acute_time": _decimal(item["acute_time"], f"{name}.acute_time", positive=True),
            "recovery_times": recovery_times, "final_recovery_horizon": final_horizon,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    challenges.sort(key=lambda item: item["challenge_id"])
    return {
        "strata": strata, "arms": arms, "assignment_components": components, "independent_units": units,
        "terminal_dispositions": dispositions, "risk_intervals": risk_intervals,
        "source_aggregates": source_aggregates, "challenges": challenges,
    }


def _schedule(value: Any, name: str) -> list[dict[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > MAX_SCHEDULE_ASSESSMENTS:
        raise ValueError(f"{name} exceeds {MAX_SCHEDULE_ASSESSMENTS} entries")
    result = []
    seen = set()
    for index, entry in enumerate(raw):
        item_name = f"{name}[{index}]"
        item = _mapping(entry, item_name)
        _keys(item, required={"time", "phase"}, name=item_name)
        time = _decimal(item["time"], f"{item_name}.time", nonnegative=True)
        phase = _text(item["phase"], f"{item_name}.phase")
        if phase not in ("survival_record", "baseline", "longitudinal", "acute", "recovery", "post_withdrawal", "pathology_record"):
            raise ValueError(f"{item_name}.phase is unsupported")
        if (time, phase) in seen or time in {entry["time"] for entry in result}:
            raise ValueError(f"{name} contains a duplicate exact assessment time")
        seen.add((time, phase))
        result.append({"time": time, "phase": phase})
    return sorted(result, key=lambda item: (item["time"], item["phase"]))


def _normalize_pathology_protocol(value: Any) -> dict[str, Any]:
    item = _mapping(value, "pathology_protocol")
    fields = {
        "prespecified_disease_ids", "target_organ_kinds", "late_life_window_start", "late_life_window_end",
        "multi_organ_safety_scope", "provenance", "rationale",
    }
    _keys(item, required=fields, name="pathology_protocol")
    organs = _ids(item["target_organ_kinds"], "pathology_protocol.target_organ_kinds", maximum=128)
    multi = _boolean(item["multi_organ_safety_scope"], "pathology_protocol.multi_organ_safety_scope")
    if multi and not MULTI_ORGAN_KINDS.issubset(organs):
        raise ValueError("multi-organ safety scope requires liver/kidney/pancreas/gut/lung/skin/brain/hematopoietic targets")
    window_start = _decimal(item["late_life_window_start"], "pathology_protocol.late_life_window_start", nonnegative=True)
    window_end = _decimal(item["late_life_window_end"], "pathology_protocol.late_life_window_end", nonnegative=True)
    if window_start > window_end:
        raise ValueError("pathology_protocol late-life window start cannot exceed its end")
    return {
        "prespecified_disease_ids": _ids(item["prespecified_disease_ids"], "pathology_protocol.prespecified_disease_ids", maximum=128),
        "target_organ_kinds": organs,
        "late_life_window_start": window_start,
        "late_life_window_end": window_end,
        "multi_organ_safety_scope": multi,
        "provenance": _provenance(item["provenance"], "pathology_protocol.provenance"),
        "rationale": _text(item["rationale"], "pathology_protocol.rationale", maximum=4000),
    }


def _normalize_withdrawal(value: Any, maximum_primary_followup: Decimal) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "withdrawal_design")
    fields = {
        "actual_final_administration_time", "cessation_time", "ongoing_exposure_expression",
        "maximum_primary_followup_boundary", "post_withdrawal_times", "final_horizon", "single_dose",
        "control_scope_ids", "provenance", "rationale",
    }
    _keys(item, required=fields, name="withdrawal_design")
    if item["ongoing_exposure_expression"] not in ("ongoing", "washed_out", "unknown", "not_applicable"):
        raise ValueError("withdrawal_design.ongoing_exposure_expression is unsupported")
    boundary = _decimal(item["maximum_primary_followup_boundary"], "withdrawal_design.maximum_primary_followup_boundary", nonnegative=True)
    if boundary != maximum_primary_followup:
        raise ValueError("withdrawal maximum primary follow-up boundary must exactly match the report")
    return {
        "actual_final_administration_time": _decimal(item["actual_final_administration_time"], "withdrawal_design.actual_final_administration_time", nonnegative=True),
        "cessation_time": _decimal(item["cessation_time"], "withdrawal_design.cessation_time", nonnegative=True),
        "ongoing_exposure_expression": item["ongoing_exposure_expression"],
        "maximum_primary_followup_boundary": boundary,
        "post_withdrawal_times": _times(item["post_withdrawal_times"], "withdrawal_design.post_withdrawal_times"),
        "final_horizon": _decimal(item["final_horizon"], "withdrawal_design.final_horizon", positive=True),
        "single_dose": _boolean(item["single_dose"], "withdrawal_design.single_dose"),
        "control_scope_ids": _ids(item["control_scope_ids"], "withdrawal_design.control_scope_ids", maximum=MAX_ARMS),
        "provenance": _provenance(item["provenance"], "withdrawal_design.provenance"),
        "rationale": _text(item["rationale"], "withdrawal_design.rationale", maximum=4000),
    }


def _normalize_requirements(value: Any) -> list[dict[str, Any]]:
    records = []
    for index, item in enumerate(_registry(value, "requirements", "requirement_id", MAX_REQUIREMENTS)):
        name = f"requirements[{index}]"
        fields = {
            "requirement_id", "domain", "role", "stratum_id", "arm_id", "challenge_id", "organ_id",
            "native_unit", "collection_mode", "schedule", "prespecified", "frailty_version",
            "frailty_item_ids", "frailty_direction", "mirrors_requirement_id", "provenance", "description",
        }
        _keys(item, required=fields, name=name)
        domain = item["domain"]
        role = item["role"]
        if domain not in EMPIRICAL_DOMAINS or role not in REQUIRED_ROLES[D1] | REQUIRED_ROLES[D2] | REQUIRED_ROLES[D3] | REQUIRED_ROLES[D4] | PROXY_ROLES:
            raise ValueError(f"{name} has an unsupported domain or native/proxy role")
        frailty_items = _ids(item["frailty_item_ids"], f"{name}.frailty_item_ids", maximum=MAX_FRAILTY_ITEMS)
        record = {
            "requirement_id": item["requirement_id"], "domain": domain, "role": role,
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
            "challenge_id": _nullable_text(item["challenge_id"], f"{name}.challenge_id"),
            "organ_id": _nullable_text(item["organ_id"], f"{name}.organ_id"),
            "native_unit": _text(item["native_unit"], f"{name}.native_unit", maximum=100),
            "collection_mode": _text(item["collection_mode"], f"{name}.collection_mode"),
            "schedule": _schedule(item["schedule"], f"{name}.schedule"),
            "prespecified": _boolean(item["prespecified"], f"{name}.prespecified"),
            "frailty_version": _nullable_text(item["frailty_version"], f"{name}.frailty_version"),
            "frailty_item_ids": frailty_items,
            "frailty_direction": _nullable_text(item["frailty_direction"], f"{name}.frailty_direction", maximum=100),
            "mirrors_requirement_id": _nullable_text(item["mirrors_requirement_id"], f"{name}.mirrors_requirement_id"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        mirror = record["mirrors_requirement_id"] is not None
        if (domain == D5) != mirror:
            raise ValueError(f"{name} D5 requirements must mirror exactly one primary requirement; primary requirements cannot mirror")
        if role == "native_frailty":
            if not record["frailty_version"] or not frailty_items or record["frailty_direction"] not in ("higher_is_worse", "lower_is_worse"):
                raise ValueError(f"{name} native frailty requires version, items, and direction")
        elif any((record["frailty_version"], record["frailty_direction"])) or frailty_items:
            raise ValueError(f"{name} frailty definition fields are exclusive to native_frailty")
        records.append(record)
    records.sort(key=lambda item: item["requirement_id"])
    return records


def _normalize_assays(value: Any, species_id: str) -> list[dict[str, Any]]:
    records = []
    for index, item in enumerate(_registry(value, "assays", "assay_id", MAX_ASSAYS)):
        name = f"assays[{index}]"
        fields = {
            "assay_id", "domain", "kind", "quantitative", "species_id", "matrix_appropriate",
            "provenance", "direct_empirical", "direct_measurement", "mirrors_assay_id", "description",
        }
        _keys(item, required=fields, name=name)
        if item["domain"] not in EMPIRICAL_DOMAINS or item["species_id"] != species_id:
            raise ValueError(f"{name} has an unsupported domain or cross-species assay")
        record = {
            "assay_id": item["assay_id"], "domain": item["domain"],
            "kind": _text(item["kind"], f"{name}.kind"),
            "quantitative": _boolean(item["quantitative"], f"{name}.quantitative"),
            "species_id": species_id,
            "matrix_appropriate": _boolean(item["matrix_appropriate"], f"{name}.matrix_appropriate"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "mirrors_assay_id": _nullable_text(item["mirrors_assay_id"], f"{name}.mirrors_assay_id"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        if (item["domain"] == D5) != (record["mirrors_assay_id"] is not None):
            raise ValueError(f"{name} D5 assay mirrors and primary nonmirrors are mandatory")
        records.append(record)
    records.sort(key=lambda item: item["assay_id"])
    return records


def _normalize_qc(value: Any) -> list[dict[str, Any]]:
    records = []
    seen = set()
    for index, item in enumerate(_registry(value, "qc_records", "qc_id", MAX_QC_RECORDS)):
        name = f"qc_records[{index}]"
        fields = {
            "qc_id", "assay_id", "component", "status", "provenance", "direct_empirical",
            "direct_measurement", "mirrors_qc_id", "description",
        }
        _keys(item, required=fields, name=name)
        if item["component"] not in QC_COMPONENTS or item["status"] not in ("passed", "failed", "not_assessed", "unevaluable"):
            raise ValueError(f"{name} has an unsupported component or status")
        identity = (item["assay_id"], item["component"])
        if identity in seen:
            raise ValueError(f"{name} duplicates assay/component QC")
        seen.add(identity)
        records.append({
            "qc_id": item["qc_id"], "assay_id": _text(item["assay_id"], f"{name}.assay_id"),
            "component": item["component"], "status": item["status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "mirrors_qc_id": _nullable_text(item["mirrors_qc_id"], f"{name}.mirrors_qc_id"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda item: item["qc_id"])
    return records


def _native_value(value: Any, name: str, quantitative: bool) -> Decimal | str | None:
    if value is None:
        return None
    if quantitative:
        return _decimal(value, name, nonnegative=True)
    return _text(value, name, maximum=4000)


def _frailty_results(value: Any, name: str) -> list[dict[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > MAX_FRAILTY_ITEMS:
        raise ValueError(f"{name} exceeds {MAX_FRAILTY_ITEMS} items")
    records = []
    seen = set()
    for index, entry in enumerate(raw):
        item_name = f"{name}[{index}]"
        item = _mapping(entry, item_name)
        _keys(item, required={"item_id", "status", "native_value", "native_unit"}, name=item_name)
        if item["status"] not in ("measured", "unknown", "not_assessed", "unevaluable", "conflicting"):
            raise ValueError(f"{item_name}.status is unsupported")
        item_id = _text(item["item_id"], f"{item_name}.item_id")
        if item_id in seen:
            raise ValueError(f"{name} contains duplicate frailty item IDs")
        seen.add(item_id)
        value = _decimal(item["native_value"], f"{item_name}.native_value", nullable=True, nonnegative=True)
        if (item["status"] == "measured") != (value is not None):
            raise ValueError(f"{item_name} measured item requires an exact value and unknown/not-assessed items require null")
        records.append({
            "item_id": item_id, "status": item["status"], "native_value": value,
            "native_unit": _text(item["native_unit"], f"{item_name}.native_unit", maximum=100),
        })
    return sorted(records, key=lambda item: item["item_id"])


def _normalize_observations(value: Any) -> list[dict[str, Any]]:
    records = []
    per_unit: dict[str, int] = {}
    for index, item in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        fields = {
            "observation_id", "domain", "requirement_id", "assay_id", "unit_id", "scheduled_time", "actual_time",
            "phase", "status", "status_reason", "detection_status", "provenance", "direct_empirical",
            "direct_measurement", "native_value", "native_unit", "lod", "loq", "technical_artifact_kind",
            "technical_artifact_count", "assay_batch_ids", "necropsy_batch_ids", "frailty_item_results",
            "frailty_missing_item_ids", "frailty_evaluable_denominator", "nonresponse", "rebound",
            "loss_of_effect", "mirrors_observation_id", "description",
        }
        _keys(item, required=fields, name=name)
        if item["domain"] not in EMPIRICAL_DOMAINS:
            raise ValueError(f"{name}.domain is unsupported")
        if item["status"] not in (
            "measured", "not_assessed", "unknown", "unevaluable", "conflicting",
            "competing_death", "competing_destructive_sampling", "competing_loss",
        ):
            raise ValueError(f"{name}.status is unsupported")
        if item["detection_status"] not in ("positive", "negative", "below_lod", "below_loq", "observed_zero", "not_applicable"):
            raise ValueError(f"{name}.detection_status is unsupported")
        if item["technical_artifact_kind"] not in ARTIFACT_KINDS:
            raise ValueError(f"{name}.technical_artifact_kind is unsupported")
        unit_id = _text(item["unit_id"], f"{name}.unit_id")
        per_unit[unit_id] = per_unit.get(unit_id, 0) + 1
        if per_unit[unit_id] > MAX_OBSERVATIONS_PER_UNIT:
            raise ValueError(f"observations for organism {unit_id} exceed {MAX_OBSERVATIONS_PER_UNIT}")
        record = {
            "observation_id": item["observation_id"], "domain": item["domain"],
            "requirement_id": _text(item["requirement_id"], f"{name}.requirement_id"),
            "assay_id": _text(item["assay_id"], f"{name}.assay_id"), "unit_id": unit_id,
            "scheduled_time": _decimal(item["scheduled_time"], f"{name}.scheduled_time", nonnegative=True),
            "actual_time": _decimal(item["actual_time"], f"{name}.actual_time", nonnegative=True),
            "phase": _text(item["phase"], f"{name}.phase"),
            "status": item["status"], "status_reason": _nullable_text(item["status_reason"], f"{name}.status_reason"),
            "detection_status": item["detection_status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "native_value": item["native_value"], "native_unit": _text(item["native_unit"], f"{name}.native_unit", maximum=100),
            "lod": _decimal(item["lod"], f"{name}.lod", nullable=True, positive=True),
            "loq": _decimal(item["loq"], f"{name}.loq", nullable=True, positive=True),
            "technical_artifact_kind": item["technical_artifact_kind"],
            "technical_artifact_count": _integer(item["technical_artifact_count"], f"{name}.technical_artifact_count"),
            "assay_batch_ids": _ids(item["assay_batch_ids"], f"{name}.assay_batch_ids", maximum=MAX_ASSAYS),
            "necropsy_batch_ids": _ids(item["necropsy_batch_ids"], f"{name}.necropsy_batch_ids", maximum=MAX_PATHOLOGY_RECORDS),
            "frailty_item_results": _frailty_results(item["frailty_item_results"], f"{name}.frailty_item_results"),
            "frailty_missing_item_ids": _ids(item["frailty_missing_item_ids"], f"{name}.frailty_missing_item_ids", maximum=MAX_FRAILTY_ITEMS),
            "frailty_evaluable_denominator": _integer(item["frailty_evaluable_denominator"], f"{name}.frailty_evaluable_denominator", nullable=True),
            "nonresponse": _nullable_boolean(item["nonresponse"], f"{name}.nonresponse"),
            "rebound": _nullable_boolean(item["rebound"], f"{name}.rebound"),
            "loss_of_effect": _nullable_boolean(item["loss_of_effect"], f"{name}.loss_of_effect"),
            "mirrors_observation_id": _nullable_text(item["mirrors_observation_id"], f"{name}.mirrors_observation_id"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        if (item["domain"] == D5) != (record["mirrors_observation_id"] is not None):
            raise ValueError(f"{name} D5 observations must mirror a primary observation and primary observations cannot mirror")
        records.append(record)
    records.sort(key=lambda item: item["observation_id"])
    return records


def _normalize_pathology_records(value: Any) -> list[dict[str, Any]]:
    records = []
    for index, item in enumerate(_registry(value, "pathology_records", "pathology_id", MAX_PATHOLOGY_RECORDS)):
        name = f"pathology_records[{index}]"
        fields = {
            "pathology_id", "domain", "unit_id", "stratum_id", "arm_id", "challenge_id", "assay_id",
            "scheduled_time", "actual_time", "status", "status_reason", "collection_mode", "native_ascertainment_denominator",
            "within_unit_joint_morbidity_status", "disease_findings", "attained_age", "animal_review",
            "human_review", "organs", "cause", "provenance", "direct_empirical", "direct_measurement",
            "mirrors_pathology_id", "necropsy_batch_ids", "description",
        }
        _keys(item, required=fields, name=name)
        if item["domain"] not in (D4, D5):
            raise ValueError(f"{name}.domain must be D4 or D5 pathology")
        if item["status"] not in (
            "measured", "competing_death", "competing_destructive_sampling", "competing_loss",
            "not_assessed", "unknown", "unevaluable", "conflicting",
        ):
            raise ValueError(f"{name}.status is unsupported")
        animal_raw = item["animal_review"]
        human_raw = item["human_review"]
        animal_review = None
        human_review = None
        if animal_raw is not None and human_raw is not None or animal_raw is None and human_raw is None:
            raise ValueError(f"{name} exactly one native animal_review or human_review is required")
        if animal_raw is not None:
            review = _mapping(animal_raw, f"{name}.animal_review")
            review_fields = {
                "complete_nonexcluded_itt_necropsy", "blinded", "qualified", "site_specific",
                "selective_necropsy", "autolysis_or_missing_tissue", "unavailable_adjudication",
            }
            _keys(review, required=review_fields, name=f"{name}.animal_review")
            animal_review = {field: _nullable_boolean(review[field], f"{name}.animal_review.{field}") for field in review_fields}
        else:
            review = _mapping(human_raw, f"{name}.human_review")
            review_fields = {
                "clinical_ascertainment", "registry_ascertainment", "clinical_tissue_ascertainment",
                "independent_death_specialty_adjudication", "research_necropsy_fabricated",
            }
            _keys(review, required=review_fields, name=f"{name}.human_review")
            human_review = {field: _boolean(review[field], f"{name}.human_review.{field}") for field in review_fields}
            if human_review["research_necropsy_fabricated"]:
                raise ValueError(f"{name} human records cannot fabricate research necropsy")
        organs = []
        seen_organs = set()
        for organ_index, raw_organ in enumerate(_sequence(item["organs"], f"{name}.organs")):
            organ_name = f"{name}.organs[{organ_index}]"
            organ = _mapping(raw_organ, organ_name)
            organ_fields = {"organ_id", "organ_kind", "status", "finding", "finding_class", "collection_mode", "onset_detection_age"}
            _keys(organ, required=organ_fields, name=organ_name)
            organ_id = _text(organ["organ_id"], f"{organ_name}.organ_id")
            if organ_id in seen_organs:
                raise ValueError(f"{name} duplicates organ identity")
            seen_organs.add(organ_id)
            if organ["status"] not in ("measured", "not_assessed", "unknown", "unevaluable", "conflicting"):
                raise ValueError(f"{organ_name}.status is unsupported")
            finding = _nullable_text(organ["finding"], f"{organ_name}.finding", maximum=4000)
            if (organ["status"] == "measured") != (finding is not None):
                raise ValueError(f"{organ_name} measured finding and nonmeasured null finding must agree")
            finding_class = organ["finding_class"]
            if finding_class not in ("improved", "unchanged", "worse_or_increased_pathology", "no_detected_lesion", "unknown"):
                raise ValueError(f"{organ_name}.finding_class is unsupported")
            if (organ["status"] == "measured") == (finding_class == "unknown"):
                raise ValueError(f"{organ_name} measured finding_class must be explicit and nonmeasured findings remain unknown")
            organs.append({
                "organ_id": organ_id, "organ_kind": _text(organ["organ_kind"], f"{organ_name}.organ_kind"),
                "status": organ["status"], "finding": finding, "finding_class": finding_class,
                "collection_mode": _text(organ["collection_mode"], f"{organ_name}.collection_mode"),
                "onset_detection_age": _decimal(organ["onset_detection_age"], f"{organ_name}.onset_detection_age", nullable=True, nonnegative=True),
            })
        organs.sort(key=lambda entry: entry["organ_id"])
        disease_findings = []
        seen_diseases = set()
        for disease_index, raw_disease in enumerate(_sequence(item["disease_findings"], f"{name}.disease_findings")):
            disease_name = f"{name}.disease_findings[{disease_index}]"
            disease = _mapping(raw_disease, disease_name)
            disease_fields = {"disease_id", "status", "finding", "onset_detection_age", "collection_mode", "assay_id"}
            _keys(disease, required=disease_fields, name=disease_name)
            disease_id = _text(disease["disease_id"], f"{disease_name}.disease_id")
            if disease_id in seen_diseases:
                raise ValueError(f"{name} duplicates prespecified disease identity")
            seen_diseases.add(disease_id)
            if disease["status"] not in ("measured_present", "measured_absent", "not_assessed", "unknown", "unevaluable", "conflicting"):
                raise ValueError(f"{disease_name}.status is unsupported")
            disease_finding = _nullable_text(disease["finding"], f"{disease_name}.finding", maximum=4000)
            measured_disease = disease["status"] in ("measured_present", "measured_absent")
            if measured_disease != (disease_finding is not None):
                raise ValueError(f"{disease_name} measured presence/absence requires native finding text; unknown/not-assessed remains null")
            disease_findings.append({
                "disease_id": disease_id, "status": disease["status"], "finding": disease_finding,
                "onset_detection_age": _decimal(disease["onset_detection_age"], f"{disease_name}.onset_detection_age", nullable=True, nonnegative=True),
                "collection_mode": _text(disease["collection_mode"], f"{disease_name}.collection_mode"),
                "assay_id": _text(disease["assay_id"], f"{disease_name}.assay_id"),
            })
        disease_findings.sort(key=lambda entry: entry["disease_id"])
        cause_raw = _mapping(item["cause"], f"{name}.cause")
        cause_fields = {"underlying", "contributing", "immediate", "humane_endpoint_context", "adjudication_status"}
        _keys(cause_raw, required=cause_fields, name=f"{name}.cause")
        if cause_raw["adjudication_status"] not in ("adjudicated", "unknown", "unavailable", "not_applicable"):
            raise ValueError(f"{name}.cause.adjudication_status is unsupported")
        cause = {
            field: _nullable_text(cause_raw[field], f"{name}.cause.{field}")
            for field in cause_fields - {"adjudication_status"}
        }
        cause["adjudication_status"] = cause_raw["adjudication_status"]
        record = {
            "pathology_id": item["pathology_id"], "domain": item["domain"],
            "unit_id": _text(item["unit_id"], f"{name}.unit_id"),
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
            "challenge_id": _nullable_text(item["challenge_id"], f"{name}.challenge_id"),
            "assay_id": _text(item["assay_id"], f"{name}.assay_id"),
            "scheduled_time": _decimal(item["scheduled_time"], f"{name}.scheduled_time", nonnegative=True),
            "actual_time": _decimal(item["actual_time"], f"{name}.actual_time", nonnegative=True),
            "status": item["status"], "status_reason": _nullable_text(item["status_reason"], f"{name}.status_reason"),
            "collection_mode": _text(item["collection_mode"], f"{name}.collection_mode"),
            "native_ascertainment_denominator": _integer(item["native_ascertainment_denominator"], f"{name}.native_ascertainment_denominator", nullable=True),
            "within_unit_joint_morbidity_status": _text(item["within_unit_joint_morbidity_status"], f"{name}.within_unit_joint_morbidity_status"),
            "disease_findings": disease_findings,
            "attained_age": _decimal(item["attained_age"], f"{name}.attained_age", nullable=True, nonnegative=True),
            "animal_review": animal_review, "human_review": human_review, "organs": organs, "cause": cause,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "mirrors_pathology_id": _nullable_text(item["mirrors_pathology_id"], f"{name}.mirrors_pathology_id"),
            "necropsy_batch_ids": _ids(item["necropsy_batch_ids"], f"{name}.necropsy_batch_ids", maximum=MAX_PATHOLOGY_RECORDS),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        if record["within_unit_joint_morbidity_status"] not in (
            "measured", "competing_death", "competing_destructive_sampling", "competing_loss",
            "not_assessed", "unknown", "unevaluable", "conflicting",
        ):
            raise ValueError(f"{name}.within_unit_joint_morbidity_status is unsupported")
        if (item["domain"] == D5) != (record["mirrors_pathology_id"] is not None):
            raise ValueError(f"{name} D5 pathology must mirror primary D4 and D4 cannot mirror")
        records.append(record)
    records.sort(key=lambda item: item["pathology_id"])
    return records


def _normalize_ledger(value: Any) -> dict[str, Any]:
    raw = _mapping(value, "evidence_ledger")
    _keys(raw, required=set(DOMAIN_LEDGER_KEYS.values()), name="evidence_ledger")
    result = {}
    for domain, key in DOMAIN_LEDGER_KEYS.items():
        name = f"evidence_ledger.{key}"
        item = _mapping(raw[key], name)
        fields = {
            "status", "provenance", "design", "treated_arm_ids", "comparator_arm_ids",
            "required_requirement_ids", "requirements_prespecified", "declared_common_completer_unit_ids",
            "limitations",
        }
        _keys(item, required=fields, name=name)
        result[key] = {
            "status": _status(item["status"], f"{name}.status"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), "design": _design(item["design"], f"{name}.design"),
            "treated_arm_ids": _ids(item["treated_arm_ids"], f"{name}.treated_arm_ids", maximum=MAX_ARMS),
            "comparator_arm_ids": _ids(item["comparator_arm_ids"], f"{name}.comparator_arm_ids", maximum=MAX_ARMS),
            "required_requirement_ids": _ids(item["required_requirement_ids"], f"{name}.required_requirement_ids", maximum=MAX_REQUIREMENTS),
            "requirements_prespecified": _boolean(item["requirements_prespecified"], f"{name}.requirements_prespecified"),
            "declared_common_completer_unit_ids": _ids(item["declared_common_completer_unit_ids"], f"{name}.declared_common_completer_unit_ids", maximum=MAX_UNITS),
            "limitations": _text(item["limitations"], f"{name}.limitations", maximum=4000),
        }
    return result


def _validate_global_ids(registries: Mapping[str, Any]) -> None:
    id_fields = {
        "strata": "stratum_id", "arms": "arm_id", "assignment_components": "component_id",
        "independent_units": "unit_id", "risk_intervals": "interval_id", "source_aggregates": "aggregate_id",
        "challenges": "challenge_id", "pathology_records": "pathology_id", "requirements": "requirement_id",
        "assays": "assay_id", "qc_records": "qc_id", "observations": "observation_id",
    }
    seen: dict[str, str] = {}
    for registry, id_field in id_fields.items():
        for item in registries[registry]:
            identifier = item[id_field]
            if identifier in seen:
                raise ValueError(f"globally duplicate record ID {identifier} across {seen[identifier]} and {registry}")
            seen[identifier] = registry


def _validate_cross_references(registries: Mapping[str, Any], document: Mapping[str, Any]) -> None:
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    arms = {item["arm_id"]: item for item in registries["arms"]}
    strata = {item["stratum_id"]: item for item in registries["strata"]}
    challenges = {item["challenge_id"]: item for item in registries["challenges"]}
    requirements = {item["requirement_id"]: item for item in registries["requirements"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    assay_mirrors_by_source = {
        item["mirrors_assay_id"]: item for item in registries["assays"] if item["mirrors_assay_id"] is not None
    }
    qc_records = {item["qc_id"]: item for item in registries["qc_records"]}
    observations = {item["observation_id"]: item for item in registries["observations"]}
    pathology = {item["pathology_id"]: item for item in registries["pathology_records"]}
    model_class = document["model_class"]
    maximum = document["maximum_primary_followup"]
    withdrawal = registries["withdrawal_design"]

    for unit in units.values():
        if unit["challenge_id"] is None:
            continue
        challenge = challenges.get(unit["challenge_id"])
        if challenge is None:
            raise ValueError(f"unit {unit['unit_id']} references an undeclared challenge/sham identity")
        if unit["challenge_run_id"] not in challenge["run_ids"] or unit["stratum_id"] != challenge["stratum_id"]:
            raise ValueError(f"unit {unit['unit_id']} challenge run/stratum is not declared by its exact challenge registry")
        expected_conditions = {
            challenge["treated_sham_arm_id"]: "sham", challenge["treated_challenge_arm_id"]: "challenge",
            challenge["comparator_sham_arm_id"]: "sham", challenge["comparator_challenge_arm_id"]: "challenge",
        }
        if unit["arm_id"] not in expected_conditions or unit["challenge_condition"] != expected_conditions[unit["arm_id"]]:
            raise ValueError(f"unit {unit['unit_id']} arm/sham/challenge identity contradicts the declared factorial registry")
    for record in pathology.values():
        if record["challenge_id"] is not None and record["challenge_id"] not in challenges:
            raise ValueError(f"pathology {record['pathology_id']} references an undeclared challenge identity")

    for requirement in requirements.values():
        name = f"requirement {requirement['requirement_id']}"
        domain = requirement["domain"]
        role = requirement["role"]
        if requirement["arm_id"] not in arms or requirement["stratum_id"] not in strata:
            raise ValueError(f"{name} has an orphan arm or stratum")
        if domain != D5 and role not in REQUIRED_ROLES[domain] | PROXY_ROLES:
            raise ValueError(f"{name} role is incompatible with its native domain")
        if domain in (D1, D2, D4) and requirement["challenge_id"] is not None:
            raise ValueError(f"{name} core overall scope cannot be relabeled as a challenge-only scope")
        if requirement["challenge_id"] is not None and requirement["challenge_id"] not in challenges:
            raise ValueError(f"{name} has an orphan challenge")
        if domain == D3:
            challenge = challenges.get(requirement["challenge_id"])
            if challenge is None or challenge["stratum_id"] != requirement["stratum_id"]:
                raise ValueError(f"{name} must bind an exact same-stratum challenge")
            expected = [
                {"time": challenge["baseline_time"], "phase": "baseline"},
                {"time": challenge["acute_time"], "phase": "acute"},
                *({"time": time, "phase": "recovery"} for time in challenge["recovery_times"]),
            ]
            if requirement["schedule"] != sorted(expected, key=lambda entry: (entry["time"], entry["phase"])):
                raise ValueError(f"{name} baseline/acute/recovery schedule does not exactly match the named challenge")
            if requirement["arm_id"] not in {
                challenge["treated_sham_arm_id"], challenge["treated_challenge_arm_id"],
                challenge["comparator_sham_arm_id"], challenge["comparator_challenge_arm_id"],
            }:
                raise ValueError(f"{name} arm is outside the challenge factorial cells")
        elif domain == D1 and requirement["schedule"] != [{"time": Decimal(0), "phase": "survival_record"}]:
            raise ValueError(f"{name} D1 uses a zero-time native disposition record; actual event ages/times remain in dispositions/risk sets")
        elif domain == D2:
            schedule = requirement["schedule"]
            if (
                len(schedule) < 3 or schedule[0] != {"time": Decimal(0), "phase": "baseline"}
                or any(entry["phase"] != "longitudinal" or entry["time"] <= 0 for entry in schedule[1:])
                or schedule[-1]["time"] != maximum
            ):
                raise ValueError(f"{name} D2 requires baseline, at least two longitudinal assessments, and the exact primary final horizon")
        elif domain == D4 and requirement["schedule"] != [{"time": Decimal(0), "phase": "pathology_record"}]:
            raise ValueError(f"{name} D4 uses a native terminal pathology declaration")
        elif domain == D5:
            source = requirements.get(requirement["mirrors_requirement_id"])
            if source is None or source["domain"] == D5:
                raise ValueError(f"{name} has an orphan or nonprimary requirement mirror")
            if withdrawal is None:
                raise ValueError(f"{name} D5 requires a declared withdrawal design")
            expected_schedule = [{"time": time, "phase": "post_withdrawal"} for time in withdrawal["post_withdrawal_times"]]
            if requirement["schedule"] != expected_schedule:
                raise ValueError(f"{name} D5 mirror schedule must exactly equal all declared post-withdrawal times")
            for field in ("role", "stratum_id", "arm_id", "challenge_id", "organ_id", "native_unit", "collection_mode", "prespecified", "frailty_version", "frailty_item_ids", "frailty_direction"):
                if requirement[field] != source[field]:
                    raise ValueError(f"{name} does not exactly preserve primary {field}")
        if model_class == "human":
            if domain in (D2, D3) and requirement["collection_mode"] != "clinical":
                raise ValueError(f"{name} human longitudinal/challenge function must use clinical collection, not animal procedures")
            if domain == D4 and requirement["collection_mode"] not in HUMAN_COLLECTION_MODES:
                raise ValueError(f"{name} human pathology requires clinical/registry/clinical-tissue/death-specialty collection")
        elif domain in (D2, D3) and requirement["collection_mode"] not in ("longitudinal", "clinical_veterinary"):
            raise ValueError(f"{name} animal function/challenge requires native longitudinal or veterinary collection")
        if domain == D4 and model_class == "animal" and requirement["collection_mode"] not in ANIMAL_COLLECTION_MODES:
            raise ValueError(f"{name} animal pathology collection mode is unsupported")

    for assay in assays.values():
        if assay["domain"] == D5:
            source = assays.get(assay["mirrors_assay_id"])
            if source is None or source["domain"] == D5:
                raise ValueError(f"assay {assay['assay_id']} has an orphan or nonprimary assay mirror")
            for field in ("kind", "quantitative", "species_id", "matrix_appropriate"):
                if assay[field] != source[field]:
                    raise ValueError(f"assay {assay['assay_id']} does not preserve primary {field}")
        elif assay["mirrors_assay_id"] is not None:
            raise ValueError("primary assays cannot mirror another assay")

    for qc in registries["qc_records"]:
        if qc["assay_id"] not in assays:
            raise ValueError(f"QC {qc['qc_id']} has an orphan assay")
        assay = assays[qc["assay_id"]]
        if assay["domain"] == D5:
            if qc["mirrors_qc_id"] is None and qc["component"] in QC_BY_DOMAIN[D5]:
                continue
            source = qc_records.get(qc["mirrors_qc_id"])
            if source is None or source["component"] != qc["component"] or source["assay_id"] != assay["mirrors_assay_id"]:
                raise ValueError(f"QC {qc['qc_id']} does not exactly mirror the primary assay QC component")
        elif qc["mirrors_qc_id"] is not None:
            raise ValueError(f"QC {qc['qc_id']} primary record cannot mirror")

    for observation in observations.values():
        name = f"observation {observation['observation_id']}"
        requirement = requirements.get(observation["requirement_id"])
        assay = assays.get(observation["assay_id"])
        unit = units.get(observation["unit_id"])
        if requirement is None or assay is None or unit is None:
            raise ValueError(f"{name} has an orphan requirement, assay, or organism")
        if (
            observation["domain"] != requirement["domain"] or assay["domain"] != observation["domain"]
            or requirement["arm_id"] != unit["arm_id"] or requirement["stratum_id"] != unit["stratum_id"]
            or (observation["domain"] == D3 or observation["domain"] == D5 and requirement["challenge_id"] is not None)
            and requirement["challenge_id"] != unit["challenge_id"]
        ):
            raise ValueError(f"{name} crosses native domain/arm/stratum/challenge scope")
        if observation["domain"] == D4:
            raise ValueError(f"{name} D4 native pathology belongs in pathology_records, not proxy observations")
        if assay["kind"] != f"{requirement['role']}_native_assay":
            raise ValueError(f"{name} assay kind does not match the exact native role")
        observation["native_value"] = _native_value(
            observation["native_value"], f"{name}.native_value", assay["quantitative"],
        )
        if observation["domain"] == D5:
            source = observations.get(observation["mirrors_observation_id"])
            if source is None or source["domain"] == D5 or source["unit_id"] != unit["unit_id"]:
                raise ValueError(f"{name} has an orphan/nonprimary mirror or replaces the primary organism")
            if source["requirement_id"] != requirement["mirrors_requirement_id"] or source["assay_id"] != assay["mirrors_assay_id"]:
                raise ValueError(f"{name} mirror does not preserve requirement/assay identity")
            for field in ("native_unit", "technical_artifact_kind", "technical_artifact_count", "assay_batch_ids", "necropsy_batch_ids"):
                if observation[field] != source[field]:
                    raise ValueError(f"{name} mirror does not preserve native {field}")
            if source["mirrors_observation_id"] is not None:
                raise ValueError(f"{name} cannot form a mirror chain")
        elif observation["mirrors_observation_id"] is not None:
            raise ValueError(f"{name} primary observation cannot mirror")

    for record in pathology.values():
        name = f"pathology {record['pathology_id']}"
        unit = units.get(record["unit_id"])
        assay = assays.get(record["assay_id"])
        if unit is None or assay is None or record["arm_id"] not in arms or record["stratum_id"] not in strata:
            raise ValueError(f"{name} has an orphan organism, assay, arm, or stratum")
        if (
            unit["arm_id"] != record["arm_id"] or unit["stratum_id"] != record["stratum_id"]
            or unit["challenge_id"] != record["challenge_id"] or assay["domain"] != record["domain"]
        ):
            raise ValueError(f"{name} crosses native unit/arm/stratum/challenge/assay scope")
        if model_class == "human" and (record["animal_review"] is not None or record["collection_mode"] not in HUMAN_COLLECTION_MODES):
            raise ValueError(f"{name} human ascertainment cannot fabricate animal review or research necropsy")
        if model_class == "animal" and (record["human_review"] is not None or record["collection_mode"] not in ANIMAL_COLLECTION_MODES):
            raise ValueError(f"{name} animal pathology requires native animal review and collection")
        if record["domain"] == D4:
            if assay["kind"] != "organ_pathology_native_assay":
                raise ValueError(f"{name} D4 must use direct organ_pathology_native_assay")
            if record["scheduled_time"] != 0 or record["actual_time"] != 0:
                raise ValueError(f"{name} D4 primary pathology uses the zero-time native declaration")
        else:
            source = pathology.get(record["mirrors_pathology_id"])
            if source is None or source["domain"] != D4 or source["unit_id"] != unit["unit_id"]:
                raise ValueError(f"{name} D5 mirror is orphaned or replaces the primary organism")
            if source["assay_id"] != assay["mirrors_assay_id"]:
                raise ValueError(f"{name} D5 mirror does not preserve assay identity")
            for field in (
                "stratum_id", "arm_id", "challenge_id", "collection_mode", "animal_review", "human_review",
                "necropsy_batch_ids",
            ):
                if record[field] != source[field]:
                    raise ValueError(f"{name} D5 mirror does not preserve {field}")
            source_organs = [
                {key: organ[key] for key in ("organ_id", "organ_kind", "collection_mode")}
                for organ in source["organs"]
            ]
            mirror_organs = [
                {key: organ[key] for key in ("organ_id", "organ_kind", "collection_mode")}
                for organ in record["organs"]
            ]
            if mirror_organs != source_organs:
                raise ValueError(f"{name} D5 mirror does not preserve organ/collection roles")
            source_diseases = {item["disease_id"]: item for item in source["disease_findings"]}
            mirror_diseases = {item["disease_id"]: item for item in record["disease_findings"]}
            if source_diseases.keys() != mirror_diseases.keys():
                raise ValueError(f"{name} D5 mirror does not preserve every prespecified disease identity")
            for disease_id, source_disease in source_diseases.items():
                mirror_disease = mirror_diseases[disease_id]
                disease_assay_mirror = assay_mirrors_by_source.get(source_disease["assay_id"])
                if (
                    mirror_disease["collection_mode"] != source_disease["collection_mode"]
                    or disease_assay_mirror is None or mirror_disease["assay_id"] != disease_assay_mirror["assay_id"]
                ):
                    raise ValueError(f"{name} D5 mirror does not preserve disease-onset assay/collection roles")
            if withdrawal is None or record["scheduled_time"] not in withdrawal["post_withdrawal_times"]:
                raise ValueError(f"{name} D5 pathology must occur at an exact post-withdrawal time")


def _required_qc_components(assay: Mapping[str, Any]) -> tuple[str, ...]:
    components = {*BASE_QC_COMPONENTS, *QC_BY_DOMAIN[assay["domain"]]}
    if assay["quantitative"]:
        components.update(QUANT_QC_COMPONENTS)
    return tuple(sorted(components))


def _qc_issues(assay: Mapping[str, Any], qc_by_identity: Mapping[tuple[str, str], Mapping[str, Any]]) -> list[tuple[str, str]]:
    issues = []
    for component in _required_qc_components(assay):
        qc = qc_by_identity.get((assay["assay_id"], component))
        if qc is None:
            issues.append(("missing_qc", f"Assay {assay['assay_id']} lacks required {component} QC."))
        elif (
            qc["status"] != "passed" or qc["provenance"]["record_kind"] != "measured"
            or not qc["direct_empirical"] or not qc["direct_measurement"]
        ):
            issues.append(("invalid_qc", f"Assay {assay['assay_id']} component {component} lacks direct measured passing QC."))
    return issues


def _observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], assay: Mapping[str, Any],
    unit: Mapping[str, Any], disposition: Mapping[str, Any],
    qc_by_identity: Mapping[tuple[str, str], Mapping[str, Any]],
) -> list[tuple[str, str]]:
    label = f"Observation {observation['observation_id']}"
    issues = _qc_issues(assay, qc_by_identity)
    if (
        observation["provenance"]["record_kind"] != "measured" or unit["provenance"]["record_kind"] != "measured"
        or assay["provenance"]["record_kind"] != "measured" or not assay["direct_empirical"]
        or not assay["direct_measurement"] or not assay["matrix_appropriate"]
        or not observation["direct_empirical"] or not observation["direct_measurement"]
    ):
        issues.append(("nonmeasured_or_indirect_record", f"{label} lacks measured provenance/direct native measurement at unit, assay, observation, or matrix level."))
    schedule_entry = {"time": observation["scheduled_time"], "phase": observation["phase"]}
    if schedule_entry not in requirement["schedule"] or observation["actual_time"] != observation["scheduled_time"]:
        issues.append(("schedule_mismatch", f"{label} actual time/phase does not exactly match its prespecified native schedule."))
    if observation["native_unit"] != requirement["native_unit"]:
        issues.append(("native_unit_mismatch", f"{label} native unit differs from its requirement; no conversion is performed."))
    measured = observation["status"] == "measured"
    detection = observation["detection_status"]
    value = observation["native_value"]
    lod, loq = observation["lod"], observation["loq"]
    if lod is not None and loq is not None and lod > loq:
        issues.append(("invalid_bounds", f"{label} LOD exceeds LOQ."))
    if not assay["quantitative"] and (lod is not None or loq is not None):
        issues.append(("invalid_qualitative_bounds", f"{label} qualitative record cannot carry numeric LOD/LOQ."))
    if measured:
        if detection == "positive" and (value is None or assay["quantitative"] and value <= 0):
            issues.append(("invalid_positive", f"{label} positive detection lacks a positive native result."))
        if detection == "negative" and value is None:
            issues.append(("null_negative", f"{label} measured negative cannot be null."))
        if detection == "observed_zero" and (not assay["quantitative"] or value != 0 or lod is not None or loq is not None):
            issues.append(("invalid_observed_zero", f"{label} observed_zero requires exact unbounded numeric zero."))
        if detection in ("below_lod", "below_loq") and (value is not None or lod is None and detection == "below_lod" or loq is None and detection == "below_loq"):
            issues.append(("invalid_bound_result", f"{label} below-bound result requires null value and its exact native bound."))
        if detection == "not_applicable":
            issues.append(("measured_detection_missing", f"{label} measured record lacks native detection semantics."))
        if assay["quantitative"] and value is not None and ((lod is not None and value < lod) or (loq is not None and value < loq)) and detection == "positive":
            issues.append(("positive_below_bound", f"{label} positive native value is below its declared LOD/LOQ."))
    else:
        if value is not None or lod is not None or loq is not None or detection != "not_applicable":
            issues.append(("nonmeasured_value_laundering", f"{label} nonmeasured/unknown/competing record must retain null value/bounds and not_applicable detection."))
    terminal_time = disposition["event_time"]
    terminal_category = disposition["terminal_category"]
    if terminal_time is not None and observation["actual_time"] > terminal_time:
        expected_competing = {
            "death": "competing_death", "destructive_sampling": "competing_destructive_sampling", "loss": "competing_loss",
        }.get(terminal_category)
        if terminal_category == "censor" and disposition["censor_kind"] == "scheduled_sacrifice":
            expected_competing = "competing_destructive_sampling"
        if expected_competing is None or observation["status"] != expected_competing:
            issues.append(("terminal_competing_outcome_required", f"{label} occurs after the authoritative terminal/disposition time and must be an explicit matching competing outcome, not measured or healthy missingness."))
    if observation["status"].startswith("competing_"):
        expected = {
            "competing_death": "death", "competing_destructive_sampling": "destructive_sampling",
            "competing_loss": "loss",
        }[observation["status"]]
        scheduled_sacrifice_competing = (
            observation["status"] == "competing_destructive_sampling"
            and disposition["terminal_category"] == "censor" and disposition["censor_kind"] == "scheduled_sacrifice"
        )
        if (
            disposition["terminal_category"] != expected and not scheduled_sacrifice_competing
            or disposition["event_time"] is None
            or observation["scheduled_time"] < disposition["event_time"] or not observation["status_reason"]
        ):
            issues.append(("invalid_competing_outcome", f"{label} competing outcome does not match an explicit terminal disposition and assessment horizon."))
    elif observation["status"] != "measured" and not observation["status_reason"]:
        issues.append(("missing_status_reason", f"{label} missing/unknown record requires a native reason."))
    if observation["technical_artifact_kind"] == "none" and observation["technical_artifact_count"] != 0:
        issues.append(("technical_artifact_mismatch", f"{label} none artifact cannot carry a count."))
    if observation["technical_artifact_kind"] != "none" and observation["technical_artifact_count"] <= 0:
        issues.append(("technical_artifact_mismatch", f"{label} technical artifacts require a positive count but never increase organism n."))
    if requirement["role"] == "native_frailty":
        declared_items = set(requirement["frailty_item_ids"])
        results = observation["frailty_item_results"]
        result_ids = {item["item_id"] for item in results}
        missing = set(observation["frailty_missing_item_ids"])
        measured_items = {item["item_id"] for item in results if item["status"] == "measured"}
        if result_ids != declared_items or missing != result_ids - measured_items:
            issues.append(("frailty_item_missingness_mismatch", f"{label} native frailty must retain every declared item and exact per-item missingness; missing deficits cannot become zero."))
        if observation["frailty_evaluable_denominator"] != len(measured_items):
            issues.append(("frailty_denominator_mismatch", f"{label} frailty evaluable denominator must equal directly measured nonmissing items."))
        if any(item["native_unit"] != requirement["native_unit"] for item in results):
            issues.append(("frailty_unit_mismatch", f"{label} frailty component units differ; no hidden normalization is allowed."))
        if measured and (len(measured_items) != len(declared_items) or observation["frailty_evaluable_denominator"] != len(declared_items)):
            issues.append(("incomplete_frailty_components", f"{label} black-box/summary frailty cannot replace complete measured components."))
    elif observation["frailty_item_results"] or observation["frailty_missing_item_ids"] or observation["frailty_evaluable_denominator"] is not None:
        issues.append(("frailty_fields_on_nonfrailty_role", f"{label} nonfrailty role cannot carry frailty component fields."))
    contradictory = [field for field in ("nonresponse", "rebound", "loss_of_effect") if observation[field] is True]
    if len(contradictory) > 1 or any(observation[field] is None for field in ("nonresponse", "rebound", "loss_of_effect")):
        issues.append(("contradictory_or_unknown_durability_state", f"{label} nonresponse/rebound/loss states must be explicit and mutually exclusive."))
    if observation["domain"] != D5 and contradictory:
        issues.append(("durability_state_outside_withdrawal", f"{label} primary observation cannot acquire post-withdrawal contradictory states."))
    return issues


def _build_indexes(registries: Mapping[str, Any], budget: _WorkBudget) -> dict[str, Any]:
    """Precharge and build exact lookup indexes once; no per-scope registry scans."""
    budget.charge_index(sum(len(registries[name]) for name in (
        "arms", "independent_units", "terminal_dispositions", "requirements", "assays", "qc_records",
        "observations", "pathology_records", "risk_intervals",
    )))
    indexes = {
        "units_by_arm_stratum": {}, "units_by_arm_stratum_challenge": {}, "challenge_units": {},
        "observations_by_key": {}, "pathology_by_key": {}, "risk_by_scope": {}, "risk_by_index": {}, "requirements_by_key": {},
        "domain_requirements": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "domain_observations": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "domain_pathology": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "domain_risk": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "domain_assays": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "domain_qc": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "unit_batches": {"assay_batch_ids": {}, "necropsy_batch_ids": {}},
    }
    indexes["arms"] = {item["arm_id"]: item for item in registries["arms"]}
    indexes["units"] = {item["unit_id"]: item for item in registries["independent_units"]}
    indexes["dispositions"] = {item["unit_id"]: item for item in registries["terminal_dispositions"]}
    indexes["requirements"] = {item["requirement_id"]: item for item in registries["requirements"]}
    indexes["assays"] = {item["assay_id"]: item for item in registries["assays"]}
    indexes["qc"] = {(item["assay_id"], item["component"]): item for item in registries["qc_records"]}
    for unit in registries["independent_units"]:
        unit_id = unit["unit_id"]
        key = (unit["arm_id"], unit["stratum_id"])
        indexes["units_by_arm_stratum"].setdefault(key, []).append(unit)
        indexes["units_by_arm_stratum_challenge"].setdefault((*key, unit["challenge_id"]), []).append(unit)
        if unit["challenge_id"] is not None:
            indexes["challenge_units"].setdefault((unit["challenge_id"], unit["arm_id"]), []).append(unit)
        indexes["unit_batches"]["assay_batch_ids"][unit_id] = set()
        indexes["unit_batches"]["necropsy_batch_ids"][unit_id] = set()
    for requirement in registries["requirements"]:
        indexes["domain_requirements"][requirement["domain"]].append(requirement)
        key = (requirement["domain"], requirement["arm_id"], requirement["stratum_id"], requirement["challenge_id"])
        indexes["requirements_by_key"].setdefault(key, []).append(requirement)
    for assay in registries["assays"]:
        indexes["domain_assays"][assay["domain"]].append(assay)
    for qc in registries["qc_records"]:
        domain = indexes["assays"][qc["assay_id"]]["domain"]
        indexes["domain_qc"][domain].append(qc)
    for observation in registries["observations"]:
        indexes["domain_observations"][observation["domain"]].append(observation)
        key = (observation["domain"], observation["requirement_id"], observation["unit_id"], observation["scheduled_time"])
        indexes["observations_by_key"].setdefault(key, []).append(observation)
        indexes["unit_batches"]["assay_batch_ids"][observation["unit_id"]].update(observation["assay_batch_ids"])
        indexes["unit_batches"]["necropsy_batch_ids"][observation["unit_id"]].update(observation["necropsy_batch_ids"])
    for record in registries["pathology_records"]:
        indexes["domain_pathology"][record["domain"]].append(record)
        key = (record["domain"], record["unit_id"], record["scheduled_time"])
        indexes["pathology_by_key"].setdefault(key, []).append(record)
        indexes["unit_batches"]["necropsy_batch_ids"][record["unit_id"]].update(record["necropsy_batch_ids"])
    for record in registries["risk_intervals"]:
        indexes["domain_risk"][record["domain"]].append(record)
        key = (record["domain"], record["arm_id"], record["stratum_id"])
        indexes["risk_by_scope"].setdefault(key, []).append(record)
        indexes["risk_by_index"][(record["domain"], record["arm_id"], record["stratum_id"], record["interval_index"])] = record
    return indexes


def _independence_components(
    units: Sequence[Mapping[str, Any]], units_by_scope: Mapping[tuple[str, str], Sequence[Mapping[str, Any]]],
    unit_batches: Mapping[str, Mapping[str, set[str]]], budget: _WorkBudget,
) -> tuple[dict[tuple[str, str], dict[str, set[str]]], set[str]]:
    """Build exact-stratum cross-arm components and detect singleton/multi-batch aliasing."""
    aliases_by_unit = {}
    for unit in units:
        unit_id = unit["unit_id"]
        aliases_by_unit[unit_id] = {
            field: ({unit[field]} if unit[field] is not None else set())
            for field in ("assignment_component_id", "cage_id", "litter_id", "husbandry_id", "challenge_run_id", "site_id")
        }
        aliases_by_unit[unit_id]["assay_batch_ids"] = set(unit_batches["assay_batch_ids"].get(unit_id, set()))
        aliases_by_unit[unit_id]["necropsy_batch_ids"] = set(unit_batches["necropsy_batch_ids"].get(unit_id, set()))

    def components(fields: Sequence[str]) -> tuple[dict[str, str], dict[str, set[str]]]:
        parent = {item["unit_id"]: item["unit_id"] for item in units}
        alias_owner: dict[tuple[str, str, str], str] = {}
        edge_count = 0
        for unit in units:
            unit_id = unit["unit_id"]
            for field in fields:
                for alias in sorted(aliases_by_unit[unit_id][field]):
                    key = (unit["stratum_id"], field, alias)
                    if key in alias_owner:
                        edge_count += 1
                    else:
                        alias_owner[key] = unit_id
        budget.charge_graph(len(units) + len(alias_owner) + edge_count)

        def find(unit_id: str) -> str:
            root = unit_id
            while parent[root] != root:
                root = parent[root]
            while parent[unit_id] != unit_id:
                next_id = parent[unit_id]
                parent[unit_id] = root
                unit_id = next_id
            return root

        def union(left: str, right: str) -> None:
            left_root, right_root = find(left), find(right)
            if left_root != right_root:
                if left_root < right_root:
                    parent[right_root] = left_root
                else:
                    parent[left_root] = right_root

        for unit in units:
            unit_id = unit["unit_id"]
            for field in fields:
                for alias in sorted(aliases_by_unit[unit_id][field]):
                    union(alias_owner[(unit["stratum_id"], field, alias)], unit_id)
        roots = {item["unit_id"]: find(item["unit_id"]) for item in units}
        groups: dict[str, set[str]] = {}
        for unit in units:
            groups.setdefault(roots[unit["unit_id"]], set()).add(unit["unit_id"])
        return roots, groups

    unit_arm = {item["unit_id"]: item["arm_id"] for item in units}
    all_fields = (
        "assignment_component_id", "cage_id", "litter_id", "husbandry_id", "challenge_run_id",
        "assay_batch_ids", "necropsy_batch_ids",
    )
    full_roots, _ = components(all_fields)
    result: dict[tuple[str, str], dict[str, set[str]]] = {}
    for key, scope_units in units_by_scope.items():
        for unit in scope_units:
            unit_id = unit["unit_id"]
            result.setdefault(key, {}).setdefault(full_roots[unit_id], set()).add(unit_id)
    issue_codes = set()
    for field in (*all_fields, "site_id"):
        field_roots, groups = components((field,))
        if field in ("assay_batch_ids", "necropsy_batch_ids"):
            code = "assay_batch_arm_aliasing" if field == "assay_batch_ids" else "necropsy_batch_arm_aliasing"
        elif field == "site_id":
            code = "site_arm_aliasing"
        else:
            code = "cross_arm_shared_independence_component"
        if field != "site_id":
            for members in groups.values():
                if len({unit_arm[unit_id] for unit_id in members}) > 1:
                    issue_codes.add(code)
        roots_by_stratum: dict[str, list[set[str]]] = {}
        for (_arm_id, stratum_id), scope_units in units_by_scope.items():
            shared_roots = {
                field_roots[item["unit_id"]] for item in scope_units
                if len(groups[field_roots[item["unit_id"]]]) > 1
            }
            roots_by_stratum.setdefault(stratum_id, []).append(shared_roots)
        for root_sets in roots_by_stratum.values():
            if len(root_sets) < 2:
                continue
            combined_roots = set().union(*root_sets)
            shared_component_n = sum(len(roots) for roots in root_sets)
            if any(root_sets) and len(combined_roots) == shared_component_n:
                # Any arm can have one or more disjoint multi-organism components.
                # Singleton-per-organism assays are intentionally not shared components.
                issue_codes.add(code)
    return result, issue_codes


def _empty_summary() -> dict[str, Any]:
    return {
        "cohort_accounting": [], "requirement_time_accounting": [], "common_completer_map": [],
        "positive_detection_observation_ids": [], "negative_detection_observation_ids": [],
        "bound_only_observation_ids": [], "unknown_missing_conflicting_observation_ids": [],
        "final_common_completer_unit_ids": [], "required_combinations": 0,
        "independent_component_floor": 2, "completeness_floor_is_not_power": True,
        "gap_count": 0, "gaps": [], "gaps_truncated": False,
    }


def _applicability(document: Mapping[str, Any], domain: str) -> Mapping[str, Any]:
    code = next(code for code, value in DOMAIN_CODES.items() if value == domain)
    return document["research_scope"]["domain_applicability"][code]


def _base_issues(entry: Mapping[str, Any], domain: str, root_kind: str, issues: _Issues) -> None:
    if root_kind != "measured" or entry["provenance"]["record_kind"] != "measured":
        issues.add("nonmeasured_provenance", f"{domain} dataset/domain provenance is not measured at every contributing level.")
    if not entry["requirements_prespecified"]:
        issues.add("requirements_not_prespecified", f"{domain} requirements are not prespecified.")
    if entry["design"]["mode"] not in ("parallel_independent", "paired_within_unit"):
        issues.add("unsupported_design", f"{domain} design is unsupported.")
    if entry["status"] != "sufficient_for_research_evidence":
        issues.add("domain_not_declared_sufficient", f"{domain} declared status is {entry['status']}; incomplete evidence cannot be promoted.")


def _gate_status(entry: Mapping[str, Any], root_kind: str, issues: _Issues, populated: bool) -> str:
    if not populated and entry["status"] == "not_assessed":
        return "not_assessed"
    if root_kind in ("synthetic", "qc_only") or entry["provenance"]["record_kind"] in ("synthetic", "qc_only"):
        return "synthetic_only"
    if root_kind in ("derived", "model") or entry["provenance"]["record_kind"] in ("derived", "model"):
        return "inferred_only"
    return "insufficient"


def _scope_product(applicability: Mapping[str, Any], domain: str) -> list[tuple[str, str, str | None]]:
    core = [
        (arm_id, stratum_id, None)
        for arm_id in applicability["arm_ids"] for stratum_id in applicability["stratum_ids"]
    ]
    challenge_scopes = [
        (arm_id, stratum_id, challenge_id)
        for arm_id in applicability["arm_ids"] for stratum_id in applicability["stratum_ids"]
        for challenge_id in applicability["challenge_ids"]
    ]
    if domain == D3:
        return challenge_scopes
    if domain == D5 and "D3" in applicability["durable_domain_codes"]:
        return core + challenge_scopes
    return core


def _disposition_counts(unit_ids: Sequence[str], dispositions: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    rows = [dispositions[unit_id] for unit_id in unit_ids]
    return {
        "unit_ids": sorted(unit_ids), "unit_n": len(unit_ids),
        "death_unit_ids": sorted(item["unit_id"] for item in rows if item["terminal_category"] == "death"),
        "censor_unit_ids": sorted(item["unit_id"] for item in rows if item["terminal_category"] == "censor"),
        "destructive_sampling_unit_ids": sorted(item["unit_id"] for item in rows if item["terminal_category"] == "destructive_sampling"),
        "valid_exclusion_unit_ids": sorted(item["unit_id"] for item in rows if item["terminal_category"] == "valid_exclusion"),
        "loss_unit_ids": sorted(item["unit_id"] for item in rows if item["terminal_category"] == "loss"),
        "unknown_unit_ids": sorted(item["unit_id"] for item in rows if item["terminal_category"] == "unknown"),
    }


def _unit_disposition_issues(
    unit: Mapping[str, Any], disposition: Mapping[str, Any], final_allowed_time: Decimal,
) -> list[tuple[str, str]]:
    label = f"Organism {unit['unit_id']}"
    issues = []
    if unit["provenance"]["record_kind"] != "measured" or disposition["provenance"]["record_kind"] != "measured":
        issues.append(("nonmeasured_disposition_provenance", f"{label} unit/disposition provenance is not measured."))
    if unit["allocated"] and disposition["terminal_category"] == "valid_exclusion":
        # Post-allocation valid exclusions remain explicit and are not silently omitted.
        pass
    elif not unit["allocated"] and disposition["terminal_category"] != "valid_exclusion":
        issues.append(("unallocated_not_validly_excluded", f"{label} is not allocated and lacks a valid exclusion disposition."))
    if disposition["terminal_category"] == "unknown":
        issues.append(("unknown_disposition", f"{label} terminal disposition remains unknown, never zero, survival, or exclusion."))
    if disposition["death_kind"] == "unknown":
        issues.append(("unknown_death_classification", f"{label} death remains natural/humane-endpoint/accidental unclassified."))
    if disposition["censor_kind"] == "unknown":
        issues.append(("unknown_censor_classification", f"{label} censor subtype remains unknown and cannot be treated as complete scheduled/administrative censoring."))
    event_time = disposition["event_time"]
    event_age = disposition["event_age"]
    if event_time is not None and (event_time < unit["entry_time"] or event_time > final_allowed_time):
        issues.append(("terminal_time_outside_native_scope", f"{label} terminal time precedes entry or exceeds the declared final native horizon."))
    if event_age is not None and event_age < unit["entry_age"]:
        issues.append(("terminal_age_before_entry", f"{label} terminal age precedes exact entry/start age."))
    if event_time is not None and event_age is not None and not _exact_sum_equal(
        [(event_age, 1), (unit["entry_age"], -1)],
        [(event_time, 1), (unit["entry_time"], -1)],
    ):
        issues.append(("event_age_time_reconciliation", f"{label} event_age-entry_age must exactly equal event_time-entry_time in the single native unit."))
    if (
        disposition["last_known_alive_time"] is not None and disposition["last_known_alive_age"] is not None
        and not _exact_sum_equal(
            [(disposition["last_known_alive_age"], 1), (unit["entry_age"], -1)],
            [(disposition["last_known_alive_time"], 1), (unit["entry_time"], -1)],
        )
    ):
        issues.append(("last_known_alive_age_time_reconciliation", f"{label} last-known-alive age/time elapsed intervals are not exactly equal."))
    return issues


def _risk_issues(
    domain: str, scope: tuple[str, str, str | None], registries: Mapping[str, Any], indexes: Mapping[str, Any],
    issues: _Issues, gaps: _Gaps, budget: _WorkBudget,
) -> list[dict[str, Any]]:
    arm_id, stratum_id, _ = scope
    units = [item for item in indexes["units_by_arm_stratum"].get((arm_id, stratum_id), []) if item["allocated"]]
    expected = {item["unit_id"] for item in units}
    unit_map = indexes["units"]
    dispositions = indexes["dispositions"]
    records = indexes["risk_by_scope"].get((domain, arm_id, stratum_id), [])
    budget.charge_required(domain, max(1, len(expected)) * max(1, len(records)))
    label = f"{domain} risk scope {arm_id}/{stratum_id}"
    withdrawal = registries["withdrawal_design"]
    start_boundary = Decimal(0) if domain == D1 else withdrawal["cessation_time"]
    final_boundary = registries["maximum_primary_followup"] if domain == D1 else withdrawal["final_horizon"]
    if not expected:
        issues.add("missing_allocated_survival_units", f"{label} has no allocated independent organisms.")
    if not records:
        issues.add("missing_full_risk_distribution", f"{label} lacks full declared interval/risk-set records; source aggregates alone are insufficient.")
        gaps.add({"arm_id": arm_id, "stratum_id": stratum_id, "code": "missing_full_risk_distribution"})
        return []
    records.sort(key=lambda item: (item["interval_index"], item["interval_id"]))
    if [item["interval_index"] for item in records] != list(range(len(records))):
        issues.add("risk_interval_index_gap", f"{label} interval indices are deleted, duplicated, or noncontiguous.")
    new_seen: dict[str, int] = {}
    exit_seen: dict[str, int] = {}
    accounting_rows = []
    previous_next: set[str] | None = None
    for position, record in enumerate(records):
        if record["provenance"]["record_kind"] != "measured":
            issues.add("nonmeasured_risk_provenance", f"{label} interval {record['interval_id']} provenance is not measured.")
        if position == 0:
            if record["start_time"] != start_boundary or record["prior_risk_unit_ids"]:
                issues.add("risk_origin_mismatch", f"{label} must start at its exact native time origin/cessation with no prior-risk set.")
        else:
            previous = records[position - 1]
            if record["start_time"] != previous["end_time"] or set(record["prior_risk_unit_ids"]) != previous_next:
                issues.add("risk_chain_nonconservation", f"{label} interval {record['interval_id']} deletes or relabels the preceding risk set.")
        if record["end_time"] > final_boundary or position == len(records) - 1 and record["end_time"] != final_boundary:
            issues.add("risk_final_horizon_mismatch", f"{label} must end exactly at its declared primary/final-withdrawal horizon with no truncation.")
        prior = set(record["prior_risk_unit_ids"])
        new = set(record["new_entrant_unit_ids"])
        next_risk = set(record["next_risk_unit_ids"])
        category_fields = {
            "death_unit_ids": "death", "censor_unit_ids": "censor",
            "destructive_sampling_unit_ids": "destructive_sampling", "valid_exclusion_unit_ids": "valid_exclusion",
            "loss_unit_ids": "loss", "unknown_unit_ids": "unknown",
        }
        exits_by_category = {field: set(record[field]) for field in category_fields}
        all_exits = set().union(*exits_by_category.values())
        if prior & new or next_risk & all_exits or sum(len(group) for group in exits_by_category.values()) != len(all_exits):
            issues.add("risk_category_overlap", f"{label} interval {record['interval_id']} double-counts an organism across entrant/next-risk or terminal event/censor categories.")
        if prior | new != next_risk | all_exits:
            issues.add("risk_set_nonconservation", f"{label} interval {record['interval_id']} violates prior + new = next + deaths + censors + destructive + exclusions + loss + unknown.")
        if (prior | new | next_risk | all_exits) - expected:
            issues.add("cross_scope_risk_unit", f"{label} interval {record['interval_id']} contains organisms outside its exact arm/stratum allocation.")
        if domain == D5 and position > 0 and new:
            issues.add("withdrawal_survivor_replacement", f"{label} admits new post-withdrawal organisms; primary units cannot be replaced by survivors or newcomers.")
        for unit_id in sorted(new):
            new_seen[unit_id] = new_seen.get(unit_id, 0) + 1
            unit = unit_map.get(unit_id)
            if unit is None:
                continue
            required_entry = unit["entry_time"] if domain == D1 else start_boundary
            if required_entry != record["start_time"]:
                issues.add("entrant_time_origin_mismatch", f"{label} organism {unit_id} entry does not match its interval/native survival origin.")
        phase_origin_outcomes = set()
        primary_boundary_censors = set()
        for field, category in category_fields.items():
            for unit_id in sorted(exits_by_category[field]):
                exit_seen[unit_id] = exit_seen.get(unit_id, 0) + 1
                disposition = dispositions[unit_id]
                event_time = disposition["event_time"]
                primary_censor_before_later_outcome = (
                    domain == D1 and category == "censor" and event_time is not None
                    and event_time > final_boundary and record["end_time"] == final_boundary
                )
                pre_origin_terminal_outcome = (
                    domain == D5 and position == 0 and record["start_time"] == start_boundary
                    and event_time is not None and event_time <= start_boundary
                )
                if disposition["terminal_category"] != category and not primary_censor_before_later_outcome:
                    issues.add(("censor_death_destructive_misclassification" if category in {"censor", "death", "destructive_sampling"} else "risk_disposition_mismatch"), f"{label} organism {unit_id} interval category {category} contradicts its authoritative disposition {disposition['terminal_category']}.")
                if primary_censor_before_later_outcome:
                    # The primary administrative censor is phase-bounded; every supported
                    # later authoritative outcome remains in the D5 ITT mirror.
                    primary_boundary_censors.add(unit_id)
                    continue
                if pre_origin_terminal_outcome:
                    # A D5-origin entrant can carry an already observed pre-cessation
                    # outcome. This preserves ITT accounting without post-cessation exposure.
                    phase_origin_outcomes.add(unit_id)
                    continue
                if category == "censor" and disposition["censor_kind"] == "administrative":
                    if record["end_time"] != final_boundary or event_time is None or event_time < final_boundary:
                        issues.add("premature_or_unbounded_administrative_censor", f"{label} administrative censor for {unit_id} does not reconcile last-known-alive to the exact scope horizon.")
                elif event_time is None or not record["start_time"] <= event_time <= record["end_time"]:
                    issues.add("terminal_event_outside_risk_interval", f"{label} organism {unit_id} terminal event does not reconcile to its risk interval.")
        previous_next = next_risk
        accounting_rows.append({
            "interval_id": record["interval_id"], "arm_id": arm_id, "stratum_id": stratum_id,
            "start_time": record["start_time"], "end_time": record["end_time"],
            "prior_risk_n": len(prior), "new_entrant_n": len(new), "next_risk_n": len(next_risk),
            "death_n": len(record["death_unit_ids"]), "censor_n": len(record["censor_unit_ids"]),
            "destructive_sampling_n": len(record["destructive_sampling_unit_ids"]),
            "valid_exclusion_n": len(record["valid_exclusion_unit_ids"]), "loss_n": len(record["loss_unit_ids"]),
            "unknown_n": len(record["unknown_unit_ids"]), "conserved": prior | new == next_risk | all_exits,
            "phase_origin_outcome_unit_ids": sorted(phase_origin_outcomes),
            "primary_boundary_censor_before_later_outcome_unit_ids": sorted(primary_boundary_censors),
        })
    if previous_next:
        issues.add("terminal_risk_set_not_closed", f"{label} leaves an unreconciled final risk set; right censoring must be explicit at the horizon.")
    for unit_id in sorted(expected):
        if new_seen.get(unit_id, 0) != 1 or exit_seen.get(unit_id, 0) != 1:
            issues.add("allocated_survival_unit_not_conserved", f"{label} organism {unit_id} does not appear exactly once as entrant and terminal/risk-set exit.")
            gaps.add({"arm_id": arm_id, "stratum_id": stratum_id, "unit_id": unit_id, "code": "survival_conservation_gap"})
    if domain == D5:
        for record in records:
            source = indexes["risk_by_index"].get((D1, arm_id, stratum_id, record["interval_index"]))
            if source is None or source["interval_id"] != record["mirrors_interval_id"]:
                issues.add("withdrawal_survival_mirror_mismatch", f"{label} interval {record['interval_id']} does not mirror the primary survival interval role and index.")
    return accounting_rows


def _pathology_record_issues(
    record: Mapping[str, Any], unit: Mapping[str, Any], disposition: Mapping[str, Any],
    assay: Mapping[str, Any], assays: Mapping[str, Mapping[str, Any]], protocol: Mapping[str, Any],
    qc_by_identity: Mapping[tuple[str, str], Mapping[str, Any]], model_class: str,
) -> list[tuple[str, str]]:
    label = f"Pathology {record['pathology_id']}"
    issues = _qc_issues(assay, qc_by_identity)
    if (
        record["provenance"]["record_kind"] != "measured" or unit["provenance"]["record_kind"] != "measured"
        or assay["provenance"]["record_kind"] != "measured" or not record["direct_empirical"]
        or not record["direct_measurement"] or not assay["direct_empirical"] or not assay["direct_measurement"]
    ):
        issues.append(("nonmeasured_pathology_provenance", f"{label} lacks direct measured provenance at every contributing level."))
    status = record["status"]
    measured = status == "measured"
    competing = status.startswith("competing_")
    if not measured and not competing:
        issues.append(("pathology_ascertainment_incomplete", f"{label} native ascertainment is {status}, not a measured or explicit competing-outcome record."))
    if not record["status_reason"] and not measured:
        issues.append(("missing_pathology_status_reason", f"{label} nonmeasured/competing ascertainment requires an explicit native reason."))
    if record["actual_time"] != record["scheduled_time"]:
        issues.append(("pathology_time_mismatch", f"{label} actual collection/accounting time differs from exact scheduled collection."))
    event_time = disposition["event_time"]
    if competing:
        expected = {
            "death": "competing_death", "destructive_sampling": "competing_destructive_sampling", "loss": "competing_loss",
        }.get(disposition["terminal_category"])
        if disposition["terminal_category"] == "censor" and disposition["censor_kind"] == "scheduled_sacrifice":
            expected = "competing_destructive_sampling"
        if (
            record["domain"] != D5 or expected != status or event_time is None
            or record["scheduled_time"] < event_time
        ):
            issues.append(("invalid_pathology_competing_outcome", f"{label} competing pathology does not match the authoritative terminal disposition and exact post-withdrawal horizon."))
    elif measured and record["domain"] == D5 and event_time is not None and record["actual_time"] > event_time:
        issues.append(("pathology_after_terminal_disposition", f"{label} measured post-withdrawal pathology occurs after the organism's authoritative terminal disposition."))

    if measured:
        if record["native_ascertainment_denominator"] != 1 or record["within_unit_joint_morbidity_status"] != "measured":
            issues.append(("native_ascertainment_or_joint_morbidity_gap", f"{label} lacks within-unit native denominator=1 joint-morbidity ascertainment; cross-subset stitching is not allowed."))
    elif competing:
        if record["native_ascertainment_denominator"] is not None or record["within_unit_joint_morbidity_status"] != status:
            issues.append(("competing_pathology_denominator_laundering", f"{label} competing pathology must retain null denominator and matching joint-morbidity competing status."))

    expected_diseases = set(protocol["prespecified_disease_ids"])
    actual_diseases = [item["disease_id"] for item in record["disease_findings"]]
    if len(actual_diseases) != len(set(actual_diseases)) or set(actual_diseases) != expected_diseases:
        issues.append(("prespecified_disease_coverage_mismatch", f"{label} must ascertain every prespecified disease exactly once within the same organism; cross-subset multimorbidity is invalid."))
    attained = record["attained_age"]
    if attained is None:
        issues.append(("attained_age_mismatch", f"{label} attained age is missing."))
    elif competing and disposition["event_age"] is not None and attained != disposition["event_age"]:
        issues.append(("competing_attained_age_mismatch", f"{label} competing pathology must retain the authoritative terminal attained age, not a hypothetical post-death age."))
    elif measured and record["domain"] == D5 and not _exact_sum_equal(
        [(attained, 1)], [(unit["entry_age"], 1), (record["scheduled_time"], 1)]
    ):
        issues.append(("attained_age_mismatch", f"{label} post-withdrawal attained age does not exactly equal entry age plus native post-withdrawal time."))
    elif measured and record["domain"] == D4 and disposition["event_age"] is not None and attained != disposition["event_age"]:
        issues.append(("attained_age_mismatch", f"{label} attained age contradicts the authoritative terminal disposition."))

    for disease in record["disease_findings"]:
        disease_assay = assays.get(disease["assay_id"])
        if disease_assay is None or disease_assay["domain"] != record["domain"] or disease_assay["kind"] != "prespecified_disease_onset_native_assay":
            issues.append(("disease_onset_assay_mismatch", f"{label} disease {disease['disease_id']} is not bound to its native prespecified disease-onset assay."))
        else:
            issues.extend(_qc_issues(disease_assay, qc_by_identity))
            if disease_assay["provenance"]["record_kind"] != "measured" or not disease_assay["direct_empirical"] or not disease_assay["direct_measurement"]:
                issues.append(("indirect_disease_onset_assay", f"{label} disease {disease['disease_id']} onset assay lacks direct measured provenance."))
        if disease["collection_mode"] != record["collection_mode"]:
            issues.append(("disease_collection_role_mismatch", f"{label} disease {disease['disease_id']} collection role differs from its native record."))
        onset = disease["onset_detection_age"]
        if measured:
            if disease["status"] not in ("measured_present", "measured_absent"):
                issues.append(("disease_ascertainment_incomplete", f"{label} disease {disease['disease_id']} remains {disease['status']}, not measured presence/absence."))
            if disease["status"] == "measured_present" and onset is None:
                issues.append(("positive_disease_onset_missing", f"{label} positive disease {disease['disease_id']} lacks exact onset/detection age."))
            if disease["status"] == "measured_absent" and onset is not None:
                issues.append(("absent_disease_onset_fabrication", f"{label} measured-absent disease {disease['disease_id']} cannot acquire a positive onset age."))
            if onset is not None and (attained is None or onset > attained):
                issues.append(("disease_onset_after_attained_age", f"{label} disease {disease['disease_id']} onset/detection exceeds attained/terminal age."))
        elif competing and (disease["status"] != "not_assessed" or onset is not None):
            issues.append(("competing_disease_finding_laundering", f"{label} competing disease {disease['disease_id']} must remain not_assessed with null onset, not a new post-terminal finding."))
        if onset is not None and onset > protocol["late_life_window_end"]:
            issues.append(("outside_declared_late_life_window", f"{label} disease {disease['disease_id']} onset exceeds the matched late-life window."))

    expected_kinds = set(protocol["target_organ_kinds"])
    actual_kinds = [organ["organ_kind"] for organ in record["organs"]]
    if len(actual_kinds) != len(set(actual_kinds)) or set(actual_kinds) != expected_kinds:
        issues.append(("protocol_organ_coverage_mismatch", f"{label} does not cover every prespecified target organ exactly once, including protocol multi-organ safety targets."))
    for organ in record["organs"]:
        if organ["collection_mode"] != record["collection_mode"]:
            issues.append(("organ_collection_role_mismatch", f"{label} organ {organ['organ_id']} collection role differs from the native record."))
        onset = organ["onset_detection_age"]
        if measured:
            if organ["status"] != "measured":
                issues.append(("unknown_or_missing_tissue", f"{label} organ {organ['organ_id']} is {organ['status']}; unknown/autolysis/missing tissue is not absence."))
            if organ["status"] == "measured" and onset is None:
                issues.append(("missing_onset_detection_age", f"{label} organ {organ['organ_id']} lacks exact onset/detection age, even for a measured negative finding."))
            if onset is not None and (attained is None or onset > attained):
                issues.append(("organ_detection_after_attained_age", f"{label} organ {organ['organ_id']} detection exceeds attained/terminal age."))
        elif competing and (organ["status"] != "not_assessed" or onset is not None):
            issues.append(("competing_organ_finding_laundering", f"{label} competing organ {organ['organ_id']} must remain not_assessed with null onset."))
        if onset is not None and onset > protocol["late_life_window_end"]:
            issues.append(("outside_declared_late_life_window", f"{label} organ {organ['organ_id']} onset exceeds the matched late-life window."))
    if measured and record["domain"] == D5 and any(
        organ["onset_detection_age"] != attained for organ in record["organs"] if organ["status"] == "measured"
    ):
        issues.append(("late_detection_age_mismatch", f"{label} measured late organ detection ages do not match the exact attained collection age."))
    if attained is not None and (
        attained < protocol["late_life_window_start"] or attained > protocol["late_life_window_end"]
    ):
        issues.append(("outside_declared_late_life_window", f"{label} attained age is outside the exact matched late-life protocol window; earlier onset remains retained when attained-age collection is inside the window."))
    if model_class == "animal":
        review = record["animal_review"]
        if any(review[field] is not True for field in ("complete_nonexcluded_itt_necropsy", "blinded", "qualified", "site_specific")):
            issues.append(("incomplete_or_unblinded_necropsy_review", f"{label} lacks complete nonexcluded ITT, blinded, qualified, site-specific animal review including early deaths/terminal cohorts."))
        if any(review[field] is not False for field in ("selective_necropsy", "autolysis_or_missing_tissue", "unavailable_adjudication")):
            issues.append(("selective_or_unevaluable_necropsy", f"{label} selective necropsy/autolysis/missing tissue/unavailable adjudication remains a blocker, not absence."))
    else:
        review = record["human_review"]
        mode_field = {
            "clinical": "clinical_ascertainment", "registry": "registry_ascertainment",
            "clinical_tissue": "clinical_tissue_ascertainment", "independent_death_specialty": "independent_death_specialty_adjudication",
        }[record["collection_mode"]]
        if not review[mode_field]:
            issues.append(("missing_human_ascertainment", f"{label} lacks native human {mode_field}; no animal procedure can be fabricated to fill it."))
    cause = record["cause"]
    if disposition["terminal_category"] == "death":
        if model_class == "human" and cause["adjudication_status"] == "adjudicated" and not record["human_review"]["independent_death_specialty_adjudication"]:
            issues.append(("missing_independent_death_adjudication", f"{label} human death cause lacks independent death-specialty adjudication."))
        if cause["adjudication_status"] != "adjudicated":
            issues.append(("unknown_cause_of_death", f"{label} death cause remains {cause['adjudication_status']}; unknown/unavailable adjudication is not absence."))
        if any(cause[field] is None for field in ("underlying", "contributing", "immediate", "humane_endpoint_context")):
            issues.append(("incomplete_cause_context", f"{label} death lacks underlying/contributing/immediate/humane-endpoint context or explicit native text."))
    elif cause["adjudication_status"] != "not_applicable" or any(cause[field] is not None for field in ("underlying", "contributing", "immediate", "humane_endpoint_context")):
        issues.append(("cause_erasure_or_fabrication", f"{label} nondeath record cannot fabricate or erase cause-of-death context."))
    return issues


def _pathology_issues(
    domain: str, scope: tuple[str, str, str | None], registries: Mapping[str, Any], indexes: Mapping[str, Any],
    issues: _Issues, gaps: _Gaps, budget: _WorkBudget,
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    arm_id, stratum_id, _ = scope
    expected = {
        item["unit_id"] for item in indexes["units_by_arm_stratum"].get((arm_id, stratum_id), []) if item["allocated"]
    }
    withdrawal = registries["withdrawal_design"]
    times = [Decimal(0)] if domain == D4 else withdrawal["post_withdrawal_times"]
    budget.charge_required(domain, len(expected) * len(times))
    unit_map = indexes["units"]
    dispositions = indexes["dispositions"]
    assays = indexes["assays"]
    qc_by_identity = indexes["qc"]
    rows = []
    measured_ids, late_harm_ids = [], []
    for unit_id in sorted(expected):
        for time in times:
            matches = indexes["pathology_by_key"].get((domain, unit_id, time), [])
            if len(matches) != 1:
                code = "missing_pathology_record" if not matches else "duplicate_pathology_record"
                issues.add(code, f"{domain} organism {unit_id} has {len(matches)} pathology records at {time}; early deaths, terminal cohorts, and late mirrors cannot be omitted.")
                gaps.add({"unit_id": unit_id, "time": time, "code": code})
                continue
            record = matches[0]
            record_issues = _pathology_record_issues(
                record, unit_map[unit_id], dispositions[unit_id], assays[record["assay_id"]], assays,
                registries["pathology_protocol"], qc_by_identity, registries["model_class"],
            )
            issues.extend(record_issues)
            if not record_issues and record["status"] == "measured":
                measured_ids.append(record["pathology_id"])
                if any(organ["finding_class"] == "worse_or_increased_pathology" for organ in record["organs"]):
                    late_harm_ids.append(record["pathology_id"])
            rows.append({
                "pathology_id": record["pathology_id"], "unit_id": unit_id, "time": time,
                "eligible": not record_issues and record["status"] == "measured",
                "record_complete": not record_issues,
                "status": record["status"], "blocking_codes": sorted({code for code, _ in record_issues}),
            })
    return rows, sorted(measured_ids), sorted(late_harm_ids)


def _component_map(components: Mapping[tuple[str, str], dict[str, set[str]]]) -> dict[str, str]:
    return {
        unit_id: component_id
        for groups in components.values() for component_id, unit_ids in groups.items() for unit_id in unit_ids
    }


def _challenge_issues(
    challenge: Mapping[str, Any], registries: Mapping[str, Any], issues: _Issues,
    indexes: Mapping[str, Any] | None = None,
) -> None:
    label = f"Challenge {challenge['challenge_id']}"
    fields = ("treated_sham_arm_id", "treated_challenge_arm_id", "comparator_sham_arm_id", "comparator_challenge_arm_id")
    cells = [challenge[field] for field in fields]
    if challenge["design_class"] == "observational" and registries["model_class"] == "human":
        issues.add("human_observational_not_native_challenge_recovery", f"{label} human observational records cannot claim challenge recovery without a native challenge design; no sham is fabricated.")
    if challenge["design_class"] == "experimental" and (any(cell is None for cell in cells) or len(set(cells)) != 4):
        issues.add("challenge_factorial_cells_missing", f"{label} requires distinct comparator+sham, comparator+challenge, treated+sham, and treated+challenge cells.")
    if challenge["baseline_time"] != 0 or challenge["acute_time"] <= challenge["baseline_time"]:
        issues.add("challenge_baseline_acute_time_invalid", f"{label} baseline/acute times are invalid.")
    if challenge["acute_time"] > challenge["duration"] or challenge["final_recovery_horizon"] > registries["maximum_primary_followup"]:
        issues.add("challenge_outside_declared_native_horizon", f"{label} acute response exceeds challenge duration or final recovery exceeds the maximum primary follow-up boundary.")
    if (
        len(challenge["recovery_times"]) < 2 or not challenge["recovery_times"]
        or challenge["recovery_times"][-1] != challenge["final_recovery_horizon"]
        or any(time <= challenge["acute_time"] for time in challenge["recovery_times"])
    ):
        issues.add("challenge_recovery_horizon_invalid", f"{label} requires at least two recovery assessments after acute response, including its exact final horizon; acute nadir is not recovery.")
    arms = indexes["arms"] if indexes is not None else {item["arm_id"]: item for item in registries["arms"]}
    expected = (
        ("treated_sham_arm_id", "treated", "sham"),
        ("treated_challenge_arm_id", "treated", "challenge"),
        ("comparator_sham_arm_id", "comparator", "sham"),
        ("comparator_challenge_arm_id", "comparator", "challenge"),
    )
    for field, role, condition in expected:
        arm_id = challenge[field]
        if arm_id is None:
            continue
        if arms[arm_id]["role"] != role:
            issues.add("challenge_factorial_role_mismatch", f"{label} {field} does not have required {role} role.")
        members = (
            indexes["challenge_units"].get((challenge["challenge_id"], arm_id), []) if indexes is not None
            else [item for item in registries["independent_units"] if item["arm_id"] == arm_id]
        )
        if any(
            unit["challenge_id"] != challenge["challenge_id"] or unit["challenge_condition"] != condition
            or unit["stratum_id"] != challenge["stratum_id"] or unit["challenge_run_id"] not in challenge["run_ids"]
            for unit in members
        ):
            issues.add("challenge_cell_identity_or_run_mismatch", f"{label} {field} members do not preserve exact challenge condition/stratum/run.")


def _withdrawal_issues(registries: Mapping[str, Any], applicability: Mapping[str, Any], issues: _Issues) -> None:
    withdrawal = registries["withdrawal_design"]
    if withdrawal is None:
        issues.add("missing_withdrawal_design", "D5 is applicable but actual final administration/cessation and post-withdrawal design are absent.")
        return
    times = withdrawal["post_withdrawal_times"]
    if (
        withdrawal["actual_final_administration_time"] > withdrawal["cessation_time"]
        or withdrawal["cessation_time"] < withdrawal["maximum_primary_followup_boundary"]
        or len(times) < 2 or not times or times[-1] != withdrawal["final_horizon"]
        or any(time <= withdrawal["cessation_time"] or time <= withdrawal["maximum_primary_followup_boundary"] for time in times)
    ):
        issues.add("withdrawal_washout_or_horizon_invalid", "D5 requires actual final administration/cessation, positive washout after the maximum primary boundary, at least two later times, and an exact final horizon with none beyond.")
    if withdrawal["ongoing_exposure_expression"] in ("unknown", "not_applicable"):
        issues.add("ongoing_exposure_expression_unknown", "D5 ongoing exposure/expression remains unknown or inadequately declared and cannot be conflated with administration cessation.")
    comparator_ids = {
        item["arm_id"] for item in registries["arms"]
        if item["role"] == "comparator" and item["arm_id"] in applicability["arm_ids"]
    }
    if set(withdrawal["control_scope_ids"]) != comparator_ids:
        issues.add("withdrawal_control_scope_mismatch", "D5 sham/vehicle/vector/editor-null withdrawal controls as applicable must exactly mirror every selected comparator scope.")


def _domain_gate(
    domain: str, document: Mapping[str, Any], registries: Mapping[str, Any], indexes: Mapping[str, Any],
    components: Mapping[tuple[str, str], dict[str, set[str]]], independence_issue_codes: set[str],
    observation_issue_map: Mapping[str, list[tuple[str, str]]], budget: _WorkBudget,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    key = DOMAIN_LEDGER_KEYS[domain]
    entry = registries["evidence_ledger"][key]
    applicability = _applicability(document, domain)
    domain_requirements = indexes["domain_requirements"][domain]
    domain_observations = indexes["domain_observations"][domain]
    domain_pathology = indexes["domain_pathology"][domain]
    domain_risk = indexes["domain_risk"][domain]
    domain_assays = indexes["domain_assays"][domain]
    domain_assay_kinds = {item["kind"] for item in domain_assays}
    domain_qc = indexes["domain_qc"][domain]
    populated = bool(domain_requirements or domain_observations or domain_pathology or domain_risk or domain_assays or domain_qc)
    if not applicability["applicable"]:
        challenge_bearing = domain == D3 and (
            bool(registries["challenges"])
            or any(item["challenge_id"] is not None or item["challenge_condition"] != "not_applicable" or item["challenge_run_id"] is not None for item in registries["independent_units"])
            or any(item["challenge_id"] is not None for item in registries["pathology_records"])
        )
        extra = bool(domain_pathology or domain_risk or challenge_bearing or (domain == D5 and registries["withdrawal_design"] is not None))
        conflict = populated or extra
        reason = "Populated requirements/observations/pathology/risk/assays/QC/mirrors/challenge identities/withdrawal records conflict with prospective not_applicable rationale; N/A cannot launder native evidence."
        gate = {
            "domain": domain, "applicable": False,
            "evidence_status": "insufficient" if conflict else "not_applicable",
            "gate_passed_for_research_evidence": False,
            "blocking_codes": ["populated_domain_marked_not_applicable"] if conflict else [],
            "blocking_reasons": [reason] if conflict else [], "applicability": applicability,
            "limitations": entry["limitations"],
        }
        if conflict:
            budget.charge_blocking(1)
        return gate, _empty_summary(), {"required_combinations": 0, "candidate_scopes": 0, "blocking_reasons": len(gate["blocking_reasons"])}

    base_cardinality = len(applicability["arm_ids"]) * len(applicability["stratum_ids"])
    challenge_cardinality = base_cardinality * len(applicability["challenge_ids"])
    cardinality = challenge_cardinality if domain == D3 else base_cardinality + challenge_cardinality if domain == D5 and "D3" in applicability["durable_domain_codes"] else base_cardinality
    budget.charge_candidates(domain, cardinality)
    scopes = sorted(_scope_product(applicability, domain), key=_canonical_json)
    issues, gaps = _Issues(budget), _Gaps()
    _base_issues(entry, domain, document["provenance"]["record_kind"], issues)
    for code in sorted(independence_issue_codes):
        issues.add(code, f"{domain} exact-stratum cross-arm housing/husbandry/run or multi-batch arm aliasing fails closed without n inflation.")
    for registry_name in (
        "strata", "arms", "assignment_components", "independent_units", "challenges",
        "requirements", "assays", "source_aggregates",
    ):
        for item in registries[registry_name]:
            if item["provenance"]["record_kind"] != "measured":
                issues.add("nonmeasured_contributing_registry", f"{domain} {registry_name} record provenance is not measured at its contributing level.")
    if registries["pathology_protocol"]["provenance"]["record_kind"] != "measured":
        issues.add("nonmeasured_pathology_protocol", f"{domain} pathology protocol provenance is not measured.")
    if domain in (D4, D5) and (
        not registries["pathology_protocol"]["prespecified_disease_ids"]
        or not registries["pathology_protocol"]["target_organ_kinds"]
        or registries["pathology_protocol"]["late_life_window_start"] >= registries["pathology_protocol"]["late_life_window_end"]
    ):
        issues.add("pathology_protocol_targets_or_window_missing", f"{domain} requires prespecified diseases, target organs, and a positive matched late-life window.")
    if domain == D5 and registries["withdrawal_design"] is not None and registries["withdrawal_design"]["provenance"]["record_kind"] != "measured":
        issues.add("nonmeasured_withdrawal_provenance", "D5 withdrawal design provenance is not measured.")

    arm_map = indexes["arms"]
    disposition_map = indexes["dispositions"]
    component_by_unit = _component_map(components)
    qc_by_identity = indexes["qc"]
    selected_arm_ids = set(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
    if selected_arm_ids != set(applicability["arm_ids"]):
        issues.add("ledger_arm_scope_mismatch", f"{domain} ledger treated/comparator arms do not exactly preserve its declared native scope.")
    for arm_id in applicability["arm_ids"]:
        if arm_id not in arm_map:
            issues.add("orphan_arm_scope", f"{domain} references undeclared arm {arm_id}.")
    if set(entry["required_requirement_ids"]) != {item["requirement_id"] for item in domain_requirements}:
        issues.add("unselected_or_missing_requirement", f"{domain} every declared requirement must remain gate-selected; mandatory roles/scopes cannot be deleted.")
    for requirement in domain_requirements:
        if not requirement["prespecified"]:
            issues.add("requirement_not_prespecified", f"{domain} selected requirement {requirement['requirement_id']} is not prespecified, including exact D5 mirror preservation.")
    for assay in registries["assays"]:
        if assay["domain"] == domain:
            issues.extend(_qc_issues(assay, qc_by_identity))
            if assay["provenance"]["record_kind"] != "measured" or not assay["direct_empirical"] or not assay["direct_measurement"] or not assay["matrix_appropriate"]:
                issues.add("invalid_native_assay", f"{domain} assay {assay['assay_id']} lacks direct measured matrix-appropriate provenance.")

    if domain == D3:
        allocated_scopes = {
            (arm_id, challenge["stratum_id"], challenge["challenge_id"])
            for challenge in registries["challenges"]
            for arm_id in (
                challenge["treated_sham_arm_id"], challenge["treated_challenge_arm_id"],
                challenge["comparator_sham_arm_id"], challenge["comparator_challenge_arm_id"],
            ) if arm_id is not None
        }
    else:
        allocated_scopes = {
            (arm_id, stratum_id, None)
            for (arm_id, stratum_id), scope_units in indexes["units_by_arm_stratum"].items()
            if any(item["allocated"] for item in scope_units)
        }
    omitted_scopes = allocated_scopes - set(scopes)
    if omitted_scopes:
        issues.add("allocated_unit_scope_omitted", f"{domain} omits allocated native scopes {sorted(omitted_scopes, key=_canonical_json)}; other allocated organisms cannot be deleted by domain selection.")
    for stratum_id in applicability["stratum_ids"]:
        arms_here = [arm_map[arm_id] for arm_id in applicability["arm_ids"] if arm_id in arm_map]
        treated = [item for item in arms_here if item["role"] == "treated"]
        comparators = [item for item in arms_here if item["role"] == "comparator" and item["control_kind"] in NEGATIVE_CONTROL_KINDS]
        if not treated or not comparators:
            issues.add("missing_within_stratum_control", f"{domain} stratum {stratum_id} lacks treated and matched negative-control arms within the exact same stratum; young/positive-hazard references are supplemental only.")
        actual_control_kinds = {item["control_kind"] for item in comparators}
        missing_control_kinds = set(document["research_scope"]["required_control_kinds"]) - actual_control_kinds
        if missing_control_kinds:
            issues.add("missing_required_control_kind", f"{domain} stratum {stratum_id} lacks required within-stratum control kinds {sorted(missing_control_kinds)}.")
    for challenge in registries["challenges"]:
        if challenge["challenge_id"] in applicability["challenge_ids"]:
            _challenge_issues(challenge, registries, issues, indexes)
    if domain == D5:
        for durable_code in applicability["durable_domain_codes"]:
            if not document["research_scope"]["domain_applicability"][durable_code]["applicable"]:
                issues.add("withdrawal_mirror_source_not_applicable", f"D5 durable source {durable_code} is marked not_applicable; mirrors cannot invent a primary native scope.")
        _withdrawal_issues(registries, applicability, issues)

    final_allowed_time = registries["maximum_primary_followup"]
    if registries["withdrawal_design"] is not None:
        final_allowed_time = registries["withdrawal_design"]["final_horizon"]
    for unit in registries["independent_units"]:
        if unit["arm_id"] in applicability["arm_ids"] and unit["stratum_id"] in applicability["stratum_ids"]:
            issues.extend(_unit_disposition_issues(unit, disposition_map[unit["unit_id"]], final_allowed_time))

    requirement_rows, common_map, cohort_rows = [], [], []
    eligible_by_requirement: dict[str, set[str]] = {}
    used_observation_ids = set()
    used_pathology_ids = set()
    used_risk_ids = set()
    required_combinations = 0
    durable_source_ids = {
        item["requirement_id"] for item in registries["requirements"]
        if domain == D5 and item["domain"] in {DOMAIN_BY_CODE[code] for code in applicability["durable_domain_codes"]}
    }
    for scope in scopes:
        arm_id, stratum_id, challenge_id = scope
        unit_key = (arm_id, stratum_id, challenge_id) if domain == D3 or domain == D5 and challenge_id is not None else (arm_id, stratum_id)
        scoped_units = [
            item for item in indexes["units_by_arm_stratum_challenge" if len(unit_key) == 3 else "units_by_arm_stratum"].get(unit_key, [])
            if item["allocated"]
        ]
        scoped_ids = {item["unit_id"] for item in scoped_units}
        groups = components.get((arm_id, stratum_id), {})
        if len(scoped_ids) < 2 or len(groups) < 2:
            issues.add("insufficient_independent_organisms_or_components", f"{domain} scope {scope} has {len(scoped_ids)} organisms in {len(groups)} independent assignment/husbandry components; two of each is only a completeness floor, never power.")
        cohort_rows.append({
            "arm_id": arm_id, "stratum_id": stratum_id, "challenge_id": challenge_id,
            **_disposition_counts(sorted(scoped_ids), disposition_map),
            "independent_component_n": len(groups), "minimum_required_independent_components": 2,
            "completeness_floor_is_not_power": True,
        })
        scoped_requirements = indexes["requirements_by_key"].get((domain, arm_id, stratum_id, challenge_id), [])
        if domain in (D1, D2, D3, D4):
            actual_roles = {item["role"] for item in scoped_requirements}
            missing_roles = REQUIRED_ROLES[domain] - actual_roles
            if missing_roles:
                issues.add("mandatory_native_role_missing", f"{domain} scope {scope} lacks mandatory roles {sorted(missing_roles)}; proxies and source aggregates cannot substitute.")
            expected_ids = {
                f"{role}_native_assay" for role in REQUIRED_ROLES[domain]
            }
            if not expected_ids.issubset(domain_assay_kinds):
                issues.add("mandatory_native_assay_missing", f"{domain} scope {scope} lacks a direct native assay for every mandatory role.")
        else:
            source_ids = durable_source_ids
            mirrored_ids = {item["mirrors_requirement_id"] for item in scoped_requirements}
            if not source_ids.issubset({item["mirrors_requirement_id"] for item in domain_requirements}):
                issues.add("withdrawal_requirement_mirror_missing", f"{domain} mandatory D1/D4 and every declared durable-benefit D2/D3 requirement must have an exact mirror.")
            if any(item["mirrors_requirement_id"] not in source_ids for item in domain_requirements):
                issues.add("undeclared_withdrawal_benefit_mirror", f"{domain} contains mirrors outside declared durable domains; no global N/A or benefit laundering is allowed.")
            if mirrored_ids - source_ids:
                issues.add("scope_withdrawal_mirror_mismatch", f"{domain} scope {scope} mirror identities are inconsistent.")

        if domain == D1 or domain == D5 and challenge_id is None and registries["withdrawal_design"] is not None:
            risk_rows = _risk_issues(domain, scope, registries, indexes, issues, gaps, budget)
            cohort_rows[-1]["risk_interval_accounting"] = risk_rows
            used_risk_ids.update(row["interval_id"] for row in risk_rows)
        pathology_eligible = set()
        if domain == D4 or domain == D5 and challenge_id is None and registries["withdrawal_design"] is not None:
            pathology_rows, measured_pathology, late_harm = _pathology_issues(domain, scope, registries, indexes, issues, gaps, budget)
            required_combinations += len(scoped_ids) * (1 if domain == D4 else len(registries["withdrawal_design"]["post_withdrawal_times"]))
            cohort_rows[-1]["pathology_accounting"] = pathology_rows
            used_pathology_ids.update(row["pathology_id"] for row in pathology_rows)
            pathology_eligible = {row["unit_id"] for row in pathology_rows if row["eligible"]}
            cohort_rows[-1]["measured_pathology_record_ids"] = measured_pathology
            cohort_rows[-1]["measured_late_harm_pathology_record_ids"] = late_harm

        nonexcluded_ids = {
            unit_id for unit_id in scoped_ids if disposition_map[unit_id]["terminal_category"] != "valid_exclusion"
        }
        observation_requirements = [
            item for item in scoped_requirements
            if domain != D4 and not (domain == D5 and item["role"] in REQUIRED_ROLES[D4])
        ]
        for requirement in observation_requirements:
            expected_units = sorted(nonexcluded_ids)
            schedule_count = len(requirement["schedule"])
            combination_count = len(expected_units) * schedule_count
            required_combinations += combination_count
            budget.charge_required(domain, combination_count)
            eligible = set()
            for unit_id in expected_units:
                unit_ok = True
                for schedule_entry in requirement["schedule"]:
                    time = schedule_entry["time"]
                    matches = indexes["observations_by_key"].get(
                        (domain, requirement["requirement_id"], unit_id, time), [],
                    )
                    present, absent, bounds, unknown, measured_eligible = set(), set(), set(), set(), set()
                    if len(matches) != 1:
                        unit_ok = False
                        unknown.add(unit_id)
                        issue_code = "missing_required_observation" if not matches else "duplicate_or_technical_repeat_observation"
                        issues.add(issue_code, f"{domain} requirement {requirement['requirement_id']} organism {unit_id} has {len(matches)} records at exact native time {time}; repeats never inflate organism n.")
                        gaps.add({"requirement_id": requirement["requirement_id"], "unit_id": unit_id, "time": time, "code": issue_code})
                    else:
                        observation = matches[0]
                        used_observation_ids.add(observation["observation_id"])
                        record_issues = observation_issue_map[observation["observation_id"]]
                        issues.extend(record_issues)
                        if record_issues:
                            unit_ok = False
                        if observation["status"] != "measured":
                            unknown.add(unit_id)
                            if not observation["status"].startswith("competing_") or record_issues:
                                unit_ok = False
                        elif observation["detection_status"] == "positive":
                            present.add(unit_id)
                        elif observation["detection_status"] in ("negative", "observed_zero"):
                            absent.add(unit_id)
                        elif observation["detection_status"] in ("below_lod", "below_loq"):
                            bounds.add(unit_id)
                        if not record_issues and observation["status"] == "measured":
                            measured_eligible.add(unit_id)
                        else:
                            unit_ok = False
                    requirement_rows.append({
                        "requirement_id": requirement["requirement_id"], "role": requirement["role"],
                        "arm_id": arm_id, "stratum_id": stratum_id, "challenge_id": challenge_id,
                        "unit_id": unit_id, "independent_component_id": component_by_unit.get(unit_id),
                        "time": time, "phase": schedule_entry["phase"],
                        "measured_positive_unit_ids": sorted(present), "measured_positive_n": len(present),
                        "measured_negative_or_zero_unit_ids": sorted(absent), "measured_negative_or_zero_n": len(absent),
                        "bound_only_unit_ids": sorted(bounds), "bound_only_n": len(bounds),
                        "unknown_missing_or_competing_unit_ids": sorted(unknown), "unknown_missing_or_competing_n": len(unknown),
                        "measured_eligible_unit_ids": sorted(measured_eligible), "measured_eligible_n": len(measured_eligible),
                        "independent_component_floor_is_not_power": True,
                    })
                if unit_ok:
                    eligible.add(unit_id)
            eligible_by_requirement[requirement["requirement_id"]] = eligible
            eligible_components = {component_by_unit.get(unit_id) for unit_id in eligible}
            if len(eligible) < 2 or len(eligible_components) < 2:
                issues.add("requirement_independent_completer_floor", f"{domain} requirement {requirement['requirement_id']} has {len(eligible)} complete organisms in {len(eligible_components)} independent components; at least two of each are required per exact arm/stratum, not power.")

        scope_sets = [
            eligible_by_requirement[item["requirement_id"]] for item in observation_requirements
        ]
        if domain == D4 or domain == D5 and challenge_id is None:
            scope_sets.append(pathology_eligible)
        scope_common = set.intersection(*scope_sets) if scope_sets else set()
        if domain in (D1, D5):
            # Full risk-set conservation issues above fail closed; completer IDs never erase risk/censor outcomes.
            scope_common = set(scope_common)
        if len(scope_common) < 2 or len({component_by_unit.get(unit_id) for unit_id in scope_common}) < 2:
            issues.add("scope_common_completer_floor", f"{domain} scope {scope} has {len(scope_common)} common completer organisms; survivor stitching and proxy substitution cannot manufacture common completeness.")
        for unit_id in sorted(scope_common):
            common_map.append({
                "arm_id": arm_id, "stratum_id": stratum_id, "challenge_id": challenge_id,
                "unit_id": unit_id, "independent_component_id": component_by_unit.get(unit_id),
                "minimum_required_independent_components": 2,
            })
        cohort_rows[-1]["common_completer_unit_ids"] = sorted(scope_common)
        cohort_rows[-1]["common_completer_unit_n"] = len(scope_common)

    declared_completers = set(entry["declared_common_completer_unit_ids"])
    derived_completers = {row["unit_id"] for row in common_map}
    if declared_completers != derived_completers:
        issues.add("declared_common_completer_mismatch", f"{domain} declared common completers do not equal derived within-scope common completers; survivor stitching is not allowed.")
    for observation in domain_observations:
        if observation["observation_id"] not in used_observation_ids:
            issues.add("unselected_observation", f"{domain} observation {observation['observation_id']} is not selected by a required requirement/time scope and cannot be hidden or substituted.")
            issues.extend(observation_issue_map[observation["observation_id"]])
    if used_pathology_ids != {item["pathology_id"] for item in domain_pathology}:
        issues.add("unselected_pathology_record", f"{domain} contains pathology records outside the exact selected native unit/time scope.")
    if used_risk_ids != {item["interval_id"] for item in domain_risk}:
        issues.add("unselected_risk_interval", f"{domain} contains risk intervals outside the exact selected native scope or source aggregates substituted for risk records.")

    final_common = sorted(derived_completers)
    summary = {
        "cohort_accounting": cohort_rows, "requirement_time_accounting": requirement_rows,
        "common_completer_map": common_map,
        "positive_detection_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] == "positive"),
        "negative_detection_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] in ("negative", "observed_zero")),
        "bound_only_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] in ("below_lod", "below_loq")),
        "unknown_missing_conflicting_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["status"] != "measured"),
        "measured_pathology_record_ids": sorted(item["pathology_id"] for item in domain_pathology if item["pathology_id"] in used_pathology_ids),
        "final_common_completer_unit_ids": final_common, "required_combinations": required_combinations,
        "independent_component_floor": 2, "completeness_floor_is_not_power": True, **gaps.payload(),
    }
    status = _gate_status(entry, document["provenance"]["record_kind"], issues, populated)
    if not issues.reasons:
        status = "measured_complete_for_research_evidence"
    gate = {
        "domain": domain, "applicable": True, "evidence_status": status,
        "gate_passed_for_research_evidence": status == "measured_complete_for_research_evidence",
        "blocking_codes": sorted(issues.codes), "blocking_reasons": sorted(issues.reasons),
        "applicability": applicability, "limitations": entry["limitations"],
    }
    return gate, summary, {
        "required_combinations": required_combinations, "candidate_scopes": budget.candidates_by_domain[domain],
        "blocking_reasons": len(gate["blocking_reasons"]),
    }


def _claim_gates() -> dict[str, Any]:
    return {
        key: {
            "status": "not_established_by_this_tool", "claim_supported": False,
            "blocking_reasons": [NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]],
        }
        for key in sorted(READINESS_KEYS)
    }


def _validate_scope_links(document: Mapping[str, Any], registries: Mapping[str, Any]) -> None:
    arm_map = {item["arm_id"]: item for item in registries["arms"]}
    arm_ids = set(arm_map)
    stratum_ids = {item["stratum_id"] for item in registries["strata"]}
    challenge_ids = {item["challenge_id"] for item in registries["challenges"]}
    requirement_ids = {item["requirement_id"] for item in registries["requirements"]}
    for code, applicability in document["research_scope"]["domain_applicability"].items():
        if not set(applicability["arm_ids"]).issubset(arm_ids) or not set(applicability["stratum_ids"]).issubset(stratum_ids) or not set(applicability["challenge_ids"]).issubset(challenge_ids):
            raise ValueError(f"research_scope.domain_applicability.{code} contains an orphan arm, stratum, or challenge")
    applicability = document["research_scope"]["domain_applicability"]
    if "D3" in applicability["D5"]["durable_domain_codes"] and applicability["D5"]["challenge_ids"] != applicability["D3"]["challenge_ids"]:
        raise ValueError("D5 durable-challenge scope must exactly mirror every D3 named challenge")
    for domain, key in DOMAIN_LEDGER_KEYS.items():
        entry = registries["evidence_ledger"][key]
        for arm_id in entry["treated_arm_ids"]:
            if arm_id not in arm_map or arm_map[arm_id]["role"] != "treated":
                raise ValueError(f"evidence_ledger.{key} references an invalid treated arm")
        for arm_id in entry["comparator_arm_ids"]:
            if arm_id not in arm_map or arm_map[arm_id]["role"] != "comparator":
                raise ValueError(f"evidence_ledger.{key} references an invalid comparator arm")
        if any(requirement_id not in requirement_ids for requirement_id in entry["required_requirement_ids"]):
            raise ValueError(f"evidence_ledger.{key} references an orphan requirement")
        if set(entry["declared_common_completer_unit_ids"]) - {item["unit_id"] for item in registries["independent_units"]}:
            raise ValueError(f"evidence_ledger.{key} references orphan common-completer organisms")


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    """Private native builder used by assessment and exact emitted-report validation."""
    document = _mapping(document, "longevity/aging empirical input")
    required_fields = {
        "schema_id", "dataset_id", "scope_id", "species_id", "taxonomic_class", "model_class",
        "intervention", "time_origin", "time_unit", "maximum_primary_followup", "research_scope", "provenance",
        "strata", "arms", "assignment_components", "independent_units", "terminal_dispositions", "risk_intervals",
        "source_aggregates", "challenges", "pathology_protocol", "pathology_records", "withdrawal_design",
        "requirements", "assays", "qc_records", "observations", "evidence_ledger", "limitations",
    }
    _keys(document, required=required_fields, name="longevity/aging empirical input")
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    model_class = _text(document["model_class"], "model_class")
    if model_class not in MODEL_CLASSES:
        raise ValueError("model_class must be human or animal")
    species_id = _text(document["species_id"], "species_id")
    taxonomic_class = _text(document["taxonomic_class"], "taxonomic_class")
    time_origin = _text(document["time_origin"], "time_origin")
    time_unit = _text(document["time_unit"], "time_unit", maximum=100)
    maximum = _decimal(document["maximum_primary_followup"], "maximum_primary_followup", positive=True)

    intervention_raw = _mapping(document["intervention"], "intervention")
    intervention_fields = {"intervention_id", "formulation_id", "editor_used", "vector_used", "payload_used", "description"}
    _keys(intervention_raw, required=intervention_fields, name="intervention")
    intervention = {
        "intervention_id": _text(intervention_raw["intervention_id"], "intervention.intervention_id"),
        "formulation_id": _text(intervention_raw["formulation_id"], "intervention.formulation_id"),
        **{field: _boolean(intervention_raw[field], f"intervention.{field}") for field in ("editor_used", "vector_used", "payload_used")},
        "description": _text(intervention_raw["description"], "intervention.description", maximum=4000),
    }
    scope_raw = _mapping(document["research_scope"], "research_scope")
    _keys(scope_raw, required={"description", "required_control_kinds", "domain_applicability", "rationale"}, name="research_scope")
    controls = _ids(scope_raw["required_control_kinds"], "research_scope.required_control_kinds", maximum=len(CONTROL_KINDS))
    if any(kind not in NEGATIVE_CONTROL_KINDS for kind in controls):
        raise ValueError("research_scope.required_control_kinds may contain only native negative controls")
    required_component_controls = {
        *(("editor_null",) if intervention["editor_used"] else ()),
        *(("vector_only",) if intervention["vector_used"] else ()),
        *(("vehicle",) if intervention["payload_used"] else ()),
    }
    if not required_component_controls.issubset(controls):
        raise ValueError("editor/vector/payload use requires corresponding editor-null/vector-only/vehicle control scopes")
    if not intervention["editor_used"] and "editor_null" in controls or not intervention["vector_used"] and "vector_only" in controls or not intervention["payload_used"] and "vehicle" in controls:
        raise ValueError("control scope cannot invent editor/vector/payload components absent from the intervention")
    research_scope = {
        "description": _text(scope_raw["description"], "research_scope.description", maximum=4000),
        "required_control_kinds": controls,
        "domain_applicability": _normalize_applicability(scope_raw["domain_applicability"]),
        "rationale": _text(scope_raw["rationale"], "research_scope.rationale", maximum=4000),
    }
    provenance = _provenance(document["provenance"], "provenance")
    limitations = _text(document["limitations"], "limitations", maximum=4000)
    scoped = dict(document)
    scoped.update(intervention=intervention, research_scope=research_scope, provenance=provenance)
    registries = _normalize_base_registries(scoped)
    for arm in registries["arms"]:
        if arm["role"] == "treated" and arm["formulation_id"] != intervention["formulation_id"]:
            raise ValueError(f"treated arm {arm['arm_id']} formulation must match the single scoped intervention")
        if arm["role"] == "comparator" and arm["formulation_id"] == intervention["formulation_id"]:
            raise ValueError(f"comparator arm {arm['arm_id']} cannot reuse the active intervention formulation")
    protocol = _normalize_pathology_protocol(document["pathology_protocol"])
    withdrawal = _normalize_withdrawal(document["withdrawal_design"], maximum)
    requirements = _normalize_requirements(document["requirements"])
    assays = _normalize_assays(document["assays"], species_id)
    qc_records = _normalize_qc(document["qc_records"])
    observations = _normalize_observations(document["observations"])
    pathology_records = _normalize_pathology_records(document["pathology_records"])
    ledger = _normalize_ledger(document["evidence_ledger"])
    registries.update(
        pathology_protocol=protocol, pathology_records=pathology_records, withdrawal_design=withdrawal,
        requirements=requirements, assays=assays, qc_records=qc_records, observations=observations,
        evidence_ledger=ledger, maximum_primary_followup=maximum, model_class=model_class,
    )
    _validate_global_ids(registries)
    _validate_cross_references(registries, scoped)
    _validate_scope_links(scoped, registries)

    budget = _WorkBudget()
    indexes = _build_indexes(registries, budget)
    components, independence_issue_codes = _independence_components(
        registries["independent_units"], indexes["units_by_arm_stratum"], indexes["unit_batches"], budget,
    )
    unit_map = indexes["units"]
    disposition_map = indexes["dispositions"]
    requirement_map = indexes["requirements"]
    assay_map = indexes["assays"]
    qc_by_identity = indexes["qc"]
    observation_issue_map = {}
    for observation in observations:
        observation_issue_map[observation["observation_id"]] = _observation_issues(
            observation, requirement_map[observation["requirement_id"]], assay_map[observation["assay_id"]],
            unit_map[observation["unit_id"]], disposition_map[observation["unit_id"]], qc_by_identity,
        )
    gates, summaries, domain_resources = {}, {}, {}
    for domain in EMPIRICAL_DOMAINS:
        gate, summary, resource = _domain_gate(
            domain, scoped, registries, indexes, components, independence_issue_codes, observation_issue_map, budget,
        )
        gates[domain], summaries[domain], domain_resources[domain] = gate, summary, resource

    treated_arm_ids = {item["arm_id"] for item in registries["arms"] if item["role"] == "treated"}
    treated_evidence_present = any(
        unit_map[item["unit_id"]]["arm_id"] in treated_arm_ids and item["status"] == "measured"
        and item["provenance"]["record_kind"] == "measured" and item["direct_empirical"] and item["direct_measurement"]
        for item in observations
    ) or any(
        unit_map[item["unit_id"]]["arm_id"] in treated_arm_ids and item["status"] == "measured"
        and item["provenance"]["record_kind"] == "measured" and item["direct_empirical"] and item["direct_measurement"]
        for item in pathology_records
    )
    applicable_domains = [
        domain for domain in EMPIRICAL_DOMAINS
        if _applicability(scoped, domain)["applicable"]
    ]
    core_scope_declared = all(_applicability(scoped, domain)["applicable"] for domain in CORE_DOMAINS)
    core_scope_blockers = [] if core_scope_declared else ["research_completeness: D1/D2/D4 core applicability is mandatory for overall scoped review; conditional domains cannot replace it."]
    overall_complete, blocking_domains, overall_status = _empirical_core.resolve_overall_completeness(
        EMPIRICAL_DOMAINS,
        applicable_domains,
        gates,
        treated_evidence_present=treated_evidence_present,
        extra_ok=core_scope_declared,
    )
    if not core_scope_declared:
        overall_status = "insufficient"

    observation_assessments = []
    for item in observations:
        record_issues = observation_issue_map[item["observation_id"]]
        observation_assessments.append({
            "observation_id": item["observation_id"], "domain": item["domain"],
            "requirement_id": item["requirement_id"], "assay_id": item["assay_id"], "unit_id": item["unit_id"],
            "scheduled_time": item["scheduled_time"], "actual_time": item["actual_time"], "phase": item["phase"],
            "native_value": item["native_value"], "native_unit": item["native_unit"], "lod": item["lod"], "loq": item["loq"],
            "detection_status": item["detection_status"], "status": item["status"], "status_reason": item["status_reason"],
            "technical_artifact_kind": item["technical_artifact_kind"], "technical_artifact_count": item["technical_artifact_count"],
            "empirical_status": (
                "measured_eligible" if item["status"] == "measured" and not record_issues else
                "explicit_competing_outcome" if item["status"].startswith("competing_") and not record_issues else
                "not_measured_or_ineligible"
            ),
            "record_kind": item["provenance"]["record_kind"],
            "blocking_codes": sorted({code for code, _ in record_issues}),
            "blocking_reasons": sorted(message for _, message in record_issues),
        })
    qc_assessments = [{
        "qc_id": item["qc_id"], "assay_id": item["assay_id"], "component": item["component"],
        "declared_status": item["status"], "record_kind": item["provenance"]["record_kind"],
        "direct_empirical": item["direct_empirical"], "direct_measurement": item["direct_measurement"],
    } for item in qc_records]
    allocation_conservation = []
    for arm in registries["arms"]:
        allocation_conservation.append({
            "arm_id": arm["arm_id"], "enrolled_unit_ids": arm["enrolled_unit_ids"],
            "enrolled_n": len(arm["enrolled_unit_ids"]), "allocated_unit_ids": arm["allocated_unit_ids"],
            "allocated_n": len(arm["allocated_unit_ids"]),
            **_disposition_counts(arm["enrolled_unit_ids"], disposition_map),
        })
    normalized_document = {
        **scoped, **{name: registries[name] for name in (
            "strata", "arms", "assignment_components", "independent_units", "terminal_dispositions", "risk_intervals",
            "source_aggregates", "challenges", "requirements", "assays", "qc_records", "observations", "pathology_records",
        )}, "pathology_protocol": protocol, "withdrawal_design": withdrawal, "evidence_ledger": ledger,
    }
    count_limits = {
        "strata": MAX_STRATA, "arms": MAX_ARMS, "assignment_components": MAX_COMPONENTS,
        "independent_units": MAX_UNITS, "terminal_dispositions": MAX_DISPOSITIONS, "risk_intervals": MAX_RISK_INTERVALS,
        "source_aggregates": MAX_SOURCE_AGGREGATES, "challenges": MAX_CHALLENGES, "pathology_records": MAX_PATHOLOGY_RECORDS,
        "requirements": MAX_REQUIREMENTS, "assays": MAX_ASSAYS, "qc_records": MAX_QC_RECORDS, "observations": MAX_OBSERVATIONS,
    }
    registry_counts = {name: len(registries[name]) for name in count_limits}
    return {
        "schema_id": SCHEMA_ID, "analysis_kind": ANALYSIS_KIND, "research_only": True,
        "dataset_id": _text(document["dataset_id"], "dataset_id"), "scope_id": _text(document["scope_id"], "scope_id"),
        "scope_provenance": "declared_unverified", "scope_authenticated": False,
        "species_id": species_id, "taxonomic_class": taxonomic_class, "model_class": model_class,
        "intervention": intervention, "time_origin": time_origin, "time_unit": time_unit,
        "maximum_primary_followup": maximum, "research_scope": research_scope, "dataset_provenance": provenance,
        "scope": {
            "single_species_taxonomic_model_intervention_time_unit_and_origin": True,
            "declared_research_scope": research_scope["description"],
            "cross_species_progeroid_xenograft_animal_human_or_age_conversion_performed": False,
            "survival_hazard_frailty_recovery_or_composite_model_fitted": False,
        },
        "biological_validation_status": "not_established_by_this_tool",
        **{name: normalized_document[name] for name in (
            "strata", "arms", "assignment_components", "independent_units", "terminal_dispositions", "risk_intervals",
            "source_aggregates", "challenges", "pathology_protocol", "pathology_records", "withdrawal_design",
            "requirements", "assays", "qc_records", "observations", "evidence_ledger",
        )},
        "allocation_conservation": allocation_conservation,
        "observation_assessments": observation_assessments, "qc_assessments": qc_assessments,
        "domain_summaries": summaries, "evidence_gates": gates,
        "research_completeness": {
            "evidence_status": overall_status, "gate_passed_for_research_evidence": overall_complete,
            "all_applicable_native_domains_measured_complete": overall_complete,
            "applicable_domains": applicable_domains, "blocking_domains": blocking_domains,
            "blocking_gate_ids": blocking_domains + ([] if core_scope_declared else ["research_completeness.core_scope"]) + ([] if treated_evidence_present else ["research_completeness.treated_experimental_evidence"]),
            "blocking_reasons": [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]] + core_scope_blockers + (
                [] if treated_evidence_present else ["research_completeness: no genuine treated organism has direct measured native evidence; comparator-only records cannot complete."]
            ),
            "genuine_treated_organisms_and_evidence_present": treated_evidence_present,
            "maximum_positive_claim": "eligible_for_scoped_human_review" if overall_complete else "none",
            "human_review_status": "eligible_for_scoped_human_review" if overall_complete else "not_eligible",
        },
        "biological_and_clinical_claim_gates": _claim_gates(), "readiness": {key: False for key in sorted(READINESS_KEYS)},
        "inference_boundaries": {
            "kaplan_meier_hazard_frailty_recovery_or_composite_model_fitted": False,
            "right_censoring_converted_to_death_or_birth_to_death_lifespan": False,
            "unknown_or_null_treated_as_zero_absence_or_survival": False, "zero_denominator_treated_as_zero_percent": False,
            "technical_repeats_visits_sections_assays_cages_litters_runs_or_sites_inflate_organism_n": False,
            "proxy_or_cross_assay_cross_domain_composite_offset_performed": False,
            "cross_species_progeroid_xenograft_animal_human_or_age_conversion_performed": False,
            "negative_shorter_worse_increased_rebound_or_late_harm_hidden": False,
            "clinical_efficacy_safety_readiness_or_authorization_inferred": False, "declared_provenance_authenticated": False,
        },
        "input_summary": {
            **{f"{name}_count": count for name, count in registry_counts.items()},
            "source_aggregates_sufficient_for_full_survival_distribution": False,
            "technical_artifacts_are_independent_organisms": False,
            "minimum_independent_components_per_arm_stratum": 2, "independence_floor_is_power": False,
        },
        "nonclaims": [
            {"code": code, "status": "not_established_by_this_tool", "claim_supported": False, "blocking_reasons": [NONCLAIMS[code]]}
            for code in sorted(NONCLAIMS)
        ],
        "resource_usage": {
            "input_bytes": {"limit": MAX_INPUT_BYTES, "checked_at_ingestion": True},
            "json_nesting": {"limit": MAX_JSON_NESTING, "checked_at_ingestion": True},
            "json_nodes": {"limit": MAX_JSON_NODES, "checked_at_ingestion": True},
            **{name: {"used": count, "limit": limit} for (name, count), limit in zip(registry_counts.items(), count_limits.values(), strict=True)},
            "observations_per_unit": {"limit": MAX_OBSERVATIONS_PER_UNIT}, "schedule_assessments": {"limit": MAX_SCHEDULE_ASSESSMENTS},
            "required_combinations": {
                "used": budget.required, "limit": MAX_REQUIRED_COMBINATIONS, "by_domain": budget.by_domain,
                "charged_before_required_combination_materialization": True,
            },
            "candidate_scopes": {
                "used": budget.candidates, "limit": MAX_CANDIDATE_SCOPES, "by_domain": budget.candidates_by_domain,
                "charged_before_per_unit_schedule_probes": True,
            },
            "index_work": {"used": budget.index, "limit": MAX_GRAPH_WORK, "charged_before_registry_indexing": True},
            "independence_graph_work": {"used": budget.graph, "limit": MAX_GRAPH_WORK, "charged_before_component_traversal": True},
            "blocking_reasons": {"used": budget.blocking_reasons, "limit": MAX_BLOCKING_REASONS},
            "gaps_retained": {"limit": MAX_GAPS_RETAINED, "per_domain_truncation": True},
            "serialized_output_bytes": {"limit": MAX_OUTPUT_BYTES, "checked_at_encoding": True}, "by_domain": domain_resources,
        },
        "limitations": limitations, "method_limitations": list(LIMITATIONS),
    }


def _verify_wave25_extras(report: Mapping[str, Any]) -> None:
    source_id = "native report"
    ru = report.get("resource_usage")
    if not isinstance(ru, Mapping) or not {
        "input_bytes", "json_nesting", "json_nodes", "observations_per_unit", "schedule_assessments",
        "required_combinations", "candidate_scopes", "index_work", "independence_graph_work",
        "blocking_reasons", "gaps_retained", "serialized_output_bytes", "by_domain",
        *_REPORT_SPEC.registry_fields,
    }.issubset(ru.keys()):
        raise ValueError(f"source {source_id} resource_usage mirrors are inconsistent")
    obs_by_id = {
        o["observation_id"]: o
        for o in report.get("observations", ())
        if isinstance(o, Mapping) and "observation_id" in o
    }
    req_by_id = {
        r["requirement_id"]: r
        for r in report.get("requirements", ())
        if isinstance(r, Mapping) and "requirement_id" in r
    }
    for row in report.get("observation_assessments", ()):
        oid = row.get("observation_id")
        orig = obs_by_id.get(oid)
        if orig is not None:
            no_issues = not row.get("blocking_codes") and not row.get("blocking_reasons")
            if orig.get("status") == "measured" and no_issues and row.get("empirical_status") != "measured_eligible":
                raise ValueError(f"source {source_id} observation_assessments inconsistent")
            if row.get("empirical_status") == "measured_eligible":
                req = req_by_id.get(orig.get("requirement_id"))
                if req is not None:
                    if not any(
                        e.get("phase") == orig.get("phase")
                        and _strict_json.json_exact_equal(orig.get("scheduled_time"), e.get("time"))
                        for e in req.get("schedule", ())
                    ):
                        raise ValueError(f"source {source_id} observation_assessments schedule inconsistent")

    rc = report.get("research_completeness", {})
    gates = report.get("evidence_gates", {})
    summaries = report.get("domain_summaries", {})
    ledger = report.get("evidence_ledger", {})
    dispositions = {
        d["unit_id"]: d
        for d in report.get("terminal_dispositions", ())
        if isinstance(d, Mapping) and "unit_id" in d
    }
    units_by_arm_stratum: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    units_by_arm_stratum_challenge: dict[tuple[str, str, Any], list[Mapping[str, Any]]] = {}
    for u in report.get("independent_units", ()):
        if isinstance(u, Mapping) and u.get("allocated"):
            key = (u.get("arm_id"), u.get("stratum_id"))
            units_by_arm_stratum.setdefault(key, []).append(u)
            units_by_arm_stratum_challenge.setdefault((*key, u.get("challenge_id")), []).append(u)
    reqs_by_key: dict[tuple[str, str, str, Any], list[Mapping[str, Any]]] = {}
    for r in report.get("requirements", ()):
        if isinstance(r, Mapping):
            reqs_by_key.setdefault(
                (r.get("domain"), r.get("arm_id"), r.get("stratum_id"), r.get("challenge_id")), []
            ).append(r)
    risk_by_scope: dict[tuple[str, str, str], list[Mapping[str, Any]]] = {}
    for r in report.get("risk_intervals", ()):
        if isinstance(r, Mapping):
            risk_by_scope.setdefault((r.get("domain"), r.get("arm_id"), r.get("stratum_id")), []).append(r)

    by_domain_ru = ru.get("by_domain", {})
    cand_by_domain_ru = ru.get("candidate_scopes", {}).get("by_domain", {}) if isinstance(ru.get("candidate_scopes"), Mapping) else {}
    req_by_domain_ru = ru.get("required_combinations", {}).get("by_domain", {}) if isinstance(ru.get("required_combinations"), Mapping) else {}

    for domain in EMPIRICAL_DOMAINS:
        app = _applicability(report, domain)
        entry = ledger.get(DOMAIN_LEDGER_KEYS[domain], {})
        gate = gates.get(domain, {})
        summary = summaries.get(domain)
        if not isinstance(summary, Mapping):
            raise ValueError(f"source {source_id} domain_summaries.{domain} inconsistent")
        try:
            if not app["applicable"]:
                expected_cand = 0
                expected_req = 0
                expected_budget_req = 0
                scopes: list[tuple[str, str, str | None]] = []
                scope_meta: list[tuple[tuple[str, str, str | None], set[str], set[str], list[Mapping[str, Any]]]] = []
                expected_rta_len = 0
            else:
                base_card = len(app["arm_ids"]) * len(app["stratum_ids"])
                chal_card = base_card * len(app["challenge_ids"])
                expected_cand = (
                    chal_card if domain == D3
                    else (base_card + chal_card if domain == D5 and "D3" in app["durable_domain_codes"] else base_card)
                )
                scopes = sorted(_scope_product(app, domain), key=_canonical_json)
                expected_req = 0
                expected_budget_req = 0
                expected_rta_len = 0
                scope_meta = []
                withdrawal = report.get("withdrawal_design")
                for scope in scopes:
                    arm_id, stratum_id, challenge_id = scope
                    unit_key = (
                        (arm_id, stratum_id, challenge_id)
                        if (domain == D3 or (domain == D5 and challenge_id is not None))
                        else (arm_id, stratum_id)
                    )
                    scoped_units = (
                        units_by_arm_stratum_challenge if len(unit_key) == 3 else units_by_arm_stratum
                    ).get(unit_key, [])
                    scoped_ids = {u["unit_id"] for u in scoped_units}
                    nonexcluded_ids = {
                        uid for uid in scoped_ids
                        if dispositions[uid]["terminal_category"] != "valid_exclusion"
                    }
                    if domain == D1 or (domain == D5 and challenge_id is None and withdrawal is not None):
                        risk_recs = risk_by_scope.get((domain, arm_id, stratum_id), [])
                        expected_budget_req += max(1, len(scoped_ids)) * max(1, len(risk_recs))
                    if domain == D4 or (domain == D5 and challenge_id is None and withdrawal is not None):
                        path_comb = len(scoped_ids) * (1 if domain == D4 else len(withdrawal["post_withdrawal_times"]))
                        expected_req += path_comb
                        expected_budget_req += path_comb
                    obs_reqs = [
                        r for r in reqs_by_key.get((domain, arm_id, stratum_id, challenge_id), [])
                        if domain != D4 and not (domain == D5 and r["role"] in REQUIRED_ROLES[D4])
                    ]
                    for r in obs_reqs:
                        n_comb = len(nonexcluded_ids) * len(r["schedule"])
                        expected_req += n_comb
                        expected_budget_req += n_comb
                        expected_rta_len += n_comb
                    scope_meta.append((scope, scoped_ids, nonexcluded_ids, obs_reqs))
        except (KeyError, TypeError, AttributeError) as error:
            raise ValueError(f"source {source_id} {domain} scope/summary invariants inconsistent: {error}") from error

        d_ru = by_domain_ru.get(domain, {})
        if (
            not isinstance(d_ru, Mapping)
            or d_ru.get("candidate_scopes") != expected_cand
            or cand_by_domain_ru.get(domain) != expected_cand
            or d_ru.get("required_combinations") != expected_req
            or req_by_domain_ru.get(domain) != expected_budget_req
            or d_ru.get("blocking_reasons") != len(gate.get("blocking_reasons", ()))
        ):
            raise ValueError(f"source {source_id} resource_usage {domain} mirrors inconsistent")

        if summary.get("required_combinations") != expected_req:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.required_combinations inconsistent")

        cohort_rows = summary.get("cohort_accounting")
        if not isinstance(cohort_rows, list) or len(cohort_rows) != len(scopes):
            raise ValueError(f"source {source_id} domain_summaries.{domain}.cohort_accounting inconsistent")
        for cr, (scope, scoped_ids, _nonexcl, _obs_reqs) in zip(cohort_rows, scope_meta):
            arm_id, stratum_id, challenge_id = scope
            if (
                not isinstance(cr, Mapping)
                or cr.get("arm_id") != arm_id
                or cr.get("stratum_id") != stratum_id
                or cr.get("challenge_id") != challenge_id
                or cr.get("unit_ids") != sorted(scoped_ids)
                or cr.get("unit_n") != len(scoped_ids)
            ):
                raise ValueError(f"source {source_id} domain_summaries.{domain}.cohort_accounting scope inconsistent")
            cc_ids = cr.get("common_completer_unit_ids")
            if not isinstance(cc_ids, list) or cr.get("common_completer_unit_n") != len(cc_ids):
                raise ValueError(f"source {source_id} domain_summaries.{domain}.cohort_accounting completer count inconsistent")
            if gate.get("gate_passed_for_research_evidence") and len(cc_ids) < 2:
                raise ValueError(f"source {source_id} domain_summaries.{domain}.cohort_accounting passing completers inconsistent")

        cmap = summary.get("common_completer_map")
        if not isinstance(cmap, list):
            raise ValueError(f"source {source_id} domain_summaries.{domain}.common_completer_map inconsistent")
        expected_cmap_keys = [
            (cr["arm_id"], cr["stratum_id"], cr["challenge_id"], uid)
            for cr in cohort_rows
            for uid in cr["common_completer_unit_ids"]
        ]
        actual_cmap_keys = [
            (r.get("arm_id"), r.get("stratum_id"), r.get("challenge_id"), r.get("unit_id"))
            for r in cmap
            if isinstance(r, Mapping)
        ]
        if len(actual_cmap_keys) != len(cmap) or actual_cmap_keys != expected_cmap_keys:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.common_completer_map inconsistent")
        if gate.get("gate_passed_for_research_evidence") and not cmap:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.common_completer_map empty on passing gate")
        expected_final_units = sorted({uid for _a, _s, _c, uid in expected_cmap_keys})
        if summary.get("final_common_completer_unit_ids") != expected_final_units:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.final_common_completer_unit_ids inconsistent")
        if gate.get("gate_passed_for_research_evidence"):
            if set(entry.get("declared_common_completer_unit_ids", ())) != set(expected_final_units):
                raise ValueError(f"source {source_id} {domain} declared_common_completer_unit_ids inconsistent")

        rta = summary.get("requirement_time_accounting")
        if not isinstance(rta, list) or len(rta) != expected_rta_len:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.requirement_time_accounting inconsistent")
        rta_by_req: dict[str, list[Mapping[str, Any]]] = {}
        for rta_row in rta:
            if not isinstance(rta_row, Mapping) or not isinstance(rta_row.get("requirement_id"), str):
                raise ValueError(f"source {source_id} domain_summaries.{domain}.requirement_time_accounting row inconsistent")
            rta_by_req.setdefault(rta_row["requirement_id"], []).append(rta_row)
        for _scope, _scoped_ids, nonexcluded_ids, obs_reqs in scope_meta:
            for req in obs_reqs:
                rid = req["requirement_id"]
                sched = req.get("schedule", ())
                req_rows = rta_by_req.get(rid, [])
                if len(req_rows) != len(nonexcluded_ids) * len(sched):
                    raise ValueError(f"source {source_id} domain_summaries.{domain}.requirement_time_accounting {rid} count inconsistent")
                if nonexcluded_ids:
                    for sched_entry in sched:
                        matched = sum(
                            1 for row in req_rows
                            if row.get("phase") == sched_entry.get("phase")
                            and _strict_json.json_exact_equal(row.get("time"), sched_entry.get("time"))
                        )
                        if matched != len(nonexcluded_ids):
                            raise ValueError(f"source {source_id} domain_summaries.{domain}.requirement_time_accounting {rid} schedule inconsistent")

    applicable_domains = [
        domain
        for domain in EMPIRICAL_DOMAINS
        if report["research_scope"]["domain_applicability"][
            next(c for c, v in DOMAIN_CODES.items() if v == domain)
        ]["applicable"]
    ]
    if list(rc.get("applicable_domains", ())) != applicable_domains:
        raise ValueError(f"source {source_id} research_completeness.applicable_domains inconsistent")
    blocking_domains = [
        domain
        for domain in EMPIRICAL_DOMAINS
        if gates[domain].get("blocking_reasons")
        or (domain in applicable_domains and not gates[domain].get("gate_passed_for_research_evidence"))
    ]
    if list(rc.get("blocking_domains", ())) != blocking_domains:
        raise ValueError(f"source {source_id} research_completeness.blocking_domains inconsistent")


_REPORT_SPEC = _empirical_core.EmpiricalReportSpec(
    schema_id=SCHEMA_ID,
    label="longevity/aging empirical",
    analysis_kind=ANALYSIS_KIND,
    domains=EMPIRICAL_DOMAINS,
    domain_codes=DOMAIN_CODES,
    domain_ledger_keys=DOMAIN_LEDGER_KEYS,
    required_report_keys={
        "dataset_id", "scope_id", "species_id", "taxonomic_class", "model_class", "intervention", "time_origin",
        "time_unit", "maximum_primary_followup", "research_scope", "dataset_provenance", "strata", "arms",
        "assignment_components", "independent_units", "terminal_dispositions", "risk_intervals", "source_aggregates",
        "challenges", "pathology_protocol", "pathology_records", "withdrawal_design", "requirements", "assays",
        "qc_records", "observations", "evidence_ledger", "limitations", "allocation_conservation",
        "observation_assessments", "qc_assessments", "domain_summaries", "evidence_gates",
        "research_completeness", "biological_and_clinical_claim_gates", "readiness", "nonclaims", "resource_usage",
        "method_limitations",
    },
    registry_fields=(
        "strata", "arms", "assignment_components", "independent_units", "terminal_dispositions", "risk_intervals",
        "source_aggregates", "challenges", "pathology_records", "requirements", "assays", "qc_records", "observations",
    ),
    object_fields=("intervention", "research_scope", "pathology_protocol", "withdrawal_design", "dataset_provenance", "evidence_ledger"),
    input_schema_id=INPUT_SCHEMA_ID,
    input_schema_id_in_report=False,
    claim_keys=tuple(sorted(READINESS_KEYS)),
    nonclaims=NONCLAIMS,
    method_limitations=LIMITATIONS,
    expected_claim_gate_reasons=(NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]),
    era="era_a",
    unit_id_field="unit_id",
    arm_analyzed_units_field=None,
    input_summary_count_keys={
        f"{name}_count": name
        for name in (
            "strata", "arms", "assignment_components", "independent_units", "terminal_dispositions", "risk_intervals",
            "source_aggregates", "challenges", "pathology_records", "requirements", "assays", "qc_records", "observations",
        )
    },
    resource_usage_count_keys={
        name: name
        for name in (
            "strata", "arms", "assignment_components", "independent_units", "terminal_dispositions", "risk_intervals",
            "source_aggregates", "challenges", "pathology_records", "requirements", "assays", "qc_records", "observations",
        )
    },
    limit_keys={
        "strata": "MAX_STRATA",
        "arms": "MAX_ARMS",
        "assignment_components": "MAX_COMPONENTS",
        "independent_units": "MAX_UNITS",
        "terminal_dispositions": "MAX_DISPOSITIONS",
        "risk_intervals": "MAX_RISK_INTERVALS",
        "source_aggregates": "MAX_SOURCE_AGGREGATES",
        "challenges": "MAX_CHALLENGES",
        "pathology_records": "MAX_PATHOLOGY_RECORDS",
        "requirements": "MAX_REQUIREMENTS",
        "assays": "MAX_ASSAYS",
        "qc_records": "MAX_QC_RECORDS",
        "observations": "MAX_OBSERVATIONS",
        "observations_per_unit": "MAX_OBSERVATIONS_PER_UNIT",
        "schedule_assessments": "MAX_SCHEDULE_ASSESSMENTS",
        "required_combinations": "MAX_REQUIRED_COMBINATIONS",
        "candidate_scopes": "MAX_CANDIDATE_SCOPES",
        "index_work": "MAX_GRAPH_WORK",
        "independence_graph_work": "MAX_GRAPH_WORK",
        "blocking_reasons": "MAX_BLOCKING_REASONS",
        "gaps_retained": "MAX_GAPS_RETAINED",
        "serialized_output_bytes": "MAX_OUTPUT_BYTES",
        "input_bytes": "MAX_INPUT_BYTES",
        "json_nesting": "MAX_JSON_NESTING",
        "json_nodes": "MAX_JSON_NODES",
    },
    extra_verifier=_verify_wave25_extras,
)


def assess_longevity_aging_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate native records and return fail-closed independent-unit accounting.

    Numeric inputs accept ``int``, finite ``float``, or finite ``Decimal`` (never ``bool``);
    all exact quantities are preserved as ``Decimal`` values in the returned report and
    serialized canonically without rounding or float coercion by ``encode_*``.
    """
    return _build_report(document)


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> Mapping[str, Any]:
    """Verify structural and mirror invariants of an emitted Wave 25 report without re-running _build_report."""
    live_limits = {
        "MAX_INPUT_BYTES": MAX_INPUT_BYTES,
        "MAX_OUTPUT_BYTES": MAX_OUTPUT_BYTES,
        "MAX_JSON_NESTING": MAX_JSON_NESTING,
        "MAX_JSON_NODES": MAX_JSON_NODES,
        "MAX_ARMS": MAX_ARMS,
        "MAX_STRATA": MAX_STRATA,
        "MAX_COMPONENTS": MAX_COMPONENTS,
        "MAX_UNITS": MAX_UNITS,
        "MAX_DISPOSITIONS": MAX_DISPOSITIONS,
        "MAX_RISK_INTERVALS": MAX_RISK_INTERVALS,
        "MAX_SOURCE_AGGREGATES": MAX_SOURCE_AGGREGATES,
        "MAX_CHALLENGES": MAX_CHALLENGES,
        "MAX_PATHOLOGY_RECORDS": MAX_PATHOLOGY_RECORDS,
        "MAX_REQUIREMENTS": MAX_REQUIREMENTS,
        "MAX_ASSAYS": MAX_ASSAYS,
        "MAX_QC_RECORDS": MAX_QC_RECORDS,
        "MAX_OBSERVATIONS": MAX_OBSERVATIONS,
        "MAX_OBSERVATIONS_PER_UNIT": MAX_OBSERVATIONS_PER_UNIT,
        "MAX_SCHEDULE_ASSESSMENTS": MAX_SCHEDULE_ASSESSMENTS,
        "MAX_REQUIRED_COMBINATIONS": MAX_REQUIRED_COMBINATIONS,
        "MAX_CANDIDATE_SCOPES": MAX_CANDIDATE_SCOPES,
        "MAX_GRAPH_WORK": MAX_GRAPH_WORK,
        "MAX_BLOCKING_REASONS": MAX_BLOCKING_REASONS,
        "MAX_GAPS_RETAINED": MAX_GAPS_RETAINED,
    }
    _empirical_core.verify_emitted_report_v1(
        document,
        _REPORT_SPEC,
        source_id=source_id,
        limits=live_limits,
        nonclaims=NONCLAIMS,
        limitations=LIMITATIONS,
    )
    return document


def encode_longevity_aging_empirical(
    report: Mapping[str, Any], *, validate: bool = True,
) -> bytes:
    """Validate emitted report (when ``validate=True``), then emit exact iterative canonical JSON plus newline."""
    if validate:
        _validate_emitted_report(report)
    return _strict_json.encode_canonical_json(
        report,
        max_bytes=MAX_OUTPUT_BYTES,
        ensure_ascii=False,
        indent=None,
        max_nesting=MAX_JSON_NESTING,
        trailing_newline=True,
        label="longevity/aging empirical report",
    )
