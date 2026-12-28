"""Offline deterministic immune-pathology independent-unit evidence accounting.

The module inventories declared native human/animal records. It does not estimate
immune risk, compare incidence, infer safety or efficacy, or authenticate source
provenance. Exact decimal scheduling and canonical JSON are used throughout.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

from . import _empirical_core, _strict_json

SCHEMA_ID = "baseevidence-immune-pathology-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-immune-pathology-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_immune_pathology_independent_unit_evidence_accounting"  # SECRETS-GUARD-IGNORE: public analysis vocabulary

D1 = "immune_pathology_empirical.acute_systemic_and_local_reactogenicity"
D2 = "immune_pathology_empirical.antigen_specific_humoral_immunogenicity"
D3 = "immune_pathology_empirical.antigen_specific_cellular_and_graft_immunity"
D4 = "immune_pathology_empirical.hematologic_and_lymphoid_injury"
D5 = "immune_pathology_empirical.immune_mediated_organ_pathology"
D6 = "immune_pathology_empirical.post_cessation_resolution_and_rechallenge"
EMPIRICAL_DOMAINS = (D1, D2, D3, D4, D5, D6)
DOMAIN_LEDGER_KEYS = {
    D1: "acute_systemic_and_local_reactogenicity",
    D2: "antigen_specific_humoral_immunogenicity",
    D3: "antigen_specific_cellular_and_graft_immunity",
    D4: "hematologic_and_lymphoid_injury",
    D5: "immune_mediated_organ_pathology",
    D6: "post_cessation_resolution_and_rechallenge",
}
MODEL_CLASSES = frozenset({"human", "animal"})
PRIMARY_DOMAINS = frozenset({D1, D2, D3, D4, D5})

D1_ROLES = frozenset({
    "local_clinical", "systemic_clinical", "physiological", "cytokine", "complement", "innate",
})
D1_CLINICAL_ROLES = frozenset({"local_clinical", "systemic_clinical", "physiological"})
D1_NATIVE_ROLES = D1_ROLES - D1_CLINICAL_ROLES
D2_ROLES = frozenset({"binding_antibody", "neutralizing_antibody"})
D3_DIRECT_ROLE = "antigen_specific_cellular"
D3_GRAFT_ROLES = frozenset({"alloreactivity", "graft_rejection_clinical", "graft_rejection_functional"})
D3_PROXY_ROLES = frozenset({"polyclonal_stimulation", "bulk_cytokine", "ex_vivo_cytolysis"})
D3_ROLES = frozenset({D3_DIRECT_ROLE}) | D3_GRAFT_ROLES | D3_PROXY_ROLES
D4_CIRCULATING_ROLES = frozenset({"circulating_counts", "blood_smear", "cytopenia", "immune_cell_depletion"})
D4_TISSUE_ROLES = frozenset({
    "marrow_cellularity", "spleen_cellularity", "thymus_cellularity", "draining_node_cellularity",
})
D4_ROLES = D4_CIRCULATING_ROLES | D4_TISSUE_ROLES
D5_CORE_ROLES = frozenset({
    "hypersensitivity", "autoimmunity", "immune_complex_disease", "vasculitis",
    "ocular_skin_immune_injury", "target_organ_immune_injury",
})
D5_ROLES = D5_CORE_ROLES | {"graft_pathology"}
ROLES_BY_DOMAIN = {
    D1: D1_ROLES,
    D2: D2_ROLES,
    D3: D3_ROLES,
    D4: D4_ROLES,
    D5: D5_ROLES,
    D6: D1_ROLES | D2_ROLES | D3_ROLES | D4_ROLES | D5_ROLES | {"rechallenge_outcome"},
}
CONTROL_KINDS = frozenset({
    "untreated", "mock", "vehicle", "route", "editor_null", "vector_only",
    "unmodified_graft", "positive_hazard",
})
NEGATIVE_CONTROL_KINDS = frozenset({
    "untreated", "mock", "vehicle", "route", "editor_null", "vector_only", "unmodified_graft",
})
QC_COMPONENTS = frozenset({
    "cutpoint", "specificity", "sensitivity", "lod", "precision", "matrix", "stability",
    "stimulation_background", "viability", "positive_controls", "negative_controls",
})
COLLECTION_MODES = frozenset({"longitudinal", "terminal", "clinical", "ex_vivo_proxy"})
SOURCE_CONTEXTS = frozenset({"organism_sample", "clinical", "ex_vivo", "terminal"})
ARTIFACT_KINDS = frozenset({
    "none", "well", "dilution", "section", "lesion", "assay", "technical_replicate", "timepoint",
})

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_JSON_NODES = 1_000_000
MAX_JSON_INTEGER_DIGITS = 4000
MAX_DECIMAL_DIGITS = 4000
MAX_UNITS = 128
MAX_ARMS = 128
MAX_STRATA = 128
MAX_ANTIGENS = 128
MAX_MATRICES = 128
MAX_REQUIREMENTS = 512
MAX_ASSAYS = 128
MAX_QC_RECORDS = 4096
MAX_ADMINISTRATION_RECORDS = 4096
MAX_OBSERVATIONS = 65_536
MAX_OBSERVATIONS_PER_UNIT = 4096
MAX_LEDGER_ROWS = 4096
MAX_SCHEDULE_ASSESSMENTS = 128
MAX_REQUIRED_COMBINATIONS = 1_000_000
MAX_CANDIDATE_SCOPES = 1_000_000
MAX_BLOCKING_REASONS = 20_000
MAX_GAPS_RETAINED = 512
MAX_NATIVE_NUMBER = Decimal("1e300")

READINESS_KEYS = frozenset({
    "immune_safety_established", "immunological_inertness_established", "tolerability_established",
    "allograft_acceptance_established", "functional_rejuvenation_established",
    "clinical_safety_established", "clinical_efficacy_established", "clinical_ready",
    "intervention_authorized",
})
NONCLAIMS = {
    "immune_competence_not_immune_pathology": "Functional immune competence and immune-pathology evidence are separate scopes; neither substitutes for the other.",
    "exposure_not_host_immune_response": "Administered dose, formulation exposure, vector presence, or payload exposure is not a host immune response.",
    "immune_biomarker_not_clinical_immune_outcome": "Cytokine, complement, innate, antibody, cellular, or other biomarkers do not alone establish clinical immune syndromes or outcomes.",
    "positive_or_negative_immune_findings_not_safety_or_harm": "Measured positive and negative immune findings remain observations and imply neither automatic harm nor safety.",
    "bounds_not_zero_seronegativity_or_absence": "Below-LOD/LOQ results retain native bounds and null quantity; they are not zero, seronegativity, resolution, or absence.",
    "late_resolution_accounting_not_functional_durability": "Late persistence, resolution, and rechallenge accounting is not functional durability, rejuvenation, efficacy, or safety.",
    "independent_units_only": "Wells, dilutions, sections, lesions, assays, technical replicates, and timepoints never increase independent organism n.",
    "no_cross_scope_pooling_or_composite_score": "Arms, strata, antigens, matrices, cell types, organs, assays, and times remain separate; no risk, incidence, composite score, or cross-scope pooling is computed.",
    "declared_provenance_unverified": "Measured, identity, allocation, assay, observation, pathology, adjudication, schedule, and QC declarations are inventoried, not authenticated.",
    "scoped_review_only": "Research-record completeness permits at most scoped human review, never safety, tolerability, graft acceptance, efficacy, readiness, or authorization.",
}
LIMITATIONS = (
    "Deterministic standard-library accounting of declared records only; no biological model, immune-risk estimator, incidence comparison, or composite score is run.",
    "All provenance, identity, allocation, assay, QC, pathology, blinding, specialty review, cause adjudication, and source declarations remain unauthenticated.",
    "Positive and negative measured findings are retained as observations; completeness is not safety, harm, tolerance, inertness, graft acceptance, efficacy, or readiness.",
    "Missing, null, unknown, conflicting, unevaluable, synthetic, derived, and model records fail closed and never become negative, zero, resolved, or measured evidence.",
    "Terminal animal pathology uses separately allocated prescheduled necropsy cohorts and complete ITT accounting; early deaths remain in scope.",
    "Research completeness enables at most eligible_for_scoped_human_review and no clinical or biological claim.",
)


class _Issues(_empirical_core.Issues):
    def __init__(self) -> None:
        super().__init__(max_reasons=MAX_BLOCKING_REASONS)

    def add(self, code: str, message: str) -> None:
        try:
            super().add(code, message)
        except ValueError as error:
            if "exceed" in str(error):
                raise ValueError(f"blocking reasons exceed the graph-wide budget of {MAX_BLOCKING_REASONS}") from error
            raise


class _Gaps(_empirical_core.Gaps):
    def __init__(self) -> None:
        super().__init__(max_retained=MAX_GAPS_RETAINED)


class _CombinationBudget:
    def __init__(self) -> None:
        self.used = 0
        self.by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}
        self.candidate_scopes_used = 0
        self.candidate_scopes_by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}

    def charge(self, domain: str, count: int) -> None:
        if self.used + count > MAX_REQUIRED_COMBINATIONS:
            raise ValueError(f"required-combination graph exceeds the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS}")
        self.used += count
        self.by_domain[domain] += count

    def charge_candidate_scopes(self, domain: str, count: int) -> None:
        if self.candidate_scopes_used + count > MAX_CANDIDATE_SCOPES:
            raise ValueError(f"terminal/candidate-scope graph exceeds the pre-probe work budget of {MAX_CANDIDATE_SCOPES}")
        self.candidate_scopes_used += count
        self.candidate_scopes_by_domain[domain] += count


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


def _ids(value: Any, name: str, *, maximum: int = 512) -> list[str]:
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


def _design(value: Any, name: str) -> dict[str, str]:
    item = _mapping(value, name)
    _keys(item, required={"mode", "description"}, name=name)
    if item["mode"] not in ("parallel_independent", "paired_within_unit"):
        raise ValueError(f"{name}.mode must be parallel_independent or paired_within_unit")
    return {"mode": item["mode"], "description": _text(item["description"], f"{name}.description", maximum=4000)}


def load_immune_pathology_empirical_input(path: str | Path) -> dict[str, Any]:
    """Load bounded strict UTF-8 JSON, retaining exact JSON decimal values."""
    raw = _strict_json.read_regular_bounded(path, MAX_INPUT_BYTES, "immune-pathology empirical input")
    document = _strict_json.loads_strict_json(
        raw,
        "immune-pathology empirical input",
        max_nesting=MAX_JSON_NESTING,
        max_nodes=MAX_JSON_NODES,
        max_int_digits=MAX_JSON_INTEGER_DIGITS,
        max_decimal_digits=MAX_DECIMAL_DIGITS,
        max_native_number=MAX_NATIVE_NUMBER,
        parse_mode="decimal",
        count_leaf_depth=True,
    )
    if not isinstance(document, dict):
        raise ValueError("immune-pathology empirical input must be a JSON object")
    return document


def _canonical_number(value: int | float | Decimal) -> str:
    return _strict_json.canonical_number(value)


def _canonical_json(value: Any) -> bytes:
    """Serialize strict canonical JSON with exact decimal number lexemes."""
    return _strict_json.encode_canonical_json(
        value,
        max_bytes=None,
        ensure_ascii=False,
        indent=None,
        max_nesting=MAX_JSON_NESTING,
        label="immune-pathology empirical report",
    )


def _json_exact_equal(left: Any, right: Any) -> bool:
    return _strict_json.json_exact_equal(
        left,
        right,
        max_nesting=MAX_JSON_NESTING,
    )


def _registry(value: Any, name: str, id_field: str, maximum: int) -> list[Mapping[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    items = [_mapping(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    ids = [_text(item.get(id_field), f"{name}[{index}].{id_field}") for index, item in enumerate(items)]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{name} contains duplicate {id_field} values")
    return items


def _review_record(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    fields = {
        "status", "provenance", "direct_empirical", "direct_measurement", "description",
        "independent", "blinded", "site_specific",
    }
    _keys(item, required=fields, name=name)
    if item["status"] not in ("measured", "adjudicated", "not_assessed", "unevaluable", "not_applicable"):
        raise ValueError(f"{name}.status is unsupported")
    return {
        "status": item["status"], "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        **_direct_flags(item, name),
        "independent": _boolean(item["independent"], f"{name}.independent"),
        "blinded": _boolean(item["blinded"], f"{name}.blinded"),
        "site_specific": _boolean(item["site_specific"], f"{name}.site_specific"),
        "description": _text(item["description"], f"{name}.description", maximum=4000),
    }


def _validate_registries(document: Mapping[str, Any]) -> dict[str, Any]:
    route_id = document["administration_route"]["route_id"]
    site_id = document["target_site"]["site_id"]
    intervention = document["intervention"]
    graft = intervention["delivery_kind"] == "cell_or_tissue"
    strata = []
    for index, stratum in enumerate(_registry(document["strata"], "strata", "stratum_id", MAX_STRATA)):
        name = f"strata[{index}]"
        fields = {
            "stratum_id", "species_id", "sex", "strain_id", "age_cohort", "disease_model_class",
            "baseline_serostatus", "graft_relationship", "description",
        }
        _keys(stratum, required=fields, name=name)
        normalized = {
            field: _text(stratum[field], f"{name}.{field}", maximum=1000 if field == "description" else 200)
            for field in fields
        }
        if normalized["species_id"] != document["species_id"]:
            raise ValueError(f"{name}.species_id must match the report species")
        strata.append(normalized)
    strata.sort(key=lambda item: item["stratum_id"])
    stratum_map = {item["stratum_id"]: item for item in strata}

    units = []
    for index, unit in enumerate(_registry(document["independent_units"], "independent_units", "unit_id", MAX_UNITS)):
        name = f"independent_units[{index}]"
        _keys(unit, required={"unit_id", "stratum_id", "cohort_id", "provenance", "description"}, name=name)
        if unit["stratum_id"] not in stratum_map:
            raise ValueError(f"{name} references an undeclared stratum")
        units.append({
            "unit_id": unit["unit_id"], "stratum_id": unit["stratum_id"],
            "cohort_id": _text(unit["cohort_id"], f"{name}.cohort_id"),
            "provenance": _provenance(unit["provenance"], f"{name}.provenance"),
            "description": _text(unit["description"], f"{name}.description", maximum=4000),
        })
    units.sort(key=lambda item: item["unit_id"])
    unit_ids = {item["unit_id"] for item in units}

    arms = []
    allocated = set()
    for index, arm in enumerate(_registry(document["arms"], "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        fields = {
            "arm_id", "role", "control_kind", "formulation_id", "graft_id", "route_id", "site_id",
            "regimen_id", "unit_ids", "description",
        }
        _keys(arm, required=fields, name=name)
        if arm["role"] not in ("treated", "comparator"):
            raise ValueError(f"{name}.role must be treated or comparator")
        control_kind = _nullable_text(arm["control_kind"], f"{name}.control_kind")
        if arm["role"] == "treated" and control_kind is not None:
            raise ValueError(f"{name}.control_kind must be null for a treated arm")
        if arm["role"] == "comparator" and control_kind not in CONTROL_KINDS:
            raise ValueError(f"{name}.control_kind is unsupported for a comparator")
        if arm["route_id"] != route_id or arm["site_id"] != site_id or arm["regimen_id"] != document["regimen"]["regimen_id"]:
            raise ValueError(f"{name} route/site/regimen must exactly match the report scope")
        formulation_id = _nullable_text(arm["formulation_id"], f"{name}.formulation_id")
        graft_id = _nullable_text(arm["graft_id"], f"{name}.graft_id")
        members = _ids(arm["unit_ids"], f"{name}.unit_ids", maximum=MAX_UNITS)
        if not members or any(unit_id not in unit_ids for unit_id in members):
            raise ValueError(f"{name} must reference declared independent units")
        for unit_id in members:
            if unit_id in allocated and arm["role"] == "treated":
                raise ValueError(f"independent unit {unit_id} is allocated to more than one treated arm")
        allocated.update(members)
        if arm["role"] == "treated":
            if formulation_id != intervention["formulation_id"] or graft_id != intervention["graft_id"]:
                raise ValueError(f"{name} formulation/graft identity must match the scoped intervention")
        elif control_kind != "unmodified_graft" and graft_id is not None:
            raise ValueError(f"{name}.graft_id must be null except for an unmodified-graft control")
        arms.append({
            "arm_id": arm["arm_id"], "role": arm["role"], "control_kind": control_kind,
            "formulation_id": formulation_id, "graft_id": graft_id, "route_id": route_id, "site_id": site_id,
            "regimen_id": arm["regimen_id"], "unit_ids": members,
            "description": _text(arm["description"], f"{name}.description", maximum=4000),
        })
    if allocated != unit_ids:
        raise ValueError("every declared independent unit must be allocated to a structured arm")
    arms.sort(key=lambda item: item["arm_id"])

    antigens = []
    for index, antigen in enumerate(_registry(document["antigens"], "antigens", "antigen_id", MAX_ANTIGENS)):
        name = f"antigens[{index}]"
        fields = {"antigen_id", "role", "pre_existing_reactivity_applicable", "description"}
        _keys(antigen, required=fields, name=name)
        if antigen["role"] not in ("editor", "vector", "payload", "graft", "other"):
            raise ValueError(f"{name}.role is unsupported")
        if antigen["role"] == "graft" and not graft:
            raise ValueError(f"{name}.role graft requires cell/tissue delivery")
        antigens.append({
            "antigen_id": antigen["antigen_id"], "role": antigen["role"],
            "pre_existing_reactivity_applicable": _boolean(
                antigen["pre_existing_reactivity_applicable"], f"{name}.pre_existing_reactivity_applicable",
            ),
            "description": _text(antigen["description"], f"{name}.description", maximum=4000),
        })
    antigens.sort(key=lambda item: item["antigen_id"])

    matrices = []
    for index, matrix in enumerate(_registry(document["matrices"], "matrices", "matrix_id", MAX_MATRICES)):
        name = f"matrices[{index}]"
        _keys(matrix, required={"matrix_id", "kind", "site_id", "organ_id", "description"}, name=name)
        matrix_site = _nullable_text(matrix["site_id"], f"{name}.site_id")
        if matrix_site is not None and matrix_site != site_id:
            raise ValueError(f"{name}.site_id must match the report target site")
        matrices.append({
            "matrix_id": matrix["matrix_id"], "kind": _text(matrix["kind"], f"{name}.kind"),
            "site_id": matrix_site, "organ_id": _nullable_text(matrix["organ_id"], f"{name}.organ_id"),
            "description": _text(matrix["description"], f"{name}.description", maximum=4000),
        })
    matrices.sort(key=lambda item: item["matrix_id"])
    matrix_map = {item["matrix_id"]: item for item in matrices}
    antigen_ids = {item["antigen_id"] for item in antigens}

    requirements = []
    for index, requirement in enumerate(_registry(document["requirements"], "requirements", "requirement_id", MAX_REQUIREMENTS)):
        name = f"requirements[{index}]"
        fields = {
            "requirement_id", "domain", "role", "antigen_id", "matrix_id", "cell_type", "organ_id",
            "outcome_kind", "isotype", "assay_cutpoint", "native_unit", "collection_mode", "schedule",
            "prespecified", "mirrors_requirement_id", "description",
        }
        _keys(requirement, required=fields, name=name)
        domain = requirement["domain"]
        role = requirement["role"]
        if domain not in EMPIRICAL_DOMAINS or role not in ROLES_BY_DOMAIN[domain]:
            raise ValueError(f"{name} has an unsupported native domain or role")
        antigen_id = _nullable_text(requirement["antigen_id"], f"{name}.antigen_id")
        if antigen_id is not None and antigen_id not in antigen_ids:
            raise ValueError(f"{name} references an undeclared antigen")
        matrix_id = _nullable_text(requirement["matrix_id"], f"{name}.matrix_id")
        if matrix_id is not None and matrix_id not in matrix_map:
            raise ValueError(f"{name} references an undeclared matrix")
        if requirement["collection_mode"] not in COLLECTION_MODES:
            raise ValueError(f"{name}.collection_mode is unsupported")
        mirror_id = _nullable_text(requirement["mirrors_requirement_id"], f"{name}.mirrors_requirement_id")
        if (domain == D6) != (mirror_id is not None) and role != "rechallenge_outcome":
            raise ValueError(f"{name}.mirrors_requirement_id is required exactly for mirrored D6 requirements")
        if role == "rechallenge_outcome" and mirror_id is not None:
            raise ValueError(f"{name}.rechallenge_outcome cannot mirror a primary requirement")
        requirements.append({
            "requirement_id": requirement["requirement_id"], "domain": domain, "role": role,
            "antigen_id": antigen_id, "matrix_id": matrix_id,
            "cell_type": _nullable_text(requirement["cell_type"], f"{name}.cell_type"),
            "organ_id": _nullable_text(requirement["organ_id"], f"{name}.organ_id"),
            "outcome_kind": _nullable_text(requirement["outcome_kind"], f"{name}.outcome_kind"),
            "isotype": _nullable_text(requirement["isotype"], f"{name}.isotype"),
            "assay_cutpoint": _nullable_text(requirement["assay_cutpoint"], f"{name}.assay_cutpoint", maximum=1000),
            "native_unit": _text(requirement["native_unit"], f"{name}.native_unit", maximum=100),
            "collection_mode": requirement["collection_mode"], "schedule": _times(requirement["schedule"], f"{name}.schedule"),
            "prespecified": _boolean(requirement["prespecified"], f"{name}.prespecified"),
            "mirrors_requirement_id": mirror_id,
            "description": _text(requirement["description"], f"{name}.description", maximum=4000),
        })
    requirements.sort(key=lambda item: item["requirement_id"])

    assays = []
    for index, assay in enumerate(_registry(document["assays"], "assays", "assay_id", MAX_ASSAYS)):
        name = f"assays[{index}]"
        fields = {
            "assay_id", "domain", "kind", "quantitative", "matrix_appropriate", "provenance",
            "direct_empirical", "direct_measurement", "description",
        }
        _keys(assay, required=fields, name=name)
        if assay["domain"] not in EMPIRICAL_DOMAINS:
            raise ValueError(f"{name}.domain is unsupported")
        assays.append({
            "assay_id": assay["assay_id"], "domain": assay["domain"],
            "kind": _text(assay["kind"], f"{name}.kind"),
            "quantitative": _boolean(assay["quantitative"], f"{name}.quantitative"),
            "matrix_appropriate": _boolean(assay["matrix_appropriate"], f"{name}.matrix_appropriate"),
            "provenance": _provenance(assay["provenance"], f"{name}.provenance"), **_direct_flags(assay, name),
            "description": _text(assay["description"], f"{name}.description", maximum=4000),
        })
    assays.sort(key=lambda item: item["assay_id"])
    return {
        "strata": strata, "independent_units": units, "arms": arms, "antigens": antigens,
        "matrices": matrices, "requirements": requirements, "assays": assays,
        "unit_ids": unit_ids, "target_site_id": site_id, "graft": graft, "model_class": document["model_class"],
    }


def _validate_qc(value: Any, registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    assays = {item["assay_id"]: item for item in registries["assays"]}
    antigens = {item["antigen_id"] for item in registries["antigens"]}
    matrices = {item["matrix_id"] for item in registries["matrices"]}
    records = []
    seen = set()
    for index, qc in enumerate(_registry(value, "qc_records", "qc_id", MAX_QC_RECORDS)):
        name = f"qc_records[{index}]"
        fields = {
            "qc_id", "assay_id", "antigen_id", "matrix_id", "cell_type", "component", "status",
            "provenance", "direct_empirical", "direct_measurement", "description",
        }
        _keys(qc, required=fields, name=name)
        if qc["assay_id"] not in assays or qc["component"] not in QC_COMPONENTS:
            raise ValueError(f"{name} references an undeclared assay or unsupported component")
        antigen_id = _nullable_text(qc["antigen_id"], f"{name}.antigen_id")
        matrix_id = _nullable_text(qc["matrix_id"], f"{name}.matrix_id")
        cell_type = _nullable_text(qc["cell_type"], f"{name}.cell_type")
        if antigen_id is not None and antigen_id not in antigens:
            raise ValueError(f"{name} references an undeclared antigen")
        if matrix_id is not None and matrix_id not in matrices:
            raise ValueError(f"{name} references an undeclared matrix")
        identity = (qc["assay_id"], antigen_id, matrix_id, cell_type, qc["component"])
        if identity in seen:
            raise ValueError(f"{name} duplicates an assay/antigen/matrix/cell/component QC identity")
        seen.add(identity)
        if qc["status"] not in ("passed", "failed", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        records.append({
            "qc_id": qc["qc_id"], "assay_id": qc["assay_id"], "antigen_id": antigen_id,
            "matrix_id": matrix_id, "cell_type": cell_type, "component": qc["component"], "status": qc["status"],
            "provenance": _provenance(qc["provenance"], f"{name}.provenance"), **_direct_flags(qc, name),
            "description": _text(qc["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda item: item["qc_id"])
    return records


def _validate_administrations(value: Any, registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    units = {item["unit_id"] for item in registries["independent_units"]}
    arms = {item["arm_id"]: item for item in registries["arms"]}
    records = []
    for index, record in enumerate(_registry(value, "administration_records", "administration_id", MAX_ADMINISTRATION_RECORDS)):
        name = f"administration_records[{index}]"
        fields = {
            "administration_id", "unit_id", "arm_id", "administration_kind", "scheduled_time", "actual_time",
            "status", "status_reason", "provenance", "direct_empirical", "direct_measurement", "description",
        }
        _keys(record, required=fields, name=name)
        arm = arms.get(record["arm_id"])
        if record["unit_id"] not in units or arm is None or record["unit_id"] not in arm["unit_ids"]:
            raise ValueError(f"{name} references an invalid unit/arm allocation")
        if record["administration_kind"] not in ("primary", "rechallenge"):
            raise ValueError(f"{name}.administration_kind must be primary or rechallenge")
        if record["status"] not in ("measured", "not_assessed", "unevaluable", "conflicting", "unknown"):
            raise ValueError(f"{name}.status is unsupported")
        records.append({
            "administration_id": record["administration_id"], "unit_id": record["unit_id"], "arm_id": record["arm_id"],
            "administration_kind": record["administration_kind"],
            "scheduled_time": _decimal(record["scheduled_time"], f"{name}.scheduled_time", nonnegative=True),
            "actual_time": _decimal(record["actual_time"], f"{name}.actual_time", nonnegative=True),
            "status": record["status"], "status_reason": _nullable_text(record["status_reason"], f"{name}.status_reason"),
            "provenance": _provenance(record["provenance"], f"{name}.provenance"), **_direct_flags(record, name),
            "description": _text(record["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda item: item["administration_id"])
    return records


def _validate_unit_rows(value: Any, expected: set[tuple[str, str]], name: str, reviews_required: bool) -> list[dict[str, Any]]:
    raw = _sequence(value, f"{name}.units")
    if len(raw) > MAX_LEDGER_ROWS:
        raise ValueError(f"{name}.units exceeds {MAX_LEDGER_ROWS} entries")
    fields = {
        "unit_id", "arm_id", "dosed", "early_death", "withdrawn_or_lost", "excluded", "unknown_disposition",
        "terminal_cohort_id", "terminal_time", "terminal_prescheduled", "necropsied", "reason",
    }
    if reviews_required:
        fields.update(("pathology_review", "clinical_surveillance", "cause_adjudication", "specialty_adjudication"))
    rows = []
    seen = set()
    for index, item in enumerate(raw):
        row_name = f"{name}.units[{index}]"
        row = _mapping(item, row_name)
        _keys(row, required=fields, name=row_name)
        pair = (row["unit_id"], row["arm_id"])
        if pair in seen:
            raise ValueError(f"{row_name} duplicates a unit/arm row")
        seen.add(pair)
        normalized = {
            "unit_id": _text(row["unit_id"], f"{row_name}.unit_id"),
            "arm_id": _text(row["arm_id"], f"{row_name}.arm_id"),
            "dosed": _nullable_boolean(row["dosed"], f"{row_name}.dosed"),
            "early_death": _nullable_boolean(row["early_death"], f"{row_name}.early_death"),
            "withdrawn_or_lost": _nullable_boolean(row["withdrawn_or_lost"], f"{row_name}.withdrawn_or_lost"),
            "excluded": _nullable_boolean(row["excluded"], f"{row_name}.excluded"),
            "unknown_disposition": _nullable_boolean(row["unknown_disposition"], f"{row_name}.unknown_disposition"),
            "terminal_cohort_id": _nullable_text(row["terminal_cohort_id"], f"{row_name}.terminal_cohort_id"),
            "terminal_time": _decimal(row["terminal_time"], f"{row_name}.terminal_time", nullable=True, nonnegative=True),
            "terminal_prescheduled": _nullable_boolean(row["terminal_prescheduled"], f"{row_name}.terminal_prescheduled"),
            "necropsied": _nullable_boolean(row["necropsied"], f"{row_name}.necropsied"),
            "reason": _nullable_text(row["reason"], f"{row_name}.reason"),
        }
        if reviews_required:
            normalized.update({
                "pathology_review": _review_record(row["pathology_review"], f"{row_name}.pathology_review"),
                "clinical_surveillance": _review_record(row["clinical_surveillance"], f"{row_name}.clinical_surveillance"),
                "cause_adjudication": _review_record(row["cause_adjudication"], f"{row_name}.cause_adjudication"),
                "specialty_adjudication": _review_record(row["specialty_adjudication"], f"{row_name}.specialty_adjudication"),
            })
        rows.append(normalized)
    if seen != expected:
        raise ValueError(f"{name}.units must exactly reconcile every selected unit/arm allocation")
    rows.sort(key=lambda item: (item["arm_id"], item["unit_id"]))
    return rows


def _validate_ledger(value: Any, registries: Mapping[str, Any]) -> dict[str, Any]:
    raw = _mapping(value, "evidence_ledger")
    _keys(raw, required=set(DOMAIN_LEDGER_KEYS.values()), name="evidence_ledger")
    arms = {item["arm_id"]: item for item in registries["arms"]}
    requirements = {item["requirement_id"]: item for item in registries["requirements"]}
    ledger = {}
    for domain in EMPIRICAL_DOMAINS:
        key = DOMAIN_LEDGER_KEYS[domain]
        name = f"evidence_ledger.{key}"
        entry = _mapping(raw[key], name)
        common = {
            "status", "provenance", "design", "treated_arm_ids", "comparator_arm_ids", "required_requirement_ids",
            "requirements_prespecified", "declared_common_completer_unit_ids", "units", "limitations",
        }
        extras = {"last_administration_time", "cessation_time", "final_horizon"} if domain == D6 else set()
        _keys(entry, required=common | extras, name=name)
        treated = _ids(entry["treated_arm_ids"], f"{name}.treated_arm_ids", maximum=MAX_ARMS)
        comparators = _ids(entry["comparator_arm_ids"], f"{name}.comparator_arm_ids", maximum=MAX_ARMS)
        if any(arm_id not in arms or arms[arm_id]["role"] != "treated" for arm_id in treated):
            raise ValueError(f"{name}.treated_arm_ids references an invalid treated arm")
        if any(arm_id not in arms or arms[arm_id]["role"] != "comparator" for arm_id in comparators):
            raise ValueError(f"{name}.comparator_arm_ids references an invalid comparator arm")
        required = _ids(entry["required_requirement_ids"], f"{name}.required_requirement_ids", maximum=MAX_REQUIREMENTS)
        if any(item not in requirements or requirements[item]["domain"] != domain for item in required):
            raise ValueError(f"{name}.required_requirement_ids must reference requirements from its own domain")
        selected = treated + comparators
        expected = {(unit_id, arm_id) for arm_id in selected for unit_id in arms[arm_id]["unit_ids"]}
        domain_requirements = [item for item in requirements.values() if item["domain"] == domain]
        reviews_required = (
            domain == D5
            or (domain == D6 and any(item["role"] in D5_ROLES and item["collection_mode"] == "terminal" for item in domain_requirements))
            or (registries["model_class"] == "human" and any(item["role"] in D4_TISSUE_ROLES for item in domain_requirements))
        )
        normalized = {
            "status": _status(entry["status"], f"{name}.status"),
            "provenance": _provenance(entry["provenance"], f"{name}.provenance"),
            "design": _design(entry["design"], f"{name}.design"),
            "treated_arm_ids": treated, "comparator_arm_ids": comparators,
            "required_requirement_ids": required,
            "requirements_prespecified": _boolean(entry["requirements_prespecified"], f"{name}.requirements_prespecified"),
            "declared_common_completer_unit_ids": _ids(
                entry["declared_common_completer_unit_ids"], f"{name}.declared_common_completer_unit_ids", maximum=MAX_UNITS,
            ),
            "units": _validate_unit_rows(entry["units"], expected, name, reviews_required),
            "limitations": _text(entry["limitations"], f"{name}.limitations", maximum=4000),
        }
        if domain == D6:
            normalized.update({
                "last_administration_time": _decimal(entry["last_administration_time"], f"{name}.last_administration_time", nullable=True, nonnegative=True),
                "cessation_time": _decimal(entry["cessation_time"], f"{name}.cessation_time", nullable=True, nonnegative=True),
                "final_horizon": _decimal(entry["final_horizon"], f"{name}.final_horizon", nullable=True, positive=True),
            })
        ledger[key] = normalized
    return ledger


def _native_value(value: Any, name: str, quantitative: bool) -> Decimal | str | None:
    if value is None:
        return None
    if quantitative:
        return _decimal(value, name, nonnegative=True)
    return _text(value, name, maximum=4000)


def _validate_observations(value: Any, registries: Mapping[str, Any], ledger: Mapping[str, Any]) -> list[dict[str, Any]]:
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    arms = {item["arm_id"]: item for item in registries["arms"]}
    requirements = {item["requirement_id"]: item for item in registries["requirements"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    rows = {
        (row["unit_id"], row["arm_id"]): row
        for key in DOMAIN_LEDGER_KEYS.values() for row in ledger[key]["units"]
    }
    records = []
    per_unit: dict[str, int] = {}
    for index, observation in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        fields = {
            "observation_id", "domain", "requirement_id", "assay_id", "unit_id", "arm_id", "collection_mode",
            "scheduled_time", "actual_time", "status", "status_reason", "detection_status", "provenance",
            "direct_empirical", "direct_measurement", "native_value", "native_unit", "lod", "loq", "isotype",
            "matrix_id", "cell_type", "stimulation_specificity", "within_organism_linkage_id", "source_context",
            "technical_artifact_kind", "technical_artifact_count", "description",
        }
        _keys(observation, required=fields, name=name)
        requirement = requirements.get(observation["requirement_id"])
        assay = assays.get(observation["assay_id"])
        unit = units.get(observation["unit_id"])
        arm = arms.get(observation["arm_id"])
        if requirement is None or assay is None or unit is None or arm is None:
            raise ValueError(f"{name} references an undeclared requirement, assay, unit, or arm")
        domain = requirement["domain"]
        if (
            observation["domain"] != domain or assay["domain"] != domain
            or observation["unit_id"] not in arm["unit_ids"]
            or observation["collection_mode"] != requirement["collection_mode"]
        ):
            raise ValueError(f"{name} observation/assay domain, collection mode, or unit/arm allocation is inconsistent")
        if observation["status"] not in ("measured", "not_assessed", "unevaluable", "conflicting", "unknown"):
            raise ValueError(f"{name}.status is unsupported")
        detection = observation["detection_status"]
        if detection not in ("positive", "negative", "below_lod", "below_loq", "observed_zero", "not_applicable"):
            raise ValueError(f"{name}.detection_status is unsupported")
        quantitative = assay["quantitative"]
        native_value = _native_value(observation["native_value"], f"{name}.native_value", quantitative)
        lod = _decimal(observation["lod"], f"{name}.lod", nullable=True, positive=True)
        loq = _decimal(observation["loq"], f"{name}.loq", nullable=True, positive=True)
        if lod is not None and loq is not None and lod > loq:
            raise ValueError(f"{name}.lod cannot exceed loq")
        if not quantitative and (lod is not None or loq is not None):
            raise ValueError(f"{name} qualitative observation cannot carry numeric LOD/LOQ")
        if observation["status"] == "measured":
            if detection == "positive" and (native_value is None or quantitative and native_value <= 0):
                raise ValueError(f"{name} positive detection requires a positive native value or nonnull qualitative finding")
            if detection == "negative" and native_value is None:
                raise ValueError(f"{name} negative measured finding requires a native result, not null")
            if detection == "observed_zero" and not quantitative or detection == "observed_zero" and native_value != 0:
                raise ValueError(f"{name} observed_zero requires an exact numeric zero")
            if detection in ("below_lod", "below_loq") and native_value is not None:
                raise ValueError(f"{name} below-LOD/LOQ native_value must be null")
            if detection == "below_lod" and lod is None:
                raise ValueError(f"{name} below_lod requires a native LOD bound")
            if detection == "below_loq" and loq is None:
                raise ValueError(f"{name} below_loq requires a native LOQ bound")
            if detection == "not_applicable":
                raise ValueError(f"{name} measured status requires an explicit detection status")
        elif native_value is not None or detection != "not_applicable" or lod is not None or loq is not None:
            raise ValueError(f"{name} nonmeasured status requires null value/bounds and not_applicable detection")
        scheduled = _decimal(observation["scheduled_time"], f"{name}.scheduled_time", nonnegative=True)
        actual = _decimal(observation["actual_time"], f"{name}.actual_time", nonnegative=True)
        row = rows.get((observation["unit_id"], observation["arm_id"]))
        if (
            row is not None and row["terminal_time"] is not None
            and scheduled > row["terminal_time"] and requirement["collection_mode"] != "terminal"
        ):
            raise ValueError(f"{name} nonterminal observation occurs after the unit's exact terminal disposition")
        terminal_early = bool(
            row is not None and row["early_death"] is True and domain in (D4, D5)
            and scheduled == row["terminal_time"]
        )
        if scheduled not in requirement["schedule"] and not terminal_early:
            raise ValueError(f"{name}.scheduled_time is outside its requirement schedule")
        if requirement["collection_mode"] == "terminal" and (
            row is None or scheduled != row["terminal_time"]
        ):
            raise ValueError(f"{name} terminal observation must match its unit's exact terminal time")
        source_context = observation["source_context"]
        if source_context not in SOURCE_CONTEXTS:
            raise ValueError(f"{name}.source_context is unsupported")
        expected_context = {
            "terminal": "terminal", "clinical": "clinical", "ex_vivo_proxy": "ex_vivo",
        }.get(requirement["collection_mode"])
        if expected_context is not None and source_context != expected_context:
            raise ValueError(f"{name}.source_context does not match its collection mode")
        if requirement["collection_mode"] == "longitudinal" and source_context not in ("organism_sample", "clinical"):
            raise ValueError(f"{name} longitudinal observation must be an organism sample or clinical observation")
        linkage = _nullable_text(observation["within_organism_linkage_id"], f"{name}.within_organism_linkage_id")
        if domain == D3 and linkage != observation["unit_id"]:
            raise ValueError(f"{name} D3 observation must link exactly to its source organism")
        if domain != D3 and linkage is not None:
            raise ValueError(f"{name}.within_organism_linkage_id must be null outside D3")
        stimulation = observation["stimulation_specificity"]
        if stimulation not in ("antigen_specific", "polyclonal", "bulk", "not_applicable"):
            raise ValueError(f"{name}.stimulation_specificity is unsupported")
        expected_stimulation = {
            D3_DIRECT_ROLE: "antigen_specific", "alloreactivity": "antigen_specific", "ex_vivo_cytolysis": "antigen_specific",
            "polyclonal_stimulation": "polyclonal", "bulk_cytokine": "bulk",
        }.get(requirement["role"], "not_applicable")
        if stimulation != expected_stimulation:
            raise ValueError(f"{name}.stimulation_specificity does not match its requirement role")
        artifact_kind = observation["technical_artifact_kind"]
        if artifact_kind not in ARTIFACT_KINDS:
            raise ValueError(f"{name}.technical_artifact_kind is unsupported")
        artifact_count = _integer(observation["technical_artifact_count"], f"{name}.technical_artifact_count")
        if (artifact_kind == "none") != (artifact_count == 0):
            raise ValueError(f"{name} technical artifact kind/count are inconsistent")
        record = {
            "observation_id": observation["observation_id"], "domain": domain,
            "requirement_id": observation["requirement_id"], "assay_id": observation["assay_id"],
            "unit_id": observation["unit_id"], "arm_id": observation["arm_id"],
            "collection_mode": observation["collection_mode"], "scheduled_time": scheduled, "actual_time": actual,
            "status": observation["status"], "status_reason": _nullable_text(observation["status_reason"], f"{name}.status_reason"),
            "detection_status": detection, "provenance": _provenance(observation["provenance"], f"{name}.provenance"),
            **_direct_flags(observation, name), "native_value": native_value,
            "native_unit": _text(observation["native_unit"], f"{name}.native_unit", maximum=100),
            "lod": lod, "loq": loq, "isotype": _nullable_text(observation["isotype"], f"{name}.isotype"),
            "matrix_id": _nullable_text(observation["matrix_id"], f"{name}.matrix_id"),
            "cell_type": _nullable_text(observation["cell_type"], f"{name}.cell_type"),
            "stimulation_specificity": stimulation, "within_organism_linkage_id": linkage,
            "source_context": source_context, "technical_artifact_kind": artifact_kind,
            "technical_artifact_count": artifact_count,
            "description": _text(observation["description"], f"{name}.description", maximum=4000),
        }
        if record["native_unit"] != requirement["native_unit"]:
            raise ValueError(f"{name}.native_unit must exactly match its requirement; conversion is not performed")
        if record["isotype"] != requirement["isotype"] or record["matrix_id"] != requirement["matrix_id"] or record["cell_type"] != requirement["cell_type"]:
            raise ValueError(f"{name} isotype/matrix/cell type must exactly match its requirement")
        per_unit[observation["unit_id"]] = per_unit.get(observation["unit_id"], 0) + 1
        if per_unit[observation["unit_id"]] > MAX_OBSERVATIONS_PER_UNIT:
            raise ValueError(f"observations for independent unit {observation['unit_id']} exceed {MAX_OBSERVATIONS_PER_UNIT}")
        records.append(record)
    records.sort(key=lambda item: item["observation_id"])
    return records


def _expected_assay(requirement: Mapping[str, Any]) -> tuple[str, bool]:
    role = requirement["role"]
    mode = requirement["collection_mode"]
    if role in D1_CLINICAL_ROLES or role in ("graft_rejection_clinical", "rechallenge_outcome"):
        return "clinical_observation", False
    if role in D1_NATIVE_ROLES:
        return "molecular_immune_assay", True
    if role == "binding_antibody":
        return "binding_antibody_assay", True
    if role == "neutralizing_antibody":
        return "neutralizing_antibody_assay", True
    if role in (D3_DIRECT_ROLE, "alloreactivity"):
        return "antigen_specific_cellular_assay", True
    if role == "graft_rejection_functional":
        return "graft_function_assay", False
    if role in D3_PROXY_ROLES:
        return "ex_vivo_proxy_assay", True
    if role in ("circulating_counts", "cytopenia", "immune_cell_depletion"):
        return "hematology_assay", True
    if role == "blood_smear":
        return "morphology_assay", False
    if role in D4_TISSUE_ROLES:
        return "tissue_cellularity_assay", True
    if role in D5_ROLES:
        return ("histopathology_assay", False) if mode == "terminal" else ("clinical_observation", False)
    raise ValueError(f"no native assay family for requirement {requirement['requirement_id']}")


def _required_qc_components(assay: Mapping[str, Any], requirement: Mapping[str, Any]) -> tuple[str, ...]:
    components = {"specificity", "sensitivity", "positive_controls", "negative_controls"}
    if assay["quantitative"]:
        components.update(("cutpoint", "lod", "precision", "matrix", "stability"))
    if requirement["role"] in (D3_DIRECT_ROLE, "alloreactivity") or requirement["role"] in D3_PROXY_ROLES:
        components.update(("stimulation_background", "viability"))
    return tuple(sorted(components))


def _qc_issues(
    assay: Mapping[str, Any], requirement: Mapping[str, Any],
    qc_by_identity: Mapping[tuple[str, str | None, str | None, str | None], list[Mapping[str, Any]]],
) -> list[tuple[str, str]]:
    issues = []
    identity = (assay["assay_id"], requirement["antigen_id"], requirement["matrix_id"], requirement["cell_type"])
    records = {item["component"]: item for item in qc_by_identity.get(identity, [])}
    scope = f"assay {assay['assay_id']} / antigen {requirement['antigen_id']} / matrix {requirement['matrix_id']} / cell {requirement['cell_type']}"
    for component in _required_qc_components(assay, requirement):
        record = records.get(component)
        if record is None:
            issues.append(("missing_assay_qc", f"{scope} lacks required {component} QC."))
            continue
        if record["status"] != "passed":
            issues.append(("qc_not_passed", f"{scope} has {record['status']} {component} QC."))
        if record["provenance"]["record_kind"] != "measured" or not record["direct_empirical"] or not record["direct_measurement"]:
            issues.append(("nonmeasured_qc", f"{scope} {component} QC is not direct measured-provenance evidence."))
    return issues


def _record_provenance_issues(record: Mapping[str, Any], unit: Mapping[str, Any], assay: Mapping[str, Any], label: str) -> list[tuple[str, str]]:
    issues = []
    for kind, item in (("record", record), ("independent unit", unit), ("assay", assay)):
        if item["provenance"]["record_kind"] != "measured":
            issues.append(("nonmeasured_provenance", f"{label} {kind} provenance is {item['provenance']['record_kind']}, not measured."))
    if not record["direct_empirical"] or not record["direct_measurement"]:
        issues.append(("not_direct_measurement", f"{label} is proxy/inferred rather than direct empirical measurement."))
    if not assay["direct_empirical"] or not assay["direct_measurement"]:
        issues.append(("assay_not_direct", f"{label} assay is not direct empirical measurement."))
    return issues


def _evaluate_observation(
    observation: Mapping[str, Any], registries: Mapping[str, Any],
    qc_by_identity: Mapping[tuple[str, str | None, str | None, str | None], list[Mapping[str, Any]]],
    unit_row: Mapping[str, Any], model_class: str,
) -> tuple[str, list[tuple[str, str]]]:
    label = f"Observation {observation['observation_id']}"
    requirement = next(item for item in registries["requirements"] if item["requirement_id"] == observation["requirement_id"])
    unit = next(item for item in registries["independent_units"] if item["unit_id"] == observation["unit_id"])
    assay = next(item for item in registries["assays"] if item["assay_id"] == observation["assay_id"])
    role = requirement["role"]
    issues = _record_provenance_issues(observation, unit, assay, label)
    issues.extend(_qc_issues(assay, requirement, qc_by_identity))
    if observation["status"] != "measured":
        issues.append(("observation_not_measured", f"{label} remains {observation['status']}: {observation['status_reason'] or 'no reason declared'}."))
    expected_kind, expected_quantitative = _expected_assay(requirement)
    if assay["kind"] != expected_kind or assay["quantitative"] is not expected_quantitative or not assay["matrix_appropriate"]:
        issues.append(("assay_role_or_matrix_mismatch", f"{label} assay kind/quantitation/matrix is incompatible with its native requirement."))
    if observation["scheduled_time"] != observation["actual_time"]:
        issues.append(("actual_observation_time_mismatch", f"{label} actual observation time differs from the exact prespecified time."))
    if (
        unit_row["dosed"] is not True or unit_row["excluded"] is not False
        or unit_row["withdrawn_or_lost"] is not False or unit_row["unknown_disposition"] is not False
    ):
        issues.append(("unit_not_evaluable_completer", f"{label} unit is not a dosed, nonexcluded, nonwithdrawn, known-disposition evaluable unit."))
    detection = observation["detection_status"]
    value = observation["native_value"]
    if detection == "observed_zero" and (observation["lod"] is not None or observation["loq"] is not None):
        issues.append(("observed_zero_with_detection_bound", f"{label} cannot combine observed zero with LOD/LOQ bounds."))
    if detection == "positive" and isinstance(value, Decimal):
        if observation["lod"] is not None and value < observation["lod"]:
            issues.append(("positive_below_lod", f"{label} positive value is below its exact LOD."))
        if observation["loq"] is not None and value < observation["loq"]:
            issues.append(("positive_below_loq", f"{label} positive value is below its exact LOQ."))
    if role in D3_PROXY_ROLES:
        issues.append(("proxy_cannot_establish_in_vivo_rejection", f"{label} is {role}; it cannot establish antigen-specific in-vivo graft rejection."))
    if requirement["domain"] == D2:
        if requirement["antigen_id"] is None or requirement["matrix_id"] is None or requirement["isotype"] is None or requirement["assay_cutpoint"] is None:
            issues.append(("humoral_identity_or_cutpoint_missing", f"{label} lacks antigen, matrix, isotype, or native assay cutpoint identity."))
    if requirement["domain"] == D3:
        if role in (D3_DIRECT_ROLE, "alloreactivity") and (requirement["antigen_id"] is None or requirement["cell_type"] is None):
            issues.append(("cellular_antigen_or_cell_type_missing", f"{label} lacks direct antigen or cell-type identity."))
        if role in ("graft_rejection_clinical", "graft_rejection_functional") and observation["source_context"] != "clinical":
            issues.append(("ex_vivo_not_in_vivo_rejection", f"{label} cannot establish in-vivo graft rejection outside clinical/functional observation."))
    if role in D4_TISSUE_ROLES:
        if model_class == "human":
            if requirement["collection_mode"] != "clinical":
                issues.append(("human_clinical_tissue_context_required", f"{label} human tissue must be clinically obtained in clinical mode, not a research necropsy/terminal cohort."))
            issues.extend(_review_issues(unit_row, "clinical_surveillance", "measured", label))
            issues.extend(_review_issues(unit_row, "pathology_review", "measured", label))
            if not unit_row["pathology_review"]["site_specific"]:
                issues.append(("human_tissue_not_site_specific", f"{label} clinically obtained human D4 tissue is not site-specific."))
        else:
            if unit_row["terminal_prescheduled"] is not True and unit_row["early_death"] is not True:
                issues.append(("unscheduled_terminal_cohort", f"{label} tissue assessment is not in a prescheduled terminal cohort or retained early-death record."))
            if unit_row["necropsied"] is not True:
                issues.append(("terminal_necropsy_missing", f"{label} lacks terminal necropsy coverage, including a D6 terminal mirror."))
    if role in D5_ROLES and requirement["collection_mode"] == "terminal":
        if model_class == "animal" and (
            unit_row["terminal_prescheduled"] is not True and unit_row["early_death"] is not True
            or unit_row["necropsied"] is not True
        ):
            issues.append(("animal_terminal_pathology_coverage", f"{label} lacks prescheduled independent necropsy or retained early-death pathology coverage, including a D6 mirror."))
    if not issues:
        if detection in ("below_lod", "below_loq"):
            return "measured_bound_declared", []
        if detection == "negative" or detection == "observed_zero":
            return "measured_negative_declared", []
        return "measured_declared", []
    kind = observation["provenance"]["record_kind"]
    if kind == "synthetic":
        return "synthetic_declared", issues
    if kind in ("derived", "model"):
        return "inferred_only", issues
    return "insufficient", issues


def _evaluate_administration(
    record: Mapping[str, Any], registries: Mapping[str, Any], unit_row: Mapping[str, Any],
) -> tuple[str, list[tuple[str, str]]]:
    label = f"Administration {record['administration_id']}"
    unit = next(item for item in registries["independent_units"] if item["unit_id"] == record["unit_id"])
    # Administration identity/timing is direct evidence; assay QC remains bound to each observation.
    assay = {
        "provenance": record["provenance"], "direct_empirical": record["direct_empirical"],
        "direct_measurement": record["direct_measurement"],
    }
    issues = _record_provenance_issues(record, unit, assay, label)
    if record["status"] != "measured":
        issues.append(("administration_not_measured", f"{label} status is {record['status']}."))
    if record["scheduled_time"] != record["actual_time"]:
        issues.append(("actual_administration_time_mismatch", f"{label} actual administration time differs from its exact prescribed time."))
    if unit_row["dosed"] is not True or unit_row["unknown_disposition"] is not False:
        issues.append(("administration_unit_disposition", f"{label} unit is not a known-disposition dosed unit."))
    if not issues:
        return "measured_declared", []
    kind = record["provenance"]["record_kind"]
    if kind == "synthetic":
        return "synthetic_declared", issues
    if kind in ("derived", "model"):
        return "inferred_only", issues
    return "insufficient", issues


def _selected_groups(entry: Mapping[str, Any], registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    arms = {item["arm_id"]: item for item in registries["arms"]}
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    groups = []
    for arm_id in entry["treated_arm_ids"] + entry["comparator_arm_ids"]:
        by_stratum: dict[str, list[str]] = {}
        for unit_id in arms[arm_id]["unit_ids"]:
            by_stratum.setdefault(units[unit_id]["stratum_id"], []).append(unit_id)
        for stratum_id, unit_ids in by_stratum.items():
            groups.append({"arm_id": arm_id, "stratum_id": stratum_id, "unit_ids": sorted(unit_ids)})
    return sorted(groups, key=lambda item: (item["arm_id"], item["stratum_id"]))


def _unit_row_map(entry: Mapping[str, Any]) -> dict[tuple[str, str], Mapping[str, Any]]:
    return {(row["unit_id"], row["arm_id"]): row for row in entry["units"]}


def _group_label(group: Mapping[str, Any]) -> str:
    return f"arm {group['arm_id']} / stratum {group['stratum_id']}"


def _design_issues(document: Mapping[str, Any], entry: Mapping[str, Any], groups: Sequence[Mapping[str, Any]], label: str, issues: _Issues) -> None:
    registries_arms = {item["arm_id"]: item for item in document["arms"]}
    if not entry["treated_arm_ids"] or not entry["comparator_arm_ids"]:
        issues.add("missing_selected_arms", f"{label} must select treated and required matched comparator arms.")
        return
    if entry["design"]["mode"] == "parallel_independent":
        allocated = set()
        for group in groups:
            overlap = allocated.intersection(group["unit_ids"])
            if overlap:
                issues.add("parallel_allocation_not_disjoint", f"{label} parallel arms share independent units: {sorted(overlap)}.")
            allocated.update(group["unit_ids"])
    treated_strata = sorted({group["stratum_id"] for group in groups if group["arm_id"] in entry["treated_arm_ids"]})
    comparator_strata = sorted({group["stratum_id"] for group in groups if group["arm_id"] in entry["comparator_arm_ids"]})
    if treated_strata != comparator_strata:
        issues.add("unmatched_arm_strata", f"{label} treated and comparator arms do not match species/sex/strain/age/disease/baseline/graft strata.")
    if entry["design"]["mode"] == "paired_within_unit":
        treated_allocations = [unit_id for group in groups if group["arm_id"] in entry["treated_arm_ids"] for unit_id in group["unit_ids"]]
        comparator_allocations = [unit_id for group in groups if group["arm_id"] in entry["comparator_arm_ids"] for unit_id in group["unit_ids"]]
        if sorted(treated_allocations) != sorted(comparator_allocations) or len(set(treated_allocations)) != len(treated_allocations) or len(set(comparator_allocations)) != len(comparator_allocations):
            issues.add("paired_allocation_mismatch", f"{label} paired design requires exactly one identical within-unit treated/comparator allocation.")
    declared_treated = {arm_id for arm_id, arm in registries_arms.items() if arm["role"] == "treated"}
    if set(entry["treated_arm_ids"]) != declared_treated:
        issues.add("unselected_treated_arm", f"{label} must include every declared treated arm.")
    declared_negative = {
        arm_id for arm_id, arm in registries_arms.items()
        if arm["role"] == "comparator" and arm["control_kind"] in NEGATIVE_CONTROL_KINDS
    }
    if not declared_negative.issubset(set(entry["comparator_arm_ids"])):
        issues.add("unselected_negative_control", f"{label} omits a declared negative/control arm; positive hazard arms are supplemental only.")
    selected_kinds = {
        registries_arms[arm_id]["control_kind"] for arm_id in entry["comparator_arm_ids"]
    }
    required_kinds = set(document["research_scope"]["required_control_kinds"])
    for treated_group in groups:
        if treated_group["arm_id"] not in entry["treated_arm_ids"]:
            continue
        matched_kinds = {
            registries_arms[group["arm_id"]]["control_kind"]
            for group in groups
            if group["arm_id"] in entry["comparator_arm_ids"] and group["stratum_id"] == treated_group["stratum_id"]
        }
        missing_kinds = required_kinds - matched_kinds
        if missing_kinds or not matched_kinds.intersection({"untreated", "mock", "vehicle", "route"}):
            issues.add(
                "matched_control_stratum_missing",
                f"{label} treated arm {treated_group['arm_id']} / stratum {treated_group['stratum_id']} lacks within-stratum comparator kinds {sorted(missing_kinds)} and/or a matched untreated/mock/vehicle/route control; controls cannot be pooled across strata.",
            )
    if not required_kinds.issubset(selected_kinds):
        issues.add("missing_required_control_kind", f"{label} lacks a required matched untreated/mock/vehicle/route/editor-null/vector-only/unmodified-graft control.")
    if not selected_kinds.intersection({"untreated", "mock", "vehicle", "route"}):
        issues.add("missing_matched_negative_control", f"{label} lacks a matched untreated/mock/vehicle/route negative control; positive hazard cannot replace it.")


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


def _base_issues(entry: Mapping[str, Any], label: str, root_kind: str, issues: _Issues) -> None:
    kind = root_kind if root_kind != "measured" else entry["provenance"]["record_kind"]
    if kind != "measured":
        issues.add("nonmeasured_domain_provenance", f"{label} has {kind} root/domain provenance, not measured provenance.")
    if entry["status"] == "not_assessed":
        issues.add("not_assessed", f"{label} is not_assessed; missing evidence remains unknown.")
    elif entry["status"] == "insufficient":
        issues.add("declared_insufficient", f"{label} is declared insufficient; attempted weak evidence is not complete.")
    if not entry["requirements_prespecified"]:
        issues.add("not_prespecified", f"{label} requirements/schedules are not prespecified.")


def _review_issues(row: Mapping[str, Any], field: str, expected_status: str, label: str, *, independent: bool = False, blinded: bool = False) -> list[tuple[str, str]]:
    record = row[field]
    issues = []
    if record["status"] != expected_status:
        issues.append((f"{field}_not_complete", f"{label} {field} is {record['status']}, not {expected_status}."))
    if record["provenance"]["record_kind"] != "measured" or not record["direct_empirical"] or not record["direct_measurement"]:
        issues.append(("nonmeasured_adjudication_or_surveillance", f"{label} {field} is not direct measured-provenance review evidence."))
    if independent and not record["independent"]:
        issues.append(("specialty_not_independent", f"{label} specialty adjudication is not independent."))
    if blinded and (not record["blinded"] or not record["site_specific"]):
        issues.append(("pathology_not_blinded_site_specific", f"{label} pathology is not blinded and site-specific."))
    return issues


def _disposition_issues(document: Mapping[str, Any], domain: str, entry: Mapping[str, Any], issues: _Issues) -> None:
    model_class = document["model_class"]
    unit_cohorts = {item["unit_id"]: item["cohort_id"] for item in document["independent_units"]}
    domain_requirements = [item for item in document["requirements"] if item["domain"] == domain]
    terminal_required = any(item["collection_mode"] == "terminal" for item in domain_requirements)
    d5_review_required = domain == D5 or (
        domain == D6 and any(item["role"] in D5_ROLES and item["collection_mode"] == "terminal" for item in domain_requirements)
    )
    human_d4_review = model_class == "human" and any(item["role"] in D4_TISSUE_ROLES for item in domain_requirements)
    cessation = entry.get("cessation_time")
    late_units = {
        item["unit_id"] for item in document["observations"]
        if item["domain"] == D6 and cessation is not None and item["scheduled_time"] > cessation
    }
    for row in entry["units"]:
        label = f"{domain} unit {row['unit_id']} / arm {row['arm_id']}"
        nullable = (row["dosed"], row["early_death"], row["withdrawn_or_lost"], row["excluded"], row["unknown_disposition"])
        if any(value is None for value in nullable) or row["unknown_disposition"] is not False:
            issues.add("unknown_disposition", f"{label} has unknown/null disposition; null is not a negative outcome.")
        if row["early_death"] is True and row["withdrawn_or_lost"] is True:
            issues.add("mutually_exclusive_terminal_dispositions", f"{label} is simultaneously early-death and withdrawn/lost; dispositions must be coherent and mutually exclusive.")
        if row["unit_id"] in late_units and (row["early_death"] is True or row["withdrawn_or_lost"] is True):
            issues.add("disposition_completer_contradiction", f"{label} has early-death/withdrawal disposition but complete post-cessation observations; it cannot be a final/post-cessation completer.")
        if row["dosed"] is not True:
            issues.add("allocated_unit_not_dosed", f"{label} is allocated but not confirmed dosed with equivalent schedule accounting.")
        if any(row[field] is True for field in ("early_death", "withdrawn_or_lost", "excluded")) and row["reason"] is None:
            issues.add("disposition_reason_missing", f"{label} lacks an explicit early-death/withdrawal/loss/exclusion reason.")
        if model_class == "animal" and terminal_required:
            if row["terminal_time"] is None or row["terminal_cohort_id"] is None:
                issues.add("terminal_identity_missing", f"{label} lacks exact terminal cohort/time identity.")
            if domain in (D4, D5, D6) and row["terminal_time"] is not None and row["terminal_cohort_id"] != unit_cohorts[row["unit_id"]]:
                issues.add("terminal_cohort_identity_mismatch", f"{label} ledger terminal cohort {row['terminal_cohort_id']} contradicts independent-unit registry cohort {unit_cohorts[row['unit_id']]}; registry cohort identity is authoritative for D4/D5/D6 accounting.")
            if row["early_death"] is True:
                if row["terminal_prescheduled"] is not False:
                    issues.add("incoherent_terminal_disposition", f"{label} early-death necropsy cannot also be marked as its prescheduled terminal assessment.")
            elif row["terminal_prescheduled"] is not True:
                issues.add("unscheduled_terminal_cohort", f"{label} terminal tissue branch is not prescheduled.")
        if d5_review_required:
            if model_class == "animal":
                if row["excluded"] is not True and row["necropsied"] is not True:
                    issues.add("animal_itt_necropsy_coverage", f"{label} is a nonexcluded animal without necropsy in D5 or its D6 terminal mirror; minimum two does not permit omission.")
                issues.extend(_review_issues(row, "clinical_surveillance", "measured", label))
                issues.extend(_review_issues(row, "pathology_review", "measured", label, blinded=True))
                issues.extend(_review_issues(row, "cause_adjudication", "adjudicated", label))
            else:
                issues.extend(_review_issues(row, "clinical_surveillance", "measured", label))
                issues.extend(_review_issues(row, "cause_adjudication", "adjudicated", label))
                issues.extend(_review_issues(row, "specialty_adjudication", "adjudicated", label, independent=True))
                if terminal_required:
                    issues.extend(_review_issues(row, "pathology_review", "measured", label))
                    if not row["pathology_review"]["site_specific"]:
                        issues.add("human_tissue_not_site_specific", f"{label} clinically obtained tissue is not site-specific.")
                elif row["pathology_review"]["status"] not in ("not_applicable", "measured"):
                    issues.add("human_clinical_tissue_status", f"{label} must not fabricate a research biopsy requirement; clinically obtained tissue remains separate.")
        if human_d4_review:
            if (
                not document["research_scope"]["clinical_tissue_applicable"]
                or document["research_scope"]["clinical_tissue_justification"] is None
            ):
                issues.add("human_clinical_tissue_context_required", f"{label} human D4 tissue lacks explicit clinical applicability and dedicated clinical justification.")
            issues.extend(_review_issues(row, "clinical_surveillance", "measured", label))
            issues.extend(_review_issues(row, "pathology_review", "measured", label))
            if not row["pathology_review"]["site_specific"]:
                issues.add("human_tissue_not_site_specific", f"{label} clinically obtained human D4 tissue is not site-specific.")


def _scope_signature(requirement: Mapping[str, Any]) -> tuple[Any, ...]:
    return (
        requirement["role"], requirement["antigen_id"], requirement["matrix_id"], requirement["cell_type"],
        requirement["organ_id"], requirement["outcome_kind"], requirement["isotype"], requirement["assay_cutpoint"],
        requirement["native_unit"], requirement["collection_mode"],
    )


def _native_scope_issues(
    document: Mapping[str, Any], domain: str, required: Sequence[Mapping[str, Any]], issues: _Issues,
) -> None:
    intervention = document["intervention"]
    graft = intervention["delivery_kind"] == "cell_or_tissue"
    antigen_roles = {item["role"] for item in document["antigens"]}
    comparator_kinds = {item["control_kind"] for item in document["arms"] if item["role"] == "comparator"}
    declared_controls = set(document["research_scope"]["required_control_kinds"])
    for flag, antigen_role, control_kind in (
        (intervention["editor_used"], "editor", "editor_null"),
        (intervention["vector_used"], "vector", "vector_only"),
        (intervention["payload_used"], "payload", None),
        (graft, "graft", "unmodified_graft"),
    ):
        if flag and antigen_role not in antigen_roles:
            issues.add("missing_applicable_antigen_scope", f"{domain} {intervention['delivery_kind']} applicability requires a declared {antigen_role} antigen.")
        if not flag and antigen_role in antigen_roles:
            issues.add("inapplicable_antigen_scope", f"{domain} retains {antigen_role} antigen scope despite inapplicable intervention declarations.")
        if control_kind is not None:
            if flag and (control_kind not in declared_controls or control_kind not in comparator_kinds):
                issues.add("missing_applicable_control_scope", f"{domain} applicability requires declared and selected {control_kind} comparator scope.")
            if not flag and (control_kind in declared_controls or control_kind in comparator_kinds):
                issues.add("inapplicable_control_scope", f"{domain} retains {control_kind} controls despite inapplicable intervention declarations.")
    if not graft and any(item["role"] in D3_GRAFT_ROLES | {"graft_pathology"} for item in required):
        issues.add("inapplicable_graft_requirement", f"{domain} non-graft delivery retains graft-only alloreactivity/rejection/function/pathology requirements.")

    matrix_map = {item["matrix_id"]: item for item in document["matrices"]}
    systemic_organs = {item["organ_id"] for item in document["matrices"] if item["kind"] == "systemic"}
    tissue_matrix_kinds = {
        "marrow_cellularity": "marrow", "spleen_cellularity": "spleen",
        "thymus_cellularity": "thymus", "draining_node_cellularity": "draining-node",
    }
    for item in required:
        label = f"{domain} requirement {item['requirement_id']}"
        role = item["role"]
        matrix = matrix_map.get(item["matrix_id"])
        if matrix is None:
            issues.add("missing_native_matrix", f"{label} lacks a declared native matrix.")
            continue
        kind = matrix["kind"]
        if role in tissue_matrix_kinds:
            if kind != tissue_matrix_kinds[role] or matrix["organ_id"] != item["organ_id"] or item["organ_id"] is None:
                issues.add("role_inappropriate_matrix_or_organ", f"{label} requires exact {tissue_matrix_kinds[role]} tissue matrix and matching organ, not {kind}.")
        elif role in D5_ROLES:
            if item["organ_id"] is None:
                issues.add("missing_organ_identity", f"{label} immune-pathology scope lacks an explicit organ identity.")
            if item["collection_mode"] == "terminal":
                if kind in {"clinical", "serum", "plasma", "blood", "cells"} or matrix["organ_id"] != item["organ_id"]:
                    issues.add("role_inappropriate_matrix_or_organ", f"{label} terminal pathology matrix {kind} does not match its declared organ.")
            elif kind != "clinical":
                issues.add("role_inappropriate_matrix", f"{label} clinical immune surveillance requires a clinical matrix, not {kind}.")
            if role != "hypersensitivity" and item["organ_id"] in systemic_organs:
                issues.add("role_inappropriate_organ", f"{label} improperly relabels organ-specific {role} pathology as systemic.")
            if role == "target_organ_immune_injury" and item["organ_id"] != document["target_site"]["organ_id"]:
                issues.add("target_organ_scope_mismatch", f"{label} does not preserve the declared target organ.")
            if role == "graft_pathology" and item["organ_id"] != intervention["graft_organ_id"]:
                issues.add("graft_organ_scope_mismatch", f"{label} does not preserve the declared graft organ.")
        elif role in D1_CLINICAL_ROLES or role in ("graft_rejection_clinical", "graft_rejection_functional", "rechallenge_outcome"):
            if kind != "clinical":
                issues.add("role_inappropriate_matrix", f"{label} clinical/functional native observation requires a clinical matrix, not {kind}.")
            if role in ("graft_rejection_clinical", "graft_rejection_functional") and item["organ_id"] != intervention["graft_organ_id"]:
                issues.add("graft_organ_scope_mismatch", f"{label} does not preserve the declared graft organ.")
        elif role in D1_NATIVE_ROLES:
            if kind not in {"serum", "plasma", "blood"}:
                issues.add("role_inappropriate_matrix", f"{label} systemic innate/cytokine/complement measurement has incompatible matrix {kind}.")
        elif role in D2_ROLES:
            if kind not in {"serum", "plasma"}:
                issues.add("role_inappropriate_matrix", f"{label} humoral immunogenicity requires serum/plasma native matrix, not {kind}.")
        elif role in (D3_DIRECT_ROLE, "alloreactivity") or role in D3_PROXY_ROLES:
            if kind not in {"cells", "blood", "marrow", "spleen", "thymus", "draining-node", "graft", "target"}:
                issues.add("role_inappropriate_matrix", f"{label} cellular immunity requires a native cell-containing matrix, not {kind}.")
        elif role in D4_CIRCULATING_ROLES and kind != "blood":
            issues.add("role_inappropriate_matrix", f"{label} circulating hematology/smear scope requires blood, not {kind}.")

    role_by_matrix_kind = {
        "systemic": "hypersensitivity", "target": "target_organ_immune_injury",
        "kidney": "immune_complex_disease", "vasculature": "vasculitis",
        "eye": "ocular_skin_immune_injury", "skin": "ocular_skin_immune_injury",
        "graft": "graft_pathology",
    }
    declared_role_organs = {
        (matrix["organ_id"], role_by_matrix_kind[matrix["kind"]])
        for matrix in document["matrices"]
        if matrix["organ_id"] is not None and matrix["kind"] in role_by_matrix_kind
        and (matrix["kind"] != "graft" or graft)
    }
    # Target autoimmune coverage is independent of the target-injury requirement.
    if any(matrix["kind"] == "target" and matrix["organ_id"] == document["target_site"]["organ_id"] for matrix in document["matrices"]):
        declared_role_organs.add((document["target_site"]["organ_id"], "autoimmunity"))
    d4_declared_organs = {
        item["organ_id"] for item in document["requirements"]
        if item["domain"] == D4 and item["role"] in D4_TISSUE_ROLES and item["organ_id"] is not None
    }
    expected_organs = {organ for organ, _ in declared_role_organs} | d4_declared_organs | {document["target_site"]["organ_id"]}
    if graft:
        expected_organs.add(intervention["graft_organ_id"])
    if set(document["research_scope"]["required_organ_ids"]) != expected_organs:
        issues.add("organ_scope_mismatch", f"{domain} required organ scope must exactly match the independent matrix/site inventory plus applicable D4 immune-organ and graft scope, not a relabelled requirement subset.")
    for organ, role in sorted(declared_role_organs):
        for covered_domain in (D5, D6):
            if not any(
                item["domain"] == covered_domain and item["role"] == role and item["organ_id"] == organ
                for item in document["requirements"]
            ):
                issues.add("declared_role_organ_coverage_missing", f"{domain} lacks {covered_domain} coverage for independently declared role {role} / organ {organ}; primary and D6 organ inventories cannot be collapsed or pooled.")
    if not any(
        item["role"] == "target_organ_immune_injury" and item["organ_id"] == document["target_site"]["organ_id"]
        for item in document["requirements"] if item["domain"] == D5
    ):
        issues.add("target_organ_scope_missing", f"{domain} lacks native target-organ immune-pathology coverage.")


def _domain_requirement_issues(
    document: Mapping[str, Any], domain: str, entry: Mapping[str, Any], required: Sequence[Mapping[str, Any]], issues: _Issues,
) -> None:
    label = domain
    _native_scope_issues(document, domain, required, issues)
    registries_requirements = document["requirements"]
    declared = [item for item in registries_requirements if item["domain"] == domain]
    if {item["requirement_id"] for item in required} != {item["requirement_id"] for item in declared}:
        issues.add("unselected_declared_requirement", f"{label} must select every declared native requirement; no antigen/matrix/organ/time scope may be deselected.")
    if not required:
        issues.add("missing_required_requirements", f"{label} declares no native requirements.")
    for item in required:
        if not item["prespecified"]:
            issues.add("not_prespecified", f"{label} requirement {item['requirement_id']} is not prespecified.")
        if not item["schedule"]:
            issues.add("empty_requirement_schedule", f"{label} requirement {item['requirement_id']} has an empty schedule.")
    primary_times = set(document["regimen"]["administration_times"])
    if domain in (D1, D2, D3, D4):
        for item in required:
            if domain == D4 and item["role"] in D4_TISSUE_ROLES and document["model_class"] == "human":
                if (
                    item["collection_mode"] != "clinical"
                    or not document["research_scope"]["clinical_tissue_applicable"]
                    or document["research_scope"]["clinical_tissue_justification"] is None
                ):
                    issues.add("human_clinical_tissue_context_required", f"{label} human D4 tissue {item['requirement_id']} requires clinically obtained clinical-mode tissue with explicit justification, never an assumed research necropsy.")
            if item["collection_mode"] == "terminal":
                continue
            schedule = set(item["schedule"])
            if Decimal(0) not in schedule:
                issues.add("baseline_preexposure_required", f"{label} requirement {item['requirement_id']} lacks exact pre-exposure baseline measurement.")
            if not primary_times.issubset(schedule):
                issues.add("administration_specific_schedule", f"{label} requirement {item['requirement_id']} does not include every primary administration time.")
            if len(schedule) < len(primary_times) + 1:
                issues.add("serial_measurements_required", f"{label} requirement {item['requirement_id']} lacks repeatable native baseline/administration measurements.")
    if domain == D1:
        roles = {item["role"] for item in required}
        if not D1_CLINICAL_ROLES.issubset(roles):
            issues.add("clinical_reactogenicity_subgate_missing", f"{label} cytokine/complement/innate measurements cannot replace local/systemic clinical and physiological observations.")
        if not D1_NATIVE_ROLES.issubset(roles):
            issues.add("native_molecular_reactogenicity_subgate_missing", f"{label} clinical scores cannot replace cytokine, complement, and innate native measurements.")
    elif domain == D2:
        for antigen in document["antigens"]:
            for role in sorted(D2_ROLES):
                matches = [item for item in required if item["antigen_id"] == antigen["antigen_id"] and item["role"] == role]
                if not matches:
                    issues.add("antigen_humoral_subgate_missing", f"{label} lacks {role} for declared antigen {antigen['antigen_id']}; binding/neutralization and antigens are not interchangeable.")
                for item in matches:
                    if item["collection_mode"] != "longitudinal" or item["matrix_id"] is None or item["isotype"] is None or item["assay_cutpoint"] is None:
                        issues.add("humoral_native_identity_missing", f"{label} requirement {item['requirement_id']} lacks serial matrix/isotype/cutpoint identity.")
    elif domain == D3:
        for antigen in document["antigens"]:
            if not any(item["role"] == D3_DIRECT_ROLE and item["antigen_id"] == antigen["antigen_id"] and item["cell_type"] is not None for item in required):
                issues.add("antigen_cellular_subgate_missing", f"{label} lacks direct cellular response with explicit cell type for antigen {antigen['antigen_id']}.")
        if document["intervention"]["delivery_kind"] == "cell_or_tissue":
            for role in sorted(D3_GRAFT_ROLES):
                if not any(item["role"] == role for item in required):
                    issues.add("graft_subgate_missing", f"{label} lacks required {role}; ex-vivo cytolysis or polyclonal stimulation cannot replace it.")
    elif domain == D4:
        roles = {item["role"] for item in required}
        if not D4_CIRCULATING_ROLES.issubset(roles):
            issues.add("circulating_hematology_subgate_missing", f"{label} lacks distinct circulating counts, smears, cytopenia, or depletion measurements.")
        if document["model_class"] == "animal":
            for role in sorted(D4_TISSUE_ROLES):
                if not any(item["role"] == role and item["collection_mode"] == "terminal" for item in required):
                    issues.add("animal_lymphoid_tissue_subgate_missing", f"{label} lacks prescheduled independent terminal {role} assessment.")
    elif domain == D5:
        needed_roles = set(D5_CORE_ROLES)
        if document["intervention"]["delivery_kind"] == "cell_or_tissue":
            needed_roles.add("graft_pathology")
        for role in sorted(needed_roles):
            if not any(item["role"] == role and item["collection_mode"] == "clinical" for item in required):
                issues.add("clinical_immune_surveillance_subgate_missing", f"{label} lacks structured clinical surveillance for {role}.")
            if document["model_class"] == "animal" and not any(item["role"] == role and item["collection_mode"] == "terminal" for item in required):
                issues.add("animal_immune_pathology_subgate_missing", f"{label} lacks blinded site-specific terminal pathology for {role}.")
        for item in required:
            if item["collection_mode"] == "clinical":
                schedule = set(item["schedule"])
                if Decimal(0) not in schedule or not primary_times.issubset(schedule):
                    issues.add("baseline_and_administration_pathology_surveillance", f"{label} clinical requirement {item['requirement_id']} lacks baseline/administration-specific surveillance.")
    elif domain == D6:
        primary = [item for item in registries_requirements if item["domain"] in PRIMARY_DOMAINS]
        mirrors = [item for item in required if item["role"] != "rechallenge_outcome"]
        by_source: dict[str, list[Mapping[str, Any]]] = {}
        for item in mirrors:
            by_source.setdefault(item["mirrors_requirement_id"], []).append(item)
        primary_by_id = {item["requirement_id"]: item for item in primary}
        for source in primary:
            found = by_source.get(source["requirement_id"], [])
            if len(found) != 1:
                issues.add("late_scope_mirror_missing_or_duplicate", f"{label} requires exactly one late mirror for {source['requirement_id']}, found {len(found)}.")
                continue
            mirror = found[0]
            if _scope_signature(mirror) != _scope_signature(source):
                issues.add("late_scope_mirror_mismatch", f"{label} mirror {mirror['requirement_id']} does not preserve antigen/endpoint/outcome/organ/assay/native scope of {source['requirement_id']}.")
        for item in mirrors:
            if item["mirrors_requirement_id"] not in primary_by_id:
                issues.add("late_mirror_invalid_source", f"{label} mirror {item['requirement_id']} references a nonprimary or undeclared source.")
        rechallenge = [item for item in required if item["role"] == "rechallenge_outcome"]
        applicable = document["regimen"]["rechallenge_applicable"]
        if applicable and not rechallenge:
            issues.add("rechallenge_outcome_subgate_missing", f"{label} declares rechallenge applicable but has no native rechallenge outcome requirement.")
        if not applicable and rechallenge:
            issues.add("rechallenge_applicability_contradiction", f"{label} declares single-exposure rechallenge-not-applicable but retains rechallenge requirements.")
        for item in rechallenge:
            if item["collection_mode"] != "clinical":
                issues.add("rechallenge_must_be_clinical_outcome", f"{label} rechallenge requirement {item['requirement_id']} must retain clinical outcome observations.")


def _administration_issues(
    document: Mapping[str, Any], domain: str, entry: Mapping[str, Any],
    eligibility: Mapping[str, tuple[str, list[tuple[str, str]]]], issues: _Issues,
) -> None:
    if domain not in (D1, D6):
        return
    records = document["administration_records"]
    by_key: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    for record in records:
        by_key.setdefault((record["arm_id"], record["unit_id"], record["administration_kind"], record["scheduled_time"]), []).append(record)
    primary_times = set(document["regimen"]["administration_times"])
    rechallenge_time = document["regimen"]["rechallenge_time"]
    rechallenge_applicable = document["regimen"]["rechallenge_applicable"]
    for record in records:
        if record["administration_kind"] == "primary" and record["scheduled_time"] not in primary_times:
            issues.add("unscheduled_administration_record", f"{domain} has unscheduled primary administration {record['administration_id']}.")
        if record["administration_kind"] == "rechallenge" and (not rechallenge_applicable or record["scheduled_time"] != rechallenge_time):
            issues.add("rechallenge_applicability_contradiction", f"{domain} administration {record['administration_id']} contradicts the declared rechallenge design/time.")
    for row in entry["units"]:
        arm_id, unit_id = row["arm_id"], row["unit_id"]
        terminal = row["terminal_time"]
        expected_primary = sorted(time for time in primary_times if terminal is None or time <= terminal)
        if domain == D1:
            for time in expected_primary:
                matches = by_key.get((arm_id, unit_id, "primary", time), [])
                if len(matches) != 1:
                    code = "missing_administration_record" if not matches else "duplicate_or_conflicting_administration"
                    issues.add(code, f"{domain} unit {unit_id} arm {arm_id} has {len(matches)} primary records at exact time {time}.")
                    continue
                _, record_issues = eligibility[matches[0]["administration_id"]]
                issues.extend(record_issues)
            for record in records:
                if record["unit_id"] == unit_id and record["arm_id"] == arm_id and terminal is not None and record["actual_time"] > terminal:
                    issues.add("administration_after_terminal_disposition", f"{domain} administration {record['administration_id']} occurs after unit terminal disposition.")
        else:
            survivors = row["early_death"] is not True and row["withdrawn_or_lost"] is not True and row["excluded"] is not True
            if rechallenge_applicable and survivors:
                matches = by_key.get((arm_id, unit_id, "rechallenge", rechallenge_time), [])
                if len(matches) != 1:
                    code = "missing_rechallenge_record" if not matches else "duplicate_or_conflicting_rechallenge"
                    issues.add(code, f"{domain} surviving unit {unit_id} has {len(matches)} rechallenge records at exact time {rechallenge_time}.")
                    continue
                _, record_issues = eligibility[matches[0]["administration_id"]]
                issues.extend(record_issues)
            if not rechallenge_applicable and any(item["unit_id"] == unit_id and item["administration_kind"] == "rechallenge" for item in records):
                issues.add("rechallenge_applicability_contradiction", f"{domain} single-exposure unit {unit_id} has rechallenge observations/records.")


def _disposition_counts(unit_ids: Sequence[str], rows: Mapping[tuple[str, str], Mapping[str, Any]], arm_id: str) -> dict[str, Any]:
    selected = [(unit_id, rows[(unit_id, arm_id)]) for unit_id in unit_ids]
    categories = {
        "allocated": list(unit_ids),
        "dosed": [unit_id for unit_id, row in selected if row["dosed"] is True],
        "evaluable": [
            unit_id for unit_id, row in selected
            if row["dosed"] is True and row["excluded"] is False
            and row["withdrawn_or_lost"] is False and row["unknown_disposition"] is False
        ],
        "early_deaths": [unit_id for unit_id, row in selected if row["early_death"] is True],
        "withdrawals_or_losses": [unit_id for unit_id, row in selected if row["withdrawn_or_lost"] is True],
        "exclusions": [unit_id for unit_id, row in selected if row["excluded"] is True],
        "necropsied": [unit_id for unit_id, row in selected if row["necropsied"] is True],
        "unknown_dispositions": [
            unit_id for unit_id, row in selected
            if row["unknown_disposition"] is not False or any(row[field] is None for field in ("dosed", "early_death", "withdrawn_or_lost", "excluded"))
        ],
    }
    payload = {}
    for category, ids in categories.items():
        payload[f"{category}_unit_ids"] = sorted(ids)
        payload[f"{category}_n"] = len(ids)
    return payload


def _domain_gate(
    domain: str, root_kind: str, document: Mapping[str, Any], registries: Mapping[str, Any],
    ledger: Mapping[str, Any], observation_eligibility: Mapping[str, tuple[str, list[tuple[str, str]]]],
    administration_eligibility: Mapping[str, tuple[str, list[tuple[str, str]]]], budget: _CombinationBudget,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    key = DOMAIN_LEDGER_KEYS[domain]
    entry = ledger[key]
    issues = _Issues()
    gaps = _Gaps()
    _base_issues(entry, domain, root_kind, issues)
    groups = _selected_groups(entry, registries)
    _design_issues(document, entry, groups, domain, issues)
    _disposition_issues(document, domain, entry, issues)
    _administration_issues(document, domain, entry, administration_eligibility, issues)
    requirements = {item["requirement_id"]: item for item in registries["requirements"]}
    required = [requirements[item] for item in entry["required_requirement_ids"]]
    _domain_requirement_issues(document, domain, entry, required, issues)
    observations_by_key: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    for observation in document["observations"]:
        if observation["domain"] == domain:
            observations_by_key.setdefault(
                (observation["requirement_id"], observation["arm_id"], observation["unit_id"], observation["scheduled_time"]), [],
            ).append(observation)
    rows_by_unit = _unit_row_map(entry)
    cohort_rows = []
    requirement_rows = []
    common_map = []
    completer_occurrences: dict[str, dict[tuple[str, str, Decimal], list[set[str]]]] = {
        "baseline": {}, "final": {}, "post": {},
    }
    required_combinations = 0
    cessation = entry.get("cessation_time")
    final_horizon = entry.get("final_horizon")

    # Precharge candidate scope/work before any per-group schedule probing. Actual terminal
    # scopes are keyed by both exact time and independently allocated cohort identity.
    scope_plan: dict[tuple[str, str, str], list[tuple[Decimal | None, str | None]]] = {}
    unit_cohorts = {item["unit_id"]: item["cohort_id"] for item in registries["independent_units"]}
    for group in groups:
        arm_id, stratum_id = group["arm_id"], group["stratum_id"]
        for mode in ("longitudinal", "clinical", "ex_vivo_proxy", "terminal"):
            mode_requirements = [item for item in required if item["collection_mode"] == mode]
            if not mode_requirements:
                continue
            plan_key = (arm_id, stratum_id, mode)
            if mode != "terminal":
                budget.charge_candidate_scopes(domain, 1)
                scope_plan[plan_key] = [(None, None)]
                continue
            required_times = {time for item in mode_requirements for time in item["schedule"]}
            actual_scopes = {
                (rows_by_unit[(unit_id, arm_id)]["terminal_time"], unit_cohorts[unit_id])
                for unit_id in group["unit_ids"]
                if rows_by_unit[(unit_id, arm_id)]["terminal_time"] is not None
                and (
                    rows_by_unit[(unit_id, arm_id)]["terminal_time"] in required_times
                    or (rows_by_unit[(unit_id, arm_id)]["early_death"] is True and domain in (D4, D5))
                )
            }
            candidate_work = max(len(required_times), len(actual_scopes))
            budget.charge_candidate_scopes(domain, candidate_work)
            actual_times = {time for time, _ in actual_scopes}
            early_replacement = any(
                rows_by_unit[(unit_id, arm_id)]["early_death"] is True
                and rows_by_unit[(unit_id, arm_id)]["terminal_time"] is not None
                for unit_id in group["unit_ids"]
            )
            if required_times - actual_times and not early_replacement:
                issues.add("missing_terminal_cohort_time", f"{domain} {_group_label(group)} lacks a separately allocated terminal cohort for required native times {sorted(required_times - actual_times)}.")
            scope_plan[plan_key] = sorted(actual_scopes, key=lambda item: (item[0], item[1] or ""))

    for group in groups:
        arm_id, stratum_id = group["arm_id"], group["stratum_id"]
        group_common_by_scope: dict[tuple[str, Decimal | None, str | None], set[str]] = {}
        for mode in ("longitudinal", "clinical", "ex_vivo_proxy", "terminal"):
            mode_requirements = [item for item in required if item["collection_mode"] == mode]
            if not mode_requirements:
                continue
            for time_scope, terminal_cohort_scope in scope_plan[(arm_id, stratum_id, mode)]:
                early_only_scope = mode == "terminal" and domain in (D4, D5) and (
                    all(time_scope not in item["schedule"] for item in mode_requirements)
                    and all(
                        rows_by_unit[(unit_id, arm_id)]["early_death"] is True
                        for unit_id in group["unit_ids"]
                        if rows_by_unit[(unit_id, arm_id)]["terminal_time"] == time_scope
                        and unit_cohorts[unit_id] == terminal_cohort_scope
                    )
                )
                minimum_n = 1 if early_only_scope else 2
                eligible_by_requirement: dict[str, set[str]] = {}
                for item in mode_requirements:
                    if mode == "terminal":
                        expected_units = [
                            unit_id for unit_id in group["unit_ids"]
                            if rows_by_unit[(unit_id, arm_id)]["terminal_time"] == time_scope
                            and unit_cohorts[unit_id] == terminal_cohort_scope
                        ]
                        occurrence_times = [time_scope]
                        times_by_unit = {unit_id: occurrence_times for unit_id in expected_units}
                    else:
                        expected_units = list(group["unit_ids"])
                        occurrence_times = list(item["schedule"])
                        times_by_unit = {
                            unit_id: [
                                time for time in occurrence_times
                                if rows_by_unit[(unit_id, arm_id)]["terminal_time"] is None
                                or time <= rows_by_unit[(unit_id, arm_id)]["terminal_time"]
                            ]
                            for unit_id in expected_units
                        }
                    combination_count = sum(len(times_by_unit[unit_id]) for unit_id in expected_units)
                    required_combinations += combination_count
                    budget.charge(domain, combination_count)
                    eligible_units = set()
                    for unit_id in expected_units:
                        if mode != "terminal" and not times_by_unit[unit_id]:
                            # Death/disposition before this late scope cannot create a survivor completer.
                            continue
                        unit_ok = True
                        unit_row = rows_by_unit[(unit_id, arm_id)]
                        if (
                            unit_row["dosed"] is not True or unit_row["excluded"] is not False
                            or unit_row["withdrawn_or_lost"] is not False or unit_row["unknown_disposition"] is not False
                            or (domain == D6 and unit_row["early_death"] is not False)
                        ):
                            unit_ok = False
                        for occurrence_time in times_by_unit[unit_id]:
                            matches = observations_by_key.get((item["requirement_id"], arm_id, unit_id, occurrence_time), [])
                            if len(matches) != 1:
                                unit_ok = False
                                code = "missing_required_observation" if not matches else "duplicate_conflicting_or_technical_repeat"
                                issues.add(code, f"{domain} {_group_label(group)} unit {unit_id} requirement {item['requirement_id']} has {len(matches)} observations at exact time {occurrence_time}; technical artifacts never increase n.")
                                gaps.add({
                                    "arm_id": arm_id, "stratum_id": stratum_id, "unit_id": unit_id,
                                    "requirement_id": item["requirement_id"], "time": occurrence_time, "code": code,
                                })
                                continue
                            _, record_issues = observation_eligibility[matches[0]["observation_id"]]
                            issues.extend(record_issues)
                            if record_issues:
                                unit_ok = False
                        if unit_ok:
                            eligible_units.add(unit_id)
                    eligible_by_requirement[item["requirement_id"]] = eligible_units
                    for occurrence_time in occurrence_times:
                        occurrence_units = [unit_id for unit_id in expected_units if occurrence_time in times_by_unit[unit_id]]
                        present, absent, bounds, unknown, eligible_at_time = set(), set(), set(), set(), set()
                        for unit_id in occurrence_units:
                            matches = observations_by_key.get((item["requirement_id"], arm_id, unit_id, occurrence_time), [])
                            if len(matches) != 1:
                                unknown.add(unit_id)
                                continue
                            observation = matches[0]
                            detection = observation["detection_status"]
                            if observation["status"] != "measured":
                                unknown.add(unit_id)
                            elif detection == "positive":
                                present.add(unit_id)
                            elif detection in ("negative", "observed_zero"):
                                absent.add(unit_id)
                            elif detection in ("below_lod", "below_loq"):
                                bounds.add(unit_id)
                            _, record_issues = observation_eligibility[observation["observation_id"]]
                            if not record_issues and unit_id in eligible_units:
                                eligible_at_time.add(unit_id)
                        accounting = {
                            "arm_id": arm_id, "stratum_id": stratum_id, "requirement_id": item["requirement_id"],
                            "role": item["role"], "antigen_id": item["antigen_id"], "matrix_id": item["matrix_id"],
                            "cell_type": item["cell_type"], "organ_id": item["organ_id"], "time": occurrence_time,
                            "collection_mode": mode, "terminal_cohort_id": terminal_cohort_scope,
                            **_disposition_counts(occurrence_units, rows_by_unit, arm_id),
                            "measured_present_unit_ids": sorted(present), "measured_present_n": len(present),
                            "measured_absent_unit_ids": sorted(absent), "measured_absent_n": len(absent),
                            "below_lod_loq_unit_ids": sorted(bounds), "below_lod_loq_n": len(bounds),
                            "unknown_missing_conflicting_unit_ids": sorted(unknown), "unknown_missing_conflicting_n": len(unknown),
                            "measured_provenance_eligible_unit_ids": sorted(eligible_at_time),
                            "measured_provenance_eligible_n": len(eligible_at_time),
                            "baseline_completer_unit_ids": sorted(eligible_at_time) if occurrence_time == 0 else [],
                            "final_completer_unit_ids": [],
                            "post_cessation_completer_unit_ids": [],
                            "minimum_required_n": minimum_n,
                        }
                        is_final = final_horizon is not None and occurrence_time == final_horizon
                        if domain != D6 and occurrence_time == max(item["schedule"], default=None):
                            is_final = True
                        occurrence_key = (arm_id, stratum_id, occurrence_time)
                        completer_eligible_at_time = {
                            unit_id for unit_id in eligible_at_time
                            if rows_by_unit[(unit_id, arm_id)]["early_death"] is False
                            and rows_by_unit[(unit_id, arm_id)]["withdrawn_or_lost"] is False
                        }
                        if is_final:
                            accounting["final_completer_unit_ids"] = sorted(completer_eligible_at_time)
                            completer_occurrences["final"].setdefault(occurrence_key, []).append(completer_eligible_at_time)
                        if cessation is not None and occurrence_time > cessation:
                            accounting["post_cessation_completer_unit_ids"] = sorted(completer_eligible_at_time)
                            completer_occurrences["post"].setdefault(occurrence_key, []).append(completer_eligible_at_time)
                        if occurrence_time == 0:
                            completer_occurrences["baseline"].setdefault(occurrence_key, []).append(set(eligible_at_time))
                        if len(eligible_at_time) < minimum_n:
                            issues.add("insufficient_independent_units", f"{domain} {_group_label(group)} requirement {item['requirement_id']} time {occurrence_time} has {len(eligible_at_time)} measured-provenance independent units; {minimum_n} are required for this scheduled cohort or retained early-death scope without pooling.")
                        requirement_rows.append(accounting)
                    if mode == "terminal" and document["model_class"] == "animal" and domain in (D4, D5, D6):
                        omitted = [
                            unit_id for unit_id in expected_units
                            if rows_by_unit[(unit_id, arm_id)]["excluded"] is not True and unit_id not in eligible_units
                        ]
                        if omitted:
                            issues.add("animal_itt_terminal_coverage", f"{domain} {_group_label(group)} requirement {item['requirement_id']} time {time_scope} omits nonexcluded animals {sorted(omitted)}; minimum two is not permission to omit others.")
                common = set.intersection(*(eligible_by_requirement[item["requirement_id"]] for item in mode_requirements))
                scope_key = (mode, time_scope, terminal_cohort_scope)
                group_common_by_scope[scope_key] = common
                if len(common) < minimum_n:
                    issues.add("insufficient_common_completers", f"{domain} {_group_label(group)} {mode} time {time_scope} has {len(common)} common completers; survivor stitching is not allowed.")
                common_map.append({
                    "arm_id": arm_id, "stratum_id": stratum_id, "collection_mode": mode, "time": time_scope,
                    "terminal_cohort_id": terminal_cohort_scope,
                    "unit_ids": sorted(common), "independent_unit_n": len(common),
                })
        if domain == D1:
            nonterminal_sets = [
                ids for (mode, time, _), ids in group_common_by_scope.items()
                if time is None and mode in ("clinical", "longitudinal")
            ]
            if nonterminal_sets:
                joint = set.intersection(*nonterminal_sets)
                if len(joint) < 2:
                    issues.add("cross_mode_common_completer_mismatch", f"{domain} {_group_label(group)} has disjoint clinical and native molecular completers; cross-mode survivor stitching is not allowed.")
        cohort_rows.append({
            "arm_id": arm_id, "stratum_id": stratum_id,
            **_disposition_counts(group["unit_ids"], rows_by_unit, arm_id),
            "adjudicated_unit_ids": sorted(
                row["unit_id"] for row in entry["units"]
                if row["unit_id"] in group["unit_ids"] and row["arm_id"] == arm_id
                and domain == D5 and row["cause_adjudication"]["status"] == "adjudicated"
            ) if domain == D5 else [],
            "adjudicated_n": sum(
                row["unit_id"] in group["unit_ids"] and row["arm_id"] == arm_id
                and row["cause_adjudication"]["status"] == "adjudicated"
                for row in entry["units"]
            ) if domain == D5 else 0,
            "common_completer_scopes": [
                {"collection_mode": mode, "time": time, "terminal_cohort_id": cohort, "unit_ids": sorted(ids), "independent_unit_n": len(ids)}
                for (mode, time, cohort), ids in sorted(
                    group_common_by_scope.items(),
                    key=lambda item: (item[0][0], item[0][1] if item[0][1] is not None else Decimal(-1), item[0][2] or ""),
                )
            ],
        })
    derived_common = sorted({unit_id for row in common_map for unit_id in row["unit_ids"]})
    if derived_common != entry["declared_common_completer_unit_ids"]:
        issues.add("common_completer_mismatch", f"{domain} declared common completers do not match exact within-arm/stratum/requirement/time intersections; no survivor stitching is allowed.")
    if domain == D6:
        treated_actual = [
            record["actual_time"] for record in document["administration_records"]
            if next(item for item in registries["arms"] if item["arm_id"] == record["arm_id"])["role"] == "treated"
        ]
        actual_last = max(treated_actual) if treated_actual else None
        if entry["last_administration_time"] is None or actual_last is None or entry["last_administration_time"] != actual_last or cessation != actual_last:
            issues.add("cessation_not_exact_last_administration", f"{domain} last administration and cessation must exactly equal the actual final treated administration/rechallenge time.")
        if final_horizon is None or cessation is None or final_horizon <= cessation:
            issues.add("invalid_final_horizon", f"{domain} final horizon must be exactly after actual cessation.")
        primary_followup_times = [
            time for item in document["requirements"] if item["domain"] in PRIMARY_DOMAINS for time in item["schedule"]
        ] + [
            time for item in document["observations"] if item["domain"] in PRIMARY_DOMAINS
            for time in (item["scheduled_time"], item["actual_time"])
        ]
        primary_horizon = max(primary_followup_times) if primary_followup_times else None
        if final_horizon is not None and primary_horizon is not None and final_horizon < primary_horizon:
            issues.add("final_horizon_precedes_primary_followup", f"{domain} final horizon {final_horizon} precedes applicable primary follow-up/observation horizon {primary_horizon}.")
        for item in required:
            post = [time for time in item["schedule"] if cessation is not None and time > cessation]
            if len(post) < 2 or final_horizon is None or final_horizon not in post or max(item["schedule"], default=None) != final_horizon:
                issues.add("post_cessation_schedule", f"{domain} requirement {item['requirement_id']} needs at least two post-cessation times including the exact final horizon and no later time.")
            if any(time <= cessation for time in item["schedule"] if cessation is not None):
                issues.add("late_schedule_contains_pre_cessation", f"{domain} requirement {item['requirement_id']} contains a non-post-cessation time.")
        regimen = document["regimen"]
        expected_last = regimen["rechallenge_time"] if regimen["rechallenge_applicable"] else max(regimen["administration_times"], default=None)
        if actual_last is not None and expected_last is not None and actual_last != expected_last:
            issues.add("repeat_rechallenge_regimen_contradiction", f"{domain} actual administration schedule contradicts declared repeat-dose/rechallenge applicability.")
        if regimen["rechallenge_applicable"] and regimen["design"] != "repeat_dose":
            issues.add("single_exposure_rechallenge_contradiction", f"{domain} rechallenge can be not_applicable only for a coherent single-exposure design; declared observations/requirements contradict it.")
    domain_observations = [item for item in document["observations"] if item["domain"] == domain]
    positive_ids = sorted(item["observation_id"] for item in domain_observations if item["detection_status"] == "positive")
    negative_ids = sorted(item["observation_id"] for item in domain_observations if item["detection_status"] in ("negative", "observed_zero"))
    bound_ids = sorted(item["observation_id"] for item in domain_observations if item["detection_status"] in ("below_lod", "below_loq"))
    unknown_ids = sorted(item["observation_id"] for item in domain_observations if item["status"] != "measured")
    completer_ids = {}
    for category, occurrences in completer_occurrences.items():
        ids = set()
        for requirement_sets in occurrences.values():
            if requirement_sets:
                ids.update(set.intersection(*requirement_sets))
        completer_ids[category] = sorted(ids)
    summary = {
        "cohort_accounting": cohort_rows, "requirement_time_accounting": requirement_rows,
        "common_completer_map": common_map,
        "positive_detection_observation_ids": positive_ids, "negative_detection_observation_ids": negative_ids,
        "bound_only_observation_ids": bound_ids, "unknown_missing_conflicting_observation_ids": unknown_ids,
        "baseline_completer_unit_ids": completer_ids["baseline"],
        "final_completer_unit_ids": completer_ids["final"],
        "post_cessation_completer_unit_ids": completer_ids["post"],
        "required_combinations": required_combinations,
        "positive_findings_are_visible_not_safety_or_harm": True,
        **gaps.payload(),
    }
    status = _gate_status(entry, root_kind, issues)
    gate = {
        "domain": domain, "evidence_status": status,
        "gate_passed_for_research_evidence": status == "measured_complete_for_research_evidence",
        "blocking_codes": sorted(issues.codes), "blocking_reasons": issues.reasons,
        "limitations": entry["limitations"],
    }
    return gate, summary, {
        "required_combinations": required_combinations,
        "candidate_scopes": budget.candidate_scopes_by_domain[domain],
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


def _cross_domain_issues(ledger: Mapping[str, Any], summaries: Mapping[str, Any]) -> dict[str, list[tuple[str, str]]]:
    allocations = {
        domain: (
            ledger[DOMAIN_LEDGER_KEYS[domain]]["treated_arm_ids"],
            ledger[DOMAIN_LEDGER_KEYS[domain]]["comparator_arm_ids"],
        )
        for domain in EMPIRICAL_DOMAINS
    }
    result = _empirical_core.check_symmetric_cross_domain_consistency(
        allocations,
        "cross_domain_arm_mismatch",
        "Treated/comparator allocation differs across native domains.",
    )
    completers_by_domain = {}
    for domain in (D1, D2, D3, D4, D5):
        grouped: dict[tuple[str, str], list[set[str]]] = {}
        for row in summaries[domain]["common_completer_map"]:
            if row["time"] is None and row["collection_mode"] != "terminal":
                grouped.setdefault((row["arm_id"], row["stratum_id"]), []).append(set(row["unit_ids"]))
        completers_by_domain[domain] = {
            key: set.intersection(*unit_sets) for key, unit_sets in grouped.items() if unit_sets
        }
    for domain, additions in _empirical_core.check_symmetric_cross_domain_consistency(
        completers_by_domain,
        "cross_domain_common_completer_mismatch",
        "Primary nonterminal common-completer allocation differs across D1-D5 within-arm/stratum/mode intersections; disjoint survivors cannot be stitched across domains.",
    ).items():
        result[domain].extend(additions)
    return result


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    """Private native builder used by assessment and byte-exact revalidation."""
    document = _mapping(document, "immune-pathology empirical input")
    required_fields = {
        "schema_id", "dataset_id", "scope_id", "species_id", "model_class", "intervention",
        "administration_route", "target_site", "time_unit", "research_scope", "regimen", "provenance",
        "strata", "independent_units", "arms", "antigens", "matrices", "requirements", "assays", "qc_records",
        "administration_records", "observations", "evidence_ledger", "limitations",
    }
    _keys(document, required=required_fields, name="immune-pathology empirical input")
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    model_class = _text(document["model_class"], "model_class")
    if model_class not in MODEL_CLASSES:
        raise ValueError("model_class must be human or animal; plants are outside this wave")
    intervention_raw = _mapping(document["intervention"], "intervention")
    intervention_fields = {
        "intervention_id", "formulation_id", "graft_id", "graft_organ_id", "delivery_kind",
        "editor_used", "vector_used", "payload_used", "description",
    }
    _keys(intervention_raw, required=intervention_fields, name="intervention")
    if intervention_raw["delivery_kind"] not in ("non_graft", "cell_or_tissue"):
        raise ValueError("intervention.delivery_kind must be non_graft or cell_or_tissue")
    graft = intervention_raw["delivery_kind"] == "cell_or_tissue"
    formulation_id = _nullable_text(intervention_raw["formulation_id"], "intervention.formulation_id")
    graft_id = _nullable_text(intervention_raw["graft_id"], "intervention.graft_id")
    graft_organ_id = _nullable_text(intervention_raw["graft_organ_id"], "intervention.graft_organ_id")
    if formulation_id is None and graft_id is None:
        raise ValueError("one report requires an intervention/formulation or graft identity")
    if graft and (graft_id is None or graft_organ_id is None):
        raise ValueError("cell/tissue delivery requires explicit graft and graft-organ identities")
    if not graft and (graft_id is not None or graft_organ_id is not None):
        raise ValueError("graft_id and graft_organ_id must be null for non-graft delivery")
    normalized_intervention = {
        "intervention_id": _text(intervention_raw["intervention_id"], "intervention.intervention_id"),
        "formulation_id": formulation_id, "graft_id": graft_id, "graft_organ_id": graft_organ_id,
        "delivery_kind": intervention_raw["delivery_kind"],
        "editor_used": _boolean(intervention_raw["editor_used"], "intervention.editor_used"),
        "vector_used": _boolean(intervention_raw["vector_used"], "intervention.vector_used"),
        "payload_used": _boolean(intervention_raw["payload_used"], "intervention.payload_used"),
        "description": _text(intervention_raw["description"], "intervention.description", maximum=4000),
    }
    route_raw = _mapping(document["administration_route"], "administration_route")
    _keys(route_raw, required={"route_id", "description"}, name="administration_route")
    normalized_route = {
        "route_id": _text(route_raw["route_id"], "administration_route.route_id"),
        "description": _text(route_raw["description"], "administration_route.description", maximum=4000),
    }
    target_raw = _mapping(document["target_site"], "target_site")
    _keys(target_raw, required={"site_id", "organ_id", "description"}, name="target_site")
    normalized_target = {
        "site_id": _text(target_raw["site_id"], "target_site.site_id"),
        "organ_id": _text(target_raw["organ_id"], "target_site.organ_id"),
        "description": _text(target_raw["description"], "target_site.description", maximum=4000),
    }
    scope_raw = _mapping(document["research_scope"], "research_scope")
    scope_fields = {
        "description", "required_control_kinds", "required_organ_ids", "clinical_tissue_applicable",
        "clinical_tissue_justification", "rationale",
    }
    _keys(scope_raw, required=scope_fields, name="research_scope")
    control_kinds = _ids(scope_raw["required_control_kinds"], "research_scope.required_control_kinds", maximum=len(CONTROL_KINDS))
    if any(kind not in CONTROL_KINDS for kind in control_kinds):
        raise ValueError("research_scope.required_control_kinds contains an unsupported control")
    normalized_scope = {
        "description": _text(scope_raw["description"], "research_scope.description", maximum=4000),
        "required_control_kinds": control_kinds,
        "required_organ_ids": _ids(scope_raw["required_organ_ids"], "research_scope.required_organ_ids", maximum=128),
        "clinical_tissue_applicable": _boolean(scope_raw["clinical_tissue_applicable"], "research_scope.clinical_tissue_applicable"),
        "clinical_tissue_justification": _nullable_text(
            scope_raw["clinical_tissue_justification"], "research_scope.clinical_tissue_justification", maximum=4000,
        ),
        "rationale": _text(scope_raw["rationale"], "research_scope.rationale", maximum=4000),
    }
    if model_class == "animal" and normalized_scope["clinical_tissue_applicable"]:
        raise ValueError("clinical_tissue_applicable is a human clinically obtained-tissue exemption, not an animal necropsy shortcut")
    if normalized_scope["clinical_tissue_applicable"] != (normalized_scope["clinical_tissue_justification"] is not None):
        raise ValueError("clinical_tissue_applicable and a dedicated clinical_tissue_justification must be present together")
    regimen_raw = _mapping(document["regimen"], "regimen")
    regimen_fields = {"regimen_id", "design", "administration_times", "rechallenge_applicable", "rechallenge_time", "rationale"}
    _keys(regimen_raw, required=regimen_fields, name="regimen")
    if regimen_raw["design"] not in ("single_exposure", "repeat_dose"):
        raise ValueError("regimen.design must be single_exposure or repeat_dose")
    administration_times = _times(regimen_raw["administration_times"], "regimen.administration_times")
    if not administration_times or any(time <= 0 for time in administration_times):
        raise ValueError("regimen.administration_times must be nonempty positive exact native times")
    if regimen_raw["design"] == "single_exposure" and len(administration_times) != 1:
        raise ValueError("single_exposure design requires exactly one primary administration time")
    if regimen_raw["design"] == "repeat_dose" and len(administration_times) < 2:
        raise ValueError("repeat_dose design requires at least two primary administration times")
    rechallenge_applicable = _boolean(regimen_raw["rechallenge_applicable"], "regimen.rechallenge_applicable")
    if regimen_raw["design"] == "repeat_dose" and not rechallenge_applicable:
        raise ValueError("repeat_dose requires an explicit validated rechallenge design; rechallenge_applicable=false is only a coherent single-exposure exemption")
    rechallenge_time = _decimal(regimen_raw["rechallenge_time"], "regimen.rechallenge_time", nullable=True, positive=True)
    if rechallenge_applicable and (rechallenge_time is None or rechallenge_time <= max(administration_times)):
        raise ValueError("applicable rechallenge requires an exact time after the final primary administration")
    if not rechallenge_applicable and rechallenge_time is not None:
        raise ValueError("rechallenge_time must be null when rechallenge is not applicable")
    normalized_regimen = {
        "regimen_id": _text(regimen_raw["regimen_id"], "regimen.regimen_id"), "design": regimen_raw["design"],
        "administration_times": administration_times, "rechallenge_applicable": rechallenge_applicable,
        "rechallenge_time": rechallenge_time,
        "rationale": _text(regimen_raw["rationale"], "regimen.rationale", maximum=4000),
    }
    scoped = dict(document)
    scoped["intervention"] = normalized_intervention
    scoped["administration_route"] = normalized_route
    scoped["target_site"] = normalized_target
    scoped["research_scope"] = normalized_scope
    scoped["regimen"] = normalized_regimen
    registries = _validate_registries(scoped)
    qc_records = _validate_qc(document["qc_records"], registries)
    administrations = _validate_administrations(document["administration_records"], registries)
    ledger = _validate_ledger(document["evidence_ledger"], registries)
    observations = _validate_observations(document["observations"], registries, ledger)
    normalized_document = {
        **scoped, "strata": registries["strata"], "independent_units": registries["independent_units"],
        "arms": registries["arms"], "antigens": registries["antigens"], "matrices": registries["matrices"],
        "requirements": registries["requirements"], "assays": registries["assays"], "qc_records": qc_records,
        "administration_records": administrations, "observations": observations, "evidence_ledger": ledger,
    }
    qc_by_identity: dict[tuple[str, str | None, str | None, str | None], list[Mapping[str, Any]]] = {}
    for record in qc_records:
        qc_by_identity.setdefault((record["assay_id"], record["antigen_id"], record["matrix_id"], record["cell_type"]), []).append(record)
    observation_eligibility = {}
    for domain in EMPIRICAL_DOMAINS:
        rows = _unit_row_map(ledger[DOMAIN_LEDGER_KEYS[domain]])
        for observation in observations:
            if observation["domain"] != domain:
                continue
            row = rows.get((observation["unit_id"], observation["arm_id"]))
            if row is not None:
                observation_eligibility[observation["observation_id"]] = _evaluate_observation(
                    observation, registries, qc_by_identity, row, model_class,
                )
    administration_eligibility = {}
    d1_rows = _unit_row_map(ledger[DOMAIN_LEDGER_KEYS[D1]])
    d6_rows = _unit_row_map(ledger[DOMAIN_LEDGER_KEYS[D6]])
    for record in administrations:
        key = (record["unit_id"], record["arm_id"])
        row = d1_rows.get(key) or d6_rows.get(key)
        if row is None:
            row = {"dosed": False, "unknown_disposition": True}
        administration_eligibility[record["administration_id"]] = _evaluate_administration(record, registries, row)
    budget = _CombinationBudget()
    gates, summaries, domain_resources = {}, {}, {}
    for domain in EMPIRICAL_DOMAINS:
        gate, summary, resource = _domain_gate(
            domain, document["provenance"]["record_kind"], normalized_document, registries, ledger,
            observation_eligibility, administration_eligibility, budget,
        )
        gates[domain], summaries[domain], domain_resources[domain] = gate, summary, resource
    baseline_sets = [set(summaries[domain]["baseline_completer_unit_ids"]) for domain in (D1, D2, D3, D4, D5)]
    summaries[D6]["baseline_completer_unit_ids"] = sorted(set.intersection(*baseline_sets))
    for domain, additions in _cross_domain_issues(ledger, summaries).items():
        if additions:
            gate = gates[domain]
            seen_codes = set(gate["blocking_codes"])
            seen_reasons = set(gate["blocking_reasons"])
            for code, reason in additions:
                if code not in seen_codes:
                    seen_codes.add(code)
                    gate["blocking_codes"].append(code)
                if reason not in seen_reasons:
                    seen_reasons.add(reason)
                    gate["blocking_reasons"].append(reason)
            gate["blocking_codes"].sort()
            if gate["evidence_status"] == "measured_complete_for_research_evidence":
                gate["evidence_status"] = "insufficient"
                gate["gate_passed_for_research_evidence"] = False
    units_by_id = {item["unit_id"]: item for item in registries["independent_units"]}
    requirements_by_id = {item["requirement_id"]: item for item in registries["requirements"]}
    observation_assessments = []
    for observation in observations:
        status, record_issues = observation_eligibility.get(
            observation["observation_id"], ("not_selected", [("unselected_observation", "Observation is outside the selected domain allocation.")]),
        )
        requirement = requirements_by_id[observation["requirement_id"]]
        unit = units_by_id[observation["unit_id"]]
        observation_assessments.append({
            "observation_id": observation["observation_id"], "domain": observation["domain"],
            "requirement_id": observation["requirement_id"], "role": requirement["role"],
            "antigen_id": requirement["antigen_id"], "matrix_id": requirement["matrix_id"],
            "cell_type": requirement["cell_type"], "organ_id": requirement["organ_id"],
            "assay_id": observation["assay_id"], "unit_id": observation["unit_id"], "arm_id": observation["arm_id"],
            "stratum_id": unit["stratum_id"], "cohort_id": unit["cohort_id"],
            "scheduled_time": observation["scheduled_time"], "actual_time": observation["actual_time"],
            "native_value": observation["native_value"], "native_unit": observation["native_unit"],
            "lod": observation["lod"], "loq": observation["loq"], "detection_status": observation["detection_status"],
            "status_reason": observation["status_reason"], "source_context": observation["source_context"],
            "technical_artifact_kind": observation["technical_artifact_kind"],
            "technical_artifact_count": observation["technical_artifact_count"],
            "empirical_status": status, "record_kind": observation["provenance"]["record_kind"],
            "blocking_codes": sorted({code for code, _ in record_issues}),
            "blocking_reasons": [message for _, message in record_issues],
        })
    administration_assessments = []
    for record in administrations:
        status, record_issues = administration_eligibility[record["administration_id"]]
        administration_assessments.append({
            "administration_id": record["administration_id"], "unit_id": record["unit_id"], "arm_id": record["arm_id"],
            "administration_kind": record["administration_kind"], "scheduled_time": record["scheduled_time"],
            "actual_time": record["actual_time"], "empirical_status": status,
            "record_kind": record["provenance"]["record_kind"],
            "blocking_codes": sorted({code for code, _ in record_issues}),
            "blocking_reasons": [message for _, message in record_issues],
        })
    qc_assessments = [{
        "qc_id": record["qc_id"], "assay_id": record["assay_id"], "antigen_id": record["antigen_id"],
        "matrix_id": record["matrix_id"], "cell_type": record["cell_type"], "component": record["component"],
        "declared_status": record["status"], "record_kind": record["provenance"]["record_kind"],
        "direct_empirical": record["direct_empirical"], "direct_measurement": record["direct_measurement"],
    } for record in qc_records]
    blocking_reason_total = sum(len(gate["blocking_reasons"]) for gate in gates.values())
    if blocking_reason_total > MAX_BLOCKING_REASONS:
        raise ValueError(f"graph-wide blocking-reason total exceeds {MAX_BLOCKING_REASONS}")
    blocking_domains = [
        domain for domain in EMPIRICAL_DOMAINS
        if not gates[domain]["gate_passed_for_research_evidence"] or gates[domain]["blocking_reasons"]
    ]
    overall_complete = not blocking_domains
    statuses = {gate["evidence_status"] for gate in gates.values()}
    if overall_complete:
        overall_status = "measured_complete_for_research_evidence"
    elif len(statuses) == 1:
        overall_status = next(iter(statuses))
    else:
        overall_status = next((status for status in ("not_assessed", "insufficient", "inferred_only", "synthetic_only") if status in statuses), "insufficient")
    provenance = _provenance(document["provenance"], "provenance")
    limitations = _text(document["limitations"], "limitations", maximum=4000)
    return {
        "schema_id": SCHEMA_ID, "analysis_kind": ANALYSIS_KIND, "research_only": True,
        "dataset_id": _text(document["dataset_id"], "dataset_id"), "scope_id": _text(document["scope_id"], "scope_id"),
        "scope_provenance": "declared_unverified", "scope_authenticated": False,
        "species_id": _text(document["species_id"], "species_id"), "model_class": model_class,
        "intervention": normalized_intervention, "administration_route": normalized_route, "target_site": normalized_target,
        "time_unit": _text(document["time_unit"], "time_unit", maximum=100),
        "research_scope": normalized_scope, "regimen": normalized_regimen, "dataset_provenance": provenance,
        "scope": {
            "single_species_model_class": True, "single_intervention_formulation_or_graft": True,
            "single_administration_route": True, "single_target_site": True,
            "native_time_unit": document["time_unit"], "declared_research_scope": normalized_scope["description"],
            "cross_species_route_regimen_antigen_matrix_cell_organ_arm_stratum_or_time_pooling_performed": False,
        },
        "biological_validation_status": "not_established_by_this_tool",
        "strata": registries["strata"], "independent_units": registries["independent_units"], "arms": registries["arms"],
        "antigens": registries["antigens"], "matrices": registries["matrices"], "requirements": registries["requirements"],
        "assays": registries["assays"], "qc_records": qc_records, "administration_records": administrations,
        "observations": observations, "evidence_ledger": ledger,
        "observation_assessments": observation_assessments, "administration_assessments": administration_assessments,
        "qc_assessments": qc_assessments, "domain_summaries": summaries, "evidence_gates": gates,
        "research_completeness": {
            "evidence_status": overall_status, "gate_passed_for_research_evidence": overall_complete,
            "all_six_native_domains_measured_complete": overall_complete,
            "blocking_domains": blocking_domains, "blocking_gate_ids": blocking_domains,
            "blocking_reasons": [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]],
            "maximum_positive_claim": "eligible_for_scoped_human_review" if overall_complete else "none",
            "human_review_status": "eligible_for_scoped_human_review" if overall_complete else "not_eligible",
        },
        "biological_and_clinical_claim_gates": _claim_gates(), "readiness": {key: False for key in sorted(READINESS_KEYS)},
        "inference_boundaries": {
            "immune_risk_estimated": False, "incidence_compared": False, "composite_score_computed": False,
            "safety_or_tolerability_inferred": False, "efficacy_rejuvenation_or_clinical_readiness_inferred": False,
            "biological_age_estimated": False, "fold_rise_computed_from_zero_unknown_or_bounded_baseline": False,
            "below_lod_or_loq_treated_as_zero_seronegativity_absence_or_resolution": False,
            "unknown_or_null_treated_as_negative_zero_or_resolved": False,
            "technical_artifacts_or_timepoints_inflate_independent_n": False,
            "ex_vivo_wells_or_cytolysis_establish_in_vivo_rejection_or_pathology": False,
            "cytokines_or_complement_establish_clinical_syndrome_or_tolerance": False,
            "clinical_score_replaces_native_measurements": False,
            "binding_antibody_substitutes_for_neutralization_or_another_antigen": False,
            "cross_scope_pooling_performed": False, "declared_provenance_authenticated": False,
        },
        "input_summary": {
            "independent_unit_count": len(registries["independent_units"]), "arm_count": len(registries["arms"]),
            "stratum_count": len(registries["strata"]), "antigen_count": len(registries["antigens"]),
            "matrix_count": len(registries["matrices"]), "requirement_count": len(registries["requirements"]),
            "assay_count": len(registries["assays"]), "qc_record_count": len(qc_records),
            "administration_record_count": len(administrations), "observation_count": len(observations),
            "technical_artifacts_are_independent_units": False, "plants_supported": False,
        },
        "nonclaims": [
            {"code": code, "status": "not_established_by_this_tool", "claim_supported": False, "blocking_reasons": [NONCLAIMS[code]]}
            for code in sorted(NONCLAIMS)
        ],
        "resource_usage": {
            "input_bytes": {"limit": MAX_INPUT_BYTES, "checked_at_ingestion": True},
            "json_nesting": {"limit": MAX_JSON_NESTING, "checked_at_ingestion": True},
            "json_nodes": {"limit": MAX_JSON_NODES, "checked_at_ingestion": True},
            "independent_units": {"used": len(registries["independent_units"]), "limit": MAX_UNITS},
            "arms": {"used": len(registries["arms"]), "limit": MAX_ARMS},
            "strata": {"used": len(registries["strata"]), "limit": MAX_STRATA},
            "antigens": {"used": len(registries["antigens"]), "limit": MAX_ANTIGENS},
            "matrices": {"used": len(registries["matrices"]), "limit": MAX_MATRICES},
            "requirements": {"used": len(registries["requirements"]), "limit": MAX_REQUIREMENTS},
            "assays": {"used": len(registries["assays"]), "limit": MAX_ASSAYS},
            "qc_records": {"used": len(qc_records), "limit": MAX_QC_RECORDS},
            "administration_records": {"used": len(administrations), "limit": MAX_ADMINISTRATION_RECORDS},
            "observations": {"used": len(observations), "limit": MAX_OBSERVATIONS},
            "observations_per_unit": {"limit": MAX_OBSERVATIONS_PER_UNIT},
            "schedule_assessments": {"limit": MAX_SCHEDULE_ASSESSMENTS},
            "required_combinations": {
                "used": budget.used, "limit": MAX_REQUIRED_COMBINATIONS, "by_domain": budget.by_domain,
                "charged_before_required_combination_materialization": True,
            },
            "candidate_scopes": {
                "used": budget.candidate_scopes_used, "limit": MAX_CANDIDATE_SCOPES,
                "by_domain": budget.candidate_scopes_by_domain,
                "charged_before_per_group_schedule_probes": True,
            },
            "blocking_reasons": {"used": blocking_reason_total, "limit": MAX_BLOCKING_REASONS},
            "gaps_retained": {"limit": MAX_GAPS_RETAINED, "per_domain_truncation": True},
            "serialized_output_bytes": {"limit": MAX_OUTPUT_BYTES, "checked_at_encoding": True},
            "by_domain": domain_resources,
        },
        "limitations": limitations, "method_limitations": list(LIMITATIONS),
    }


def assess_immune_pathology_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate native records and return fail-closed evidence accounting.

    Numeric contract (M3.2): caller-supplied numeric inputs may be ``int``,
    finite ``float``, or finite ``Decimal`` within ``MAX_DECIMAL_DIGITS`` and
    ``MAX_NATIVE_NUMBER`` (exact ``Decimal`` inputs are recommended for exact
    assay values, LOD/LOQ cutoffs, and protocol schedules). Normalized report
    numeric fields are emitted as exact ``Decimal``/``int`` values, and
    ``encode_immune_pathology_empirical`` serializes exact canonical JSON
    decimal lexemes via ``Decimal.as_tuple()``.
    """
    return _build_report(document)


