"""Deterministic, offline, research-only chromatin/multi-omic evidence intake.

Only declared independent biological units contribute n. The module inventories
native records and recomputes completeness accounting; it never fits a model,
normalizes cross-assay values, infers population effects, or runs a simulator or
calibrator. Measured-looking declarations remain unauthenticated.
"""

from __future__ import annotations

import copy
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from . import _empirical_core, _strict_json

SCHEMA_ID = "baseevidence-chromatin-multiomic-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-chromatin-multiomic-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_chromatin_multiomic_independent_unit_evidence_accounting"  # SECRETS-GUARD-IGNORE: public analysis vocabulary

CHROMATIN_STATE_DOMAIN = "chromatin_multiomic_empirical.chromatin_state"  # SECRETS-GUARD-IGNORE: schema vocabulary
OFF_TARGET_DOMAIN = "chromatin_multiomic_empirical.off_target_chromatin_changes"  # SECRETS-GUARD-IGNORE: schema vocabulary
TRANSCRIPTION_DOMAIN = "chromatin_multiomic_empirical.transcriptional_translational_effects"  # SECRETS-GUARD-IGNORE: schema vocabulary
LINEAGE_DOMAIN = "chromatin_multiomic_empirical.lineage_specificity"  # SECRETS-GUARD-IGNORE: schema vocabulary
ONCOGENIC_DOMAIN = "chromatin_multiomic_empirical.oncogenic_outcomes"  # SECRETS-GUARD-IGNORE: schema vocabulary
FUNCTION_DOMAIN = "chromatin_multiomic_empirical.tissue_function"  # SECRETS-GUARD-IGNORE: schema vocabulary
DURABILITY_DOMAIN = "chromatin_multiomic_empirical.post_withdrawal_durability"  # SECRETS-GUARD-IGNORE: schema vocabulary
EMPIRICAL_DOMAINS = (
    CHROMATIN_STATE_DOMAIN,
    OFF_TARGET_DOMAIN,
    TRANSCRIPTION_DOMAIN,
    LINEAGE_DOMAIN,
    ONCOGENIC_DOMAIN,
    FUNCTION_DOMAIN,
    DURABILITY_DOMAIN,
)

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_UNITS = 128
MAX_PERTURBATIONS = 128
MAX_PERTURBATION_UNITS = 2048
MAX_ARMS = 128
MAX_FEATURES = 512
MAX_ASSAYS = 256
MAX_BATCHES = 256
MAX_OBSERVATIONS = 8192
MAX_OBSERVATIONS_PER_UNIT = 256
MAX_QC_RECORDS = 1024
MAX_MULTIOMIC_LINKS = 256
MAX_ANIMAL_UNITS = 4096
MAX_FUNCTION_UNITS = 4096
MAX_GAPS_RETAINED = 512
MAX_REQUIRED_COMBINATIONS_PER_DOMAIN = 100_000
MAX_REQUIRED_COMBINATIONS_TOTAL = 200_000
MAX_BLOCKING_REASONS = 20_000
MAX_NATIVE_NUMBER = 1e300
MAX_COUNT = 1_000_000_000_000_000

READINESS_KEYS = frozenset({
    "chromatin_fidelity_established",
    "off_target_chromatin_safety_established",
    "off_target_free",
    "transcriptional_translational_safety_established",
    "lineage_specificity_established",
    "oncogenic_safety_established",
    "tissue_function_restoration_established",
    "durable_tissue_function_established",
    "rejuvenation_established",
    "clinical_safety_established",
    "clinical_efficacy_established",
    "clinical_ready",
    "intervention_authorized",
})

NONCLAIMS = {
    "independent_units_are_only_n": "Only independent biological units contribute n; timepoints, nuclei, wells, libraries, technical replicates, aliquots, constructs, and longitudinal series do not.",
    "native_assay_values_are_not_normalized_or_compared": "ATAC, RNA, translation/protein, pathology, and physiology values and units remain native and are never numerically compared or pooled across assays.",
    "null_remains_unknown": "Null values and unknown denominators remain unknown, never zero or a favorable outcome.",
    "declared_measured_provenance_is_unverified": "Measured, direct-empirical, direct-measurement, scope, source, comparator, pairing, and QC declarations are inventoried, not authenticated.",
    "chromatin_completeness_not_chromatin_fidelity": "Complete declared chromatin research evidence is not chromatin fidelity or rejuvenation.",
    "off_target_coverage_not_absence_or_safety": "Declared off-target chromatin coverage, including non-detection, never establishes off-target-free status or safety; on-target and sequence-level-only evidence cannot satisfy it.",
    "rna_only_not_translation_or_linked_multiomics": "RNA evidence alone is not translation/protein evidence, and unrelated donor matching is not linked multi-omic evidence.",
    "function_never_overrides_lineage": "Functional improvement never overrides lineage, dedifferentiation, karyotype/CNV/aneuploidy, or clonal-selection concerns.",
    "cohort_completeness_not_oncogenic_safety": "Complete cohort and blinded multi-organ pathology accounting does not establish oncogenic safety.",
    "function_completeness_not_restoration": "Physiological endpoint completeness is not tissue-function restoration or clinical efficacy.",
    "durability_completeness_not_durable_function": "Post-withdrawal accounting, including horizon coverage, is not durable function, rejuvenation, or clinical readiness.",
    "no_population_effect_or_composite_score": "No population effect, cross-assay composite safety score, or aggregate readiness estimate is fitted or inferred.",
    "no_clinical_safety_efficacy_or_readiness": "No clinical safety, clinical efficacy, clinical readiness, intervention, or human use is established or authorized.",
}

LIMITATIONS = (
    "Deterministic standard-library evidence validation, linkage, inventory, and accounting only; no statistical estimator, biological model, simulator, or calibrator is run.",
    "Independent-unit identities, direct measured provenance, source locators, comparators, batch assignments, pairing, blinding, and scope declarations remain unverified.",
    "Native assay values and units are retained without cross-assay normalization, unit conversion, numerical comparison, pooling, averaging, or parameter transfer.",
    "Missing, null, unknown, unevaluable, synthetic, derived, and model records fail closed and are never converted to zero or measured evidence.",
    "Complete research-accounting gates require direct measured occurrences and at least two measured-provenance independent units per required treated/comparator arm; repeated technical observations never increase n.",
    "Nonresponse means no initial response, so rebound or loss of that response is contradictory; valid measured nonresponse, rebound, loss, and correctly inapplicable attrited/excluded outcomes remain distinct research classifications, never efficacy claims.",
    "Research completeness enables at most scoped human review and establishes no chromatin fidelity, off-target safety, lineage specificity, oncogenic safety, function restoration, durability, rejuvenation, clinical claim, or intervention authorization.",
)

MOLECULAR_DOMAINS = frozenset({CHROMATIN_STATE_DOMAIN, OFF_TARGET_DOMAIN, TRANSCRIPTION_DOMAIN, LINEAGE_DOMAIN})
FRACTION_ROLES = frozenset({"off_lineage_fraction", "dedifferentiated_fraction", "karyotype_CNV_aneuploidy", "TP53_oncogene_clonal_selection"})
CHROMATIN_ROLES = frozenset({"chromatin_accessibility", "somatic_enhancer", "pluripotency_enhancer", "H3K9me3", "H3K27me3", "LAD", "LINE1_ERV"})
LINEAGE_ROLES = frozenset({"lineage_TF", "terminal_effector", "exogenous_vector_pluripotency_marker", "endogenous_pluripotency_marker", *FRACTION_ROLES})
FEATURE_ASSAY_KINDS = {
    "chromatin_accessibility": {"ATAC", "snATAC"},
    "somatic_enhancer": {"chromatin"},
    "pluripotency_enhancer": {"chromatin"},
    "H3K9me3": {"chromatin"},
    "H3K27me3": {"chromatin"},
    "LAD": {"chromatin"},
    "LINE1_ERV": {"chromatin"},
    "off_target_locus": {"chromatin_off_target"},
    "on_target_locus": {"chromatin_off_target"},
    "sequence_level_only": {"sequence_level_only"},
    "RNA": {"RNA"},
    "translation_or_protein": {"translation_or_protein"},
    "lineage_TF": {"lineage"},
    "terminal_effector": {"lineage"},
    "exogenous_vector_pluripotency_marker": {"lineage"},
    "endogenous_pluripotency_marker": {"lineage"},
    "off_lineage_fraction": {"lineage"},
    "dedifferentiated_fraction": {"lineage"},
    "karyotype_CNV_aneuploidy": {"clonal_selection"},
    "TP53_oncogene_clonal_selection": {"clonal_selection"},
    "physiology_endpoint": {"physiology"},
}
QC_ASSAY_KINDS = {
    "TSS_enrichment": {"ATAC", "snATAC"},
    "FRiP": {"ATAC", "snATAC"},
    "nucleosomal_periodicity": {"ATAC", "snATAC"},
    "mitochondrial_fraction": {"ATAC", "snATAC"},
    "off_target_coverage_qc": {"chromatin_off_target"},
}
DOMAIN_PHASES = {
    CHROMATIN_STATE_DOMAIN: {"baseline", "intervention", "post_withdrawal"},
    OFF_TARGET_DOMAIN: {"baseline", "final"},
    TRANSCRIPTION_DOMAIN: {"baseline", "final"},
    LINEAGE_DOMAIN: {"baseline", "final"},
    FUNCTION_DOMAIN: {"baseline", "final"},
    DURABILITY_DOMAIN: {"post_withdrawal"},
}
OUTCOME_NAMES = ("neoplasia", "teratoma", "dysplasia", "tumor")


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    return _empirical_core.require_mapping(value, name)


def _sequence(value: Any, name: str) -> Sequence[Any]:
    return _empirical_core.require_sequence(value, name)


def _keys(value: Mapping[str, Any], *, required: set[str], name: str, optional: set[str] = frozenset()) -> None:
    _empirical_core.require_keys(value, required=required, optional=optional, name=name)


def _text(value: Any, name: str, *, maximum: int = 200) -> str:
    return _empirical_core.require_text(value, name, maximum=maximum)


def _boolean(value: Any, name: str) -> bool:
    return _empirical_core.require_boolean(value, name)


def _nullable_boolean(value: Any, name: str) -> bool | None:
    return _empirical_core.require_nullable_boolean(value, name)


def _number(value: Any, name: str, *, nullable: bool = False, positive: bool = False) -> float | None:
    if nullable and value is None:
        return None
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be a finite number")
    try:
        number = float(value)
    except (OverflowError, ValueError) as error:
        raise ValueError(f"{name} must be a finite number") from error
    if not math.isfinite(number) or abs(number) > MAX_NATIVE_NUMBER or (positive and number <= 0) or (not positive and number < 0):
        qualifier = "positive" if positive else "nonnegative"
        raise ValueError(f"{name} must be a finite {qualifier} number within the native bound")
    return number


def _count(value: Any, name: str, *, nullable: bool = False) -> int | None:
    if nullable and value is None:
        return None
    if type(value) is not int or not 0 <= value <= MAX_COUNT:
        raise ValueError(f"{name} must be null or an integer from 0 to {MAX_COUNT}" if nullable else f"{name} must be an integer from 0 to {MAX_COUNT}")
    return value


