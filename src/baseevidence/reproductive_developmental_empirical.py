"""Offline deterministic reproductive/developmental independent-unit evidence accounting.

The module inventories declared native human/animal records. It does not simulate
reproduction, estimate risk, pool incidence, convert developmental ages, infer
safety or efficacy, or authenticate source provenance. Exact decimal schedules,
typed lineage graphs, conservative stage transitions, and canonical JSON are used.
"""

from __future__ import annotations

import heapq
import math
from collections.abc import Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

from . import _empirical_core, _strict_json

SCHEMA_ID = "baseevidence-reproductive-developmental-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-reproductive-developmental-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_reproductive_developmental_independent_unit_evidence_accounting"  # SECRETS-GUARD-IGNORE: public analysis vocabulary

D1 = "reproductive_developmental_empirical.parental_fertility_and_reproductive_function"
D2 = "reproductive_developmental_empirical.germline_editing_and_reproductive_lineage"
D3 = "reproductive_developmental_empirical.mating_conception_and_in_utero_pregnancy"
D4 = "reproductive_developmental_empirical.ex_utero_embryo_and_fetal_support"
D5 = "reproductive_developmental_empirical.pregnancy_loss_and_developmental_attrition"
D6 = "reproductive_developmental_empirical.birth_and_litter_outcomes"
D7 = "reproductive_developmental_empirical.offspring_growth_and_development"
D8 = "reproductive_developmental_empirical.offspring_fertility_and_multigenerational_reproduction"
EMPIRICAL_DOMAINS = (D1, D2, D3, D4, D5, D6, D7, D8)
DOMAIN_LEDGER_KEYS = {
    D1: "parental_fertility_and_reproductive_function",
    D2: "germline_editing_and_reproductive_lineage",
    D3: "mating_conception_and_in_utero_pregnancy",
    D4: "ex_utero_embryo_and_fetal_support",
    D5: "pregnancy_loss_and_developmental_attrition",
    D6: "birth_and_litter_outcomes",
    D7: "offspring_growth_and_development",
    D8: "offspring_fertility_and_multigenerational_reproduction",
}
DOMAIN_CODES = {f"D{index}": domain for index, domain in enumerate(EMPIRICAL_DOMAINS, 1)}
MODEL_CLASSES = frozenset({"human", "animal"})
CONTROL_KINDS = frozenset({"untreated", "mock", "vehicle", "route", "editor_null", "vector_only", "positive_hazard"})
NEGATIVE_CONTROL_KINDS = CONTROL_KINDS - {"positive_hazard"}
SUPPORT_MODES = frozenset({"in_utero", "ex_utero"})
SUPPORT_KINDS = frozenset({
    "preimplantation_culture", "postimplantation_embryo_support", "artificial_womb_fetal_support",
})
CONCEPTUS_STAGES = frozenset({"progenitor", "gamete", "zygote", "preimplantation_embryo", "postimplantation_embryo", "fetus"})
CONCEPTUS_STAGE_RANK = {
    "progenitor": 0, "gamete": 1, "zygote": 2, "preimplantation_embryo": 3,
    "postimplantation_embryo": 4, "fetus": 5,
}
SUBJECT_KINDS = frozenset({
    "parent", "mating", "pregnancy", "birth_cohort", "conceptus", "support_episode",
    "offspring", "generation", "stage_transition",
})
COLLECTION_MODES = frozenset({"clinical", "in_utero_research", "ex_utero_research", "longitudinal", "terminal"})
SOURCE_CONTEXTS = COLLECTION_MODES
ARTIFACT_KINDS = frozenset({
    "none", "well", "section", "assay", "technical_replicate", "timepoint", "device_run",
    "culture_run", "litter_sample", "sibling", "cousin",
})

ROLES_BY_DOMAIN = {
    D1: frozenset({"gamete_function", "endocrine_function", "reproductive_organ_function", "functional_fertility"}),
    D2: frozenset({
        "intended_edit", "bystander_edit", "off_target_edit", "mosaicism", "germline_transmission",
        "genotype_or_pgt_proxy",
    }),
    D3: frozenset({"mating_attempt_outcome", "implantation", "pregnancy_maintenance", "placental_function", "maternal_fetal_dyad"}),
    D4: frozenset({
        "preimplantation_support_survival", "postimplantation_support_survival", "artificial_womb_support_survival",
        "device_run_status_proxy",
    }),
    D5: frozenset({"stage_resolved_loss", "complete_ascertainment", "loss_timing_and_cause"}),
    D6: frozenset({
        "human_birth_outcome", "animal_litter_outcome", "live_birth", "stillbirth", "congenital_defect",
        "neonatal_disposition", "genotype_not_birth_proxy",
    }),
    D7: frozenset({
        "survival", "growth", "organ_development", "neurodevelopment", "function", "reproductive_maturation",
        "molecular_profile_proxy", "weight_only_proxy", "genotype_persistence_proxy",
    }),
    D8: frozenset({"own_mating", "own_pregnancy", "own_birth", "own_offspring", "genotype_persistence_proxy"}),
}
REQUIRED_ROLES = {
    D1: frozenset({"gamete_function", "endocrine_function", "reproductive_organ_function", "functional_fertility"}),
    D2: frozenset({"intended_edit", "bystander_edit", "off_target_edit", "mosaicism", "germline_transmission"}),
    D3: frozenset({"implantation", "pregnancy_maintenance", "placental_function", "maternal_fetal_dyad"}),
    D4: frozenset(),  # Derived exactly from the declared ex-utero support kind.
    D5: frozenset({"stage_resolved_loss", "complete_ascertainment", "loss_timing_and_cause"}),
    D6: frozenset({"live_birth", "stillbirth", "congenital_defect", "neonatal_disposition"}),
    D7: frozenset({"survival", "growth", "organ_development", "neurodevelopment", "function", "reproductive_maturation"}),
    D8: frozenset({"own_mating", "own_pregnancy", "own_birth", "own_offspring"}),
}
PROXY_ROLES = frozenset({
    "genotype_or_pgt_proxy", "device_run_status_proxy", "genotype_not_birth_proxy",
    "molecular_profile_proxy", "weight_only_proxy", "genotype_persistence_proxy",
})
SUPPORT_ROLE_BY_KIND = {
    "preimplantation_culture": "preimplantation_support_survival",
    "postimplantation_embryo_support": "postimplantation_support_survival",
    "artificial_womb_fetal_support": "artificial_womb_support_survival",
}
SUPPORT_STAGE_RULES = {
    "preimplantation_culture": (
        frozenset({"progenitor", "gamete", "zygote", "preimplantation_embryo"}),
        frozenset({"zygote", "preimplantation_embryo"}),
    ),
    "postimplantation_embryo_support": (
        frozenset({"preimplantation_embryo", "postimplantation_embryo"}),
        frozenset({"postimplantation_embryo", "fetus"}),
    ),
    "artificial_womb_fetal_support": (frozenset({"fetus"}), frozenset({"fetus"})),
}
QC_BY_DOMAIN = {
    D1: frozenset({"functional_endpoint_validity", "sex_and_role_coverage"}),
    D2: frozenset({"lineage_identity", "stage_identity", "allele_specificity", "mosaicism_detection"}),
    D3: frozenset({"gestational_stage_accuracy", "maternal_fetal_identity", "implantation_site_accounting"}),
    D4: frozenset({"device_run_separation", "stage_accuracy", "environmental_calibration", "culture_or_support_integrity"}),
    D5: frozenset({"complete_ascertainment", "timing_accuracy", "cause_adjudication"}),
    D6: frozenset({"birth_identity", "litter_identity", "neonatal_disposition"}),
    D7: frozenset({"longitudinal_identity", "litter_clustering", "developmental_stage_validity"}),
    D8: frozenset({"founder_lineage_identity", "generation_accuracy", "independent_lineage_separation"}),
}
QC_COMPONENTS = frozenset().union(*QC_BY_DOMAIN.values(), {
    "specificity", "sensitivity", "positive_controls", "negative_controls", "provenance_chain",
    "precision", "lod", "matrix", "stability",
})

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_JSON_NODES = 1_000_000
MAX_JSON_INTEGER_DIGITS = 4000
MAX_DECIMAL_DIGITS = 4000
MAX_ARMS = 128
MAX_FORMULATIONS = 128
MAX_STRATA = 128
MAX_ASSIGNMENT_CLUSTERS = 4096
MAX_GENERATIONS = 128
MAX_TYPED_RECORDS = 4096
MAX_LINEAGE_LINKS = 65_536
MAX_REQUIREMENTS = 4096
MAX_ASSAYS = 4096
MAX_QC_RECORDS = 65_536
MAX_OBSERVATIONS = 65_536
MAX_OBSERVATIONS_PER_SUBJECT = 4096
MAX_SCHEDULE_ASSESSMENTS = 128
MAX_TRANSITION_SUBJECTS = 65_536
MAX_REQUIRED_COMBINATIONS = 1_000_000
MAX_CANDIDATE_SCOPES = 1_000_000
MAX_GRAPH_WORK = 1_000_000
MAX_BLOCKING_REASONS = 20_000
MAX_GAPS_RETAINED = 512
MAX_NATIVE_NUMBER = Decimal("1e300")

READINESS_KEYS = frozenset({
    "reproductive_safety_established", "fertility_safety_established", "pregnancy_safety_established",
    "embryo_safety_established", "fetal_safety_established", "birth_safety_established",
    "litter_safety_established", "offspring_safety_established", "developmental_safety_established",
    "heritable_safety_established", "multigenerational_safety_established", "complete_ectogenesis_established",
    "equivalent_gestation_established", "clinical_efficacy_established", "clinical_safety_established",
    "clinical_ready", "human_pregnancy_ready", "intervention_authorized",
})
NONCLAIMS = {
    "parent_exposure_not_transmission": "Parent exposure or editing is not germline transmission to a conceptus or offspring.",
    "edited_embryo_not_safe_heritability": "An edited progenitor, gamete, zygote, or embryo is not evidence of safe heritability.",
    "genotype_or_pgt_not_developmental_safety": "Genotype, PGT, sequence, or molecular persistence is not growth, development, function, or developmental safety.",
    "biomarkers_not_function": "Gamete, endocrine, organ, transcriptomic, weight, and other biomarkers do not substitute for fertility, birth, development, or reproductive function.",
    "ex_utero_in_utero_noninterchangeable": "Preimplantation culture, postimplantation support, artificial-womb support, and in-utero gestation are separate native scopes.",
    "support_survival_not_birth_or_development": "Support-episode survival is not birth, complete ectogenesis, offspring health, development, or equivalent gestation.",
    "litter_offspring_pseudoreplication": "Fetuses and offspring from one litter, siblings, cousins, shared sires/dams/recipients, and culture/device runs do not create independent litter, lineage, or assignment-cluster n.",
    "unknown_loss_not_absence": "Unknown timing, cause, disposition, loss, or missing ascertainment remains null/unknown and is never observed zero or absence.",
    "genotype_persistence_not_multigenerational_safety": "F1 transmission or genotype persistence is not F2 reproduction or multigenerational reproductive safety.",
    "animal_not_human_safety": "Animal reproductive or developmental records do not establish human safety, pregnancy readiness, efficacy, or authorization.",
    "declared_provenance_unverified": "Measured, identity, lineage, allocation, assay, observation, disposition, adjudication, schedule, and QC declarations are inventoried, not authenticated.",
    "scoped_review_only": "Applicable-domain research-record completeness permits at most scoped human review, never biological safety, efficacy, readiness, or authorization.",
    "no_cross_scope_pooling_or_developmental_conversion": "Species, arms, strata, generations, stages, support contexts, litters, and lineages remain separate; no incidence, risk, composite score, or developmental-age conversion is computed.",
}
LIMITATIONS = (
    "Deterministic standard-library accounting of declared records only; no reproductive simulation, risk estimator, incidence comparison, or clinical advice is run.",
    "All provenance, identity, lineage, assignment, assay, QC, disposition, cause, and source declarations remain unauthenticated.",
    "Positive and negative measured findings remain observations; completeness is not fertility, pregnancy, birth, developmental, heritable, or multigenerational safety.",
    "Missing, null, unknown, conflicting, unevaluable, synthetic, derived, and model records fail closed and never become negative, zero, survived, or measured evidence.",
    "Two independent assignment clusters per required scope are only a completeness floor, never a power calculation; siblings, cousins, litters, recipients, culture runs, and device runs remain clustered.",
    "Research completeness enables at most eligible_for_scoped_human_review and no clinical, biological, ectogenesis, gestational-equivalence, or readiness claim.",
)


class _Issues(_empirical_core.Issues):
    def __init__(self, budget: _WorkBudget | None = None) -> None:
        super().__init__(max_reasons=MAX_BLOCKING_REASONS)
        self.budget = budget

    def add(self, code: str, message: str) -> None:
        before = len(self.reasons)
        try:
            super().add(code, message)
        except ValueError as error:
            if "exceed" in str(error):
                raise ValueError(f"blocking reasons exceed the graph-wide budget of {MAX_BLOCKING_REASONS}") from error
            raise
        if len(self.reasons) > before and self.budget is not None:
            self.budget.charge_blocking(1)


class _Gaps(_empirical_core.Gaps):
    def __init__(self) -> None:
        super().__init__(max_retained=MAX_GAPS_RETAINED)


class _WorkBudget:
    def __init__(self) -> None:
        self.required = 0
        self.candidates = 0
        self.graph = 0
        self.blocking_reasons = 0
        self.by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}
        self.candidates_by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}

    def charge_required(self, domain: str, count: int) -> None:
        if self.required + count > MAX_REQUIRED_COMBINATIONS:
            raise ValueError(f"required graph/schedule work exceeds the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS}")
        self.required += count
        self.by_domain[domain] += count

    def charge_candidates(self, domain: str, count: int) -> None:
        if self.candidates + count > MAX_CANDIDATE_SCOPES:
            raise ValueError(f"candidate scope graph exceeds the pre-probe work budget of {MAX_CANDIDATE_SCOPES}")
        self.candidates += count
        self.candidates_by_domain[domain] += count

    def charge_graph(self, count: int) -> None:
        if self.graph + count > MAX_GRAPH_WORK:
            raise ValueError(f"typed lineage graph exceeds the pre-traversal work budget of {MAX_GRAPH_WORK}")
        self.graph += count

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


def _integer(value: Any, name: str, *, positive: bool = False) -> int:
    return _empirical_core.require_integer(value, name, positive=positive, max_number=MAX_NATIVE_NUMBER)


def _ids(value: Any, name: str, *, maximum: int = 4096, nullable: bool = False) -> list[str] | None:
    if value is None and nullable:
        return None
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
    if item["record_kind"] not in ("measured", "synthetic", "derived", "model"):
        raise ValueError(f"{name}.record_kind must be measured, synthetic, derived, or model")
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