def _verify_immune_pathology_mirrors(report: Mapping[str, Any]) -> None:
    label = "immune-pathology native identities"
    units_by_id = {item["unit_id"]: item for item in report["independent_units"]}
    requirements_by_id = {item["requirement_id"]: item for item in report["requirements"]}
    obs_by_id = {obs["observation_id"]: obs for obs in report["observations"]}
    obs_assess = report["observation_assessments"]
    if len(obs_assess) != len(obs_by_id):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments count mismatch")
    for row in obs_assess:
        orig = obs_by_id.get(row.get("observation_id"))
        if orig is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown observation_id")
        req = requirements_by_id.get(orig.get("requirement_id"))
        unit = units_by_id.get(orig.get("unit_id"))
        if req is None or unit is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: dangling requirement or unit reference")
        for field in (
            "domain", "requirement_id", "assay_id", "unit_id", "arm_id",
            "scheduled_time", "actual_time", "native_value", "native_unit",
            "lod", "loq", "detection_status", "status_reason", "source_context",
            "technical_artifact_kind", "technical_artifact_count",
        ):
            if not _json_exact_equal(row.get(field), orig.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments.{field} mismatch")
        for field in ("role", "antigen_id", "matrix_id", "cell_type", "organ_id"):
            if not _json_exact_equal(row.get(field), req.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments.{field} mismatch")
        for field in ("stratum_id", "cohort_id"):
            if not _json_exact_equal(row.get(field), unit.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments.{field} mismatch")
        if row.get("record_kind") != orig.get("provenance", {}).get("record_kind"):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments.record_kind mismatch")
    admin_by_id = {rec["administration_id"]: rec for rec in report["administration_records"]}
    admin_assess = report["administration_assessments"]
    if len(admin_assess) != len(admin_by_id):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: administration_assessments count mismatch")
    for row in admin_assess:
        orig = admin_by_id.get(row.get("administration_id"))
        if orig is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown administration_id")
        for field in ("unit_id", "arm_id", "administration_kind", "scheduled_time", "actual_time"):
            if not _json_exact_equal(row.get(field), orig.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: administration_assessments.{field} mismatch")
        if row.get("record_kind") != orig.get("provenance", {}).get("record_kind"):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: administration_assessments.record_kind mismatch")
    qc_by_id = {rec["qc_id"]: rec for rec in report["qc_records"]}
    qc_assess = report["qc_assessments"]
    if len(qc_assess) != len(qc_by_id):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments count mismatch")
    for row in qc_assess:
        orig = qc_by_id.get(row.get("qc_id"))
        if orig is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown qc_id")
        for field in ("assay_id", "antigen_id", "matrix_id", "cell_type", "component", "direct_empirical", "direct_measurement"):
            if not _json_exact_equal(row.get(field), orig.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments.{field} mismatch")
        if row.get("declared_status") != orig.get("status") or row.get("record_kind") != orig.get("provenance", {}).get("record_kind"):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments status/record_kind mismatch")
    summaries = report["domain_summaries"]
    ledger = report["evidence_ledger"]
    max_sched = {
        req["requirement_id"]: max(req["schedule"]) if req.get("schedule") else None
        for req in report["requirements"]
    }
    for domain in EMPIRICAL_DOMAINS:
        summary = summaries[domain]
        entry = ledger[DOMAIN_LEDGER_KEYS[domain]]
        domain_obs = [item for item in report["observations"] if item["domain"] == domain]
        expected_pos = sorted(item["observation_id"] for item in domain_obs if item["detection_status"] == "positive")
        expected_neg = sorted(item["observation_id"] for item in domain_obs if item["detection_status"] in ("negative", "observed_zero"))
        expected_bnd = sorted(item["observation_id"] for item in domain_obs if item["detection_status"] in ("below_lod", "below_loq"))
        expected_unk = sorted(item["observation_id"] for item in domain_obs if item["status"] != "measured")
        if (
            summary.get("positive_detection_observation_ids") != expected_pos
            or summary.get("negative_detection_observation_ids") != expected_neg
            or summary.get("bound_only_observation_ids") != expected_bnd
            or summary.get("unknown_missing_conflicting_observation_ids") != expected_unk
        ):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain observation detection lists mismatch in {domain}")
        final_horizon = entry.get("final_horizon")
        cessation = entry.get("cessation_time")
        final_occ: dict[tuple[str, str, Any], list[set[str]]] = {}
        post_occ: dict[tuple[str, str, Any], list[set[str]]] = {}
        base_occ: dict[tuple[str, str, Any], list[set[str]]] = {}
        for row in summary.get("requirement_time_accounting", ()):
            occ_key = (row.get("arm_id"), row.get("stratum_id"), row.get("time"))
            t = row.get("time")
            if t == 0:
                base_occ.setdefault(occ_key, []).append(set(row.get("baseline_completer_unit_ids", ())))
            is_final = (final_horizon is not None and t == final_horizon) or (
                domain != D6 and max_sched.get(row.get("requirement_id")) is not None and t == max_sched.get(row.get("requirement_id"))
            )
            if is_final:
                final_occ.setdefault(occ_key, []).append(set(row.get("final_completer_unit_ids", ())))
            if cessation is not None and t is not None and t > cessation:
                post_occ.setdefault(occ_key, []).append(set(row.get("post_cessation_completer_unit_ids", ())))
        expected_final = sorted({uid for sets in final_occ.values() if sets for uid in set.intersection(*sets)})
        expected_post = sorted({uid for sets in post_occ.values() if sets for uid in set.intersection(*sets)})
        if summary.get("final_completer_unit_ids") != expected_final or summary.get("post_cessation_completer_unit_ids") != expected_post:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: completer_unit_ids mismatch in {domain}")
        if domain != D6:
            expected_base = sorted({uid for sets in base_occ.values() if sets for uid in set.intersection(*sets)})
            if summary.get("baseline_completer_unit_ids") != expected_base:
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: baseline_completer_unit_ids mismatch in {domain}")
    d6_base = sorted(set.intersection(*(set(summaries[d]["baseline_completer_unit_ids"]) for d in (D1, D2, D3, D4, D5))))
    if summaries[D6].get("baseline_completer_unit_ids") != d6_base:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: D6 baseline_completer_unit_ids mismatch")
    gates = report["evidence_gates"]
    expected_reasons = [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]]
    if list(report["research_completeness"].get("blocking_reasons", ())) != expected_reasons:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: research_completeness.blocking_reasons mismatch")
    ru = report["resource_usage"]
    rc_by_domain = ru.get("required_combinations", {}).get("by_domain", {})
    cs_by_domain = ru.get("candidate_scopes", {}).get("by_domain", {})
    unit_cohorts = {item["unit_id"]: item["cohort_id"] for item in report["independent_units"]}
    for domain in EMPIRICAL_DOMAINS:
        entry = ledger[DOMAIN_LEDGER_KEYS[domain]]
        summary = summaries[domain]
        groups = _selected_groups(entry, report)
        rows_by_unit = _unit_row_map(entry)
        required = [requirements_by_id[rid] for rid in entry["required_requirement_ids"]]
        expected_rc = 0
        expected_cand = 0
        expected_scope_keys: list[tuple[str, str, str, Any, str | None]] = []
        for grp in groups:
            arm_id, stratum_id = grp["arm_id"], grp["stratum_id"]
            for mode in ("longitudinal", "clinical", "ex_vivo_proxy", "terminal"):
                mode_reqs = [item for item in required if item["collection_mode"] == mode]
                if not mode_reqs:
                    continue
                if mode != "terminal":
                    expected_cand += 1
                    scopes: list[tuple[Any, str | None]] = [(None, None)]
                else:
                    req_times = {t for item in mode_reqs for t in item["schedule"]}
                    actual_scopes = {
                        (rows_by_unit[(uid, arm_id)]["terminal_time"], unit_cohorts[uid])
                        for uid in grp["unit_ids"]
                        if (uid, arm_id) in rows_by_unit
                        and rows_by_unit[(uid, arm_id)]["terminal_time"] is not None
                        and (
                            rows_by_unit[(uid, arm_id)]["terminal_time"] in req_times
                            or (rows_by_unit[(uid, arm_id)]["early_death"] is True and domain in (D4, D5))
                        )
                    }
                    expected_cand += max(len(req_times), len(actual_scopes))
                    scopes = sorted(actual_scopes, key=lambda item: (item[0], item[1] or ""))
                for time_scope, term_cohort in scopes:
                    expected_scope_keys.append((arm_id, stratum_id, mode, time_scope, term_cohort))
                    for item in mode_reqs:
                        if mode == "terminal":
                            exp_units = [
                                uid for uid in grp["unit_ids"]
                                if (uid, arm_id) in rows_by_unit
                                and rows_by_unit[(uid, arm_id)]["terminal_time"] == time_scope
                                and unit_cohorts[uid] == term_cohort
                            ]
                            expected_rc += len(exp_units)
                        else:
                            for uid in grp["unit_ids"]:
                                t_time = rows_by_unit[(uid, arm_id)]["terminal_time"] if (uid, arm_id) in rows_by_unit else None
                                expected_rc += sum(1 for t in item["schedule"] if t_time is None or t <= t_time)
        if summary.get("required_combinations") != expected_rc:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{domain}.required_combinations mismatch")
        if rc_by_domain.get(domain) != expected_rc:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: resource_usage.required_combinations.by_domain.{domain} mismatch")
        if cs_by_domain.get(domain) != expected_cand:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: resource_usage.candidate_scopes.by_domain.{domain} mismatch")
        cohort_rows = summary.get("cohort_accounting", ())
        if len(cohort_rows) != len(groups):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: cohort_accounting count mismatch in {domain}")
        derived_common_map_keys: list[tuple[str, str, str, Any, str | None]] = []
        for grp, crow in zip(groups, cohort_rows, strict=True):
            if crow.get("arm_id") != grp["arm_id"] or crow.get("stratum_id") != grp["stratum_id"]:
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: cohort_accounting group mismatch in {domain}")
            exp_disp = _disposition_counts(grp["unit_ids"], rows_by_unit, grp["arm_id"])
            for k, v in exp_disp.items():
                if crow.get(k) != v:
                    raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: cohort_accounting.{k} mismatch in {domain}")
            for sc in crow.get("common_completer_scopes", ()):
                derived_common_map_keys.append((grp["arm_id"], grp["stratum_id"], sc.get("collection_mode"), sc.get("time"), sc.get("terminal_cohort_id")))
        common_map = summary.get("common_completer_map", ())
        if [(r.get("arm_id"), r.get("stratum_id"), r.get("collection_mode"), r.get("time"), r.get("terminal_cohort_id")) for r in common_map] != expected_scope_keys:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: common_completer_map keys mismatch in {domain}")
        cohort_scope_map = {
            (crow["arm_id"], crow["stratum_id"], sc["collection_mode"], sc["time"], sc["terminal_cohort_id"]): sc["unit_ids"]
            for crow in cohort_rows
            for sc in crow.get("common_completer_scopes", ())
        }
        for row in common_map:
            key = (row["arm_id"], row["stratum_id"], row["collection_mode"], row["time"], row["terminal_cohort_id"])
            if cohort_scope_map.get(key) != row.get("unit_ids") or row.get("independent_unit_n") != len(row.get("unit_ids", ())):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: common_completer_map vs cohort_accounting mismatch in {domain}")
        derived_common = sorted({uid for row in common_map for uid in row["unit_ids"]})
        if "common_completer_mismatch" not in gates[domain].get("blocking_codes", ()) and derived_common != entry.get("declared_common_completer_unit_ids"):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: declared_common_completer_unit_ids mismatch in {domain}")
    regimen = report["regimen"]
    rechallenge_applicable = regimen.get("rechallenge_applicable")
    rechallenge_time = regimen.get("rechallenge_time")
    admin_times = regimen.get("administration_times", ())
    if rechallenge_applicable and (rechallenge_time is None or (admin_times and rechallenge_time <= max(admin_times))):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: regimen.rechallenge_time invalid")
    if not rechallenge_applicable and rechallenge_time is not None:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: regimen.rechallenge_time must be null")
    if "repeat_rechallenge_regimen_contradiction" not in gates[D6].get("blocking_codes", ()):
        treated_arms = {arm["arm_id"] for arm in report["arms"] if arm["role"] == "treated"}
        treated_actual = [rec["actual_time"] for rec in report["administration_records"] if rec["arm_id"] in treated_arms]
        actual_last = max(treated_actual) if treated_actual else None
        expected_last = rechallenge_time if rechallenge_applicable else max(admin_times, default=None)
        if actual_last is not None and expected_last is not None and actual_last != expected_last:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: regimen vs administration_records mismatch")


def _report_spec() -> _empirical_core.EmpiricalReportSpec:
    return _empirical_core.EmpiricalReportSpec(
        schema_id=SCHEMA_ID,
        label="immune-pathology native identities",
        analysis_kind=ANALYSIS_KIND,
        domains=EMPIRICAL_DOMAINS,
        domain_ledger_keys=DOMAIN_LEDGER_KEYS,
        required_report_keys=(
            "dataset_id", "scope_id", "species_id", "model_class", "intervention",
            "administration_route", "target_site", "time_unit", "research_scope", "regimen",
            "dataset_provenance", "strata", "independent_units", "arms", "antigens", "matrices",
            "requirements", "assays", "qc_records", "administration_records", "observations",
            "evidence_ledger", "limitations",
        ),
        registry_fields=(
            "strata", "independent_units", "arms", "antigens", "matrices", "requirements",
            "assays", "qc_records", "administration_records", "observations",
        ),
        object_fields=(
            "dataset_provenance", "intervention", "administration_route", "target_site",
            "research_scope", "regimen", "evidence_ledger",
        ),
        claim_keys=tuple(sorted(READINESS_KEYS)),
        expected_claim_gate_reasons=(
            NONCLAIMS["scoped_review_only"],
            NONCLAIMS["declared_provenance_unverified"],
        ),
        input_summary_count_keys={
            "independent_unit_count": "independent_units",
            "arm_count": "arms",
            "stratum_count": "strata",
            "antigen_count": "antigens",
            "matrix_count": "matrices",
            "requirement_count": "requirements",
            "assay_count": "assays",
            "qc_record_count": "qc_records",
            "administration_record_count": "administration_records",
            "observation_count": "observations",
        },
        resource_usage_count_keys={
            "independent_units": "independent_units",
            "arms": "arms",
            "strata": "strata",
            "antigens": "antigens",
            "matrices": "matrices",
            "requirements": "requirements",
            "assays": "assays",
            "qc_records": "qc_records",
            "administration_records": "administration_records",
            "observations": "observations",
        },
        limit_keys={
            "input_bytes": "MAX_INPUT_BYTES",
            "json_nesting": "MAX_JSON_NESTING",
            "json_nodes": "MAX_JSON_NODES",
            "independent_units": "MAX_UNITS",
            "arms": "MAX_ARMS",
            "strata": "MAX_STRATA",
            "antigens": "MAX_ANTIGENS",
            "matrices": "MAX_MATRICES",
            "requirements": "MAX_REQUIREMENTS",
            "assays": "MAX_ASSAYS",
            "qc_records": "MAX_QC_RECORDS",
            "administration_records": "MAX_ADMINISTRATION_RECORDS",
            "observations": "MAX_OBSERVATIONS",
            "observations_per_unit": "MAX_OBSERVATIONS_PER_UNIT",
            "schedule_assessments": "MAX_SCHEDULE_ASSESSMENTS",
            "required_combinations": "MAX_REQUIRED_COMBINATIONS",
            "candidate_scopes": "MAX_CANDIDATE_SCOPES",
            "blocking_reasons": "MAX_BLOCKING_REASONS",
            "gaps_retained": "MAX_GAPS_RETAINED",
            "serialized_output_bytes": "MAX_OUTPUT_BYTES",
        },
        era="era_a",
        extra_verifier=_verify_immune_pathology_mirrors,
    )


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Structurally verify an emitted immune-pathology report without invoking ``_build_report``."""
    _empirical_core.verify_emitted_report_v1(
        document,
        _report_spec(),
        source_id=source_id,
        limits={
            "MAX_INPUT_BYTES": MAX_INPUT_BYTES,
            "MAX_JSON_NESTING": MAX_JSON_NESTING,
            "MAX_JSON_NODES": MAX_JSON_NODES,
            "MAX_UNITS": MAX_UNITS,
            "MAX_ARMS": MAX_ARMS,
            "MAX_STRATA": MAX_STRATA,
            "MAX_ANTIGENS": MAX_ANTIGENS,
            "MAX_MATRICES": MAX_MATRICES,
            "MAX_REQUIREMENTS": MAX_REQUIREMENTS,
            "MAX_ASSAYS": MAX_ASSAYS,
            "MAX_QC_RECORDS": MAX_QC_RECORDS,
            "MAX_ADMINISTRATION_RECORDS": MAX_ADMINISTRATION_RECORDS,
            "MAX_OBSERVATIONS": MAX_OBSERVATIONS,
            "MAX_OBSERVATIONS_PER_UNIT": MAX_OBSERVATIONS_PER_UNIT,
            "MAX_SCHEDULE_ASSESSMENTS": MAX_SCHEDULE_ASSESSMENTS,
            "MAX_REQUIRED_COMBINATIONS": MAX_REQUIRED_COMBINATIONS,
            "MAX_CANDIDATE_SCOPES": MAX_CANDIDATE_SCOPES,
            "MAX_BLOCKING_REASONS": MAX_BLOCKING_REASONS,
            "MAX_GAPS_RETAINED": MAX_GAPS_RETAINED,
            "MAX_OUTPUT_BYTES": MAX_OUTPUT_BYTES,
        },
        nonclaims=NONCLAIMS,
        limitations=LIMITATIONS,
    )
    return document


def encode_immune_pathology_empirical(report: Mapping[str, Any], *, validate: bool = False) -> bytes:
    """Stream deterministic exact-decimal canonical JSON plus one bounded newline."""
    writer = _strict_json.CanonicalWriter(
        MAX_OUTPUT_BYTES,
        ensure_ascii=False,
        indent=None,
        label="immune-pathology empirical report",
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