def _ids(value: Any, name: str, *, maximum: int = 512) -> list[str]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    items = [_text(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    if len(set(items)) != len(items):
        raise ValueError(f"{name} must contain unique IDs")
    return sorted(items)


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


def _native_value(value: Any, name: str) -> Any:
    if value is None or type(value) is bool:
        return value
    if type(value) in (int, float):
        _number(value, name)
        return value
    return _text(value, name, maximum=4000)


def _json_exact_equal(left: Any, right: Any) -> bool:
    return _strict_json.json_exact_equal(left, right, max_nesting=MAX_JSON_NESTING)


def load_chromatin_multiomic_empirical_input(path: str | Path) -> dict[str, Any]:
    """Read a regular file in bounded chunks as strict finite UTF-8 JSON."""
    raw = _strict_json.read_regular_bounded(path, MAX_INPUT_BYTES, "chromatin/multi-omic empirical input")
    document = _strict_json.loads_strict_json(
        raw,
        "chromatin/multi-omic empirical input",
        max_nesting=MAX_JSON_NESTING,
        parse_mode="float",
    )
    if not isinstance(document, dict):
        raise ValueError("chromatin/multi-omic empirical input must be a JSON object")
    return document


def _registry(value: Any, name: str, id_field: str, maximum: int) -> list[Mapping[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    items = [_mapping(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    ids = [_text(item.get(id_field), f"{name}[{index}].{id_field}") for index, item in enumerate(items)]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{name} contains duplicate {id_field} values")
    return items


def _validate_registries(document: Mapping[str, Any]) -> dict[str, Any]:
    units = []
    for index, unit in enumerate(_registry(document["independent_units"], "independent_units", "unit_id", MAX_UNITS)):
        name = f"independent_units[{index}]"
        _keys(unit, required={"unit_id", "cell_type_id", "provenance"}, name=name)
        units.append({"unit_id": unit["unit_id"], "cell_type_id": _text(unit["cell_type_id"], f"{name}.cell_type_id"), "provenance": _provenance(unit["provenance"], f"{name}.provenance")})
    perturbations = []
    for index, perturbation in enumerate(_registry(document["perturbations"], "perturbations", "perturbation_id", MAX_PERTURBATIONS)):
        name = f"perturbations[{index}]"
        _keys(perturbation, required={"perturbation_id", "description"}, name=name)
        perturbations.append({"perturbation_id": perturbation["perturbation_id"], "description": _text(perturbation["description"], f"{name}.description", maximum=4000)})
    unit_ids = {item["unit_id"] for item in units}
    perturbation_ids = {item["perturbation_id"] for item in perturbations}
    perturbation_units = []
    for index, perturbation_unit in enumerate(_registry(document["perturbation_units"], "perturbation_units", "perturbation_unit_id", MAX_PERTURBATION_UNITS)):
        name = f"perturbation_units[{index}]"
        _keys(perturbation_unit, required={"perturbation_unit_id", "unit_id", "perturbation_id", "kind"}, name=name)
        _text(perturbation_unit["unit_id"], f"{name}.unit_id")
        _text(perturbation_unit["perturbation_id"], f"{name}.perturbation_id")
        _text(perturbation_unit["kind"], f"{name}.kind")
        if perturbation_unit["unit_id"] not in unit_ids or perturbation_unit["perturbation_id"] not in perturbation_ids:
            raise ValueError(f"{name} must link exactly one declared independent unit and perturbation")
        if perturbation_unit["kind"] not in ("aliquot", "library", "construct", "longitudinal_series"):
            raise ValueError(f"{name}.kind is unsupported")
        perturbation_units.append(copy.deepcopy(dict(perturbation_unit)))
    pus_by_id = {item["perturbation_unit_id"]: item for item in perturbation_units}
    arms = []
    pu_to_arm: dict[str, str] = {}
    comparator_kinds = {"mock", "vehicle", "failed_reprogramming", "catalytically_inactive", "matched_control", "hazard_control"}
    for index, arm in enumerate(_registry(document["arms"], "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        _keys(arm, required={"arm_id", "role", "comparator_kind", "perturbation_unit_ids", "description"}, name=name)
        _text(arm["role"], f"{name}.role")
        if arm["comparator_kind"] is not None:
            _text(arm["comparator_kind"], f"{name}.comparator_kind")
        if arm["role"] not in ("treated", "comparator"):
            raise ValueError(f"{name}.role must be treated or comparator")
        if (arm["role"] == "treated" and arm["comparator_kind"] is not None) or (arm["role"] == "comparator" and arm["comparator_kind"] not in comparator_kinds):
            raise ValueError(f"{name}.comparator_kind is inconsistent with its role")
        pu_ids = _ids(arm["perturbation_unit_ids"], f"{name}.perturbation_unit_ids", maximum=MAX_PERTURBATION_UNITS)
        if not pu_ids or any(pu_id not in pus_by_id for pu_id in pu_ids):
            raise ValueError(f"{name} must reference declared perturbation units")
        for pu_id in pu_ids:
            if pu_id in pu_to_arm:
                raise ValueError(f"perturbation unit {pu_id} is assigned to more than one arm")
            pu_to_arm[pu_id] = arm["arm_id"]
        arms.append({
            "arm_id": arm["arm_id"], "role": arm["role"], "comparator_kind": arm["comparator_kind"],
            "perturbation_unit_ids": pu_ids, "description": _text(arm["description"], f"{name}.description", maximum=4000),
        })
    if len(pu_to_arm) != len(perturbation_units):
        raise ValueError("every perturbation unit must be assigned to exactly one structured arm")
    features = []
    for index, feature in enumerate(_registry(document["features"], "features", "feature_id", MAX_FEATURES)):
        name = f"features[{index}]"
        _keys(feature, required={"feature_id", "domain", "role", "description"}, name=name)
        _text(feature["domain"], f"{name}.domain")
        _text(feature["role"], f"{name}.role")
        if feature["domain"] not in EMPIRICAL_DOMAINS or feature["role"] not in FEATURE_ASSAY_KINDS:
            raise ValueError(f"{name} has an unsupported domain or feature role")
        if feature["role"] == "physiology_endpoint" and feature["domain"] not in (FUNCTION_DOMAIN, DURABILITY_DOMAIN):
            raise ValueError(f"{name} physiology endpoint has an invalid domain")
        if feature["role"] != "physiology_endpoint" and feature["domain"] not in MOLECULAR_DOMAINS:
            raise ValueError(f"{name} molecular feature has an invalid domain")
        features.append({
            "feature_id": feature["feature_id"], "domain": feature["domain"], "role": feature["role"],
            "description": _text(feature["description"], f"{name}.description", maximum=4000),
        })
    assays = []
    for index, assay in enumerate(_registry(document["assays"], "assays", "assay_id", MAX_ASSAYS)):
        name = f"assays[{index}]"
        _keys(assay, required={"assay_id", "kind", "cell_type_id", "provenance", "direct_empirical", "direct_measurement", "description"}, name=name)
        _text(assay["kind"], f"{name}.kind")
        if assay["kind"] not in {kind for kinds in FEATURE_ASSAY_KINDS.values() for kind in kinds} | {"pathology"}:
            raise ValueError(f"{name}.kind is unsupported")
        assays.append({
            "assay_id": assay["assay_id"], "kind": assay["kind"], "cell_type_id": _text(assay["cell_type_id"], f"{name}.cell_type_id"),
            "provenance": _provenance(assay["provenance"], f"{name}.provenance"), **_direct_flags(assay, name),
            "description": _text(assay["description"], f"{name}.description", maximum=4000),
        })
    batches = []
    for index, batch in enumerate(_registry(document["batches"], "batches", "batch_id", MAX_BATCHES)):
        name = f"batches[{index}]"
        _keys(batch, required={"batch_id", "role", "description"}, name=name)
        _text(batch["role"], f"{name}.role")
        if batch["role"] not in ("culture", "sequencing", "library_preparation", "processing", "nuclei_isolation"):
            raise ValueError(f"{name}.role is unsupported")
        batches.append({
            "batch_id": batch["batch_id"], "role": batch["role"],
            "description": _text(batch["description"], f"{name}.description", maximum=4000),
        })
    registry_identities = (
        (units, "unit_id"),
        (perturbations, "perturbation_id"),
        (perturbation_units, "perturbation_unit_id"),
        (arms, "arm_id"),
        (features, "feature_id"),
        (assays, "assay_id"),
        (batches, "batch_id"),
    )
    for collection, identifier in registry_identities:
        collection.sort(key=lambda item, key=identifier: item[key])
    return {
        "independent_units": units, "perturbations": perturbations, "perturbation_units": perturbation_units,
        "arms": arms, "features": features, "assays": assays, "batches": batches, "pu_to_arm": pu_to_arm,
    }


def _validate_links(value: Any, registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    links = []
    pus = {item["perturbation_unit_id"]: item for item in registries["perturbation_units"]}
    for index, link in enumerate(_registry(value, "multiomic_links", "link_group_id", MAX_MULTIOMIC_LINKS)):
        name = f"multiomic_links[{index}]"
        _keys(link, required={"link_group_id", "unit_id", "perturbation_unit_ids", "design"}, name=name)
        _text(link["unit_id"], f"{name}.unit_id")
        _text(link["design"], f"{name}.design")
        if link["design"] != "paired_within_independent_unit":
            raise ValueError(f"{name}.design must be paired_within_independent_unit")
        pu_ids = _ids(link["perturbation_unit_ids"], f"{name}.perturbation_unit_ids", maximum=MAX_PERTURBATION_UNITS)
        if len(pu_ids) < 2 or any(pu_id not in pus or pus[pu_id]["unit_id"] != link["unit_id"] for pu_id in pu_ids):
            raise ValueError(f"{name} requires at least two perturbation units within one declared independent unit")
        arm_ids = {registries["pu_to_arm"][pu_id] for pu_id in pu_ids}
        if len(arm_ids) != 1:
            raise ValueError(f"{name} perturbation units must remain in one structured arm")
        links.append({"link_group_id": link["link_group_id"], "unit_id": link["unit_id"], "perturbation_unit_ids": pu_ids, "design": link["design"]})
    links.sort(key=lambda item: item["link_group_id"])
    return links


def _validate_qc(value: Any, registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    assays = {item["assay_id"]: item for item in registries["assays"]}
    records = []
    for index, qc in enumerate(_registry(value, "qc_records", "qc_id", MAX_QC_RECORDS)):
        name = f"qc_records[{index}]"
        required = {"qc_id", "assay_id", "kind", "cell_type_id", "status", "provenance", "direct_empirical", "direct_measurement", "native_value", "native_unit"}
        _keys(qc, required=required, name=name)
        _text(qc["assay_id"], f"{name}.assay_id")
        _text(qc["kind"], f"{name}.kind")
        _text(qc["cell_type_id"], f"{name}.cell_type_id")
        if qc["assay_id"] not in assays or qc["cell_type_id"] != assays[qc["assay_id"]]["cell_type_id"] or qc["kind"] not in QC_ASSAY_KINDS:
            raise ValueError(f"{name} has an invalid assay, cell type, or QC kind")
        if assays[qc["assay_id"]]["kind"] not in QC_ASSAY_KINDS[qc["kind"]]:
            raise ValueError(f"{name}.kind {qc['kind']} is incompatible with native assay kind {assays[qc['assay_id']]['kind']}")
        if qc["status"] not in ("measured", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        if qc["status"] != "measured" and qc["native_value"] is not None:
            raise ValueError(f"{name}.native_value must be null unless status is measured")
        records.append({
            "qc_id": qc["qc_id"], "assay_id": qc["assay_id"], "kind": qc["kind"], "cell_type_id": qc["cell_type_id"],
            "status": qc["status"], "provenance": _provenance(qc["provenance"], f"{name}.provenance"), **_direct_flags(qc, name),
            "native_value": _native_value(qc["native_value"], f"{name}.native_value"), "native_unit": _text(qc["native_unit"], f"{name}.native_unit", maximum=100),
        })
    records.sort(key=lambda item: item["qc_id"])
    return records


def _validate_observations(value: Any, registries: Mapping[str, Any], links: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    features = {item["feature_id"]: item for item in registries["features"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    pus = {item["perturbation_unit_id"]: item for item in registries["perturbation_units"]}
    batches = {item["batch_id"]: item for item in registries["batches"]}
    links_by_id = {item["link_group_id"]: item for item in links}
    observations = []
    per_unit: dict[str, int] = {}
    required_fields = {
        "observation_id", "domain", "feature_id", "assay_id", "perturbation_unit_id", "arm_id", "cell_type_id", "phase", "time",
        "status", "provenance", "direct_empirical", "direct_measurement", "native_value", "native_unit", "numerator", "denominator", "batch_ids", "link_group_id",
    }
    for index, observation in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        _keys(observation, required=required_fields, name=name)
        domain = _text(observation["domain"], f"{name}.domain")
        for identifier_field in ("feature_id", "assay_id", "perturbation_unit_id", "arm_id", "cell_type_id", "phase", "status"):
            _text(observation[identifier_field], f"{name}.{identifier_field}")
        if observation["link_group_id"] is not None:
            _text(observation["link_group_id"], f"{name}.link_group_id")
        feature = features.get(observation["feature_id"])
        assay = assays.get(observation["assay_id"])
        pu = pus.get(observation["perturbation_unit_id"])
        if domain not in DOMAIN_PHASES or feature is None or assay is None or pu is None:
            raise ValueError(f"{name} references an unsupported domain, feature, assay, or perturbation unit")
        feature_domain_matches = feature["domain"] == domain or (feature["role"] == "physiology_endpoint" and domain in (FUNCTION_DOMAIN, DURABILITY_DOMAIN))
        if not feature_domain_matches or assay["kind"] not in FEATURE_ASSAY_KINDS[feature["role"]]:
            raise ValueError(f"{name} feature domain and assay kind are incompatible")
        unit_id = pu["unit_id"]
        if observation["arm_id"] != registries["pu_to_arm"][observation["perturbation_unit_id"]]:
            raise ValueError(f"{name}.arm_id does not match its perturbation-unit allocation")
        if observation["cell_type_id"] != units[unit_id]["cell_type_id"] or observation["cell_type_id"] != assay["cell_type_id"]:
            raise ValueError(f"{name} cell_type_id must match both independent unit and assay")
        if observation["phase"] not in DOMAIN_PHASES[domain]:
            raise ValueError(f"{name}.phase is invalid for its domain")
        time = _number(observation["time"], f"{name}.time")
        if (observation["phase"] == "baseline" and time != 0) or (observation["phase"] != "baseline" and time <= 0):
            raise ValueError(f"{name}.time must be zero at baseline and positive otherwise")
        if observation["status"] not in ("measured", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        native_value = _native_value(observation["native_value"], f"{name}.native_value")
        if observation["status"] != "measured" and native_value is not None:
            raise ValueError(f"{name}.native_value must be null unless status is measured")
        numerator = _count(observation["numerator"], f"{name}.numerator", nullable=True)
        denominator = _count(observation["denominator"], f"{name}.denominator", nullable=True)
        if feature["role"] in FRACTION_ROLES:
            if (numerator is None) != (denominator is None):
                raise ValueError(f"{name} numerator and denominator must both be null or both be known")
            if numerator is not None and denominator is not None and numerator > denominator:
                raise ValueError(f"{name}.numerator cannot exceed denominator")
        elif numerator is not None or denominator is not None:
            raise ValueError(f"{name} numerator/denominator are reserved for declared fraction/clonal-selection features")
        batch_ids = _ids(observation["batch_ids"], f"{name}.batch_ids", maximum=MAX_BATCHES)
        if any(batch_id not in batches for batch_id in batch_ids):
            raise ValueError(f"{name} references an undeclared batch")
        link_group_id = observation["link_group_id"]
        if link_group_id is not None:
            link = links_by_id.get(link_group_id)
            if domain != TRANSCRIPTION_DOMAIN or link is None or link["unit_id"] != unit_id or observation["perturbation_unit_id"] not in link["perturbation_unit_ids"]:
                raise ValueError(f"{name}.link_group_id is not a valid within-independent-unit multi-omic link")
        per_unit[unit_id] = per_unit.get(unit_id, 0) + 1
        if per_unit[unit_id] > MAX_OBSERVATIONS_PER_UNIT:
            raise ValueError(f"observations for independent unit {unit_id} exceed {MAX_OBSERVATIONS_PER_UNIT}")
        observations.append({
            "observation_id": observation["observation_id"], "domain": domain, "feature_id": observation["feature_id"], "assay_id": observation["assay_id"],
            "perturbation_unit_id": observation["perturbation_unit_id"], "arm_id": observation["arm_id"], "unit_id": unit_id,
            "cell_type_id": observation["cell_type_id"], "phase": observation["phase"], "time": time, "status": observation["status"],
            "provenance": _provenance(observation["provenance"], f"{name}.provenance"), **_direct_flags(observation, name),
            "native_value": native_value, "native_unit": _text(observation["native_unit"], f"{name}.native_unit", maximum=100),
            "numerator": numerator, "denominator": denominator, "batch_ids": batch_ids, "link_group_id": link_group_id,
        })
    observations.sort(key=lambda item: item["observation_id"])
    return observations


def _design(value: Any, name: str) -> dict[str, str]:
    item = _mapping(value, name)
    _keys(item, required={"mode", "description"}, name=name)
    if item["mode"] not in ("parallel_independent", "paired_within_unit"):
        raise ValueError(f"{name}.mode must be parallel_independent or paired_within_unit")
    return {"mode": item["mode"], "description": _text(item["description"], f"{name}.description", maximum=4000)}


def _cell_composition(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(item, required={"method", "status", "provenance", "direct_empirical", "direct_measurement", "description"}, name=name)
    if item["method"] not in ("stratification", "deconvolution", "not_assessed") or item["status"] not in ("measured", "not_assessed", "unevaluable"):
        raise ValueError(f"{name} has unsupported method or status")
    return {
        "method": item["method"], "status": item["status"], "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        **_direct_flags(item, name), "description": _text(item["description"], f"{name}.description", maximum=4000),
    }


def _pathology_record(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(item, required={"status", "provenance", "direct_empirical", "direct_measurement", "organs"}, name=name)
    if item["status"] not in ("measured", "not_assessed", "unevaluable"):
        raise ValueError(f"{name}.status is unsupported")
    organs = []
    for index, organ in enumerate(_sequence(item["organs"], f"{name}.organs")):
        organ_name = f"{name}.organs[{index}]"
        row = _mapping(organ, organ_name)
        _keys(row, required={"organ_id", *OUTCOME_NAMES}, name=organ_name)
        outcomes = {outcome: _nullable_boolean(row[outcome], f"{organ_name}.{outcome}") for outcome in OUTCOME_NAMES}
        if item["status"] != "measured" and any(value is not None for value in outcomes.values()):
            raise ValueError(f"{organ_name} outcomes must be null unless pathology status is measured")
        organs.append({"organ_id": _text(row["organ_id"], f"{organ_name}.organ_id"), **outcomes})
    if len({row["organ_id"] for row in organs}) != len(organs):
        raise ValueError(f"{name}.organs contains duplicate organ IDs")
    organs.sort(key=lambda row: row["organ_id"])
    return {"status": item["status"], "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name), "organs": organs}


def _validate_evidence_ledger(value: Any, registries: Mapping[str, Any]) -> dict[str, Any]:
    raw = _mapping(value, "evidence_ledger")
    expected = {"chromatin_state", "off_target_chromatin_changes", "transcriptional_translational_effects", "lineage_specificity", "oncogenic_outcomes", "tissue_function", "post_withdrawal_durability"}
    _keys(raw, required=expected, name="evidence_ledger")
    arms = {item["arm_id"]: item for item in registries["arms"]}
    features = {item["feature_id"]: item for item in registries["features"]}
    ledger: dict[str, Any] = {}
    common = {"status", "provenance", "design", "treated_arm_ids", "comparator_arm_ids", "limitations"}
    extras = {
        "chromatin_state": {"required_feature_ids", "required_cell_type_ids", "cell_composition_handling"},
        "off_target_chromatin_changes": {"required_feature_ids", "required_cell_type_ids"},
        "transcriptional_translational_effects": {"required_rna_feature_ids", "required_translation_or_protein_feature_ids", "required_cell_type_ids"},
        "lineage_specificity": {"required_feature_ids", "required_cell_type_ids", "cell_composition_handling"},
        "oncogenic_outcomes": {"exposure_duration_time_units", "follow_up_duration_time_units", "pathology", "comparator_scope_description", "hazard_control_description", "animals"},
        "tissue_function": {"endpoint_id", "endpoint_description", "endpoint_prespecified", "exposure_duration_time_units", "follow_up_duration_time_units", "units"},
        "post_withdrawal_durability": {"endpoint_id", "endpoint_description", "endpoint_prespecified", "washout_declared", "washout_duration_time_units", "follow_up_duration_time_units", "schedule", "rebound_definition", "units"},
    }
    for key in sorted(expected):
        name = f"evidence_ledger.{key}"
        entry = _mapping(raw[key], name)
        _keys(entry, required=common | extras[key], name=name)
        normalized: dict[str, Any] = {
            "status": _status(entry["status"], f"{name}.status"), "provenance": _provenance(entry["provenance"], f"{name}.provenance"),
            "design": _design(entry["design"], f"{name}.design"), "limitations": _text(entry["limitations"], f"{name}.limitations", maximum=4000),
        }
        for field, role in (("treated_arm_ids", "treated"), ("comparator_arm_ids", "comparator")):
            ids = _ids(entry[field], f"{name}.{field}", maximum=MAX_ARMS)
            if any(arm_id not in arms or arms[arm_id]["role"] != role for arm_id in ids):
                raise ValueError(f"{name}.{field} references an invalid {role} arm")
            normalized[field] = ids
        if key in ("chromatin_state", "off_target_chromatin_changes", "lineage_specificity"):
            normalized["required_feature_ids"] = _ids(entry["required_feature_ids"], f"{name}.required_feature_ids")
            normalized["required_cell_type_ids"] = _ids(entry["required_cell_type_ids"], f"{name}.required_cell_type_ids")
            if any(feature_id not in features or features[feature_id]["domain"] != {
                "chromatin_state": CHROMATIN_STATE_DOMAIN, "off_target_chromatin_changes": OFF_TARGET_DOMAIN, "lineage_specificity": LINEAGE_DOMAIN,
            }[key] for feature_id in normalized["required_feature_ids"]):
                raise ValueError(f"{name}.required_feature_ids contains a feature from the wrong native domain")
            if key != "off_target_chromatin_changes":
                normalized["cell_composition_handling"] = _cell_composition(entry["cell_composition_handling"], f"{name}.cell_composition_handling")
        elif key == "transcriptional_translational_effects":
            for field, role in (("required_rna_feature_ids", "RNA"), ("required_translation_or_protein_feature_ids", "translation_or_protein")):
                normalized[field] = _ids(entry[field], f"{name}.{field}")
                if any(feature_id not in features or features[feature_id]["role"] != role for feature_id in normalized[field]):
                    raise ValueError(f"{name}.{field} contains an invalid feature role")
            normalized["required_cell_type_ids"] = _ids(entry["required_cell_type_ids"], f"{name}.required_cell_type_ids")
        elif key == "oncogenic_outcomes":
            if normalized["design"]["mode"] != "parallel_independent":
                raise ValueError(f"{name}.design.mode must be parallel_independent because terminal animal cohorts require explicit disjoint treated/comparator allocation")
            normalized["exposure_duration_time_units"] = _number(entry["exposure_duration_time_units"], f"{name}.exposure_duration_time_units", nullable=True)
            normalized["follow_up_duration_time_units"] = _number(entry["follow_up_duration_time_units"], f"{name}.follow_up_duration_time_units", nullable=True)
            pathology = _mapping(entry["pathology"], f"{name}.pathology")
            _keys(pathology, required={"site_specific", "blinded", "required_organ_ids"}, name=f"{name}.pathology")
            normalized["pathology"] = {
                "site_specific": _boolean(pathology["site_specific"], f"{name}.pathology.site_specific"),
                "blinded": _boolean(pathology["blinded"], f"{name}.pathology.blinded"),
                "required_organ_ids": _ids(pathology["required_organ_ids"], f"{name}.pathology.required_organ_ids"),
            }
            normalized["comparator_scope_description"] = _text(entry["comparator_scope_description"], f"{name}.comparator_scope_description", maximum=4000)
            normalized["hazard_control_description"] = _text(entry["hazard_control_description"], f"{name}.hazard_control_description", maximum=4000)
            animals = []
            pus_by_id = {item["perturbation_unit_id"]: item for item in registries["perturbation_units"]}
            raw_animals = _sequence(entry["animals"], f"{name}.animals")
            if len(raw_animals) > MAX_ANIMAL_UNITS:
                raise ValueError(f"{name}.animals exceeds {MAX_ANIMAL_UNITS}")
            seen = set()
            for index, animal in enumerate(raw_animals):
                row_name = f"{name}.animals[{index}]"
                row = _mapping(animal, row_name)
                _keys(row, required={"unit_id", "arm_id", "dosed", "surviving", "early_death", "necropsied", "excluded", "initial", "final"}, name=row_name)
                unit_id = _text(row["unit_id"], f"{row_name}.unit_id")
                arm_id = _text(row["arm_id"], f"{row_name}.arm_id")
                if unit_id in seen:
                    raise ValueError(f"duplicate oncogenic unit_id: {unit_id}")
                seen.add(unit_id)
                arm = arms.get(arm_id)
                arm_unit_ids = set() if arm is None else {pus_by_id[pu_id]["unit_id"] for pu_id in arm["perturbation_unit_ids"]}
                if arm is None or unit_id not in arm_unit_ids:
                    raise ValueError(f"{row_name} unit/arm linkage is invalid")
                record = {"unit_id": unit_id, "arm_id": arm_id}
                for field in ("dosed", "surviving", "early_death", "necropsied", "excluded"):
                    record[field] = _nullable_boolean(row[field], f"{row_name}.{field}")
                record["initial"] = _pathology_record(row["initial"], f"{row_name}.initial")
                record["final"] = _pathology_record(row["final"], f"{row_name}.final")
                animals.append(record)
            animals.sort(key=lambda item: item["unit_id"])
            normalized["animals"] = animals
        elif key == "tissue_function":
            normalized.update({
                "endpoint_id": _text(entry["endpoint_id"], f"{name}.endpoint_id"),
                "endpoint_description": _text(entry["endpoint_description"], f"{name}.endpoint_description", maximum=4000),
                "endpoint_prespecified": _boolean(entry["endpoint_prespecified"], f"{name}.endpoint_prespecified"),
                "exposure_duration_time_units": _number(entry["exposure_duration_time_units"], f"{name}.exposure_duration_time_units", nullable=True),
                "follow_up_duration_time_units": _number(entry["follow_up_duration_time_units"], f"{name}.follow_up_duration_time_units", nullable=True),
            })
            endpoint = features.get(normalized["endpoint_id"])
            if endpoint is None or endpoint["role"] != "physiology_endpoint":
                raise ValueError(f"{name}.endpoint_id must reference a declared physiological endpoint feature")
            rows = []
            raw_units = _sequence(entry["units"], f"{name}.units")
            if len(raw_units) > MAX_FUNCTION_UNITS:
                raise ValueError(f"{name}.units exceeds {MAX_FUNCTION_UNITS}")
            seen = set()
            for index, unit in enumerate(raw_units):
                row_name = f"{name}.units[{index}]"
                row = _mapping(unit, row_name)
                _keys(row, required={"unit_id", "arm_id", "initial_functional", "attrited", "excluded"}, name=row_name)
                unit_id = _text(row["unit_id"], f"{row_name}.unit_id")
                identity = (unit_id, row["arm_id"])
                if identity in seen:
                    raise ValueError(f"duplicate tissue-function unit/arm row: {unit_id}, {row['arm_id']}")
                seen.add(identity)
                rows.append({
                    "unit_id": unit_id, "arm_id": _text(row["arm_id"], f"{row_name}.arm_id"),
                    "initial_functional": _nullable_boolean(row["initial_functional"], f"{row_name}.initial_functional"),
                    "attrited": _nullable_boolean(row["attrited"], f"{row_name}.attrited"),
                    "excluded": _nullable_boolean(row["excluded"], f"{row_name}.excluded"),
                })
            rows.sort(key=lambda item: (item["unit_id"], item["arm_id"]))
            normalized["units"] = rows
        else:
            normalized.update({
                "endpoint_id": _text(entry["endpoint_id"], f"{name}.endpoint_id"),
                "endpoint_description": _text(entry["endpoint_description"], f"{name}.endpoint_description", maximum=4000),
                "endpoint_prespecified": _boolean(entry["endpoint_prespecified"], f"{name}.endpoint_prespecified"),
                "washout_declared": _boolean(entry["washout_declared"], f"{name}.washout_declared"),
                "washout_duration_time_units": _number(entry["washout_duration_time_units"], f"{name}.washout_duration_time_units", nullable=True),
                "follow_up_duration_time_units": _number(entry["follow_up_duration_time_units"], f"{name}.follow_up_duration_time_units", nullable=True),
            })
            schedule = _mapping(entry["schedule"], f"{name}.schedule")
            _keys(schedule, required={"prespecified", "required_times", "final_required_horizon", "description"}, name=f"{name}.schedule")
            required_times = _sequence(schedule["required_times"], f"{name}.schedule.required_times")
            if len(required_times) > 128:
                raise ValueError(f"{name}.schedule.required_times exceeds 128 entries")
            times = [_number(item, f"{name}.schedule.required_times[{index}]", positive=True) for index, item in enumerate(required_times)]
            if len(set(times)) != len(times):
                raise ValueError(f"{name}.schedule.required_times must be distinct")
            normalized["schedule"] = {
                "prespecified": _boolean(schedule["prespecified"], f"{name}.schedule.prespecified"), "required_times": sorted(times),
                "final_required_horizon": _number(schedule["final_required_horizon"], f"{name}.schedule.final_required_horizon", positive=True),
                "description": _text(schedule["description"], f"{name}.schedule.description", maximum=4000),
            }
            rebound = _mapping(entry["rebound_definition"], f"{name}.rebound_definition")
            _keys(rebound, required={"prespecified", "description"}, name=f"{name}.rebound_definition")
            normalized["rebound_definition"] = {"prespecified": _boolean(rebound["prespecified"], f"{name}.rebound_definition.prespecified"), "description": _text(rebound["description"], f"{name}.rebound_definition.description", maximum=4000)}
            rows = []
            raw_units = _sequence(entry["units"], f"{name}.units")
            if len(raw_units) > MAX_FUNCTION_UNITS:
                raise ValueError(f"{name}.units exceeds {MAX_FUNCTION_UNITS}")
            seen = set()
            for index, unit in enumerate(raw_units):
                row_name = f"{name}.units[{index}]"
                row = _mapping(unit, row_name)
                fields = {"unit_id", "arm_id", "initial_functional", "attrited", "excluded", "nonresponse", "rebound", "loss_of_function", "outcomes_inapplicable"}
                _keys(row, required=fields, name=row_name)
                unit_id = _text(row["unit_id"], f"{row_name}.unit_id")
                identity = (unit_id, row["arm_id"])
                if identity in seen:
                    raise ValueError(f"duplicate durability unit/arm row: {unit_id}, {row['arm_id']}")
                seen.add(identity)
                record = {"unit_id": unit_id, "arm_id": _text(row["arm_id"], f"{row_name}.arm_id")}
                for field in fields - {"unit_id", "arm_id"}:
                    record[field] = _nullable_boolean(row[field], f"{row_name}.{field}")
                rows.append(record)
            rows.sort(key=lambda item: (item["unit_id"], item["arm_id"]))
            normalized["units"] = rows
        ledger[key] = normalized
    return ledger


def _occurrence_status(record: Mapping[str, Any], assay: Mapping[str, Any] | None = None) -> str:
    if record["status"] in ("not_assessed", "unevaluable"):
        return record["status"]
    kind = record["provenance"]["record_kind"]
    if kind == "synthetic":
        return "synthetic_declared"
    if kind in ("derived", "model"):
        return "inferred_only"
    if not record["direct_empirical"] or not record["direct_measurement"]:
        return "inferred_only"
    if assay is not None and (
        assay["provenance"]["record_kind"] != "measured" or not assay["direct_empirical"] or not assay["direct_measurement"]
    ):
        return "inferred_only"
    if "native_value" in record and record["native_value"] is None:
        return "insufficient"
    return "measured_declared"


def _base_gate_state(entry: Mapping[str, Any], label: str, root_kind: str) -> tuple[list[str], str | None]:
    reasons = []
    kind = root_kind if root_kind != "measured" else entry["provenance"]["record_kind"]
    if kind != "measured":
        reasons.append(f"{label} has {kind} dataset or domain provenance; it cannot satisfy a direct measured empirical gate.")
    if entry["status"] == "not_assessed":
        reasons.append(f"{label} is not_assessed; missing evidence is not complete.")
    elif entry["status"] == "insufficient":
        reasons.append(f"{label} is declared insufficient; attempted weak evidence is not complete.")
    if entry["status"] in ("not_assessed", "insufficient"):
        status = entry["status"]
    elif kind == "synthetic":
        status = "synthetic_only"
    elif kind in ("derived", "model"):
        status = "inferred_only"
    else:
        status = None
    return reasons, status


def _make_gate(domain: str, entry: Mapping[str, Any], label: str, root_kind: str, reasons: list[str], occurrence_statuses: Sequence[str], **extra: Any) -> dict[str, Any]:
    base_reasons, status = _base_gate_state(entry, label, root_kind)
    reasons = list(dict.fromkeys(base_reasons + reasons))
    if not reasons and not occurrence_statuses:
        reasons.append(f"{label} has no direct measured required occurrences.")
    if not reasons and any(item != "measured_declared" for item in occurrence_statuses):
        reasons.append(f"{label} contains nonmeasured required occurrences; every contributing occurrence must be direct measured.")
    if len(reasons) > MAX_BLOCKING_REASONS:
        raise ValueError(f"{label} exceeds the graph-wide blocking-reason budget of {MAX_BLOCKING_REASONS}")
    if status is None:
        if any(item == "synthetic_declared" for item in occurrence_statuses):
            status = "synthetic_only"
        elif any(item == "inferred_only" for item in occurrence_statuses):
            status = "inferred_only"
        elif reasons or any(item != "measured_declared" for item in occurrence_statuses):
            status = "insufficient"
        else:
            status = "measured_complete_for_research_evidence"
    gate_passed = not reasons and status == "measured_complete_for_research_evidence" and bool(occurrence_statuses) and all(item == "measured_declared" for item in occurrence_statuses)
    if gate_passed and status != "measured_complete_for_research_evidence":
        raise AssertionError("internal gate status/boolean contradiction")
    return {
        "domain": domain, "evidence_status": status, "gate_passed_for_research_evidence": gate_passed,
        "blocking_reasons": reasons, **extra,
    }


def _arm_maps(registries: Mapping[str, Any]) -> tuple[dict[str, Mapping[str, Any]], dict[str, set[str]]]:
    arms = {item["arm_id"]: item for item in registries["arms"]}
    pus = {item["perturbation_unit_id"]: item for item in registries["perturbation_units"]}
    arm_units = {
        arm["arm_id"]: {pus[pu_id]["unit_id"] for pu_id in arm["perturbation_unit_ids"]}
        for arm in registries["arms"]
    }
    return arms, arm_units


def _unit_provenance_accounting(domain: str, entry: Mapping[str, Any], registries: Mapping[str, Any]) -> dict[str, Any]:
    """Propagate each contributing biological unit's provenance into its native domain."""
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    _, arm_units = _arm_maps(registries)
    reasons = []
    statuses = []
    assessments = []
    for arm_id in sorted(entry["treated_arm_ids"] + entry["comparator_arm_ids"]):
        measured_units = set()
        for unit_id in sorted(arm_units[arm_id]):
            kind = units[unit_id]["provenance"]["record_kind"]
            status = "measured_declared" if kind == "measured" else "synthetic_declared" if kind == "synthetic" else "inferred_only"
            statuses.append(status)
            assessments.append({"domain": domain, "unit_id": unit_id, "arm_id": arm_id, "empirical_status": status, "record_kind": kind})
            if kind == "measured":
                measured_units.add(unit_id)
            else:
                reasons.append(f"{domain} independent unit {unit_id} in arm {arm_id} has {kind} provenance; contributing units must be measured and observation-direct.")
        if len(measured_units) < 2:
            reasons.append(f"{domain} arm {arm_id} has fewer than two measured-provenance independent units; observations cannot launder unit provenance.")
    return {"reasons": reasons, "statuses": statuses, "assessments": assessments}


def _design_reasons(entry: Mapping[str, Any], arms: Mapping[str, Any], arm_units: Mapping[str, set[str]], label: str) -> list[str]:
    reasons = []
    treated = entry["treated_arm_ids"]
    comparators = entry["comparator_arm_ids"]
    if not treated or not comparators:
        reasons.append(f"{label} requires structured treated and comparator arms; a comparator text label alone cannot pass.")
    for arm_id in treated + comparators:
        if len(arm_units[arm_id]) < 2:
            reasons.append(f"{label} arm {arm_id} has fewer than two independent units; technical replicates do not increase n.")
    for treated_id in treated:
        for comparator_id in comparators:
            treated_units = arm_units[treated_id]
            comparator_units = arm_units[comparator_id]
            if entry["design"]["mode"] == "parallel_independent" and treated_units & comparator_units:
                reasons.append(f"{label} parallel arms {treated_id} and {comparator_id} overlap independent-unit allocation.")
            if entry["design"]["mode"] == "paired_within_unit" and treated_units != comparator_units:
                reasons.append(f"{label} paired arms {treated_id} and {comparator_id} do not have identical within-unit allocation.")
    return reasons


def _gap_payload(gaps: list[dict[str, Any]]) -> dict[str, Any]:
    gaps.sort(key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")))
    return {"gap_count": len(gaps), "gaps": gaps[:MAX_GAPS_RETAINED], "gaps_truncated": len(gaps) > MAX_GAPS_RETAINED}


def _coverage(
    domain: str,
    entry: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    registries: Mapping[str, Any],
    feature_ids: Sequence[str],
    cell_type_ids: Sequence[str],
    phases: Sequence[str],
    *,
    required_units: Mapping[tuple[str, str], set[str]] | None = None,
) -> tuple[list[str], list[dict[str, Any]], dict[str, int]]:
    arms, arm_units = _arm_maps(registries)
    del arms
    reasons = []
    gaps = []
    counts = {"required_combinations": 0, "complete_combinations": 0, "direct_measured_occurrences": 0}
    domain_observations = [item for item in observations if item["domain"] == domain]
    counts["direct_measured_occurrences"] = sum(assessments[item["observation_id"]] == "measured_declared" for item in domain_observations)
    for feature_id in sorted(feature_ids):
        for cell_type_id in sorted(cell_type_ids):
            for arm_id in sorted(entry["treated_arm_ids"] + entry["comparator_arm_ids"]):
                for phase in phases:
                    units = set(arm_units[arm_id]) if required_units is None else set(required_units.get((arm_id, phase), set()))
                    if not units:
                        continue
                    counts["required_combinations"] += 1
                    records = [item for item in domain_observations if (
                        item["feature_id"] == feature_id and item["cell_type_id"] == cell_type_id and item["arm_id"] == arm_id and item["phase"] == phase
                    )]
                    direct_units = {item["unit_id"] for item in records if assessments[item["observation_id"]] == "measured_declared"}
                    nonmeasured_ids = [item["observation_id"] for item in records if assessments[item["observation_id"]] != "measured_declared"]
                    missing_units = sorted(units - direct_units)
                    if not records or nonmeasured_ids or missing_units:
                        gaps.append({
                            "feature_id": feature_id, "cell_type_id": cell_type_id, "arm_id": arm_id, "phase": phase,
                            "missing_direct_unit_ids": missing_units, "nonmeasured_observation_ids": sorted(nonmeasured_ids),
                            "reason": "missing_or_nonmeasured_required_occurrence",
                        })
                        reasons.append(f"{domain} requires direct measured {phase} coverage for feature {feature_id}, cell type {cell_type_id}, arm {arm_id}, and every required independent unit.")
                        if len(reasons) > MAX_BLOCKING_REASONS:
                            raise ValueError(f"{domain} exceeds the graph-wide blocking-reason budget of {MAX_BLOCKING_REASONS}")
                    else:
                        counts["complete_combinations"] += 1
    return reasons, gaps, counts


def _batch_reasons(domain: str, observations: Sequence[Mapping[str, Any]], assessments: Mapping[str, str], registries: Mapping[str, Any], entry: Mapping[str, Any]) -> list[str]:
    if domain not in MOLECULAR_DOMAINS:
        return []
    reasons = []
    batches = {item["batch_id"]: item for item in registries["batches"]}
    arms = {item["arm_id"]: item for item in registries["arms"]}
    records = [item for item in observations if item["domain"] == domain and assessments[item["observation_id"]] == "measured_declared"]
    for role in ("culture", "sequencing"):
        missing = [item["observation_id"] for item in records if not any(batches[batch_id]["role"] == role for batch_id in item["batch_ids"])]
        if missing:
            reasons.append(f"{domain} lacks declared {role} batch assignments on direct molecular observations: {', '.join(sorted(missing))}.")
    # Never aggregate away a confounded treated arm behind another treated arm
    # that happens to share batches with a comparator.
    for treated_id in sorted(entry["treated_arm_ids"]):
        treated = [item for item in records if item["arm_id"] == treated_id]
        for comparator_id in sorted(entry["comparator_arm_ids"]):
            comparators = [item for item in records if item["arm_id"] == comparator_id]
            roles = sorted({batches[batch_id]["role"] for item in treated + comparators for batch_id in item["batch_ids"]})
            for role in roles:
                left = {batch_id for item in treated for batch_id in item["batch_ids"] if batches[batch_id]["role"] == role}
                right = {batch_id for item in comparators for batch_id in item["batch_ids"] if batches[batch_id]["role"] == role}
                if left and right and left.isdisjoint(right):
                    reasons.append(f"{domain} treated arm {treated_id} versus comparator arm {comparator_id} has perfectly confounded {role} batches; another treated arm or matched culture batch cannot cancel this role.")
            if arms[comparator_id]["comparator_kind"] in ("mock", "vehicle"):
                for role in ("culture", "sequencing"):
                    left = {batch_id for item in treated for batch_id in item["batch_ids"] if batches[batch_id]["role"] == role}
                    right = {batch_id for item in comparators for batch_id in item["batch_ids"] if batches[batch_id]["role"] == role}
                    if not left & right:
                        reasons.append(f"{domain} mock/vehicle comparator {comparator_id} is not same-{role}-batch matched to treated arm {treated_id}.")
    return reasons


def _qc_reasons(domain: str, cell_type_ids: Sequence[str], qc_records: Sequence[Mapping[str, Any]], assays: Mapping[str, Any], required_kinds: set[str]) -> tuple[list[str], list[str]]:
    reasons = []
    statuses = []
    for cell_type_id in sorted(cell_type_ids):
        for kind in sorted(required_kinds):
            records = [item for item in qc_records if item["cell_type_id"] == cell_type_id and item["kind"] == kind]
            if not records:
                reasons.append(f"{domain} lacks required {kind} QC for cell type {cell_type_id}.")
                statuses.append("not_assessed")
                continue
            for record in records:
                status = _occurrence_status(record, assays[record["assay_id"]])
                statuses.append(status)
                if status != "measured_declared":
                    reasons.append(f"{domain} QC {record['qc_id']} ({kind}, {cell_type_id}) is {status}, not a direct measured occurrence.")
    return reasons, statuses


def _cell_composition_reasons(domain: str, declaration: Mapping[str, Any]) -> tuple[list[str], str]:
    status = _occurrence_status({"status": declaration["status"], "provenance": declaration["provenance"], "direct_empirical": declaration["direct_empirical"], "direct_measurement": declaration["direct_measurement"]})
    reasons = []
    if declaration["method"] not in ("stratification", "deconvolution") or status != "measured_declared":
        reasons.append(f"{domain} lacks direct measured cell-composition stratification or deconvolution handling.")
    return reasons, status


def _feature_role_reasons(domain: str, required_ids: Sequence[str], features: Mapping[str, Any], required_roles: set[str]) -> list[str]:
    roles = {features[feature_id]["role"] for feature_id in required_ids}
    missing = sorted(required_roles - roles)
    return [f"{domain} required feature registry is missing role(s): {', '.join(missing)}."] if missing else []


def _summary_base(domain: str, observations: Sequence[Mapping[str, Any]], assessments: Mapping[str, str], registries: Mapping[str, Any], entry: Mapping[str, Any], gaps: Sequence[Mapping[str, Any]], counts: Mapping[str, int]) -> dict[str, Any]:
    _, arm_units = _arm_maps(registries)
    unit_kinds = {item["unit_id"]: item["provenance"]["record_kind"] for item in registries["independent_units"]}
    arm_ids = sorted(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
    domain_observations = [item for item in observations if item["domain"] == domain]
    status_counts = {status: sum(assessments[item["observation_id"]] == status for item in domain_observations) for status in ("measured_declared", "synthetic_declared", "inferred_only", "not_assessed", "unevaluable", "insufficient")}
    return {
        "domain": domain,
        "independent_unit_count": len(set().union(*(arm_units[arm_id] for arm_id in arm_ids))) if arm_ids else 0,
        "arm_accounting": [
            {"arm_id": arm_id, "independent_unit_count": len(arm_units[arm_id]), "measured_independent_unit_count": sum(unit_kinds[unit_id] == "measured" for unit_id in arm_units[arm_id]), "perturbation_unit_count": len(next(item for item in registries["arms"] if item["arm_id"] == arm_id)["perturbation_unit_ids"])}
            for arm_id in arm_ids
        ],
        "observation_count": len(domain_observations),
        "occurrence_status_counts": status_counts,
        "required_combination_count": counts.get("required_combinations", 0),
        "complete_combination_count": counts.get("complete_combinations", 0),
        **_gap_payload(list(gaps)),
    }


def _molecular_gate(domain: str, ledger_key: str, root_kind: str, document: Mapping[str, Any], registries: Mapping[str, Any], observations: Sequence[Mapping[str, Any]], assessments: Mapping[str, str], qc_records: Sequence[Mapping[str, Any]], unit_accounting: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    entry = document["evidence_ledger"][ledger_key]
    features = {item["feature_id"]: item for item in registries["features"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    reasons = _design_reasons(entry, *_arm_maps(registries), domain)
    reasons.extend(unit_accounting["reasons"])
    if domain == TRANSCRIPTION_DOMAIN:
        rna_ids = entry["required_rna_feature_ids"]
        protein_ids = entry["required_translation_or_protein_feature_ids"]
        if not rna_ids:
            reasons.append(f"{domain} requires a nonempty RNA feature registry; RNA evidence cannot be inferred absent a declared layer.")
        if not protein_ids:
            reasons.append(f"{domain} requires a nonempty translation_or_protein feature registry; RNA-only evidence cannot satisfy the full domain.")
        feature_ids = sorted(set(rna_ids + protein_ids))
    else:
        feature_ids = entry["required_feature_ids"]
    cell_type_ids = entry["required_cell_type_ids"]
    if not feature_ids:
        reasons.append(f"{domain} has no required native feature registry entries.")
    if not cell_type_ids:
        reasons.append(f"{domain} has no declared relevant cell types.")
    phases = sorted(DOMAIN_PHASES[domain], key=("baseline", "intervention", "final", "post_withdrawal").index)
    coverage_reasons, gaps, counts = _coverage(domain, entry, observations, assessments, registries, feature_ids, cell_type_ids, phases)
    reasons.extend(coverage_reasons)
    domain_observations = [item for item in observations if item["domain"] == domain]
    occurrence_statuses = [assessments[item["observation_id"]] for item in domain_observations]
    occurrence_statuses.extend(unit_accounting["statuses"])
    for item in domain_observations:
        status = assessments[item["observation_id"]]
        if status != "measured_declared":
            reasons.append(f"{domain} observation {item['observation_id']} is {status}; a measured assay/root cannot launder nonmeasured observations.")
        feature = features[item["feature_id"]]
        if feature["role"] in FRACTION_ROLES and (item["numerator"] is None or item["denominator"] in (None, 0)):
            reasons.append(f"{domain} observation {item['observation_id']} lacks a known positive assessed denominator and numerator.")
    reasons.extend(_batch_reasons(domain, observations, assessments, registries, entry))
    if domain == CHROMATIN_STATE_DOMAIN:
        reasons.extend(_feature_role_reasons(domain, feature_ids, features, CHROMATIN_ROLES))
        qc_reasons, qc_statuses = _qc_reasons(domain, cell_type_ids, qc_records, assays, {"TSS_enrichment", "FRiP", "nucleosomal_periodicity", "mitochondrial_fraction"})
        reasons.extend(qc_reasons)
        occurrence_statuses.extend(qc_statuses)
        composition_reasons, composition_status = _cell_composition_reasons(domain, entry["cell_composition_handling"])
        reasons.extend(composition_reasons)
        occurrence_statuses.append(composition_status)
        comparator_kinds = {item["comparator_kind"] for item in registries["arms"] if item["arm_id"] in entry["comparator_arm_ids"]}
        if not comparator_kinds & {"mock", "vehicle"}:
            reasons.append(f"{domain} lacks a same-batch mock/vehicle comparator arm.")
        if not comparator_kinds & {"failed_reprogramming", "catalytically_inactive"}:
            reasons.append(f"{domain} lacks failed-reprogramming or catalytically inactive comparator coverage.")
    elif domain == OFF_TARGET_DOMAIN:
        if entry["status"] == "sufficient_for_research_evidence" and any(item["arm_id"] in entry["comparator_arm_ids"] and item["comparator_kind"] not in ("mock", "vehicle", "matched_control") for item in registries["arms"]):
            reasons.append(f"{domain} requires mock, vehicle, or matched-control comparator observations; hazard control cannot substitute.")
        if any(features[feature_id]["role"] != "off_target_locus" for feature_id in feature_ids):
            reasons.append(f"{domain} on-target or sequence-level-only features cannot satisfy the separate off-target locus registry requirement.")
        reasons.extend(_feature_role_reasons(domain, feature_ids, features, {"off_target_locus"}))
        qc_reasons, qc_statuses = _qc_reasons(domain, cell_type_ids, qc_records, assays, {"off_target_coverage_qc"})
        reasons.extend(qc_reasons)
        occurrence_statuses.extend(qc_statuses)
    elif domain == LINEAGE_DOMAIN:
        reasons.extend(_feature_role_reasons(domain, feature_ids, features, LINEAGE_ROLES))
        if entry["status"] == "sufficient_for_research_evidence" and not any(item["arm_id"] in entry["comparator_arm_ids"] and item["comparator_kind"] == "matched_control" for item in registries["arms"]):
            reasons.append(f"{domain} requires matched-control observations; a matched text label alone is insufficient.")
        composition_reasons, composition_status = _cell_composition_reasons(domain, entry["cell_composition_handling"])
        reasons.extend(composition_reasons)
        occurrence_statuses.append(composition_status)
    subgates = {}
    if domain == TRANSCRIPTION_DOMAIN:
        if entry["status"] == "sufficient_for_research_evidence" and any(item["arm_id"] in entry["comparator_arm_ids"] and item["comparator_kind"] not in ("mock", "vehicle", "matched_control") for item in registries["arms"]):
            reasons.append(f"{domain} requires mock, vehicle, or matched-control comparator observations; hazard control cannot substitute.")
        layers = {"rna": ("RNA", rna_ids), "translation_or_protein": ("translation_or_protein", protein_ids)}
        by_pu: dict[tuple[str, str, str], set[str]] = {}
        by_group: dict[tuple[str, str, str], set[str]] = {}
        for item in domain_observations:
            layer = features[item["feature_id"]]["role"]
            by_pu.setdefault((item["perturbation_unit_id"], item["arm_id"], item["phase"]), set()).add(layer)
            if item["link_group_id"] is not None:
                by_group.setdefault((item["link_group_id"], item["arm_id"], item["phase"]), set()).add(layer)
        for item in domain_observations:
            layer = features[item["feature_id"]]["role"]
            other = "translation_or_protein" if layer == "RNA" else "RNA"
            linked = other in by_pu.get((item["perturbation_unit_id"], item["arm_id"], item["phase"]), set())
            if item["link_group_id"] is not None:
                linked = linked or other in by_group.get((item["link_group_id"], item["arm_id"], item["phase"]), set())
            if not linked:
                reasons.append(f"{domain} observation {item['observation_id']} is not linked to the other layer by a common perturbation unit or valid within-independent-unit pairing.")
        for subgate_name, (_, ids) in layers.items():
            sub_reasons = _design_reasons(entry, *_arm_maps(registries), f"{domain}.{subgate_name}")
            if not ids:
                sub_reasons.append(f"{domain}.{subgate_name} has no required features.")
            sub_coverage_reasons, sub_gaps, sub_counts = _coverage(domain, entry, observations, assessments, registries, ids, cell_type_ids, phases)
            sub_reasons.extend(sub_coverage_reasons)
            sub_statuses = [assessments[item["observation_id"]] for item in domain_observations if item["feature_id"] in ids]
            sub_statuses.extend(unit_accounting["statuses"])
            subgates[subgate_name] = {
                "gate": _make_gate(domain, entry, f"{domain}.{subgate_name}", root_kind, sub_reasons, sub_statuses),
                **_gap_payload(sub_gaps), "required_combination_count": sub_counts["required_combinations"],
            }
    summary = _summary_base(domain, observations, assessments, registries, entry, gaps, counts)
    if subgates:
        summary["subgates"] = subgates
    gate = _make_gate(domain, entry, domain, root_kind, reasons, occurrence_statuses, subgates={name: item["gate"] for name, item in subgates.items()} if subgates else {})
    return gate, summary


def _pathology_accounting(entry: Mapping[str, Any], registries: Mapping[str, Any], root_kind: str, unit_accounting: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    domain = ONCOGENIC_DOMAIN
    reasons = _design_reasons(entry, *_arm_maps(registries), domain)
    reasons.extend(unit_accounting["reasons"])
    animals = entry["animals"]
    _, arm_units = _arm_maps(registries)
    required_pairs = {(unit_id, arm_id) for arm_id in entry["treated_arm_ids"] + entry["comparator_arm_ids"] for unit_id in arm_units[arm_id]}
    row_pairs = {(row["unit_id"], row["arm_id"]) for row in animals}
    missing_pairs = sorted(required_pairs - row_pairs)
    unexpected_pairs = sorted(row_pairs - required_pairs)
    if missing_pairs or unexpected_pairs:
        reasons.append("Oncogenic ITT (unit_id, arm_id) rows must exactly equal structured arm allocation; omitted or substituted rows cannot be replaced by another animal.")
    accounting = {field: sum(row[field] is True for row in animals) for field in ("dosed", "surviving", "early_death", "necropsied", "excluded")}
    accounting.update({
        "enrolled": len(animals), "structured_arm_allocation_count": len(required_pairs),
        "missing_itt_unit_arm_row_count": len(missing_pairs), "unexpected_itt_unit_arm_row_count": len(unexpected_pairs),
        "early_deaths": sum(row["early_death"] is True for row in animals),
        "non_excluded_dosed": sum(row["dosed"] is True and row["excluded"] is False for row in animals),
        "non_excluded_dosed_and_necropsied": sum(row["dosed"] is True and row["excluded"] is False and row["necropsied"] is True for row in animals),
        "non_excluded_and_necropsied": sum(row["excluded"] is False and row["necropsied"] is True for row in animals),
        "unclassified_terminal_disposition_unit_count": sum(not any(row[field] is True for field in ("surviving", "early_death", "excluded")) for row in animals),
        "unknown_disposition_unit_count": sum(any(row[field] is None for field in ("dosed", "surviving", "early_death", "necropsied", "excluded")) for row in animals),
    })
    required_organs = set(entry["pathology"]["required_organ_ids"])
    occurrence_statuses = list(unit_accounting["statuses"])
    gaps = []
    final_coverage_by_arm = {arm_id: set() for arm_id in entry["treated_arm_ids"] + entry["comparator_arm_ids"]}
    for row in animals:
        terminal_count = sum(row[field] is True for field in ("surviving", "early_death", "excluded"))
        if terminal_count != 1:
            reasons.append(f"Oncogenic unit {row['unit_id']} lacks exactly one surviving, early-death, or excluded terminal disposition.")
        if row["necropsied"] is True and row["excluded"] is True:
            reasons.append(f"Oncogenic unit {row['unit_id']} cannot be both necropsied and excluded.")
        initial_has_values = any(organ[outcome] is not None for organ in row["initial"]["organs"] for outcome in OUTCOME_NAMES)
        final_has_values = any(organ[outcome] is not None for organ in row["final"]["organs"] for outcome in OUTCOME_NAMES)
        if row["dosed"] is not True and initial_has_values:
            reasons.append(f"Oncogenic unit {row['unit_id']} initial outcomes must be null for non-dosed or unknown-dosed rows.")
        if (row["excluded"] is True or row["necropsied"] is not True) and final_has_values:
            reasons.append(f"Oncogenic unit {row['unit_id']} final outcomes must be null for excluded or non-necropsied rows.")
        for period in ("initial", "final"):
            record = row[period]
            status = _occurrence_status(record)
            applicable = row["dosed"] is True if period == "initial" else row["excluded"] is False
            if applicable:
                occurrence_statuses.append(status)
            by_organ = {organ["organ_id"]: organ for organ in record["organs"]}
            missing_organs = sorted(required_organs - by_organ.keys())
            unknown = []
            for organ_id in sorted(required_organs & by_organ.keys()):
                unknown.extend(f"{organ_id}.{outcome}" for outcome in OUTCOME_NAMES if by_organ[organ_id][outcome] is None)
            complete = status == "measured_declared" and not missing_organs and not unknown
            if period == "final" and applicable and complete and row["necropsied"] is True:
                final_coverage_by_arm[row["arm_id"]].add(row["unit_id"])
            if applicable and (not complete or (period == "final" and row["necropsied"] is not True)):
                gaps.append({"unit_id": row["unit_id"], "period": period, "missing_organ_ids": missing_organs, "unknown_outcomes": unknown, "status": status})
                scope = "initial dosed" if period == "initial" else "final non-excluded required treated/comparator/hazard"
                reasons.append(f"Oncogenic unit {row['unit_id']} lacks complete direct measured {scope} blinded multi-organ pathology.")
        if row["early_death"] is True and row["necropsied"] is not True:
            reasons.append(f"Early-death oncogenic unit {row['unit_id']} was not retained for necropsy/pathology.")
    if not animals:
        reasons.append("Oncogenic evidence requires row-derived ITT animal cohort accounting.")
    if not entry["exposure_duration_time_units"] or not entry["follow_up_duration_time_units"]:
        reasons.append("Oncogenic evidence requires positive exposure and follow-up durations.")
    if accounting["non_excluded_and_necropsied"] != sum(row["excluded"] is False for row in animals):
        reasons.append("Every non-excluded required treated/comparator/hazard animal, dosed or not, requires final necropsy and pathology coverage.")
    if accounting["enrolled"] != accounting["surviving"] + accounting["early_deaths"] + accounting["excluded"]:
        reasons.append("Enrolled units do not equal surviving plus early-death plus excluded units.")
    if accounting["unknown_disposition_unit_count"]:
        reasons.append("Oncogenic disposition fields contain unknown null values.")
    if not entry["pathology"]["site_specific"] or not entry["pathology"]["blinded"] or not required_organs:
        reasons.append("Oncogenic completeness requires blinded site-specific multi-organ pathology with a required organ registry.")
    comparator_kinds = {item["comparator_kind"] for item in registries["arms"] if item["arm_id"] in entry["comparator_arm_ids"]}
    if not comparator_kinds & {"matched_control", "hazard_control"}:
        reasons.append("Oncogenic evidence lacks scoped matched-comparator or hazard-control arms.")
    for arm_id, covered_units in final_coverage_by_arm.items():
        if len(covered_units) < 2:
            reasons.append(f"Oncogenic required arm {arm_id} has fewer than two non-excluded independent units with complete final blinded multi-organ pathology.")
    treated_units = set().union(*(arm_units[arm_id] for arm_id in entry["treated_arm_ids"])) if entry["treated_arm_ids"] else set()
    treated_final = {row["unit_id"] for row in animals if row["unit_id"] in treated_units and row["excluded"] is False and row["necropsied"] is True}
    if len(treated_final) < 2:
        reasons.append("Fewer than two non-excluded treated independent units have final necropsy coverage.")
    summary = {
        "animal_accounting": accounting, "initial_denominator": accounting["dosed"], "final_denominator": accounting["non_excluded_and_necropsied"],
        "final_dosed_denominator": accounting["non_excluded_dosed_and_necropsied"], "treated_final_necropsied_unit_count": len(treated_final),
        "final_coverage_by_arm": {arm_id: len(covered_units) for arm_id, covered_units in sorted(final_coverage_by_arm.items())},
        "missing_itt_unit_arm_rows": [{"unit_id": unit_id, "arm_id": arm_id} for unit_id, arm_id in missing_pairs],
        "unexpected_itt_unit_arm_rows": [{"unit_id": unit_id, "arm_id": arm_id} for unit_id, arm_id in unexpected_pairs],
        **_gap_payload(gaps),
    }
    gate = _make_gate(domain, entry, domain, root_kind, reasons, occurrence_statuses)
    return gate, summary, occurrence_statuses


def _function_and_durability(root_kind: str, registries: Mapping[str, Any], observations: Sequence[Mapping[str, Any]], assessments: Mapping[str, str], function: Mapping[str, Any], durability: Mapping[str, Any], unit_accounting_by_domain: Mapping[str, Mapping[str, Any]]) -> dict[str, tuple[dict[str, Any], dict[str, Any], list[str]]]:
    results = {}
    arms, arm_units = _arm_maps(registries)
    del arms
    for domain, entry in ((FUNCTION_DOMAIN, function), (DURABILITY_DOMAIN, durability)):
        reasons = _design_reasons(entry, *_arm_maps(registries), domain)
        reasons.extend(unit_accounting_by_domain[domain]["reasons"])
        domain_observations = [item for item in observations if item["domain"] == domain]
        statuses = [assessments[item["observation_id"]] for item in domain_observations]
        statuses.extend(unit_accounting_by_domain[domain]["statuses"])
        for item in domain_observations:
            if assessments[item["observation_id"]] != "measured_declared":
                reasons.append(f"{domain} observation {item['observation_id']} is not direct measured native physiology.")
        rows = entry["units"]
        by_pair = {(row["unit_id"], row["arm_id"]): row for row in rows}
        declared_units = set().union(*(arm_units[arm_id] for arm_id in entry["treated_arm_ids"] + entry["comparator_arm_ids"])) if entry["treated_arm_ids"] + entry["comparator_arm_ids"] else set()
        declared_pairs = {(unit_id, arm_id) for arm_id in entry["treated_arm_ids"] + entry["comparator_arm_ids"] for unit_id in arm_units[arm_id]}
        if set(by_pair) != declared_pairs:
            reasons.append(f"{domain} row-derived ITT unit/arm accounting does not reconcile the structured arm allocation; paired units still count once per arm.")
        if entry["status"] == "sufficient_for_research_evidence" and any(item["arm_id"] in entry["comparator_arm_ids"] and item["comparator_kind"] != "matched_control" for item in registries["arms"]):
            reasons.append(f"{domain} requires matched-control comparator observations, not a comparator label alone.")
        if any(row["arm_id"] not in entry["treated_arm_ids"] + entry["comparator_arm_ids"] or row["unit_id"] not in arm_units.get(row["arm_id"], set()) for row in rows):
            reasons.append(f"{domain} contains a unit/arm linkage outside its structured design.")
        if not entry["endpoint_prespecified"]:
            reasons.append(f"{domain} physiological endpoint is not prespecified.")
        if domain == FUNCTION_DOMAIN:
            exposure = entry["exposure_duration_time_units"]
            follow_up = entry["follow_up_duration_time_units"]
            if not exposure or not follow_up:
                reasons.append("Tissue function requires positive exposure and follow-up durations.")
            if exposure is not None and follow_up is not None and exposure > follow_up:
                reasons.append("Tissue-function exposure duration cannot exceed the declared final follow-up horizon.")
            for item in domain_observations:
                if follow_up is not None and item["time"] > follow_up:
                    reasons.append(f"Tissue-function observation {item['observation_id']} exceeds the declared follow-up window.")
                if item["phase"] == "final" and item["time"] != follow_up:
                    reasons.append(f"Tissue-function final observation {item['observation_id']} must occur at the declared final follow-up horizon, not merely at an arbitrary time.")
                if exposure is not None and item["phase"] == "final" and item["time"] < exposure:
                    reasons.append(f"Tissue-function final observation {item['observation_id']} precedes the declared exposure duration.")
        else:
            if entry["endpoint_id"] != function["endpoint_id"] or entry["endpoint_description"] != function["endpoint_description"]:
                reasons.append("Durability endpoint identity/description does not exactly match tissue function.")
            if not entry["washout_declared"] or not entry["washout_duration_time_units"] or not entry["follow_up_duration_time_units"]:
                reasons.append("Durability requires declared washout, a positive washout duration, and positive follow-up duration.")
            washout_end_dec = None
            if function["follow_up_duration_time_units"] is not None and entry["washout_duration_time_units"] is not None:
                washout_end_dec = (
                    _empirical_core.to_exact_decimal(function["follow_up_duration_time_units"])
                    + _empirical_core.to_exact_decimal(entry["washout_duration_time_units"])
                )
                if entry["follow_up_duration_time_units"] is not None and not _empirical_core.decimal_ge_gap(
                    entry["follow_up_duration_time_units"],
                    function["follow_up_duration_time_units"],
                    entry["washout_duration_time_units"],
                ):
                    reasons.append("Durability follow-up must extend beyond the function final horizon plus positive washout duration.")
            schedule = entry["schedule"]
            if not schedule["prespecified"] or not entry["rebound_definition"]["prespecified"] or not schedule["required_times"]:
                reasons.append("Durability schedule, horizon, and rebound definition must be prespecified.")
            if schedule["final_required_horizon"] not in schedule["required_times"]:
                reasons.append("The declared final required horizon is absent from the prespecified schedule.")
            if entry["follow_up_duration_time_units"] is not None and schedule["final_required_horizon"] > entry["follow_up_duration_time_units"]:
                reasons.append("The final required horizon exceeds declared follow-up.")
            if entry["follow_up_duration_time_units"] is not None and any(time > entry["follow_up_duration_time_units"] for time in schedule["required_times"]):
                reasons.append("One or more prespecified durability schedule times exceed declared follow-up.")
            if washout_end_dec is not None and any(_empirical_core.to_exact_decimal(time) < washout_end_dec for time in schedule["required_times"]):
                reasons.append("Every prespecified durability time must be at or after the function final horizon plus declared washout duration.")
            if set(by_pair) != {(row["unit_id"], row["arm_id"]) for row in function["units"]}:
                reasons.append("Durability and tissue-function ITT unit/arm cohorts do not match.")
        gaps = []
        accounting_rows = []
        required_units: dict[tuple[str, str], set[str]] = {}
        for arm_id in entry["treated_arm_ids"] + entry["comparator_arm_ids"]:
            arm_rows = [row for row in rows if row["arm_id"] == arm_id]
            baseline_units = set(arm_units[arm_id])
            final_units = {row["unit_id"] for row in arm_rows if row["attrited"] is not True and row["excluded"] is not True}
            required_units[(arm_id, "baseline" if domain == FUNCTION_DOMAIN else "post_withdrawal")] = baseline_units if domain == FUNCTION_DOMAIN else set()
            if domain == FUNCTION_DOMAIN:
                required_units[(arm_id, "final")] = final_units
                if len(final_units) < 2:
                    reasons.append(f"Tissue-function arm {arm_id} has fewer than two independent units eligible for final assessment.")
            else:
                required_units[(arm_id, "post_withdrawal")] = final_units
                if len(final_units) < 2:
                    reasons.append(f"Durability arm {arm_id} has fewer than two non-attrited/non-excluded independent completers.")
        phases = ["baseline", "final"] if domain == FUNCTION_DOMAIN else ["post_withdrawal"]
        coverage_reasons, coverage_gaps, counts = _coverage(domain, entry, observations, assessments, registries, [entry["endpoint_id"]], sorted({item["cell_type_id"] for item in domain_observations} | {unit["cell_type_id"] for unit in registries["independent_units"] if unit["unit_id"] in declared_units}), phases, required_units=required_units)
        reasons.extend(coverage_reasons)
        gaps.extend(coverage_gaps)
        for row in rows:
            unit_id = row["unit_id"]
            unit_records = [item for item in domain_observations if item["unit_id"] == unit_id and item["arm_id"] == row["arm_id"]]
            assessed = [item for item in unit_records if item["native_value"] is not None]
            final_assessed = bool(assessed) if domain == DURABILITY_DOMAIN else any(item["phase"] == "final" for item in assessed)
            category_count = int(final_assessed) + int(row["attrited"] is True) + int(row["excluded"] is True)
            overlap = category_count > 1
            unclassified = category_count == 0
            unknown_disposition = row["attrited"] is None or row["excluded"] is None or row["initial_functional"] is None
            horizon_covered = False
            outcome_unknown = False
            missing_required_times = []
            if domain == DURABILITY_DOMAIN:
                horizon = entry["schedule"]["final_required_horizon"]
                horizon_covered = any(item["time"] >= horizon and assessments[item["observation_id"]] == "measured_declared" for item in unit_records)
                completer = row["attrited"] is False and row["excluded"] is False
                inapplicable = row["attrited"] is True or row["excluded"] is True
                if completer:
                    outcome_unknown = row["outcomes_inapplicable"] is not False or any(row[field] is None for field in ("nonresponse", "rebound", "loss_of_function"))
                    direct_times = [item["time"] for item in unit_records if item["native_value"] is not None and assessments[item["observation_id"]] == "measured_declared"]
                    missing_required_times = sorted(set(entry["schedule"]["required_times"]) - set(direct_times))
                    if len(assessed) < 2 or len(set(direct_times)) != len(direct_times):
                        reasons.append(f"Durability completer {unit_id} requires at least two nonnull measurements at distinct direct measured timestamps; duplicate timestamps cannot pass.")
                    if missing_required_times:
                        reasons.append(f"Durability completer {unit_id} lacks direct measured assessments at prespecified required times: {missing_required_times}.")
                    if not horizon_covered:
                        reasons.append(f"Durability completer {unit_id} lacks a direct measured assessment at or through the final required horizon; early measurements cannot imply durability.")
                    if row["nonresponse"] is True and (row["rebound"] is True or row["loss_of_function"] is True):
                        reasons.append(f"Durability completer {unit_id} has contradictory nonresponse plus rebound/loss outcomes; no initial response cannot rebound or be lost.")
                elif inapplicable:
                    outcome_unknown = row["outcomes_inapplicable"] is not True or any(row[field] is not None for field in ("nonresponse", "rebound", "loss_of_function"))
                    if unit_records:
                        reasons.append(f"Durability attrited/excluded unit {unit_id} must not have post-withdrawal measurements.")
                else:
                    outcome_unknown = True
                if outcome_unknown:
                    unknown_disposition = True
                    reasons.append(f"Durability unit {unit_id} has unknown or inconsistently inapplicable nonresponse/rebound/loss outcomes.")
            if overlap:
                reasons.append(f"{domain} unit {unit_id} has overlapping final-assessed/attrited/excluded categories.")
            if unclassified:
                reasons.append(f"{domain} unit {unit_id} has an unclassified missing final assessment.")
            if unknown_disposition:
                reasons.append(f"{domain} unit {unit_id} has unknown null disposition fields.")
            accounting_rows.append({
                "unit_id": unit_id, "arm_id": row["arm_id"], "assessed_measurement_count": len(assessed), "final_assessed": final_assessed,
                "attrited": row["attrited"], "excluded": row["excluded"], "terminal_category_overlap": overlap, "unclassified": unclassified,
                "unknown_disposition": unknown_disposition, "horizon_covered": horizon_covered if domain == DURABILITY_DOMAIN else None,
                "distinct_direct_measurement_time_count": len({item["time"] for item in unit_records if assessments[item["observation_id"]] == "measured_declared"}) if domain == DURABILITY_DOMAIN else None,
                "missing_required_times": missing_required_times,
            })
        if domain == DURABILITY_DOMAIN:
            for item in domain_observations:
                if entry["follow_up_duration_time_units"] is not None and item["time"] > entry["follow_up_duration_time_units"]:
                    reasons.append(f"Durability observation {item['observation_id']} exceeds declared follow-up.")
                if washout_end_dec is not None and _empirical_core.to_exact_decimal(item["time"]) < washout_end_dec:
                    reasons.append(f"Durability observation {item['observation_id']} occurs before the declared function-final-plus-washout boundary.")
        summary = {
            "initial_denominator": len(declared_units),
            "initial_assessed_unit_count": len({row["unit_id"] for row in rows if row["initial_functional"] is not None}),
            "final_denominator": len({item["unit_id"] for item in accounting_rows if item["final_assessed"]}),
            "attrition_count": len({row["unit_id"] for row in rows if row["attrited"] is True}),
            "excluded_count": len({row["unit_id"] for row in rows if row["excluded"] is True}),
            "terminal_category_overlap_unit_count": len({item["unit_id"] for item in accounting_rows if item["terminal_category_overlap"]}),
            "unclassified_unit_count": len({item["unit_id"] for item in accounting_rows if item["unclassified"]}),
            "unknown_disposition_unit_count": len({item["unit_id"] for item in accounting_rows if item["unknown_disposition"]}),
            "unit_measurement_accounting": accounting_rows,
            "required_combination_count": counts["required_combinations"], "complete_combination_count": counts["complete_combinations"],
            **_gap_payload(gaps),
        }
        if domain == DURABILITY_DOMAIN:
            summary.update({
                "nonresponse_count": len({row["unit_id"] for row in rows if row["nonresponse"] is True}),
                "rebound_count": len({row["unit_id"] for row in rows if row["rebound"] is True}),
                "loss_of_function_count": len({row["unit_id"] for row in rows if row["loss_of_function"] is True}),
                "rebound_not_applicable_unit_count": len({row["unit_id"] for row in rows if (row["attrited"] is True or row["excluded"] is True) and row["outcomes_inapplicable"] is True}),
                "horizon_covered_unit_count": len({item["unit_id"] for item in accounting_rows if item["horizon_covered"]}),
            })
        gate = _make_gate(domain, entry, domain, root_kind, reasons, statuses)
        results[domain] = (gate, summary, statuses)
    return results


def _claim_gates() -> dict[str, Any]:
    return {
        key: {
            "status": "not_established_by_this_tool", "claim_supported": False,
            "blocking_reasons": [NONCLAIMS["declared_measured_provenance_is_unverified"], NONCLAIMS["no_clinical_safety_efficacy_or_readiness"]],
        }
        for key in sorted(READINESS_KEYS)
    }


def _validate_graph_budgets(ledger: Mapping[str, Any], registries: Mapping[str, Any]) -> tuple[int, dict[str, int]]:
    """Reject oversized Cartesian products before gate materialization."""
    _, arm_units = _arm_maps(registries)
    ledger_domains = {
        CHROMATIN_STATE_DOMAIN: "chromatin_state", OFF_TARGET_DOMAIN: "off_target_chromatin_changes",
        TRANSCRIPTION_DOMAIN: "transcriptional_translational_effects", LINEAGE_DOMAIN: "lineage_specificity",
        FUNCTION_DOMAIN: "tissue_function", DURABILITY_DOMAIN: "post_withdrawal_durability",
    }
    per_domain = {}
    total = 0
    for domain, key in ledger_domains.items():
        entry = ledger[key]
        arm_count = len(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
        if domain == TRANSCRIPTION_DOMAIN:
            feature_count = len(entry["required_rna_feature_ids"] + entry["required_translation_or_protein_feature_ids"])
            multiplier = 2  # full-domain plus the two native layer subgates
        elif domain in (FUNCTION_DOMAIN, DURABILITY_DOMAIN):
            feature_count = 1
            multiplier = 1
        else:
            feature_count = len(entry["required_feature_ids"])
            multiplier = 1
        if domain in MOLECULAR_DOMAINS:
            cell_count = len(entry["required_cell_type_ids"])
        else:
            unit_ids = set().union(*(arm_units[arm_id] for arm_id in entry["treated_arm_ids"] + entry["comparator_arm_ids"])) if arm_count else set()
            cell_count = len({item["cell_type_id"] for item in registries["independent_units"] if item["unit_id"] in unit_ids})
        combinations = feature_count * cell_count * arm_count * len(DOMAIN_PHASES[domain]) * multiplier
        per_domain[domain] = combinations
        if combinations > MAX_REQUIRED_COMBINATIONS_PER_DOMAIN:
            raise ValueError(f"{domain} required-combination graph has {combinations} entries, exceeding the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS_PER_DOMAIN}")
        total += combinations
        if total > MAX_REQUIRED_COMBINATIONS_TOTAL:
            raise ValueError(f"graph-wide required-combination total {total} exceeds the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS_TOTAL}")
    return total, per_domain


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    document = _mapping(document, "chromatin/multi-omic empirical input")
    required = {
        "schema_id", "dataset_id", "scope_id", "tissue_id", "time_unit", "provenance", "independent_units", "perturbations", "perturbation_units", "arms",
        "features", "assays", "batches", "multiomic_links", "qc_records", "observations", "evidence_ledger", "limitations",
    }
    _keys(document, required=required, name="chromatin/multi-omic empirical input")
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    dataset_id = _text(document["dataset_id"], "dataset_id")
    scope_id = _text(document["scope_id"], "scope_id")
    tissue_id = _text(document["tissue_id"], "tissue_id")
    time_unit = _text(document["time_unit"], "time_unit", maximum=100)
    provenance = _provenance(document["provenance"], "provenance")
    root_kind = provenance["record_kind"]
    registries = _validate_registries(document)
    links = _validate_links(document["multiomic_links"], registries)
    qc_records = _validate_qc(document["qc_records"], registries)
    observations = _validate_observations(document["observations"], registries, links)
    ledger = _validate_evidence_ledger(document["evidence_ledger"], registries)
    required_combination_total, required_combinations_by_domain = _validate_graph_budgets(ledger, registries)
    normalized_document = {**document, "evidence_ledger": ledger}
    unit_accounting_by_domain = {}
    independent_unit_assessments = []
    for domain, ledger_key in {
        CHROMATIN_STATE_DOMAIN: "chromatin_state", OFF_TARGET_DOMAIN: "off_target_chromatin_changes",
        TRANSCRIPTION_DOMAIN: "transcriptional_translational_effects", LINEAGE_DOMAIN: "lineage_specificity",
        ONCOGENIC_DOMAIN: "oncogenic_outcomes", FUNCTION_DOMAIN: "tissue_function", DURABILITY_DOMAIN: "post_withdrawal_durability",
    }.items():
        accounting = _unit_provenance_accounting(domain, ledger[ledger_key], registries)
        unit_accounting_by_domain[domain] = accounting
        independent_unit_assessments.extend(accounting["assessments"])
    independent_unit_assessments.sort(key=lambda item: (item["domain"], item["unit_id"], item["arm_id"]))
    assays = {item["assay_id"]: item for item in registries["assays"]}
    observation_assessments = []
    assessment_by_id = {}
    for observation in observations:
        status = _occurrence_status(observation, assays[observation["assay_id"]])
        assessment_by_id[observation["observation_id"]] = status
        observation_assessments.append({
            "observation_id": observation["observation_id"], "domain": observation["domain"], "empirical_status": status,
            "record_kind": observation["provenance"]["record_kind"],
        })
    qc_assessments = [
        {"qc_id": record["qc_id"], "empirical_status": _occurrence_status(record, assays[record["assay_id"]]), "record_kind": record["provenance"]["record_kind"]}
        for record in qc_records
    ]
    gates: dict[str, Any] = {}
    summaries: dict[str, Any] = {}
    blocking_reason_total = 0
    molecular_keys = {
        CHROMATIN_STATE_DOMAIN: "chromatin_state", OFF_TARGET_DOMAIN: "off_target_chromatin_changes",
        TRANSCRIPTION_DOMAIN: "transcriptional_translational_effects", LINEAGE_DOMAIN: "lineage_specificity",
    }
    for domain, ledger_key in molecular_keys.items():
        gate, summary = _molecular_gate(domain, ledger_key, root_kind, normalized_document, registries, observations, assessment_by_id, qc_records, unit_accounting_by_domain[domain])
        gates[domain] = gate
        summaries[domain] = summary
        blocking_reason_total += len(gate["blocking_reasons"])
        if blocking_reason_total > MAX_BLOCKING_REASONS:
            raise ValueError(f"graph-wide blocking-reason total exceeds {MAX_BLOCKING_REASONS}")
    oncogenic_gate, oncogenic_summary, _ = _pathology_accounting(ledger["oncogenic_outcomes"], registries, root_kind, unit_accounting_by_domain[ONCOGENIC_DOMAIN])
    gates[ONCOGENIC_DOMAIN] = oncogenic_gate
    summaries[ONCOGENIC_DOMAIN] = oncogenic_summary
    blocking_reason_total += len(oncogenic_gate["blocking_reasons"])
    if blocking_reason_total > MAX_BLOCKING_REASONS:
        raise ValueError(f"graph-wide blocking-reason total exceeds {MAX_BLOCKING_REASONS}")
    terminal = _function_and_durability(root_kind, registries, observations, assessment_by_id, ledger["tissue_function"], ledger["post_withdrawal_durability"], unit_accounting_by_domain)
    for domain, (gate, summary, _) in terminal.items():
        gates[domain] = gate
        summaries[domain] = summary
        blocking_reason_total += len(gate["blocking_reasons"])
        if blocking_reason_total > MAX_BLOCKING_REASONS:
            raise ValueError(f"graph-wide blocking-reason total exceeds {MAX_BLOCKING_REASONS}")
    overall_reasons = [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]]
    overall_complete = all(gates[domain]["gate_passed_for_research_evidence"] for domain in EMPIRICAL_DOMAINS)
    native_statuses = {gate["evidence_status"] for gate in gates.values()}
    if overall_complete:
        overall_status = "measured_complete_for_research_evidence"
    elif len(native_statuses) == 1:
        overall_status = next(iter(native_statuses))
    else:
        overall_status = next((status for status in ("not_assessed", "insufficient", "inferred_only", "synthetic_only") if status in native_statuses), "insufficient")
    limitations = _text(document["limitations"], "limitations", maximum=4000)
    registry_output = {key: registries[key] for key in ("independent_units", "perturbations", "perturbation_units", "arms", "features", "assays", "batches")}
    return {
        "schema_id": SCHEMA_ID,
        "analysis_kind": ANALYSIS_KIND,
        "research_only": True,
        "dataset_id": dataset_id, "scope_id": scope_id, "scope_provenance": "declared_unverified", "scope_authenticated": False,
        "tissue_id": tissue_id, "time_unit": time_unit, "dataset_provenance": provenance, "biological_validation_status": "not_established_by_this_tool",
        **registry_output,
        "feature_registry": registry_output["features"], "assay_registry": registry_output["assays"], "batch_registry": registry_output["batches"],
        "multiomic_links": links, "qc_records": qc_records, "observations": observations,
        "observation_assessments": observation_assessments, "independent_unit_assessments": independent_unit_assessments, "qc_assessments": qc_assessments,
        "evidence_ledger": ledger, "domain_summaries": summaries, "evidence_gates": gates,
        "research_completeness": {
            "evidence_status": overall_status, "gate_passed_for_research_evidence": overall_complete,
            "blocking_reasons": overall_reasons, "human_review_status": "eligible_for_scoped_human_review" if overall_complete else "not_eligible",
        },
        "biological_and_clinical_claim_gates": _claim_gates(), "readiness": {key: False for key in sorted(READINESS_KEYS)},
        "inference_boundaries": {
            "timepoints_nuclei_wells_libraries_or_technical_replicates_are_independent_units": False,
            "simulation_models_rerun": False, "calibration_rerun": False, "models_fit": False,
            "cross_assay_values_normalized_or_compared": False, "population_effects_inferred": False,
            "composite_safety_or_readiness_score_computed": False, "simulators_or_calibrators_invoked": False,
        },
        "input_summary": {
            "independent_unit_count": len(registries["independent_units"]), "perturbation_unit_count": len(registries["perturbation_units"]),
            "feature_count": len(registries["features"]), "assay_count": len(registries["assays"]), "observation_count": len(observations),
            "qc_record_count": len(qc_records), "multiomic_link_count": len(links),
            "oncogenic_unit_count": len(ledger["oncogenic_outcomes"]["animals"]), "tissue_function_unit_count": len(ledger["tissue_function"]["units"]),
            "durability_unit_count": len(ledger["post_withdrawal_durability"]["units"]),
            "technical_observations_are_independent_units": False, "population_effects_estimated": False,
        },
        "nonclaims": [
            {"code": code, "status": "not_established_by_this_tool", "claim_supported": False, "blocking_reasons": [NONCLAIMS[code]]}
            for code in sorted(NONCLAIMS)
        ],
        "resource_usage": {
            "input_bytes": {"limit": MAX_INPUT_BYTES, "checked_at_ingestion": True}, "json_nesting": {"limit": MAX_JSON_NESTING, "checked_at_ingestion": True},
            "independent_units": {"used": len(registries["independent_units"]), "limit": MAX_UNITS},
            "perturbation_units": {"used": len(registries["perturbation_units"]), "limit": MAX_PERTURBATION_UNITS},
            "arms": {"used": len(registries["arms"]), "limit": MAX_ARMS}, "features": {"used": len(registries["features"]), "limit": MAX_FEATURES},
            "assays": {"used": len(registries["assays"]), "limit": MAX_ASSAYS}, "batches": {"used": len(registries["batches"]), "limit": MAX_BATCHES},
            "observations": {"used": len(observations), "limit": MAX_OBSERVATIONS}, "observations_per_unit": {"limit": MAX_OBSERVATIONS_PER_UNIT},
            "qc_records": {"used": len(qc_records), "limit": MAX_QC_RECORDS}, "multiomic_links": {"used": len(links), "limit": MAX_MULTIOMIC_LINKS},
            "required_combinations": {"used": required_combination_total, "limit": MAX_REQUIRED_COMBINATIONS_TOTAL, "per_domain_limit": MAX_REQUIRED_COMBINATIONS_PER_DOMAIN, "by_domain": required_combinations_by_domain},
            "blocking_reasons": {"used": blocking_reason_total, "limit": MAX_BLOCKING_REASONS, "checked_during_and_after_gate_materialization": True},
            "serialized_output_bytes": {"limit": MAX_OUTPUT_BYTES, "checked_at_encoding": True},
        },
        "limitations": limitations, "method_limitations": list(LIMITATIONS),
    }


def assess_chromatin_multiomic_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate declared native records and return fail-closed research accounting."""
    return _build_report(document)


def _verify_chromatin_mirrors(report: Mapping[str, Any]) -> None:
    label = "chromatin/multi-omic native identities"
    for left_key, right_key in (("features", "feature_registry"), ("assays", "assay_registry"), ("batches", "batch_registry")):
        if not _json_exact_equal(report.get(left_key), report.get(right_key)):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: {left_key} vs {right_key} mismatch")
    units_by_id: dict[str, Mapping[str, Any]] = {}
    for idx, item in enumerate(report["independent_units"]):
        uid = _text(item.get("unit_id"), f"independent_units[{idx}].unit_id")
        _text(item.get("cell_type_id"), f"independent_units[{idx}].cell_type_id")
        units_by_id[uid] = item
    pus: dict[str, Mapping[str, Any]] = {}
    for idx, item in enumerate(report["perturbation_units"]):
        pu_id = _text(item.get("perturbation_unit_id"), f"perturbation_units[{idx}].perturbation_unit_id")
        _text(item.get("perturbation_id"), f"perturbation_units[{idx}].perturbation_id")
        _text(item.get("unit_id"), f"perturbation_units[{idx}].unit_id")
        pus[pu_id] = item
    assays: dict[str, Mapping[str, Any]] = {}
    for idx, item in enumerate(report["assay_registry"]):
        assay_id = _text(item.get("assay_id"), f"assay_registry[{idx}].assay_id")
        _text(item.get("cell_type_id"), f"assay_registry[{idx}].cell_type_id")
        assays[assay_id] = item
    features: dict[str, Mapping[str, Any]] = {}
    for idx, item in enumerate(report["feature_registry"]):
        feature_id = _text(item.get("feature_id"), f"feature_registry[{idx}].feature_id")
        _text(item.get("domain"), f"feature_registry[{idx}].domain")
        features[feature_id] = item
    obs_assess_by_id: dict[str, Mapping[str, Any]] = {}
    for idx, row in enumerate(report["observation_assessments"]):
        obs_id = _text(row.get("observation_id"), f"observation_assessments[{idx}].observation_id")
        obs_assess_by_id[obs_id] = row
    for idx, obs in enumerate(report["observations"]):
        obs_id = _text(obs.get("observation_id"), f"observations[{idx}].observation_id")
        _text(obs.get("domain"), f"observations[{idx}].domain")
        feature_id = _text(obs.get("feature_id"), f"observations[{idx}].feature_id")
        assay_id = _text(obs.get("assay_id"), f"observations[{idx}].assay_id")
        cell_type_id = _text(obs.get("cell_type_id"), f"observations[{idx}].cell_type_id")
        pu_id = _text(obs.get("perturbation_unit_id"), f"observations[{idx}].perturbation_unit_id")
        unit_id = _text(obs.get("unit_id"), f"observations[{idx}].unit_id")
        if feature_id not in features or assay_id not in assays or pu_id not in pus or unit_id not in units_by_id:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation reference invalid")
        if unit_id != pus[pu_id]["unit_id"]:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation unit_id mismatch")
        if cell_type_id != units_by_id[unit_id]["cell_type_id"]:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation cell_type_id mismatch")
        row = obs_assess_by_id.get(obs_id)
        exp_status = _occurrence_status(obs, assays[assay_id])
        if (
            row is None
            or row.get("empirical_status") != exp_status
            or row.get("record_kind") != obs["provenance"]["record_kind"]
        ):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments mismatch")
    qc_assess_by_id: dict[str, Mapping[str, Any]] = {}
    for idx, row in enumerate(report["qc_assessments"]):
        qc_id = _text(row.get("qc_id"), f"qc_assessments[{idx}].qc_id")
        qc_assess_by_id[qc_id] = row
    for idx, qc in enumerate(report["qc_records"]):
        qc_id = _text(qc.get("qc_id"), f"qc_records[{idx}].qc_id")
        qc_assay_id = _text(qc.get("assay_id"), f"qc_records[{idx}].assay_id")
        if qc_assay_id not in assays:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_records assay_id invalid")
        row = qc_assess_by_id.get(qc_id)
        exp_status = _occurrence_status(qc, assays[qc_assay_id])
        if row is None or row.get("empirical_status") != exp_status or row.get("record_kind") != qc["provenance"]["record_kind"]:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments mismatch")
    gates = report["evidence_gates"]
    expected_reasons = [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]]
    if list(report["research_completeness"].get("blocking_reasons", ())) != expected_reasons:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: research_completeness.blocking_reasons mismatch")
    expected_hr = "eligible_for_scoped_human_review" if report["research_completeness"].get("gate_passed_for_research_evidence") else "not_eligible"
    if report["research_completeness"].get("human_review_status") != expected_hr:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: human_review_status mismatch")
    arms_map, arm_units = _arm_maps(report)
    unit_kinds = {item["unit_id"]: item["provenance"]["record_kind"] for item in report["independent_units"]}
    summaries = report["domain_summaries"]
    ledger = report["evidence_ledger"]
    ledger_keys = _report_spec().domain_ledger_keys or {}
    for domain in (CHROMATIN_STATE_DOMAIN, OFF_TARGET_DOMAIN, TRANSCRIPTION_DOMAIN, LINEAGE_DOMAIN):
        entry = ledger[ledger_keys[domain]]
        arm_ids = sorted(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
        expected_unit_count = len(set().union(*(arm_units[a] for a in arm_ids))) if arm_ids else 0
        summary = summaries[domain]
        if summary.get("independent_unit_count") != expected_unit_count:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{domain}.independent_unit_count mismatch")
        expected_arm_acc = [
            {
                "arm_id": arm_id,
                "independent_unit_count": len(arm_units[arm_id]),
                "measured_independent_unit_count": sum(unit_kinds[uid] == "measured" for uid in arm_units[arm_id]),
                "perturbation_unit_count": len(arms_map[arm_id]["perturbation_unit_ids"]),
            }
            for arm_id in arm_ids
        ]
        if not _json_exact_equal(summary.get("arm_accounting"), expected_arm_acc):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{domain}.arm_accounting mismatch")
        domain_obs = [item for item in report["observations"] if item["domain"] == domain]
        if summary.get("observation_count") != len(domain_obs):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{domain}.observation_count mismatch")
        expected_status_counts = {
            st: sum(obs_assess_by_id[item["observation_id"]]["empirical_status"] == st for item in domain_obs)
            for st in ("measured_declared", "synthetic_declared", "inferred_only", "not_assessed", "unevaluable", "insufficient")
        }
        if not _json_exact_equal(summary.get("occurrence_status_counts"), expected_status_counts):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{domain}.occurrence_status_counts mismatch")
    oncogenic_animals = ledger["oncogenic_outcomes"]["animals"]
    oncogenic_summary = summaries[ONCOGENIC_DOMAIN]
    if (
        oncogenic_summary.get("initial_denominator") != sum(row.get("dosed") is True for row in oncogenic_animals)
        or oncogenic_summary.get("final_denominator") != sum(row.get("excluded") is False and row.get("necropsied") is True for row in oncogenic_animals)
    ):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{ONCOGENIC_DOMAIN} denominator mismatch")
    for domain in (FUNCTION_DOMAIN, DURABILITY_DOMAIN):
        entry = ledger[ledger_keys[domain]]
        arm_ids = entry["treated_arm_ids"] + entry["comparator_arm_ids"]
        declared_units = set().union(*(arm_units[a] for a in arm_ids)) if arm_ids else set()
        summary = summaries[domain]
        if summary.get("initial_denominator") != len(declared_units):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{domain}.initial_denominator mismatch")
        domain_obs = [item for item in report["observations"] if item["domain"] == domain]
        expected_final_units = {
            row["unit_id"]
            for row in entry["units"]
            if any(
                item.get("native_value") is not None
                and (domain == DURABILITY_DOMAIN or item.get("phase") == "final")
                for item in domain_obs
                if item.get("unit_id") == row["unit_id"] and item.get("arm_id") == row["arm_id"]
            )
        }
        if summary.get("final_denominator") != len(expected_final_units):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{domain}.final_denominator mismatch")
    input_summary = report["input_summary"]
    if (
        input_summary.get("oncogenic_unit_count") != len(ledger["oncogenic_outcomes"]["animals"])
        or input_summary.get("tissue_function_unit_count") != len(ledger["tissue_function"]["units"])
        or input_summary.get("durability_unit_count") != len(ledger["post_withdrawal_durability"]["units"])
        or input_summary.get("technical_observations_are_independent_units") is not False
        or input_summary.get("population_effects_estimated") is not False
    ):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: input_summary mismatch")


def _report_spec() -> _empirical_core.EmpiricalReportSpec:
    return _empirical_core.EmpiricalReportSpec(
        schema_id=SCHEMA_ID,
        label="chromatin/multi-omic native identities",
        analysis_kind=ANALYSIS_KIND,
        domains=EMPIRICAL_DOMAINS,
        domain_ledger_keys={
            CHROMATIN_STATE_DOMAIN: "chromatin_state",
            OFF_TARGET_DOMAIN: "off_target_chromatin_changes",
            TRANSCRIPTION_DOMAIN: "transcriptional_translational_effects",
            LINEAGE_DOMAIN: "lineage_specificity",
            ONCOGENIC_DOMAIN: "oncogenic_outcomes",
            FUNCTION_DOMAIN: "tissue_function",
            DURABILITY_DOMAIN: "post_withdrawal_durability",
        },
        required_report_keys=(
            "dataset_id",
            "scope_id",
            "tissue_id",
            "time_unit",
            "dataset_provenance",
            "independent_units",
            "perturbations",
            "perturbation_units",
            "arms",
            "feature_registry",
            "assay_registry",
            "batch_registry",
            "multiomic_links",
            "qc_records",
            "observations",
            "evidence_ledger",
            "limitations",
        ),
        registry_fields=(
            "independent_units",
            "perturbations",
            "perturbation_units",
            "arms",
            "feature_registry",
            "assay_registry",
            "batch_registry",
            "multiomic_links",
            "qc_records",
            "observations",
        ),
        object_fields=("dataset_provenance", "evidence_ledger"),
        claim_keys=tuple(sorted(READINESS_KEYS)),
        expected_claim_gate_reasons=(
            NONCLAIMS["declared_measured_provenance_is_unverified"],
            NONCLAIMS["no_clinical_safety_efficacy_or_readiness"],
        ),
        input_summary_count_keys={
            "independent_unit_count": "independent_units",
            "perturbation_unit_count": "perturbation_units",
            "feature_count": "feature_registry",
            "assay_count": "assay_registry",
            "observation_count": "observations",
            "qc_record_count": "qc_records",
            "multiomic_link_count": "multiomic_links",
        },
        resource_usage_count_keys={
            "independent_units": "independent_units",
            "perturbation_units": "perturbation_units",
            "arms": "arms",
            "features": "feature_registry",
            "assays": "assay_registry",
            "batches": "batch_registry",
            "observations": "observations",
            "qc_records": "qc_records",
            "multiomic_links": "multiomic_links",
        },
        limit_keys={
            "input_bytes": "MAX_INPUT_BYTES",
            "json_nesting": "MAX_JSON_NESTING",
            "independent_units": "MAX_UNITS",
            "perturbation_units": "MAX_PERTURBATION_UNITS",
            "arms": "MAX_ARMS",
            "features": "MAX_FEATURES",
            "assays": "MAX_ASSAYS",
            "batches": "MAX_BATCHES",
            "observations": "MAX_OBSERVATIONS",
            "observations_per_unit": "MAX_OBSERVATIONS_PER_UNIT",
            "qc_records": "MAX_QC_RECORDS",
            "multiomic_links": "MAX_MULTIOMIC_LINKS",
            "blocking_reasons": "MAX_BLOCKING_REASONS",
            "serialized_output_bytes": "MAX_OUTPUT_BYTES",
        },
        era="era_a",
        extra_verifier=_verify_chromatin_mirrors,
    )


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Structurally verify an emitted chromatin/multi-omic report without invoking ``_build_report``."""
    _empirical_core.verify_emitted_report_v1(
        document,
        _report_spec(),
        source_id=source_id,
        limits={
            "MAX_INPUT_BYTES": MAX_INPUT_BYTES,
            "MAX_JSON_NESTING": MAX_JSON_NESTING,
            "MAX_UNITS": MAX_UNITS,
            "MAX_PERTURBATION_UNITS": MAX_PERTURBATION_UNITS,
            "MAX_ARMS": MAX_ARMS,
            "MAX_FEATURES": MAX_FEATURES,
            "MAX_ASSAYS": MAX_ASSAYS,
            "MAX_BATCHES": MAX_BATCHES,
            "MAX_OBSERVATIONS": MAX_OBSERVATIONS,
            "MAX_OBSERVATIONS_PER_UNIT": MAX_OBSERVATIONS_PER_UNIT,
            "MAX_QC_RECORDS": MAX_QC_RECORDS,
            "MAX_MULTIOMIC_LINKS": MAX_MULTIOMIC_LINKS,
            "MAX_BLOCKING_REASONS": MAX_BLOCKING_REASONS,
            "MAX_OUTPUT_BYTES": MAX_OUTPUT_BYTES,
        },
        nonclaims=NONCLAIMS,
        limitations=LIMITATIONS,
    )
    return document


def encode_chromatin_multiomic_empirical(report: Mapping[str, Any], *, validate: bool = False) -> bytes:
    """Encode bounded deterministic sorted strict-finite JSON plus one newline."""
    encoder = json.JSONEncoder(indent=2, sort_keys=True, allow_nan=False)
    encoded = bytearray()
    for chunk in encoder.iterencode(report):
        chunk_bytes = chunk.encode("utf-8")
        if len(encoded) + len(chunk_bytes) + 1 > MAX_OUTPUT_BYTES:
            raise ValueError(f"chromatin/multi-omic empirical report exceeds {MAX_OUTPUT_BYTES} serialized bytes")
        encoded.extend(chunk_bytes)
    encoded.extend(b"\n")
    if validate and isinstance(report, Mapping) and "schema_id" in report:
        _validate_emitted_report(report)
    return bytes(encoded)
