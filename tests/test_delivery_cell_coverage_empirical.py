import copy
import hashlib
import importlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_UP, Decimal, localcontext
from pathlib import Path
from unittest import mock

from baseevidence import delivery_cell_coverage_empirical as empirical
from baseevidence.delivery_cell_coverage_empirical import (
    D1,
    D2,
    D3,
    D4,
    D5,
    D6,
    DOMAIN_LEDGER_KEYS,
    EMPIRICAL_DOMAINS,
    EXPECTED_MEASUREMENT_CLASS,
    INPUT_SCHEMA_ID,
    LIMITATIONS,
    MAXIMUM_POSITIVE_CLAIM,
    NONCLAIMS,
    QC_PROFILE_BY_ENDPOINT_KIND,
    QC_PROFILE_COMPONENTS,
    ROLE_ENDPOINT_KIND,
    SCHEMA_ID,
    SCOPE_KEY,
    assess_delivery_cell_coverage_empirical_input,
    encode_delivery_cell_coverage_empirical,
    load_delivery_cell_coverage_empirical_input,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
_CLI_WIRING_MOD = sys.modules.get("test_cli_wiring") or importlib.import_module("tests.test_cli_wiring")
NativeOutputPublicationRegressionMixin = _CLI_WIRING_MOD.NativeOutputPublicationRegressionMixin

EXAMPLE_PATH = REPO_ROOT / "examples" / "delivery_cell_coverage_empirical_demo.json"
ARTIFACT_PATH = (
    REPO_ROOT / "examples" / "cross_model_safety_ledger" / "delivery_cell_coverage_empirical.json"
)
TEST_ONLY = "SYNTHETIC TEST-ONLY"


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [reverse_arrays(item) for item in reversed(value)]
    return value


class RecordingIssues(empirical._Issues):
    def __init__(self, budget=None):
        super().__init__(budget)
        self.raw_message_bytes = []

    def add(self, code, message):
        self.raw_message_bytes.append(len(message.encode("utf-8")))
        super().add(code, message)


class NoFullStringDecimal(Decimal):
    def __str__(self):
        raise AssertionError("full Decimal string conversion used")

    def __repr__(self):
        raise AssertionError("full Decimal repr conversion used")

    def __format__(self, spec):
        raise AssertionError("full Decimal format conversion used")


def measured_provenance(label: str = "invented") -> dict[str, str]:
    return {
        "record_kind": "measured",
        "source_description": f"{TEST_ONLY} invented {label} record for tests, not biological data.",
        "source_locator": f"{TEST_ONLY}-no-real-source-{label}",
    }


def _component(cid: str, ctype: str, identity: str) -> dict[str, object]:
    return {
        "component_id": cid,
        "component_type": ctype,
        "identity": identity,
        "version": "TEST-v1",
        "provenance": measured_provenance("component"),
        "description": f"TEST-ONLY invented {ctype} component.",
    }


def measured_document(
    *,
    model_class: str = "animal",
    design_class: str | None = None,
    ex_vivo: bool = False,
    two_strata: bool = False,
    units_per_arm: int = 2,
) -> dict[str, object]:
    if design_class is None:
        design_class = {
            "animal": "animal_in_vivo",
            "human": "human_observational",
            "ex_vivo": "ex_vivo_modified_cell_product",
        }[model_class]
    if model_class == "animal":
        unit_kind = "organism"
        species, model_id, branch = "TEST-species-mouse", "TEST-model-inbred", "TEST-branch-target"
        sex, age, setting = "TEST-sex-female", "TEST-age-adult", "TEST-setting-vivarium"
        cluster_kind, control_kind = "cage", "vehicle"
        product_mode, modality = "in_vivo_somatic_editing", "base_editor"
        component_types = [("editor", "editor"), ("guide", "guide_rna"), ("formulation", "formulation")]
        control_scope = {"vehicle": {"required": True, "rationale": "TEST-ONLY matched vehicle comparator."}}
        system_context, matrix, post = "in_vivo", "tissue", True
    elif model_class == "human":
        unit_kind = "participant"
        species, model_id, branch = "TEST-species-human", "TEST-model-cohort", "TEST-branch-target"
        sex, age = "TEST-sex-all", "TEST-age-adult"
        setting = "TEST-setting-clinic" if design_class == "human_observational" else "TEST-setting-trial"
        cluster_kind = "household"
        product_mode, modality = "in_vivo_somatic_editing", "base_editor"
        component_types = [("editor", "editor"), ("guide", "guide_rna"), ("formulation", "formulation")]
        if design_class == "human_observational":
            control_kind = "unexposed_reference"
            control_scope = {
                "unexposed_reference": {"required": True, "rationale": "TEST-ONLY matched unexposed comparator."}
            }
        else:
            control_kind = "vehicle"
            control_scope = {"vehicle": {"required": True, "rationale": "TEST-ONLY matched vehicle comparator."}}
        system_context = "in_vivo"
        matrix = "clinical_record" if design_class == "human_observational" else "tissue"
        post = True
    else:
        assert model_class == "ex_vivo" and ex_vivo
        unit_kind = "construct"
        species, model_id, branch = "TEST-species-human", "TEST-model-donor", "TEST-branch-target"
        sex, age, setting = "TEST-sex-all", "TEST-age-adult", "TEST-setting-manufacturing"
        cluster_kind, control_kind = "manufacturing_batch", "unmodified"
        product_mode, modality = "ex_vivo_modified_cell_recipient", "cell_product"
        component_types = [
            ("editor", "editor"), ("guide", "guide_rna"), ("formulation", "formulation"),
            ("product", "cell_product"),
        ]
        control_scope = {"unmodified": {"required": True, "rationale": "TEST-ONLY matched unmodified comparator."}}
        system_context, matrix, post = "ex_vivo_product", "cell_product", False
    target_tissue = "TEST-TARGET-TISSUE"
    target_cell = "TEST-TARGET-CELL"
    target_comp = "TEST-TARGET-COMPARTMENT"
    target_region = "TEST-TARGET-REGION"
    target_construct = "TEST-TARGET-CONSTRUCT"
    target_body = "TEST-TARGET-BODY-SITE"
    target_pop = "TEST-TARGET-POPULATION"
    t_origin, time_unit = "TEST-TIME-ORIGIN", "TEST-abstract-day"
    exposure_components = {
        key: _component(f"TEST-COMP-{key.upper()}", ctype, f"TEST-{key.upper()}-IDENTITY")
        for key, ctype in component_types
    }
    exposure = {
        "exposure_id": "TEST-EXPOSURE-1",
        "exposure_version": "TEST-v1",
        "product_mode": product_mode,
        "editing_modality": modality,
        "multiplex": False,
        "target_locus_ids": ["TEST-LOCUS-1"],
        "component_set": exposure_components,
        "route": "TEST-route-systemic",
        "dose_description": "TEST-ONLY invented abstract dose.",
        "administration_times": [1],
        "primary_time": 2,
        "time_origin_id": t_origin,
        "provenance": measured_provenance("exposure"),
        "description": "TEST-ONLY invented nonbiological exposure declaration.",
    }
    exp_keys = sorted(exposure_components)
    strata_defs = [("TEST-STRATUM-1", "TEST-COHORT-1")]
    if two_strata:
        strata_defs.append(("TEST-STRATUM-2", "TEST-COHORT-2"))
    strata, arms, components, units = [], [], [], []
    arm_ids, stratum_ids = [], []
    unit_counter = 0
    for stratum_index, (sid, cohort) in enumerate(strata_defs, 1):
        strata.append({
            "stratum_id": sid,
            "cohort_id": cohort,
            "species_id": species,
            "model_id": model_id,
            "branch_id": branch,
            "target_tissue_id": target_tissue,
            "target_cell_type_id": target_cell,
            "target_compartment_id": target_comp,
            "target_region_id": target_region,
            "target_construct_id": target_construct,
            "target_body_site_id": target_body,
            "sex": sex,
            "age_or_stage": age,
            "setting": setting,
            "provenance": measured_provenance("stratum"),
            "description": "TEST-ONLY invented stratum.",
        })
        stratum_ids.append(sid)
        for group, arm_id in (("treated", f"TEST-ARM-TREATED-{stratum_index}"), ("control", f"TEST-ARM-CONTROL-{stratum_index}")):
            arm_ids.append(arm_id)
            arm_units = []
            for unit_index in range(units_per_arm):
                unit_counter += 1
                unit_id = f"TEST-UNIT-{stratum_index}-{group.upper()}-{unit_index + 1}"
                cluster_id = f"TEST-CLUSTER-{unit_counter}"
                components.append({
                    "component_id": cluster_id,
                    "component_kind": cluster_kind,
                    "clusters_units": True,
                    "provenance": measured_provenance("cluster component"),
                    "description": "TEST-ONLY invented independent cluster component.",
                })
                units.append({
                    "unit_id": unit_id,
                    "stratum_id": sid,
                    "cohort_id": cohort,
                    "time_origin_id": t_origin,
                    "assignment_component_ids": [cluster_id],
                    "followup_disposition": "completed",
                    "followup_exit_time": None,
                    "followup_exit_reason": None,
                    "provenance": measured_provenance("unit"),
                    "description": "TEST-ONLY invented independent unit.",
                })
                arm_units.append(unit_id)
            arms.append({
                "arm_id": arm_id,
                "stratum_id": sid,
                "cohort_id": cohort,
                "exposure_group": group,
                "control_kind": None if group == "treated" else control_kind,
                "component_keys": exp_keys if group == "treated" else [],
                "allocation_basis": "observed_exposure" if design_class == "human_observational" else "researcher_assigned",
                "randomization_declared": False,
                "allocation_blinding_declared": False,
                "rationale": "TEST-ONLY invented arm rationale.",
                "enrolled_unit_ids": list(arm_units),
                "allocated_unit_ids": list(arm_units),
                "excluded": [],
                "unknown_analysis_unit_ids": [],
                "analyzed_unit_ids": list(arm_units),
                "provenance": measured_provenance("arm"),
                "description": "TEST-ONLY invented arm.",
            })
    research_scope = {
        "description": "TEST-ONLY invented native scope with all six ordered domains.",
        "rationale": "TEST-ONLY fixture for completeness accounting; not biological evidence.",
        "domain_applicability": {
            f"D{index}": {
                "applicable": True,
                "rationale": "TEST-ONLY core domain applicable.",
                "arm_ids": sorted(arm_ids),
                "stratum_ids": sorted(stratum_ids),
            }
            for index in range(1, 7)
        },
        "control_scope": control_scope,
        "spatial_scope": {
            "region_ids": ["TEST-region-A", "TEST-region-B"],
            "minimum_region_fraction": Decimal("0.5"),
            "reported_quantile_levels": [Decimal("0"), Decimal("0.5"), Decimal("1")],
            "coverage_denominator_definition": "TEST-ONLY declared target-cell denominator per region.",
            "rationale": "TEST-ONLY invented two-region spatial scope.",
            "provenance": measured_provenance("spatial scope"),
        },
        "provenance": measured_provenance("research scope"),
    }
    design_reporting = {
        "sample_size_rationale_status": "declared_complete",
        "sample_size_rationale": "TEST-ONLY two independent units/components per arm is a completeness floor, not power.",
        "allocation_reporting_status": "declared_complete",
        "allocation_reporting": "TEST-ONLY predeclared baseline denominators with exclusions retained.",
        "blinding_reporting_status": "declared_complete",
        "blinding_reporting": "TEST-ONLY outcome review reporting declared.",
        "independent_unit_floor_rationale": "TEST-ONLY floor is not power.",
        "provenance": measured_provenance("design reporting"),
    }
    observational = None
    if design_class == "human_observational":
        observational = {
            "design_type": "incident_new_user_cohort",
            "exposure_observed": True,
            "time_zero_aligned": True,
            "followup_aligned": True,
            "comparator_definition": "TEST-ONLY contemporaneous matched unexposed reference.",
            "index_definition": "TEST-ONLY explicitly observed exposure.",
            "calendar_time_handling": "TEST-ONLY aligned calendar time.",
            "confounding_control_assessed": True,
            "confounding_method": "TEST-ONLY declared confounding control method.",
            "provenance": measured_provenance("observational design"),
            "description": "TEST-ONLY invented observational design.",
        }
    longitudinal = {
        "design_id": "TEST-LONG-1",
        "primary_time": Decimal(2),
        "followup_times": [Decimal(4)],
        "withdrawal_time": Decimal(3),
        "turnover_times": [Decimal(5)],
        "redose_times": [Decimal(6)],
        "substrate_transition_times": [],
        "common_followup_rationale": "TEST-ONLY exact clock with primary, follow-up, off-treatment and transitions.",
        "phase_applicability": {
            "followup": {"applicable": True, "rationale": "TEST-ONLY declared follow-up phase."},
            "withdrawal": {"applicable": True, "rationale": "TEST-ONLY declared withdrawal phase."},
            "turnover": {"applicable": True, "rationale": "TEST-ONLY declared turnover transition phase."},
            "redose": {"applicable": True, "rationale": "TEST-ONLY declared redose transition phase."},
            "substrate_transition": {
                "applicable": False,
                "rationale": "TEST-ONLY substrate transition is explicitly not applicable in this abstract fixture.",
            },
        },
        "provenance": measured_provenance("longitudinal design"),
        "description": "TEST-ONLY invented longitudinal clock.",
    }
    assays = {}
    assay_by_key = {}

    def assay_for(domain, role):
        if (domain, role) in assay_by_key:
            return assay_by_key[(domain, role)]
        kind = ROLE_ENDPOINT_KIND[domain][role]
        measurement_class = EXPECTED_MEASUREMENT_CLASS[kind]
        profile = QC_PROFILE_BY_ENDPOINT_KIND[kind]
        profile_components = QC_PROFILE_COMPONENTS[profile]
        if domain == D1:
            resolution, method = "not_applicable", "other_declared"
        elif domain == D2:
            resolution, method = "cell_resolved", "cell_resolved_count"
        elif domain == D3:
            resolution, method = "single_cell", "single_cell_genotyping"
        elif domain == D4:
            resolution, method = (
                ("cell_resolved", "cell_resolved_count")
                if role == "no_best_of_n_repair"
                else ("single_cell", "single_cell_genotyping")
            )
        else:
            resolution, method = "cell_resolved", "cell_resolved_count"
        if ex_vivo:
            if domain in (D1, D2, D3, D4):
                context, post_flag, matrix_used = "ex_vivo_product", False, "cell_product"
            else:
                context, post_flag, matrix_used = "in_vivo", True, "tissue"
        else:
            context, post_flag, matrix_used = system_context, post, matrix
        lod = Decimal("0.01") if "sensitivity_lod" in profile_components else None
        loq = Decimal("0.05") if "sensitivity_lod" in profile_components else None
        aid = f"TEST-ASSAY-{domain.split('.')[0]}-{role}"
        record = {
            "assay_id": aid,
            "endpoint_kind": kind,
            "measurement_class": measurement_class,
            "system_context": context,
            "post_administration_in_vivo": post_flag,
            "matrix": matrix_used,
            "cellular_resolution": resolution,
            "method_class": method,
            "measurement_target": empirical.EXPECTED_MEASUREMENT_TARGET[kind],
            "callability_declared": True,
            "callable_fraction": Decimal("0.95"),
            "batch_id": "TEST-ASSAY-BATCH-1",
            "lod": lod,
            "loq": loq,
            "sensitivity_declared": "sensitivity_lod" in profile_components,
            "qualified": True,
            "validated_equivalent_declared": False,
            "validated_equivalent_justification": None,
            "unit": "cells",
            "quantitative": kind in empirical.QUANTITATIVE_ENDPOINT_KINDS,
            "qc_profile": profile,
            "provenance": measured_provenance("assay"),
            "direct_empirical": True,
            "direct_measurement": True,
            "description": "TEST-ONLY invented direct qualified assay.",
        }
        assays[aid] = record
        assay_by_key[(domain, role)] = record
        return record

    def schedule_for(domain, role):
        if domain == D1:
            return [{"time": Decimal(0), "phase": "baseline"}]
        if domain in (D2, D3, D4, D5):
            return [{"time": Decimal(2), "phase": "primary"}]
        if role == "primary_and_followup_coverage":
            return [
                {"time": Decimal(2), "phase": "primary"},
                {"time": Decimal(3), "phase": "withdrawal"},
                {"time": Decimal(4), "phase": "followup"},
            ]
        if role == "withdrawal_turnover_redose_transitions":
            return [
                {"time": Decimal(3), "phase": "withdrawal"},
                {"time": Decimal(5), "phase": "turnover"},
                {"time": Decimal(6), "phase": "redose"},
            ]
        return [
            {"time": Decimal(2), "phase": "primary"},
            {"time": Decimal(3), "phase": "withdrawal"},
            {"time": Decimal(4), "phase": "followup"},
            {"time": Decimal(5), "phase": "turnover"},
            {"time": Decimal(6), "phase": "redose"},
        ]

    def base_observation(obs_id, domain, role, req, arm, unit, time, phase, assay):
        signatures = empirical._component_signatures_for_keys(exposure, arm["component_keys"])
        return {
            "observation_id": obs_id,
            "domain": domain,
            "role": role,
            "requirement_id": req["requirement_id"],
            "assay_id": assay["assay_id"],
            "arm_id": arm["arm_id"],
            "stratum_id": arm["stratum_id"],
            "cohort_id": arm["cohort_id"],
            "unit_id": unit["unit_id"],
            "time_origin_id": t_origin,
            "scheduled_time": time,
            "actual_time": time,
            "phase": phase,
            "status": "measured",
            "status_reason": None,
            "detection_status": "assessed",
            "native_value": None,
            "native_text": None,
            "native_unit": assay["unit"],
            "lod": assay["lod"],
            "loq": assay["loq"],
            "technical_artifact_kind": "none",
            "technical_artifact_count": 0,
            "species_model_branch_identity": f"{species}|{model_id}|{branch}",
            "target_population_id": target_pop,
            "target_cell_identity": "TEST-DIRECT-TARGET-CELL-IDENTITY",
            "target_cell_identity_basis": "direct_target_cell_marker",
            "ploidy_context": "diploid",
            "cell_cycle_context": "TEST-ONLY declared mixed/G1 cell-cycle context",
            "editor_component_signature": signatures["editor"],
            "vector_component_signature": signatures["vector"],
            "guide_component_signature": signatures["guide_rna"],
            "product_component_signature": signatures["cell_product"],
            "formulation_component_signature": signatures["formulation"],
            "route": exposure["route"],
            "target_tissue_id": target_tissue,
            "target_cell_type_id": target_cell,
            "target_compartment_id": target_comp,
            "target_region_id": target_region,
            "target_construct_id": target_construct,
            "target_body_site_id": target_body,
            "administration_times_mirror": exposure["administration_times"],
            "nested_sampling_declared": True,
            "target_count": None,
            "reached_count": None,
            "paired_comparator_arm_id": None,
            "intended_edited_count": None,
            "monoallelic_intended_count": None,
            "biallelic_intended_count": None,
            "allele_state_declared": None,
            "intended_genotype_basis": "not_applicable",
            "partition_target_count": None,
            "partition_edited_count": None,
            "partition_reached_count": None,
            "partition_unedited_count": None,
            "partition_bystander_count": None,
            "partition_indel_count": None,
            "partition_ambiguous_count": None,
            "partition_monoallelic_intended_count": None,
            "partition_biallelic_intended_count": None,
            "partition_allele_state_declared": None,
            "repair_policy": "not_applicable",
            "region_id": None,
            "region_target_count": None,
            "region_coverage_count": None,
            "region_coverage_fraction": None,
            "observed_minimum_fraction": None,
            "quantile_values": [],
            "scope_region_ids": [],
            "regional_pattern": "not_applicable",
            "affected_region_ids": [],
            "coverage_target_count": None,
            "coverage_cell_count": None,
            "editor_persistence_state": "not_applicable",
            "vector_persistence_state": "not_applicable",
            "allele_persistence_state": "not_applicable",
            "coverage_durability_state": "not_applicable",
            "persistence_evidence_basis": "not_applicable",
            "followup_disposition_observed": "not_applicable",
            "provenance": measured_provenance("observation"),
            "direct_empirical": True,
            "direct_measurement": True,
            "description": "TEST-ONLY invented observation.",
        }

    requirements, qc_records, observations = [], [], []
    obs_counter = 0
    for domain in EMPIRICAL_DOMAINS:
        dcode = domain.split(".")[0]
        for role in empirical.DOMAIN_ROLES[domain]:
            assay = assay_for(domain, role)
            kind = assay["endpoint_kind"]
            for arm in arms:
                req_id = f"TEST-REQ-{dcode}-{role}-{arm['arm_id']}"
                requirement = {
                    "requirement_id": req_id,
                    "domain": domain,
                    "role": role,
                    "arm_id": arm["arm_id"],
                    "stratum_id": arm["stratum_id"],
                    "cohort_id": arm["cohort_id"],
                    "assay_id": assay["assay_id"],
                    "native_unit": assay["unit"],
                    "schedule": schedule_for(domain, role),
                    "provenance": measured_provenance("requirement"),
                    "description": "TEST-ONLY invented prespecified requirement.",
                }
                requirements.append(requirement)
                for component in sorted(QC_PROFILE_COMPONENTS[assay["qc_profile"]]):
                    qc_records.append({
                        "qc_id": f"TEST-QC-{req_id}-{component}",
                        "requirement_id": req_id,
                        "assay_id": assay["assay_id"],
                        "arm_id": arm["arm_id"],
                        "stratum_id": arm["stratum_id"],
                        "cohort_id": arm["cohort_id"],
                        "component": component,
                        "status": "passed",
                        "provenance": measured_provenance("QC"),
                        "direct_empirical": True,
                        "direct_measurement": True,
                        "description": f"TEST-ONLY passed {component} QC.",
                    })
                for unit in [
                    item for item in units
                    if item["stratum_id"] == arm["stratum_id"] and item["unit_id"] in arm["analyzed_unit_ids"]
                ]:
                    for schedule_entry in requirement["schedule"]:
                        time, phase = schedule_entry["time"], schedule_entry["phase"]
                        if domain == D5 and role == "per_region_compartment_niche_construct_coverage":
                            for region_id, count, fraction in (
                                ("TEST-region-A", 85, Decimal("0.85")),
                                ("TEST-region-B", 75, Decimal("0.75")),
                            ):
                                obs_counter += 1
                                observation = base_observation(
                                    f"TEST-OBS-{obs_counter:04d}", domain, role, requirement,
                                    arm, unit, time, phase, assay,
                                )
                                observation["region_id"] = region_id
                                observation["scope_region_ids"] = ["TEST-region-A", "TEST-region-B"]
                                observation["region_target_count"] = 100
                                observation["region_coverage_count"] = count
                                observation["region_coverage_fraction"] = fraction
                                observations.append(observation)
                            continue
                        obs_counter += 1
                        observation = base_observation(
                            f"TEST-OBS-{obs_counter:04d}", domain, role, requirement,
                            arm, unit, time, phase, assay,
                        )
                        if domain == D1:
                            observation["native_text"] = "TEST-ONLY measured scope identity record."
                        elif domain == D2:
                            if kind == "assay_qualification":
                                observation["native_text"] = "TEST-ONLY qualified cell-resolved assay and LOD/LOQ declared."
                            else:
                                observation["target_count"] = 100
                                observation["reached_count"] = 80
                                if role == "treated_comparator_reach_denominator":
                                    stratum_suffix = arm["stratum_id"].split("-")[-1]
                                    observation["paired_comparator_arm_id"] = (
                                        f"TEST-ARM-CONTROL-{stratum_suffix}"
                                        if arm["exposure_group"] == "treated"
                                        else arm["arm_id"]
                                    )
                        elif domain == D3:
                            observation.update({
                                "target_count": 100,
                                "reached_count": 80,
                                "intended_edited_count": 60,
                                "monoallelic_intended_count": 45,
                                "biallelic_intended_count": 15,
                                "allele_state_declared": True,
                                "intended_genotype_basis": "direct_per_cell_genotype",
                            })
                            if role == "bulk_proxy_exclusion_and_validated_equivalent":
                                observation["native_text"] = "TEST-ONLY direct cell-resolved genotype excludes bulk NGS/VAF proxies."
                        elif domain == D4:
                            observation["repair_policy"] = "all_cells_reported"
                            if role == "no_best_of_n_repair":
                                observation["native_text"] = "TEST-ONLY all cells reported; no best-of-n repair."
                            else:
                                observation.update({
                                    "partition_target_count": 100,
                                    "partition_reached_count": 80,
                                    "partition_edited_count": 60,
                                    "partition_unedited_count": 30,
                                    "partition_bystander_count": 5,
                                    "partition_indel_count": 5,
                                    "partition_ambiguous_count": 0,
                                    "partition_monoallelic_intended_count": 45,
                                    "partition_biallelic_intended_count": 15,
                                    "partition_allele_state_declared": True,
                                    "intended_genotype_basis": "direct_per_cell_genotype",
                                })
                        elif domain == D5:
                            observation["scope_region_ids"] = ["TEST-region-A", "TEST-region-B"]
                            if role == "declared_minimum_and_quantiles":
                                observation["observed_minimum_fraction"] = Decimal("0.75")
                                observation["quantile_values"] = [
                                    Decimal("0.75"), Decimal("0.80"), Decimal("0.85"),
                                ]
                            elif role == "sectoral_skip_heterogeneity_visibility":
                                observation["native_text"] = "TEST-ONLY uniform pattern above declared minimum."
                                observation["regional_pattern"] = "uniform"
                                observation["affected_region_ids"] = []
                            elif role == "region_scope_binding_and_no_mean_rescue":
                                observation["native_text"] = "TEST-ONLY declared region scope bound without mean rescue."
                        elif domain == D6:
                            counts = {Decimal(2): 60, Decimal(3): 55, Decimal(4): 50, Decimal(5): 45, Decimal(6): 40}
                            if role in ("primary_and_followup_coverage", "withdrawal_turnover_redose_transitions"):
                                observation["coverage_target_count"] = 100
                                observation["coverage_cell_count"] = counts[time]
                            elif role == "common_completers_attrition_loss":
                                observation["followup_disposition_observed"] = "completed"
                                observation["native_text"] = "TEST-ONLY completed follow-up retained."
                            elif role == "persistence_not_cell_coverage_durability":
                                observation.update({
                                    "native_text": "TEST-ONLY direct cell coverage durability distinct from persistence.",
                                    "editor_persistence_state": "persistent",
                                    "vector_persistence_state": "not_applicable",
                                    "allele_persistence_state": "persistent",
                                    "coverage_durability_state": "partial",
                                    "persistence_evidence_basis": "direct_cell_coverage",
                                })
                        observations.append(observation)
    requirements_by_domain = {domain: [] for domain in EMPIRICAL_DOMAINS}
    for requirement in requirements:
        requirements_by_domain[requirement["domain"]].append(requirement["requirement_id"])
    ledger = {
        domain: {
            "status": "sufficient_for_research_evidence",
            "provenance": measured_provenance("ledger"),
            "requirements_prespecified": True,
            "arm_ids": sorted(arm_ids),
            "stratum_ids": sorted(stratum_ids),
            "required_requirement_ids": sorted(requirements_by_domain[domain]),
            "limitations": "TEST-ONLY declared sufficient scope; nonbiological fixture.",
        }
        for domain in EMPIRICAL_DOMAINS
    }
    return {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": "TEST-ONLY-DATASET",
        "scope_id": "TEST-ONLY-SCOPE",
        "model_class": model_class,
        "design_class": design_class,
        "species_id": species,
        "model_id": model_id,
        "branch_id": branch,
        "target_tissue_id": target_tissue,
        "target_cell_type_id": target_cell,
        "target_compartment_id": target_comp,
        "target_region_id": target_region,
        "target_construct_id": target_construct,
        "target_body_site_id": target_body,
        "target_population_id": target_pop,
        "target_population_description": "TEST-ONLY invented nonbiological target population.",
        "unit_kind": unit_kind,
        "time_origin_id": t_origin,
        "time_unit": time_unit,
        "index_exposure": exposure,
        "research_scope": research_scope,
        "design_reporting": design_reporting,
        "observational_design": observational,
        "longitudinal_design": longitudinal,
        "provenance": measured_provenance("dataset"),
        "strata": strata,
        "arms": arms,
        "assignment_components": components,
        "units": units,
        "requirements": requirements,
        "assays": [assays[key] for key in sorted(assays)],
        "qc_records": qc_records,
        "observations": observations,
        "inventory_records": [],
        "evidence_ledger": ledger,
        "limitations": "TEST-ONLY invented nonbiological fixture for API tests; no real animal, human, ex-vivo, delivery, editing, safety, efficacy, or clinical claim.",
    }


def requirement_for(document, domain, role, arm_id=None, stratum_id=None):
    return next(
        item for item in document["requirements"]
        if item["domain"] == domain and item["role"] == role
        and (arm_id is None or item["arm_id"] == arm_id)
        and (stratum_id is None or item["stratum_id"] == stratum_id)
    )


def assay_for_requirement(document, requirement):
    return next(item for item in document["assays"] if item["assay_id"] == requirement["assay_id"])


def observations_for(document, domain, role, arm_id=None, unit_id=None, time=None, region_id=None):
    return [
        item for item in document["observations"]
        if item["domain"] == domain and item["role"] == role
        and (arm_id is None or item["arm_id"] == arm_id)
        and (unit_id is None or item["unit_id"] == unit_id)
        and (time is None or item["scheduled_time"] == Decimal(time))
        and (region_id is None or item["region_id"] == region_id)
    ]


def observation_for(document, domain, role, arm_id=None, unit_id=None, time=None, region_id=None):
    return observations_for(document, domain, role, arm_id, unit_id, time, region_id)[0]


class DeliveryCoveragePositiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_document()
        cls.human_observational = measured_document(
            model_class="human", design_class="human_observational"
        )
        cls.human_interventional = measured_document(
            model_class="human", design_class="human_interventional"
        )
        cls.ex_vivo = measured_document(
            model_class="ex_vivo", design_class="ex_vivo_modified_cell_product", ex_vivo=True
        )

    def assert_eligible(self, document):
        report = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(document))
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertTrue(report["research_completeness"]["treated_scope_measured"])
        for domain in EMPIRICAL_DOMAINS:
            gate = report["evidence_gates"][domain]
            self.assertEqual("measured_complete_for_research_evidence", gate["evidence_status"], domain)
            self.assertTrue(gate["gate_passed_for_research_evidence"], domain)
            self.assertEqual([], gate["blocking_codes"], domain)
        self.assertEqual(SCHEMA_ID, report["schema_id"])
        self.assertEqual(INPUT_SCHEMA_ID, report["input_schema_id"])
        self.assertEqual(SCOPE_KEY, report["scope_key"])
        self.assertTrue(report["research_only"])
        self.assertEqual("declared_unverified", report["scope_provenance"])
        self.assertFalse(report["scope_authenticated"])
        for flag in report["claim_flags"].values():
            self.assertFalse(flag)
        self.assertEqual(set(NONCLAIMS), set(report["nonclaims"]))
        self.assertEqual(list(LIMITATIONS), report["method_limitations"])
        return report

    def test_positive_paths_animal_human_interventional_observational_ex_vivo(self):
        for label, document in (
            ("animal", self.animal),
            ("human_observational", self.human_observational),
            ("human_interventional", self.human_interventional),
            ("ex_vivo", self.ex_vivo),
        ):
            with self.subTest(label=label):
                report = self.assert_eligible(document)
                self.assertGreater(len(report["observation_assessments"]), 100)
                self.assertGreater(len(report["qc_assessments"]), 100)
                for row in report["allocation_conservation"]:
                    self.assertTrue(row["allocation_partition_conservation"])
                    self.assertTrue(row["enrollment_allocation_conservation"])
                for row in report["independence_accounting"]:
                    self.assertGreaterEqual(row["analyzed_n"], 2)
                    self.assertGreaterEqual(row["analyzed_independent_component_n"], 2)
                    self.assertTrue(row["completeness_floor_is_not_power"])
                self.assertEqual(144, report["resource_usage"]["budget"]["required_combinations"])
                self.assertGreater(report["resource_usage"]["budget"]["spatial_work"], 0)
                self.assertGreater(report["resource_usage"]["budget"]["longitudinal_work"], 0)
                self.assertEqual(D1, report["domain_summaries"][D1]["domain"])
                rows = report["domain_summaries"][D4]["partition_conservation_rows"]
                self.assertTrue(rows)
                self.assertTrue(rows[0]["whole_target_and_among_reached_fractions_distinct"])
                self.assertEqual(
                    {"numerator": 60, "denominator": 100},
                    rows[0]["intended_only_over_target"],
                )
                self.assertEqual(
                    {"numerator": 60, "denominator": 80},
                    rows[0]["intended_only_among_reached"],
                )

    def test_two_strata_exact_per_arm_stratum_roles_and_controls(self):
        document = measured_document(two_strata=True)
        report = self.assert_eligible(document)
        self.assertEqual(2, len(report["strata"]))
        self.assertEqual(4, len(report["arms"]))
        strata_ids = {item["stratum_id"] for item in document["strata"]}
        arm_ids = {item["arm_id"] for item in document["arms"]}
        for domain in EMPIRICAL_DOMAINS:
            self.assertEqual(sorted(arm_ids), sorted(report["evidence_gates"][domain]["applicability"]["arm_ids"]))
            self.assertEqual(sorted(strata_ids), sorted(report["evidence_gates"][domain]["applicability"]["stratum_ids"]))
            rows = report["domain_summaries"][domain]["requirement_rows"]
            self.assertEqual(
                {(arm["arm_id"], arm["stratum_id"], role) for arm in document["arms"]
                 for role in empirical.DOMAIN_ROLES[domain]},
                {(row["arm_id"], row["stratum_id"], row["role"]) for row in rows},
            )
            for row in rows:
                self.assertTrue(row["complete"], (domain, row["role"], row["arm_id"], row["blocking_codes"]))

    def test_ex_vivo_product_and_recipient_chains_and_shared_lot_correlation(self):
        report = self.assert_eligible(self.ex_vivo)
        coverage = report["domain_summaries"][D6]["coverage_rows"]
        self.assertTrue(coverage)
        self.assertTrue(report["input_summary"]["native_eligible_design"])
        contexts = {
            assay["system_context"] for assay in self.ex_vivo["assays"]
        }
        self.assertEqual({"ex_vivo_product", "in_vivo"}, contexts)
        # Shared manufacturing lot clusters independent constructs; two lots in one arm is a floor.
        document = copy.deepcopy(self.ex_vivo)
        treated_units = [
            unit for unit in document["units"]
            if unit["unit_id"] in next(a for a in document["arms"] if a["arm_id"] == "TEST-ARM-TREATED-1")["analyzed_unit_ids"]
        ]
        shared = treated_units[0]["assignment_component_ids"][0]
        for unit in treated_units[1:]:
            unit["assignment_component_ids"] = [shared]
        # Remove the now-unused cluster component so only the shared manufacturing lot remains.
        used = {cid for unit in document["units"] for cid in unit["assignment_component_ids"]}
        document["assignment_components"] = [
            item for item in document["assignment_components"] if item["component_id"] in used
        ]
        blocked = assess_delivery_cell_coverage_empirical_input(document)
        self.assertEqual("none", blocked["research_completeness"]["maximum_positive_claim"])
        self.assertIn("analysis_independent_unit_floor", blocked["evidence_gates"][D1]["blocking_codes"])

    def test_ex_vivo_chain_substitution_fails(self):
        document = copy.deepcopy(self.ex_vivo)
        for assay in document["assays"]:
            if assay["system_context"] == "ex_vivo_product":
                assay["system_context"] = "in_vivo"
                assay["post_administration_in_vivo"] = True
                assay["matrix"] = "tissue"
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn("ex_vivo_product_chain_missing", report["evidence_gates"][D1]["blocking_codes"])

        document = copy.deepcopy(self.ex_vivo)
        for assay in document["assays"]:
            if assay["system_context"] == "in_vivo":
                assay["system_context"] = "ex_vivo_product"
                assay["post_administration_in_vivo"] = False
                assay["matrix"] = "cell_product"
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn("ex_vivo_recipient_chain_missing", report["evidence_gates"][D1]["blocking_codes"])
        self.assertIn("ex_vivo_recipient_chain_missing", report["evidence_gates"][D6]["blocking_codes"])

    def test_demo_is_visible_synthetic_empty_failing_nonbiological(self):
        raw = EXAMPLE_PATH.read_bytes()
        document = load_delivery_cell_coverage_empirical_input(EXAMPLE_PATH)
        self.assertIn(TEST_ONLY, raw.decode("utf-8"))
        self.assertIn("nonbiological", raw.decode("utf-8").lower())
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("insufficient", report["research_completeness"]["evidence_status"])
        self.assertEqual([], report["observations"])
        self.assertEqual(["in_silico"], report["input_summary"]["inventory_only_contexts"])
        self.assertTrue(report["input_summary"]["non_native_or_inventory_records_inventoried_only"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertEqual("not_assessed", report["evidence_gates"][domain]["evidence_status"])
        encoded = encode_delivery_cell_coverage_empirical(report)
        self.assertTrue(ARTIFACT_PATH.is_file())
        self.assertEqual(encoded, ARTIFACT_PATH.read_bytes())
        self.assertIn(TEST_ONLY.encode("utf-8"), encoded)
        self.assertEqual(1, len({hashlib.sha256(encoded).hexdigest()}))


class DeliveryCoverageMutationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_document()

    def assert_eligible(self, document):
        report = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(document))
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        return report

    def assert_domain_blocked(self, document, domain, code=None):
        report = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(document))
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        gate = report["evidence_gates"][domain]
        self.assertFalse(gate["gate_passed_for_research_evidence"], domain)
        if code is not None:
            self.assertIn(code, gate["blocking_codes"], gate["blocking_codes"])
        return report

    def test_exhaustive_per_arm_stratum_role_deletion_and_substitution(self):
        source = measured_document(two_strata=True)
        arm_ids = sorted(item["arm_id"] for item in source["arms"])
        self.assertEqual(4, len(arm_ids))
        for domain in EMPIRICAL_DOMAINS:
            for role in empirical.DOMAIN_ROLES[domain]:
                for arm in arm_ids:
                    with self.subTest(mode="delete", domain=domain, role=role, arm=arm):
                        document = copy.deepcopy(source)
                        target_req = requirement_for(document, domain, role, arm_id=arm)
                        req_id = target_req["requirement_id"]
                        document["requirements"] = [
                            item for item in document["requirements"] if item["requirement_id"] != req_id
                        ]
                        document["qc_records"] = [
                            item for item in document["qc_records"] if item["requirement_id"] != req_id
                        ]
                        document["observations"] = [
                            item for item in document["observations"] if item["requirement_id"] != req_id
                        ]
                        ledger = document["evidence_ledger"][domain]
                        ledger["required_requirement_ids"] = [
                            item for item in ledger["required_requirement_ids"] if item != req_id
                        ]
                        report = self.assert_domain_blocked(document, domain, "mandatory_domain_role_missing")
                        self.assertIn("mandatory_domain_role_missing", report["evidence_gates"][domain]["blocking_codes"])
                    with self.subTest(mode="substitute", domain=domain, role=role, arm=arm):
                        document = copy.deepcopy(source)
                        target_req = requirement_for(document, domain, role, arm_id=arm)
                        expected_kind = ROLE_ENDPOINT_KIND[domain][role]
                        wrong_assay = next(
                            item["assay_id"] for item in document["assays"]
                            if item["endpoint_kind"] != expected_kind
                        )
                        target_req["assay_id"] = wrong_assay
                        self.assert_domain_blocked(document, domain, "endpoint_identity_mismatch")

    def test_d1_scope_identity_orthogonality_ploidy_nested_and_baseline_conservation(self):
        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D1, "target_cell_identity_ploidy_cell_cycle", arm_id="TEST-ARM-TREATED-1")
        obs["target_cell_identity"] = document["index_exposure"]["route"]
        report = self.assert_domain_blocked(document, D1, "target_identity_not_orthogonal")
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D1, "target_cell_identity_ploidy_cell_cycle", arm_id="TEST-ARM-TREATED-1")
        obs["ploidy_context"] = "unknown"
        self.assert_domain_blocked(document, D1, "d1_ploidy_context_unresolved")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D1, "schedule_time_origin_and_nested_sampling", arm_id="TEST-ARM-TREATED-1")
        obs["nested_sampling_declared"] = None
        self.assert_domain_blocked(document, D1, "d1_nested_sampling_missing")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D1, "target_tissue_cell_compartment_region_body_site", arm_id="TEST-ARM-TREATED-1")
        obs["target_region_id"] = "TEST-OTHER-REGION"
        self.assert_domain_blocked(document, D1, "d1_target_scope_fields_mismatch")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D1, "species_model_branch_scope", arm_id="TEST-ARM-TREATED-1")
        obs["target_population_id"] = "TEST-OTHER-POPULATION"
        self.assert_domain_blocked(document, D1, "d1_target_population_scope_mismatch")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D1, "editor_vector_guide_product_formulation_route", arm_id="TEST-ARM-TREATED-1")
        obs["route"] = "TEST-other-route"
        self.assert_domain_blocked(document, D1, "d1_route_mismatch")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D1, "editor_vector_guide_product_formulation_route", arm_id="TEST-ARM-TREATED-1")
        obs["formulation_component_signature"] = "forged-signature"
        self.assert_domain_blocked(document, D1, "d1_component_route_scope_mismatch")

        document = copy.deepcopy(self.animal)
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-TREATED-1")
        arm["analyzed_unit_ids"] = arm["analyzed_unit_ids"][:1]
        report = self.assert_domain_blocked(document, D1, "allocation_conservation")
        self.assertTrue(any(
            not row["allocation_partition_conservation"] for row in report["allocation_conservation"]
        ))

        document = copy.deepcopy(self.animal)
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-TREATED-1")
        removed = arm["analyzed_unit_ids"].pop()
        arm["unknown_analysis_unit_ids"] = [removed]
        self.assert_domain_blocked(document, D1, "unresolved_unknown_analysis_units")

        document = copy.deepcopy(self.animal)
        document["research_scope"]["control_scope"]["vehicle"]["required"] = False
        self.assert_domain_blocked(document, D1, "control_scope_requires_control")

        document = copy.deepcopy(self.animal)
        document["research_scope"]["control_scope"] = {}
        self.assert_domain_blocked(document, D1, "undeclared_control_kind")

        document = copy.deepcopy(measured_document(units_per_arm=3))
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-TREATED-1")
        excluded_unit = arm["analyzed_unit_ids"].pop()
        arm["excluded"] = [{"unit_id": excluded_unit, "reason": "TEST-ONLY declared death exclusion retained in baseline denominator."}]
        document["observations"] = [
            item for item in document["observations"] if item["unit_id"] != excluded_unit
        ]
        report = self.assert_eligible(document)
        row = next(item for item in report["allocation_conservation"] if item["arm_id"] == "TEST-ARM-TREATED-1")
        self.assertEqual([excluded_unit], row["excluded_unit_ids"])
        self.assertEqual(3, row["allocated_n"])
        self.assertEqual(2, row["analyzed_n"])
        self.assertTrue(row["allocation_partition_conservation"])
        mirror = next(
            item for item in report["domain_summaries"][D1]["allocation_conservation_mirror"]
            if item["arm_id"] == "TEST-ARM-TREATED-1"
        )
        self.assertEqual(1, mirror["excluded_n"])

        document = copy.deepcopy(self.animal)
        document["observations"] = [
            item for item in document["observations"]
            if not (item["domain"] == D4 and item["role"] == "no_best_of_n_repair"
                    and item["arm_id"] == "TEST-ARM-TREATED-1")
        ]
        document["evidence_ledger"][D4]["required_requirement_ids"] = [
            item for item in document["evidence_ledger"][D4]["required_requirement_ids"]
            if item != requirement_for(document, D4, "no_best_of_n_repair", arm_id="TEST-ARM-TREATED-1")["requirement_id"]
        ]
        req_id = requirement_for(document, D4, "no_best_of_n_repair", arm_id="TEST-ARM-TREATED-1")["requirement_id"]
        document["requirements"] = [item for item in document["requirements"] if item["requirement_id"] != req_id]
        document["qc_records"] = [item for item in document["qc_records"] if item["requirement_id"] != req_id]
        self.assert_domain_blocked(document, D4, "mandatory_domain_role_missing")

    def test_d2_reach_bounds_states_comparator_and_control_binding(self):
        document = copy.deepcopy(self.animal)
        for role in ("target_cell_reach_primary_time", "treated_comparator_reach_denominator"):
            obs = observation_for(document, D2, role, arm_id="TEST-ARM-TREATED-1")
            obs["reached_count"] = 101
        self.assert_domain_blocked(document, D2, "d2_reach_exceeds_target")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D2, "target_cell_reach_primary_time", arm_id="TEST-ARM-TREATED-1")
        obs.update({
            "detection_status": "below_lod",
            "reached_count": None,
            "native_value": None,
            "lod": Decimal("0.01"),
        })
        observations = observations_for(document, D2, "target_cell_reach_primary_time", arm_id="TEST-ARM-TREATED-1")
        for item in observations[1:]:
            item.update({"detection_status": "below_lod", "reached_count": None, "native_value": None})
        report = assess_delivery_cell_coverage_empirical_input(document)
        state_obs = observation_for(report, D2, "target_cell_reach_primary_time", arm_id="TEST-ARM-TREATED-1")
        self.assertIsNone(state_obs["reached_count"])
        self.assertEqual("below_lod", state_obs["detection_status"])
        self.assertEqual(Decimal("0.01"), state_obs["lod"])
        self.assertNotIn("observed_zero", report["domain_summaries"][D2]["observed_zero_record_ids"])
        self.assertIn(state_obs["observation_id"], report["domain_summaries"][D2]["below_lod_record_ids"])
        self.assertNotIn(state_obs["observation_id"], report["domain_summaries"][D2]["positive_record_ids"])

        document = copy.deepcopy(self.animal)
        for role in ("target_cell_reach_primary_time", "treated_comparator_reach_denominator"):
            for obs in observations_for(document, D2, role, arm_id="TEST-ARM-TREATED-1"):
                obs["reached_count"] = 0
                obs["detection_status"] = "assessed"
        self.assert_domain_blocked(document, D2, "d2_zero_state_mismatch")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D2, "treated_comparator_reach_denominator", arm_id="TEST-ARM-TREATED-1")
        obs["paired_comparator_arm_id"] = "TEST-ARM-TREATED-1"
        self.assert_domain_blocked(document, D2, "d2_paired_comparator_not_matched_control")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D2, "treated_comparator_reach_denominator", arm_id="TEST-ARM-CONTROL-1")
        obs["paired_comparator_arm_id"] = "TEST-ARM-TREATED-1"
        self.assert_domain_blocked(document, D2, "d2_control_comparator_binding_invalid")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D2, "qualified_cell_resolved_assay_and_lod_loq", arm_id="TEST-ARM-TREATED-1")
        obs["native_text"] = None
        self.assert_domain_blocked(document, D2, "d2_assay_qualification_text_missing")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D2, "target_cell_reach_primary_time", arm_id="TEST-ARM-TREATED-1")
        obs["target_count"] = 99
        self.assert_domain_blocked(document, D2, "d2_d3_target_denominator_mismatch")

        document = copy.deepcopy(measured_document(two_strata=True))
        obs = observation_for(document, D2, "treated_comparator_reach_denominator", arm_id="TEST-ARM-TREATED-2")
        obs["paired_comparator_arm_id"] = "TEST-ARM-CONTROL-1"
        report = self.assert_domain_blocked(document, D2, "d2_paired_comparator_not_matched_control")
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])

    def test_d3_vaf_proxy_rejection_allele_state_and_denominator_conservation(self):
        for role in empirical.DOMAIN_ROLES[D3]:
            with self.subTest(role=role):
                document = copy.deepcopy(self.animal)
                for obs in observations_for(document, D3, role, arm_id="TEST-ARM-TREATED-1"):
                    obs["intended_genotype_basis"] = "bulk_vaf_proxy"
                self.assert_domain_blocked(document, D3, "bulk_proxy_intended_edit_rejected")

        document = copy.deepcopy(self.animal)
        assay = assay_for_requirement(
            document, requirement_for(document, D3, "cell_resolved_intended_edit", arm_id="TEST-ARM-TREATED-1")
        )
        assay["method_class"] = "bulk_ngs_amplicon"
        assay["cellular_resolution"] = "bulk"
        self.assert_domain_blocked(document, D3, "assay_method_incompatible")
        self.assert_domain_blocked(document, D3, "cell_resolved_resolution_required")

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D3, "cell_resolved_intended_edit", arm_id="TEST-ARM-TREATED-1")
        obs["monoallelic_intended_count"] = 44
        self.assert_domain_blocked(document, D3, "d3_allele_state_partition_conservation")

        document = copy.deepcopy(self.animal)
        for role in empirical.DOMAIN_ROLES[D3]:
            for obs in observations_for(document, D3, role, arm_id="TEST-ARM-TREATED-1"):
                obs["intended_edited_count"] = 81
                obs["monoallelic_intended_count"] = 61
                obs["biallelic_intended_count"] = 20
        self.assert_domain_blocked(document, D3, "d3_intended_exceeds_reached")

        document = copy.deepcopy(self.animal)
        for role in empirical.DOMAIN_ROLES[D3]:
            for obs in observations_for(document, D3, role, arm_id="TEST-ARM-TREATED-1"):
                obs["allele_state_declared"] = False
        self.assert_domain_blocked(document, D3, "d3_allele_state_not_declared")

        document = copy.deepcopy(self.animal)
        for role in empirical.DOMAIN_ROLES[D3]:
            for obs in observations_for(document, D3, role, arm_id="TEST-ARM-TREATED-1"):
                obs["ploidy_context"] = "haploid"
        self.assert_domain_blocked(document, D3, "d3_diploid_context_required")

        document = copy.deepcopy(self.animal)
        assay = assay_for_requirement(
            document,
            requirement_for(document, D3, "bulk_proxy_exclusion_and_validated_equivalent", arm_id="TEST-ARM-TREATED-1"),
        )
        assay["validated_equivalent_declared"] = True
        assay["validated_equivalent_justification"] = "TEST-ONLY validated equivalence rationale."
        assay["method_class"] = "validated_equivalent_cell_assay"
        assay["cellular_resolution"] = "cell_resolved_validated_equivalent"
        for obs in observations_for(
            document, D3, "bulk_proxy_exclusion_and_validated_equivalent"
        ):
            obs["intended_genotype_basis"] = "cell_resolved_validated_equivalent"
        self.assert_eligible(document)

        document = copy.deepcopy(self.animal)
        for obs in observations_for(
            document, D3, "bulk_proxy_exclusion_and_validated_equivalent", arm_id="TEST-ARM-TREATED-1"
        ):
            obs["intended_genotype_basis"] = "cell_resolved_validated_equivalent"
        self.assert_domain_blocked(document, D3, "validated_equivalent_basis_without_assay_validation")

    def test_d4_partition_conservation_bystander_indel_visibility_and_repair_policy(self):
        document = copy.deepcopy(self.animal)
        for role in (
            "mutually_exclusive_target_partition",
            "allele_state_partition_conservation",
            "detection_state_visibility",
        ):
            for obs in observations_for(document, D4, role, arm_id="TEST-ARM-TREATED-1"):
                obs["partition_bystander_count"] = None
        self.assert_domain_blocked(document, D4, "d4_partition_counts_missing")

        document = copy.deepcopy(self.animal)
        for role in (
            "mutually_exclusive_target_partition",
            "allele_state_partition_conservation",
            "detection_state_visibility",
        ):
            for obs in observations_for(document, D4, role, arm_id="TEST-ARM-TREATED-1"):
                obs["partition_indel_count"] = 4
        self.assert_domain_blocked(document, D4, "d4_exclusive_partition_conservation")

        document = copy.deepcopy(self.animal)
        for role in empirical.DOMAIN_ROLES[D4]:
            for obs in observations_for(document, D4, role, arm_id="TEST-ARM-TREATED-1"):
                obs["repair_policy"] = "best_of_n"
        self.assert_domain_blocked(document, D4, "best_of_n_or_unresolved_repair_policy")

        document = copy.deepcopy(self.animal)
        for role in (
            "mutually_exclusive_target_partition",
            "allele_state_partition_conservation",
            "detection_state_visibility",
        ):
            for obs in observations_for(document, D4, role, arm_id="TEST-ARM-TREATED-1"):
                obs["partition_allele_state_declared"] = False
        self.assert_domain_blocked(document, D4, "d4_partition_allele_state_not_declared")

        document = copy.deepcopy(self.animal)
        for role in empirical.DOMAIN_ROLES[D4]:
            for obs in observations_for(document, D4, role, arm_id="TEST-ARM-TREATED-1"):
                if obs["role"] != "no_best_of_n_repair":
                    obs["partition_unedited_count"] = 19
        self.assert_domain_blocked(document, D4, "d4_unedited_misses_unreached")

        document = copy.deepcopy(self.animal)
        for role in empirical.DOMAIN_ROLES[D3]:
            for obs in observations_for(document, D3, role, arm_id="TEST-ARM-TREATED-1"):
                obs["intended_edited_count"] = 59
                obs["monoallelic_intended_count"] = 44
        self.assert_domain_blocked(document, D4, "intended_only_exceeds_intended_edited")

    def test_d5_regional_minimum_missing_region_quantiles_heterogeneity_and_mean_no_rescue(self):
        document = copy.deepcopy(self.animal)
        obs = observation_for(
            document, D5, "per_region_compartment_niche_construct_coverage",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1", region_id="TEST-region-B",
        )
        obs["region_coverage_count"] = 40
        obs["region_coverage_fraction"] = Decimal("0.40")
        self.assert_domain_blocked(document, D5, "d5_region_below_declared_minimum")
        report = self.assert_domain_blocked(document, D5, "d5_uniform_with_below_minimum_region")
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])

        document = copy.deepcopy(self.animal)
        document["observations"] = [
            item for item in document["observations"]
            if not (
                item["domain"] == D5
                and item["role"] == "per_region_compartment_niche_construct_coverage"
                and item["arm_id"] == "TEST-ARM-TREATED-1"
                and item["unit_id"] == "TEST-UNIT-1-TREATED-1"
                and item["region_id"] == "TEST-region-B"
            )
        ]
        self.assert_domain_blocked(document, D5, "d5_region_coverage_missing")

        document = copy.deepcopy(self.animal)
        for obs in observations_for(document, D5, "declared_minimum_and_quantiles", arm_id="TEST-ARM-TREATED-1"):
            obs["observed_minimum_fraction"] = Decimal("0.85")
        self.assert_domain_blocked(document, D5, "d5_observed_minimum_mismatch")

        document = copy.deepcopy(self.animal)
        for obs in observations_for(document, D5, "declared_minimum_and_quantiles", arm_id="TEST-ARM-TREATED-1"):
            obs["quantile_values"] = [Decimal("0.75"), Decimal("0.80"), Decimal("0.90")]
        self.assert_domain_blocked(document, D5, "d5_quantile_out_of_range")

        document = copy.deepcopy(self.animal)
        for obs in observations_for(document, D5, "sectoral_skip_heterogeneity_visibility", arm_id="TEST-ARM-TREATED-1"):
            obs["regional_pattern"] = "sectoral_skip"
        self.assert_domain_blocked(document, D5, "d5_heterogeneity_affected_missing")

        document = copy.deepcopy(self.animal)
        for obs in observations_for(document, D5, "sectoral_skip_heterogeneity_visibility", arm_id="TEST-ARM-TREATED-1"):
            obs["regional_pattern"] = "sectoral_skip"
            obs["affected_region_ids"] = ["TEST-region-A"]
        report = self.assert_domain_blocked(document, D5, "d5_sectoral_skip_affected_mismatch")
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])

        document = copy.deepcopy(self.animal)
        for obs in observations_for(document, D5, "region_scope_binding_and_no_mean_rescue", arm_id="TEST-ARM-TREATED-1"):
            obs["scope_region_ids"] = ["TEST-region-A"]
        self.assert_domain_blocked(document, D5, "d5_region_scope_binding_mismatch")

        document = copy.deepcopy(self.animal)
        for obs in observations_for(
            document, D5, "per_region_compartment_niche_construct_coverage", arm_id="TEST-ARM-TREATED-1"
        ):
            if obs["unit_id"] == "TEST-UNIT-1-TREATED-1":
                obs["region_coverage_fraction"] = Decimal("0.80")
        self.assert_domain_blocked(document, D5, "d5_region_coverage_fraction_mismatch")

        # A high mean cannot rescue a missing or low declared region.
        document = copy.deepcopy(self.animal)
        for obs in observations_for(
            document, D5, "per_region_compartment_niche_construct_coverage",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1", region_id="TEST-region-B",
        ):
            obs["region_coverage_count"] = 20
            obs["region_coverage_fraction"] = Decimal("0.20")
        for obs in observations_for(
            document, D5, "declared_minimum_and_quantiles",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1",
        ):
            obs["observed_minimum_fraction"] = Decimal("0.20")
            obs["quantile_values"] = [Decimal("0.20"), Decimal("0.50"), Decimal("0.85")]
        for obs in observations_for(
            document, D5, "sectoral_skip_heterogeneity_visibility",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1",
        ):
            obs["regional_pattern"] = "sectoral_skip"
            obs["affected_region_ids"] = ["TEST-region-B"]
        report = self.assert_domain_blocked(document, D5, "d5_declared_minimum_not_met")
        self.assertIn("d5_region_below_declared_minimum", report["evidence_gates"][D5]["blocking_codes"])

    def test_d6_longitudinal_clock_no_locf_target_denominator_and_persistence_distinction(self):
        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D6, "primary_and_followup_coverage", arm_id="TEST-ARM-TREATED-1")
        obs["actual_time"] = Decimal("2.5")
        self.assert_domain_blocked(document, D6, "schedule_mismatch")

        document = copy.deepcopy(self.animal)
        obs = observation_for(
            document, D6, "primary_and_followup_coverage",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1", time=4,
        )
        obs["coverage_target_count"] = 101
        self.assert_domain_blocked(document, D6, "d6_target_denominator_changed")

        document = copy.deepcopy(self.animal)
        target = observation_for(
            document, D6, "primary_and_followup_coverage",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1", time=4,
        )
        document["observations"] = [
            item for item in document["observations"]
            if item["observation_id"] != target["observation_id"]
        ]
        report = self.assert_domain_blocked(document, D6, "missing_required_record")
        row = next(
            row for row in report["domain_summaries"][D6]["requirement_rows"]
            if row["role"] == "primary_and_followup_coverage" and row["arm_id"] == "TEST-ARM-TREATED-1"
        )
        self.assertFalse(row["complete"])
        self.assertIn("TEST-UNIT-1-TREATED-1", row["time_rows"][-1]["missing_unit_ids"])

        document = copy.deepcopy(self.animal)
        obs = observation_for(
            document, D6, "primary_and_followup_coverage",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1", time=4,
        )
        obs["status"] = "missing"
        obs["status_reason"] = "TEST-ONLY missed visit without exit documentation."
        obs["detection_status"] = "unknown"
        obs["native_value"] = None
        obs["native_text"] = None
        obs["coverage_cell_count"] = None
        obs["coverage_target_count"] = 100
        self.assert_domain_blocked(document, D6, "nonmeasured_required_record")

        document = copy.deepcopy(self.animal)
        for obs in observations_for(document, D6, "persistence_not_cell_coverage_durability", arm_id="TEST-ARM-TREATED-1"):
            obs["persistence_evidence_basis"] = "direct_editor_persistence"
        self.assert_domain_blocked(document, D6, "persistence_basis_not_direct_cell_coverage")

        document = copy.deepcopy(self.animal)
        for role in ("primary_and_followup_coverage", "withdrawal_turnover_redose_transitions"):
            for obs in observations_for(document, D6, role, arm_id="TEST-ARM-TREATED-1"):
                if obs["unit_id"] == "TEST-UNIT-1-TREATED-1" and obs["scheduled_time"] == Decimal(2):
                    obs["coverage_cell_count"] = 0
        for obs in observations_for(
            document, D6, "persistence_not_cell_coverage_durability",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1", time=2,
        ):
            obs["coverage_durability_state"] = "durable"
        self.assert_domain_blocked(document, D6, "d6_coverage_durability_state_count_mismatch")

    def test_d6_common_completers_attrition_unknown_and_documented_exit_missing(self):
        document = measured_document(units_per_arm=3)
        unit_id = "TEST-UNIT-1-TREATED-1"
        unit = next(item for item in document["units"] if item["unit_id"] == unit_id)
        unit.update({
            "followup_disposition": "withdrawn",
            "followup_exit_time": Decimal(3),
            "followup_exit_reason": "TEST-ONLY withdrawn after off-treatment time.",
        })
        for obs in document["observations"]:
            if obs["unit_id"] != unit_id:
                continue
            if obs["domain"] == D6 and obs["role"] == "common_completers_attrition_loss":
                obs["followup_disposition_observed"] = "withdrawn"
                obs["native_text"] = "TEST-ONLY withdrawn disposition retained."
            elif obs["domain"] == D6 and obs["scheduled_time"] > Decimal(3):
                obs.update({
                    "status": "missing",
                    "status_reason": "TEST-ONLY post-exit missed record without LOCF.",
                    "detection_status": "unknown",
                    "native_value": None,
                    "native_text": None,
                    "coverage_target_count": None,
                    "coverage_cell_count": None,
                })
        report = self.assert_eligible(document)
        summary = report["domain_summaries"][D6]
        self.assertTrue(summary["no_locf_or_time_pooling"])
        self.assertTrue(summary["persistence_not_cell_coverage_durability"])
        self.assertTrue(summary["attrition_rows"])
        self.assertIn("withdrawn", summary["followup_disposition_counts"])
        row = next(
            row for row in summary["requirement_rows"]
            if row["role"] == "primary_and_followup_coverage"
            and row["arm_id"] == "TEST-ARM-TREATED-1"
        )
        self.assertEqual(2, row["common_completer_n"])
        self.assertIn(unit_id, row["time_rows"][-1]["documented_exit_missing_unit_ids"])
        self.assertNotIn(unit_id, row["common_completer_unit_ids"])

        document = copy.deepcopy(document)
        unit = next(item for item in document["units"] if item["unit_id"] == unit_id)
        unit["followup_exit_time"] = None
        self.assert_domain_blocked(document, D6, "d6_attrition_exit_time_missing")


    def test_nested_technical_artifacts_never_inflate_independent_n(self):
        document = copy.deepcopy(self.animal)
        for observation in document["observations"]:
            observation["technical_artifact_kind"] = "cell"
            observation["technical_artifact_count"] = 250
        report = self.assert_eligible(document)
        baseline = self.assert_eligible(self.animal)
        self.assertEqual(
            [row["analyzed_n"] for row in baseline["independence_accounting"]],
            [row["analyzed_n"] for row in report["independence_accounting"]],
        )
        self.assertEqual(
            [row["analyzed_independent_component_n"] for row in baseline["independence_accounting"]],
            [row["analyzed_independent_component_n"] for row in report["independence_accounting"]],
        )

    def test_clustering_shared_component_pseudoreplication_and_cross_arm_alias(self):
        document = copy.deepcopy(self.animal)
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-TREATED-1")
        unit_ids = arm["analyzed_unit_ids"]
        units = [item for item in document["units"] if item["unit_id"] in unit_ids]
        shared = units[0]["assignment_component_ids"][0]
        for unit in units[1:]:
            unit["assignment_component_ids"] = [shared]
        used = {cid for unit in document["units"] for cid in unit["assignment_component_ids"]}
        document["assignment_components"] = [
            item for item in document["assignment_components"] if item["component_id"] in used
        ]
        report = self.assert_domain_blocked(document, D1, "analysis_independent_unit_floor")
        row = next(item for item in report["independence_accounting"] if item["arm_id"] == "TEST-ARM-TREATED-1")
        self.assertEqual(1, row["analyzed_independent_component_n"])

        document = copy.deepcopy(self.animal)
        treated = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-TREATED-1")
        control = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-CONTROL-1")
        treated_unit = next(item for item in document["units"] if item["unit_id"] == treated["analyzed_unit_ids"][0])
        control_unit = next(item for item in document["units"] if item["unit_id"] == control["analyzed_unit_ids"][0])
        shared_id = treated_unit["assignment_component_ids"][0]
        control_unit["assignment_component_ids"] = [shared_id]
        self.assert_domain_blocked(document, D1, "cross_arm_assignment_alias")


class DeliveryCoverageStateVisibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_document()

    def test_measured_zero_below_lod_uncallable_ambiguous_and_not_assessed_are_distinct(self):
        document = copy.deepcopy(self.animal)
        for role in ("target_cell_reach_primary_time", "treated_comparator_reach_denominator"):
            for obs in observations_for(document, D2, role, arm_id="TEST-ARM-TREATED-1"):
                obs["reached_count"] = 0
                obs["detection_status"] = "observed_zero"
                obs["native_value"] = None
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        zero_ids = report["domain_summaries"][D2]["observed_zero_record_ids"]
        self.assertTrue(zero_ids)
        self.assertFalse(report["domain_summaries"][D2]["below_lod_record_ids"])

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D2, "target_cell_reach_primary_time", arm_id="TEST-ARM-TREATED-1")
        obs.update({
            "status": "unevaluable",
            "status_reason": "TEST-ONLY uncallable assay batch.",
            "detection_status": "unknown",
            "native_value": None,
            "native_text": None,
            "target_count": None,
            "reached_count": None,
        })
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertIn(obs["observation_id"], report["domain_summaries"][D2]["unknown_or_nonmeasured_record_ids"])
        self.assertIn("nonmeasured_required_record", report["evidence_gates"][D2]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D4, "mutually_exclusive_target_partition", arm_id="TEST-ARM-TREATED-1")
        obs.update({
            "status": "unknown",
            "status_reason": "TEST-ONLY ambiguous phase.",
            "detection_status": "unknown",
            "native_value": None,
            "native_text": None,
        })
        for field in (
            "partition_target_count", "partition_reached_count", "partition_edited_count",
            "partition_unedited_count", "partition_bystander_count", "partition_indel_count",
            "partition_ambiguous_count", "partition_monoallelic_intended_count",
            "partition_biallelic_intended_count",
        ):
            obs[field] = None
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertIn("nonmeasured_required_record", report["evidence_gates"][D4]["blocking_codes"])
        self.assertIn(obs["observation_id"], report["domain_summaries"][D4]["unknown_or_nonmeasured_record_ids"])

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D2, "target_cell_reach_primary_time", arm_id="TEST-ARM-TREATED-1")
        obs.update({
            "status": "missing",
            "status_reason": "TEST-ONLY missing record with carried-forward LOCF count.",
            "detection_status": "unknown",
            "native_value": None,
            "native_text": None,
            "reached_count": 80,
        })
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertIn("nonmeasured_value_laundering", report["evidence_gates"][D2]["blocking_codes"])

    def test_all_not_applicable_inventory_and_nonmeasured_provenance_fail(self):
        document = copy.deepcopy(self.animal)
        for obs in document["observations"]:
            if obs["status"] == "measured":
                obs["detection_status"] = "not_applicable"
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertTrue(report["domain_summaries"][D1]["not_applicable_detection_record_ids"] or
                        report["evidence_gates"][D1]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        document["provenance"] = {
            "record_kind": "synthetic",
            "source_description": "TEST-ONLY synthetic dataset provenance.",
            "source_locator": "tests/test_delivery_cell_coverage_empirical.py",
        }
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertIn("nonmeasured_provenance", report["evidence_gates"][domain]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        obs = observation_for(document, D2, "target_cell_reach_primary_time", arm_id="TEST-ARM-TREATED-1")
        obs["direct_empirical"] = False
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn("nonmeasured_or_indirect_record", report["evidence_gates"][D2]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        assay = assay_for_requirement(
            document, requirement_for(document, D2, "target_cell_reach_primary_time", arm_id="TEST-ARM-TREATED-1")
        )
        assay["provenance"]["record_kind"] = "proxy"
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertIn("nonmeasured_provenance", report["evidence_gates"][D2]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        document["model_class"] = "organoid"
        document["design_class"] = "organoid"
        document["unit_kind"] = "culture"
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertEqual("ineligible", report["research_completeness"]["evidence_status"])
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertEqual("ineligible", report["evidence_gates"][domain]["evidence_status"])

    def test_qc_only_and_inventory_cannot_satisfy_measured_gates(self):
        demo = load_delivery_cell_coverage_empirical_input(EXAMPLE_PATH)
        report = assess_delivery_cell_coverage_empirical_input(demo)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual(["in_silico"], report["input_summary"]["inventory_only_contexts"])
        self.assertEqual([], report["observations"])
        self.assertEqual([], report["qc_records"])

        document = copy.deepcopy(self.animal)
        qc = document["qc_records"][0]
        qc["provenance"]["record_kind"] = "qc_only"
        report = assess_delivery_cell_coverage_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn("invalid_qc", report["evidence_gates"][D1]["blocking_codes"])


class DeliveryCoverageSecurityAndResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_document()
        cls.report = assess_delivery_cell_coverage_empirical_input(cls.animal)
        cls.encoded = encode_delivery_cell_coverage_empirical(cls.report)

    def test_strict_parser_decimal_lexemes_and_context_independence(self):
        raw = (
            '{"i":123456789012345678901234567890,"d":'
            + format(Decimal("1e-30"), "f")
            + ',"e":1e-30,"neg":-42,"z":0,"f":1.2300}'
        ).encode("ascii")
        parsed = empirical._bounded_json_loads(raw)
        self.assertIs(type(parsed["i"]), int)
        self.assertEqual(123456789012345678901234567890, parsed["i"])
        self.assertIs(type(parsed["e"]), Decimal)
        self.assertEqual(Decimal("1e-30"), parsed["d"])
        self.assertEqual(Decimal("1.2300"), parsed["f"])
        small = ("0." + "0" * 29 + "1").encode("ascii")
        expected = (
            b'{"d":' + small + b',"e":' + small
            + b',"f":1.23,"i":123456789012345678901234567890,"neg":-42,"z":0}'
        )
        self.assertEqual(expected, empirical._canonical_json(parsed))
        with self.assertRaisesRegex(ValueError, "non-finite"):
            empirical._bounded_json_loads(b"NaN")
        with self.assertRaisesRegex(ValueError, "native decimal/digit bound"):
            empirical._bounded_json_loads(b'{"a":1e999}')
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            empirical._bounded_json_loads(b"\xff")
        with self.assertRaisesRegex(ValueError, "unpaired escaped surrogate"):
            empirical._bounded_json_loads(b'"\\ud800"')
        self.assertEqual("😀", empirical._bounded_json_loads(b'"\\ud83d\\ude00"'))
        with self.assertRaisesRegex(ValueError, "Unicode-scalar"):
            empirical._text("\ud800", "value")
        with self.assertRaisesRegex(ValueError, "trailing JSON content"):
            empirical._bounded_json_loads(b"{} {}")
        with self.assertRaisesRegex(ValueError, "strict JSON"):
            empirical._bounded_json_loads(b"{")
        with mock.patch.object(empirical, "MAX_JSON_NESTING", 3):
            with self.assertRaisesRegex(ValueError, "nesting exceeds 3"):
                empirical._bounded_json_loads(b"[[[[1]]]]")
        with mock.patch.object(empirical, "MAX_JSON_NODES", 2):
            with self.assertRaisesRegex(ValueError, "exceeds 2 nodes"):
                empirical._bounded_json_loads(b"[1,2]")
        with mock.patch.object(empirical, "MAX_JSON_INTEGER_DIGITS", 3):
            with self.assertRaisesRegex(ValueError, "integer exceeds 3 digits"):
                empirical._bounded_json_loads(b"1234")
        with mock.patch.object(empirical, "MAX_DECIMAL_DIGITS", 3):
            with self.assertRaisesRegex(ValueError, "decimal"):
                empirical._bounded_json_loads(b"1.2345")
        with mock.patch.object(empirical, "MAX_JSON_STRING_CHARS", 3):
            with self.assertRaisesRegex(ValueError, "decoded string exceeds 3"):
                empirical._bounded_json_loads(b'"abcd"')
        with mock.patch.object(empirical, "MAX_JSON_KEY_CHARS", 2):
            with self.assertRaisesRegex(ValueError, "decoded string exceeds 2"):
                empirical._bounded_json_loads(b'{"long":1}')
        with self.assertRaisesRegex(ValueError, "boolean"):
            empirical._decimal(True, "value")
        with self.assertRaisesRegex(ValueError, "positive"):
            empirical._decimal(Decimal(0), "value", positive=True)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            malformed = root / "malformed.json"
            malformed.write_bytes(b"{")
            with self.assertRaises(ValueError):
                load_delivery_cell_coverage_empirical_input(malformed)
            bad_utf8 = root / "bad-utf8.json"
            bad_utf8.write_bytes(b"\xff")
            with self.assertRaisesRegex(ValueError, "UTF-8"):
                load_delivery_cell_coverage_empirical_input(bad_utf8)
            with self.assertRaisesRegex(ValueError, "regular file"):
                load_delivery_cell_coverage_empirical_input(root)
            missing = root / "missing.json"
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_delivery_cell_coverage_empirical_input(missing)
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "absent.json")
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_delivery_cell_coverage_empirical_input(dangling)
            oversized = root / "large.json"
            oversized.write_bytes(b"1234567890")
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 5):
                with self.assertRaisesRegex(ValueError, "exceeds 5 bytes"):
                    load_delivery_cell_coverage_empirical_input(oversized)

        outputs = []
        for precision, rounding in (
            (6, ROUND_DOWN), (6, ROUND_UP), (28, ROUND_HALF_EVEN), (50, ROUND_UP),
        ):
            with self.subTest(precision=precision, rounding=rounding):
                with localcontext() as context:
                    context.prec = precision
                    context.rounding = rounding
                    report = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(self.animal))
                    outputs.append(encode_delivery_cell_coverage_empirical(report))
        self.assertEqual(1, len(set(outputs)))
        self.assertEqual(outputs[0], self.encoded)
        long_values = copy.deepcopy(self.animal)
        for obs in observations_for(
            long_values, D5, "per_region_compartment_niche_construct_coverage", arm_id="TEST-ARM-TREATED-1"
        ):
            if obs["region_id"] == "TEST-region-A":
                obs["region_target_count"] = 3
                obs["region_coverage_count"] = 1
                obs["region_coverage_fraction"] = Decimal("0.33333333333333333333333333333333333333333333333333")
        # Decimal finite ratio is exact only when equal to Fraction; 1/3 is not, so use exact 1/4 long lexeme.
        for obs in observations_for(
            long_values, D5, "per_region_compartment_niche_construct_coverage", arm_id="TEST-ARM-TREATED-1"
        ):
            if obs["region_id"] == "TEST-region-A":
                obs["region_target_count"] = 4
                obs["region_coverage_count"] = 1
                obs["region_coverage_fraction"] = Decimal("0.250000000000000000000000000000000000000000")
        report = assess_delivery_cell_coverage_empirical_input(long_values)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn("d5_declared_minimum_not_met", report["evidence_gates"][D5]["blocking_codes"])

    def test_recursive_reorder_hash_seed_and_unicode_canonical_sizing(self):
        builders = (
            ("animal", measured_document),
            ("two_strata", lambda: measured_document(two_strata=True)),
            ("human_observational", lambda: measured_document(model_class="human", design_class="human_observational")),
            ("human_interventional", lambda: measured_document(model_class="human", design_class="human_interventional")),
            ("ex_vivo", lambda: measured_document(model_class="ex_vivo", design_class="ex_vivo_modified_cell_product", ex_vivo=True)),
        )
        for label, builder in builders:
            with self.subTest(fixture=label):
                document = builder()
                reordered = reverse_arrays(copy.deepcopy(document))
                first = encode_delivery_cell_coverage_empirical(
                    assess_delivery_cell_coverage_empirical_input(document)
                )
                second = encode_delivery_cell_coverage_empirical(
                    assess_delivery_cell_coverage_empirical_input(reordered)
                )
                self.assertEqual(first, second)
                self.assertEqual(hashlib.sha256(first).hexdigest(), hashlib.sha256(second).hexdigest())

        unicode_doc = copy.deepcopy(self.animal)
        text = f"{TEST_ONLY} Unicode 😀 café 漢字 — bounded sizing parity"
        observation = observation_for(unicode_doc, D3, "bulk_proxy_exclusion_and_validated_equivalent", arm_id="TEST-ARM-TREATED-1")
        observation["native_text"] = text
        observation["description"] = text
        report = assess_delivery_cell_coverage_empirical_input(unicode_doc)
        encoded = encode_delivery_cell_coverage_empirical(report)
        self.assertTrue(encoded.endswith(b"\n"))
        report_bytes = encoded[:-1]
        self.assertIn("😀".encode("utf-8"), encoded)
        self.assertEqual(report_bytes, empirical._canonical_json(report))
        size_writer = empirical._CanonicalSizeWriter(len(report_bytes))
        empirical._emit_canonical(report, size_writer)
        self.assertEqual(len(report_bytes), size_writer.finish())
        for value in ({"a": "\ud800"}, {"\ud800": "a"}, {"nested": [{"key": ["\udfff"]}]}):
            with self.subTest(preflight_value=value):
                with self.assertRaises(ValueError) as caught:
                    empirical._preflight_serialized_ceiling(value)
                self.assertIs(type(caught.exception), ValueError)
        for value in ({"a": "\ud800"}, {"\ud800": "a"}, ["ok", "\udfff"], "\ud800", {1: "x"}):
            with self.subTest(canonical_value=value):
                with self.assertRaises(ValueError) as caught:
                    empirical._canonical_json(value)
                self.assertIs(type(caught.exception), ValueError)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document = measured_document()
            source = root / "animal.json"
            source.write_bytes(empirical._canonical_json(document) + b"\n")
            messages = []
            for seed in ("0", "1", "42", "777"):
                environment = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED=seed)
                output = subprocess.check_output(
                    [
                        sys.executable, "-B", "-m", "baseevidence.cli",
                        "assess-delivery-coverage-evidence", "--dataset", str(source),
                    ],
                    env=environment,
                )
                messages.append(hashlib.sha256(output).hexdigest())
                self.assertTrue(output.endswith(b"\n"))
            self.assertEqual(1, len(set(messages)))

    def test_forged_report_mirrors_are_rejected_comprehensively(self):
        mutations = [
            ("input_schema_id", lambda report: report.update(input_schema_id="forged")),
            ("analysis_kind", lambda report: report.update(analysis_kind="forged")),
            ("scope_key", lambda report: report.update(scope_key="forged")),
            ("research_only", lambda report: report.update(research_only=False)),
            ("scope_provenance", lambda report: report.update(scope_provenance="authenticated")),
            ("scope_authenticated", lambda report: report.update(scope_authenticated=True)),
            ("dataset_provenance", lambda report: report["dataset_provenance"].update(record_kind="synthetic")),
            ("input_registry_counts", lambda report: report["input_summary"]["registry_counts"].update(observations=99)),
            ("input_record_kind_counts", lambda report: report["input_summary"]["record_kind_counts"].update(measured=99)),
            ("input_dataset_limitations", lambda report: report["input_summary"].update(dataset_limitations="forged")),
            ("input_native_eligible_design", lambda report: report["input_summary"].update(native_eligible_design=False)),
            ("input_inventory_contexts", lambda report: report["input_summary"].update(inventory_only_contexts=["forged"])),
            ("resource_registry_counts", lambda report: report["resource_usage"]["registry_counts"].update(units=99)),
            ("resource_record_kind_counts", lambda report: report["resource_usage"]["record_kind_counts"].update(measured=99)),
            ("resource_required_combinations", lambda report: report["resource_usage"]["budget"].update(required_combinations=0)),
            ("resource_candidate_scopes", lambda report: report["resource_usage"]["budget"].update(candidate_scopes=0)),
            ("resource_graph_work", lambda report: report["resource_usage"]["budget"].update(graph_work=0)),
            ("resource_index_work", lambda report: report["resource_usage"]["budget"].update(index_work=0)),
            ("resource_blocking_reasons", lambda report: report["resource_usage"]["budget"].update(blocking_reasons=1)),
            ("resource_common_work", lambda report: report["resource_usage"]["budget"].update(common_completer_work=0)),
            ("resource_schedule_work", lambda report: report["resource_usage"]["budget"].update(schedule_work=0)),
            ("resource_spatial_work", lambda report: report["resource_usage"]["budget"].update(spatial_work=0)),
            ("resource_longitudinal_work", lambda report: report["resource_usage"]["budget"].update(longitudinal_work=0)),
            ("resource_domain_budget", lambda report: report["resource_usage"]["budget"]["required_combinations_by_domain"].update({D1: 0})),
            ("resource_domain_candidates", lambda report: report["resource_usage"]["budget"]["candidate_scopes_by_domain"].update({D1: 0})),
            ("resource_domain_accounting", lambda report: report["resource_usage"]["domain_resource_accounting"][D1].update(required_combinations=0)),
            ("resource_limit", lambda report: report["resource_usage"]["limits"].update(max_required_combinations=1)),
            ("resource_independent_floor", lambda report: report["resource_usage"].update(independent_unit_floor=3)),
            ("resource_floor_power", lambda report: report["resource_usage"].update(completeness_floor_is_not_power=False)),
            ("allocation_conservation", lambda report: report["allocation_conservation"][0].update(analyzed_n=99)),
            ("independence_accounting", lambda report: report["independence_accounting"][0].update(analyzed_independent_component_n=99)),
            ("observation_assessment", lambda report: report["observation_assessments"][0].update(empirical_status="not_measured_or_ineligible")),
            ("qc_assessment", lambda report: report["qc_assessments"][0].update(qc_complete=False)),
            ("observations_registry", lambda report: report.update(forged_extra_field="forged")),
            ("qc_registry", lambda report: report["qc_records"][0].update(status="failed")),
            ("unit_provenance", lambda report: report["units"][0]["provenance"].update(record_kind="synthetic")),
            ("arm_registry", lambda report: report["arms"][0]["analyzed_unit_ids"].append("TEST-UNIT-1-TREATED-1")),
            ("ledger_registry", lambda report: report["evidence_ledger"][DOMAIN_LEDGER_KEYS[D1]].update(status="not_assessed")),
            ("index_exposure_version", lambda report: report["index_exposure"].update(exposure_version="forged")),
            ("longitudinal_design_mirror", lambda report: report["longitudinal_design"].update(withdrawal_time=Decimal(9))),
            ("longitudinal_summary_mirror", lambda report: report["longitudinal_summary"].update(no_locf_or_time_pooling=False)),
            ("research_scope_mirror", lambda report: report["research_scope"]["control_scope"]["vehicle"].update(required=False)),
            ("domain_gap_count", lambda report: report["domain_summaries"][D1].update(gap_count=99)),
            ("domain_fulfilled_count", lambda report: report["domain_summaries"][D1].update(fulfilled_role_slot_count=0)),
            ("domain_positive_ids", lambda report: report["domain_summaries"][D3]["positive_record_ids"].append("forged")),
            ("domain_d4_partition", lambda report: report["domain_summaries"][D4]["partition_conservation_rows"][0].update(intended_only_over_target={"numerator": 1, "denominator": 2})),
            ("domain_d5_rows", lambda report: report["domain_summaries"][D5].update(regional_coverage_rows=[])),
            ("domain_d6_rows", lambda report: report["domain_summaries"][D6].update(coverage_rows=[])),
            ("domain_d6_flags", lambda report: report["domain_summaries"][D6].update(no_locf_or_time_pooling=False)),
            ("gate_status", lambda report: report["evidence_gates"][D1].update(evidence_status="insufficient")),
            ("gate_passed", lambda report: report["evidence_gates"][D1].update(gate_passed_for_research_evidence=False)),
            ("gate_codes", lambda report: report["evidence_gates"][D1]["blocking_codes"].append("forged")),
            ("gate_reasons", lambda report: report["evidence_gates"][D1]["blocking_reasons"].append("forged")),
            ("gate_limitations", lambda report: report["evidence_gates"][D1].update(limitations="forged")),
            ("gate_applicability", lambda report: report["evidence_gates"][D1]["applicability"].update(applicable=False)),
            ("completeness_claim", lambda report: report["research_completeness"].update(maximum_positive_claim="forged")),
            ("completeness_status", lambda report: report["research_completeness"].update(evidence_status="not_assessed")),
            ("completeness_native", lambda report: report["research_completeness"].update(native_eligible_design=False)),
            ("completeness_core", lambda report: report["research_completeness"].update(all_core_domains_applicable=False)),
            ("completeness_completed", lambda report: report["research_completeness"].update(completed_domain_codes=[])),
            ("completeness_blocking", lambda report: report["research_completeness"].update(blocking_domain_codes=["D1"])),
            ("completeness_gate", lambda report: report["research_completeness"].update(overall_gate_passed_for_research_evidence=False)),
            ("completeness_treated", lambda report: report["research_completeness"].update(treated_scope_measured=False)),
            ("completeness_reasons", lambda report: report["research_completeness"]["blocking_reasons"].append("forged")),
            ("claim_flag", lambda report: report["claim_flags"].update(target_cell_reach_established=True)),
            ("claim_flag_clinical", lambda report: report["claim_flags"].update(clinical_safety_established=True)),
            ("readiness_supported", lambda report: report["readiness"]["clinical_safety_established"].update(claim_supported=True)),
            ("readiness_status", lambda report: report["readiness"]["clinical_safety_established"].update(status="supported")),
            ("readiness_reasons", lambda report: report["readiness"]["clinical_safety_established"]["blocking_reasons"].append("forged")),
            ("nonclaims", lambda report: report["nonclaims"].update(unknown_null_not_zero="forged")),
            ("method_limitations", lambda report: report["method_limitations"].append("forged")),
            ("limitations", lambda report: report.update(limitations="forged")),
            ("longitudinal_summary_persistence", lambda report: report["longitudinal_summary"].update(persistence_not_cell_coverage_durability=False)),
        ]
        for label, mutate in mutations:
            with self.subTest(label=label):
                forged = copy.deepcopy(self.report)
                mutate(forged)
                with self.assertRaisesRegex(ValueError, "inconsistent"):
                    empirical._validate_emitted_report(forged)
        forged = copy.deepcopy(self.report)
        forged["schema_id"] = "forged-schema"
        with self.assertRaisesRegex(ValueError, "schema"):
            empirical._validate_emitted_report(forged)

    def test_malformed_structures_fail_cleanly(self):
        with self.assertRaisesRegex(ValueError, "must be an object"):
            assess_delivery_cell_coverage_empirical_input(None)
        with self.assertRaisesRegex(ValueError, "must be an object"):
            assess_delivery_cell_coverage_empirical_input([])
        document = copy.deepcopy(self.animal)
        del document["observations"]
        with self.assertRaisesRegex(ValueError, "missing required field"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["unexpected"] = True
        with self.assertRaisesRegex(ValueError, "unknown field"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["schema_id"] = "wrong-schema"
        with self.assertRaisesRegex(ValueError, "schema_id"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["model_class"] = "forged"
        with self.assertRaisesRegex(ValueError, "model_class|design_class"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["strata"] = {}
        with self.assertRaisesRegex(ValueError, "must be an array"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["observations"][0]["requirement_id"] = "TEST-orphan-requirement"
        with self.assertRaisesRegex(ValueError, "orphan requirement"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        other_domain_requirement = next(
            item for item in document["requirements"] if item["domain"] == D2
        )
        document["observations"][0]["requirement_id"] = other_domain_requirement["requirement_id"]
        with self.assertRaisesRegex(ValueError, "crosses domain scope"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        next(
            item for item in document["observations"] if item["arm_id"] == "TEST-ARM-CONTROL-1"
        )
        document["observations"][0]["arm_id"] = "TEST-ARM-CONTROL-1"
        with self.assertRaisesRegex(ValueError, "crosses arm/stratum/cohort scope"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["strata"][0]["species_id"] = "TEST-other-species"
        with self.assertRaisesRegex(ValueError, "crosses species/model/branch/target tissue/cell/compartment/region/construct/body-site identity"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["requirements"][0]["schedule"] = []
        with self.assertRaisesRegex(ValueError, "schedule must contain"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["assays"][0]["endpoint_kind"] = "forged"
        with self.assertRaisesRegex(ValueError, "endpoint_kind is unsupported"):
            assess_delivery_cell_coverage_empirical_input(document)
        document = copy.deepcopy(self.animal)
        del document["observations"][0]["native_text"]
        with self.assertRaisesRegex(ValueError, "missing required field"):
            assess_delivery_cell_coverage_empirical_input(document)
        forged = copy.deepcopy(self.report)
        del forged["observations"]
        with self.assertRaisesRegex(ValueError, "missing native report fields"):
            empirical._validate_emitted_report(forged)
        with self.assertRaisesRegex(ValueError, "must be an object"):
            encode_delivery_cell_coverage_empirical("forged")

    def test_hash_seed_deterministic_orphan_error_selection(self):
        document = measured_document()
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-TREATED-1")
        arm["enrolled_unit_ids"].extend(["TEST-ZZ-orphan", "TEST-AA-orphan"])
        with self.assertRaises(ValueError) as caught:
            assess_delivery_cell_coverage_empirical_input(copy.deepcopy(document))
        self.assertIn("TEST-AA-orphan", str(caught.exception))
        self.assertNotIn("TEST-ZZ-orphan", str(caught.exception))
        script = (
            "import sys; from baseevidence.delivery_cell_coverage_empirical import "
            "assess_delivery_cell_coverage_empirical_input, load_delivery_cell_coverage_empirical_input; "
            "doc=load_delivery_cell_coverage_empirical_input(sys.argv[1]); "
            "\ntry:\n assess_delivery_cell_coverage_empirical_input(doc)\n"
            "except ValueError as error:\n print(str(error))"
        )
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "orphan.json"
            source.write_bytes(empirical._canonical_json(document) + b"\n")
            messages = []
            for seed in ("0", "1", "42", "777"):
                environment = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED=seed)
                output = subprocess.check_output(
                    [sys.executable, "-B", "-c", script, str(source)], env=environment
                ).decode("utf-8").strip()
                messages.append(output)
                self.assertIn("TEST-AA-orphan", output)
                self.assertNotIn("TEST-ZZ-orphan", output)
            self.assertEqual(1, len(set(messages)))

    def test_resource_and_exact_minus_one_caps(self):
        estimate = empirical._preflight_serialized_ceiling(self.animal)
        self.assertGreater(estimate, len(self.encoded))
        self.assertLessEqual(estimate, empirical.MAX_PREFLIGHT_ALLOCATION_ESTIMATE)
        exact_cap = len(self.encoded)
        for _ in range(5):
            with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", exact_cap):
                candidate_report = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(self.animal))
                candidate = encode_delivery_cell_coverage_empirical(candidate_report)
            if len(candidate) == exact_cap:
                break
            exact_cap = len(candidate)
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", exact_cap):
            exact_report = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(self.animal))
            self.assertEqual(exact_cap, len(encode_delivery_cell_coverage_empirical(exact_report)))
            self.assertEqual(exact_cap, exact_report["resource_usage"]["limits"]["max_output_bytes"])
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", exact_cap - 1):
            short_report = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(self.animal))
            with self.assertRaisesRegex(ValueError, "plus newline"):
                encode_delivery_cell_coverage_empirical(short_report)
        with mock.patch.object(empirical, "MAX_PREFLIGHT_ALLOCATION_ESTIMATE", estimate):
            self.assertEqual(MAXIMUM_POSITIVE_CLAIM, assess_delivery_cell_coverage_empirical_input(measured_document())["research_completeness"]["maximum_positive_claim"])
        with mock.patch.object(empirical, "MAX_PREFLIGHT_ALLOCATION_ESTIMATE", estimate - 1):
            with self.assertRaisesRegex(ValueError, "preflight allocation estimate"):
                assess_delivery_cell_coverage_empirical_input(measured_document())

        budget = self.report["resource_usage"]["budget"]
        work_specs = (
            ("MAX_REQUIRED_COMBINATIONS", "required_combinations", "required observation work"),
            ("MAX_CANDIDATE_SCOPES", "candidate_scopes", "candidate scope work"),
            ("MAX_INDEX_WORK", "index_work", "registry indexing exceeds pre-index budget"),
            ("MAX_ANALYZED_UNIT_WORK", "analyzed_unit_work", "analyzed-unit loop work"),
            ("MAX_COMMON_COMPLETERS", "common_completer_work", "common-completer work"),
            ("MAX_SCHEDULE_WORK", "schedule_work", "schedule work"),
            ("MAX_SPATIAL_WORK", "spatial_work", "spatial work"),
            ("MAX_LONGITUDINAL_WORK", "longitudinal_work", "longitudinal work"),
            ("MAX_GRAPH_WORK", "graph_work", "independence graph exceeds pre-traversal budget"),
        )
        for cap_name, budget_key, message in work_specs:
            limit = budget[budget_key]
            with self.subTest(cap=cap_name, mode="exact"):
                with mock.patch.object(empirical, cap_name, limit):
                    report = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(self.animal))
                    self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
            with self.subTest(cap=cap_name, mode="minus-one"):
                with mock.patch.object(empirical, cap_name, limit - 1):
                    with self.assertRaisesRegex(ValueError, message):
                        assess_delivery_cell_coverage_empirical_input(copy.deepcopy(self.animal))
        for cap_name in (
            "MAX_REQUIRED_COMBINATIONS", "MAX_CANDIDATE_SCOPES", "MAX_INDEX_WORK",
            "MAX_ANALYZED_UNIT_WORK", "MAX_COMMON_COMPLETERS", "MAX_SCHEDULE_WORK",
            "MAX_SPATIAL_WORK", "MAX_LONGITUDINAL_WORK", "MAX_GRAPH_WORK",
        ):
            with self.subTest(cap=cap_name, mode="pre-materialization"):
                with mock.patch.object(empirical, cap_name, 1), mock.patch.object(
                    empirical, "_observation_issues", side_effect=AssertionError("observation expansion should not run")
                ):
                    with self.assertRaises(ValueError):
                        assess_delivery_cell_coverage_empirical_input(copy.deepcopy(self.animal))

        document = self.animal
        max_per_unit = {}
        for observation in document["observations"]:
            max_per_unit[observation["unit_id"]] = max_per_unit.get(observation["unit_id"], 0) + 1
        exact_registry_limits = (
            ("MAX_STRATA", len(document["strata"]), "stratum_ids exceeds|strata exceeds"),
            ("MAX_ARMS", len(document["arms"]), "arm_ids exceeds|arms exceeds"),
            ("MAX_ASSIGNMENT_COMPONENTS", len(document["assignment_components"]), "assignment_components exceeds"),
            ("MAX_UNITS", len(document["units"]), "units exceeds"),
            ("MAX_REQUIREMENTS", len(document["requirements"]), "requirements exceeds"),
            ("MAX_ASSAYS", len(document["assays"]), "assays exceeds"),
            ("MAX_QC_RECORDS", len(document["qc_records"]), "qc_records exceeds"),
            ("MAX_OBSERVATIONS", len(document["observations"]), "observations exceeds"),
            ("MAX_INVENTORY_RECORDS", len(document["inventory_records"]), "inventory_records exceeds"),
            ("MAX_OBSERVATIONS_PER_UNIT", max(max_per_unit.values()), "observations for unit"),
            ("MAX_SCHEDULE_ASSESSMENTS", max(len(item["schedule"]) for item in document["requirements"]), "schedule must contain"),
            ("MAX_REGION_IDS", len(document["research_scope"]["spatial_scope"]["region_ids"]), "region_ids exceeds"),
            ("MAX_QUANTILE_LEVELS", len(document["research_scope"]["spatial_scope"]["reported_quantile_levels"]), "reported_quantile_levels must contain"),
            ("MAX_TARGET_LOCI", len(document["index_exposure"]["target_locus_ids"]), "target_locus_ids exceeds"),
        )
        for cap_name, limit, message in exact_registry_limits:
            with self.subTest(cap=cap_name, mode="exact"):
                with mock.patch.object(empirical, cap_name, limit):
                    report = assess_delivery_cell_coverage_empirical_input(measured_document())
                    self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
            with self.subTest(cap=cap_name, mode="minus-one"):
                with mock.patch.object(empirical, cap_name, limit - 1):
                    with self.assertRaisesRegex(ValueError, message):
                        assess_delivery_cell_coverage_empirical_input(copy.deepcopy(self.animal))

        broken = copy.deepcopy(self.animal)
        broken["observations"] = [
            item for item in broken["observations"] if item["domain"] != D1
        ]
        broken_report = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(broken))
        reason_count = broken_report["resource_usage"]["budget"]["blocking_reasons"]
        self.assertGreater(reason_count, 0)
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", reason_count):
            self.assertEqual(
                "none",
                assess_delivery_cell_coverage_empirical_input(copy.deepcopy(broken))[
                    "research_completeness"
                ]["maximum_positive_claim"],
            )
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", reason_count - 1):
            with self.assertRaisesRegex(ValueError, "blocking reasons exceed"):
                assess_delivery_cell_coverage_empirical_input(copy.deepcopy(broken))
        stored_bytes = sum(
            len(reason.encode("utf-8"))
            for gate in broken_report["evidence_gates"].values()
            for reason in gate["blocking_reasons"]
        )
        self.assertGreater(stored_bytes, 0)
        self.assertEqual(stored_bytes, broken_report["resource_usage"]["budget"]["blocking_reason_bytes"])
        with mock.patch.object(empirical, "MAX_BLOCKING_REASON_BYTES", stored_bytes):
            exact_bytes = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(broken))
            self.assertEqual("none", exact_bytes["research_completeness"]["maximum_positive_claim"])
        with mock.patch.object(empirical, "MAX_BLOCKING_REASON_BYTES", stored_bytes - 1):
            with self.assertRaisesRegex(ValueError, "blocking reason bytes exceed"):
                assess_delivery_cell_coverage_empirical_input(copy.deepcopy(broken))
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 2):
            truncated = assess_delivery_cell_coverage_empirical_input(copy.deepcopy(broken))
        summary = truncated["domain_summaries"][D1]
        self.assertGreater(summary["gap_count"], 2)
        self.assertTrue(summary["gaps_truncated"])
        self.assertEqual(2, len(summary["gaps"]))



class DeliveryCoverageWave29RemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_document()
        cls.ex_vivo = measured_document(
            model_class="ex_vivo", design_class="ex_vivo_modified_cell_product", ex_vivo=True
        )

    def assess(self, document):
        return assess_delivery_cell_coverage_empirical_input(copy.deepcopy(document))

    def assert_eligible(self, document):
        report = self.assess(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        return report

    def assert_domain_blocked(self, document, domain, code=None):
        report = self.assess(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        gate = report["evidence_gates"][domain]
        self.assertFalse(gate["gate_passed_for_research_evidence"], domain)
        if code is not None:
            self.assertIn(code, gate["blocking_codes"], gate["blocking_codes"])
        return report

    def test_wave29_remediation_d4_direct_basis_and_genotype_resolving_assays(self):
        for role in sorted(empirical.D4_COUNT_ROLES):
            for basis, expected_code in (
                ("bulk_vaf_proxy", "bulk_proxy_intended_edit_rejected"),
                ("bulk_ngs_read_fraction", "bulk_proxy_intended_edit_rejected"),
                ("inferred", "direct_genotype_basis_required"),
                ("not_applicable", "direct_genotype_basis_required"),
            ):
                with self.subTest(role=role, basis=basis):
                    document = copy.deepcopy(self.animal)
                    for observation in observations_for(document, D4, role):
                        observation["intended_genotype_basis"] = basis
                    self.assert_domain_blocked(document, D4, expected_code)
        for role in sorted(empirical.D4_COUNT_ROLES):
            with self.subTest(flow_role=role):
                document = copy.deepcopy(self.animal)
                assay = assay_for_requirement(
                    document, requirement_for(document, D4, role)
                )
                assay["method_class"] = "flow_cytometry_cell_count"
                assay["cellular_resolution"] = "cell_resolved"
                self.assert_domain_blocked(document, D4, "d4_genotype_resolving_assay_required")

    def test_wave29_remediation_d4_cross_binds_d3_allele_state_subsets_and_declarations(self):
        document = copy.deepcopy(self.animal)
        for role in empirical.DOMAIN_ROLES[D3]:
            for observation in observations_for(document, D3, role):
                observation.update({
                    "intended_edited_count": 60,
                    "monoallelic_intended_count": 60,
                    "biallelic_intended_count": 0,
                })
        for role in empirical.D4_COUNT_ROLES:
            for observation in observations_for(document, D4, role):
                observation.update({
                    "partition_edited_count": 60,
                    "partition_monoallelic_intended_count": 0,
                    "partition_biallelic_intended_count": 60,
                })
        report = self.assert_domain_blocked(document, D4, "d4_allele_state_exceeds_d3_allele_state")
        self.assertIn("d4_allele_state_exceeds_d3_allele_state", report["evidence_gates"][D3]["blocking_codes"])

        for mono, biallelic, label in ((46, 14, "mono"), (44, 16, "biallelic")):
            with self.subTest(exceeds=label):
                document = copy.deepcopy(self.animal)
                for role in empirical.D4_COUNT_ROLES:
                    for observation in observations_for(document, D4, role):
                        observation.update({
                            "partition_monoallelic_intended_count": mono,
                            "partition_biallelic_intended_count": biallelic,
                        })
                self.assert_domain_blocked(document, D4, "d4_allele_state_exceeds_d3_allele_state")

        document = copy.deepcopy(self.animal)
        for role in empirical.D4_COUNT_ROLES:
            for observation in observations_for(document, D4, role):
                observation["partition_allele_state_declared"] = False
        self.assert_domain_blocked(document, D4, "d3_d4_allele_state_declaration_incompatible")

        document = copy.deepcopy(self.animal)
        for role in empirical.DOMAIN_ROLES[D3]:
            for observation in observations_for(document, D3, role):
                observation["allele_state_declared"] = False
        report = self.assert_domain_blocked(document, D4, "d3_d4_allele_state_declaration_incompatible")
        self.assertIn("d3_d4_allele_state_declaration_incompatible", report["evidence_gates"][D3]["blocking_codes"])

    def test_wave29_remediation_ex_vivo_chain_domain_role_binding_and_eligibility(self):
        self.assert_eligible(self.ex_vivo)
        for domain in (D2, D3, D4):
            with self.subTest(recipient_substitution=domain.split(".")[0]):
                document = copy.deepcopy(self.ex_vivo)
                assays = {item["assay_id"]: item for item in document["assays"]}
                for requirement in document["requirements"]:
                    if requirement["domain"] != domain:
                        continue
                    assay = assays[requirement["assay_id"]]
                    assay["system_context"] = "in_vivo"
                    assay["post_administration_in_vivo"] = True
                    assay["matrix"] = "tissue"
                self.assert_domain_blocked(document, domain, "ex_vivo_product_chain_mismatch")

        document = copy.deepcopy(self.ex_vivo)
        assays = {item["assay_id"]: item for item in document["assays"]}
        for requirement in document["requirements"]:
            if requirement["domain"] == D6 and requirement["role"] in empirical.D6_RECIPIENT_CHAIN_ROLES:
                assay = assays[requirement["assay_id"]]
                assay["system_context"] = "ex_vivo_product"
                assay["post_administration_in_vivo"] = False
                assay["matrix"] = "cell_product"
        report = self.assert_domain_blocked(document, D6, "ex_vivo_recipient_chain_missing")
        self.assertIn("ex_vivo_recipient_chain_mismatch", report["evidence_gates"][D6]["blocking_codes"])
        self.assertIn("ex_vivo_recipient_chain_missing", report["evidence_gates"][D1]["blocking_codes"])

        document = copy.deepcopy(self.ex_vivo)
        for observation in document["observations"]:
            if observation["domain"] in (D1, D2, D3, D4) and observation["status"] == "measured":
                observation["provenance"]["record_kind"] = "synthetic"
        report = self.assert_domain_blocked(document, D1, "ex_vivo_product_chain_missing")
        self.assertIn("ex_vivo_product_chain_missing", report["evidence_gates"][D1]["blocking_codes"])

        document = copy.deepcopy(self.ex_vivo)
        for observation in document["observations"]:
            if observation["domain"] == D6 and observation["role"] in empirical.D6_RECIPIENT_CHAIN_ROLES and observation["status"] == "measured":
                observation["provenance"]["record_kind"] = "synthetic"
        report = self.assert_domain_blocked(document, D6, "ex_vivo_recipient_chain_missing")
        self.assertIn("ex_vivo_recipient_chain_missing", report["evidence_gates"][D1]["blocking_codes"])
        self.assertTrue(any(
            observation["role"] == "common_completers_attrition_loss"
            and observation["status"] == "measured"
            and observation["domain"] == D6
            for observation in document["observations"]
        ))

    def test_wave29_remediation_state_semantics_and_observed_zero_classification(self):
        document = copy.deepcopy(self.animal)
        for role in empirical.D4_COUNT_ROLES:
            for observation in observations_for(document, D4, role):
                observation["detection_status"] = "below_lod"
                observation["native_value"] = None
                observation["lod"] = Decimal("0.01")
        report = self.assert_domain_blocked(document, D4, "d4_bound_count_not_null")
        bound_ids = set(report["domain_summaries"][D4]["below_lod_record_ids"])
        self.assertTrue(bound_ids)
        self.assertTrue(bound_ids.issubset(set(report["domain_summaries"][D4]["unknown_or_nonmeasured_record_ids"])))

        document = copy.deepcopy(self.animal)
        for role in empirical.D4_COUNT_ROLES:
            for observation in observations_for(document, D4, role):
                observation.update({
                    "detection_status": "below_lod",
                    "native_value": None,
                    "lod": Decimal("0.01"),
                    "partition_edited_count": None,
                    "partition_unedited_count": None,
                    "partition_bystander_count": None,
                    "partition_indel_count": None,
                    "partition_ambiguous_count": None,
                    "partition_monoallelic_intended_count": None,
                    "partition_biallelic_intended_count": None,
                })
        report = self.assess(document)
        self.assertNotIn("d4_bound_count_not_null", report["evidence_gates"][D4]["blocking_codes"])
        self.assertTrue(report["domain_summaries"][D4]["below_lod_record_ids"])
        self.assertTrue(set(report["domain_summaries"][D4]["below_lod_record_ids"]).issubset(
            set(report["domain_summaries"][D4]["unknown_or_nonmeasured_record_ids"])
        ))

        document = copy.deepcopy(self.animal)
        for observation in observations_for(
            document, D3, "cell_resolved_intended_edit", arm_id="TEST-ARM-TREATED-1"
        ):
            observation.update({
                "detection_status": "below_lod",
                "native_value": None,
                "lod": Decimal("0.01"),
                "intended_edited_count": None,
                "monoallelic_intended_count": None,
                "biallelic_intended_count": None,
            })
        report = self.assert_domain_blocked(document, D4, "d3_d4_bound_null_vs_positive_intended")
        self.assertIn("d3_d4_bound_null_vs_positive_intended", report["evidence_gates"][D3]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        target = observation_for(document, D3, "cell_resolved_intended_edit", arm_id="TEST-ARM-TREATED-1")
        target.update({
            "detection_status": "positive",
            "intended_edited_count": 0,
            "monoallelic_intended_count": 0,
            "biallelic_intended_count": 0,
        })
        report = self.assert_domain_blocked(document, D3, "d3_zero_state_mismatch")
        self.assertIn(target["observation_id"], report["domain_summaries"][D3]["observed_zero_record_ids"])
        self.assertNotIn(target["observation_id"], report["domain_summaries"][D3]["positive_record_ids"])

        document = copy.deepcopy(self.animal)
        target = observation_for(document, D4, "mutually_exclusive_target_partition", arm_id="TEST-ARM-TREATED-1")
        target.update({
            "detection_status": "positive",
            "partition_edited_count": 0,
            "partition_unedited_count": 100,
            "partition_bystander_count": 0,
            "partition_indel_count": 0,
            "partition_ambiguous_count": 0,
            "partition_monoallelic_intended_count": 0,
            "partition_biallelic_intended_count": 0,
        })
        report = self.assert_domain_blocked(document, D4, "d4_zero_state_mismatch")
        self.assertIn(target["observation_id"], report["domain_summaries"][D4]["observed_zero_record_ids"])
        self.assertNotIn(target["observation_id"], report["domain_summaries"][D4]["positive_record_ids"])

        document = copy.deepcopy(self.animal)
        for observation in observations_for(
            document, D5, "per_region_compartment_niche_construct_coverage",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1",
        ):
            observation.update({
                "detection_status": "below_lod",
                "native_value": None,
                "lod": Decimal("0.01"),
                "region_coverage_count": None,
                "region_coverage_fraction": None,
            })
        report = self.assess(document)
        self.assertTrue(report["domain_summaries"][D5]["below_lod_record_ids"])
        self.assertTrue(set(report["domain_summaries"][D5]["below_lod_record_ids"]).issubset(
            set(report["domain_summaries"][D5]["unknown_or_nonmeasured_record_ids"])
        ))
        self.assertNotIn("d5_bound_count_not_null", report["evidence_gates"][D5]["blocking_codes"])
        self.assertTrue(report["domain_summaries"][D5]["regional_coverage_rows"])

    def test_wave29_remediation_d6_below_lod_null_durability_state(self):
        document = copy.deepcopy(self.animal)
        for role in empirical.D6_COVERAGE_ROLES:
            for observation in observations_for(
                document, D6, role, arm_id="TEST-ARM-TREATED-1",
                unit_id="TEST-UNIT-1-TREATED-1", time=2,
            ):
                observation.update({
                    "detection_status": "below_lod",
                    "native_value": None,
                    "lod": Decimal("0.01"),
                    "coverage_cell_count": None,
                })
        report = self.assert_domain_blocked(document, D6, "d6_coverage_durability_state_unresolved_required")
        self.assertIn("d6_coverage_durability_state_bound_mismatch", report["evidence_gates"][D6]["blocking_codes"])

        resolved = copy.deepcopy(document)
        for observation in observations_for(
            resolved, D6, "persistence_not_cell_coverage_durability",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1", time=2,
        ):
            observation["coverage_durability_state"] = "unknown"
        report = self.assert_eligible(resolved)
        self.assertTrue(report["domain_summaries"][D6]["below_lod_record_ids"])
        coverage_row = next(
            row for row in report["domain_summaries"][D6]["coverage_rows"]
            if row["unit_id"] == "TEST-UNIT-1-TREATED-1"
            and row["scheduled_time"] == Decimal(2)
        )
        self.assertIn("unknown", coverage_row["coverage_durability_states"])
        self.assertEqual([], coverage_row["coverage_cell_counts"])

        null_coverage = copy.deepcopy(self.animal)
        target = observation_for(
            null_coverage, D6, "primary_and_followup_coverage",
            arm_id="TEST-ARM-TREATED-1", unit_id="TEST-UNIT-1-TREATED-1", time=2,
        )
        target["coverage_cell_count"] = None
        report = self.assert_domain_blocked(
            null_coverage, D6, "d6_coverage_durability_state_unresolved_required"
        )
        self.assertIn("d6_coverage_durability_state_bound_mismatch", report["evidence_gates"][D6]["blocking_codes"])

    def test_wave29_remediation_d2_qualification_loq_and_sensitivity_binding(self):
        document = copy.deepcopy(self.animal)
        requirement = requirement_for(document, D2, "qualified_cell_resolved_assay_and_lod_loq")
        assay = assay_for_requirement(document, requirement)
        assay["loq"] = None
        for observation in observations_for(document, D2, "qualified_cell_resolved_assay_and_lod_loq"):
            observation["loq"] = None
        report = self.assert_domain_blocked(document, D2, "d2_assay_qualification_sensitivity_loq_missing")
        self.assertIn("d2_assay_qualification_observation_bound_missing", report["evidence_gates"][D2]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        observation = observation_for(
            document, D2, "qualified_cell_resolved_assay_and_lod_loq", arm_id="TEST-ARM-TREATED-1"
        )
        observation["loq"] = Decimal("0.06")
        report = self.assert_domain_blocked(
            document, D2, "d2_assay_qualification_sensitivity_binding_mismatch"
        )
        self.assertIn("lod_binding_mismatch", report["evidence_gates"][D2]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        requirement_id = requirement_for(
            document, D2, "qualified_cell_resolved_assay_and_lod_loq"
        )["requirement_id"]
        qc = next(
            item for item in document["qc_records"]
            if item["requirement_id"] == requirement_id and item["component"] == "sensitivity_lod"
        )
        qc["status"] = "failed"
        self.assert_domain_blocked(document, D2, "invalid_qc")

        document = copy.deepcopy(self.animal)
        requirement = requirement_for(document, D2, "qualified_cell_resolved_assay_and_lod_loq")
        requirement_id = requirement["requirement_id"]
        qc = next(
            item for item in document["qc_records"]
            if item["requirement_id"] == requirement_id and item["component"] == "sensitivity_lod"
        )
        qc["assay_id"] = next(
            item["assay_id"] for item in document["assays"]
            if item["assay_id"] != requirement["assay_id"]
        )
        self.assert_domain_blocked(document, D2, "qc_scope_mismatch")

    def test_wave29_remediation_target_identity_orthogonality_normalized_variants(self):
        exposure = self.animal["index_exposure"]
        component_key, component = next(iter(exposure["component_set"].items()))
        raw_values = (
            exposure["exposure_id"],
            exposure["exposure_version"],
            exposure["target_locus_ids"][0],
            component_key,
            component["component_id"],
            component["identity"],
            component["version"],
            component["description"],
            exposure["route"],
            exposure["dose_description"],
            exposure["product_mode"],
            exposure["editing_modality"],
            self.animal["target_population_id"],
        )
        for raw in raw_values:
            for variant in ("  " + raw.upper() + "  ", raw.swapcase() + " "):
                with self.subTest(raw=raw, variant="case_whitespace"):
                    document = copy.deepcopy(self.animal)
                    observation = observation_for(
                        document, D1, "target_cell_identity_ploidy_cell_cycle",
                        arm_id="TEST-ARM-TREATED-1",
                    )
                    observation["target_cell_identity"] = variant
                    self.assert_domain_blocked(document, D1, "target_identity_not_orthogonal")

    def test_wave29_remediation_multiplex_fails_closed(self):
        document = copy.deepcopy(self.animal)
        document["index_exposure"]["multiplex"] = True
        document["index_exposure"]["target_locus_ids"] = ["TEST-LOCUS-1", "TEST-LOCUS-2"]
        report = self.assess(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        for domain in EMPIRICAL_DOMAINS:
            with self.subTest(domain=domain):
                gate = report["evidence_gates"][domain]
                self.assertFalse(gate["gate_passed_for_research_evidence"])
                self.assertIn("multiplex_requires_per_locus_joint_observations", gate["blocking_codes"])

    def test_wave29_remediation_d6_baseline_target_denominator(self):
        document = copy.deepcopy(self.animal)
        for role in empirical.D6_COVERAGE_ROLES:
            for observation in observations_for(document, D6, role):
                observation["coverage_target_count"] = 1000
        report = self.assert_domain_blocked(document, D6, "d6_baseline_target_denominator_mismatch")
        self.assertNotIn("d6_target_denominator_changed", report["evidence_gates"][D6]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        for observation in document["observations"]:
            if observation["scheduled_time"] != Decimal(2):
                continue
            if observation["domain"] == D2 and observation["role"] == "target_cell_reach_primary_time":
                observation["target_count"] = 1000
            elif observation["domain"] == D3 and observation["role"] == "cell_resolved_intended_edit":
                observation["target_count"] = 1000
            elif observation["domain"] == D4 and observation["role"] == "mutually_exclusive_target_partition":
                observation["partition_target_count"] = 1000
        self.assert_domain_blocked(document, D6, "d6_baseline_target_denominator_mismatch")

    def test_wave29_remediation_d6_clock_ordering_and_phase_declarations(self):
        document = copy.deepcopy(self.animal)
        document["longitudinal_design"]["withdrawal_time"] = Decimal("1.5")
        report = self.assert_domain_blocked(document, D6, "longitudinal_withdrawal_before_primary")
        self.assertNotIn("longitudinal_withdrawal_before_administration", report["evidence_gates"][D6]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        document["longitudinal_design"]["withdrawal_time"] = Decimal(1)
        report = self.assert_domain_blocked(document, D6, "longitudinal_withdrawal_before_administration")
        self.assertIn("longitudinal_withdrawal_before_primary", report["evidence_gates"][D6]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        document["longitudinal_design"]["followup_times"] = [Decimal(2)]
        self.assert_domain_blocked(document, D6, "longitudinal_followup_order_invalid")

        for field, phase in (
            ("turnover_times", "turnover"),
            ("redose_times", "redose"),
            ("substrate_transition_times", "substrate_transition"),
        ):
            with self.subTest(before_primary=phase):
                document = copy.deepcopy(self.animal)
                if phase == "substrate_transition":
                    document["longitudinal_design"]["phase_applicability"][phase]["applicable"] = True
                document["longitudinal_design"][field] = [Decimal("1.5")]
                self.assert_domain_blocked(document, D6, f"longitudinal_{phase}_order_invalid")

        document = copy.deepcopy(self.animal)
        document["longitudinal_design"]["phase_applicability"]["substrate_transition"]["applicable"] = True
        self.assert_domain_blocked(document, D6, "longitudinal_substrate_transition_times_missing")

        document = copy.deepcopy(self.animal)
        document["longitudinal_design"]["substrate_transition_times"] = [Decimal(7)]
        self.assert_domain_blocked(document, D6, "longitudinal_substrate_transition_not_applicable_with_times")

        document = copy.deepcopy(self.animal)
        document["longitudinal_design"]["turnover_times"] = []
        document["longitudinal_design"]["redose_times"] = []
        report = self.assert_domain_blocked(document, D6, "longitudinal_turnover_times_missing")
        self.assertIn("longitudinal_redose_times_missing", report["evidence_gates"][D6]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        design = document["longitudinal_design"]
        design["turnover_times"] = []
        design["redose_times"] = []
        for phase in ("turnover", "redose"):
            design["phase_applicability"][phase] = {
                "applicable": False,
                "rationale": f"TEST-ONLY {phase} transition explicitly not applicable in this abstract fixture.",
            }
        document["observations"] = [
            observation for observation in document["observations"]
            if not (
                observation["domain"] == D6
                and observation["scheduled_time"] in {Decimal(5), Decimal(6)}
            )
        ]
        reduced_schedule = [
            {"time": Decimal(2), "phase": "primary"},
            {"time": Decimal(3), "phase": "withdrawal"},
            {"time": Decimal(4), "phase": "followup"},
        ]
        for requirement in document["requirements"]:
            if requirement["domain"] != D6:
                continue
            if requirement["role"] == "withdrawal_turnover_redose_transitions":
                requirement["schedule"] = [{"time": Decimal(3), "phase": "withdrawal"}]
            else:
                requirement["schedule"] = copy.deepcopy(reduced_schedule)
        self.assert_eligible(document)

    def test_wave29_remediation_duplicate_schedule_decimal_diagnostic_bounded(self):
        document = copy.deepcopy(self.animal)
        huge_time = Decimal("0." + "1" * 4000)
        requirement = requirement_for(document, D1, "species_model_branch_scope")
        requirement["schedule"] = [
            {"time": huge_time, "phase": "baseline"},
            {"time": huge_time, "phase": "baseline"},
        ]
        with self.assertRaises(ValueError) as caught:
            self.assess(document)
        message = str(caught.exception)
        self.assertIn("duplicate exact time", message)
        self.assertIn(empirical._compact_diagnostic_decimal(huge_time), message)
        self.assertLessEqual(len(message.encode("utf-8")), 1024)
        self.assertNotIn("1" * 100, message)

    def test_wave29_remediation_d5_unresolved_regions_fail_exact_min_quantile_uniform(self):
        for mode in ("all_regions", "one_region"):
            with self.subTest(mode=mode):
                document = copy.deepcopy(self.animal)
                document["research_scope"]["spatial_scope"]["minimum_region_fraction"] = Decimal("0.75")
                for observation in document["observations"]:
                    if observation["domain"] != D5:
                        continue
                    if observation["role"] == "per_region_compartment_niche_construct_coverage":
                        if mode == "all_regions" or observation["region_id"] == "TEST-region-A":
                            observation.update({
                                "detection_status": "below_lod",
                                "native_value": None,
                                "region_coverage_count": None,
                                "region_coverage_fraction": None,
                                "lod": Decimal("0.01"),
                            })
                    elif observation["role"] == "declared_minimum_and_quantiles":
                        observation.update({
                            "observed_minimum_fraction": Decimal("0.10"),
                            "quantile_values": [
                                Decimal("0.10"), Decimal("0.20"), Decimal("0.30"),
                            ],
                        })
                report = self.assert_domain_blocked(document, D5, "d5_declared_minimum_not_met")
                codes = report["evidence_gates"][D5]["blocking_codes"]
                self.assertIn("d5_unresolved_region_exact_summary", codes)
                self.assertIn("d5_uniform_with_unresolved_region", codes)

        document = copy.deepcopy(self.animal)
        for observation in document["observations"]:
            if (
                observation["domain"] == D5
                and observation["role"] == "per_region_compartment_niche_construct_coverage"
                and observation["region_id"] == "TEST-region-A"
            ):
                observation.update({
                    "detection_status": "below_lod",
                    "native_value": None,
                    "region_coverage_count": None,
                    "region_coverage_fraction": None,
                    "lod": Decimal("0.01"),
                })
        report = self.assert_domain_blocked(document, D5, "d5_unresolved_region_exact_summary")
        self.assertNotIn("d5_declared_minimum_not_met", report["evidence_gates"][D5]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        for observation in document["observations"]:
            if observation["domain"] != D5:
                continue
            if observation["role"] == "per_region_compartment_niche_construct_coverage":
                observation.update({
                    "detection_status": "below_lod",
                    "native_value": None,
                    "region_coverage_count": None,
                    "region_coverage_fraction": None,
                    "lod": Decimal("0.01"),
                })
            elif observation["role"] == "declared_minimum_and_quantiles":
                observation.update({
                    "detection_status": "below_lod",
                    "native_value": None,
                    "observed_minimum_fraction": None,
                    "quantile_values": [],
                    "lod": Decimal("0.01"),
                })
            elif observation["role"] == "sectoral_skip_heterogeneity_visibility":
                observation.update({
                    "regional_pattern": "heterogeneous",
                    "affected_region_ids": ["TEST-region-A", "TEST-region-B"],
                })
        self.assert_eligible(document)

    def test_wave29_remediation_d2_bound_null_reach_contradicts_d3_d4_same_binding(self):
        document = copy.deepcopy(self.animal)
        target_observations = []
        for observation in document["observations"]:
            if (
                observation["domain"] == D2
                and observation["role"] in (
                    "target_cell_reach_primary_time",
                    "treated_comparator_reach_denominator",
                )
                and observation["arm_id"] == "TEST-ARM-TREATED-1"
            ):
                observation.update({
                    "detection_status": "below_lod",
                    "native_value": None,
                    "reached_count": None,
                    "lod": Decimal("0.01"),
                })
                if observation["role"] == "target_cell_reach_primary_time":
                    target_observations.append(observation)
        self.assertTrue(target_observations)
        report = self.assert_domain_blocked(document, D2, "d2_d3_bound_null_vs_positive_reach")
        self.assertIn("d2_d4_bound_null_vs_positive_reach", report["evidence_gates"][D2]["blocking_codes"])
        self.assertIn("d2_d3_bound_null_vs_positive_reach", report["evidence_gates"][D3]["blocking_codes"])
        self.assertIn("d2_d4_bound_null_vs_positive_reach", report["evidence_gates"][D4]["blocking_codes"])
        self.assertFalse(report["research_completeness"]["treated_scope_measured"])
        assessments = {
            item["observation_id"]: item for item in report["observation_assessments"]
        }
        for observation in target_observations:
            assessment = assessments[observation["observation_id"]]
            self.assertEqual("not_measured_or_ineligible", assessment["empirical_status"])
            self.assertIn("d2_d3_bound_null_vs_positive_reach", assessment["blocking_codes"])
            self.assertIn("d2_d4_bound_null_vs_positive_reach", assessment["blocking_codes"])

    def test_wave29_remediation_d2_comparator_only_bound_null_all_single_units_and_control(self):
        control = self.assert_eligible(self.animal)
        self.assertTrue(control["research_completeness"]["treated_scope_measured"])
        for mode in ("all_units", "single_unit"):
            with self.subTest(mode=mode):
                document = copy.deepcopy(self.animal)
                comparators = [
                    observation for observation in document["observations"]
                    if observation["domain"] == D2
                    and observation["role"] == "treated_comparator_reach_denominator"
                ]
                self.assertTrue(comparators)
                targets = comparators if mode == "all_units" else comparators[:1]
                target_keys = {
                    (
                        observation["arm_id"], observation["stratum_id"],
                        observation["unit_id"], observation["scheduled_time"],
                    )
                    for observation in targets
                }
                for observation in targets:
                    observation.update({
                        "detection_status": "below_lod",
                        "native_value": None,
                        "reached_count": None,
                    })
                report = self.assert_domain_blocked(
                    document, D2, "d2_role_denominator_mismatch"
                )
                for domain in (D2, D3, D4):
                    codes = report["evidence_gates"][domain]["blocking_codes"]
                    if domain == D2:
                        self.assertIn("d2_d3_bound_null_vs_positive_reach", codes)
                        self.assertIn("d2_d4_bound_null_vs_positive_reach", codes)
                    elif domain == D3:
                        self.assertIn("d2_d3_bound_null_vs_positive_reach", codes)
                    else:
                        self.assertIn("d2_d4_bound_null_vs_positive_reach", codes)
                self.assertFalse(report["research_completeness"]["treated_scope_measured"])
                assessments = {
                    item["observation_id"]: item for item in report["observation_assessments"]
                }
                targets_by_id = {observation["observation_id"]: observation for observation in targets}
                for observation in document["observations"]:
                    key = (
                        observation["arm_id"], observation["stratum_id"],
                        observation["unit_id"], observation["scheduled_time"],
                    )
                    if key not in target_keys:
                        continue
                    if observation["domain"] == D2 and observation["role"] == "target_cell_reach_primary_time":
                        assessment = assessments[observation["observation_id"]]
                        self.assertEqual("not_measured_or_ineligible", assessment["empirical_status"])
                        self.assertIn("d2_role_denominator_mismatch", assessment["blocking_codes"])
                    if observation["observation_id"] in targets_by_id:
                        assessment = assessments[observation["observation_id"]]
                        self.assertEqual("not_measured_or_ineligible", assessment["empirical_status"])
                        self.assertIn("d2_role_denominator_mismatch", assessment["blocking_codes"])
                        self.assertIn("d2_d3_bound_null_vs_positive_reach", assessment["blocking_codes"])
                        self.assertIn("d2_d4_bound_null_vs_positive_reach", assessment["blocking_codes"])
                    if observation["domain"] == D3 and observation["role"] == "cell_resolved_intended_edit":
                        assessment = assessments[observation["observation_id"]]
                        self.assertEqual("not_measured_or_ineligible", assessment["empirical_status"])
                        self.assertIn("d2_d3_bound_null_vs_positive_reach", assessment["blocking_codes"])
                    if observation["domain"] == D4 and observation["role"] == "mutually_exclusive_target_partition":
                        assessment = assessments[observation["observation_id"]]
                        self.assertEqual("not_measured_or_ineligible", assessment["empirical_status"])
                        self.assertIn("d2_d4_bound_null_vs_positive_reach", assessment["blocking_codes"])

    def test_wave29_remediation_genotype_method_resolution_basis_swaps_and_controls(self):
        def configure(document, method, resolution, basis):
            for requirement in document["requirements"]:
                if requirement["domain"] not in (D3, D4):
                    continue
                assay = next(
                    item for item in document["assays"]
                    if item["assay_id"] == requirement["assay_id"]
                )
                if assay["method_class"] in {
                    "single_cell_genotyping", "single_nucleus_genotyping",
                    "cell_resolved_genotyping",
                }:
                    assay["method_class"] = method
                    assay["cellular_resolution"] = resolution
            for observation in document["observations"]:
                if observation["domain"] == D3 or (
                    observation["domain"] == D4 and observation["role"] in empirical.D4_COUNT_ROLES
                ):
                    if observation["intended_genotype_basis"] not in {
                        "not_applicable", "bulk_vaf_proxy", "bulk_ngs_read_fraction", "inferred",
                    }:
                        observation["intended_genotype_basis"] = basis

        for method, resolution, basis in (
            ("single_nucleus_genotyping", "single_cell", "direct_per_cell_genotype"),
            ("single_cell_genotyping", "single_nucleus", "single_nucleus_genotype"),
        ):
            with self.subTest(swapped=(method, resolution, basis)):
                document = copy.deepcopy(self.animal)
                configure(document, method, resolution, basis)
                report = self.assert_domain_blocked(document, D3, "assay_method_resolution_mismatch")
                self.assertIn("genotype_method_basis_mismatch", report["evidence_gates"][D3]["blocking_codes"])
                self.assertIn("assay_method_resolution_mismatch", report["evidence_gates"][D4]["blocking_codes"])
                self.assertIn("genotype_method_basis_mismatch", report["evidence_gates"][D4]["blocking_codes"])

        for method, resolution, basis in (
            ("single_nucleus_genotyping", "single_nucleus", "single_nucleus_genotype"),
            ("single_cell_genotyping", "cell_resolved", "direct_per_cell_genotype"),
            ("cell_resolved_genotyping", "cell_resolved", "cell_resolved_genotype"),
            ("cell_resolved_genotyping", "cell_resolved", "direct_per_cell_genotype"),
        ):
            with self.subTest(valid=(method, resolution, basis)):
                document = copy.deepcopy(self.animal)
                configure(document, method, resolution, basis)
                self.assert_eligible(document)

class DeliveryCoverageCliTests(unittest.TestCase):
    def setUp(self):
        self.environment = dict(
            os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING="utf-8"
        )
        self.command = [
            sys.executable, "-B", "-m", "baseevidence.cli",
            "assess-delivery-coverage-evidence", "--dataset", str(EXAMPLE_PATH),
        ]
        self.expected = encode_delivery_cell_coverage_empirical(
            assess_delivery_cell_coverage_empirical_input(
                load_delivery_cell_coverage_empirical_input(EXAMPLE_PATH)
            )
        )

    def assert_no_traceback(self, stderr_bytes):
        self.assertNotIn(b"Traceback", stderr_bytes)

    def test_cli_stdout_out_identity_malformed_no_clobber_and_dangling_symlink(self):
        direct = subprocess.run(
            self.command, env=self.environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False
        )
        self.assertEqual(0, direct.returncode, direct.stderr.decode("utf-8", "replace"))
        self.assert_no_traceback(direct.stderr)
        self.assertEqual(self.expected, direct.stdout)
        parsed = json.loads(direct.stdout.decode("utf-8"))
        self.assertEqual("none", parsed["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("insufficient", parsed["research_completeness"]["evidence_status"])
        for encoding in ("latin-1", "ascii"):
            with self.subTest(encoding=encoding):
                encoded_env = dict(self.environment, PYTHONIOENCODING=encoding)
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    target = root / "nested" / "report.json"
                    completed = subprocess.run(
                        self.command + ["--out", str(target)], env=encoded_env,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                    )
                    self.assertEqual(0, completed.returncode, completed.stderr.decode("utf-8", "replace"))
                    self.assert_no_traceback(completed.stderr)
                    self.assertEqual(direct.stdout, completed.stdout)
                    self.assertEqual(direct.stdout, target.read_bytes())
                    original = target.read_bytes()
                    repeated = subprocess.run(
                        self.command + ["--out", str(target)], env=encoded_env,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                    )
                    self.assertEqual(2, repeated.returncode)
                    self.assertEqual(b"", repeated.stdout)
                    self.assert_no_traceback(repeated.stderr)
                    self.assertEqual(original, target.read_bytes())
                    self.assertFalse(any(
                        item.name.startswith(f".{target.name}.tmp-") for item in target.parent.iterdir()
                    ))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            existing = root / "existing.json"
            sentinel = b"SYNTHETIC TEST-ONLY existing output sentinel"
            existing.write_bytes(sentinel)
            blocked = subprocess.run(
                self.command + ["--out", str(existing)], env=self.environment,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(2, blocked.returncode)
            self.assertEqual(b"", blocked.stdout)
            self.assert_no_traceback(blocked.stderr)
            self.assertEqual(sentinel, existing.read_bytes())
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "absent.json")
            dangling_run = subprocess.run(
                self.command + ["--out", str(dangling)], env=self.environment,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(2, dangling_run.returncode)
            self.assertEqual(b"", dangling_run.stdout)
            self.assert_no_traceback(dangling_run.stderr)
            self.assertTrue(dangling.is_symlink())
            self.assertFalse((root / "absent.json").exists())
            self.assertFalse(any(
                item.name.startswith(f".{name}.tmp-")
                for name in (existing.name, dangling.name)
                for item in root.iterdir()
            ))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            malformed = root / "malformed.json"
            malformed.write_bytes(b"{")
            target = root / "malformed-output.json"
            run = subprocess.run(
                [
                    sys.executable, "-B", "-m", "baseevidence.cli",
                    "assess-delivery-coverage-evidence",
                    "--dataset", str(malformed), "--out", str(target),
                ],
                env=self.environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(2, run.returncode)
            self.assertEqual(b"", run.stdout)
            self.assert_no_traceback(run.stderr)
            self.assertFalse(target.exists())
            self.assertFalse(any(
                item.name.startswith(f".{target.name}.tmp-") for item in root.iterdir()
            ))
            direct_malformed = subprocess.run(
                [
                    sys.executable, "-B", "-m", "baseevidence.cli",
                    "assess-delivery-coverage-evidence", "--dataset", str(malformed),
                ],
                env=self.environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(2, direct_malformed.returncode)
            self.assertEqual(b"", direct_malformed.stdout)
            self.assert_no_traceback(direct_malformed.stderr)
            dangling_dataset = root / "dangling-dataset.json"
            dangling_dataset.symlink_to(root / "missing-dataset.json")
            dangling_run = subprocess.run(
                [
                    sys.executable, "-B", "-m", "baseevidence.cli",
                    "assess-delivery-coverage-evidence", "--dataset", str(dangling_dataset),
                ],
                env=self.environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(2, dangling_run.returncode)
            self.assertEqual(b"", dangling_run.stdout)
            self.assert_no_traceback(dangling_run.stderr)

    def test_non_ascii_utf8_cli_under_ascii_stdio_encoding(self):
        document = copy.deepcopy(load_delivery_cell_coverage_empirical_input(EXAMPLE_PATH))
        document["provenance"]["source_description"] = "SYNTHETIC TEST-ONLY Δ漢字🙂 provenance"
        expected = encode_delivery_cell_coverage_empirical(
            assess_delivery_cell_coverage_empirical_input(document)
        )
        self.assertIn("Δ漢字🙂".encode("utf-8"), expected)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "nonascii-input.json"
            target = root / "nonascii-report.json"
            source.write_bytes(empirical._canonical_json(document))
            env = dict(self.environment, PYTHONIOENCODING="ascii")
            run = subprocess.run(
                [
                    sys.executable, "-B", "-m", "baseevidence.cli",
                    "assess-delivery-coverage-evidence",
                    "--dataset", str(source), "--out", str(target),
                ],
                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(0, run.returncode, run.stderr.decode("utf-8", "replace"))
            self.assertEqual(expected, run.stdout)
            self.assertEqual(expected, target.read_bytes())


class DeliveryCoverageRemediationRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_document(model_class="animal")
        cls.human_obs = measured_document(model_class="human", design_class="human_observational")

    def test_c1_1_below_lod_vs_observed_zero_fails_all_affected_domains_and_assessments(self):
        # D2 below_lod vs D3/D4 observed_zero
        doc1 = copy.deepcopy(self.animal)
        affected_d2_ids = set()
        affected_d3_ids = set()
        affected_d4_ids = set()
        for obs in doc1["observations"]:
            if obs["arm_id"] == "TEST-ARM-TREATED-1":
                if obs["domain"] == D2 and obs["role"] in (
                    "target_cell_reach_primary_time",
                    "treated_comparator_reach_denominator",
                ):
                    obs.update(
                        detection_status="below_lod",
                        native_value=None,
                        reached_count=None,
                        lod=Decimal("0.01"),
                    )
                    affected_d2_ids.add(obs["observation_id"])
                elif obs["domain"] == D3 and obs["role"] == "cell_resolved_intended_edit":
                    obs.update(
                        detection_status="observed_zero",
                        native_value=Decimal(0),
                        reached_count=0,
                        intended_edited_count=0,
                        monoallelic_intended_count=0,
                        biallelic_intended_count=0,
                    )
                    affected_d3_ids.add(obs["observation_id"])
                elif obs["domain"] == D4 and obs["role"] == "mutually_exclusive_target_partition":
                    obs.update(
                        detection_status="observed_zero",
                        native_value=Decimal(0),
                        partition_reached_count=0,
                        partition_edited_count=0,
                        partition_unedited_count=0,
                        partition_bystander_count=0,
                        partition_indel_count=0,
                        partition_ambiguous_count=0,
                        partition_monoallelic_intended_count=0,
                        partition_biallelic_intended_count=0,
                    )
                    affected_d4_ids.add(obs["observation_id"])
        rep1 = assess_delivery_cell_coverage_empirical_input(doc1)
        self.assertEqual("none", rep1["research_completeness"]["maximum_positive_claim"])
        self.assertFalse(rep1["evidence_gates"][D2]["gate_passed_for_research_evidence"])
        self.assertFalse(rep1["evidence_gates"][D3]["gate_passed_for_research_evidence"])
        self.assertFalse(rep1["evidence_gates"][D4]["gate_passed_for_research_evidence"])
        self.assertIn("d2_d3_reach_state_mismatch", rep1["evidence_gates"][D2]["blocking_codes"])
        self.assertIn("d2_d4_reach_state_mismatch", rep1["evidence_gates"][D2]["blocking_codes"])
        self.assertIn("d2_d3_reach_state_mismatch", rep1["evidence_gates"][D3]["blocking_codes"])
        self.assertIn("d2_d4_reach_state_mismatch", rep1["evidence_gates"][D4]["blocking_codes"])
        assessments1 = {item["observation_id"]: item for item in rep1["observation_assessments"]}
        for oid in affected_d2_ids:
            self.assertEqual("not_measured_or_ineligible", assessments1[oid]["empirical_status"])
            self.assertIn("d2_d3_reach_state_mismatch", assessments1[oid]["blocking_codes"])
            self.assertIn("d2_d4_reach_state_mismatch", assessments1[oid]["blocking_codes"])
        for oid in affected_d3_ids:
            self.assertEqual("not_measured_or_ineligible", assessments1[oid]["empirical_status"])
            self.assertIn("d2_d3_reach_state_mismatch", assessments1[oid]["blocking_codes"])
        for oid in affected_d4_ids:
            self.assertEqual("not_measured_or_ineligible", assessments1[oid]["empirical_status"])
            self.assertIn("d2_d4_reach_state_mismatch", assessments1[oid]["blocking_codes"])

        # D3 below_lod vs D4 observed_zero
        doc2 = copy.deepcopy(self.animal)
        d3_ids2 = set()
        d4_ids2 = set()
        for obs in doc2["observations"]:
            if obs["arm_id"] == "TEST-ARM-TREATED-1":
                if obs["domain"] == D3 and obs["role"] == "cell_resolved_intended_edit":
                    obs.update(
                        detection_status="below_lod",
                        native_value=None,
                        reached_count=None,
                        intended_edited_count=None,
                        monoallelic_intended_count=None,
                        biallelic_intended_count=None,
                        lod=Decimal("0.01"),
                    )
                    d3_ids2.add(obs["observation_id"])
                elif obs["domain"] == D4 and obs["role"] == "mutually_exclusive_target_partition":
                    obs.update(
                        detection_status="observed_zero",
                        native_value=Decimal(0),
                        partition_reached_count=0,
                        partition_edited_count=0,
                        partition_unedited_count=0,
                        partition_bystander_count=0,
                        partition_indel_count=0,
                        partition_ambiguous_count=0,
                        partition_monoallelic_intended_count=0,
                        partition_biallelic_intended_count=0,
                    )
                    d4_ids2.add(obs["observation_id"])
        rep2 = assess_delivery_cell_coverage_empirical_input(doc2)
        self.assertFalse(rep2["evidence_gates"][D3]["gate_passed_for_research_evidence"])
        self.assertFalse(rep2["evidence_gates"][D4]["gate_passed_for_research_evidence"])
        self.assertIn("d3_d4_reach_state_mismatch", rep2["evidence_gates"][D3]["blocking_codes"])
        self.assertIn("d3_d4_reach_state_mismatch", rep2["evidence_gates"][D4]["blocking_codes"])
        assessments2 = {item["observation_id"]: item for item in rep2["observation_assessments"]}
        for oid in d3_ids2 | d4_ids2:
            self.assertEqual("not_measured_or_ineligible", assessments2[oid]["empirical_status"])
            self.assertIn("d3_d4_reach_state_mismatch", assessments2[oid]["blocking_codes"])

    def test_m2_1_intra_d3_intra_d4_and_d3_d4_mismatches_mark_assessments_ineligible(self):
        # 1) Intra-D3 mismatch
        doc_d3 = copy.deepcopy(self.animal)
        d3_primary = next(
            obs for obs in doc_d3["observations"]
            if obs["domain"] == D3 and obs["role"] == "cell_resolved_intended_edit"
            and obs["arm_id"] == "TEST-ARM-TREATED-1"
        )
        d3_other = next(
            obs for obs in doc_d3["observations"]
            if obs["domain"] == D3 and obs["role"] == "diploid_both_allele_state_separation"
            and obs["arm_id"] == d3_primary["arm_id"]
            and obs["unit_id"] == d3_primary["unit_id"]
            and obs["scheduled_time"] == d3_primary["scheduled_time"]
        )
        d3_other["intended_edited_count"] = d3_other["intended_edited_count"] - 1
        d3_other["monoallelic_intended_count"] = d3_other["monoallelic_intended_count"] - 1
        rep_d3 = assess_delivery_cell_coverage_empirical_input(doc_d3)
        a_d3 = {item["observation_id"]: item for item in rep_d3["observation_assessments"]}
        for oid in (d3_primary["observation_id"], d3_other["observation_id"]):
            self.assertEqual("not_measured_or_ineligible", a_d3[oid]["empirical_status"])
            self.assertIn("d3_role_consistency_mismatch", a_d3[oid]["blocking_codes"])

        # 2) Intra-D4 mismatch
        doc_d4 = copy.deepcopy(self.animal)
        d4_primary = next(
            obs for obs in doc_d4["observations"]
            if obs["domain"] == D4 and obs["role"] == "mutually_exclusive_target_partition"
            and obs["arm_id"] == "TEST-ARM-TREATED-1"
        )
        d4_other = next(
            obs for obs in doc_d4["observations"]
            if obs["domain"] == D4 and obs["role"] == "allele_state_partition_conservation"
            and obs["arm_id"] == d4_primary["arm_id"]
            and obs["unit_id"] == d4_primary["unit_id"]
            and obs["scheduled_time"] == d4_primary["scheduled_time"]
        )
        d4_other["partition_edited_count"] = d4_other["partition_edited_count"] - 1
        d4_other["partition_unedited_count"] = d4_other["partition_unedited_count"] + 1
        d4_other["partition_monoallelic_intended_count"] = d4_other["partition_monoallelic_intended_count"] - 1
        rep_d4 = assess_delivery_cell_coverage_empirical_input(doc_d4)
        a_d4 = {item["observation_id"]: item for item in rep_d4["observation_assessments"]}
        for oid in (d4_primary["observation_id"], d4_other["observation_id"]):
            self.assertEqual("not_measured_or_ineligible", a_d4[oid]["empirical_status"])
            self.assertIn("d4_role_partition_mismatch", a_d4[oid]["blocking_codes"])

        # 3) D3 <-> D4 target/reached denominator mismatch
        doc_d34 = copy.deepcopy(self.animal)
        d3_obs = next(
            obs for obs in doc_d34["observations"]
            if obs["domain"] == D3 and obs["role"] == "cell_resolved_intended_edit"
            and obs["arm_id"] == "TEST-ARM-TREATED-1"
        )
        d4_obs = next(
            obs for obs in doc_d34["observations"]
            if obs["domain"] == D4 and obs["role"] == "mutually_exclusive_target_partition"
            and obs["arm_id"] == d3_obs["arm_id"]
            and obs["unit_id"] == d3_obs["unit_id"]
            and obs["scheduled_time"] == d3_obs["scheduled_time"]
        )
        d4_obs["partition_target_count"] = d4_obs["partition_target_count"] + 10
        d4_obs["partition_unedited_count"] = d4_obs["partition_unedited_count"] + 10
        rep_d34 = assess_delivery_cell_coverage_empirical_input(doc_d34)
        a_d34 = {item["observation_id"]: item for item in rep_d34["observation_assessments"]}
        for oid in (d3_obs["observation_id"], d4_obs["observation_id"]):
            self.assertEqual("not_measured_or_ineligible", a_d34[oid]["empirical_status"])
            self.assertIn("d3_d4_target_denominator_mismatch", a_d34[oid]["blocking_codes"])

    def test_h8_1_design_reporting_observational_schedule_and_d4_negative_gates(self):
        # 1) All 4 _add_design_reporting_issues gates
        for field, value, expected_code in (
            ("provenance", {**self.animal["design_reporting"]["provenance"], "record_kind": "synthetic"}, "design_reporting_provenance_not_measured"),
            ("sample_size_rationale_status", "incomplete", "missing_sample_size_rationale"),
            ("allocation_reporting_status", "incomplete", "missing_allocation_reporting"),
            ("blinding_reporting_status", "incomplete", "missing_blinding_reporting"),
        ):
            with self.subTest(design_reporting_field=field):
                doc = copy.deepcopy(self.animal)
                doc["design_reporting"][field] = value
                rep = assess_delivery_cell_coverage_empirical_input(doc)
                self.assertFalse(rep["evidence_gates"][D1]["gate_passed_for_research_evidence"])
                self.assertIn(expected_code, rep["evidence_gates"][D1]["blocking_codes"])

        # 2) All 7 _add_observational_issues gates
        obs_cases = (
            ("time_zero_aligned", lambda d: d["observational_design"].__setitem__("time_zero_aligned", False), "observational_time_zero_not_aligned"),
            ("followup_aligned", lambda d: d["observational_design"].__setitem__("followup_aligned", False), "observational_followup_not_aligned"),
            ("exposure_observed", lambda d: d["observational_design"].__setitem__("exposure_observed", False), "observational_exposure_not_observed"),
            ("confounding_control_assessed", lambda d: d["observational_design"].__setitem__("confounding_control_assessed", False), "observational_confounding_not_handled"),
            ("observational_provenance", lambda d: d["observational_design"]["provenance"].__setitem__("record_kind", "synthetic"), "observational_provenance_not_measured"),
            ("allocation_blinding", lambda d: d["arms"][0].__setitem__("allocation_blinding_declared", True), "observational_allocation_blinding_declared"),
        )
        for name, mutate, expected_code in obs_cases:
            with self.subTest(observational=name):
                doc = copy.deepcopy(self.human_obs)
                mutate(doc)
                rep = assess_delivery_cell_coverage_empirical_input(doc)
                self.assertFalse(rep["evidence_gates"][D1]["gate_passed_for_research_evidence"])
                self.assertIn(expected_code, rep["evidence_gates"][D1]["blocking_codes"])

        # Direct _add_observational_issues check for blank definition fields (also rejected at ingress)
        obs_issues = empirical._Issues(empirical._WorkBudget())
        obs_regs = {
            "observational_design": {**copy.deepcopy(self.human_obs["observational_design"]), "comparator_definition": "   "},
            "arms": [],
        }
        empirical._add_observational_issues(obs_regs, obs_issues)
        self.assertIn("observational_definition_missing", set(obs_issues.codes))

        # 3) All 4 _requirement_schedule_issues gates
        sched_cases = (
            ("d1_baseline", D1, lambda req: req["schedule"][0].__setitem__("time", Decimal(1)), "d1_baseline_schedule_invalid"),
            ("primary_d2", D2, lambda req: req["schedule"][0].__setitem__("time", Decimal(99)), "primary_schedule_invalid"),
            ("d6_missing_longitudinal", D6, None, "missing_longitudinal_design"),
            ("d6_bad_schedule", D6, lambda req: req["schedule"].pop(), "d6_schedule_invalid"),
        )
        for name, domain, mutate_req, expected_code in sched_cases:
            with self.subTest(schedule_case=name):
                doc = copy.deepcopy(self.animal)
                if name == "d6_missing_longitudinal":
                    doc["longitudinal_design"] = None
                else:
                    req = next(item for item in doc["requirements"] if item["domain"] == domain)
                    mutate_req(req)
                rep = assess_delivery_cell_coverage_empirical_input(doc)
                self.assertFalse(rep["evidence_gates"][domain]["gate_passed_for_research_evidence"])
                self.assertIn(expected_code, rep["evidence_gates"][domain]["blocking_codes"])

        # 4) _d4_observation_issues gates (repair_policy & ploidy_context)
        for field, value, expected_code in (
            ("repair_policy", "best_of_n", "best_of_n_or_unresolved_repair_policy"),
            ("ploidy_context", "polyploid", "d4_diploid_context_required"),
        ):
            with self.subTest(d4_field=field):
                doc = copy.deepcopy(self.animal)
                obs = next(item for item in doc["observations"] if item["domain"] == D4)
                obs[field] = value
                rep = assess_delivery_cell_coverage_empirical_input(doc)
                self.assertFalse(rep["evidence_gates"][D4]["gate_passed_for_research_evidence"])
                self.assertIn(expected_code, rep["evidence_gates"][D4]["blocking_codes"])

    def test_h5_3_large_unit_list_and_schedule_index_scaling_and_m4_3_distinct_long_ids(self):
        large = measured_document(model_class="animal", units_per_arm=30)
        self.assertGreaterEqual(len(large["units"]), 60)
        rep = assess_delivery_cell_coverage_empirical_input(large)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, rep["research_completeness"]["maximum_positive_claim"])
        self.assertTrue(all(gate["gate_passed_for_research_evidence"] for gate in rep["evidence_gates"].values()))

        # M4.3: >24-byte unit IDs remain distinct in diagnostics without collision
        long_a = "TEST-LONG-DELIVERY-UNIT-ALPHA-0001"
        long_b = "TEST-LONG-DELIVERY-UNIT-BRAVO-0001"
        self.assertGreater(len(long_a.encode("utf-8")), 24)
        self.assertNotEqual(
            empirical._compact_diagnostic_token(long_a),
            empirical._compact_diagnostic_token(long_b),
        )


class DeliveryCoverageOutputPublicationRegressionTests(
    NativeOutputPublicationRegressionMixin, unittest.TestCase
):
    native_command = "assess-delivery-coverage-evidence"
    native_dataset = EXAMPLE_PATH
    native_temporary_prefix = ""


if __name__ == "__main__":
    unittest.main()
