"""Single-pass ledger composition, claim evaluation, canonical encoding, and exclusive write."""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from .. import _strict_json, atomic_io
from .config import INPUT_SCHEMA_ID_V2, SCHEMA_ID, SCHEMA_ID_V2, LedgerConfig, resolve_hook
from .helpers import (
    SourcePlan,
    _bounded_repr,
    _coverage_eligibility_fields,
    _domain_ref,
    _encode_exposure_aware,
    _id_gap_strings,
    _native_coverage_eligibility_blocks,
    _native_declaration,
    _native_identifier_blocks,
    _schema_context_id,
    _source_ref,
    _status_list_serialized_size_from_account,
    _strict_json_serialized_size,
)
from .registry import ADAPTER_REGISTRY, DOMAIN_TO_ADAPTER
from .request import (
    _default_loads_strict_json,
    _default_parse_json,
    _resolve_report,
    parse_report_json_with_stats,
    parse_request,
)
from .vocab import (
    CALIBRATION_SCHEMA,
    CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS,
    CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA,
    CLONAL_SCHEMA,
    CLONAL_SPATIAL_EMPIRICAL_SCHEMA,
    COMBINATION_INTERACTION_EMPIRICAL_DOMAINS,
    COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
    COMBINATION_SELECTOR_KINDS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
    DELIVERY_SELECTOR_KINDS,
    EPIGENETIC_SCHEMA,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
    GENOMIC_SELECTOR_KINDS,
    IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS,
    IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
    LIMITATIONS,
    LONGEVITY_AGING_EMPIRICAL_DOMAINS,
    LONGEVITY_AGING_EMPIRICAL_SCHEMA,
    LONGEVITY_SELECTOR_KINDS,
    MEASURED_COMPLETE_STATUSES,
    NONCLAIMS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
    ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA,
    PIGMENTATION_EMPIRICAL_DOMAINS,
    PIGMENTATION_EMPIRICAL_SCHEMA,
    PIGMENTATION_SCHEMA,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
    PLANT_SELECTOR_KINDS,
    REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS,
    REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
    REGENERATIVE_SELECTOR_KINDS,
    REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
    REPRODUCTIVE_SELECTOR_KINDS,
    SPATIAL_SCHEMA,
    STATUS_PRECEDENCE,
)

_COVERAGE_STATUS_DOMAINS: frozenset[str] = frozenset({
    *PIGMENTATION_EMPIRICAL_DOMAINS.values(),
    *ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.values(),
    *IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values(),
    *REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values(),
    *PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values(),
    *LONGEVITY_AGING_EMPIRICAL_DOMAINS.values(),
    *REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values(),
    *COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values(),
    *GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values(),
    *DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values(),
})

_NOT_ASSESSED_ELIGIBILITY_CODES: frozenset[str] = frozenset({
    "assay_qc_only_not_measurement",
    "assay_no_measurement_observation",
    "unit_no_gate_eligible_measured_observation",
    "region_observation_not_measured",
    "region_not_observed",
    "exposure_occurrence_not_assessed",
    "exposure_analyte_not_observed",
    "exposure_matrix_not_observed",
    "immune_occurrence_not_assessed",
    "immune_antigen_id_not_observed",
    "immune_matrix_id_not_observed",
    "immune_cell_type_id_not_observed",
    "immune_endpoint_id_not_observed",
    "immune_outcome_id_not_observed",
    "immune_organ_id_not_observed",
    "reproductive_occurrence_not_assessed",
    "reproductive_parent_id_not_observed",
    "reproductive_mating_id_not_observed",
    "reproductive_pregnancy_id_not_observed",
    "reproductive_birth_cohort_id_not_observed",
    "reproductive_conceptus_id_not_observed",
    "reproductive_offspring_id_not_observed",
    "reproductive_generation_id_not_observed",
    "reproductive_support_episode_id_not_observed",
    "reproductive_endpoint_id_not_observed",
    "reproductive_unit_id_not_observed",
    "plant_occurrence_not_assessed",
    "plant_qc_only_not_measurement",
    *(f"plant_{kind[:-1]}_not_observed" for kind in PLANT_SELECTOR_KINDS),
    "longevity_occurrence_not_assessed",
    "longevity_qc_only_not_measurement",
    *(f"longevity_{kind[:-1]}_not_observed" for kind in LONGEVITY_SELECTOR_KINDS),
    "regenerative_occurrence_not_assessed",
    "regenerative_qc_only_not_measurement",
    *(f"regenerative_{kind[:-1]}_not_observed" for kind in REGENERATIVE_SELECTOR_KINDS),
    "combination_occurrence_not_assessed",
    "combination_qc_only_not_measurement",
    *(f"combination_{kind[:-1]}_not_observed" for kind in COMBINATION_SELECTOR_KINDS),
    "genomic_occurrence_not_assessed",
    "genomic_qc_only_not_measurement",
    "genomic_assay_qc_only_not_measurement",
    "genomic_assay_no_measurement_observation",
    "genomic_unit_id_not_observed",
    *(f"genomic_{kind[:-1]}_not_observed" for kind in GENOMIC_SELECTOR_KINDS),
    "delivery_occurrence_not_assessed",
    "delivery_occurrence_not_selected",
    "delivery_occurrence_not_measured",
    "delivery_qc_only_not_measurement",
    "delivery_assay_qc_only_not_measurement",
    "delivery_assay_no_measurement_observation",
    "delivery_unit_id_not_observed",
    *(f"delivery_{kind[:-1]}_not_observed" for kind in DELIVERY_SELECTOR_KINDS),
})