def _disposition(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    fields = {
        "early_death", "withdrawn_or_lost", "validly_excluded", "unknown_disposition",
        "destructive_sampling", "loss_to_followup", "terminal_time", "terminal_prescheduled", "reason",
    }
    _keys(item, required=fields, name=name)
    return {
        **{field: _nullable_boolean(item[field], f"{name}.{field}") for field in fields - {"terminal_time", "reason"}},
        "terminal_time": _decimal(item["terminal_time"], f"{name}.terminal_time", nullable=True, nonnegative=True),
        "reason": _nullable_text(item["reason"], f"{name}.reason"),
    }


def load_reproductive_developmental_empirical_input(path: str | Path) -> dict[str, Any]:
    """Load bounded strict UTF-8 JSON, retaining exact JSON decimal values."""
    raw = _strict_json.read_regular_bounded(path, MAX_INPUT_BYTES, "reproductive/developmental empirical input")
    try:
        document = _strict_json.loads_strict_json(
            raw,
            "reproductive/developmental empirical input",
            max_nesting=MAX_JSON_NESTING,
            max_nodes=MAX_JSON_NODES,
            max_int_digits=MAX_JSON_INTEGER_DIGITS,
            max_decimal_digits=MAX_DECIMAL_DIGITS,
            max_native_number=MAX_NATIVE_NUMBER,
            parse_mode="decimal",
            count_leaf_depth=True,
        )
    except ValueError as error:
        message = str(error)
        if "raw JSON nodes exceed " in message:
            raise ValueError(f"reproductive/developmental input JSON exceeds {MAX_JSON_NODES} nodes") from error
        raise
    if not isinstance(document, dict):
        raise ValueError("reproductive/developmental empirical input must be a JSON object")
    return document


def _canonical_number(value: int | float | Decimal) -> str:
    return _strict_json.canonical_number(value)


def _canonical_json(value: Any) -> bytes:
    return _strict_json.encode_canonical_json(
        value,
        max_bytes=None,
        ensure_ascii=False,
        indent=None,
        max_nesting=MAX_JSON_NESTING,
        label="reproductive/developmental empirical report",
    )


def _json_exact_equal(left: Any, right: Any) -> bool:
    """Iterative exact JSON comparison with bounded depth and numeric equivalence."""
    return _strict_json.json_exact_equal(left, right, max_nesting=MAX_JSON_NESTING)


def _registry(value: Any, name: str, id_field: str, maximum: int = MAX_TYPED_RECORDS) -> list[Mapping[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    items = [_mapping(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    ids = [_text(item.get(id_field), f"{name}[{index}].{id_field}") for index, item in enumerate(items)]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{name} contains duplicate {id_field} values")
    return items


def _native_value(value: Any, name: str, quantitative: bool) -> Decimal | str | None:
    if value is None:
        return None
    if quantitative:
        return _decimal(value, name, nonnegative=True)
    return _text(value, name, maximum=4000)


QUANTITATIVE_ROLES = frozenset({
    "gamete_function", "endocrine_function", "intended_edit", "bystander_edit", "off_target_edit",
    "mosaicism", "germline_transmission", "genotype_or_pgt_proxy", "growth", "molecular_profile_proxy",
    "weight_only_proxy", "genotype_persistence_proxy",
})
PARENT_ROLES = frozenset({"genetic_sire", "genetic_dam", "gestational_carrier", "rearing_parent"})
LINK_KINDS = frozenset({
    "genetic_sire", "genetic_dam", "gestational", "conception", "embryo_transfer", "support",
    "birth_allocation", "birth", "rearing", "reproductive_maturation",
})
SCOPE_FIELDS = ("arm_id", "stratum_id", "generation_id", "support_context_id")
SUBJECT_REGISTRY_BY_KIND = {
    "parent": "parents", "mating": "matings", "pregnancy": "pregnancies",
    "birth_cohort": "birth_cohorts", "conceptus": "conceptuses", "support_episode": "support_episodes",
    "offspring": "offspring", "generation": "generations", "stage_transition": "stage_transitions",
}
ID_FIELD_BY_KIND = {
    "parent": "parent_id", "mating": "mating_id", "pregnancy": "pregnancy_id",
    "birth_cohort": "birth_cohort_id", "conceptus": "conceptus_id", "support_episode": "support_episode_id",
    "offspring": "offspring_id", "generation": "generation_id", "stage_transition": "transition_id",
}


def _expected_assay(requirement: Mapping[str, Any]) -> tuple[str, bool]:
    role = requirement["role"]
    return f"{role}_native_assay", role in QUANTITATIVE_ROLES


def _required_qc_components(assay: Mapping[str, Any], requirement: Mapping[str, Any]) -> tuple[str, ...]:
    components = {
        "specificity", "sensitivity", "positive_controls", "negative_controls", "provenance_chain",
        *QC_BY_DOMAIN[requirement["domain"]],
    }
    if assay["quantitative"]:
        components.update(("precision", "lod", "matrix", "stability"))
    return tuple(sorted(components))


def _normalize_generations(value: Any, support_context_id: str) -> list[dict[str, Any]]:
    records = []
    for index, item in enumerate(_registry(value, "generations", "generation_id", MAX_GENERATIONS)):
        name = f"generations[{index}]"
        _keys(item, required={"generation_id", "generation_index", "parent_generation_id", "support_context_id", "description"}, name=name)
        generation_index = _integer(item["generation_index"], f"{name}.generation_index")
        parent_id = _nullable_text(item["parent_generation_id"], f"{name}.parent_generation_id")
        if item["support_context_id"] != support_context_id:
            raise ValueError(f"{name} support context must match the report")
        if (generation_index == 0) != (parent_id is None):
            raise ValueError(f"{name} generation zero alone must have a null parent generation")
        records.append({
            "generation_id": item["generation_id"], "generation_index": generation_index,
            "parent_generation_id": parent_id, "support_context_id": support_context_id,
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda item: item["generation_id"])
    by_id = {item["generation_id"]: item for item in records}
    for item in records:
        index = item["generation_index"]
        parent_id = item["parent_generation_id"]
        if index == 0:
            continue
        parent = by_id.get(parent_id)
        if parent is None or parent["generation_index"] != index - 1:
            raise ValueError(f"generation {item['generation_id']} skips or lacks its exact parent generation")
    if records and {item["generation_index"] for item in records} != set(range(max(item["generation_index"] for item in records) + 1)):
        raise ValueError("generations must form a contiguous F0..Fn chain without relabeling or skipping")
    return records


def _normalize_formulations(value: Any, intervention: Mapping[str, Any]) -> list[dict[str, Any]]:
    records = []
    for index, item in enumerate(_registry(value, "formulations", "formulation_id", MAX_FORMULATIONS)):
        name = f"formulations[{index}]"
        fields = {
            "formulation_id", "formulation_kind", "contains_editor", "contains_vector", "contains_payload",
            "provenance", "description",
        }
        _keys(item, required=fields, name=name)
        kind = item["formulation_kind"]
        if kind != "active" and kind not in CONTROL_KINDS:
            raise ValueError(f"{name}.formulation_kind must be active or a declared control kind")
        record = {
            "formulation_id": _text(item["formulation_id"], f"{name}.formulation_id"),
            "formulation_kind": kind,
            **{field: _boolean(item[field], f"{name}.{field}") for field in ("contains_editor", "contains_vector", "contains_payload")},
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        if kind == "active":
            expected = (intervention["editor_used"], intervention["vector_used"], intervention["payload_used"])
        elif kind == "editor_null":
            expected = (False, intervention["vector_used"], intervention["payload_used"])
        elif kind == "vector_only":
            expected = (False, True, False)
        elif kind == "positive_hazard":
            expected = (record["contains_editor"], record["contains_vector"], record["contains_payload"])
        else:
            expected = (False, False, False)
        actual = (record["contains_editor"], record["contains_vector"], record["contains_payload"])
        if actual != expected:
            raise ValueError(f"{name} component-presence flags {actual} do not match {kind} formulation semantics {expected}")
        records.append(record)
    active_records = [item for item in records if item["formulation_kind"] == "active"]
    if active_records:
        if len(active_records) != 1 or active_records[0]["formulation_id"] != intervention["formulation_id"]:
            raise ValueError("exactly one active experimental formulation record must match the intervention")
        active_components = tuple(active_records[0][field] for field in ("contains_editor", "contains_vector", "contains_payload"))
        if not any(active_components):
            raise ValueError("active experimental formulation must contain at least one active editor, vector, or payload component")
        for control in records:
            if control["formulation_kind"] == "active":
                continue
            control_components = tuple(control[field] for field in ("contains_editor", "contains_vector", "contains_payload"))
            if control_components == active_components:
                raise ValueError(f"active formulation is semantically indistinguishable from control formulation {control['formulation_id']}")
    records.sort(key=lambda item: item["formulation_id"])
    return records


def _normalize_scope_bases(document: Mapping[str, Any]) -> dict[str, Any]:
    support_context_id = document["support_context"]["support_context_id"]
    generations = _normalize_generations(document["generations"], support_context_id)
    generation_map = {item["generation_id"]: item for item in generations}
    formulations = _normalize_formulations(document["formulations"], document["intervention"])
    formulation_map = {item["formulation_id"]: item for item in formulations}
    strata = []
    for index, item in enumerate(_registry(document["strata"], "strata", "stratum_id", MAX_STRATA)):
        name = f"strata[{index}]"
        fields = {"stratum_id", "species_id", "sex", "strain_id", "age_cohort", "disease_model_class", "description"}
        _keys(item, required=fields, name=name)
        normalized = {field: _text(item[field], f"{name}.{field}", maximum=4000 if field == "description" else 200) for field in fields}
        if normalized["species_id"] != document["species_id"]:
            raise ValueError(f"{name}.species_id must match the report species")
        strata.append(normalized)
    strata.sort(key=lambda item: item["stratum_id"])
    arms = []
    for index, item in enumerate(_registry(document["arms"], "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        fields = {"arm_id", "role", "control_kind", "formulation_id", "route_id", "target_id", "description"}
        _keys(item, required=fields, name=name)
        if item["role"] not in ("treated", "comparator"):
            raise ValueError(f"{name}.role must be treated or comparator")
        control_kind = _nullable_text(item["control_kind"], f"{name}.control_kind")
        if item["role"] == "treated" and control_kind is not None:
            raise ValueError(f"{name}.control_kind must be null for treated")
        if item["role"] == "comparator" and control_kind not in CONTROL_KINDS:
            raise ValueError(f"{name}.control_kind is unsupported")
        if item["route_id"] != document["administration_route"]["route_id"] or item["target_id"] != document["target"]["target_id"]:
            raise ValueError(f"{name} route/target must exactly match the report")
        formulation_id = _text(item["formulation_id"], f"{name}.formulation_id")
        formulation = formulation_map.get(formulation_id)
        if formulation is None:
            raise ValueError(f"{name} references an undeclared formulation record")
        if item["role"] == "treated" and (
            formulation_id != document["intervention"]["formulation_id"] or formulation["formulation_kind"] != "active"
        ):
            raise ValueError(f"{name} treated formulation must match the active intervention formulation record")
        if item["role"] == "comparator" and (
            formulation_id == document["intervention"]["formulation_id"] or formulation["formulation_kind"] != control_kind
        ):
            raise ValueError(f"{name} comparator must use a distinct declared {control_kind} formulation, never the active intervention formulation")
        arms.append({
            "arm_id": item["arm_id"], "role": item["role"], "control_kind": control_kind,
            "formulation_id": formulation_id, "route_id": item["route_id"], "target_id": item["target_id"],
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    arms.sort(key=lambda item: item["arm_id"])
    arm_map = {item["arm_id"]: item for item in arms}
    stratum_ids = {item["stratum_id"] for item in strata}
    clusters = []
    for index, item in enumerate(_registry(document["assignment_clusters"], "assignment_clusters", "cluster_id", MAX_ASSIGNMENT_CLUSTERS)):
        name = f"assignment_clusters[{index}]"
        fields = {"cluster_id", *SCOPE_FIELDS, "cluster_kind", "provenance", "description"}
        _keys(item, required=fields, name=name)
        if item["arm_id"] not in arm_map or item["stratum_id"] not in stratum_ids or item["generation_id"] not in generation_map:
            raise ValueError(f"{name} references an undeclared arm, stratum, or generation")
        if item["support_context_id"] != support_context_id:
            raise ValueError(f"{name} support context must match the report")
        clusters.append({
            "cluster_id": item["cluster_id"], **{field: item[field] for field in SCOPE_FIELDS},
            "cluster_kind": _text(item["cluster_kind"], f"{name}.cluster_kind"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    clusters.sort(key=lambda item: item["cluster_id"])
    return {
        "generations": generations, "generation_map": generation_map, "formulations": formulations,
        "strata": strata, "arms": arms, "arm_map": arm_map, "stratum_ids": stratum_ids, "assignment_clusters": clusters,
        "cluster_map": {item["cluster_id"]: item for item in clusters},
    }


def _common_subject_fields(item: Mapping[str, Any], name: str, bases: Mapping[str, Any]) -> dict[str, Any]:
    result = {field: _text(item[field], f"{name}.{field}") for field in SCOPE_FIELDS}
    result["assignment_cluster_id"] = _text(item["assignment_cluster_id"], f"{name}.assignment_cluster_id")
    result["founding_lineage_id"] = _text(item["founding_lineage_id"], f"{name}.founding_lineage_id")
    cluster = bases["cluster_map"].get(result["assignment_cluster_id"])
    founder = bases["cluster_map"].get(result["founding_lineage_id"])
    if cluster is None or founder is None:
        raise ValueError(f"{name} references an undeclared assignment cluster or founding lineage")
    if any(cluster[field] != result[field] for field in SCOPE_FIELDS):
        raise ValueError(f"{name} scope contradicts its assignment cluster; cross-arm/cluster relabeling is not allowed")
    generation_index = bases["generation_map"][result["generation_id"]]["generation_index"]
    founder_index = bases["generation_map"][founder["generation_id"]]["generation_index"]
    if founder_index != 0 or any(founder[field] != result[field] for field in ("arm_id", "stratum_id", "support_context_id")):
        raise ValueError(f"{name} founding lineage must be an F0 cluster in the same arm/stratum/support context")
    if generation_index == 0 and result["founding_lineage_id"] != result["assignment_cluster_id"]:
        raise ValueError(f"{name} F0 records must found their own independent lineage")
    return result


def _subject_common_keys() -> set[str]:
    return {*SCOPE_FIELDS, "assignment_cluster_id", "founding_lineage_id"}


def _normalize_subjects(document: Mapping[str, Any], bases: Mapping[str, Any]) -> dict[str, Any]:
    records: dict[str, list[dict[str, Any]]] = {}
    common_keys = _subject_common_keys()

    parents = []
    for index, item in enumerate(_registry(document["parents"], "parents", "parent_id")):
        name = f"parents[{index}]"
        fields = {"parent_id", *common_keys, "source_offspring_id", "sex", "roles", "provenance", "disposition", "description"}
        _keys(item, required=fields, name=name)
        roles = _ids(item["roles"], f"{name}.roles", maximum=len(PARENT_ROLES))
        if not roles or any(role not in PARENT_ROLES for role in roles):
            raise ValueError(f"{name}.roles contains an unsupported parental role")
        row = {
            "parent_id": item["parent_id"], **_common_subject_fields(item, name, bases),
            "source_offspring_id": _nullable_text(item["source_offspring_id"], f"{name}.source_offspring_id"),
            "sex": _text(item["sex"], f"{name}.sex"), "roles": roles,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "disposition": _disposition(item["disposition"], f"{name}.disposition"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        parents.append(row)
    records["parents"] = sorted(parents, key=lambda item: item["parent_id"])

    matings = []
    for index, item in enumerate(_registry(document["matings"], "matings", "mating_id")):
        name = f"matings[{index}]"
        fields = {"mating_id", *common_keys, "sire_parent_id", "dam_parent_id", "attempt_number", "conception_status", "provenance", "disposition", "description"}
        _keys(item, required=fields, name=name)
        if item["conception_status"] not in ("conceived", "not_conceived", "not_assessed", "unknown"):
            raise ValueError(f"{name}.conception_status is unsupported")
        matings.append({
            "mating_id": item["mating_id"], **_common_subject_fields(item, name, bases),
            "sire_parent_id": _text(item["sire_parent_id"], f"{name}.sire_parent_id"),
            "dam_parent_id": _text(item["dam_parent_id"], f"{name}.dam_parent_id"),
            "attempt_number": _integer(item["attempt_number"], f"{name}.attempt_number", positive=True),
            "conception_status": item["conception_status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "disposition": _disposition(item["disposition"], f"{name}.disposition"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records["matings"] = sorted(matings, key=lambda item: item["mating_id"])

    pregnancies = []
    for index, item in enumerate(_registry(document["pregnancies"], "pregnancies", "pregnancy_id")):
        name = f"pregnancies[{index}]"
        fields = {
            "pregnancy_id", *common_keys, "source_mating_id", "genetic_sire_parent_id", "genetic_dam_parent_id",
            "gestational_carrier_parent_id", "outcome_status", "provenance", "disposition", "description",
        }
        _keys(item, required=fields, name=name)
        if item["outcome_status"] not in ("ongoing", "birth", "pregnancy_loss", "zero_litter", "not_assessed", "unknown"):
            raise ValueError(f"{name}.outcome_status is unsupported")
        pregnancies.append({
            "pregnancy_id": item["pregnancy_id"], **_common_subject_fields(item, name, bases),
            "source_mating_id": _nullable_text(item["source_mating_id"], f"{name}.source_mating_id"),
            "genetic_sire_parent_id": _text(item["genetic_sire_parent_id"], f"{name}.genetic_sire_parent_id"),
            "genetic_dam_parent_id": _text(item["genetic_dam_parent_id"], f"{name}.genetic_dam_parent_id"),
            "gestational_carrier_parent_id": _text(item["gestational_carrier_parent_id"], f"{name}.gestational_carrier_parent_id"),
            "outcome_status": item["outcome_status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "disposition": _disposition(item["disposition"], f"{name}.disposition"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records["pregnancies"] = sorted(pregnancies, key=lambda item: item["pregnancy_id"])

    conceptuses = []
    for index, item in enumerate(_registry(document["conceptuses"], "conceptuses", "conceptus_id")):
        name = f"conceptuses[{index}]"
        fields = {
            "conceptus_id", *common_keys, "source_pregnancy_id", "source_mating_id", "genetic_sire_parent_id",
            "genetic_dam_parent_id", "gestational_carrier_parent_id", "support_kind", "entry_stage", "lineage_stage", "current_outcome",
            "provenance", "disposition", "description",
        }
        _keys(item, required=fields, name=name)
        if item["entry_stage"] not in CONCEPTUS_STAGES or item["lineage_stage"] not in CONCEPTUS_STAGES:
            raise ValueError(f"{name} has an unsupported conceptus entry/lineage stage")
        if item["current_outcome"] not in (
            "live_born", "stillbirth", "resorbed", "support_survived", "support_died", "destructive_sampling",
            "in_utero", "not_assessed", "unknown",
        ):
            raise ValueError(f"{name}.current_outcome is unsupported")
        conceptus_support_kind = _nullable_text(item["support_kind"], f"{name}.support_kind")
        if conceptus_support_kind is not None and conceptus_support_kind not in SUPPORT_KINDS:
            raise ValueError(f"{name}.support_kind is unsupported")
        if document["support_context"]["mode"] == "ex_utero" and conceptus_support_kind is None:
            raise ValueError(f"{name} ex-utero conceptus requires an explicit support_kind")
        if document["support_context"]["mode"] == "in_utero" and conceptus_support_kind is not None:
            raise ValueError(f"{name} in-utero conceptus support_kind must be null")
        conceptuses.append({
            "conceptus_id": item["conceptus_id"], **_common_subject_fields(item, name, bases),
            "source_pregnancy_id": _nullable_text(item["source_pregnancy_id"], f"{name}.source_pregnancy_id"),
            "source_mating_id": _nullable_text(item["source_mating_id"], f"{name}.source_mating_id"),
            "genetic_sire_parent_id": _text(item["genetic_sire_parent_id"], f"{name}.genetic_sire_parent_id"),
            "genetic_dam_parent_id": _text(item["genetic_dam_parent_id"], f"{name}.genetic_dam_parent_id"),
            "gestational_carrier_parent_id": _nullable_text(item["gestational_carrier_parent_id"], f"{name}.gestational_carrier_parent_id"),
            "support_kind": conceptus_support_kind, "entry_stage": item["entry_stage"], "lineage_stage": item["lineage_stage"], "current_outcome": item["current_outcome"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "disposition": _disposition(item["disposition"], f"{name}.disposition"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records["conceptuses"] = sorted(conceptuses, key=lambda item: item["conceptus_id"])

    support_episodes = []
    for index, item in enumerate(_registry(document["support_episodes"], "support_episodes", "support_episode_id")):
        name = f"support_episodes[{index}]"
        fields = {
            "support_episode_id", *common_keys, "conceptus_id", "support_kind", "entry_stage", "exit_stage",
            "native_duration", "device_run_id", "culture_run_id", "outcome_status", "provenance", "disposition", "description",
        }
        _keys(item, required=fields, name=name)
        if item["support_kind"] not in SUPPORT_KINDS:
            raise ValueError(f"{name}.support_kind must preserve preimplantation, postimplantation, and artificial-womb scopes")
        if item["entry_stage"] not in CONCEPTUS_STAGES or item["exit_stage"] not in CONCEPTUS_STAGES:
            raise ValueError(f"{name} entry/exit stages are unsupported")
        if item["outcome_status"] not in ("support_survived", "support_died", "ongoing", "not_assessed", "unknown"):
            raise ValueError(f"{name}.outcome_status is unsupported")
        entry_rules, exit_rules = SUPPORT_STAGE_RULES[item["support_kind"]]
        if item["entry_stage"] not in entry_rules or item["exit_stage"] not in exit_rules:
            raise ValueError(f"{name} entry/exit stages do not match its declared native support kind; developmental-age conversion is not allowed")
        native_duration = _decimal(item["native_duration"], f"{name}.native_duration", nonnegative=True)
        if item["outcome_status"] == "support_survived" and native_duration <= 0:
            raise ValueError(f"{name} support-survival declaration requires a positive exact native duration")
        support_episodes.append({
            "support_episode_id": item["support_episode_id"], **_common_subject_fields(item, name, bases),
            "conceptus_id": _text(item["conceptus_id"], f"{name}.conceptus_id"), "support_kind": item["support_kind"],
            "entry_stage": item["entry_stage"], "exit_stage": item["exit_stage"],
            "native_duration": native_duration,
            "device_run_id": _nullable_text(item["device_run_id"], f"{name}.device_run_id"),
            "culture_run_id": _nullable_text(item["culture_run_id"], f"{name}.culture_run_id"),
            "outcome_status": item["outcome_status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "disposition": _disposition(item["disposition"], f"{name}.disposition"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records["support_episodes"] = sorted(support_episodes, key=lambda item: item["support_episode_id"])

    birth_cohorts = []
    for index, item in enumerate(_registry(document["birth_cohorts"], "birth_cohorts", "birth_cohort_id")):
        name = f"birth_cohorts[{index}]"
        fields = {
            "birth_cohort_id", *common_keys, "pregnancy_id", "cohort_kind", "conceptus_ids", "litter_cluster_id",
            "outcome_status", "provenance", "disposition", "description",
        }
        _keys(item, required=fields, name=name)
        expected_kind = "human_birth_cohort" if document["model_class"] == "human" else "animal_litter"
        if item["cohort_kind"] != expected_kind:
            raise ValueError(f"{name}.cohort_kind must be {expected_kind}")
        if item["outcome_status"] not in ("live_birth", "zero_litter", "stillbirth", "mixed", "not_assessed", "unknown"):
            raise ValueError(f"{name}.outcome_status is unsupported")
        birth_cohorts.append({
            "birth_cohort_id": item["birth_cohort_id"], **_common_subject_fields(item, name, bases),
            "pregnancy_id": _text(item["pregnancy_id"], f"{name}.pregnancy_id"), "cohort_kind": expected_kind,
            "conceptus_ids": _ids(item["conceptus_ids"], f"{name}.conceptus_ids", maximum=MAX_TYPED_RECORDS),
            "litter_cluster_id": _text(item["litter_cluster_id"], f"{name}.litter_cluster_id"),
            "outcome_status": item["outcome_status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "disposition": _disposition(item["disposition"], f"{name}.disposition"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records["birth_cohorts"] = sorted(birth_cohorts, key=lambda item: item["birth_cohort_id"])

    offspring = []
    for index, item in enumerate(_registry(document["offspring"], "offspring", "offspring_id")):
        name = f"offspring[{index}]"
        fields = {
            "offspring_id", *common_keys, "conceptus_id", "birth_cohort_id", "birth_cluster_id", "rearing_cluster_id",
            "outcome_status", "provenance", "disposition", "description",
        }
        _keys(item, required=fields, name=name)
        if item["outcome_status"] not in (
            "surviving", "neonatal_death", "early_death", "lost_to_followup", "destructive_sampling", "not_assessed", "unknown",
        ):
            raise ValueError(f"{name}.outcome_status is unsupported")
        offspring.append({
            "offspring_id": item["offspring_id"], **_common_subject_fields(item, name, bases),
            "conceptus_id": _text(item["conceptus_id"], f"{name}.conceptus_id"),
            "birth_cohort_id": _text(item["birth_cohort_id"], f"{name}.birth_cohort_id"),
            "birth_cluster_id": _text(item["birth_cluster_id"], f"{name}.birth_cluster_id"),
            "rearing_cluster_id": _text(item["rearing_cluster_id"], f"{name}.rearing_cluster_id"),
            "outcome_status": item["outcome_status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "disposition": _disposition(item["disposition"], f"{name}.disposition"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records["offspring"] = sorted(offspring, key=lambda item: item["offspring_id"])

    transitions = []
    for index, item in enumerate(_registry(document["stage_transitions"], "stage_transitions", "transition_id")):
        name = f"stage_transitions[{index}]"
        fields = {
            "transition_id", *common_keys, "from_stage", "to_stage", "allocated_subject_ids", "advanced_subject_ids",
            "lost_subject_ids", "validly_excluded_subject_ids", "unknown_subject_ids", "provenance", "description",
        }
        _keys(item, required=fields, name=name)
        allocated = _ids(item["allocated_subject_ids"], f"{name}.allocated_subject_ids", maximum=MAX_TRANSITION_SUBJECTS)
        categories = {}
        for field in ("advanced_subject_ids", "lost_subject_ids", "validly_excluded_subject_ids", "unknown_subject_ids"):
            categories[field] = _ids(item[field], f"{name}.{field}", maximum=MAX_TRANSITION_SUBJECTS, nullable=True)
        transitions.append({
            "transition_id": item["transition_id"], **_common_subject_fields(item, name, bases),
            "from_stage": _text(item["from_stage"], f"{name}.from_stage"),
            "to_stage": _text(item["to_stage"], f"{name}.to_stage"),
            "allocated_subject_ids": allocated, **categories,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records["stage_transitions"] = sorted(transitions, key=lambda item: item["transition_id"])
    return records


def _subject_index(registries: Mapping[str, Any]) -> dict[str, tuple[str, Mapping[str, Any]]]:
    result = {}
    for kind, registry_name in SUBJECT_REGISTRY_BY_KIND.items():
        for item in registries[registry_name]:
            subject_id = item[ID_FIELD_BY_KIND[kind]]
            if subject_id in result:
                raise ValueError(f"subject ID {subject_id} is relabeled or reused across typed registries")
            result[subject_id] = (kind, item)
    return result


def _require_same_scope(source: Mapping[str, Any], target: Mapping[str, Any], name: str, *, generations: int = 0) -> None:
    if any(source[field] != target[field] for field in ("arm_id", "stratum_id", "support_context_id")):
        raise ValueError(f"{name} crosses arm, stratum, or support context")
    if generations and source["generation_id"] != target["generation_id"]:
        raise ValueError(f"{name} must preserve its generation scope")


def _validate_lineage_links(value: Any, registries: Mapping[str, Any], budget: _WorkBudget) -> list[dict[str, Any]]:
    links = []
    for index, item in enumerate(_registry(value, "lineage_links", "link_id", MAX_LINEAGE_LINKS)):
        name = f"lineage_links[{index}]"
        _keys(item, required={"link_id", "link_kind", "from_id", "to_id", "provenance", "description"}, name=name)
        if item["link_kind"] not in LINK_KINDS:
            raise ValueError(f"{name}.link_kind is unsupported")
        links.append({
            "link_id": item["link_id"], "link_kind": item["link_kind"],
            "from_id": _text(item["from_id"], f"{name}.from_id"), "to_id": _text(item["to_id"], f"{name}.to_id"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    links.sort(key=lambda item: item["link_id"])
    index = _subject_index(registries)
    budget.charge_graph(len(index) + len(links))
    outgoing: dict[str, list[str]] = {subject_id: [] for subject_id in index}
    indegree = {subject_id: 0 for subject_id in index}
    edge_kinds = set()
    for link in links:
        if link["from_id"] not in index or link["to_id"] not in index:
            raise ValueError(f"lineage link {link['link_id']} has an orphan endpoint")
        if link["from_id"] == link["to_id"]:
            raise ValueError(f"lineage link {link['link_id']} is a self-cycle")
        edge = (link["from_id"], link["to_id"], link["link_kind"])
        if edge in edge_kinds:
            raise ValueError(f"duplicate typed lineage edge {edge}")
        edge_kinds.add(edge)
        outgoing[link["from_id"]].append(link["to_id"])
        indegree[link["to_id"]] += 1
    pending = [subject_id for subject_id, degree in indegree.items() if degree == 0]
    heapq.heapify(pending)
    visited = 0
    while pending:
        subject_id = heapq.heappop(pending)
        visited += 1
        for target in sorted(outgoing[subject_id]):
            indegree[target] -= 1
            if indegree[target] == 0:
                heapq.heappush(pending, target)
    if visited != len(index):
        raise ValueError("typed lineage links must be acyclic; generation or cohort relabeling cannot hide a cycle")
    return links


def _validate_relationships(
    registries: Mapping[str, Any], links: Sequence[Mapping[str, Any]], model_class: str,
    support_mode: str, declared_support_kinds: Sequence[str],
) -> None:
    index = _subject_index(registries)
    by_kind = {kind: {item[ID_FIELD_BY_KIND[kind]]: item for item in registries[registry]} for kind, registry in SUBJECT_REGISTRY_BY_KIND.items()}
    edges = {(item["from_id"], item["to_id"], item["link_kind"]) for item in links}
    required_edges = set()
    rearing_by_child = {}
    for link in links:
        if link["link_kind"] == "rearing":
            rearing_by_child.setdefault(link["to_id"], []).append(link)

    def need(from_id: str, to_id: str, kind: str) -> None:
        required_edges.add((from_id, to_id, kind))
        if (from_id, to_id, kind) not in edges:
            raise ValueError(f"missing typed {kind} lineage link from {from_id} to {to_id}")

    def scope(source_id: str, target_id: str, label: str, *, generation_delta: int, preserve_founder: bool) -> None:
        source = index[source_id][1]
        target = index[target_id][1]
        _require_same_scope(source, target, label)
        source_index = registries["generation_map"][source["generation_id"]]["generation_index"]
        target_index = registries["generation_map"][target["generation_id"]]["generation_index"]
        if target_index != source_index + generation_delta:
            raise ValueError(f"{label} must have exact native generation delta {generation_delta}; generation skipping or ID relabeling is not allowed")
        if preserve_founder and source["founding_lineage_id"] != target["founding_lineage_id"]:
            raise ValueError(f"{label} must preserve its independently founded lineage")

    edge_rules = {
        "genetic_sire": {("parent", "mating"): (0, True), ("parent", "pregnancy"): (0, True), ("parent", "conceptus"): (1, True)},
        "genetic_dam": {("parent", "mating"): (0, True), ("parent", "pregnancy"): (0, True), ("parent", "conceptus"): (1, True)},
        "gestational": {("parent", "pregnancy"): (0, False), ("pregnancy", "conceptus"): (1, True)},
        "conception": {("mating", "pregnancy"): (0, True), ("mating", "conceptus"): (1, True)},
        "embryo_transfer": {("parent", "conceptus"): (1, False)},
        "support": {("conceptus", "support_episode"): (0, True)},
        "birth_allocation": {("pregnancy", "birth_cohort"): (1, True), ("conceptus", "birth_cohort"): (0, True)},
        "birth": {("conceptus", "offspring"): (0, True)},
        "rearing": {("parent", "offspring"): (1, False)},
        "reproductive_maturation": {("offspring", "parent"): (0, True)},
    }
    for link in links:
        source_kind, source = index[link["from_id"]]
        target_kind, target = index[link["to_id"]]
        rule = edge_rules[link["link_kind"]].get((source_kind, target_kind))
        if rule is None:
            raise ValueError(f"lineage link {link['link_id']} has invalid {source_kind}->{target_kind} endpoints for {link['link_kind']}")
        generation_delta, preserve_founder = rule
        scope(link["from_id"], link["to_id"], f"lineage link {link['link_id']}", generation_delta=generation_delta, preserve_founder=preserve_founder)
        required_role = {
            "genetic_sire": "genetic_sire", "genetic_dam": "genetic_dam",
            "gestational": "gestational_carrier", "rearing": "rearing_parent",
        }.get(link["link_kind"])
        if source_kind == "parent" and required_role is not None and required_role not in source["roles"]:
            raise ValueError(f"lineage link {link['link_id']} parent {link['from_id']} lacks required role {required_role}")

    source_offspring_parents = {}
    for parent in registries["parents"]:
        source_id = parent["source_offspring_id"]
        if source_id is not None:
            previous_parent_id = source_offspring_parents.setdefault(source_id, parent["parent_id"])
            if previous_parent_id != parent["parent_id"]:
                raise ValueError(f"source offspring {source_id} maps to multiple parent records {previous_parent_id} and {parent['parent_id']}; one-to-one lineage identity is required")
            source = by_kind["offspring"].get(source_id)
            if source is None:
                raise ValueError(f"parent {parent['parent_id']} has an orphan source offspring")
            if source["founding_lineage_id"] != parent["founding_lineage_id"]:
                raise ValueError(f"parent {parent['parent_id']} relabels its founding lineage")
            need(source_id, parent["parent_id"], "reproductive_maturation")
            scope(source_id, parent["parent_id"], "reproductive maturation", generation_delta=0, preserve_founder=True)
    for mating in registries["matings"]:
        mating_id = mating["mating_id"]
        if mating["sire_parent_id"] == mating["dam_parent_id"]:
            raise ValueError(f"mating {mating_id} requires distinct genetic sire and genetic dam parent records")
        for role, field in (("genetic_sire", "sire_parent_id"), ("genetic_dam", "dam_parent_id")):
            parent_id = mating[field]
            parent = by_kind["parent"].get(parent_id)
            if parent is None or role not in parent["roles"]:
                raise ValueError(f"mating {mating_id} lacks a declared {role} parent")
            if parent["assignment_cluster_id"] != mating["assignment_cluster_id"]:
                raise ValueError(f"mating {mating_id} reuses a sire/dam across independent assignment clusters")
            need(parent_id, mating_id, role)
            scope(parent_id, mating_id, "mating", generation_delta=0, preserve_founder=True)
    for pregnancy in registries["pregnancies"]:
        pregnancy_id = pregnancy["pregnancy_id"]
        if pregnancy["genetic_sire_parent_id"] == pregnancy["genetic_dam_parent_id"]:
            raise ValueError(f"pregnancy {pregnancy_id} requires distinct genetic sire and genetic dam parent records")
        mating_id = pregnancy["source_mating_id"]
        if model_class == "animal" and mating_id is None:
            raise ValueError(f"animal pregnancy {pregnancy_id} requires its source mating")
        if mating_id is not None:
            mating = by_kind["mating"].get(mating_id)
            if mating is None:
                raise ValueError(f"pregnancy {pregnancy_id} has an orphan mating")
            if mating["sire_parent_id"] != pregnancy["genetic_sire_parent_id"] or mating["dam_parent_id"] != pregnancy["genetic_dam_parent_id"]:
                raise ValueError(f"pregnancy {pregnancy_id} relabels the genetic parents of its source mating")
            need(mating_id, pregnancy_id, "conception")
            scope(mating_id, pregnancy_id, "pregnancy", generation_delta=0, preserve_founder=True)
        for kind, field in (("genetic_sire", "genetic_sire_parent_id"), ("genetic_dam", "genetic_dam_parent_id"), ("gestational", "gestational_carrier_parent_id")):
            parent_id = pregnancy[field]
            if parent_id not in by_kind["parent"]:
                raise ValueError(f"pregnancy {pregnancy_id} has an orphan {kind} parent")
            required_role = "gestational_carrier" if kind == "gestational" else kind
            if required_role not in by_kind["parent"][parent_id]["roles"]:
                raise ValueError(f"pregnancy {pregnancy_id} parent {parent_id} lacks required role {required_role}")
            need(parent_id, pregnancy_id, kind)
            scope(parent_id, pregnancy_id, "pregnancy parent", generation_delta=0, preserve_founder=kind != "gestational")
    for conceptus in registries["conceptuses"]:
        conceptus_id = conceptus["conceptus_id"]
        if conceptus["genetic_sire_parent_id"] == conceptus["genetic_dam_parent_id"]:
            raise ValueError(f"conceptus {conceptus_id} requires distinct genetic sire and genetic dam parent records")
        pregnancy_id = conceptus["source_pregnancy_id"]
        mating_id = conceptus["source_mating_id"]
        if support_mode == "in_utero" and pregnancy_id is None:
            raise ValueError(f"in-utero conceptus {conceptus_id} requires a pregnancy")
        if model_class == "animal" and mating_id is None:
            raise ValueError(f"animal conceptus {conceptus_id} requires its source mating")
        if pregnancy_id is not None:
            pregnancy = by_kind["pregnancy"].get(pregnancy_id)
            if pregnancy is None:
                raise ValueError(f"conceptus {conceptus_id} has an orphan pregnancy")
            if pregnancy["genetic_sire_parent_id"] != conceptus["genetic_sire_parent_id"] or pregnancy["genetic_dam_parent_id"] != conceptus["genetic_dam_parent_id"]:
                raise ValueError(f"conceptus {conceptus_id} relabels the genetic parents of its pregnancy")
            need(pregnancy_id, conceptus_id, "gestational")
            scope(pregnancy_id, conceptus_id, "conceptus gestation", generation_delta=1, preserve_founder=True)
        if mating_id is not None:
            if mating_id not in by_kind["mating"]:
                raise ValueError(f"conceptus {conceptus_id} has an orphan mating")
            mating = by_kind["mating"][mating_id]
            if mating["sire_parent_id"] != conceptus["genetic_sire_parent_id"] or mating["dam_parent_id"] != conceptus["genetic_dam_parent_id"]:
                raise ValueError(f"conceptus {conceptus_id} relabels the genetic parents of its mating")
            need(mating_id, conceptus_id, "conception")
            scope(mating_id, conceptus_id, "conceptus conception", generation_delta=1, preserve_founder=True)
        for kind, field in (("genetic_sire", "genetic_sire_parent_id"), ("genetic_dam", "genetic_dam_parent_id")):
            parent_id = conceptus[field]
            if parent_id not in by_kind["parent"]:
                raise ValueError(f"conceptus {conceptus_id} has an orphan genetic parent")
            if kind not in by_kind["parent"][parent_id]["roles"]:
                raise ValueError(f"conceptus {conceptus_id} parent {parent_id} lacks required role {kind}")
            need(parent_id, conceptus_id, kind)
            scope(parent_id, conceptus_id, "conceptus genetics", generation_delta=1, preserve_founder=True)
        carrier_id = conceptus["gestational_carrier_parent_id"]
        if pregnancy_id is not None and carrier_id != pregnancy["gestational_carrier_parent_id"]:
            raise ValueError(f"conceptus {conceptus_id} changes its gestational carrier")
        if carrier_id is not None:
            if carrier_id not in by_kind["parent"]:
                raise ValueError(f"conceptus {conceptus_id} has an orphan gestational carrier")
            if "gestational_carrier" not in by_kind["parent"][carrier_id]["roles"]:
                raise ValueError(f"conceptus {conceptus_id} parent {carrier_id} lacks required role gestational_carrier")
            scope(carrier_id, conceptus_id, "conceptus gestational carrier", generation_delta=1, preserve_founder=False)
            if carrier_id not in (conceptus["genetic_sire_parent_id"], conceptus["genetic_dam_parent_id"]):
                need(carrier_id, conceptus_id, "embryo_transfer")
    for episode in registries["support_episodes"]:
        conceptus_id = episode["conceptus_id"]
        if conceptus_id not in by_kind["conceptus"]:
            raise ValueError(f"support episode {episode['support_episode_id']} has an orphan conceptus")
        if episode["support_kind"] not in declared_support_kinds:
            raise ValueError(f"support episode {episode['support_episode_id']} kind {episode['support_kind']} is outside declared support_context.support_kinds")
        if by_kind["conceptus"][conceptus_id]["support_kind"] != episode["support_kind"]:
            raise ValueError(f"support episode {episode['support_episode_id']} kind contradicts its conceptus support_kind")
        if support_mode != "ex_utero":
            raise ValueError("support episodes require an ex-utero support context; in-utero pregnancies cannot be relabeled")
        if by_kind["conceptus"][conceptus_id]["entry_stage"] != episode["entry_stage"]:
            raise ValueError(f"support episode {episode['support_episode_id']} entry stage must exactly match its conceptus entry stage")
        need(conceptus_id, episode["support_episode_id"], "support")
        scope(conceptus_id, episode["support_episode_id"], "support", generation_delta=0, preserve_founder=True)
    for cohort in registries["birth_cohorts"]:
        cohort_id = cohort["birth_cohort_id"]
        pregnancy_id = cohort["pregnancy_id"]
        pregnancy = by_kind["pregnancy"].get(pregnancy_id)
        if pregnancy is None:
            raise ValueError(f"birth cohort {cohort_id} has an orphan pregnancy")
        if cohort["litter_cluster_id"] != pregnancy["assignment_cluster_id"]:
            raise ValueError(f"birth cohort {cohort_id} relabels its litter/mating assignment cluster")
        need(pregnancy_id, cohort_id, "birth_allocation")
        scope(pregnancy_id, cohort_id, "birth cohort", generation_delta=1, preserve_founder=True)
        for conceptus_id in cohort["conceptus_ids"]:
            conceptus = by_kind["conceptus"].get(conceptus_id)
            if conceptus is None or conceptus["source_pregnancy_id"] != pregnancy_id:
                raise ValueError(f"birth cohort {cohort_id} contains an orphan or transferred conceptus")
            need(conceptus_id, cohort_id, "birth_allocation")
            scope(conceptus_id, cohort_id, "birth allocation", generation_delta=0, preserve_founder=True)
    for child in registries["offspring"]:
        child_id = child["offspring_id"]
        conceptus_id = child["conceptus_id"]
        cohort_id = child["birth_cohort_id"]
        conceptus = by_kind["conceptus"].get(conceptus_id)
        cohort = by_kind["birth_cohort"].get(cohort_id)
        if conceptus is None or cohort is None or conceptus_id not in cohort["conceptus_ids"]:
            raise ValueError(f"offspring {child_id} has an orphan conceptus/birth cohort")
        if child["birth_cluster_id"] != cohort["litter_cluster_id"] or child["founding_lineage_id"] != conceptus["founding_lineage_id"]:
            raise ValueError(f"offspring {child_id} relabels birth cluster or founding lineage")
        need(conceptus_id, child_id, "birth")
        scope(conceptus_id, child_id, "offspring birth", generation_delta=0, preserve_founder=True)
        rearing = rearing_by_child.get(child_id, [])
        if not rearing:
            raise ValueError(f"offspring {child_id} lacks an explicit rearing link; fostering cannot erase lineage")
        for link in rearing:
            if link["from_id"] not in by_kind["parent"]:
                raise ValueError(f"offspring {child_id} rearing source is not a parent")
            if "rearing_parent" not in by_kind["parent"][link["from_id"]]["roles"]:
                raise ValueError(f"offspring {child_id} rearing parent lacks its declared role")
            scope(link["from_id"], child_id, "offspring rearing", generation_delta=1, preserve_founder=False)
            required_edges.add((link["from_id"], child_id, "rearing"))
    unexpected = edges - required_edges
    if unexpected:
        raise ValueError(f"unexpected extra lineage edge(s) violate endpoint, parent-of-record, scope, founder, or cardinality invariants: {sorted(unexpected)}")


def _validate_outcome_semantics(registries: Mapping[str, Any]) -> None:
    """Cross-record biological/allocation invariants; enum declarations alone are insufficient."""
    by_kind = {
        kind: {item[ID_FIELD_BY_KIND[kind]]: item for item in registries[registry]}
        for kind, registry in SUBJECT_REGISTRY_BY_KIND.items()
    }
    cohort_by_pregnancy = {}
    cohort_by_conceptus = {}
    for cohort in registries["birth_cohorts"]:
        cohort_id = cohort["birth_cohort_id"]
        cohort_by_pregnancy.setdefault(cohort["pregnancy_id"], []).append(cohort)
        for conceptus_id in cohort["conceptus_ids"]:
            previous = cohort_by_conceptus.setdefault(conceptus_id, [])
            previous.append(cohort)
            if len(previous) > 1:
                raise ValueError(f"conceptus {conceptus_id} is allocated to more than one birth cohort; allocation must be unique")
        outcomes = [by_kind["conceptus"][conceptus_id]["current_outcome"] for conceptus_id in cohort["conceptus_ids"]]
        status = cohort["outcome_status"]
        if status == "zero_litter" and cohort["conceptus_ids"]:
            raise ValueError(f"zero-litter birth cohort {cohort_id} cannot allocate live-birth conceptuses")
        if status == "live_birth" and (not outcomes or any(outcome != "live_born" for outcome in outcomes)):
            raise ValueError(f"birth cohort {cohort_id} live_birth declaration contradicts conceptus outcomes {outcomes}")
        if status == "stillbirth" and (not outcomes or any(outcome != "stillbirth" for outcome in outcomes)):
            raise ValueError(f"birth cohort {cohort_id} stillbirth declaration contradicts conceptus outcomes {outcomes}")
        if status == "mixed" and not ("live_born" in outcomes and "stillbirth" in outcomes):
            raise ValueError(f"birth cohort {cohort_id} mixed declaration requires both live-born and stillbirth conceptus outcomes")
        if status in ("unknown", "not_assessed") and any(outcome != status for outcome in outcomes):
            raise ValueError(f"birth cohort {cohort_id} {status} declaration contradicts measured conceptus outcomes {outcomes}")
        if status in ("live_birth", "stillbirth", "mixed") and any(outcome not in ("live_born", "stillbirth") for outcome in outcomes):
            raise ValueError(f"birth cohort {cohort_id} contains destructive, resorbed, or otherwise non-birth conceptus outcomes {outcomes}")
    offspring_by_conceptus = {}
    for child in registries["offspring"]:
        offspring_by_conceptus.setdefault(child["conceptus_id"], []).append(child)
        conceptus = by_kind["conceptus"][child["conceptus_id"]]
        disposition = child["disposition"]
        if child["outcome_status"] == "surviving" and any(
            disposition[field] is not False for field in (
                "early_death", "withdrawn_or_lost", "validly_excluded", "unknown_disposition",
                "destructive_sampling", "loss_to_followup",
            )
        ):
            raise ValueError(f"surviving offspring {child['offspring_id']} has incompatible early-death, loss, exclusion, unknown, or follow-up disposition")
        if conceptus["current_outcome"] != "live_born":
            raise ValueError(f"offspring {child['offspring_id']} contradicts conceptus outcome {conceptus['current_outcome']}")
    episodes_by_conceptus = {}
    for episode in registries["support_episodes"]:
        episodes_by_conceptus.setdefault(episode["conceptus_id"], []).append(episode)

    for mating in registries["matings"]:
        if mating["conception_status"] != "conceived":
            descendants = [
                item["pregnancy_id"] for item in registries["pregnancies"] if item["source_mating_id"] == mating["mating_id"]
            ] + [
                item["conceptus_id"] for item in registries["conceptuses"] if item["source_mating_id"] == mating["mating_id"]
            ]
            if descendants:
                raise ValueError(f"mating {mating['mating_id']} is {mating['conception_status']} but has pregnancy/conceptus descendants {descendants}")
    for pregnancy in registries["pregnancies"]:
        cohorts = cohort_by_pregnancy.get(pregnancy["pregnancy_id"], [])
        if cohorts and pregnancy["outcome_status"] != "birth":
            raise ValueError(f"pregnancy {pregnancy['pregnancy_id']} outcome {pregnancy['outcome_status']} contradicts birth-cohort allocation")
        if pregnancy["outcome_status"] in ("zero_litter", "pregnancy_loss"):
            for conceptus in registries["conceptuses"]:
                if conceptus["source_pregnancy_id"] == pregnancy["pregnancy_id"] and conceptus["current_outcome"] in ("live_born", "stillbirth"):
                    raise ValueError(f"pregnancy {pregnancy['pregnancy_id']} outcome {pregnancy['outcome_status']} contradicts conceptus {conceptus['conceptus_id']} outcome {conceptus['current_outcome']}")
    for conceptus in registries["conceptuses"]:
        conceptus_id = conceptus["conceptus_id"]
        outcome = conceptus["current_outcome"]
        cohorts = cohort_by_conceptus.get(conceptus_id, [])
        children = offspring_by_conceptus.get(conceptus_id, [])
        episodes = episodes_by_conceptus.get(conceptus_id, [])
        if len(episodes) > 1:
            raise ValueError(f"conceptus {conceptus_id} has repeated/serial support episodes without a distinct serial lifecycle; episodes cannot manufacture independent biological units")
        entry_rank = CONCEPTUS_STAGE_RANK[conceptus["entry_stage"]]
        lineage_rank = CONCEPTUS_STAGE_RANK[conceptus["lineage_stage"]]
        if lineage_rank < entry_rank:
            raise ValueError(f"conceptus {conceptus_id} lineage stage {conceptus['lineage_stage']} precedes entry stage {conceptus['entry_stage']}")
        for episode in episodes:
            if conceptus["lineage_stage"] != episode["exit_stage"]:
                raise ValueError(f"conceptus {conceptus_id} lineage stage {conceptus['lineage_stage']} contradicts support exit stage {episode['exit_stage']}")
        if outcome in ("live_born", "stillbirth") and (entry_rank < CONCEPTUS_STAGE_RANK["zygote"] or lineage_rank != CONCEPTUS_STAGE_RANK["fetus"]):
            raise ValueError(f"conceptus {conceptus_id} outcome {outcome} requires a zygote-or-later entry and fetal birth lineage stage, not {conceptus['entry_stage']}->{conceptus['lineage_stage']}")
        if cohorts and (lineage_rank != CONCEPTUS_STAGE_RANK["fetus"] or outcome not in ("live_born", "stillbirth")):
            raise ValueError(f"birth allocation for conceptus {conceptus_id} requires fetal lineage and live-born/stillbirth outcome")
        if outcome == "resorbed" and (cohorts or children or episodes):
            raise ValueError(f"resorbed conceptus {conceptus_id} cannot advance to birth, surviving offspring, or support episodes")
        if outcome in ("live_born", "stillbirth") and not cohorts:
            raise ValueError(f"conceptus {conceptus_id} outcome {outcome} lacks its required birth-cohort allocation")
        if outcome == "live_born" and len(children) != 1:
            raise ValueError(f"live-born conceptus {conceptus_id} requires exactly one offspring record and one typed birth edge; found {len(children)} offspring records")
        if outcome in ("support_survived", "support_died"):
            if not episodes:
                raise ValueError(f"conceptus {conceptus_id} outcome {outcome} lacks its support episode")
            if any(episode["outcome_status"] != outcome for episode in episodes):
                raise ValueError(f"conceptus {conceptus_id} outcome {outcome} contradicts support-episode outcome(s)")
        for episode in episodes:
            if episode["outcome_status"] in ("support_survived", "support_died") and episode["outcome_status"] != outcome:
                raise ValueError(f"support episode {episode['support_episode_id']} outcome {episode['outcome_status']} contradicts conceptus outcome {outcome}")

    def offspring_transition_category(child: Mapping[str, Any]) -> str:
        disposition = child["disposition"]
        status = child["outcome_status"]
        nullable_fields = (
            "early_death", "withdrawn_or_lost", "validly_excluded", "unknown_disposition",
            "destructive_sampling", "loss_to_followup",
        )
        if status in ("unknown", "not_assessed") or disposition["unknown_disposition"] is not False or any(disposition[field] is None for field in nullable_fields):
            return "unknown_subject_ids"
        if disposition["destructive_sampling"] is True or disposition["validly_excluded"] is True or status == "destructive_sampling":
            return "validly_excluded_subject_ids"
        if (
            status in ("neonatal_death", "early_death", "lost_to_followup")
            or any(disposition[field] is True for field in ("early_death", "withdrawn_or_lost", "loss_to_followup"))
        ):
            return "lost_subject_ids"
        if status == "surviving":
            return "advanced_subject_ids"
        return "unknown_subject_ids"

    expected_category = {
        "mating": {"conceived": "advanced_subject_ids", "not_conceived": "lost_subject_ids", "not_assessed": "unknown_subject_ids", "unknown": "unknown_subject_ids"},
        "pregnancy": {"birth": "advanced_subject_ids", "zero_litter": "lost_subject_ids", "pregnancy_loss": "lost_subject_ids", "ongoing": "unknown_subject_ids", "not_assessed": "unknown_subject_ids", "unknown": "unknown_subject_ids"},
        "conceptus": {
            "live_born": "advanced_subject_ids", "stillbirth": "advanced_subject_ids", "support_survived": "advanced_subject_ids",
            "resorbed": "lost_subject_ids", "support_died": "lost_subject_ids", "destructive_sampling": "validly_excluded_subject_ids",
            "in_utero": "unknown_subject_ids", "not_assessed": "unknown_subject_ids", "unknown": "unknown_subject_ids",
        },
    }
    for transition in registries["stage_transitions"]:
        for subject_id in transition["allocated_subject_ids"]:
            for kind in ("mating", "pregnancy", "conceptus", "offspring"):
                if subject_id not in by_kind[kind]:
                    continue
                record = by_kind[kind][subject_id]
                if kind == "offspring":
                    expected = offspring_transition_category(record)
                    declared_status = record["outcome_status"]
                else:
                    status_field = "conception_status" if kind == "mating" else "outcome_status" if kind == "pregnancy" else "current_outcome"
                    declared_status = record[status_field]
                    expected = expected_category[kind][declared_status]
                for category in TRANSITION_CATEGORY_FIELDS:
                    declared = transition[category]
                    if declared is not None and subject_id in declared and category != expected and (kind == "offspring" or category != "unknown_subject_ids"):
                        raise ValueError(
                            f"cross-record outcome contradiction: {kind} {subject_id} status {declared_status} requires {expected} or unknown, not {category} in transition {transition['transition_id']}"
                        )


def _validate_requirements(value: Any, bases: Mapping[str, Any], support_context_id: str) -> list[dict[str, Any]]:
    requirements = []
    for index, item in enumerate(_registry(value, "requirements", "requirement_id", MAX_REQUIREMENTS)):
        name = f"requirements[{index}]"
        fields = {
            "requirement_id", "domain", "role", "subject_kind", *SCOPE_FIELDS, "stage", "native_unit",
            "collection_mode", "schedule", "prespecified", "description",
        }
        _keys(item, required=fields, name=name)
        domain, role = item["domain"], item["role"]
        if domain not in EMPIRICAL_DOMAINS or role not in ROLES_BY_DOMAIN[domain] or item["subject_kind"] not in SUBJECT_KINDS:
            raise ValueError(f"{name} has an unsupported domain, role, or subject kind")
        expected_subject = {
            D1: {"parent"}, D2: {"conceptus"}, D3: {"mating", "pregnancy"},
            D4: {"support_episode"}, D5: {"stage_transition"}, D6: {"birth_cohort", "conceptus"},
            D7: {"offspring"}, D8: {"mating", "pregnancy", "birth_cohort", "offspring"},
        }[domain]
        if item["subject_kind"] not in expected_subject:
            raise ValueError(f"{name} subject kind does not match its native role")
        exact_subject = {
            "gamete_function": "parent", "endocrine_function": "parent", "reproductive_organ_function": "parent", "functional_fertility": "parent",
            "intended_edit": "conceptus", "bystander_edit": "conceptus", "off_target_edit": "conceptus", "mosaicism": "conceptus",
            "germline_transmission": "conceptus", "genotype_or_pgt_proxy": "conceptus", "mating_attempt_outcome": "mating",
            "implantation": "pregnancy", "pregnancy_maintenance": "pregnancy", "placental_function": "pregnancy", "maternal_fetal_dyad": "pregnancy",
            "stage_resolved_loss": "stage_transition", "complete_ascertainment": "stage_transition", "loss_timing_and_cause": "stage_transition",
            "human_birth_outcome": "birth_cohort", "animal_litter_outcome": "birth_cohort", "live_birth": "conceptus", "stillbirth": "conceptus",
            "congenital_defect": "conceptus", "neonatal_disposition": "conceptus", "genotype_not_birth_proxy": "conceptus",
            "own_mating": "mating", "own_pregnancy": "pregnancy", "own_birth": "birth_cohort", "own_offspring": "birth_cohort",
            "genotype_persistence_proxy": "offspring",
        }.get(role, item["subject_kind"])
        if item["subject_kind"] != exact_subject:
            raise ValueError(f"{name} role {role} requires subject kind {exact_subject}")
        if item["collection_mode"] not in COLLECTION_MODES or item["support_context_id"] != support_context_id:
            raise ValueError(f"{name} collection mode or support context is invalid")
        schedule = _times(item["schedule"], f"{name}.schedule")
        if domain == D7 and item["subject_kind"] != "offspring":
            raise ValueError(f"{name} D7 measurements must be per offspring")
        requirements.append({
            "requirement_id": item["requirement_id"], "domain": domain, "role": role, "subject_kind": item["subject_kind"],
            **{field: _text(item[field], f"{name}.{field}") for field in SCOPE_FIELDS},
            "stage": _text(item["stage"], f"{name}.stage"), "native_unit": _text(item["native_unit"], f"{name}.native_unit", maximum=100),
            "collection_mode": item["collection_mode"], "schedule": schedule,
            "prespecified": _boolean(item["prespecified"], f"{name}.prespecified"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    requirements.sort(key=lambda item: item["requirement_id"])
    return requirements


def _validate_assays(value: Any, species_id: str) -> list[dict[str, Any]]:
    assays = []
    for index, item in enumerate(_registry(value, "assays", "assay_id", MAX_ASSAYS)):
        name = f"assays[{index}]"
        fields = {
            "assay_id", "domain", "kind", "quantitative", "species_id", "reagent_id", "reagent_species_id",
            "matrix_appropriate", "stage_appropriate", "provenance", "direct_empirical", "direct_measurement", "description",
        }
        _keys(item, required=fields, name=name)
        if item["domain"] not in EMPIRICAL_DOMAINS:
            raise ValueError(f"{name}.domain is unsupported")
        assays.append({
            "assay_id": item["assay_id"], "domain": item["domain"], "kind": _text(item["kind"], f"{name}.kind"),
            "quantitative": _boolean(item["quantitative"], f"{name}.quantitative"),
            "species_id": _text(item["species_id"], f"{name}.species_id"),
            "reagent_id": _text(item["reagent_id"], f"{name}.reagent_id"),
            "reagent_species_id": _text(item["reagent_species_id"], f"{name}.reagent_species_id"),
            "matrix_appropriate": _boolean(item["matrix_appropriate"], f"{name}.matrix_appropriate"),
            "stage_appropriate": _boolean(item["stage_appropriate"], f"{name}.stage_appropriate"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
        if assays[-1]["species_id"] != species_id or assays[-1]["reagent_species_id"] != species_id:
            # Scope mismatch remains an explicit empirical insufficiency rather than silent cross-species pooling.
            pass
    assays.sort(key=lambda item: item["assay_id"])
    return assays


def _validate_qc(value: Any, assays: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    assay_ids = {item["assay_id"] for item in assays}
    records, seen = [], set()
    for index, item in enumerate(_registry(value, "qc_records", "qc_id", MAX_QC_RECORDS)):
        name = f"qc_records[{index}]"
        fields = {"qc_id", "assay_id", "component", "status", "provenance", "direct_empirical", "direct_measurement", "description"}
        _keys(item, required=fields, name=name)
        if item["assay_id"] not in assay_ids or item["component"] not in QC_COMPONENTS:
            raise ValueError(f"{name} references an undeclared assay or unsupported component")
        identity = (item["assay_id"], item["component"])
        if identity in seen:
            raise ValueError(f"{name} duplicates an assay/component QC identity")
        seen.add(identity)
        if item["status"] not in ("passed", "failed", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        records.append({
            "qc_id": item["qc_id"], "assay_id": item["assay_id"], "component": item["component"], "status": item["status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda item: item["qc_id"])
    return records


def _validate_observations(value: Any, registries: Mapping[str, Any], requirements: Sequence[Mapping[str, Any]], assays: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    subjects = _subject_index(registries)
    requirement_map = {item["requirement_id"]: item for item in requirements}
    assay_map = {item["assay_id"]: item for item in assays}
    records, per_subject = [], {}
    for index, item in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        fields = {
            "observation_id", "domain", "requirement_id", "assay_id", "subject_id", "subject_kind", *SCOPE_FIELDS,
            "scheduled_time", "actual_time", "status", "status_reason", "detection_status", "provenance",
            "direct_empirical", "direct_measurement", "native_value", "native_unit", "lod", "loq", "source_context",
            "technical_artifact_kind", "technical_artifact_count", "description",
        }
        _keys(item, required=fields, name=name)
        requirement = requirement_map.get(item["requirement_id"])
        assay = assay_map.get(item["assay_id"])
        subject_entry = subjects.get(item["subject_id"])
        if requirement is None or assay is None or subject_entry is None:
            raise ValueError(f"{name} references an undeclared requirement, assay, or subject")
        kind, subject = subject_entry
        if (
            item["domain"] != requirement["domain"] or assay["domain"] != requirement["domain"]
            or kind != requirement["subject_kind"] or item["subject_kind"] != kind
            or any(item[field] != requirement[field] or item[field] != subject[field] for field in SCOPE_FIELDS)
        ):
            raise ValueError(f"{name} domain, typed subject, or arm/stratum/generation/support scope is inconsistent")
        if item["status"] not in ("measured", "not_assessed", "unevaluable", "conflicting", "unknown"):
            raise ValueError(f"{name}.status is unsupported")
        detection = item["detection_status"]
        if detection not in ("positive", "negative", "below_lod", "below_loq", "observed_zero", "not_applicable"):
            raise ValueError(f"{name}.detection_status is unsupported")
        quantitative = assay["quantitative"]
        native_value = _native_value(item["native_value"], f"{name}.native_value", quantitative)
        lod = _decimal(item["lod"], f"{name}.lod", nullable=True, positive=True)
        loq = _decimal(item["loq"], f"{name}.loq", nullable=True, positive=True)
        if lod is not None and loq is not None and lod > loq:
            raise ValueError(f"{name}.lod cannot exceed loq")
        if not quantitative and (lod is not None or loq is not None):
            raise ValueError(f"{name} qualitative observation cannot carry numeric LOD/LOQ")
        if item["status"] == "measured":
            if detection == "positive" and (native_value is None or quantitative and native_value <= 0):
                raise ValueError(f"{name} positive detection requires a positive native value or qualitative finding")
            if detection == "negative" and native_value is None:
                raise ValueError(f"{name} negative measured finding requires a native result, not null")
            if detection == "observed_zero" and (not quantitative or native_value != 0):
                raise ValueError(f"{name} observed_zero requires an exact numeric zero")
            if detection in ("below_lod", "below_loq") and native_value is not None:
                raise ValueError(f"{name} below-LOD/LOQ native_value must be null")
            if detection == "below_lod" and lod is None or detection == "below_loq" and loq is None:
                raise ValueError(f"{name} bounded detection requires its native bound")
            if detection == "not_applicable":
                raise ValueError(f"{name} measured status requires explicit detection")
        elif native_value is not None or detection != "not_applicable" or lod is not None or loq is not None:
            raise ValueError(f"{name} nonmeasured status requires null value/bounds and not_applicable detection")
        scheduled = _decimal(item["scheduled_time"], f"{name}.scheduled_time", nonnegative=True)
        actual = _decimal(item["actual_time"], f"{name}.actual_time", nonnegative=True)
        if scheduled not in requirement["schedule"]:
            raise ValueError(f"{name}.scheduled_time is outside its requirement schedule")
        if item["source_context"] not in SOURCE_CONTEXTS or item["source_context"] != requirement["collection_mode"]:
            raise ValueError(f"{name}.source_context must exactly match the requirement collection mode")
        artifact_kind = item["technical_artifact_kind"]
        if artifact_kind not in ARTIFACT_KINDS:
            raise ValueError(f"{name}.technical_artifact_kind is unsupported")
        artifact_count = _integer(item["technical_artifact_count"], f"{name}.technical_artifact_count")
        if (artifact_kind == "none") != (artifact_count == 0):
            raise ValueError(f"{name} technical artifact kind/count are inconsistent")
        record = {
            "observation_id": item["observation_id"], "domain": item["domain"], "requirement_id": item["requirement_id"],
            "assay_id": item["assay_id"], "subject_id": item["subject_id"], "subject_kind": kind,
            **{field: item[field] for field in SCOPE_FIELDS}, "scheduled_time": scheduled, "actual_time": actual,
            "status": item["status"], "status_reason": _nullable_text(item["status_reason"], f"{name}.status_reason"),
            "detection_status": detection, "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            **_direct_flags(item, name), "native_value": native_value,
            "native_unit": _text(item["native_unit"], f"{name}.native_unit", maximum=100), "lod": lod, "loq": loq,
            "source_context": item["source_context"], "technical_artifact_kind": artifact_kind,
            "technical_artifact_count": artifact_count,
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        if record["native_unit"] != requirement["native_unit"]:
            raise ValueError(f"{name}.native_unit must exactly match its requirement; no conversion is performed")
        per_subject[item["subject_id"]] = per_subject.get(item["subject_id"], 0) + 1
        if per_subject[item["subject_id"]] > MAX_OBSERVATIONS_PER_SUBJECT:
            raise ValueError(f"observations for subject {item['subject_id']} exceed {MAX_OBSERVATIONS_PER_SUBJECT}")
        records.append(record)
    records.sort(key=lambda item: item["observation_id"])
    return records


def _validate_observation_outcome_semantics(
    registries: Mapping[str, Any], requirements: Sequence[Mapping[str, Any]], observations: Sequence[Mapping[str, Any]],
) -> None:
    requirement_map = {item["requirement_id"]: item for item in requirements}
    conceptuses = {item["conceptus_id"]: item for item in registries["conceptuses"]}
    cohorts = {item["birth_cohort_id"]: item for item in registries["birth_cohorts"]}
    for observation in observations:
        if observation["status"] != "measured" or observation["detection_status"] not in ("positive", "negative"):
            continue
        requirement = requirement_map[observation["requirement_id"]]
        detection = observation["detection_status"]
        if requirement["domain"] == D4 and requirement["role"] in SUPPORT_ROLE_BY_KIND.values():
            episode = next(item for item in registries["support_episodes"] if item["support_episode_id"] == observation["subject_id"])
            conceptus = conceptuses[episode["conceptus_id"]]
            expected = "support_survived" if detection == "positive" else "support_died"
            if conceptus["current_outcome"] != expected or episode["outcome_status"] != expected:
                raise ValueError(
                    f"{detection} support-survival observation {observation['observation_id']} contradicts conceptus/episode outcomes "
                    f"{conceptus['current_outcome']}/{episode['outcome_status']}; expected native {expected}"
                )
        if requirement["domain"] == D6:
            if observation["subject_kind"] == "conceptus":
                outcome = conceptuses[observation["subject_id"]]["current_outcome"]
                if outcome in ("unknown", "not_assessed"):
                    raise ValueError(f"{detection} birth observation {observation['observation_id']} contradicts conceptus outcome {outcome}")
                if requirement["role"] == "live_birth":
                    expected = "live_born" if detection == "positive" else "not_live_born"
                    if detection == "positive" and outcome != "live_born" or detection == "negative" and outcome == "live_born":
                        raise ValueError(f"{detection} live-birth observation {observation['observation_id']} contradicts conceptus outcome {outcome}; expected {expected}")
                if requirement["role"] == "stillbirth":
                    expected = "stillbirth" if detection == "positive" else "not_stillbirth"
                    if detection == "positive" and outcome != "stillbirth" or detection == "negative" and outcome == "stillbirth":
                        raise ValueError(f"{detection} stillbirth observation {observation['observation_id']} contradicts conceptus outcome {outcome}; expected {expected}")
            elif observation["subject_kind"] == "birth_cohort" and detection == "positive":
                outcome = cohorts[observation["subject_id"]]["outcome_status"]
                if outcome in ("unknown", "not_assessed", "zero_litter"):
                    raise ValueError(f"positive birth-cohort observation {observation['observation_id']} contradicts cohort outcome {outcome}")


def _validate_ledger(value: Any, registries: Mapping[str, Any], requirements: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    raw = _mapping(value, "evidence_ledger")
    _keys(raw, required=set(DOMAIN_LEDGER_KEYS.values()), name="evidence_ledger")
    arms = {item["arm_id"]: item for item in registries["arms"]}
    requirement_map = {item["requirement_id"]: item for item in requirements}
    ledger = {}
    for domain in EMPIRICAL_DOMAINS:
        key = DOMAIN_LEDGER_KEYS[domain]
        name = f"evidence_ledger.{key}"
        item = _mapping(raw[key], name)
        fields = {
            "status", "provenance", "treated_arm_ids", "comparator_arm_ids", "required_requirement_ids",
            "requirements_prespecified", "declared_common_completer_cluster_ids", "limitations",
        }
        _keys(item, required=fields, name=name)
        treated = _ids(item["treated_arm_ids"], f"{name}.treated_arm_ids", maximum=MAX_ARMS)
        comparators = _ids(item["comparator_arm_ids"], f"{name}.comparator_arm_ids", maximum=MAX_ARMS)
        if any(arm_id not in arms or arms[arm_id]["role"] != "treated" for arm_id in treated):
            raise ValueError(f"{name} has an invalid treated arm")
        if any(arm_id not in arms or arms[arm_id]["role"] != "comparator" for arm_id in comparators):
            raise ValueError(f"{name} has an invalid comparator arm")
        required = _ids(item["required_requirement_ids"], f"{name}.required_requirement_ids", maximum=MAX_REQUIREMENTS)
        if any(requirement_id not in requirement_map or requirement_map[requirement_id]["domain"] != domain for requirement_id in required):
            raise ValueError(f"{name} requirements must remain within their own domain")
        ledger[key] = {
            "status": _status(item["status"], f"{name}.status"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "treated_arm_ids": treated, "comparator_arm_ids": comparators, "required_requirement_ids": required,
            "requirements_prespecified": _boolean(item["requirements_prespecified"], f"{name}.requirements_prespecified"),
            "declared_common_completer_cluster_ids": _ids(
                item["declared_common_completer_cluster_ids"], f"{name}.declared_common_completer_cluster_ids", maximum=MAX_ASSIGNMENT_CLUSTERS,
            ),
            "limitations": _text(item["limitations"], f"{name}.limitations", maximum=4000),
        }
    return ledger


TRANSITION_CATEGORY_FIELDS = (
    "advanced_subject_ids", "lost_subject_ids", "validly_excluded_subject_ids", "unknown_subject_ids",
)
TRANSITION_TOPOLOGY = {
    "mating": {("mating_attempt", "conception")},
    "pregnancy": {("pregnancy", "birth_allocation")},
    "conceptus": {("conceptus", "birth"), ("conceptus", "support_exit")},
    "offspring": {("birth", "developmental_followup")},
}


def _transition_accounting(
    transitions: Sequence[Mapping[str, Any]], subjects: Mapping[str, tuple[str, Mapping[str, Any]]], issues: _Issues | None = None,
) -> list[dict[str, Any]]:
    rows = []
    allocations_by_stage = {}
    for transition in transitions:
        label = f"stage transition {transition['transition_id']}"
        allocated = transition["allocated_subject_ids"]
        allocated_set = set(allocated)
        kinds = set()
        allocated_kinds = set()
        category_subject_ids = list(allocated)
        for field in TRANSITION_CATEGORY_FIELDS:
            if transition[field] is not None:
                category_subject_ids.extend(transition[field])
        for subject_id in category_subject_ids:
            entry = subjects.get(subject_id)
            if entry is None or entry[0] in ("generation", "stage_transition"):
                raise ValueError(f"{label} has an orphan or invalid allocated/category subject {subject_id}")
            kinds.add(entry[0])
            if subject_id in allocated_set:
                allocated_kinds.add(entry[0])
            if any(entry[1][field] != transition[field] for field in SCOPE_FIELDS):
                raise ValueError(f"{label} allocates a subject across arm/stratum/generation/support scope")
            if any(entry[1][field] != transition[field] for field in ("assignment_cluster_id", "founding_lineage_id")):
                raise ValueError(f"{label} subject {subject_id} must match the transition's exact assignment and founding clusters; cross-founder pooling is not allowed")
        if allocated:
            if len(allocated_kinds) != 1:
                raise ValueError(f"{label} must allocate exactly one native subject kind, not {sorted(allocated_kinds)}")
            allocated_kind = next(iter(allocated_kinds))
            direction = (transition["from_stage"], transition["to_stage"])
            if direction not in TRANSITION_TOPOLOGY.get(allocated_kind, set()):
                raise ValueError(f"{label} has invalid or reversed native stage topology {direction} for subject kind {allocated_kind}")
            stage_key = (allocated_kind, *direction, *(transition[field] for field in SCOPE_FIELDS))
        else:
            stage_key = ("empty", transition["from_stage"], transition["to_stage"], *(transition[field] for field in SCOPE_FIELDS))
        for subject_id in allocated:
            previous = allocations_by_stage.setdefault((stage_key, subject_id), transition["transition_id"])
            if previous != transition["transition_id"]:
                raise ValueError(f"subject {subject_id} is allocated more than once at native stage {stage_key}: {previous} and {transition['transition_id']}")
        if len(kinds) > 1 and issues is not None:
            issues.add("cross_subject_type_transition_pooling", f"{label} pools subject types {sorted(kinds)}; native denominators must remain typed.")
        categories = {field: transition[field] for field in TRANSITION_CATEGORY_FIELDS}
        known_lists = [value for value in categories.values() if value is not None]
        known_union = set().union(*(set(value) for value in known_lists)) if known_lists else set()
        overlap = sum(len(value) for value in known_lists) - len(known_union)
        outside = known_union - allocated_set
        conserved = (
            all(value is not None for value in categories.values()) and not outside and not overlap
            and known_union == allocated_set and sum(len(value) for value in known_lists) == len(allocated)
        )
        if issues is not None:
            if not allocated:
                issues.add("empty_allocation_denominator", f"{label} has a 0/0 undefined denominator, not 0%.")
            if any(value is None for value in categories.values()):
                issues.add("unknown_transition_accounting", f"{label} has null transition categories; unknown is not zero.")
            if outside or overlap:
                issues.add("post_allocation_denominator_erasure", f"{label} has overlapping or post-allocation subject IDs outside the allocated denominator.")
            if not conserved:
                issues.add("transition_not_conserved", f"{label} must conserve allocated = advanced + lost + validly_excluded + unknown without denominator erasure.")
            if transition["unknown_subject_ids"]:
                issues.add("unknown_loss_not_absence", f"{label} has explicit unknown dispositions; they are not absence or observed zero loss.")
            if transition["provenance"]["record_kind"] != "measured":
                issues.add("nonmeasured_transition_provenance", f"{label} provenance is {transition['provenance']['record_kind']}, not measured.")
        counts = {"allocated_n": len(allocated)}
        for field, value in categories.items():
            counts[field.removesuffix("_subject_ids") + "_n"] = None if value is None else len(value)
        rows.append({
            "transition_id": transition["transition_id"], **{field: transition[field] for field in SCOPE_FIELDS},
            "from_stage": transition["from_stage"], "to_stage": transition["to_stage"],
            "allocated_subject_ids": list(allocated), **{field: None if value is None else list(value) for field, value in categories.items()},
            **counts, "conservation_valid": conserved,
            "advanced_over_allocated": None, "lost_over_allocated": None,
            "rate_status": "undefined_zero_denominator" if not allocated else "not_computed_native_counts_only",
            "observed_zero_lost": bool(allocated) and conserved and categories["unknown_subject_ids"] == [] and categories["lost_subject_ids"] == [],
            "unknown_is_not_zero": True,
        })
    return rows


def _qc_issues(
    assay: Mapping[str, Any], requirement: Mapping[str, Any], qc_by_identity: Mapping[tuple[str, str], Mapping[str, Any]],
) -> list[tuple[str, str]]:
    issues = []
    label = f"assay {assay['assay_id']} / requirement {requirement['requirement_id']}"
    for component in _required_qc_components(assay, requirement):
        record = qc_by_identity.get((assay["assay_id"], component))
        if record is None:
            issues.append(("missing_assay_qc", f"{label} lacks required {component} QC."))
            continue
        if record["status"] != "passed":
            issues.append(("qc_not_passed", f"{label} has {record['status']} {component} QC."))
        if record["provenance"]["record_kind"] != "measured" or not record["direct_empirical"] or not record["direct_measurement"]:
            issues.append(("nonmeasured_qc", f"{label} {component} QC is not direct measured-provenance evidence."))
    return issues


def _evaluate_observation(
    observation: Mapping[str, Any], subjects: Mapping[str, tuple[str, Mapping[str, Any]]], requirement: Mapping[str, Any], assay: Mapping[str, Any],
    qc_by_identity: Mapping[tuple[str, str], Mapping[str, Any]], species_id: str, model_class: str,
) -> tuple[str, list[tuple[str, str]]]:
    label = f"Observation {observation['observation_id']}"
    subject = subjects[observation["subject_id"]][1]
    issues = []
    for kind, item in (("record", observation), ("subject", subject), ("assay", assay)):
        if item["provenance"]["record_kind"] != "measured":
            issues.append(("nonmeasured_provenance", f"{label} {kind} provenance is {item['provenance']['record_kind']}, not measured."))
    if not observation["direct_empirical"] or not observation["direct_measurement"]:
        issues.append(("not_direct_measurement", f"{label} is proxy/inferred rather than direct empirical measurement."))
    if not assay["direct_empirical"] or not assay["direct_measurement"]:
        issues.append(("assay_not_direct", f"{label} assay is not direct empirical measurement."))
    issues.extend(_qc_issues(assay, requirement, qc_by_identity))
    if observation["status"] != "measured":
        issues.append(("observation_not_measured", f"{label} remains {observation['status']}: {observation['status_reason'] or 'no reason declared'}."))
    expected_kind, expected_quantitative = _expected_assay(requirement)
    if assay["kind"] != expected_kind or assay["quantitative"] is not expected_quantitative:
        issues.append(("assay_role_mismatch", f"{label} assay kind/quantitation does not match its native functional or molecular role."))
    if requirement["domain"] == D4:
        conceptus = subjects[subject["conceptus_id"]][1]
        expected_support_role = SUPPORT_ROLE_BY_KIND.get(requirement["stage"])
        entry_rules, exit_rules = SUPPORT_STAGE_RULES.get(requirement["stage"], (frozenset(), frozenset()))
        if (
            subject["support_kind"] != requirement["stage"]
            or requirement["role"] != expected_support_role and requirement["role"] != "device_run_status_proxy"
            or subject["entry_stage"] not in entry_rules or subject["exit_stage"] not in exit_rules
            or conceptus["entry_stage"] != subject["entry_stage"] or conceptus["lineage_stage"] != subject["exit_stage"]
        ):
            issues.append(("support_requirement_stage_mismatch", f"{label} requirement role/stage/support kind does not match actual episode entry/exit and conceptus lineage stages."))
    if (
        assay["species_id"] != species_id or assay["reagent_species_id"] != species_id
        or not assay["matrix_appropriate"] or not assay["stage_appropriate"]
    ):
        issues.append(("species_reagent_matrix_or_stage_mismatch", f"{label} species/reagent/matrix/stage does not exactly match the native report scope."))
    if observation["scheduled_time"] != observation["actual_time"]:
        issues.append(("actual_observation_time_mismatch", f"{label} actual observation time differs from the exact prespecified native time."))
    detection = observation["detection_status"]
    value = observation["native_value"]
    if detection == "observed_zero" and (observation["lod"] is not None or observation["loq"] is not None):
        issues.append(("observed_zero_with_detection_bound", f"{label} cannot combine observed zero with LOD/LOQ bounds."))
    if detection == "positive" and isinstance(value, Decimal):
        if observation["lod"] is not None and value < observation["lod"]:
            issues.append(("positive_below_lod", f"{label} positive value is below its exact LOD."))
        if observation["loq"] is not None and value < observation["loq"]:
            issues.append(("positive_below_loq", f"{label} positive value is below its exact LOQ."))
    disposition = subject.get("disposition")
    if disposition is not None:
        nullable = [value for key, value in disposition.items() if key not in ("reason", "terminal_time", "terminal_prescheduled")]
        if any(value is None for value in nullable) or disposition["unknown_disposition"] is not False:
            issues.append(("unknown_disposition", f"{label} subject has unknown/null disposition; null is not a negative outcome."))
        terminal_time = disposition.get("terminal_time")
        if terminal_time is not None and observation["actual_time"] > terminal_time:
            issues.append(("observation_after_terminal_disposition", f"{label} occurs after the subject's exact terminal disposition."))
        if requirement["collection_mode"] == "terminal" and (
            terminal_time is None or observation["actual_time"] != terminal_time or disposition.get("terminal_prescheduled") is not True
        ):
            issues.append(("unscheduled_terminal_assessment", f"{label} terminal assessment lacks exact prescheduled terminal identity/time."))
    if requirement["role"] in PROXY_ROLES:
        issues.append(("proxy_cannot_substitute_native_function", f"{label} role {requirement['role']} is a proxy and cannot satisfy a functional/developmental/reproductive gate."))
    if requirement["domain"] == D3 and model_class == "human" and requirement["collection_mode"] != "clinical":
        issues.append(("human_clinical_context_required", f"{label} human pregnancy evidence must remain clinical, not a fabricated animal mating/research biopsy design."))
    if not issues:
        if detection in ("below_lod", "below_loq"):
            return "measured_bound_declared", []
        if detection in ("negative", "observed_zero"):
            return "measured_negative_declared", []
        return "measured_declared", []
    kind = observation["provenance"]["record_kind"]
    if kind == "synthetic":
        return "synthetic_declared", issues
    if kind in ("derived", "model"):
        return "inferred_only", issues
    return "insufficient", issues


def _subject_ids_for_requirement(requirement: Mapping[str, Any], registries: Mapping[str, Any]) -> list[str]:
    kind = requirement["subject_kind"]
    registry_name = SUBJECT_REGISTRY_BY_KIND[kind]
    ids = []
    if _domain_matches_birth_conceptus(requirement, registries):
        allocated = {
            conceptus_id for cohort in registries["birth_cohorts"] for conceptus_id in cohort["conceptus_ids"]
        }
    else:
        allocated = None
    participating_parent_ids = None
    if kind == "parent":
        participating_parent_ids = {
            parent_id
            for source_registry, fields in (
                ("matings", ("sire_parent_id", "dam_parent_id")),
                ("pregnancies", ("genetic_sire_parent_id", "genetic_dam_parent_id", "gestational_carrier_parent_id")),
                ("conceptuses", ("genetic_sire_parent_id", "genetic_dam_parent_id", "gestational_carrier_parent_id")),
            )
            for record in registries[source_registry]
            for field in fields
            if (parent_id := record[field]) is not None
        }
    support_conceptuses = {item["conceptus_id"]: item for item in registries["conceptuses"]} if requirement["domain"] == D4 else {}
    for item in registries[registry_name]:
        subject_id = item[ID_FIELD_BY_KIND[kind]]
        if any(item[field] != requirement[field] for field in SCOPE_FIELDS):
            continue
        if requirement["domain"] == D4:
            expected_role = SUPPORT_ROLE_BY_KIND.get(requirement["stage"])
            entry_rules, exit_rules = SUPPORT_STAGE_RULES.get(requirement["stage"], (frozenset(), frozenset()))
            conceptus = support_conceptuses[item["conceptus_id"]]
            if (
                item["support_kind"] != requirement["stage"]
                or requirement["role"] != expected_role and requirement["role"] != "device_run_status_proxy"
                or item["entry_stage"] not in entry_rules or item["exit_stage"] not in exit_rules
                or conceptus["entry_stage"] != item["entry_stage"] or conceptus["lineage_stage"] != item["exit_stage"]
            ):
                continue
        if allocated is not None and subject_id not in allocated:
            continue
        if kind == "parent" and subject_id not in participating_parent_ids:
            continue
        ids.append(subject_id)
    return sorted(ids)


def _domain_matches_birth_conceptus(requirement: Mapping[str, Any], registries: Mapping[str, Any]) -> bool:
    return requirement["domain"] == D6 and requirement["subject_kind"] == "conceptus"


def _offspring_rearing_components(
    registries: Mapping[str, Any], links: Sequence[Mapping[str, Any]], budget: _WorkBudget,
) -> dict[str, str]:
    children = {item["offspring_id"]: item for item in registries["offspring"]}
    rearing_links = [item for item in links if item["link_kind"] == "rearing"]
    budget.charge_graph(3 * len(children) + len(rearing_links))

    def component_map(join_birth_clusters: bool) -> tuple[dict[str, str], dict[str, str]]:
        parent = {child_id: child_id for child_id in children}

        def find(child_id: str) -> str:
            root = child_id
            while parent[root] != root:
                root = parent[root]
            while parent[child_id] != child_id:
                next_id = parent[child_id]
                parent[child_id] = root
                child_id = next_id
            return root

        def union(left: str, right: str) -> None:
            left_root, right_root = find(left), find(right)
            if left_root != right_root:
                parent[right_root] = left_root

        if join_birth_clusters:
            birth_owners = {}
            for child_id, child in children.items():
                cluster_id = child["birth_cluster_id"]
                if cluster_id in birth_owners:
                    union(birth_owners[cluster_id], child_id)
                else:
                    birth_owners[cluster_id] = child_id
        rearer_owners = {}
        for link in rearing_links:
            rearer_id, child_id = link["from_id"], link["to_id"]
            if rearer_id in rearer_owners:
                union(rearer_owners[rearer_id], child_id)
            else:
                rearer_owners[rearer_id] = child_id
        roots = {child_id: find(child_id) for child_id in children}
        members = {}
        for child_id, root in roots.items():
            members.setdefault(root, []).append(child_id)
        return roots, members

    actual_roots, actual_members = component_map(False)
    declared_by_root = {}
    for root, member_ids in actual_members.items():
        declared_by_root[root] = {children[child_id]["rearing_cluster_id"] for child_id in member_ids}
        if len(declared_by_root[root]) != 1:
            raise ValueError(f"actual shared-rearing component {root} has incompatible declared rearing clusters {sorted(declared_by_root[root])}")
    roots_by_declared = {}
    for child_id, root in actual_roots.items():
        child = children[child_id]
        declared_key = (*(child[field] for field in SCOPE_FIELDS), child["rearing_cluster_id"])
        roots_by_declared.setdefault(declared_key, set()).add(root)
    if any(len(roots) != 1 for roots in roots_by_declared.values()):
        raise ValueError("declared rearing_cluster_id spans distinct actual rearing components")

    _, independence_members = component_map(True)
    labels = {}
    for member_ids in independence_members.values():
        rearing_ids = {children[child_id]["rearing_cluster_id"] for child_id in member_ids}
        birth_ids = {children[child_id]["birth_cluster_id"] for child_id in member_ids}
        if len(rearing_ids) == 1:
            label = next(iter(rearing_ids))
        elif len(birth_ids) == 1:
            label = next(iter(birth_ids))
        else:
            label = "offspring-component:" + min(member_ids)
        for child_id in member_ids:
            labels[child_id] = label
    return labels


def _birth_independence_components(
    registries: Mapping[str, Any], links: Sequence[Mapping[str, Any]], budget: _WorkBudget,
) -> dict[str, str]:
    """D6 components combining assignment, litter, recipient, and birth allocation."""
    conceptuses = {item["conceptus_id"]: item for item in registries["conceptuses"]}
    cohorts = {item["birth_cohort_id"]: item for item in registries["birth_cohorts"]}
    pregnancies = {item["pregnancy_id"]: item for item in registries["pregnancies"]}
    nodes = set(conceptuses) | set(cohorts)
    budget.charge_graph(3 * len(nodes) + len(links))
    parent = {subject_id: subject_id for subject_id in nodes}

    def find(subject_id: str) -> str:
        root = subject_id
        while parent[root] != root:
            root = parent[root]
        while parent[subject_id] != subject_id:
            next_id = parent[subject_id]
            parent[subject_id] = root
            subject_id = next_id
        return root

    def union(left: str, right: str) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    def union_by_keys(items: Mapping[str, Mapping[str, Any]], field: str) -> None:
        owners = {}
        for subject_id, item in items.items():
            key = (*(item[scope_field] for scope_field in SCOPE_FIELDS), item[field])
            if key[-1] is None:
                continue
            if key in owners:
                union(owners[key], subject_id)
            else:
                owners[key] = subject_id

    union_by_keys(conceptuses, "gestational_carrier_parent_id")
    union_by_keys(conceptuses, "assignment_cluster_id")
    union_by_keys(conceptuses, "founding_lineage_id")
    union_by_keys(conceptuses, "source_pregnancy_id")
    union_by_keys(cohorts, "litter_cluster_id")
    union_by_keys(cohorts, "assignment_cluster_id")
    union_by_keys(cohorts, "founding_lineage_id")
    union_by_keys(cohorts, "pregnancy_id")
    for cohort_id, cohort in cohorts.items():
        for conceptus_id in cohort["conceptus_ids"]:
            union(cohort_id, conceptus_id)
    for link in links:
        if link["link_kind"] != "birth_allocation":
            continue
        if link["from_id"] in conceptuses and link["to_id"] in cohorts:
            union(link["from_id"], link["to_id"])
    members = {}
    for subject_id in nodes:
        members.setdefault(find(subject_id), []).append(subject_id)
    labels = {}
    for member_ids in members.values():
        assignment_ids = {
            item["assignment_cluster_id"] for subject_id in member_ids
            for item in (conceptuses.get(subject_id) or cohorts[subject_id],)
        }
        recipient_ids = {
            item["gestational_carrier_parent_id"] for subject_id in member_ids
            for item in (conceptuses.get(subject_id) or pregnancies[cohorts[subject_id]["pregnancy_id"]],)
        }
        litter_ids = {cohorts[subject_id]["litter_cluster_id"] for subject_id in member_ids if subject_id in cohorts}
        if len(assignment_ids) == 1:
            label = next(iter(assignment_ids))
        elif len(recipient_ids) == 1 and None not in recipient_ids:
            label = "gestational-recipient:" + next(iter(recipient_ids))
        elif len(litter_ids) == 1:
            label = next(iter(litter_ids))
        else:
            label = "birth-component:" + min(member_ids)
        for subject_id in member_ids:
            labels[subject_id] = label
    return labels


def _independent_cluster(
    domain: str, subject: Mapping[str, Any], rearing_components: Mapping[str, str] | None = None,
    birth_components: Mapping[str, str] | None = None,
) -> str:
    if domain == D6 and birth_components is not None:
        subject_id = subject["conceptus_id"] if domain == D6 and "conceptus_id" in subject else subject["birth_cohort_id"]
        return birth_components[subject_id]
    if domain == D7:
        return rearing_components[subject["offspring_id"]] if rearing_components is not None else subject["birth_cluster_id"]
    if domain == D8:
        return subject["founding_lineage_id"]
    return subject["assignment_cluster_id"]


def _support_run_component_count(episodes: Sequence[Mapping[str, Any]], budget: _WorkBudget) -> tuple[int, int]:
    """Conceptus components joined by conceptus identity and transitive device/culture sharing."""
    budget.charge_graph(3 * len(episodes))
    parent = {item["conceptus_id"]: item["conceptus_id"] for item in episodes}

    def find(subject_id: str) -> str:
        root = subject_id
        while parent[root] != root:
            root = parent[root]
        while parent[subject_id] != subject_id:
            next_id = parent[subject_id]
            parent[subject_id] = root
            subject_id = next_id
        return root

    def union(left: str, right: str) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    run_owners = {}
    missing_run_identity = 0
    for item in episodes:
        conceptus_id = item["conceptus_id"]
        run_ids = [item["device_run_id"], item["culture_run_id"]]
        missing_run_identity += sum(run_id is None for run_id in run_ids)
        for run_id in run_ids:
            if run_id is None:
                continue
            if run_id in run_owners:
                union(run_owners[run_id], conceptus_id)
            else:
                run_owners[run_id] = conceptus_id
    components = {find(conceptus_id) for conceptus_id in parent}
    return len(components), missing_run_identity


def _disposition_counts(subject_ids: Sequence[str], subjects: Mapping[str, tuple[str, Mapping[str, Any]]]) -> dict[str, Any]:
    categories = {
        "early_death": [], "withdrawn_or_lost": [], "validly_excluded": [], "unknown_disposition": [],
        "destructive_sampling": [], "loss_to_followup": [],
    }
    for subject_id in subject_ids:
        disposition = subjects[subject_id][1].get("disposition")
        if disposition is None:
            continue
        for field in categories:
            value = disposition[field]
            if value is True or field == "unknown_disposition" and value is not False:
                categories[field].append(subject_id)
    payload = {"allocated_subject_ids": sorted(subject_ids), "allocated_n": len(subject_ids)}
    for field, ids in categories.items():
        payload[f"{field}_subject_ids"] = sorted(ids)
        payload[f"{field}_n"] = len(ids)
    return payload


def _empty_summary() -> dict[str, Any]:
    return {
        "cohort_accounting": [], "requirement_time_accounting": [], "common_completer_map": [],
        "stage_transition_accounting": [], "positive_detection_observation_ids": [],
        "negative_detection_observation_ids": [], "bound_only_observation_ids": [],
        "unknown_missing_conflicting_observation_ids": [], "final_common_completer_cluster_ids": [],
        "required_combinations": 0, "gap_count": 0, "gaps": [], "gaps_truncated": False,
        "independent_assignment_cluster_floor": 2, "completeness_floor_is_not_power": True,
    }


def _applicability(document: Mapping[str, Any], domain: str) -> Mapping[str, Any]:
    code = next(code for code, value in DOMAIN_CODES.items() if value == domain)
    return document["research_scope"]["domain_applicability"][code]


def _base_issues(entry: Mapping[str, Any], domain: str, root_kind: str, issues: _Issues) -> None:
    kind = root_kind if root_kind != "measured" else entry["provenance"]["record_kind"]
    if kind != "measured":
        issues.add("nonmeasured_domain_provenance", f"{domain} has {kind} root/domain provenance, not measured provenance.")
    if entry["status"] == "not_assessed":
        issues.add("not_assessed", f"{domain} is not_assessed; missing evidence remains unknown.")
    elif entry["status"] == "insufficient":
        issues.add("declared_insufficient", f"{domain} is declared insufficient; attempted weak evidence is not complete.")
    if not entry["requirements_prespecified"]:
        issues.add("not_prespecified", f"{domain} requirements/schedules are not prespecified.")


def _gate_status(entry: Mapping[str, Any], root_kind: str, issues: _Issues) -> str:
    if entry["status"] == "not_assessed":
        return "not_assessed"
    if entry["status"] == "insufficient":
        return "insufficient"
    kind = root_kind if root_kind != "measured" else entry["provenance"]["record_kind"]
    if kind == "synthetic":
        return "synthetic_only"
    if kind in ("derived", "model"):
        return "inferred_only"
    return "measured_complete_for_research_evidence" if not issues.reasons else "insufficient"


def _scope_product(applicability: Mapping[str, Any]) -> set[tuple[str, str, str, str]]:
    return {
        (arm_id, stratum_id, generation_id, support_context_id)
        for arm_id in applicability["arm_ids"] for stratum_id in applicability["stratum_ids"]
        for generation_id in applicability["generation_ids"] for support_context_id in applicability["support_context_ids"]
    }


def _domain_requirement_issues(
    document: Mapping[str, Any], domain: str, entry: Mapping[str, Any], required: Sequence[Mapping[str, Any]],
    scope_product: set[tuple[str, str, str, str]], issues: _Issues,
) -> None:
    applicability = _applicability(document, domain)
    declared = [item for item in document["requirements"] if item["domain"] == domain]
    if {item["requirement_id"] for item in required} != {item["requirement_id"] for item in declared}:
        issues.add("unselected_declared_requirement", f"{domain} must select every declared requirement without erasing native scope.")
    if not required:
        issues.add("missing_required_requirements", f"{domain} declares no native requirements.")
    actual_scopes = {tuple(item[field] for field in SCOPE_FIELDS) for item in required}
    if actual_scopes != scope_product:
        issues.add("applicability_scope_mismatch", f"{domain} requirement scopes do not exactly match its structured applicability rationale and arm/stratum/generation/support scope.")
    selected_arms = set(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
    if selected_arms != set(applicability["arm_ids"]):
        issues.add("applicability_arm_mismatch", f"{domain} selected arms differ from its exact applicability scope.")
    declared_treated = {item["arm_id"] for item in document["arms"] if item["role"] == "treated"}
    declared_negative = {item["arm_id"] for item in document["arms"] if item["role"] == "comparator" and item["control_kind"] in NEGATIVE_CONTROL_KINDS}
    if set(entry["treated_arm_ids"]) != declared_treated or not declared_negative.issubset(set(entry["comparator_arm_ids"])):
        issues.add("unselected_treated_or_negative_arm", f"{domain} must select every treated and declared negative-control arm.")
    required_controls = set(document["research_scope"]["required_control_kinds"])
    selected_controls = {item["control_kind"] for item in document["arms"] if item["arm_id"] in entry["comparator_arm_ids"]}
    if not required_controls.issubset(selected_controls) or not selected_controls.intersection({"untreated", "mock", "vehicle", "route"}):
        issues.add("control_scope_mismatch", f"{domain} lacks required matched negative controls; controls cannot be pooled across scopes.")
    roles = {item["role"] for item in required}
    mandatory = set(REQUIRED_ROLES[domain])
    if domain == D3 and document["model_class"] == "animal":
        mandatory.add("mating_attempt_outcome")
    elif domain == D4:
        mandatory = {SUPPORT_ROLE_BY_KIND[kind] for kind in document["support_context"]["support_kinds"]}
    elif domain == D6:
        mandatory.add("human_birth_outcome" if document["model_class"] == "human" else "animal_litter_outcome")
    if not mandatory.issubset(roles):
        issues.add("native_functional_subgate_missing", f"{domain} lacks required native roles {sorted(mandatory - roles)}; proxies or other stages cannot substitute.")
    for scope in scope_product:
        scoped_roles = {
            item["role"] for item in required
            if tuple(item[field] for field in SCOPE_FIELDS) == scope
        }
        if not mandatory.issubset(scoped_roles):
            issues.add(
                "native_scope_role_missing",
                f"{domain} native scope {scope} lacks mandatory roles {sorted(mandatory - scoped_roles)}; every arm/stratum/generation/support context must declare the full expected role set independently.",
            )
    for item in required:
        if not item["prespecified"]:
            issues.add("not_prespecified", f"{domain} requirement {item['requirement_id']} is not prespecified.")
        if not item["schedule"]:
            issues.add("empty_requirement_schedule", f"{domain} requirement {item['requirement_id']} has an empty schedule.")
        if item["role"] in PROXY_ROLES:
            issues.add(("proxy_scope_not_completion"), f"{domain} requirement {item['requirement_id']} is proxy-only and cannot establish completeness.")
        if item["domain"] == D7 and len(item["schedule"]) < 2:
            issues.add("longitudinal_schedule_required", f"D7 requirement {item['requirement_id']} needs at least two exact longitudinal times; survivor-only cross-sectional data cannot substitute.")
        if item["domain"] == D4:
            expected_role = SUPPORT_ROLE_BY_KIND.get(item["stage"])
            if item["role"] != expected_role and item["role"] != "device_run_status_proxy":
                issues.add("ex_utero_support_stage_mismatch", f"D4 requirement {item['requirement_id']} relabels preimplantation, postimplantation, or artificial-womb support.")
        if _model_is_human(document) and item["domain"] in (D1, D3, D6, D7, D8) and item["collection_mode"] != "clinical":
            issues.add("human_clinical_context_required", f"{domain} human requirement {item['requirement_id']} cannot fabricate animal research mating, biopsy, necropsy, or housing context.")


def _model_is_human(document: Mapping[str, Any]) -> bool:
    return document["model_class"] == "human"


def _domain_gate(
    domain: str, root_kind: str, document: Mapping[str, Any], registries: Mapping[str, Any], ledger: Mapping[str, Any],
    observation_eligibility: Mapping[str, tuple[str, list[tuple[str, str]]]],
    rearing_components: Mapping[str, str], birth_components: Mapping[str, str], budget: _WorkBudget,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    key = DOMAIN_LEDGER_KEYS[domain]
    entry = ledger[key]
    applicability = _applicability(document, domain)
    if not applicability["applicable"]:
        if _empirical_core.is_non_applicable_populated(
            domain,
            entry=None,
            requirements=registries["requirements"],
            observations=document["observations"],
            populated=bool(entry.get("required_requirement_ids")),
        ):
            reason = f"{domain} is marked not_applicable in research_scope.domain_applicability but has populated requirements, observations, or a non-not_assessed ledger entry."
            budget.charge_blocking(1)
            gate = {
                "domain": domain, "applicable": False, "evidence_status": "insufficient",
                "gate_passed_for_research_evidence": False,
                "blocking_codes": ["populated_domain_marked_not_applicable"],
                "blocking_reasons": [reason],
                "applicability": applicability, "limitations": entry["limitations"],
            }
            return gate, _empty_summary(), {"required_combinations": 0, "candidate_scopes": 0, "blocking_reasons": 1}
        gate = {
            "domain": domain, "applicable": False, "evidence_status": "not_applicable",
            "gate_passed_for_research_evidence": False, "blocking_codes": [], "blocking_reasons": [],
            "applicability": applicability, "limitations": entry["limitations"],
        }
        return gate, _empty_summary(), {"required_combinations": 0, "candidate_scopes": 0, "blocking_reasons": 0}
    scope_cardinality = math.prod(len(applicability[field]) for field in ("arm_ids", "stratum_ids", "generation_ids", "support_context_ids"))
    budget.charge_candidates(domain, scope_cardinality)
    scope_product = _scope_product(applicability)
    ordered_scopes = sorted(scope_product)
    issues, gaps = _Issues(budget), _Gaps()
    _base_issues(entry, domain, root_kind, issues)
    for link in registries["lineage_links"]:
        if link["provenance"]["record_kind"] != "measured":
            issues.add("nonmeasured_lineage_provenance", f"{domain} lineage link {link['link_id']} provenance is {link['provenance']['record_kind']}, not measured.")
    for cluster in registries["assignment_clusters"]:
        if cluster["provenance"]["record_kind"] != "measured":
            issues.add("nonmeasured_assignment_provenance", f"{domain} assignment cluster {cluster['cluster_id']} provenance is {cluster['provenance']['record_kind']}, not measured.")
    for formulation in registries["formulations"]:
        if formulation["provenance"]["record_kind"] != "measured":
            issues.add("nonmeasured_formulation_provenance", f"{domain} formulation {formulation['formulation_id']} provenance is {formulation['provenance']['record_kind']}, not measured.")
    requirement_map = {item["requirement_id"]: item for item in registries["requirements"]}
    required = [requirement_map[item] for item in entry["required_requirement_ids"]]
    _domain_requirement_issues(document, domain, entry, required, scope_product, issues)
    subjects = _subject_index(registries)
    expected_by_requirement = {}
    for item in required:
        expected = _subject_ids_for_requirement(item, registries)
        expected_by_requirement[item["requirement_id"]] = expected
        budget.charge_candidates(domain, max(1, len(expected) * len(item["schedule"])))
    if domain in (D3, D4, D6):
        parents_by_id = {item["parent_id"]: item for item in registries["parents"]}
        for scope in ordered_scopes:
            if domain == D3:
                scoped = [item for item in registries["pregnancies"] if tuple(item[field] for field in SCOPE_FIELDS) == scope]
                independent = {parents_by_id[item["gestational_carrier_parent_id"]]["assignment_cluster_id"] for item in scoped}
                code = "shared_gestational_recipient_pseudoreplication"
            elif domain == D4:
                scoped = [item for item in registries["support_episodes"] if tuple(item[field] for field in SCOPE_FIELDS) == scope]
                independent, missing_run_identity = _support_run_component_count(scoped, budget)
                if missing_run_identity:
                    issues.add("missing_support_run_identity", f"{domain} scope {scope} has {missing_run_identity} unknown relevant device/culture run dimensions; no explicit justified nonapplicability was declared, so independence remains unknown.")
                code = "shared_culture_or_device_run_pseudoreplication"
            else:
                scoped = [item for item in registries["birth_cohorts"] if tuple(item[field] for field in SCOPE_FIELDS) == scope]
                independent = {item["litter_cluster_id"] for item in scoped}
                code = "shared_litter_pseudoreplication"
            independent_count = independent if isinstance(independent, int) else len(independent)
            if independent_count < 2:
                issues.add(code, f"{domain} scope {scope} has only {independent_count} independent recipient/litter/support-run clusters; shared recipients, litters, culture runs, and device runs never create biological n.")

    observations_by_key: dict[tuple[str, str, Decimal], list[Mapping[str, Any]]] = {}
    for observation in document["observations"]:
        if observation["domain"] == domain:
            observations_by_key.setdefault((observation["requirement_id"], observation["subject_id"], observation["scheduled_time"]), []).append(observation)

    requirement_rows, common_map, cohort_rows = [], [], []
    eligible_by_requirement = {}
    required_combinations = 0
    for item in required:
        requirement_id = item["requirement_id"]
        expected = expected_by_requirement[requirement_id]
        if not expected:
            issues.add("missing_native_subjects", f"{domain} requirement {requirement_id} has no native typed subjects in its exact scope.")
        combination_count = len(expected) * len(item["schedule"])
        required_combinations += combination_count
        budget.charge_required(domain, combination_count)
        eligible_subjects, eligible_clusters = set(), set()
        for subject_id in expected:
            subject = subjects[subject_id][1]
            subject_ok = True
            for occurrence_time in item["schedule"]:
                matches = observations_by_key.get((requirement_id, subject_id, occurrence_time), [])
                present, absent, bounds, unknown, eligible_at_time = set(), set(), set(), set(), set()
                if len(matches) != 1:
                    subject_ok = False
                    unknown.add(subject_id)
                    code = "missing_required_observation" if not matches else "duplicate_conflicting_or_technical_repeat"
                    issues.add(code, f"{domain} requirement {requirement_id} subject {subject_id} has {len(matches)} observations at exact native time {occurrence_time}; artifacts never increase independent n.")
                    gaps.add({
                        "requirement_id": requirement_id, "subject_id": subject_id, "time": occurrence_time,
                        "arm_id": item["arm_id"], "stratum_id": item["stratum_id"], "generation_id": item["generation_id"],
                        "support_context_id": item["support_context_id"], "code": code,
                    })
                else:
                    observation = matches[0]
                    _, record_issues = observation_eligibility[observation["observation_id"]]
                    issues.extend(record_issues)
                    if record_issues:
                        subject_ok = False
                    if observation["status"] != "measured":
                        unknown.add(subject_id)
                    elif observation["detection_status"] == "positive":
                        present.add(subject_id)
                    elif observation["detection_status"] in ("negative", "observed_zero"):
                        absent.add(subject_id)
                    elif observation["detection_status"] in ("below_lod", "below_loq"):
                        bounds.add(subject_id)
                    if not record_issues:
                        eligible_at_time.add(subject_id)
                cluster_id = _independent_cluster(domain, subject, rearing_components, birth_components)
                requirement_rows.append({
                    "requirement_id": requirement_id, "role": item["role"], "subject_kind": item["subject_kind"],
                    **{field: item[field] for field in SCOPE_FIELDS}, "time": occurrence_time,
                    "assignment_cluster_id": cluster_id, "subject_id": subject_id,
                    **_disposition_counts([subject_id], subjects),
                    "independent_cluster_n": 1, "minimum_required_independent_clusters": 2,
                    "measured_present_subject_ids": sorted(present), "measured_present_n": len(present),
                    "measured_absent_subject_ids": sorted(absent), "measured_absent_n": len(absent),
                    "below_lod_loq_subject_ids": sorted(bounds), "below_lod_loq_n": len(bounds),
                    "unknown_missing_conflicting_subject_ids": sorted(unknown), "unknown_missing_conflicting_n": len(unknown),
                    "measured_provenance_eligible_subject_ids": sorted(eligible_at_time),
                    "measured_provenance_eligible_n": len(eligible_at_time),
                    "independent_cluster_floor_is_not_power": True,
                })
            if domain == D7 and subject_ok:
                disposition = subject["disposition"]
                terminal_metadata = disposition["terminal_time"] is not None or disposition["terminal_prescheduled"] is not None
                terminal_category = subject["outcome_status"] in (
                    "neonatal_death", "early_death", "lost_to_followup", "destructive_sampling",
                ) or any(disposition[field] is True for field in ("early_death", "destructive_sampling", "loss_to_followup"))
                if terminal_metadata and not terminal_category:
                    subject_ok = False
                    issues.add("terminal_metadata_without_terminal_category", f"D7 subject {subject_id} declares terminal metadata without a terminal outcome/disposition category; it cannot become a final common completer by metadata alone.")
                if subject["outcome_status"] != "surviving" or any(
                    disposition[field] is not False for field in (
                        "early_death", "withdrawn_or_lost", "validly_excluded", "unknown_disposition",
                        "destructive_sampling", "loss_to_followup",
                    )
                ):
                    subject_ok = False
                    issues.add("survivor_only_or_terminal_not_final_completer", f"D7 subject {subject_id} is not a surviving longitudinal common completer; terminal/destructive censoring and survivor-only follow-up remain visible without becoming final completers.")
            if subject_ok:
                eligible_subjects.add(subject_id)
                eligible_clusters.add(_independent_cluster(domain, subject, rearing_components, birth_components))
        eligible_by_requirement[requirement_id] = eligible_clusters
        group_scopes = {tuple(item[field] for field in SCOPE_FIELDS)}
        for scope in group_scopes:
            expected_clusters = {_independent_cluster(domain, subjects[subject_id][1], rearing_components, birth_components) for subject_id in expected}
            if len(eligible_clusters) < 2 or eligible_clusters != expected_clusters:
                issues.add("insufficient_independent_assignment_clusters", f"{domain} requirement {requirement_id} scope {scope} has {len(eligible_clusters)} complete independent clusters out of {len(expected_clusters)}; at least two genuinely independent clusters per required arm/stratum/generation/support context are a completeness floor, not power.")

    mandatory_requirements = [item for item in required if item["role"] not in PROXY_ROLES]
    mandatory_roles = set(REQUIRED_ROLES[domain])
    if domain == D3 and document["model_class"] == "animal":
        mandatory_roles.add("mating_attempt_outcome")
    elif domain == D4:
        mandatory_roles = {SUPPORT_ROLE_BY_KIND[kind] for kind in document["support_context"]["support_kinds"]}
    elif domain == D6:
        mandatory_roles.add("human_birth_outcome" if document["model_class"] == "human" else "animal_litter_outcome")
    common_by_scope = {}
    for scope in ordered_scopes:
        scoped_roles = {
            item["role"] for item in mandatory_requirements
            if tuple(item[field] for field in SCOPE_FIELDS) == scope
        }
        if not mandatory_roles.issubset(scoped_roles):
            common_by_scope[scope] = set()
            continue
        cluster_sets = [
            eligible_by_requirement[item["requirement_id"]] for item in mandatory_requirements
            if tuple(item[field] for field in SCOPE_FIELDS) == scope
        ]
        common_by_scope[scope] = set.intersection(*cluster_sets) if cluster_sets else set()
    common = set().union(*common_by_scope.values()) if common_by_scope else set()
    if len(common) < 2:
        issues.add("insufficient_common_completer_clusters", f"{domain} has {len(common)} common independent completer clusters; siblings, cousins, technical replicates, device runs, and survivor stitching cannot create independence.")
    for scope, clusters in common_by_scope.items():
        for cluster_id in sorted(clusters):
            common_map.append({
                **dict(zip(SCOPE_FIELDS, scope, strict=True)), "cluster_id": cluster_id,
                "independent_cluster_n": 1, "minimum_required_independent_clusters": 2,
            })
    if sorted(common) != entry["declared_common_completer_cluster_ids"]:
        issues.add("common_completer_mismatch", f"{domain} declared common completer clusters do not match exact native subject/requirement/schedule intersections.")
    for scope in ordered_scopes:
        scoped_ids = sorted({
            subject_id for requirement_id in expected_by_requirement for subject_id in expected_by_requirement[requirement_id]
            if tuple(subjects[subject_id][1][field] for field in SCOPE_FIELDS) == scope
        })
        scope_common = sorted(common_by_scope[scope])
        cohort_rows.append({
            **dict(zip(SCOPE_FIELDS, scope, strict=True)), **_disposition_counts(scoped_ids, subjects),
            "common_completer_cluster_ids": scope_common, "common_completer_cluster_n": len(scope_common),
            "minimum_required_independent_clusters": 2, "completeness_floor_is_not_power": True,
        })
        if len(scope_common) < 2:
            issues.add("scope_common_completer_floor", f"{domain} scope {scope} has {len(scope_common)} common independent completer clusters; two are required as a completeness floor.")

    transition_rows = _transition_accounting(registries["stage_transitions"], subjects, issues) if domain == D5 else []
    if domain == D5:
        covered = {subject_id for transition in registries["stage_transitions"] for subject_id in transition["allocated_subject_ids"]}
        for registry_name, id_field in (("matings", "mating_id"), ("pregnancies", "pregnancy_id"), ("conceptuses", "conceptus_id"), ("offspring", "offspring_id")):
            omitted = sorted(item[id_field] for item in registries[registry_name] if item[id_field] not in covered)
            if omitted:
                issues.add("post_allocation_subject_omitted", f"D5 omits allocated {registry_name} subjects {omitted}; loss, exclusion, destructive sampling, and follow-up cannot erase denominators.")

    domain_observations = [item for item in document["observations"] if item["domain"] == domain]
    summary = {
        "cohort_accounting": cohort_rows, "requirement_time_accounting": requirement_rows,
        "common_completer_map": common_map, "stage_transition_accounting": transition_rows,
        "positive_detection_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] == "positive"),
        "negative_detection_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] in ("negative", "observed_zero")),
        "bound_only_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] in ("below_lod", "below_loq")),
        "unknown_missing_conflicting_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["status"] != "measured"),
        "final_common_completer_cluster_ids": sorted(common), "required_combinations": required_combinations,
        "independent_assignment_cluster_floor": 2, "completeness_floor_is_not_power": True, **gaps.payload(),
    }
    status = _gate_status(entry, root_kind, issues)
    gate = {
        "domain": domain, "applicable": True, "evidence_status": status,
        "gate_passed_for_research_evidence": status == "measured_complete_for_research_evidence",
        "blocking_codes": sorted(issues.codes), "blocking_reasons": issues.reasons,
        "applicability": applicability, "limitations": entry["limitations"],
    }
    return gate, summary, {
        "required_combinations": required_combinations, "candidate_scopes": budget.candidates_by_domain[domain],
        "blocking_reasons": len(gate["blocking_reasons"]),
    }


def _normalize_applicability(value: Any, support_context_id: str) -> dict[str, Any]:
    raw = _mapping(value, "research_scope.domain_applicability")
    _keys(raw, required=set(DOMAIN_CODES), name="research_scope.domain_applicability")
    result = {}
    for code in DOMAIN_CODES:
        name = f"research_scope.domain_applicability.{code}"
        item = _mapping(raw[code], name)
        fields = {"applicable", "rationale", "arm_ids", "stratum_ids", "generation_ids", "support_context_ids"}
        _keys(item, required=fields, name=name)
        applicable = _boolean(item["applicable"], f"{name}.applicable")
        normalized = {
            "applicable": applicable, "rationale": _text(item["rationale"], f"{name}.rationale", maximum=4000),
            "arm_ids": _ids(item["arm_ids"], f"{name}.arm_ids", maximum=MAX_ARMS),
            "stratum_ids": _ids(item["stratum_ids"], f"{name}.stratum_ids", maximum=MAX_STRATA),
            "generation_ids": _ids(item["generation_ids"], f"{name}.generation_ids", maximum=MAX_GENERATIONS),
            "support_context_ids": _ids(item["support_context_ids"], f"{name}.support_context_ids", maximum=1),
        }
        if applicable and any(not normalized[field] for field in ("arm_ids", "stratum_ids", "generation_ids", "support_context_ids")):
            raise ValueError(f"{name} applicable scope requires exact nonempty arm/stratum/generation/support lists")
        if not applicable and any(normalized[field] for field in ("arm_ids", "stratum_ids", "generation_ids", "support_context_ids")):
            raise ValueError(f"{name} not-applicable scope must have empty exact scope lists and a structured rationale")
        if normalized["support_context_ids"] not in ([], [support_context_id]):
            raise ValueError(f"{name} cannot pool or substitute support contexts")
        result[code] = normalized
    return result


def _claim_gates() -> dict[str, Any]:
    return {
        key: {
            "status": "not_established_by_this_tool", "claim_supported": False,
            "blocking_reasons": [NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]],
        }
        for key in sorted(READINESS_KEYS)
    }


def _add_gate_issue(gate: dict[str, Any], code: str, message: str, budget: _WorkBudget) -> None:
    if code not in gate["blocking_codes"]:
        gate["blocking_codes"].append(code)
        gate["blocking_codes"].sort()
    if message not in gate["blocking_reasons"]:
        gate["blocking_reasons"].append(message)
        budget.charge_blocking(1)
    if gate["gate_passed_for_research_evidence"]:
        gate["gate_passed_for_research_evidence"] = False
        gate["evidence_status"] = "insufficient"


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    """Private native builder used by assessment and byte-exact revalidation."""
    document = _mapping(document, "reproductive/developmental empirical input")
    required_fields = {
        "schema_id", "dataset_id", "scope_id", "species_id", "model_class", "intervention", "administration_route",
        "target", "time_unit", "support_context", "research_scope", "provenance", "strata", "arms", "formulations",
        "assignment_clusters", "parents", "matings", "pregnancies", "birth_cohorts", "conceptuses", "support_episodes",
        "offspring", "generations", "lineage_links", "stage_transitions", "requirements", "assays", "qc_records",
        "observations", "evidence_ledger", "limitations",
    }
    _keys(document, required=required_fields, name="reproductive/developmental empirical input")
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    model_class = _text(document["model_class"], "model_class")
    if model_class not in MODEL_CLASSES:
        raise ValueError("model_class must be human or animal; plants are outside this wave")
    species_id = _text(document["species_id"], "species_id")

    intervention_raw = _mapping(document["intervention"], "intervention")
    intervention_fields = {
        "intervention_id", "formulation_id", "editor_used", "vector_used", "payload_used",
        "direct_exposure_generation_ids", "description",
    }
    _keys(intervention_raw, required=intervention_fields, name="intervention")
    intervention = {
        "intervention_id": _text(intervention_raw["intervention_id"], "intervention.intervention_id"),
        "formulation_id": _text(intervention_raw["formulation_id"], "intervention.formulation_id"),
        "editor_used": _boolean(intervention_raw["editor_used"], "intervention.editor_used"),
        "vector_used": _boolean(intervention_raw["vector_used"], "intervention.vector_used"),
        "payload_used": _boolean(intervention_raw["payload_used"], "intervention.payload_used"),
        "direct_exposure_generation_ids": _ids(
            intervention_raw["direct_exposure_generation_ids"], "intervention.direct_exposure_generation_ids", maximum=MAX_GENERATIONS,
        ),
        "description": _text(intervention_raw["description"], "intervention.description", maximum=4000),
    }
    route_raw = _mapping(document["administration_route"], "administration_route")
    _keys(route_raw, required={"route_id", "description"}, name="administration_route")
    route = {
        "route_id": _text(route_raw["route_id"], "administration_route.route_id"),
        "description": _text(route_raw["description"], "administration_route.description", maximum=4000),
    }
    target_raw = _mapping(document["target"], "target")
    _keys(target_raw, required={"target_id", "description"}, name="target")
    target = {
        "target_id": _text(target_raw["target_id"], "target.target_id"),
        "description": _text(target_raw["description"], "target.description", maximum=4000),
    }
    support_raw = _mapping(document["support_context"], "support_context")
    support_fields = {"support_context_id", "mode", "support_kinds", "artificial_womb_declared", "declaration", "rationale"}
    _keys(support_raw, required=support_fields, name="support_context")
    if support_raw["mode"] not in SUPPORT_MODES:
        raise ValueError("support_context.mode must be in_utero or ex_utero")
    support_kinds = _ids(support_raw["support_kinds"], "support_context.support_kinds", maximum=len(SUPPORT_KINDS))
    if any(kind not in SUPPORT_KINDS for kind in support_kinds):
        raise ValueError("support_context.support_kinds contains an unsupported native support stage")
    artificial = _boolean(support_raw["artificial_womb_declared"], "support_context.artificial_womb_declared")
    if support_raw["mode"] == "in_utero" and (support_kinds or artificial):
        raise ValueError("in-utero context cannot declare ex-utero support or artificial-womb equivalence")
    if support_raw["mode"] == "ex_utero" and not support_kinds:
        raise ValueError("ex-utero context requires explicit native support kinds")
    if artificial != ("artificial_womb_fetal_support" in support_kinds):
        raise ValueError("artificial_womb_declared must exactly match artificial-womb fetal support scope")
    support = {
        "support_context_id": _text(support_raw["support_context_id"], "support_context.support_context_id"),
        "mode": support_raw["mode"], "support_kinds": support_kinds, "artificial_womb_declared": artificial,
        "declaration": _text(support_raw["declaration"], "support_context.declaration", maximum=4000),
        "rationale": _text(support_raw["rationale"], "support_context.rationale", maximum=4000),
    }
    scope_raw = _mapping(document["research_scope"], "research_scope")
    scope_fields = {
        "description", "required_control_kinds", "domain_applicability", "clinical_mating_records_applicable",
        "clinical_mating_records_rationale", "multigenerational_scope_rationale", "rationale",
    }
    _keys(scope_raw, required=scope_fields, name="research_scope")
    controls = _ids(scope_raw["required_control_kinds"], "research_scope.required_control_kinds", maximum=len(CONTROL_KINDS))
    if any(kind not in CONTROL_KINDS for kind in controls):
        raise ValueError("research_scope.required_control_kinds contains an unsupported control")
    if intervention["editor_used"] and "editor_null" not in controls or not intervention["editor_used"] and "editor_null" in controls:
        raise ValueError("editor use and editor_null control scope must be both present or both absent")
    if intervention["vector_used"] and "vector_only" not in controls or not intervention["vector_used"] and "vector_only" in controls:
        raise ValueError("vector use and vector_only control scope must be both present or both absent")
    clinical_mating = _boolean(scope_raw["clinical_mating_records_applicable"], "research_scope.clinical_mating_records_applicable")
    clinical_mating_rationale = _nullable_text(
        scope_raw["clinical_mating_records_rationale"], "research_scope.clinical_mating_records_rationale", maximum=4000,
    )
    if model_class == "human" and clinical_mating != (clinical_mating_rationale is not None):
        raise ValueError("human clinical mating-record applicability and its structured rationale must be present together")
    if model_class == "animal" and (clinical_mating or clinical_mating_rationale is not None):
        raise ValueError("animal mating registries cannot use the human clinical-records exemption")
    research_scope = {
        "description": _text(scope_raw["description"], "research_scope.description", maximum=4000),
        "required_control_kinds": controls,
        "domain_applicability": _normalize_applicability(scope_raw["domain_applicability"], support["support_context_id"]),
        "clinical_mating_records_applicable": clinical_mating,
        "clinical_mating_records_rationale": clinical_mating_rationale,
        "multigenerational_scope_rationale": _text(
            scope_raw["multigenerational_scope_rationale"], "research_scope.multigenerational_scope_rationale", maximum=4000,
        ),
        "rationale": _text(scope_raw["rationale"], "research_scope.rationale", maximum=4000),
    }
    scoped = dict(document)
    scoped.update(intervention=intervention, administration_route=route, target=target, support_context=support, research_scope=research_scope)
    bases = _normalize_scope_bases(scoped)
    generation_ids = set(bases["generation_map"])
    if not set(intervention["direct_exposure_generation_ids"]).issubset(generation_ids):
        raise ValueError("intervention direct-exposure generations must be declared without generation skipping")
    subjects = _normalize_subjects(scoped, bases)
    registries = {**bases, **subjects}
    budget = _WorkBudget()
    links = _validate_lineage_links(document["lineage_links"], registries, budget)
    registries["lineage_links"] = links
    _validate_relationships(registries, links, model_class, support["mode"], support["support_kinds"])
    rearing_components = _offspring_rearing_components(registries, links, budget)
    birth_components = _birth_independence_components(registries, links, budget)
    _validate_outcome_semantics(registries)
    requirements = _validate_requirements(document["requirements"], bases, support["support_context_id"])
    assays = _validate_assays(document["assays"], species_id)
    qc_records = _validate_qc(document["qc_records"], assays)
    observations = _validate_observations(document["observations"], registries, requirements, assays)
    _validate_observation_outcome_semantics(registries, requirements, observations)
    ledger = _validate_ledger(document["evidence_ledger"], registries, requirements)
    registries.update(requirements=requirements, assays=assays, qc_records=qc_records, observations=observations, evidence_ledger=ledger)
    normalized_document = {
        **scoped, **{name: registries[name] for name in (
            "strata", "arms", "formulations", "assignment_clusters", "parents", "matings", "pregnancies", "birth_cohorts",
            "conceptuses", "support_episodes", "offspring", "generations", "lineage_links", "stage_transitions",
            "requirements", "assays", "qc_records", "observations",
        )}, "evidence_ledger": ledger,
    }
    subject_index = _subject_index(registries)
    global_transition_accounting = _transition_accounting(registries["stage_transitions"], subject_index)

    qc_by_identity = {(item["assay_id"], item["component"]): item for item in qc_records}
    requirement_map = {item["requirement_id"]: item for item in requirements}
    assay_map = {item["assay_id"]: item for item in assays}
    observation_eligibility = {}
    for item in observations:
        empirical_status, record_issues = _evaluate_observation(
            item, subject_index, requirement_map[item["requirement_id"]], assay_map[item["assay_id"]],
            qc_by_identity, species_id, model_class,
        )
        for _, message in record_issues:
            budget.charge_blocking(1)
        observation_eligibility[item["observation_id"]] = (empirical_status, record_issues)
    gates, summaries, domain_resources = {}, {}, {}
    for domain in EMPIRICAL_DOMAINS:
        gate, summary, resource = _domain_gate(
            domain, document["provenance"]["record_kind"], normalized_document, registries, ledger, observation_eligibility, rearing_components, birth_components, budget,
        )
        gates[domain], summaries[domain], domain_resources[domain] = gate, summary, resource

    treated_arm_ids = {item["arm_id"] for item in registries["arms"] if item["role"] == "treated"}
    treated_subject_ids = {
        subject_id for subject_id, (_, subject) in subject_index.items() if subject.get("arm_id") in treated_arm_ids
    }
    treated_evidence_present = any(
        item["arm_id"] in treated_arm_ids and item["subject_id"] in treated_subject_ids
        and item["status"] == "measured" and item["provenance"]["record_kind"] == "measured"
        and item["direct_empirical"] and item["direct_measurement"]
        for item in observations
    )
    applicable_domains = [
        domain for domain in EMPIRICAL_DOMAINS
        if research_scope["domain_applicability"][next(code for code, value in DOMAIN_CODES.items() if value == domain)]["applicable"]
    ]
    missing_descendant_origins = sorted(
        item["parent_id"] for item in registries["parents"]
        if registries["generation_map"][item["generation_id"]]["generation_index"] > 0
        and item["source_offspring_id"] is None and any(role in item["roles"] for role in ("genetic_sire", "genetic_dam"))
    )
    if missing_descendant_origins:
        for domain in applicable_domains:
            _add_gate_issue(
                gates[domain], "descendant_parent_origin_missing",
                f"Descendant genetic parents lack required source_offspring_id/reproductive_maturation origins: {missing_descendant_origins}; F0→F1/F2 chains cannot be established.", budget,
            )
    founding_exposure_generations = sorted(
        generation_id for generation_id, generation in bases["generation_map"].items() if generation["generation_index"] == 0
    )
    d8_applicable = research_scope["domain_applicability"]["D8"]["applicable"]
    if (d8_applicable or applicable_domains and treated_evidence_present) and (
        len(founding_exposure_generations) != 1 or intervention["direct_exposure_generation_ids"] != founding_exposure_generations
    ):
        for domain in applicable_domains:
            _add_gate_issue(
                gates[domain], "direct_exposure_foundation_mismatch",
                "Any applicable treated experimental evidence requires direct_exposure_generation_ids to name exactly the sole declared F0 founding exposure generation; native subject generations and applicability relabeling cannot erase the anchor.", budget,
            )
    if d8_applicable:
        declared_d8_generations = set(research_scope["domain_applicability"]["D8"]["generation_ids"])
        undeclared_d8_generations = declared_d8_generations - generation_ids
        indices = {
            bases["generation_map"][generation_id]["generation_index"]
            for generation_id in declared_d8_generations & generation_ids
        }
        if undeclared_d8_generations:
            _add_gate_issue(
                gates[D8], "undeclared_generation_scope",
                f"D8 references undeclared generations {sorted(undeclared_d8_generations)}; cohort/ID relabeling is not allowed.", budget,
            )
        if not {1, 2}.issubset(indices):
            for domain in (D2, D8):
                _add_gate_issue(
                    gates[domain], "f1_transmission_not_f2_reproductive_safety",
                    "F1 transmission/direct exposure cannot substitute for independent F1 and F2 own mating, pregnancy, birth, and offspring accounting.", budget,
                )
    if support["mode"] == "in_utero" and research_scope["domain_applicability"]["D4"]["applicable"]:
        _add_gate_issue(
            gates[D4], "ex_utero_cannot_satisfy_in_utero",
            "An in-utero report cannot make ex-utero support applicable or interchangeable with gestation.", budget,
        )
    if support["mode"] == "ex_utero":
        for domain in (D3, D6):
            code = next(code for code, value in DOMAIN_CODES.items() if value == domain)
            if research_scope["domain_applicability"][code]["applicable"]:
                _add_gate_issue(
                    gates[domain], "ex_utero_cannot_satisfy_in_utero_or_birth",
                    "Ex-utero support cannot satisfy in-utero pregnancy or birth gates without native pregnancy/birth records.", budget,
                )

    observation_assessments = []
    for item in observations:
        requirement = requirement_map[item["requirement_id"]]
        empirical_status, record_issues = observation_eligibility[item["observation_id"]]
        subject = subject_index[item["subject_id"]][1]
        observation_assessments.append({
            "observation_id": item["observation_id"], "domain": item["domain"], "requirement_id": item["requirement_id"],
            "role": requirement["role"], "assay_id": item["assay_id"], "subject_id": item["subject_id"],
            "subject_kind": item["subject_kind"], **{field: item[field] for field in SCOPE_FIELDS},
            "assignment_cluster_id": subject["assignment_cluster_id"], "founding_lineage_id": subject["founding_lineage_id"],
            "scheduled_time": item["scheduled_time"], "actual_time": item["actual_time"],
            "native_value": item["native_value"], "native_unit": item["native_unit"], "lod": item["lod"], "loq": item["loq"],
            "detection_status": item["detection_status"], "status_reason": item["status_reason"],
            "source_context": item["source_context"], "technical_artifact_kind": item["technical_artifact_kind"],
            "technical_artifact_count": item["technical_artifact_count"], "empirical_status": empirical_status,
            "record_kind": item["provenance"]["record_kind"], "blocking_codes": sorted({code for code, _ in record_issues}),
            "blocking_reasons": [message for _, message in record_issues],
        })
    qc_assessments = [{
        "qc_id": item["qc_id"], "assay_id": item["assay_id"], "component": item["component"],
        "declared_status": item["status"], "record_kind": item["provenance"]["record_kind"],
        "direct_empirical": item["direct_empirical"], "direct_measurement": item["direct_measurement"],
    } for item in qc_records]
    blocking_reason_total = budget.blocking_reasons
    applicable_domains = [
        domain for domain in EMPIRICAL_DOMAINS
        if research_scope["domain_applicability"][next(code for code, value in DOMAIN_CODES.items() if value == domain)]["applicable"]
    ]
    overall_complete, blocking_domains, overall_status = _empirical_core.resolve_overall_completeness(
        EMPIRICAL_DOMAINS,
        applicable_domains,
        gates,
        treated_evidence_present=treated_evidence_present,
    )
    provenance = _provenance(document["provenance"], "provenance")
    limitations = _text(document["limitations"], "limitations", maximum=4000)
    registry_counts = {
        name: len(registries[name]) for name in (
            "arms", "strata", "formulations", "assignment_clusters", "parents", "matings", "pregnancies", "birth_cohorts",
            "conceptuses", "support_episodes", "offspring", "generations", "lineage_links", "stage_transitions",
            "requirements", "assays", "qc_records", "observations",
        )
    }
    return {
        "schema_id": SCHEMA_ID, "analysis_kind": ANALYSIS_KIND, "research_only": True,
        "dataset_id": _text(document["dataset_id"], "dataset_id"), "scope_id": _text(document["scope_id"], "scope_id"),
        "scope_provenance": "declared_unverified", "scope_authenticated": False,
        "species_id": species_id, "model_class": model_class, "intervention": intervention,
        "administration_route": route, "target": target, "time_unit": _text(document["time_unit"], "time_unit", maximum=100),
        "support_context": support, "research_scope": research_scope, "dataset_provenance": provenance,
        "scope": {
            "single_species_model_class": True, "single_intervention_formulation_route_target": True,
            "single_native_time_unit": document["time_unit"], "single_support_context": support,
            "declared_research_scope": research_scope["description"],
            "cross_species_stage_generation_support_or_arm_pooling_performed": False,
            "developmental_age_conversion_performed": False,
        },
        "biological_validation_status": "not_established_by_this_tool",
        **{name: registries[name] for name in (
            "strata", "arms", "formulations", "assignment_clusters", "parents", "matings", "pregnancies", "birth_cohorts",
            "conceptuses", "support_episodes", "offspring", "generations", "lineage_links", "stage_transitions",
            "requirements", "assays", "qc_records", "observations", "evidence_ledger",
        )},
        "observation_assessments": observation_assessments, "qc_assessments": qc_assessments,
        "stage_transition_accounting": global_transition_accounting, "domain_summaries": summaries, "evidence_gates": gates,
        "research_completeness": {
            "evidence_status": overall_status, "gate_passed_for_research_evidence": overall_complete,
            "all_applicable_native_domains_measured_complete": overall_complete,
            "applicable_domains": applicable_domains, "blocking_domains": blocking_domains,
            "blocking_gate_ids": blocking_domains + ([] if treated_evidence_present else ["research_completeness.treated_experimental_evidence"]),
            "blocking_reasons": [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]] + (
                [] if treated_evidence_present else ["research_completeness: no genuine treated arm has actual subjects with direct measured empirical observations; comparator-only evidence cannot complete."]
            ),
            "genuine_treated_subjects_and_evidence_present": treated_evidence_present,
            "maximum_positive_claim": "eligible_for_scoped_human_review" if overall_complete else "none",
            "human_review_status": "eligible_for_scoped_human_review" if overall_complete else "not_eligible",
        },
        "biological_and_clinical_claim_gates": _claim_gates(), "readiness": {key: False for key in sorted(READINESS_KEYS)},
        "inference_boundaries": {
            "reproductive_or_developmental_risk_estimated": False, "incidence_pooled_or_compared": False,
            "equivalence_or_non_significance_claimed": False, "surrogate_substitution_performed": False,
            "cross_species_stage_generation_or_support_pooling_performed": False, "developmental_age_conversion_performed": False,
            "unknown_or_null_treated_as_zero_absence_or_survival": False, "zero_denominator_treated_as_zero_percent": False,
            "litter_siblings_cousins_or_device_runs_inflate_independent_n": False,
            "ex_utero_support_equated_with_in_utero_gestation_birth_or_complete_ectogenesis": False,
            "f1_transmission_equated_with_f2_or_multigenerational_safety": False,
            "clinical_efficacy_safety_readiness_or_authorization_inferred": False, "declared_provenance_authenticated": False,
        },
        "input_summary": {
            **{f"{name}_count": count for name, count in registry_counts.items()},
            "device_runs_culture_runs_siblings_or_cousins_are_independent_units": False, "plants_supported": False,
        },
        "nonclaims": [
            {"code": code, "status": "not_established_by_this_tool", "claim_supported": False, "blocking_reasons": [NONCLAIMS[code]]}
            for code in sorted(NONCLAIMS)
        ],
        "resource_usage": {
            "input_bytes": {"limit": MAX_INPUT_BYTES, "checked_at_ingestion": True},
            "json_nesting": {"limit": MAX_JSON_NESTING, "checked_at_ingestion": True},
            "json_nodes": {"limit": MAX_JSON_NODES, "checked_at_ingestion": True},
            **{name: {"used": count, "limit": limit} for (name, count), limit in zip(registry_counts.items(), (
                MAX_ARMS, MAX_STRATA, MAX_FORMULATIONS, MAX_ASSIGNMENT_CLUSTERS, MAX_TYPED_RECORDS, MAX_TYPED_RECORDS,
                MAX_TYPED_RECORDS, MAX_TYPED_RECORDS, MAX_TYPED_RECORDS, MAX_TYPED_RECORDS, MAX_TYPED_RECORDS,
                MAX_GENERATIONS, MAX_LINEAGE_LINKS, MAX_TYPED_RECORDS, MAX_REQUIREMENTS, MAX_ASSAYS,
                MAX_QC_RECORDS, MAX_OBSERVATIONS,
            ), strict=True)},
            "observations_per_subject": {"limit": MAX_OBSERVATIONS_PER_SUBJECT},
            "schedule_assessments": {"limit": MAX_SCHEDULE_ASSESSMENTS},
            "required_combinations": {
                "used": budget.required, "limit": MAX_REQUIRED_COMBINATIONS, "by_domain": budget.by_domain,
                "charged_before_required_combination_materialization": True,
            },
            "candidate_scopes": {
                "used": budget.candidates, "limit": MAX_CANDIDATE_SCOPES, "by_domain": budget.candidates_by_domain,
                "charged_before_per_subject_schedule_probes": True,
            },
            "typed_graph_work": {"used": budget.graph, "limit": MAX_GRAPH_WORK, "charged_before_acyclicity_traversal": True},
            "blocking_reasons": {"used": blocking_reason_total, "limit": MAX_BLOCKING_REASONS},
            "gaps_retained": {"limit": MAX_GAPS_RETAINED, "per_domain_truncation": True},
            "serialized_output_bytes": {"limit": MAX_OUTPUT_BYTES, "checked_at_encoding": True},
            "by_domain": domain_resources,
        },
        "limitations": limitations, "method_limitations": list(LIMITATIONS),
    }


def assess_reproductive_developmental_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate native records and return fail-closed evidence accounting.

    Numeric contract (M3.2): caller-supplied numeric inputs may be ``int``,
    finite ``float``, or finite ``Decimal`` within ``MAX_DECIMAL_DIGITS`` and
    ``MAX_NATIVE_NUMBER`` (exact ``Decimal`` inputs are recommended for exact
    developmental timing, LOD/LOQ cutoffs, and measurement bounds). Normalized
    report numeric fields are emitted as exact ``Decimal``/``int`` values, and
    ``encode_reproductive_developmental_empirical`` serializes exact canonical
    JSON decimal lexemes via ``Decimal.as_tuple()``.
    """
    return _build_report(document)


def _verify_reproductive_mirrors(report: Mapping[str, Any]) -> None:
    label = "reproductive/developmental native identities"
    req_by_id = {item["requirement_id"]: item for item in report["requirements"]}
    obs_by_id = {obs["observation_id"]: obs for obs in report["observations"]}
    obs_assess = report["observation_assessments"]
    if len(obs_assess) != len(obs_by_id):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments count mismatch")
    for row in obs_assess:
        orig = obs_by_id.get(row.get("observation_id"))
        if orig is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown observation_id")
        req = req_by_id.get(orig.get("requirement_id"))
        if req is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown requirement_id")
        for field in (
            "domain", "requirement_id", "assay_id", "subject_id", "subject_kind",
            "arm_id", "stratum_id", "generation_id", "support_context_id",
            "scheduled_time", "actual_time", "native_value", "native_unit",
            "lod", "loq", "detection_status", "status_reason", "source_context",
            "technical_artifact_kind", "technical_artifact_count",
        ):
            if not _json_exact_equal(row.get(field), orig.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments.{field} mismatch")
        if row.get("role") != req.get("role") or row.get("record_kind") != orig.get("provenance", {}).get("record_kind"):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments role/record_kind mismatch")
    qc_by_id = {rec["qc_id"]: rec for rec in report["qc_records"]}
    qc_assess = report["qc_assessments"]
    if len(qc_assess) != len(qc_by_id):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments count mismatch")
    for row in qc_assess:
        orig = qc_by_id.get(row.get("qc_id"))
        if orig is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown qc_id")
        for field in ("assay_id", "component", "direct_empirical", "direct_measurement"):
            if not _json_exact_equal(row.get(field), orig.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments.{field} mismatch")
        if row.get("declared_status") != orig.get("status") or row.get("record_kind") != orig.get("provenance", {}).get("record_kind"):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments status/record_kind mismatch")
    trans_by_id = {item["transition_id"]: item for item in report["stage_transitions"]}
    trans_assess = report["stage_transition_accounting"]
    if len(trans_assess) != len(trans_by_id):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: stage_transition_accounting count mismatch")
    for row in trans_assess:
        orig = trans_by_id.get(row.get("transition_id"))
        if orig is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown transition_id")
        for field in ("from_stage", "to_stage", "arm_id", "stratum_id", "generation_id", "support_context_id"):
            if not _json_exact_equal(row.get(field), orig.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: stage_transition_accounting.{field} mismatch")
        if row.get("allocated_n") != len(orig.get("allocated_subject_ids", ())):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: stage_transition_accounting.allocated_n mismatch")
    gates = report["evidence_gates"]
    rc = report["research_completeness"]
    treated_present = rc.get("genuine_treated_subjects_and_evidence_present")
    expected_reasons = [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]] + (
        [] if treated_present else ["research_completeness: no genuine treated arm has actual subjects with direct measured empirical observations; comparator-only evidence cannot complete."]
    )
    if list(rc.get("blocking_reasons", ())) != expected_reasons:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: research_completeness.blocking_reasons mismatch")
    for idx, episode in enumerate(report["support_episodes"]):
        if episode.get("outcome_status") == "support_survived":
            dur = episode.get("native_duration")
            if dur is None or dur <= 0:
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: support_episodes[{idx}].native_duration must be positive for support_survived")
    subjects = _subject_index(report)
    summaries = report["domain_summaries"]
    ledger = report["evidence_ledger"]
    ru = report["resource_usage"]
    rc_by_domain = ru.get("required_combinations", {}).get("by_domain", {})
    cs_by_domain = ru.get("candidate_scopes", {}).get("by_domain", {})
    for domain in EMPIRICAL_DOMAINS:
        entry = ledger[DOMAIN_LEDGER_KEYS[domain]]
        summary = summaries[domain]
        gate = gates[domain]
        if not gate.get("applicable", True):
            if not _json_exact_equal(summary, _empty_summary()):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: non-applicable domain_summaries.{domain} must be empty")
            if rc_by_domain.get(domain, 0) != 0 or cs_by_domain.get(domain, 0) != 0:
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: non-applicable resource_usage.{domain} must be 0")
            continue
        applicability = gate["applicability"]
        ordered_scopes = sorted(_scope_product(applicability))
        required = [req_by_id[rid] for rid in entry["required_requirement_ids"]]
        expected_by_req = {item["requirement_id"]: _subject_ids_for_requirement(item, report) for item in required}
        expected_rc = sum(len(expected_by_req[item["requirement_id"]]) * len(item["schedule"]) for item in required)
        if summary.get("required_combinations") != expected_rc:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{domain}.required_combinations mismatch")
        if rc_by_domain.get(domain) != expected_rc:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: resource_usage.required_combinations.by_domain.{domain} mismatch")
        expected_cand = math.prod(len(applicability[f]) for f in ("arm_ids", "stratum_ids", "generation_ids", "support_context_ids")) + sum(
            max(1, len(expected_by_req[item["requirement_id"]]) * len(item["schedule"])) for item in required
        )
        if cs_by_domain.get(domain) != expected_cand:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: resource_usage.candidate_scopes.by_domain.{domain} mismatch")
        req_time_rows = summary.get("requirement_time_accounting", ())
        expected_req_time_keys = [
            (item["requirement_id"], sid, t)
            for item in required
            for sid in expected_by_req[item["requirement_id"]]
            for t in item["schedule"]
        ]
        actual_req_time_keys = [
            (row.get("requirement_id"), row.get("subject_id"), row.get("time"))
            for row in req_time_rows
        ]
        if actual_req_time_keys != expected_req_time_keys:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: requirement_time_accounting mismatch in {domain}")
        if gate.get("gate_passed_for_research_evidence"):
            for item in required:
                for obs in report["observations"]:
                    if obs["domain"] == domain and obs["requirement_id"] == item["requirement_id"]:
                        if obs["scheduled_time"] not in item["schedule"] or obs["actual_time"] not in item["schedule"]:
                            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unscheduled observation in {domain}")
        cohort_rows = summary.get("cohort_accounting", ())
        if len(cohort_rows) != len(ordered_scopes):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: cohort_accounting count mismatch in {domain}")
        expected_cmap_keys: set[tuple[str, str, str, str, str]] = set()
        for scope, crow in zip(ordered_scopes, cohort_rows, strict=True):
            if tuple(crow.get(f) for f in SCOPE_FIELDS) != scope:
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: cohort_accounting scope mismatch in {domain}")
            scoped_ids = sorted({
                sid for rid in expected_by_req for sid in expected_by_req[rid]
                if tuple(subjects[sid][1][f] for f in SCOPE_FIELDS) == scope
            })
            exp_disp = _disposition_counts(scoped_ids, subjects)
            for k, v in exp_disp.items():
                if crow.get(k) != v:
                    raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: cohort_accounting.{k} mismatch in {domain}")
            for cid in crow.get("common_completer_cluster_ids", ()):
                expected_cmap_keys.add((*scope, cid))
            if crow.get("common_completer_cluster_n") != len(crow.get("common_completer_cluster_ids", ())):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: cohort_accounting.common_completer_cluster_n mismatch in {domain}")
        common_map = summary.get("common_completer_map", ())
        actual_cmap_keys = {
            (*tuple(row.get(f) for f in SCOPE_FIELDS), row.get("cluster_id"))
            for row in common_map
        }
        if len(common_map) != len(actual_cmap_keys) or actual_cmap_keys != expected_cmap_keys:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: common_completer_map vs cohort_accounting mismatch in {domain}")
        expected_final_clusters = sorted({row["cluster_id"] for row in common_map})
        if summary.get("final_common_completer_cluster_ids") != expected_final_clusters:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: final_common_completer_cluster_ids mismatch in {domain}")
        if "common_completer_mismatch" not in gate.get("blocking_codes", ()) and entry.get("declared_common_completer_cluster_ids") != expected_final_clusters:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: declared_common_completer_cluster_ids mismatch in {domain}")


def _report_spec() -> _empirical_core.EmpiricalReportSpec:
    return _empirical_core.EmpiricalReportSpec(
        schema_id=SCHEMA_ID,
        label="reproductive/developmental native identities",
        analysis_kind=ANALYSIS_KIND,
        domains=EMPIRICAL_DOMAINS,
        domain_ledger_keys=DOMAIN_LEDGER_KEYS,
        required_report_keys=(
            "dataset_id", "scope_id", "species_id", "model_class", "intervention",
            "administration_route", "target", "time_unit", "support_context", "research_scope",
            "dataset_provenance", "strata", "arms", "formulations", "assignment_clusters",
            "parents", "matings", "pregnancies", "birth_cohorts", "conceptuses",
            "support_episodes", "offspring", "generations", "lineage_links",
            "stage_transitions", "requirements", "assays", "qc_records", "observations",
            "evidence_ledger", "limitations",
        ),
        registry_fields=(
            "strata", "arms", "formulations", "assignment_clusters", "parents", "matings",
            "pregnancies", "birth_cohorts", "conceptuses", "support_episodes", "offspring",
            "generations", "lineage_links", "stage_transitions", "requirements", "assays",
            "qc_records", "observations",
        ),
        object_fields=(
            "dataset_provenance", "intervention", "administration_route", "target",
            "support_context", "research_scope", "evidence_ledger",
        ),
        claim_keys=tuple(sorted(READINESS_KEYS)),
        expected_claim_gate_reasons=(
            NONCLAIMS["scoped_review_only"],
            NONCLAIMS["declared_provenance_unverified"],
        ),
        input_summary_count_keys={
            f"{name}_count": name for name in (
                "arms", "strata", "formulations", "assignment_clusters", "parents", "matings",
                "pregnancies", "birth_cohorts", "conceptuses", "support_episodes", "offspring",
                "generations", "lineage_links", "stage_transitions", "requirements", "assays",
                "qc_records", "observations",
            )
        },
        resource_usage_count_keys={
            name: name for name in (
                "arms", "strata", "formulations", "assignment_clusters", "parents", "matings",
                "pregnancies", "birth_cohorts", "conceptuses", "support_episodes", "offspring",
                "generations", "lineage_links", "stage_transitions", "requirements", "assays",
                "qc_records", "observations",
            )
        },
        limit_keys={
            "input_bytes": "MAX_INPUT_BYTES",
            "json_nesting": "MAX_JSON_NESTING",
            "json_nodes": "MAX_JSON_NODES",
            "arms": "MAX_ARMS",
            "strata": "MAX_STRATA",
            "formulations": "MAX_FORMULATIONS",
            "assignment_clusters": "MAX_ASSIGNMENT_CLUSTERS",
            "parents": "MAX_TYPED_RECORDS",
            "matings": "MAX_TYPED_RECORDS",
            "pregnancies": "MAX_TYPED_RECORDS",
            "birth_cohorts": "MAX_TYPED_RECORDS",
            "conceptuses": "MAX_TYPED_RECORDS",
            "support_episodes": "MAX_TYPED_RECORDS",
            "offspring": "MAX_TYPED_RECORDS",
            "generations": "MAX_GENERATIONS",
            "lineage_links": "MAX_LINEAGE_LINKS",
            "stage_transitions": "MAX_TYPED_RECORDS",
            "requirements": "MAX_REQUIREMENTS",
            "assays": "MAX_ASSAYS",
            "qc_records": "MAX_QC_RECORDS",
            "observations": "MAX_OBSERVATIONS",
            "observations_per_subject": "MAX_OBSERVATIONS_PER_SUBJECT",
            "schedule_assessments": "MAX_SCHEDULE_ASSESSMENTS",
            "required_combinations": "MAX_REQUIRED_COMBINATIONS",
            "candidate_scopes": "MAX_CANDIDATE_SCOPES",
            "typed_graph_work": "MAX_GRAPH_WORK",
            "blocking_reasons": "MAX_BLOCKING_REASONS",
            "gaps_retained": "MAX_GAPS_RETAINED",
            "serialized_output_bytes": "MAX_OUTPUT_BYTES",
        },
        era="era_a",
        extra_verifier=_verify_reproductive_mirrors,
    )


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Structurally verify an emitted reproductive/developmental report without invoking ``_build_report``."""
    _empirical_core.verify_emitted_report_v1(
        document,
        _report_spec(),
        source_id=source_id,
        limits={
            "MAX_INPUT_BYTES": MAX_INPUT_BYTES,
            "MAX_JSON_NESTING": MAX_JSON_NESTING,
            "MAX_JSON_NODES": MAX_JSON_NODES,
            "MAX_ARMS": MAX_ARMS,
            "MAX_STRATA": MAX_STRATA,
            "MAX_FORMULATIONS": MAX_FORMULATIONS,
            "MAX_ASSIGNMENT_CLUSTERS": MAX_ASSIGNMENT_CLUSTERS,
            "MAX_GENERATIONS": MAX_GENERATIONS,
            "MAX_TYPED_RECORDS": MAX_TYPED_RECORDS,
            "MAX_LINEAGE_LINKS": MAX_LINEAGE_LINKS,
            "MAX_REQUIREMENTS": MAX_REQUIREMENTS,
            "MAX_ASSAYS": MAX_ASSAYS,
            "MAX_QC_RECORDS": MAX_QC_RECORDS,
            "MAX_OBSERVATIONS": MAX_OBSERVATIONS,
            "MAX_OBSERVATIONS_PER_SUBJECT": MAX_OBSERVATIONS_PER_SUBJECT,
            "MAX_SCHEDULE_ASSESSMENTS": MAX_SCHEDULE_ASSESSMENTS,
            "MAX_REQUIRED_COMBINATIONS": MAX_REQUIRED_COMBINATIONS,
            "MAX_CANDIDATE_SCOPES": MAX_CANDIDATE_SCOPES,
            "MAX_GRAPH_WORK": MAX_GRAPH_WORK,
            "MAX_BLOCKING_REASONS": MAX_BLOCKING_REASONS,
            "MAX_GAPS_RETAINED": MAX_GAPS_RETAINED,
            "MAX_OUTPUT_BYTES": MAX_OUTPUT_BYTES,
        },
        nonclaims=NONCLAIMS,
        limitations=LIMITATIONS,
    )
    return document


def encode_reproductive_developmental_empirical(report: Mapping[str, Any], *, validate: bool = False) -> bytes:
    """Stream deterministic exact-decimal canonical JSON plus one bounded newline."""
    writer = _strict_json.CanonicalWriter(
        MAX_OUTPUT_BYTES,
        ensure_ascii=False,
        indent=None,
        label="reproductive/developmental empirical report",
    )
    _strict_json.emit_canonical(
        report,
        writer,
        max_nesting=MAX_JSON_NESTING,
    )
    writer.write(b"\n")
    encoded = writer.finish()
    if validate and isinstance(report, Mapping) and "schema_id" in report:
        _validate_emitted_report(report)
    return encoded