_ALL_V1_ID_KINDS: tuple[str, ...] = tuple(dict.fromkeys(
    kind
    for kind in (
        "region_ids", "locus_ids", "axis_ids", "feature_ids", "cell_type_ids", "perturbation_ids",
        "endpoint_ids", "outcome_ids", "unit_ids", "assay_ids", "organ_ids",
        "analyte_ids", "antigen_ids", "matrix_ids", "parent_ids", "mating_ids",
        "pregnancy_ids", "birth_cohort_ids", "conceptus_ids", "offspring_ids",
        "generation_ids", "support_episode_ids", "donor_ids", "founder_ids", "culture_ids",
        "assignment_cluster_ids", "lineage_ids", "clonal_cycle_ids", "explant_ids", "propagule_ids",
        "cross_ids", "seed_ids", "qc_ids",
        *(kind for kind in LONGEVITY_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids"}),
        *(kind for kind in REGENERATIVE_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids"}),
        *(kind for kind in COMBINATION_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "qc_ids", "matrix_ids"}),
        *(kind for kind in GENOMIC_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids", "matrix_ids", "region_ids", "locus_ids"}),
        *(kind for kind in DELIVERY_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "qc_ids", "matrix_ids", "region_ids", "locus_ids"}),
    )
))


def _is_patched_hook(facade: Any, name: str) -> Any | None:
    if facade is None or not hasattr(facade, name):
        return None
    hook = getattr(facade, name)
    if getattr(hook, "_is_ledger_default", None) is True:
        return None
    return hook


def _composition_record() -> dict[str, Any]:
    return {
        "read_only_evidence_juxtaposition": True,
        "simulations_rerun": False,
        "simulation_models_rerun": False,
        "calibration_rerun": False,
        "public_assessment_entrypoints_invoked": False,
        "empirical_assessments_recomputed_for_native_validation": True,
        "parameters_transferred": False,
        "biological_states_coupled": False,
        "numerical_metrics_pooled": False,
        "conflicts_averaged_or_majority_voted": False,
        "scope_links_authenticated": False,
        "safety_or_readiness_score_computed": False,
        "native_vocabularies_preserved": True,
    }


def _add_nonclaim_entry(
    target: dict[str, list[str]], code: str, statement: str,
) -> None:
    statements = target.setdefault(code, [])
    if statement not in statements:
        statements.append(statement)


def _nonclaim_records(
    nonclaims: Mapping[str, str | Sequence[str]] | None = None,
) -> list[dict[str, Any]]:
    source = NONCLAIMS if nonclaims is None else nonclaims
    records: list[dict[str, Any]] = []
    for code in sorted(source):
        raw_val = source[code]
        reasons = [raw_val] if isinstance(raw_val, str) else list(raw_val)
        records.append({
            "code": code,
            "status": "not_established_by_supported_source_schemas",
            "claim_supported": False,
            "blocking_reasons": reasons,
        })
    return records


def _readiness_record(
    active_nonclaims: Mapping[str, str | Sequence[str]],
) -> dict[str, Any]:
    return {
        "confirmatory_biological_or_clinical_claim_allowed": False,
        "clinical_ready": False,
        "oncogenic_safety_established": False,
        "human_efficacy_established": False,
        "nonclaim_codes": sorted(active_nonclaims),
        "nonclaims": _nonclaim_records(active_nonclaims),
    }


def _compatibility(left: Mapping[str, Any], right: Mapping[str, Any]) -> dict[str, Any]:
    left_kind = left.get("model_kind", left.get("analysis_kind"))
    right_kind = right.get("model_kind", right.get("analysis_kind"))
    schemas = {left["schema_id"], right["schema_id"]}
    codes: list[str] = []
    reasons: list[str] = []
    if left["scope_id"] == right["scope_id"]:
        codes.append("scope_id_match_declared_unverified_not_authorization")
        reasons.append("Matching scope_id is only a declared label match; it does not authenticate a link or authorize pooling.")
    else:
        codes.append("scope_id_mismatch")
        reasons.append("The declared scope IDs differ; neither source can satisfy the other scope's requirement.")
    if left["schema_id"] == right["schema_id"]:
        codes.append("same_schema_does_not_establish_identity_or_comparability")
        reasons.append("Same-schema reports remain separate declarations; identical schema or IDs do not compose their states or evidence.")
    else:
        codes.extend(("cross_schema_numeric_values_are_distinct_semantics_not_conflicts", "no_parameter_transfer_or_numerical_pooling"))
        reasons.append("Cross-schema numeric endpoints have distinct native semantics and are not biological conflicts or poolable measurements.")
    if CLONAL_SCHEMA in schemas and SPATIAL_SCHEMA in schemas:
        codes.extend(("clonal_fixed_population_vs_spatial_global_masses", "regional_vs_global_vaf", "surveillance_vs_clone_threshold_or_assay_sensitivity"))
        reasons.append("Fixed-population clonal fractions, spatial normalized global masses, regional/global VAF, surveillance, and clone thresholds are distinct.")
    if PIGMENTATION_SCHEMA in schemas and schemas & {CLONAL_SCHEMA, SPATIAL_SCHEMA}:
        codes.extend(("bulk_af_vs_direct_cell_fractions", "regional_vs_global_vaf", "surveillance_vs_assay_sensitivity_or_pigment_coverage", "uv_input_vs_damage_or_cancer"))
        reasons.append("Bulk AF, direct cell fractions, regional/global VAF, surveillance, pigment coverage, and UV input are not interchangeable.")
    if PIGMENTATION_SCHEMA in schemas:
        codes.extend(("pigment_pools_vs_appearance_or_function", "uv_input_vs_damage_or_cancer", "skin_vs_iris_transfer_not_authorized"))
        reasons.append("Pigment pools are not appearance/function, UV input is not damage/cancer, and skin evidence does not transfer to iris.")
    if CALIBRATION_SCHEMA in schemas and schemas & {CLONAL_SCHEMA, SPATIAL_SCHEMA, EPIGENETIC_SCHEMA}:
        codes.append("effective_fitted_parameters_vs_simulator_parameters")
        reasons.append("Effective fitted single-segment parameters cannot be inserted as simulator intervention, drift, movement, or durability parameters.")
    if CLONAL_SPATIAL_EMPIRICAL_SCHEMA in schemas and schemas & {CLONAL_SCHEMA, SPATIAL_SCHEMA, EPIGENETIC_SCHEMA, PIGMENTATION_SCHEMA}:
        codes.extend(("direct_empirical_counts_vs_simulator_surveillance", "sample_lod_bookkeeping_vs_population_prevalence_or_extent"))
        reasons.append("Declared direct empirical counts and sample-LOD bookkeeping remain distinct from simulator surveillance, prevalence, probability, absence, and true spatial extent.")
    if CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA in schemas and len(schemas) > 1:
        codes.extend(("native_chromatin_assays_not_cross_assay_normalization", "empirical_multiomic_linkage_not_state_coupling"))
        reasons.append("Native chromatin/multi-omic values and within-unit links remain distinct from every other schema; no cross-assay normalization, parameter transfer, pooled effect, or biological-state coupling is authorized.")
    if ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA in schemas and len(schemas) > 1:
        codes.extend(("organismal_functional_endpoints_not_surrogates_or_cross_model_outputs", "declared_effect_threshold_not_clinical_efficacy"))
        reasons.append("Declared organism-level functional endpoints remain distinct from every other schema; proxy or molecular surrogates, cross-model outputs, parameter transfer, pooled effect, clinical efficacy, and biological-state coupling are not authorized.")
    if ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA in schemas:
        exposure_codes = (
            "no_pk_or_composite_inference",
            "positive_findings_not_safety_or_harm",
            "bounds_are_not_zero_or_absence",
            "no_cross_scope_pooling",
        )
        codes.extend(exposure_codes)
        reasons.extend(ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS[code] for code in exposure_codes)
    for schema_id in sorted(schemas & {
        IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
        REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
        PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
        LONGEVITY_AGING_EMPIRICAL_SCHEMA,
        REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
        COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
        GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
        DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
    }):
        adapter = ADAPTER_REGISTRY[schema_id]
        if isinstance(adapter.nonclaims, Mapping):
            schema_codes = tuple(sorted(adapter.nonclaims))
            codes.extend(schema_codes)
            reasons.extend(adapter.nonclaims[code] for code in schema_codes)
    if PIGMENTATION_EMPIRICAL_SCHEMA in schemas and len(schemas) > 1:
        codes.extend((
            "empirical_pigmentation_not_simulator_or_proxy_substitute",
            "visible_color_vs_melanin_non_substitution",
            "skin_hair_iris_and_human_animal_non_transfer",
            "genomic_chromatin_vs_oncogenic_outcome_non_substitution",
            "post_withdrawal_measurement_vs_normalized_pigment_pool_persistence",
        ))
        reasons.append("Declared empirical pigmentation measurements remain distinct from simulator/proxy outputs and every other schema; visible color, melanin chemistry, tissue/scope, genomic/chromatin, oncogenic-outcome, and post-withdrawal measurement semantics are not interchangeable or poolable.")
    withdrawal_schemas = schemas & {EPIGENETIC_SCHEMA, CALIBRATION_SCHEMA, PIGMENTATION_SCHEMA}
    if len(withdrawal_schemas) > 1 or (CALIBRATION_SCHEMA in schemas and schemas & {CLONAL_SCHEMA, SPATIAL_SCHEMA}):
        codes.append("distinct_withdrawal_semantics_not_comparable")
        reasons.append("Raw epigenetic state-shift retention, measured post-withdrawal functional durability, and raw pigment-pool persistence are three different semantics.")
    if CALIBRATION_SCHEMA in schemas and PIGMENTATION_SCHEMA in schemas:
        codes.append("measured_functional_durability_vs_cosmetic_pool_withdrawal")
    if EPIGENETIC_SCHEMA in schemas and PIGMENTATION_SCHEMA in schemas:
        codes.append("raw_epigenetic_withdrawal_vs_cosmetic_pool_withdrawal")
    directions = [left["native_comparison_direction"], right["native_comparison_direction"]]
    if directions[0] != directions[1]:
        codes.append("native_comparison_direction_difference")
        reasons.append("Native comparison directions differ; signs and baselines must not be aligned or averaged by this composer.")
    pair_json = json.dumps([left["source_id"], right["source_id"]], ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    compatibility_id = f"compatibility:{hashlib.sha256(pair_json).hexdigest()}"
    return {
        "compatibility_id": compatibility_id,
        "source_ids": [left["source_id"], right["source_id"]],
        "source_refs": [_source_ref(left, "/schema_id"), _source_ref(right, "/schema_id")],
        "schema_ids": [left["schema_id"], right["schema_id"]],
        "model_or_analysis_kinds": [left_kind, right_kind],
        "scope_ids": [left["scope_id"], right["scope_id"]],
        "scope_ids_match": left["scope_id"] == right["scope_id"],
        "native_comparison_directions": directions,
        "status": "incompatible_for_numerical_composition",
        "numerical_pooling_authorized": False,
        "parameter_transfer_authorized": False,
        "biological_state_coupling_performed": False,
        "incompatibility_codes": sorted(set(codes)),
        "reasons": sorted(set(reasons)),
    }


def _requirement_selectors_map(requirement: Mapping[str, Any]) -> Mapping[str, Sequence[str]]:
    selectors = requirement.get("selectors")
    if isinstance(selectors, Mapping):
        return selectors
    return requirement  # /1 flat requirement object


def _scan_kinds_for_requirement(
    domain: str,
    selectors_map: Mapping[str, Sequence[str]],
    id_kinds: tuple[str, ...],
) -> tuple[str, ...]:
    if domain in REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values():
        return tuple(kind for kind in REPRODUCTIVE_SELECTOR_KINDS if selectors_map.get(kind))
    if domain in PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values():
        return tuple(kind for kind in PLANT_SELECTOR_KINDS if selectors_map.get(kind))
    if domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values():
        return tuple(kind for kind in LONGEVITY_SELECTOR_KINDS if selectors_map.get(kind))
    if domain in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values():
        return tuple(kind for kind in REGENERATIVE_SELECTOR_KINDS if selectors_map.get(kind))
    if domain in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values():
        return tuple(kind for kind in COMBINATION_SELECTOR_KINDS if selectors_map.get(kind))
    if domain in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
        return tuple(kind for kind in GENOMIC_SELECTOR_KINDS if selectors_map.get(kind))
    if domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
        return tuple(kind for kind in DELIVERY_SELECTOR_KINDS if selectors_map.get(kind))
    return id_kinds


def _joint_gap_code_and_reason(domain: str, joint_occurrence_gap_ids: Sequence[str]) -> tuple[str, str]:
    joined = ", ".join(joint_occurrence_gap_ids)
    if domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
        return (
            "delivery_cell_coverage_joint_occurrence_gap",
            "No native delivery-cell coverage observation occurrence satisfies the full requested target population/cell identity, region/compartment, assay, "
            "coverage state/fraction, comparator, time/redose/withdrawal, persistence, registry, and source selector conjunction and represents every requested ID; "
            "registries, other occurrences, units, arms, strata, assays, times, regions, comparators, and sources cannot be stitched into coverage. "
            f"Missing joint tuple members: {joined}",
        )
    if domain in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
        return (
            "genomic_instability_oncogenic_joint_occurrence_gap",
            "No native genomic-instability/oncogenic observation occurrence or D6 terminal/post-discontinuation context mirror satisfies the full requested "
            "source/model/design/species/population/exposure/arm/role/control/stratum/cohort/site/assignment/unit/tissue/organ/requirement/assay/QC/observation/"
            "time/cessation/structural/mutation/off-target/locus/region/clone/lineage/selection/lesion/pathology/incidence/terminal/mirror selector conjunction "
            "and represents every requested ID; registries, other occurrences, units, arms, strata, assays, times, clones, lesions, pathology, mirrors, and sources "
            f"cannot be stitched into coverage. Missing joint tuple members: {joined}",
        )
    if domain in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values():
        return (
            "combination_interaction_joint_occurrence_gap",
            "No native combination-interaction observation, adverse, or D5 mirror occurrence satisfies the full requested scope/regimen/component/component-set/arm/unit/stratum/dose/exposure-interval/time/requirement/assay/QC/observation/adverse/mirror selector conjunction and represents every requested ID; registries, other occurrences, component members, controls, mirrors, and sources cannot be stitched into coverage. Requesting both component member IDs does not select AB; the exact AB component-set selector is required. Missing joint tuple members: "
            + joined,
        )
    if domain in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values():
        return (
            "regenerative_repair_joint_occurrence_gap",
            "No native regenerative-repair observation, adverse, or terminal-disposition occurrence satisfies the full requested population/design/"
            "tissue/site/wound/region/intervention/control/comparison/unit/component/allocation/stratum/endpoint/modality/batch/QC/reference/time/terminal/"
            "support/withdrawal/implant-lifecycle/provenance/scope-flag selector conjunction and represents every requested ID; registries, other occurrences, "
            "organisms, wounds, arms, strata, cohorts, terminal cohorts, controls, supports, mirrors, and sources cannot be stitched into coverage. "
            f"Missing joint tuple members: {joined}",
        )
    if domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values():
        return (
            "longevity_joint_occurrence_gap",
            "No native longevity/aging occurrence satisfies the full requested independent-unit/scope/survival/terminal/requirement/assay/QC/"
            "observation/challenge/pathology/withdrawal-mirror selector conjunction and represents every requested ID; registries, other occurrences, "
            "arms, strata, sites, challenges, phases, survivors, comparators, mirrors, and sources cannot be stitched into measured coverage. "
            f"Missing joint tuple members: {joined}",
        )
    if domain in PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values():
        return (
            "plant_regeneration_joint_occurrence_gap",
            "No native plant regeneration/generational observation-assessment occurrence satisfies the full requested lifecycle/scope/endpoint/assay/unit/QC "
            "selector conjunction and represents every requested ID; registries, ancestors, founders, lines, cycles, generations, crosses, seeds, assays, "
            f"and QC cannot be stitched into measured coverage. Missing joint tuple members: {joined}",
        )
    if domain in REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values():
        return (
            "reproductive_joint_occurrence_gap",
            "No native reproductive/developmental occurrence satisfies the full requested typed-subject/generation/endpoint/unit/assay "
            "selector conjunction and represents every requested ID; registries, assignment/litter/device clusters, and other generations "
            f"cannot be stitched into coverage. Missing joint tuple members: {joined}",
        )
    if domain in IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values():
        return (
            "immune_joint_occurrence_gap",
            "No native immune-pathology occurrence set satisfies the full requested antigen/matrix/cell/endpoint/outcome/organ/unit/assay "
            "selector conjunction and represents every requested ID; unrelated registries or occurrence tuples cannot satisfy coverage. "
            f"Missing joint tuple members: {joined}",
        )
    return (
        "exposure_joint_occurrence_gap",
        "No native organismal-exposure occurrence set satisfies the full requested analyte/matrix/unit/assay selector conjunction "
        "and represents every requested ID; independent registries or other occurrence tuples cannot satisfy coverage. Joint-gap IDs: "
        + joined,
    )


def _missing_id_reason(domain: str) -> str:
    if domain in CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested native IDs are missing or unknown; missing IDs are gaps, not zero."
    if domain in PIGMENTATION_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested endpoint/unit/assay or native IDs are missing or unknown; missing IDs are gaps, not zero."
    if domain in ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested organismal-exposure analyte/matrix/unit/assay IDs are missing or unknown in this native domain; missing IDs are gaps, not zero or measured exposure."
    if domain in IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested immune-pathology antigen/matrix/cell/endpoint/outcome/organ/unit/assay IDs are missing or unknown in this native domain; missing IDs are gaps, not zero or measured evidence."
    if domain in REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested reproductive/developmental typed-subject/generation/endpoint/unit/assay IDs are missing or unknown in this native domain; missing IDs are gaps, not zero or measured evidence."
    if domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested longevity/aging native occurrence or mirror IDs are missing or unknown in this native domain; missing IDs are gaps, not zero, survival, absence, or measured evidence."
    if domain in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested genomic-instability/oncogenic source/model/design/species/population/exposure/arm/role/control/stratum/cohort/site/assignment/unit/tissue/organ/requirement/assay/QC/observation/time/cessation/structural/mutation/off-target/locus/region/clone/lineage/selection/lesion/pathology/incidence/terminal/mirror IDs are missing or unknown; missing IDs are gaps, not zero, absence, or measured evidence."
    if domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested delivery-coverage target population/cell identity, region/compartment, assay, coverage state/fraction, comparator, time/redose/withdrawal, persistence, registry, observation, or source IDs are missing or unknown; missing IDs are gaps, not zero, absence, delivery, efficacy, or safety."
    if domain in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested combination-interaction regimen/component/component-set/arm/unit/stratum/dose/exposure-interval/time/requirement/assay/QC/observation/adverse/mirror IDs are missing or unknown; missing IDs are gaps, not zero, absence, interaction, safety, or measured evidence."
    if domain in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested regenerative-repair population/design/tissue/site/wound/region/intervention/arm/stratum/component/unit/endpoint/modality/batch/QC/time/lifecycle/terminal/mirror IDs are missing or unknown in this native domain; missing IDs are gaps, not zero, absence, benefit, harm, or measured evidence."
    if domain in PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values():
        return "One or more exact requested plant lifecycle/scope/endpoint/assay/unit/QC IDs are missing or unknown in this native domain; missing IDs are gaps, not zero or measured evidence."
    return "One or more exact requested region/locus/axis IDs are missing or unknown; missing IDs are gaps, not zero."


def _not_applicable_reason(domain: str) -> str | None:
    if domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values():
        return "Native longevity/aging evidence is prospectively not_applicable with no selected measured occurrence; N/A is not measured evidence, zero, benefit, or safety."
    if domain in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values():
        return "Native regenerative-repair evidence is prospectively not_applicable with no selected measured occurrence; N/A is not measured evidence, zero, benefit, harm, or safety."
    if domain in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values():
        return "Native combination-interaction evidence is not_applicable with no selected measured occurrence; N/A is not measured evidence, zero, interaction, or safety."
    if domain in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
        return "Native genomic-instability/oncogenic evidence is not_applicable with no selected measured occurrence; N/A is not measured evidence, zero, or absence."
    if domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
        return "Native delivery-cell coverage evidence is not_applicable with no selected measured occurrence; N/A is not measured evidence, zero, delivery, or safety."
    return None


def _analyze_coverage_for_requirement(
    claim: Mapping[str, Any],
    requirement: Mapping[str, Any],
    requirement_id: str,
    sources: list[dict[str, Any]],
    work: dict[str, dict[str, int]],
    *,
    version: int = 1,
    lightweight: bool = False,
    context_size_cache: dict[int, int] | None = None,
    status_account: dict[str, int] | None = None,
    max_status_bytes: int | None = None,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    cfg = LedgerConfig.from_module(facade) if config is None else config
    domain_name = requirement["domain"]
    adapter = DOMAIN_TO_ADAPTER[domain_name]
    selectors_map = _requirement_selectors_map(requirement)

    has_reproductive_selectors = domain_name in REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values()
    has_plant_selectors = domain_name in PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values()
    has_longevity_selectors = domain_name in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values()
    has_regenerative_selectors = domain_name in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values()
    has_combination_selectors = domain_name in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values()
    has_genomic_selectors = domain_name in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values()
    has_delivery_selectors = domain_name in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values()

    if context_size_cache is None:
        context_size_cache = {}
    if status_account is None:
        status_account = {"bytes": 0, "count": 0}

    if has_reproductive_selectors:
        if cfg.max_reproductive_selector_occurrences < 1:
            raise ValueError(f"reproductive/developmental selector occurrence work exceeds {cfg.max_reproductive_selector_occurrences} (used=1 > {cfg.max_reproductive_selector_occurrences})")
        if cfg.max_reproductive_selector_gap_work < 1:
            raise ValueError(f"reproductive/developmental selector/gap work exceeds {cfg.max_reproductive_selector_gap_work} (used=1 > {cfg.max_reproductive_selector_gap_work})")
    if has_delivery_selectors:
        if cfg.max_delivery_selector_occurrences < 1:
            raise ValueError(f"delivery-coverage selector occurrence work exceeds {cfg.max_delivery_selector_occurrences} (used=1 > {cfg.max_delivery_selector_occurrences})")
        if cfg.max_delivery_selector_gap_work < 1:
            raise ValueError(f"delivery-coverage selector/gap work exceeds {cfg.max_delivery_selector_gap_work} (used=1 > {cfg.max_delivery_selector_gap_work})")

    domain_matches = []
    for source in sources:
        for domain in source["native_domains"]:
            if domain["domain"] == domain_name:
                domain_matches.append((source, domain))
    candidates = [item for item in domain_matches if item[0]["scope_id"] == requirement["scope_id"]]
    mismatches = [item for item in domain_matches if item[0]["scope_id"] != requirement["scope_id"]]

    id_kinds = tuple(dict.fromkeys(("region_ids", "locus_ids", "axis_ids", *adapter.selector_kinds)))
    scan_id_kinds = _scan_kinds_for_requirement(domain_name, selectors_map, id_kinds)
    if version >= 2:
        # In /2, scan only requested selectors (or reproductive kinds if empty), minimizing empty keys.
        requested_kinds = tuple(k for k in sorted(selectors_map) if selectors_map[k])
        output_id_kinds = requested_kinds
    else:
        requested_kinds = scan_id_kinds
        output_id_kinds = id_kinds

    # Enforce selector occurrence/gap work bounds declaratively for Waves 23-29
    work_rules: tuple[tuple[bool, str, str, int, int], ...] = (
        (has_reproductive_selectors, "reproductive", "reproductive/developmental", cfg.max_reproductive_selector_occurrences, cfg.max_reproductive_selector_gap_work),
        (has_plant_selectors, "plant", "plant regeneration/generational", cfg.max_plant_selector_occurrences, cfg.max_plant_selector_gap_work),
        (has_longevity_selectors, "longevity", "longevity/aging", cfg.max_longevity_selector_occurrences, cfg.max_longevity_selector_gap_work),
        (has_regenerative_selectors, "regenerative", "regenerative-repair", cfg.max_regenerative_selector_occurrences, cfg.max_regenerative_selector_gap_work),
        (has_combination_selectors, "combination", "combination-interaction", cfg.max_combination_selector_occurrences, cfg.max_combination_selector_gap_work),
        (has_genomic_selectors, "genomic", "genomic-instability", cfg.max_genomic_selector_occurrences, cfg.max_genomic_selector_gap_work),
        (has_delivery_selectors, "delivery", "delivery-coverage", cfg.max_delivery_selector_occurrences, cfg.max_delivery_selector_gap_work),
    )
    for active, work_key, label, occ_limit, gap_limit in work_rules:
        if not active:
            continue
        check_kinds = scan_id_kinds if not has_reproductive_selectors else scan_id_kinds
        selected_count = len(check_kinds)
        if not selected_count:
            continue
        occ_per_kind = sum(dom["native_selector_occurrence_count"] for _, dom in candidates)
        status_work = sum(dom["native_selector_status_count"] for _, dom in candidates)
        occurrence_work = selected_count * occ_per_kind
        if has_reproductive_selectors:
            gap_work = selected_count * (status_work + occ_per_kind)
        else:
            inv_work = sum(len(dom["identifier_inventory"][k]) for _, dom in candidates for k in check_kinds)
            req_work = sum(len(selectors_map.get(k, ())) for k in check_kinds)
            gap_work = selected_count * (status_work + occ_per_kind + inv_work) + req_work
        bucket = work[work_key]
        used_occ = bucket["selector_occurrences"] + occurrence_work
        if used_occ > occ_limit:
            src_ids = ",".join(sorted({src["source_id"] for src, _ in candidates}))
            src_part = f", source_id={src_ids}" if src_ids else ""
            raise ValueError(f"{label} selector occurrence work exceeds {occ_limit} (used={used_occ} > {occ_limit}{src_part})")
        used_gap = bucket["selector_gap_work"] + gap_work
        if used_gap > gap_limit:
            src_ids = ",".join(sorted({src["source_id"] for src, _ in candidates}))
            src_part = f", source_id={src_ids}" if src_ids else ""
            raise ValueError(f"{label} selector/gap work exceeds {gap_limit} (used={used_gap} > {gap_limit}{src_part})")
        bucket["selector_occurrences"] += occurrence_work
        bucket["selector_gap_work"] += gap_work

    missing: dict[str, list[str]] = {kind: [] for kind in output_id_kinds}
    for kind in scan_id_kinds:
        req_ids = selectors_map.get(kind, ())
        if not req_ids and kind not in missing:
            continue
        available = (
            set().union(*(set(domain["identifier_inventory"].get(kind, ())) for _, domain in candidates))
            if candidates
            else set()
        )
        missing[kind] = sorted(set(req_ids) - available)
    gap_ids = _id_gap_strings(requirement, missing, scan_id_kinds)

    refs = [_domain_ref(source, domain) for source, domain in candidates]
    declarations = [_native_declaration(source, domain) for source, domain in candidates]
    refs.sort(key=lambda item: item["source_id"])
    declarations.sort(key=lambda item: item["source_ref"]["source_id"])
    native_statuses = sorted({domain["evidence_status"] for _, domain in candidates})
    relevant_id_statuses: list[dict[str, Any]] = []

    compact_flag = version >= 2
    serialized_size_fn = resolve_hook(facade, "_strict_json_serialized_size", _strict_json_serialized_size)
    cov_fields_fn = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)
    native_blocks_fn = resolve_hook(facade, "_native_identifier_blocks", _native_identifier_blocks)

    def account_and_append_status(
        expanded: dict[str, Any],
        context_value: Mapping[str, Any] | None,
        *,
        with_context: bool = False,
    ) -> None:
        """Charge status count and byte size uniformly across all 18 schemas (H1.1, M2.4)."""
        if with_context and context_value is not None and not compact_flag:
            cache_key = id(context_value)
            context_size = context_size_cache.get(cache_key)
            if context_size is None:
                context_size = serialized_size_fn(context_value, 5, _strict_json.canonical_number)
                context_size_cache[cache_key] = context_size
            expanded_without_context = {k: v for k, v in expanded.items() if k != "native_occurrence_context"}
            expanded_without_context["native_occurrence_context"] = None
            size = (
                serialized_size_fn(expanded_without_context, 4, _strict_json.canonical_number)
                - 4
                + context_size
            )
        else:
            size = serialized_size_fn(expanded, 4, _strict_json.canonical_number, compact=compact_flag)
        status_account["bytes"] += size
        status_account["count"] += 1
        if max_status_bytes is not None and status_account["bytes"] > max_status_bytes:
            src_id = expanded.get("source_id")
            src_part = f", source_id={src_id}" if src_id is not None else ""
            raise ValueError(
                f"projected serialized output exceeds {max_status_bytes} bytes before coverage expansion "
                f"(used={status_account['bytes']} > {max_status_bytes}{src_part})"
            )
        relevant_id_statuses.append(expanded)

    for source, domain in candidates:
        for kind in scan_id_kinds:
            singular = kind[:-1]
            requested = set(selectors_map.get(kind, ()))
            if not requested:
                continue
            if has_regenerative_selectors and kind in REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS:
                available = set(domain.get("identifier_inventory", {}).get(kind, ()))
                matched_global_ids = sorted(requested & available)
                if matched_global_ids:
                    pointer_map = domain.get("native_identifier_pointers", {}).get(kind, {})
                    for item in domain["native_identifier_statuses"]:
                        if "native_identifier_ids" not in item:
                            continue
                        existing_ids = set(item["native_identifier_ids"].get(kind, ()))
                        occurrence_overrides = item.get("native_identifier_pointer_overrides", {}).get(kind, {})
                        context_value = item.get("native_occurrence_context")
                        for identifier in matched_global_ids:
                            if identifier in existing_ids:
                                continue
                            expanded = {
                                key: (value if lightweight else copy.deepcopy(value))
                                for key, value in item.items()
                                if key not in {
                                    "id_kind", "id", "native_identifier_ids",
                                    "native_identifier_pointer_overrides",
                                    "native_identifier_status_count", "native_occurrence_context",
                                }
                            }
                            expanded.update({
                                "id_kind": singular,
                                "id": identifier,
                                "json_pointer": occurrence_overrides.get(
                                    identifier, pointer_map.get(identifier, item.get("json_pointer")),
                                ),
                                "source_id": source["source_id"],
                                "sha256": source["sha256"],
                            })
                            if context_value is not None:
                                expanded["native_occurrence_context_pointer"] = context_value.get("native_occurrence_pointer")
                            elif "context_id" in item:
                                expanded["context_id"] = item["context_id"]
                            account_and_append_status(expanded, context_value)
            for item in domain["native_identifier_statuses"]:
                if "native_identifier_ids" in item:
                    identifier_ids = item["native_identifier_ids"].get(kind)
                    if not identifier_ids:
                        continue
                    pointer_map = domain.get("native_identifier_pointers", {}).get(kind, {})
                    for identifier in sorted(requested & set(identifier_ids)):
                        expanded = {
                            key: (value if lightweight else copy.deepcopy(value))
                            for key, value in item.items()
                            if key not in {
                                "id_kind", "id", "native_identifier_ids",
                                "native_identifier_pointer_overrides",
                                "native_identifier_status_count", "native_occurrence_context",
                            }
                        }
                        override_map = item.get("native_identifier_pointer_overrides", {}).get(kind, {})
                        expanded.update({
                            "id_kind": singular,
                            "id": identifier,
                            "json_pointer": override_map.get(
                                identifier, pointer_map.get(identifier, item.get("json_pointer")),
                            ),
                            "source_id": source["source_id"],
                            "sha256": source["sha256"],
                        })
                        context_value = item.get("native_occurrence_context")
                        if version >= 2:
                            # /2 keeps compact context_id + pointer reference instead of full context copy
                            if "context_id" not in expanded:
                                ptr = expanded.get("native_occurrence_context_pointer") or expanded["json_pointer"]
                                expanded["context_id"] = _schema_context_id(
                                    "context",
                                    {"pointer": ptr, "occurrence_id": item.get("native_occurrence_id")},
                                    source["sha256"],
                                )
                            if context_value is not None and "native_occurrence_context_pointer" not in expanded:
                                expanded["native_occurrence_context_pointer"] = context_value.get("native_occurrence_pointer")
                            account_and_append_status(expanded, None, with_context=False)
                        else:
                            if singular == "unit_id" and context_value is not None:
                                expanded["native_occurrence_context"] = (
                                    None if lightweight else copy.deepcopy(context_value)
                                )
                                expanded.pop("native_occurrence_context_pointer", None)
                            elif context_value is not None:
                                expanded["native_occurrence_context_pointer"] = context_value.get("native_occurrence_pointer")
                            account_and_append_status(expanded, context_value, with_context=singular == "unit_id")
                elif item["id_kind"] == singular and item["id"] in requested:
                    expanded_backfill = {
                        **(item if lightweight else copy.deepcopy(item)),
                        "source_id": source["source_id"],
                        "sha256": source["sha256"],
                    }
                    account_and_append_status(expanded_backfill, None)

    has_exposure_selectors = domain_name in ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.values()
    has_immune_selectors = domain_name in IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values()
    genomic_joint_kinds = (
        tuple(k for k in GENOMIC_SELECTOR_KINDS if k not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids", "matrix_ids"})
        if has_genomic_selectors else ()
    )
    delivery_joint_kinds = (
        tuple(k for k in DELIVERY_SELECTOR_KINDS if k not in {"unit_ids", "assay_ids", "qc_ids", "matrix_ids"})
        if has_delivery_selectors else ()
    )
    joint_selector_kinds = tuple(dict.fromkeys(
        kind
        for kind in (
            "analyte_ids", "antigen_ids", "matrix_ids", "cell_type_ids", "endpoint_ids",
            "outcome_ids", "organ_ids", "unit_ids", "assay_ids", "parent_ids", "mating_ids",
            "pregnancy_ids", "birth_cohort_ids", "conceptus_ids", "offspring_ids",
            "generation_ids", "support_episode_ids", "donor_ids", "founder_ids", "culture_ids",
            "assignment_cluster_ids", "lineage_ids", "clonal_cycle_ids", "explant_ids", "propagule_ids",
            "cross_ids", "seed_ids", "qc_ids",
            *(kind for kind in LONGEVITY_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids"}),
            *(kind for kind in REGENERATIVE_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids"}),
            *(kind for kind in COMBINATION_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "qc_ids", "matrix_ids"}),
            *genomic_joint_kinds,
            *delivery_joint_kinds,
        )
        if kind in selectors_map or kind in adapter.selector_kinds
    ))
    has_joint_selectors = (
        has_exposure_selectors or has_immune_selectors or has_reproductive_selectors
        or has_plant_selectors or has_longevity_selectors or has_regenerative_selectors
        or has_combination_selectors or has_genomic_selectors or has_delivery_selectors
    ) and any(selectors_map.get(kind) for kind in joint_selector_kinds)
    joint_occurrence_gap_ids: list[str] = []

    if has_joint_selectors:
        occurrence_groups: dict[tuple[str, str | None], list[dict[str, Any]]] = {}
        registry_backfills: list[dict[str, Any]] = []
        for item in relevant_id_statuses:
            if (
                has_plant_selectors or has_longevity_selectors or has_regenerative_selectors
                or has_combination_selectors or has_genomic_selectors or has_delivery_selectors
            ) and item.get("occurrence_origin") == "native_registry_backfill":
                registry_backfills.append(item)
                continue
            if has_plant_selectors:
                occurrence_identity = item.get("native_observation_id")
            elif has_longevity_selectors or has_regenerative_selectors or has_combination_selectors or has_genomic_selectors or has_delivery_selectors:
                occurrence_identity = item.get("native_occurrence_id")
            else:
                occurrence_identity = item["json_pointer"]
            occurrence_groups.setdefault((item["source_id"], occurrence_identity), []).append(item)
        if has_immune_selectors:
            occurrence_work = len(occurrence_groups)
            gap_work = len(relevant_id_statuses) + occurrence_work * sum(
                bool(selectors_map.get(kind)) for kind in joint_selector_kinds
            )
            used_occ = work["immune"]["selector_occurrences"] + occurrence_work
            if used_occ > cfg.max_immune_selector_occurrences:
                src_ids = ",".join(sorted({src["source_id"] for src, _ in candidates}))
                src_part = f", source_id={src_ids}" if src_ids else ""
                raise ValueError(
                    f"immune-pathology selector occurrence work exceeds {cfg.max_immune_selector_occurrences} "
                    f"(used={used_occ} > {cfg.max_immune_selector_occurrences}{src_part})"
                )
            used_gap = work["immune"]["selector_gap_work"] + gap_work
            if used_gap > cfg.max_immune_gap_work:
                src_ids = ",".join(sorted({src["source_id"] for src, _ in candidates}))
                src_part = f", source_id={src_ids}" if src_ids else ""
                raise ValueError(
                    f"immune-pathology selector/gap work exceeds {cfg.max_immune_gap_work} "
                    f"(used={used_gap} > {cfg.max_immune_gap_work}{src_part})"
                )
            work["immune"]["selector_occurrences"] += occurrence_work
            work["immune"]["selector_gap_work"] += gap_work
        filtered_id_statuses: list[dict[str, Any]] = []
        for entries in occurrence_groups.values():
            if has_combination_selectors or has_genomic_selectors or has_delivery_selectors:
                complete_occurrence = all(
                    not selectors_map.get(kind)
                    or set(selectors_map[kind]) <= {item["id"] for item in entries if item["id_kind"] == kind[:-1]}
                    for kind in joint_selector_kinds
                )
                if has_combination_selectors and any(selectors_map.get(k) for k in ("requirement_ids", "role_ids")) and any(
                    item.get("native_scheduled_coverage_eligible") is not True for item in entries
                ):
                    complete_occurrence = False
            else:
                complete_occurrence = all(
                    not selectors_map.get(kind)
                    or any(item["id_kind"] == kind[:-1] and item["id"] in selectors_map[kind] for item in entries)
                    for kind in joint_selector_kinds
                )
            if complete_occurrence:
                filtered_id_statuses.extend(entries)
        joint_missing = {
            kind: sorted(
                set(selectors_map.get(kind, ())) - {
                    item["id"] for item in filtered_id_statuses if item["id_kind"] == kind[:-1]
                }
            )
            for kind in joint_selector_kinds
        }
        joint_occurrence_gap_ids = _id_gap_strings(requirement, joint_missing, joint_selector_kinds)
        relevant_id_statuses = (
            filtered_id_statuses + registry_backfills
            if (has_plant_selectors or has_longevity_selectors or has_regenerative_selectors or has_combination_selectors or has_genomic_selectors or has_delivery_selectors)
            else filtered_id_statuses
        )

    # M2.4: Route Wave 19a/20 pigmentation_empirical unobserved region_ids through account_and_append_status.
    if selectors_map.get("region_ids") and any(
        source["schema_id"] == PIGMENTATION_EMPIRICAL_SCHEMA
        for source, _domain in candidates
    ):
        observed_region_ids = {item["id"] for item in relevant_id_statuses if item["id_kind"] == "region_id"}
        for source, _domain in sorted(candidates, key=lambda pair: pair[0]["source_id"]):
            for region_id in selectors_map["region_ids"]:
                if region_id in observed_region_ids:
                    continue
                unobserved_record = {
                    "id_kind": "region_id",
                    "id": region_id,
                    "status": "not_assessed",
                    "record_kind": "not_observed",
                    "json_pointer": "/requested/region_ids",
                    "source_id": source["source_id"],
                    "sha256": source["sha256"],
                    **cov_fields_fn("not_assessed", False, ["region_not_observed"], "not_assessed"),
                }
                account_and_append_status(unobserved_record, None)

    relevant_id_statuses.sort(key=lambda item: (item["source_id"], item["id_kind"], item["id"], item["json_pointer"]))
    identifier_blocks = native_blocks_fn(
        relevant_id_statuses,
        eligible_over_context=(has_combination_selectors or has_genomic_selectors or has_delivery_selectors),
    )
    coverage_eligibility_blocks = _native_coverage_eligibility_blocks(relevant_id_statuses)
    blocking_codes: list[str] = [block[1] for block in identifier_blocks + coverage_eligibility_blocks]
    blocking_reasons: list[str] = [block[2] for block in identifier_blocks + coverage_eligibility_blocks]

    if joint_occurrence_gap_ids:
        gap_code, gap_reason = _joint_gap_code_and_reason(domain_name, joint_occurrence_gap_ids)
        blocking_codes.append(gap_code)
        blocking_reasons.append(gap_reason)

    conflict: dict[str, Any] | None = None
    if not candidates:
        if mismatches:
            status = "blocked_scope_mismatch"
            native_status = "scope_mismatch"
            refs = [_domain_ref(source, domain) for source, domain in mismatches]
            refs.sort(key=lambda item: item["source_id"])
            declarations = [_native_declaration(source, domain) for source, domain in mismatches]
            declarations.sort(key=lambda item: item["source_ref"]["source_id"])
            native_statuses = sorted({domain["evidence_status"] for _, domain in mismatches})
            scope_mismatch_reason = "The required native domain exists only under different declared scope IDs; scope labels are not interchangeable."
            blocking_codes.append("scope_mismatch")
            blocking_reasons.append(scope_mismatch_reason)
            # M2.3: explicitly set conflict["blocking_reason"] to the scope-mismatch reason.
            conflict = {
                "conflict_id": f"conflict:{claim['claim_id']}:{requirement_id}:scope_mismatch",
                "claim_id": claim["claim_id"],
                "requirement_id": requirement_id,
                "kind": "scope_mismatch",
                "domain": domain_name,
                "scope_id": requirement["scope_id"],
                "source_refs": refs,
                "native_declarations": declarations,
                "blocking_reason": scope_mismatch_reason,
            }
        else:
            status = "blocked_missing"
            native_status = "missing"
            blocking_codes.append("required_domain_missing")
            blocking_reasons.append("No byte-pinned source supplies this native domain under the exact required scope ID.")
    elif len(candidates) > 1:
        signatures = {
            (
                domain["evidence_status"],
                domain["native_gate"] is not None and domain["native_gate"]["gate_passed"],
                tuple(domain["native_statuses"]),
                tuple(
                    (item["id_kind"], item["id"], item["status"], item.get("record_kind"))
                    for item in relevant_id_statuses
                    if item["source_id"] == source["source_id"]
                ),
            )
            for source, domain in candidates
        }
        contradictory = len(signatures) > 1
        kind = "unresolved_evidence_status_conflict" if contradictory else "ambiguous_duplicate_source_coverage"
        if identifier_blocks:
            status = identifier_blocks[0][0]
            native_status = "non_measured_native_identifier_occurrence"
        elif coverage_eligibility_blocks:
            status = coverage_eligibility_blocks[0][0]
            native_status = "ineligible_native_identifier_occurrence"
        else:
            status = "blocked_contradictory" if contradictory else "blocked_ambiguous"
            native_status = "conflicting_native_statuses" if contradictory else "ambiguous_duplicate_native_status"
        blocking_codes.append(kind)
        blocking_reasons.append(
            "Multiple same-scope sources declare different native evidence, gate, or requested-ID statuses; the conflict is unresolved and no winner is selected."
            if contradictory
            else "Multiple same-scope sources supply the required domain with indistinguishable native status; duplicate coverage is ambiguous and blocks."
        )
        conflict = {
            "conflict_id": f"conflict:{claim['claim_id']}:{requirement_id}:{kind}",
            "claim_id": claim["claim_id"],
            "requirement_id": requirement_id,
            "kind": kind,
            "domain": domain_name,
            "scope_id": requirement["scope_id"],
            "source_refs": refs,
            "native_declarations": declarations,
            "native_identifier_statuses": relevant_id_statuses,
            "blocking_reason": "Requested-ID occurrences include non-measured native statuses; every occurrence blocks coverage." if identifier_blocks else blocking_reasons[-1],
        }
    else:
        _source, domain = candidates[0]
        native_status = domain["evidence_status"]
        gate_passed = domain["native_gate"] is not None and domain["native_gate"]["gate_passed"]
        if gap_ids:
            status = "blocked_missing"
            blocking_codes.append("requested_identifier_gap")
            blocking_reasons.append(_missing_id_reason(domain_name))
        elif joint_occurrence_gap_ids:
            status = "blocked_missing"
        elif identifier_blocks:
            status = identifier_blocks[0][0]
        elif coverage_eligibility_blocks:
            status = coverage_eligibility_blocks[0][0]
        elif native_status == "present_model_only":
            status = "blocked_synthetic"
            blocking_codes.append("present_model_only")
            blocking_reasons.append("The matching source is a model trajectory; present_model_only synthetic evidence cannot satisfy an empirical gate.")
        elif native_status == "not_applicable" and _not_applicable_reason(domain_name) is not None:
            status = "blocked_missing"
            blocking_codes.append("native_not_applicable")
            blocking_reasons.append(_not_applicable_reason(domain_name) or "")
        elif native_status == "not_assessed":
            status = "blocked_missing"
            blocking_codes.append("native_not_assessed")
            blocking_reasons.append("Native evidence is not_assessed; missing evidence is not a pass.")
        elif native_status == "insufficient":
            status = "blocked_insufficient"
            blocking_codes.append("native_insufficient")
            blocking_reasons.append("Native evidence is insufficient; present but weak evidence is not complete.")
        elif native_status == "inferred_only":
            status = "blocked_unevaluable"
            blocking_codes.append("native_inferred_only")
            blocking_reasons.append("Native evidence is inferred_only; derived or model inference cannot satisfy a direct measured empirical gate.")
        elif native_status == "synthetic_only":
            status = "blocked_synthetic"
            blocking_codes.append("native_synthetic_only")
            blocking_reasons.append("Native evidence is synthetic_only and cannot satisfy an empirical gate.")
        elif native_status in MEASURED_COMPLETE_STATUSES and gate_passed:
            status = "satisfied_measured_complete"
        else:
            status = "blocked_insufficient"
            blocking_codes.append("native_gate_not_measured_complete")
            blocking_reasons.append("The native measured-complete research status and native gate boolean are not both affirmative.")

    eligibility_codes = {block[1] for block in coverage_eligibility_blocks}
    if status == "satisfied_measured_complete":
        coverage_status = "measured_complete"
    elif status == "blocked_scope_mismatch":
        # M2.3: uniform scope_mismatch precedence across Waves 20-29
        coverage_status = "scope_mismatch"
        if (
            has_longevity_selectors or has_regenerative_selectors or has_combination_selectors
            or has_genomic_selectors or has_delivery_selectors
        ) and (gap_ids or joint_occurrence_gap_ids):
            missing = {kind: [] for kind in output_id_kinds}
            gap_ids = []
            joint_occurrence_gap_ids = []
            blocking_codes = ["scope_mismatch"]
            blocking_reasons = [
                f"The required native {adapter.label} domain exists only under different declared scope IDs; scope mismatch takes precedence over selector and joint-occurrence gaps."
            ]
    elif (
        (has_plant_selectors or has_longevity_selectors or has_regenerative_selectors
         or has_combination_selectors or has_genomic_selectors or has_delivery_selectors)
        and not gap_ids
        and relevant_id_statuses
        and all(
            item.get("occurrence_origin") == "native_registry_backfill" and item["status"] == "not_assessed"
            for item in relevant_id_statuses
        )
    ):
        coverage_status = "not_assessed"
    elif gap_ids or joint_occurrence_gap_ids:
        coverage_status = "missing"
    elif coverage_eligibility_blocks and eligibility_codes <= _NOT_ASSESSED_ELIGIBILITY_CODES:
        coverage_status = "not_assessed"
    elif identifier_blocks and all(
        item["status"] in ("not_assessed", "missing") for item in relevant_id_statuses
    ):
        coverage_status = "not_assessed"
    elif identifier_blocks and any(
        item["status"] in ("synthetic_declared", "synthetic_only", "present_model_only", "model_only_declared")
        for item in relevant_id_statuses
    ):
        coverage_status = "synthetic"
    elif identifier_blocks and any(
        item["status"] in ("inferred_only", "derived_only_declared", "proxy_only_declared", "qc_only_declared")
        for item in relevant_id_statuses
    ):
        coverage_status = "inferred"
    elif coverage_eligibility_blocks:
        coverage_status = "insufficient"
    elif native_status == "not_assessed" or (
        _not_applicable_reason(domain_name) is not None and native_status == "not_applicable"
    ):
        coverage_status = "not_assessed"
    elif status == "blocked_synthetic":
        coverage_status = "synthetic"
    elif status in ("blocked_ambiguous", "blocked_contradictory"):
        coverage_status = "conflicting"
    elif status == "blocked_missing":
        coverage_status = "missing"
    else:
        coverage_status = "insufficient"

    coverage: dict[str, Any] = {
        "coverage_id": f"coverage:{claim['claim_id']}:{requirement_id}",
        "claim_id": claim["claim_id"],
        "requirement_id": requirement_id,
        "requirement": requirement if lightweight else copy.deepcopy(requirement),
        "status": status,
        "native_status": native_status,
        "native_statuses": native_statuses,
        "source_refs": refs,
        "native_declarations": declarations,
        "native_identifier_statuses": relevant_id_statuses,
        **{f"missing_{kind}": missing[kind] for kind in output_id_kinds},
        "gap_ids": gap_ids,
        "blocking_codes": sorted(set(blocking_codes)),
        "blocking_reasons": sorted(set(blocking_reasons)),
        "conflict_ids": [] if conflict is None else [conflict["conflict_id"]],
    }
    if domain_name in _COVERAGE_STATUS_DOMAINS:
        coverage["coverage_status"] = coverage_status
    if has_joint_selectors:
        coverage["joint_occurrence_gap_ids"] = joint_occurrence_gap_ids
    if has_longevity_selectors or has_regenerative_selectors or has_combination_selectors or has_genomic_selectors or has_delivery_selectors:
        coverage["gap_accounting"] = {
            "requested_identifier_gap_count": len(gap_ids),
            "retained_requested_identifier_gap_count": len(gap_ids),
            "joint_occurrence_gap_count": len(joint_occurrence_gap_ids),
            "retained_joint_occurrence_gap_count": len(joint_occurrence_gap_ids),
            "gaps_truncated": False,
        }
    return coverage, conflict


def _finalize_claim_record(
    claim: Mapping[str, Any],
    claim_coverage: Sequence[Mapping[str, Any]],
    claim_conflicts: Sequence[Mapping[str, Any]],
    compatibilities: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Finalize claim status uniformly via STATUS_PRECEDENCE (C1.4)."""
    involved_sources: set[str] = set()
    for coverage in claim_coverage:
        involved_sources.update(ref["source_id"] for ref in coverage["source_refs"])
    relevant_compatibilities = [
        item
        for item in compatibilities
        if len(set(item["source_ids"]) & involved_sources) == 2
    ]
    blocking_codes = sorted({
        code
        for coverage in claim_coverage
        for code in coverage["blocking_codes"]
    } | {
        code
        for compatibility in relevant_compatibilities
        for code in compatibility["incompatibility_codes"]
    })
    blocking_reasons = sorted({
        reason
        for coverage in claim_coverage
        for reason in coverage["blocking_reasons"]
    } | {
        reason
        for compatibility in relevant_compatibilities
        for reason in compatibility["reasons"]
    })
    all_complete = all(coverage["status"] == "satisfied_measured_complete" for coverage in claim_coverage)
    if claim["claim_kind"] == "biological_or_clinical":
        status = "blocked_biological_or_clinical_nonclaim"
        supported = False
        blocking_codes.extend((
            "biological_or_clinical_claim_not_supported_by_source_schemas",
            "complete_oncogenic_evidence_is_not_oncogenic_safety",
        ))
        blocking_reasons.extend((
            "None of the supported source schemas supplies positive empirical biological or clinical support for this claim kind.",
            "Even complete measured oncogenic evidence is evidence completeness only and cannot establish oncogenic safety.",
        ))
    elif all_complete and not claim_conflicts:
        status = "eligible_for_scoped_human_review"
        supported = True
        blocking_codes = []
        blocking_reasons = []
    else:
        supported = False
        coverage_by_req = {coverage["requirement_id"]: coverage for coverage in claim_coverage}
        all_statuses: set[str] = {coverage["status"] for coverage in claim_coverage}
        for conflict in claim_conflicts:
            req_cov = coverage_by_req.get(conflict.get("requirement_id"))
            if req_cov is not None and req_cov["status"] != "satisfied_measured_complete":
                continue
            kind = conflict.get("kind")
            if kind == "scope_mismatch":
                all_statuses.add("blocked_scope_mismatch")
            elif kind == "unresolved_evidence_status_conflict":
                all_statuses.add("blocked_contradictory")
            elif kind == "ambiguous_duplicate_source_coverage":
                all_statuses.add("blocked_ambiguous")
        status = min(all_statuses, key=lambda item: STATUS_PRECEDENCE[item])
    return {
        "claim_id": claim["claim_id"],
        "claim_kind": claim["claim_kind"],
        "scope_id": claim["scope_id"],
        "scope_provenance": "declared_unverified",
        "status": status,
        "claim_supported": supported,
        "human_review_authorization": "eligible_for_scoped_human_review_only" if supported else "not_eligible",
        "intervention_authorized": False,
        "requirement_coverage_ids": [item["coverage_id"] for item in claim_coverage],
        "conflict_ids": sorted(item["conflict_id"] for item in claim_conflicts),
        "incompatibility_ids": sorted(item["compatibility_id"] for item in relevant_compatibilities),
        "blocking_codes": sorted(set(blocking_codes)),
        "blocking_reasons": sorted(set(blocking_reasons)),
    }


def _project_composed_report_bytes(
    claims: Sequence[Mapping[str, Any]],
    sources: list[dict[str, Any]],
    ledger_id: str,
    active_nonclaims: Mapping[str, list[str]],
    limitations: Sequence[str],
    compatibilities: Sequence[Mapping[str, Any]],
    resource_usage_builder: Callable[[int, int, dict[str, dict[str, int]]], dict[str, Any]],
    max_bytes: int,
    *,
    version: int = 1,
    request_sha256: str | None = None,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> tuple[int, int, dict[str, dict[str, int]]]:
    compact = version >= 2
    serialized_size_fn = resolve_hook(facade, "_strict_json_serialized_size", _strict_json_serialized_size)
    shared_list_size_fn = resolve_hook(
        facade,
        "_record_with_shared_status_list_size",
        lambda rec, lvl, s_bytes, s_count: (
            serialized_size_fn(rec, lvl, _strict_json.canonical_number, compact=True)
            if compact
            else (
                serialized_size_fn(rec, lvl, _strict_json.canonical_number)
                if "native_identifier_statuses" not in rec
                else serialized_size_fn({**rec, "native_identifier_statuses": []}, lvl, _strict_json.canonical_number)
                - 2
                + _status_list_serialized_size_from_account(s_bytes, s_count, lvl + 1)
            )
        ),
    )

    work: dict[str, dict[str, int]] = {
        key: {"selector_occurrences": 0, "selector_gap_work": 0}
        for key in ("immune", "reproductive", "plant", "longevity", "regenerative", "combination", "genomic", "delivery")
    }
    report_scaffold: dict[str, Any] = {
        "schema_id": SCHEMA_ID_V2 if version >= 2 else SCHEMA_ID,
        "ledger_id": ledger_id,
        "composition": _composition_record(),
        "sources": sources,
        "compatibilities": list(compatibilities),
        "coverage": [],
        "conflicts": [],
        "claims": [],
        "readiness": _readiness_record(active_nonclaims),
        "resource_usage": {},
        "limitations": list(limitations),
    }
    if version >= 2 and request_sha256 is not None:
        report_scaffold["request_sha256"] = request_sha256

    fixed_base_size = serialized_size_fn(report_scaffold, 0, _strict_json.canonical_number, compact=compact) + 1
    if fixed_base_size > max_bytes:
        raise ValueError(
            f"projected serialized output exceeds {max_bytes} bytes before coverage expansion "
            f"(used={fixed_base_size} > {max_bytes})"
        )

    context_size_cache: dict[int, int] = {}
    coverage_sizes_sum = 0
    coverage_count = 0
    conflict_sizes_sum = 0
    conflict_count = 0
    claim_sizes_sum = 0
    claim_count = 0
    list_sep = 1 if compact else 6
    list_overhead = 2 if compact else 4

    for claim in claims:
        claim_coverage: list[dict[str, Any]] = []
        claim_conflicts: list[dict[str, Any]] = []
        for requirement_index, requirement in enumerate(claim["requirements"], start=1):
            requirement_echo_size = serialized_size_fn(requirement, 3, _strict_json.canonical_number, compact=compact)
            used_req_size = fixed_base_size + requirement_echo_size
            if used_req_size > max_bytes:
                raise ValueError(
                    f"projected serialized output exceeds {max_bytes} bytes before coverage expansion "
                    f"(used={used_req_size} > {max_bytes})"
                )
            account = {"bytes": 0, "count": 0}
            coverage, conflict = _analyze_coverage_for_requirement(
                claim,
                requirement,
                f"requirement_{requirement_index:04d}",
                sources,
                work,
                version=version,
                lightweight=True,
                context_size_cache=context_size_cache,
                status_account=account,
                max_status_bytes=max_bytes,
                config=config,
                facade=facade,
            )
            if compact:
                cov_empty = {**coverage, "native_identifier_statuses": []}
                cov_base = serialized_size_fn(cov_empty, 2, _strict_json.canonical_number, compact=True)
                status_list_size = (
                    2
                    if not account["count"]
                    else account["bytes"] + (account["count"] - 1) + 2
                )
                full_record_size = cov_base - 2 + status_list_size
            else:
                full_record_size = shared_list_size_fn(coverage, 2, account["bytes"], account["count"])
            coverage_sizes_sum += full_record_size
            coverage_count += 1
            projected_coverage_size = (
                coverage_sizes_sum + list_sep * max(0, coverage_count - (1 if compact else 0)) + list_overhead
                if coverage_count
                else 2
            )
            used_cov_size = fixed_base_size + (projected_coverage_size - 2)
            if used_cov_size > max_bytes:
                raise ValueError(
                    f"projected serialized output exceeds {max_bytes} bytes before coverage expansion "
                    f"(used={used_cov_size} > {max_bytes})"
                )
            claim_coverage.append(coverage)
            if conflict is not None:
                claim_conflicts.append(conflict)
                if compact:
                    conf_empty = {**conflict, "native_identifier_statuses": []} if "native_identifier_statuses" in conflict else conflict
                    conf_base = serialized_size_fn(conf_empty, 2, _strict_json.canonical_number, compact=True)
                    if "native_identifier_statuses" in conflict:
                        s_list = 2 if not account["count"] else account["bytes"] + (account["count"] - 1) + 2
                        conflict_sizes_sum += conf_base - 2 + s_list
                    else:
                        conflict_sizes_sum += conf_base
                else:
                    conflict_sizes_sum += shared_list_size_fn(conflict, 2, account["bytes"], account["count"])
                conflict_count += 1
        claim_record = _finalize_claim_record(claim, claim_coverage, claim_conflicts, compatibilities)
        claim_sizes_sum += serialized_size_fn(claim_record, 2, _strict_json.canonical_number, compact=compact)
        claim_count += 1

    coverage_list_size = (
        (coverage_sizes_sum + max(0, coverage_count - 1) + 2 if compact else coverage_sizes_sum + 6 * coverage_count + 4)
        if coverage_count else 2
    )
    conflict_list_size = (
        (conflict_sizes_sum + max(0, conflict_count - 1) + 2 if compact else conflict_sizes_sum + 6 * conflict_count + 4)
        if conflict_count else 2
    )
    claim_list_size = (
        (claim_sizes_sum + max(0, claim_count - 1) + 2 if compact else claim_sizes_sum + 6 * claim_count + 4)
        if claim_count else 2
    )
    fixed_with_lists = (
        fixed_base_size
        + (coverage_list_size - 2)
        + (conflict_list_size - 2)
        + (claim_list_size - 2)
    )
    projected_total = 0
    for _ in range(12):
        usage = resource_usage_builder(coverage_list_size, projected_total, work)
        usage_size = serialized_size_fn(usage, 1, _strict_json.canonical_number, compact=compact)
        new_total = fixed_with_lists + (usage_size - 2)
        if new_total == projected_total:
            break
        projected_total = new_total
    else:
        raise ValueError("projected serialized output size did not converge before coverage expansion")
    if projected_total > max_bytes:
        raise ValueError(
            f"projected serialized output exceeds {max_bytes} bytes before coverage expansion "
            f"(used={projected_total} > {max_bytes})"
        )
    return coverage_list_size, projected_total, work


def _compose(
    ledger_id: str,
    sources: list[dict[str, Any]],
    claims: list[dict[str, Any]],
    request_bytes: int,
    aggregate_report_bytes: int,
    total_requirements: int,
    *,
    version: int = 1,
    request_sha256: str | None = None,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = LedgerConfig.from_module(facade) if config is None else config
    sources = sorted(sources, key=lambda item: item["source_id"])
    active_schemas = {source["schema_id"] for source in sources}

    has_immune = IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA in active_schemas
    has_reproductive = REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA in active_schemas
    has_plant = PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA in active_schemas
    has_longevity = LONGEVITY_AGING_EMPIRICAL_SCHEMA in active_schemas
    has_regenerative = REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA in active_schemas
    has_combination = COMBINATION_INTERACTION_EMPIRICAL_SCHEMA in active_schemas
    has_genomic = GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA in active_schemas
    has_delivery = DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA in active_schemas

    def candidate_scopes_for(schema_id: str, *, budget_nested: bool = False) -> int:
        total = 0
        for s in sources:
            if s["schema_id"] != schema_id:
                continue
            usage = s["native_resource_usage"]
            total += usage["budget"]["candidate_scopes"] if budget_nested else usage["candidate_scopes"]["used"]
        return total

    def source_ids_for(schema_id: str) -> str:
        return ",".join(sorted(s["source_id"] for s in sources if s["schema_id"] == schema_id))

    immune_candidate_scopes = candidate_scopes_for(IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA)
    if immune_candidate_scopes > cfg.max_immune_candidate_scopes:
        raise ValueError(
            f"aggregate immune-pathology candidate scopes exceed {cfg.max_immune_candidate_scopes} "
            f"(used={immune_candidate_scopes} > {cfg.max_immune_candidate_scopes}, "
            f"sources={source_ids_for(IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA)})"
        )
    reproductive_candidate_scopes = candidate_scopes_for(REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA)
    if reproductive_candidate_scopes > cfg.max_reproductive_candidate_scopes:
        raise ValueError(
            f"aggregate reproductive/developmental candidate scopes exceed {cfg.max_reproductive_candidate_scopes} "
            f"(used={reproductive_candidate_scopes} > {cfg.max_reproductive_candidate_scopes}, "
            f"sources={source_ids_for(REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA)})"
        )
    plant_candidate_scopes = candidate_scopes_for(PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA)
    if plant_candidate_scopes > cfg.max_plant_candidate_scopes:
        raise ValueError(
            f"aggregate plant regeneration/generational candidate scopes exceed {cfg.max_plant_candidate_scopes} "
            f"(used={plant_candidate_scopes} > {cfg.max_plant_candidate_scopes}, "
            f"sources={source_ids_for(PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA)})"
        )

    schema_checks: tuple[tuple[str, bool, int, str], ...] = (
        (LONGEVITY_AGING_EMPIRICAL_SCHEMA, False, cfg.max_longevity_candidate_scopes, "longevity/aging"),
        (REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA, False, cfg.max_regenerative_candidate_scopes, "regenerative-repair"),
        (COMBINATION_INTERACTION_EMPIRICAL_SCHEMA, True, cfg.max_combination_candidate_scopes, "combination-interaction"),
        (GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA, True, cfg.max_genomic_candidate_scopes, "genomic-instability/oncogenic"),
        (DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA, True, cfg.max_delivery_candidate_scopes, "delivery-coverage"),
    )
    adapter_stats: dict[str, dict[str, Any]] = {}
    for schema_id, nested, scope_limit, label in schema_checks:
        adapter = ADAPTER_REGISTRY[schema_id]
        cscopes = candidate_scopes_for(schema_id, budget_nested=nested)
        if cscopes > scope_limit:
            raise ValueError(
                f"aggregate {label} candidate scopes exceed {scope_limit} "
                f"(used={cscopes} > {scope_limit}, sources={source_ids_for(schema_id)})"
            )
        res_key = adapter.resource_usage_key
        res_list = [s[res_key] for s in sources if s["schema_id"] == schema_id and res_key in s]
        status_recs = sum(item["preflight_status_records"]["used"] for item in res_list)
        status_work = sum(item["preflight_status_work"]["used"] for item in res_list)
        ser_lb = sum(item["serialized_lower_bound_bytes"]["used"] for item in res_list)
        if adapter.enforce_aggregate_preflight is not None and res_list:
            adapter.enforce_aggregate_preflight(res_list, cfg)
        adapter_stats[schema_id] = {
            "candidate_scopes": cscopes,
            "resources": res_list,
            "status_records": status_recs,
            "status_work": status_work,
            "serialized_lower_bound": ser_lb,
        }

    # M3.1: accumulate unique statements per colliding nonclaim_code
    active_nonclaims: dict[str, list[str]] = {}
    for code, statement in NONCLAIMS.items():
        _add_nonclaim_entry(active_nonclaims, code, statement)
    for source in sources:
        adapter = ADAPTER_REGISTRY.get(source["schema_id"])
        if adapter is not None and isinstance(adapter.nonclaims, Mapping):
            for code, statement in adapter.nonclaims.items():
                _add_nonclaim_entry(active_nonclaims, code, statement)

    limitations = list(LIMITATIONS)
    seen_limitation_schemas: set[str] = set()
    for source in sources:
        sid = source["schema_id"]
        if sid in seen_limitation_schemas:
            continue
        seen_limitation_schemas.add(sid)
    # Preserve deterministic /1 limitation ordering by iterating in ADAPTER_REGISTRY order or legacy order
    for sid in (
        ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA,
        ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
        IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
        REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
        PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
        LONGEVITY_AGING_EMPIRICAL_SCHEMA,
        REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
        COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
        GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
        DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
        PIGMENTATION_EMPIRICAL_SCHEMA,
    ):
        if sid in active_schemas:
            limitations.extend(ADAPTER_REGISTRY[sid].limitations)

    compatibilities = [
        _compatibility(sources[left], sources[right])
        for left in range(len(sources))
        for right in range(left + 1, len(sources))
    ]
    compatibility_ids = [item["compatibility_id"] for item in compatibilities]
    if len(set(compatibility_ids)) != len(compatibility_ids):
        raise ValueError("compatibility ID collision across canonical source pairs")
    compatibilities.sort(key=lambda item: item["compatibility_id"])

    # H2.1-H2.2: tightest active output byte cap via min(...) across global + active schemas
    live_max_bytes = cfg.active_output_cap(
        ADAPTER_REGISTRY[sid].projected_output_cap(cfg)
        for sid in active_schemas
        if sid in ADAPTER_REGISTRY
    )

    def build_resource_usage(
        projected_cov_count: int,
        projected_total_count: int,
        work: dict[str, dict[str, int]],
    ) -> dict[str, Any]:
        if version >= 2:
            by_schema: dict[str, Any] = {}
            for sid in sorted(active_schemas):
                adapter = ADAPTER_REGISTRY.get(sid)
                if adapter is None:
                    continue
                if sid == IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA:
                    by_schema[sid] = {
                        "candidate_scopes": {"used": immune_candidate_scopes, "limit": cfg.max_immune_candidate_scopes},
                        "selector_occurrences": {"used": work["immune"]["selector_occurrences"], "limit": cfg.max_immune_selector_occurrences},
                        "selector_gap_work": {"used": work["immune"]["selector_gap_work"], "limit": cfg.max_immune_gap_work},
                    }
                elif sid == REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA:
                    by_schema[sid] = {
                        "candidate_scopes": {"used": reproductive_candidate_scopes, "limit": cfg.max_reproductive_candidate_scopes},
                        "selector_occurrences": {"used": work["reproductive"]["selector_occurrences"], "limit": cfg.max_reproductive_selector_occurrences},
                        "selector_gap_work": {"used": work["reproductive"]["selector_gap_work"], "limit": cfg.max_reproductive_selector_gap_work},
                    }
                elif sid == PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA:
                    by_schema[sid] = {
                        "candidate_scopes": {"used": plant_candidate_scopes, "limit": cfg.max_plant_candidate_scopes},
                        "selector_occurrences": {"used": work["plant"]["selector_occurrences"], "limit": cfg.max_plant_selector_occurrences},
                        "selector_gap_work": {"used": work["plant"]["selector_gap_work"], "limit": cfg.max_plant_selector_gap_work},
                    }
                elif sid in adapter_stats:
                    st = adapter_stats[sid]
                    prefix_map = {
                        LONGEVITY_AGING_EMPIRICAL_SCHEMA: ("longevity", cfg.max_longevity_candidate_scopes, cfg.max_longevity_selector_occurrences, cfg.max_longevity_selector_gap_work, cfg.max_longevity_adapter_status_records, cfg.max_longevity_adapter_status_work, cfg.max_longevity_adapter_serialized_bytes),
                        REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA: ("regenerative", cfg.max_regenerative_candidate_scopes, cfg.max_regenerative_selector_occurrences, cfg.max_regenerative_selector_gap_work, cfg.max_regenerative_adapter_status_records, cfg.max_regenerative_adapter_status_work, cfg.max_regenerative_adapter_serialized_bytes),
                        COMBINATION_INTERACTION_EMPIRICAL_SCHEMA: ("combination", cfg.max_combination_candidate_scopes, cfg.max_combination_selector_occurrences, cfg.max_combination_selector_gap_work, cfg.max_combination_adapter_status_records, cfg.max_combination_adapter_status_work, cfg.max_combination_adapter_serialized_bytes),
                        GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA: ("genomic", cfg.max_genomic_candidate_scopes, cfg.max_genomic_selector_occurrences, cfg.max_genomic_selector_gap_work, cfg.max_genomic_adapter_status_records, cfg.max_genomic_adapter_status_work, cfg.max_genomic_adapter_serialized_bytes),
                        DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA: ("delivery", cfg.max_delivery_candidate_scopes, cfg.max_delivery_selector_occurrences, cfg.max_delivery_selector_gap_work, cfg.max_delivery_adapter_status_records, cfg.max_delivery_adapter_status_work, cfg.max_delivery_adapter_serialized_bytes),
                    }
                    wkey, slimit, olimit, glimit, rlimit, wlimit, blimit = prefix_map[sid]
                    by_schema[sid] = {
                        "candidate_scopes": {"used": st["candidate_scopes"], "limit": slimit},
                        "selector_occurrences": {"used": work[wkey]["selector_occurrences"], "limit": olimit},
                        "selector_gap_work": {"used": work[wkey]["selector_gap_work"], "limit": glimit},
                        "adapter_status_records": {"used": st["status_records"], "limit": rlimit},
                        "adapter_status_work": {"used": st["status_work"], "limit": wlimit},
                        "adapter_serialized_lower_bound_bytes": {"used": st["serialized_lower_bound"], "limit": blimit, "conservative_lower_bound": True},
                    }
            usage_v2: dict[str, Any] = {
                "request_bytes": {"used": request_bytes, "limit": cfg.max_request_bytes},
                "source_reports": {"used": len(sources), "limit": cfg.report_limit(2)},
                "aggregate_source_bytes": {"used": aggregate_report_bytes, "limit": cfg.max_aggregate_report_bytes},
                "claims": {"used": len(claims), "limit": cfg.max_claims},
                "requirements": {"used": total_requirements, "limit": cfg.max_total_requirements},
                "coverage_records": {"used": total_requirements, "limit": cfg.max_total_requirements},
                "source_pairs": {"used": len(compatibilities), "limit": cfg.source_pairs_limit(2)},
                "serialized_output_bytes": {"limit": live_max_bytes, "checked_at_encoding": True},
                "projected_coverage_bytes": {
                    "used": projected_cov_count,
                    "limit": live_max_bytes,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
                "projected_serialized_output_bytes": {
                    "used": projected_total_count,
                    "limit": live_max_bytes,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
                "json_nesting": {"limit": cfg.max_json_nesting, "checked_at_ingestion": True},
                "by_schema": by_schema,
            }
            if has_immune:
                usage_v2["immune_candidate_scopes"] = {
                    "used": immune_candidate_scopes,
                    "limit": cfg.max_immune_candidate_scopes,
                    "native_usage_mirrored_per_source": True,
                }
            return usage_v2

        resource_usage: dict[str, Any] = {
            "request_bytes": {"used": request_bytes, "limit": cfg.max_request_bytes},
            "source_reports": {"used": len(sources), "limit": cfg.max_reports},
            "aggregate_source_bytes": {"used": aggregate_report_bytes, "limit": cfg.max_aggregate_report_bytes},
            "claims": {"used": len(claims), "limit": cfg.max_claims},
            "requirements": {"used": total_requirements, "limit": cfg.max_total_requirements},
            "coverage_records": {"used": total_requirements, "limit": cfg.max_total_requirements},
            "source_pairs": {"used": len(compatibilities), "limit": cfg.max_source_pairs},
            "serialized_output_bytes": {"limit": live_max_bytes, "checked_at_encoding": True},
            "json_nesting": {"limit": cfg.max_json_nesting, "checked_at_ingestion": True},
        }
        if has_immune:
            resource_usage.update({
                "candidate_scopes": {
                    "used": immune_candidate_scopes,
                    "limit": cfg.max_immune_candidate_scopes,
                    "native_usage_mirrored_per_source": True,
                },
                "immune_selector_occurrences": {
                    "used": work["immune"]["selector_occurrences"],
                    "limit": cfg.max_immune_selector_occurrences,
                    "charged_before_occurrence_filtering": True,
                },
                "immune_selector_gap_work": {
                    "used": work["immune"]["selector_gap_work"],
                    "limit": cfg.max_immune_gap_work,
                    "charged_before_occurrence_filtering": True,
                },
            })
        if has_reproductive:
            resource_usage.update({
                "reproductive_candidate_scopes": {
                    "used": reproductive_candidate_scopes,
                    "limit": cfg.max_reproductive_candidate_scopes,
                    "native_usage_mirrored_per_source": True,
                },
                "reproductive_selector_occurrences": {
                    "used": work["reproductive"]["selector_occurrences"],
                    "limit": cfg.max_reproductive_selector_occurrences,
                    "charged_before_occurrence_filtering": True,
                },
                "reproductive_selector_gap_work": {
                    "used": work["reproductive"]["selector_gap_work"],
                    "limit": cfg.max_reproductive_selector_gap_work,
                    "charged_before_occurrence_filtering": True,
                },
            })
        if has_plant:
            resource_usage.update({
                "plant_candidate_scopes": {
                    "used": plant_candidate_scopes,
                    "limit": cfg.max_plant_candidate_scopes,
                    "native_usage_mirrored_per_source": True,
                },
                "plant_selector_occurrences": {
                    "used": work["plant"]["selector_occurrences"],
                    "limit": cfg.max_plant_selector_occurrences,
                    "charged_before_occurrence_filtering": True,
                },
                "plant_selector_gap_work": {
                    "used": work["plant"]["selector_gap_work"],
                    "limit": cfg.max_plant_selector_gap_work,
                    "charged_before_occurrence_filtering": True,
                },
            })
        if has_longevity:
            st = adapter_stats[LONGEVITY_AGING_EMPIRICAL_SCHEMA]
            resource_usage.update({
                "longevity_candidate_scopes": {
                    "used": st["candidate_scopes"],
                    "limit": cfg.max_longevity_candidate_scopes,
                    "native_usage_mirrored_per_source": True,
                },
                "longevity_selector_occurrences": {
                    "used": work["longevity"]["selector_occurrences"],
                    "limit": cfg.max_longevity_selector_occurrences,
                    "charged_before_occurrence_filtering": True,
                },
                "longevity_selector_gap_work": {
                    "used": work["longevity"]["selector_gap_work"],
                    "limit": cfg.max_longevity_selector_gap_work,
                    "charged_before_occurrence_filtering": True,
                },
                "longevity_adapter_status_records": {
                    "used": st["status_records"],
                    "limit": cfg.max_longevity_adapter_status_records,
                    "source_preflight_mirrored": True,
                },
                "longevity_adapter_status_work": {
                    "used": st["status_work"],
                    "limit": cfg.max_longevity_adapter_status_work,
                    "source_preflight_mirrored": True,
                },
                "longevity_adapter_serialized_lower_bound_bytes": {
                    "used": st["serialized_lower_bound"],
                    "limit": cfg.max_longevity_adapter_serialized_bytes,
                    "source_preflight_mirrored": True,
                    "conservative_lower_bound": True,
                },
            })
        if has_regenerative:
            st = adapter_stats[REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA]
            resource_usage.update({
                "regenerative_candidate_scopes": {
                    "used": st["candidate_scopes"],
                    "limit": cfg.max_regenerative_candidate_scopes,
                    "native_usage_mirrored_per_source": True,
                },
                "regenerative_selector_occurrences": {
                    "used": work["regenerative"]["selector_occurrences"],
                    "limit": cfg.max_regenerative_selector_occurrences,
                    "charged_before_occurrence_filtering": True,
                },
                "regenerative_selector_gap_work": {
                    "used": work["regenerative"]["selector_gap_work"],
                    "limit": cfg.max_regenerative_selector_gap_work,
                    "charged_before_occurrence_filtering": True,
                },
                "regenerative_adapter_status_records": {
                    "used": st["status_records"],
                    "limit": cfg.max_regenerative_adapter_status_records,
                    "source_preflight_mirrored": True,
                },
                "regenerative_adapter_status_work": {
                    "used": st["status_work"],
                    "limit": cfg.max_regenerative_adapter_status_work,
                    "source_preflight_mirrored": True,
                },
                "regenerative_adapter_serialized_lower_bound_bytes": {
                    "used": st["serialized_lower_bound"],
                    "limit": cfg.max_regenerative_adapter_serialized_bytes,
                    "source_preflight_mirrored": True,
                    "conservative_lower_bound": True,
                },
                "regenerative_adapter_categories": {
                    "source_preflight_mirrored": True,
                    "resource_bound_keys": sorted({k for item in st["resources"] for k in item}),
                },
                "regenerative_projected_coverage_bytes": {
                    "used": projected_cov_count,
                    "limit": live_max_bytes,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
                "regenerative_projected_serialized_output_bytes": {
                    "used": projected_total_count,
                    "limit": live_max_bytes,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
            })
        if has_combination:
            st = adapter_stats[COMBINATION_INTERACTION_EMPIRICAL_SCHEMA]
            resource_usage.update({
                "combination_candidate_scopes": {
                    "used": st["candidate_scopes"],
                    "limit": cfg.max_combination_candidate_scopes,
                    "native_usage_mirrored_per_source": True,
                },
                "combination_selector_occurrences": {
                    "used": work["combination"]["selector_occurrences"],
                    "limit": cfg.max_combination_selector_occurrences,
                    "charged_before_occurrence_filtering": True,
                },
                "combination_selector_gap_work": {
                    "used": work["combination"]["selector_gap_work"],
                    "limit": cfg.max_combination_selector_gap_work,
                    "charged_before_occurrence_filtering": True,
                },
                "combination_adapter_status_records": {
                    "used": st["status_records"],
                    "limit": cfg.max_combination_adapter_status_records,
                    "source_preflight_mirrored": True,
                },
                "combination_adapter_status_work": {
                    "used": st["status_work"],
                    "limit": cfg.max_combination_adapter_status_work,
                    "source_preflight_mirrored": True,
                },
                "combination_adapter_serialized_lower_bound_bytes": {
                    "used": st["serialized_lower_bound"],
                    "limit": cfg.max_combination_adapter_serialized_bytes,
                    "source_preflight_mirrored": True,
                    "conservative_lower_bound": True,
                },
                "combination_adapter_categories": {
                    "source_preflight_mirrored": True,
                    "resource_bound_keys": sorted({k for item in st["resources"] for k in item}),
                },
                "combination_projected_coverage_bytes": {
                    "used": projected_cov_count,
                    "limit": live_max_bytes,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
                "combination_projected_serialized_output_bytes": {
                    "used": projected_total_count,
                    "limit": live_max_bytes,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
            })
        if has_genomic:
            st = adapter_stats[GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA]
            resource_usage.update({
                "genomic_candidate_scopes": {
                    "used": st["candidate_scopes"],
                    "limit": cfg.max_genomic_candidate_scopes,
                    "native_usage_mirrored_per_source": True,
                },
                "genomic_selector_occurrences": {
                    "used": work["genomic"]["selector_occurrences"],
                    "limit": cfg.max_genomic_selector_occurrences,
                    "charged_before_occurrence_filtering": True,
                },
                "genomic_selector_gap_work": {
                    "used": work["genomic"]["selector_gap_work"],
                    "limit": cfg.max_genomic_selector_gap_work,
                    "charged_before_occurrence_filtering": True,
                },
                "genomic_adapter_status_records": {
                    "used": st["status_records"],
                    "limit": cfg.max_genomic_adapter_status_records,
                    "source_preflight_mirrored": True,
                },
                "genomic_adapter_status_work": {
                    "used": st["status_work"],
                    "limit": cfg.max_genomic_adapter_status_work,
                    "source_preflight_mirrored": True,
                },
                "genomic_adapter_serialized_lower_bound_bytes": {
                    "used": st["serialized_lower_bound"],
                    "limit": cfg.max_genomic_adapter_serialized_bytes,
                    "source_preflight_mirrored": True,
                    "conservative_lower_bound": True,
                },
                "genomic_adapter_categories": {
                    "source_preflight_mirrored": True,
                    "resource_bound_keys": sorted({k for item in st["resources"] for k in item}),
                },
                "genomic_projected_coverage_bytes": {
                    "used": projected_cov_count,
                    "limit": live_max_bytes,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
                "genomic_projected_serialized_output_bytes": {
                    "used": projected_total_count,
                    "limit": live_max_bytes,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
            })
        if has_delivery:
            st = adapter_stats[DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA]
            resource_usage.update({
                "delivery_candidate_scopes": {
                    "used": st["candidate_scopes"],
                    "limit": cfg.max_delivery_candidate_scopes,
                    "native_usage_mirrored_per_source": True,
                },
                "delivery_selector_occurrences": {
                    "used": work["delivery"]["selector_occurrences"],
                    "limit": cfg.max_delivery_selector_occurrences,
                    "charged_before_occurrence_filtering": True,
                },
                "delivery_selector_gap_work": {
                    "used": work["delivery"]["selector_gap_work"],
                    "limit": cfg.max_delivery_selector_gap_work,
                    "charged_before_occurrence_filtering": True,
                },
                "delivery_adapter_status_records": {
                    "used": st["status_records"],
                    "limit": cfg.max_delivery_adapter_status_records,
                    "source_preflight_mirrored": True,
                },
                "delivery_adapter_status_work": {
                    "used": st["status_work"],
                    "limit": cfg.max_delivery_adapter_status_work,
                    "source_preflight_mirrored": True,
                },
                "delivery_adapter_serialized_lower_bound_bytes": {
                    "used": st["serialized_lower_bound"],
                    "limit": cfg.max_delivery_adapter_serialized_bytes,
                    "source_preflight_mirrored": True,
                    "conservative_lower_bound": True,
                },
                "delivery_adapter_categories": {
                    "source_preflight_mirrored": True,
                    "resource_bound_keys": sorted({k for item in st["resources"] for k in item}),
                },
                "delivery_projected_coverage_bytes": {
                    "used": projected_cov_count,
                    "limit": live_max_bytes,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
                "delivery_projected_serialized_output_bytes": {
                    "used": projected_total_count,
                    "limit": live_max_bytes,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
            })
        return resource_usage

    projected_cov = 0
    projected_total = 0
    if version >= 2 or has_regenerative or has_combination or has_genomic or has_delivery:
        projected_cov, projected_total, _ = _project_composed_report_bytes(
            claims,
            sources,
            ledger_id,
            active_nonclaims,
            limitations,
            compatibilities,
            build_resource_usage,
            live_max_bytes,
            version=version,
            request_sha256=request_sha256,
            config=cfg,
            facade=facade,
        )

    work: dict[str, dict[str, int]] = {
        key: {"selector_occurrences": 0, "selector_gap_work": 0}
        for key in ("immune", "reproductive", "plant", "longevity", "regenerative", "combination", "genomic", "delivery")
    }
    coverage_records: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    claim_records: list[dict[str, Any]] = []
    cov_fn = _is_patched_hook(facade, "_coverage_for_requirement")
    status_account = {"bytes": 0, "count": 0}
    context_size_cache: dict[int, int] = {}

    for claim in claims:
        claim_coverage: list[dict[str, Any]] = []
        claim_conflicts: list[dict[str, Any]] = []
        for requirement_index, requirement in enumerate(claim["requirements"], start=1):
            requirement_id = f"requirement_{requirement_index:04d}"
            if cov_fn is not None:
                coverage, conflict = cov_fn(
                    claim, requirement, requirement_id, sources,
                    work["immune"], work["reproductive"], work["plant"],
                    work["longevity"], work["regenerative"], work["combination"],
                    work["genomic"], work["delivery"],
                )
            else:
                coverage, conflict = _analyze_coverage_for_requirement(
                    claim,
                    requirement,
                    requirement_id,
                    sources,
                    work,
                    version=version,
                    lightweight=False,
                    context_size_cache=context_size_cache,
                    status_account=status_account,
                    max_status_bytes=live_max_bytes,
                    config=cfg,
                    facade=facade,
                )
            claim_coverage.append(coverage)
            if conflict is not None:
                claim_conflicts.append(conflict)
        claim_records.append(_finalize_claim_record(claim, claim_coverage, claim_conflicts, compatibilities))
        coverage_records.extend(claim_coverage)
        conflicts.extend(claim_conflicts)

    coverage_records.sort(key=lambda item: item["coverage_id"])
    conflicts.sort(key=lambda item: item["conflict_id"])
    resource_usage = build_resource_usage(projected_cov, projected_total, work)

    output: dict[str, Any] = {
        "schema_id": SCHEMA_ID_V2 if version >= 2 else SCHEMA_ID,
        "ledger_id": ledger_id,
        "composition": _composition_record(),
        "sources": sources,
        "compatibilities": compatibilities,
        "coverage": coverage_records,
        "conflicts": conflicts,
        "claims": claim_records,
        "readiness": _readiness_record(active_nonclaims),
        "resource_usage": resource_usage,
        "limitations": limitations,
    }
    if version >= 2 and request_sha256 is not None:
        output["request_sha256"] = request_sha256
    return output


def compose_safety_evidence_ledger(
    request_path: str | Path,
    *,
    facade: Any = None,
) -> dict[str, Any]:
    """Load one request and compose a deterministic report via single-pass SourcePlan ingress."""
    cfg = LedgerConfig.from_module(facade)
    try:
        resolved_request = Path(request_path).resolve(strict=True)
    except OSError as error:
        # L2: normalize missing/unresolvable request file to ValueError
        raise ValueError(f"cross-model safety ledger request cannot be resolved: {error}") from error
    request_raw = _strict_json.read_regular_bounded(
        resolved_request, cfg.max_request_bytes, "cross-model safety ledger request",
    )
    request_sha256 = hashlib.sha256(request_raw).hexdigest()
    parse_req_json = resolve_hook(facade, "_parse_json", _default_parse_json)
    request_document = parse_req_json(request_raw, "cross-model safety ledger request")
    canonical_req_hook = _is_patched_hook(facade, "_canonical_request")
    if canonical_req_hook is not None:
        req_tuple = canonical_req_hook(request_document)
        ledger_id, report_entries, claims, total_requirements = req_tuple[:4]
        version = 2 if (isinstance(request_document, Mapping) and request_document.get("schema_id") == INPUT_SCHEMA_ID_V2) else 1
    else:
        ledger_id, report_entries, claims, total_requirements, version = parse_request(
            request_document, config=cfg,
        )

    resolve_report_fn = _is_patched_hook(facade, "_resolve_report")
    adapt_source_hook = _is_patched_hook(facade, "_adapt_source")

    request_root = resolved_request.parent
    plans: list[SourcePlan] = []
    aggregate_bytes = 0
    for entry in report_entries:
        if resolve_report_fn is not None:
            raw, pin = resolve_report_fn(request_root, entry)
        else:
            raw, pin = _resolve_report(request_root, entry, config=cfg)
        aggregate_bytes += len(raw)
        if aggregate_bytes > cfg.max_aggregate_report_bytes:
            raise ValueError(
                f"aggregate report bytes exceed {cfg.max_aggregate_report_bytes} "
                f"(used={aggregate_bytes} > {cfg.max_aggregate_report_bytes}, source_id={entry['source_id']})"
            )
        report_document, raw_stats = parse_report_json_with_stats(
            raw,
            f"report {entry['source_id']}",
            config=cfg,
            facade=facade,
            default_parse_json=_default_parse_json,
            default_loads_strict_json=_default_loads_strict_json,
        )
        if not isinstance(report_document, Mapping):
            raise ValueError(f"report {entry['source_id']} must be a JSON object")
        schema_id = report_document.get("schema_id")
        if not isinstance(schema_id, str) or schema_id not in ADAPTER_REGISTRY:
            raise ValueError(f"source {entry['source_id']} has unsupported report schema_id: {_bounded_repr(schema_id)}")
        adapter = ADAPTER_REGISTRY[schema_id]
        plan = adapter.preflight(
            entry["source_id"],
            report_document,
            pin,
            entry["scope_id"],
            raw_bytes=raw,
            raw_stats=raw_stats,
            config=cfg,
            facade=facade,
        )
        plans.append(plan)

    # Declarative aggregate preflight grouped by schema
    for schema_id, adapter in ADAPTER_REGISTRY.items():
        if adapter.enforce_aggregate_preflight is None:
            continue
        resources = [p.adapter_usage for p in plans if p.schema_id == schema_id]
        if resources:
            adapter.enforce_aggregate_preflight(resources, cfg)

    sources: list[dict[str, Any]] = []
    for plan in plans:
        adapter = ADAPTER_REGISTRY[plan.schema_id]
        if adapt_source_hook is not None and version == 1 and plan.schema_id not in (
            LONGEVITY_AGING_EMPIRICAL_SCHEMA,
            REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
            COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
            GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
            DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
        ):
            src = adapt_source_hook(
                plan.source_id, plan.report, plan.pin, plan.scope_id, _raw_bytes=plan.raw_bytes,
            )
        else:
            src = adapter.adapt_source(
                plan.source_id,
                plan.report,
                plan.pin,
                plan.scope_id,
                plan=plan,
                version=version,
                config=cfg,
                facade=facade,
            )
        sources.append(src)

    compose_fn = _is_patched_hook(facade, "_compose")
    if compose_fn is not None and version == 1:
        return compose_fn(
            ledger_id,
            sources,
            claims,
            len(request_raw),
            aggregate_bytes,
            total_requirements,
        )
    return _compose(
        ledger_id,
        sources,
        claims,
        len(request_raw),
        aggregate_bytes,
        total_requirements,
        version=version,
        request_sha256=request_sha256,
        config=cfg,
        facade=facade,
    )


def encode_safety_evidence_ledger(
    report: Mapping[str, Any],
    *,
    facade: Any = None,
) -> bytes:
    """Encode a composed ledger report via CanonicalWriter with tightest active output cap."""
    cfg = LedgerConfig.from_module(facade)
    compact = report.get("schema_id") == SCHEMA_ID_V2
    active_caps = [
        ADAPTER_REGISTRY[src["schema_id"]].projected_output_cap(cfg)
        for src in report.get("sources", ())
        if isinstance(src, Mapping) and src.get("schema_id") in ADAPTER_REGISTRY
    ]
    max_bytes = cfg.active_output_cap(active_caps)
    encode_fn = _is_patched_hook(facade, "_encode_exposure_aware")
    if encode_fn is not None:
        return encode_fn(report, max_bytes=max_bytes, compact=compact)
    return _encode_exposure_aware(report, max_bytes=max_bytes, compact=compact)


def write_safety_evidence_ledger_exclusive(
    output_path: str | Path,
    report: Mapping[str, Any] | bytes | bytearray,
    *,
    facade: Any = None,
) -> None:
    """Encode canonically (when a mapping is given) and write exclusively via ``atomic_io.write_exclusive_atomic`` (H6, M1.2)."""
    encoded = bytes(report) if isinstance(report, (bytes, bytearray)) else encode_safety_evidence_ledger(report, facade=facade)
    atomic_io.write_exclusive_atomic(
        Path(output_path),
        encoded,
        label="cross-model safety ledger",
        temp_prefix=".cross_model_safety_ledger_",
    )
