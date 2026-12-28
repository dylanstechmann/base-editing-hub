"""Focused Wave 28 native tests for the genomic-instability/oncogenic assessor.

All fixture records are SYNTHETIC TEST-ONLY inventions, never biological data.
"""

from __future__ import annotations

import copy
import hashlib
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import tracemalloc
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_UP, Decimal, localcontext
from pathlib import Path
from unittest import mock

from baseevidence import cli as cli_module
from baseevidence import genomic_instability_oncogenic_empirical as empirical
from baseevidence.cli import main
from baseevidence.genomic_instability_oncogenic_empirical import (
    ANALYSIS_KIND,
    D1,
    D2,
    D3,
    D4,
    D5,
    D6,
    DOMAIN_LEDGER_KEYS,
    EMPIRICAL_DOMAINS,
    INPUT_SCHEMA_ID,
    LIMITATIONS,
    MAXIMUM_POSITIVE_CLAIM,
    NONCLAIMS,
    SCHEMA_ID,
    SCOPE_KEY,
    assess_genomic_instability_oncogenic_empirical_input,
    encode_genomic_instability_oncogenic_empirical,
    load_genomic_instability_oncogenic_empirical_input,
)

try:
    from tests._ledger_test_helpers import ARTIFACT_REQUEST_PINS, NATIVE_DEMO_INPUT_PINS
except ModuleNotFoundError:
    from _ledger_test_helpers import ARTIFACT_REQUEST_PINS, NATIVE_DEMO_INPUT_PINS

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
_CLI_WIRING_MOD = sys.modules.get("test_cli_wiring") or importlib.import_module("tests.test_cli_wiring")
NativeOutputPublicationRegressionMixin = _CLI_WIRING_MOD.NativeOutputPublicationRegressionMixin

EXAMPLE_PATH = REPO_ROOT / "examples" / "genomic_instability_oncogenic_empirical_demo.json"
TEST_ONLY = "SYNTHETIC TEST-ONLY"
DEMO_INPUT_SIZE = 11250
DEMO_INPUT_SHA256 = NATIVE_DEMO_INPUT_PINS["genomic_instability_oncogenic_empirical_demo.json"]
DEMO_REPORT_SIZE = 41525
DEMO_REPORT_SHA256 = ARTIFACT_REQUEST_PINS["genomic_instability_oncogenic_empirical.json"]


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


def _arm_units(arm_id: str, units_per_arm: int) -> list[str]:
    suffix = "IDX" if arm_id == "TEST-ARM-IDX" else "CTL"
    return [f"TEST-U-{suffix}-{index}" for index in range(1, units_per_arm + 1)]


def _schedule_for(domain: str, role: str) -> list[dict[str, object]]:
    zero = Decimal(0)
    if domain == D1:
        if role in {
            "baseline_somatic_mutation", "baseline_clonal_mosaicism_chip", "baseline_pre_existing_lesions",
        }:
            return [{"time": zero, "phase": "baseline"}]
        if role == "downstream_clone_lesion_persistence":
            return [{"time": Decimal(4), "phase": "post_cessation"}]
        return [{"time": Decimal(1), "phase": "on_exposure"}]
    if domain == D2:
        return [{"time": zero, "phase": "baseline"}, {"time": Decimal(2), "phase": "on_exposure"}]
    if domain == D3:
        if role in {"baseline_germline_exclusion", "pre_existing_germline_or_somatic"}:
            return [{"time": zero, "phase": "baseline"}]
        return [{"time": Decimal(2), "phase": "on_exposure"}]
    if domain == D4:
        if role == "longitudinal_clone_expansion":
            return [
                {"time": Decimal(2), "phase": "on_exposure"},
                {"time": Decimal(4), "phase": "post_cessation"},
            ]
        return [{"time": Decimal(2), "phase": "on_exposure"}]
    if domain == D5:
        if role == "baseline_prevalent_neoplasia":
            return [{"time": zero, "phase": "baseline"}]
        return [{"time": Decimal(8), "phase": "terminal"}]
    if domain == D6:
        if role == "administration_cessation":
            return [{"time": Decimal(3), "phase": "post_cessation"}]
        if role == "late_surveillance_ascertainment":
            return [
                {"time": Decimal(4), "phase": "post_cessation"},
                {"time": Decimal(8), "phase": "late_surveillance"},
            ]
        return [{"time": Decimal(4), "phase": "post_cessation"}]
    raise AssertionError(f"unsupported domain {domain}")


def _required_roles(domain: str) -> list[str]:
    if domain != D2:
        return list(empirical.DOMAIN_ROLES[domain])
    fixed = [
        "large_deletion",
        "cnv_gain_loss",
        "aneuploidy",
        "intrachromosomal_translocation",
        "vector_integration_host_deletion_vector_rearrangement",
    ]
    return sorted(fixed + ["damage_marker_supporting_only"])


def _assay_for(
    domain: str, role: str, assay_id: str, unit_kind: str, research_scope: dict[str, object],
) -> dict[str, object]:
    kind = empirical.ROLE_ENDPOINT_KIND[domain][role]
    quantitative = kind in empirical.QUANTITATIVE_ENDPOINT_KINDS
    requires_lod = kind in empirical.REQUIRES_LOD_KINDS
    d1_genomic = domain == D1 and role in empirical.D1_GENOMIC_ROLES
    genomic = kind in empirical.GENOMIC_ASSAY_KINDS or d1_genomic
    d2_genome_wide = domain == D2 and role in empirical.D2_GENOME_WIDE_ROLES
    d5_endpoint = kind in empirical.D5_ENDPOINT_KINDS
    lod: Decimal | None
    loq: Decimal | None
    if requires_lod:
        if kind == "damage_marker":
            lod, loq = Decimal("0.5"), Decimal("1")
        else:
            lod, loq = Decimal("0.001"), Decimal("0.002")
    else:
        lod, loq = None, None
    variant_scope = research_scope["variant_nomination_scope"]
    pathology_scope = research_scope["pathology_scope"]
    if kind == "structural_instability":
        measurement_target = (
            "integration_junction"
            if role == "vector_integration_host_deletion_vector_rearrangement"
            else "structural_variant"
        )
    elif kind == "damage_marker":
        measurement_target = "structural_variant"
    elif kind in {"sequence_lesion", "germline_exclusion", "variant_nomination", "direct_confirmation"}:
        measurement_target = (
            "editing_outcome" if role in {"intended_on_target_edit", "on_target_bystander_edit"} else "mutation"
        )
    elif domain == D1:
        if role == "integration_presence":
            measurement_target = "integration_junction"
        elif role == "vector_genome_presence":
            measurement_target = "vector_genome"
        elif role == "edit_persistence":
            measurement_target = "editing_outcome"
        elif role == "downstream_clone_lesion_persistence":
            measurement_target = "clone"
        elif role in {"baseline_somatic_mutation", "baseline_clonal_mosaicism_chip"}:
            measurement_target = "mutation"
        elif role == "baseline_pre_existing_lesions":
            measurement_target = "pathology"
        else:
            measurement_target = "exposure_state"
    elif domain == D4:
        measurement_target = "clone"
    elif d5_endpoint:
        measurement_target = "pathology"
    elif domain == D6 and kind == "late_surveillance":
        measurement_target = "pathology"
    elif domain == D6:
        measurement_target = "exposure_state"
    else:
        measurement_target = "not_applicable"
    if domain == D1:
        if role in empirical.D1_BASELINE_ROLES:
            baseline_or_post = "baseline"
        else:
            baseline_or_post = "post"
    elif domain == D2:
        baseline_or_post = "both"
    elif domain == D3:
        if role in {"baseline_germline_exclusion", "pre_existing_germline_or_somatic"}:
            baseline_or_post = "baseline"
        else:
            baseline_or_post = "post"
    elif domain == D4:
        baseline_or_post = "post"
    elif domain == D5:
        baseline_or_post = "baseline" if role == "baseline_prevalent_neoplasia" else "post"
    else:
        baseline_or_post = "post"
    review_mode = "informed_independent_multi_level_peer" if d5_endpoint else "not_applicable"
    blinded = False
    topic_prespecified = bool(d5_endpoint)
    matrix = "organ_tissue" if d5_endpoint else ("pathology_record" if kind == "late_surveillance" else ("genomic_dna" if domain in {D1, D2, D3, D4} else "clinical_record"))
    qc_profile = kind
    if domain == D1:
        if role in empirical.D1_GENOMIC_ROLES:
            method_class = "targeted_capture"
        elif role == "baseline_pre_existing_lesions":
            method_class = "pathology_review"
        else:
            method_class = "other_declared"
    elif domain == D2:
        if role in empirical.D2_GENOME_WIDE_ROLES:
            method_class = "whole_genome_sequencing"
        elif role == empirical.D2_DAMAGE_MARKER_ROLE:
            method_class = "immunohistochemistry"
        else:
            method_class = "targeted_capture"
    elif domain == D3:
        method_class = "targeted_capture"
    elif d5_endpoint or kind == "late_surveillance":
        method_class = "pathology_review"
    else:
        method_class = "not_applicable"
    genome_wide_coverage = bool(d2_genome_wide)
    assay_scope = "genome_wide" if d2_genome_wide else ("targeted" if genomic else "not_applicable")
    return {
        "assay_id": assay_id,
        "endpoint_kind": kind,
        "measurement_class": empirical.EXPECTED_MEASUREMENT_CLASS[kind],
        "system_context": "in_vivo",
        "post_administration_in_vivo": True,
        "matrix": matrix,
        "assay_scope": assay_scope,
        "cellular_resolution": "bulk" if genomic else "not_applicable",
        "genome_wide_coverage": genome_wide_coverage,
        "callable_scope": f"{TEST_ONLY} callable scope" if genomic else None,
        "callable_quantity": Decimal(1000) if genomic else None,
        "depth": Decimal(100) if genomic else None,
        "lod": lod,
        "loq": loq,
        "sensitivity_declared": bool(requires_lod),
        "qualified": True,
        "blinded": blinded,
        "review_mode": review_mode,
        "review_protocol_prespecified": topic_prespecified,
        "taxonomy_system": pathology_scope["taxonomy_system"] if d5_endpoint else "not_applicable",
        "taxonomy_version": pathology_scope["taxonomy_version"] if d5_endpoint else None,
        "mechanism": f"{TEST_ONLY} declared mechanism" if genomic else None,
        "method_class": method_class,
        "measurement_target": measurement_target,
        "tissue_or_cell_type": f"{TEST_ONLY} tissue or cell type" if genomic else None,
        "baseline_or_post": baseline_or_post,
        "genome_build": variant_scope["reference_build"] if genomic else None,
        "reference_accession": variant_scope["reference_accession"] if genomic else None,
        "coordinate_scope": variant_scope["coordinate_scope"] if genomic else None,
        "covered_organ_tissue_ids": list(pathology_scope["organ_tissue_ids"]) if d5_endpoint else [],
        "amplicon_length_bp": None,
        "unit": unit_kind,
        "quantitative": quantitative,
        "qc_profile": qc_profile,
        "provenance": measured_provenance(f"assay-{assay_id}"),
        "direct_empirical": True,
        "direct_measurement": True,
        "description": f"{TEST_ONLY} invented assay {assay_id}; not a real method.",
    }


def _observation_base(
    requirement: dict[str, object], assay: dict[str, object], unit: dict[str, object], entry: dict[str, object],
    observation_id: str, unit_kind: str, time_origin_id: str,
) -> dict[str, object]:
    return {
        "observation_id": observation_id,
        "domain": requirement["domain"],
        "role": requirement["role"],
        "requirement_id": requirement["requirement_id"],
        "assay_id": requirement["assay_id"],
        "arm_id": requirement["arm_id"],
        "stratum_id": requirement["stratum_id"],
        "cohort_id": requirement["cohort_id"],
        "unit_id": unit["unit_id"],
        "time_origin_id": time_origin_id,
        "scheduled_time": entry["time"],
        "actual_time": entry["time"],
        "phase": entry["phase"],
        "status": "measured",
        "status_reason": None,
        "detection_status": "assessed",
        "native_value": None,
        "native_text": None,
        "native_unit": unit_kind,
        "lod": assay["lod"],
        "loq": assay["loq"],
        "technical_artifact_kind": "none",
        "technical_artifact_count": 0,
        "measurement_kind": "not_applicable",
        "baseline_prevalence_status": "not_applicable",
        "persistence_state": "not_applicable",
        "persistence_evidence_basis": "not_applicable",
        "baseline_time_before_exposure": None,
        "disease_temporality": "not_applicable",
        "structural_event_class": "not_applicable",
        "structural_measurement_basis": "not_applicable",
        "event_id": None,
        "sequence_size_bp": None,
        "breakpoint_resolved": None,
        "genome_build": None,
        "reference_accession": None,
        "coordinate_scope": None,
        "lesion_class": "not_applicable",
        "lesion_origin": "not_applicable",
        "measurement_basis": "not_applicable",
        "germline_excluded": False,
        "baseline_origin_status": "not_applicable",
        "nomination_level": "not_applicable",
        "confirmation_status": "not_applicable",
        "confirmed_loci": [],
        "single_cell_wga_dropout": None,
        "single_cell_coverage_uniformity": None,
        "bulk_limitation": None,
        "clone_id": None,
        "clone_identity_basis": "not_applicable",
        "clone_edited_state": "not_applicable",
        "clone_role": "not_applicable",
        "selection_scope": "not_applicable",
        "selection_evidence": None,
        "vaf": None,
        "ccf": None,
        "purity": None,
        "allele_specific_cn_ploidy": None,
        "mutant_allele_multiplicity": None,
        "tissue_region_id": None,
        "edited_population_fraction": None,
        "unmodified_population_fraction": None,
        "pathology_confirmation_status": "not_applicable",
        "lesion_behaviour": "not_applicable",
        "lesion_relation": "not_applicable",
        "organism_incidence_status": "not_applicable",
        "organ_tissue_id": None,
        "organ_examined": None,
        "lesion_multiplicity": None,
        "latency_time": None,
        "metastasis_present": None,
        "cause_attribution": None,
        "ascertainment_source": "not_applicable",
        "terminal_disposition_confirmed": None,
        "terminal_disposition_observed": "not_applicable",
        "cessation_status_observed": "not_applicable",
        "editor_activity_state": "not_applicable",
        "vector_activity_state": "not_applicable",
        "clone_persistence_state": "not_applicable",
        "lesion_persistence_state": "not_applicable",
        "late_event_type": "not_applicable",
        "index_linkage_status": "not_applicable",
        "index_linkage_id": None,
        "late_unit_risk_status": "not_applicable",
        "provenance": measured_provenance(f"observation-{observation_id}"),
        "direct_empirical": True,
        "direct_measurement": True,
        "description": f"{TEST_ONLY} invented observation {observation_id}; not biological data.",
    }


def measured_animal_document(
    units_per_arm: int = 2,
    *,
    exposures_persistent: bool = False,
    edit_persistence_state: str = "persistent",
    clone_persistence_state: str = "persistent",
    lesion_persistence_state: str = "persistent",
) -> dict[str, object]:
    """Build one complete synthetic TEST-ONLY animal in-vivo dataset.

    The returned dictionary is fresh and may be mutated by tests. It is designed
    for direct reuse by later ledger tests; all records are invented placeholders.
    """
    if units_per_arm < 2:
        raise ValueError("TEST fixture expects at least two units per arm")
    exposure_components = {
        "editor": {
            "component_id": "TEST-EXP-COMP-editor",
            "component_type": "editor",
            "identity": f"{TEST_ONLY} nonreal editor identity",
            "version": f"{TEST_ONLY}-version-1",
            "provenance": measured_provenance("exposure-editor"),
            "description": f"{TEST_ONLY} invented editor component.",
        },
        "vector": {
            "component_id": "TEST-EXP-COMP-vector",
            "component_type": "vector",
            "identity": f"{TEST_ONLY} nonreal vector identity",
            "version": f"{TEST_ONLY}-version-1",
            "provenance": measured_provenance("exposure-vector"),
            "description": f"{TEST_ONLY} invented vector component.",
        },
        "guide": {
            "component_id": "TEST-EXP-COMP-guide",
            "component_type": "guide_rna",
            "identity": f"{TEST_ONLY} nonreal guide identity",
            "version": f"{TEST_ONLY}-version-1",
            "provenance": measured_provenance("exposure-guide"),
            "description": f"{TEST_ONLY} invented guide_rna component.",
        },
    }
    component_keys = sorted(exposure_components)
    index_exposure = {
        "exposure_id": "TEST-EXP-1",
        "exposure_version": f"{TEST_ONLY}-version-1",
        "product_mode": "in_vivo_somatic_editing",
        "editing_modality": "base_editor",
        "multiplex": False,
        "target_loci": ["TEST-locus-1"],
        "component_set": exposure_components,
        "route": f"{TEST_ONLY} declared route",
        "dose_description": f"{TEST_ONLY} declared dose description",
        "administration_times": [Decimal(1)],
        "provenance": measured_provenance("index-exposure"),
        "description": f"{TEST_ONLY} single versioned index exposure; no pairwise interaction claim.",
    }
    stratum_id = "TEST-S1"
    cohort_id = "TEST-C1"
    time_origin_id = "TEST-T0"
    unit_kind = "organism"
    species_id = "TEST-species-1"
    model_id = "TEST-model-1"
    branch_id = "TEST-branch-1"
    tissue_or_organ_id = "TEST-organ-1"
    organ_id = "TEST-organ-1"
    population_id = "TEST-population-1"
    strata = [{
        "stratum_id": stratum_id,
        "cohort_id": cohort_id,
        "species_id": species_id,
        "model_id": model_id,
        "branch_id": branch_id,
        "tissue_or_organ_id": tissue_or_organ_id,
        "sex": f"{TEST_ONLY} sex",
        "age_or_stage": f"{TEST_ONLY} age/stage",
        "comorbidity": f"{TEST_ONLY} none",
        "setting": f"{TEST_ONLY} setting",
        "provenance": measured_provenance("stratum"),
        "description": f"{TEST_ONLY} one declared native stratum.",
    }]
    arm_ids = ["TEST-ARM-CTL", "TEST-ARM-IDX"]
    arm_units = {
        "TEST-ARM-IDX": _arm_units("TEST-ARM-IDX", units_per_arm),
        "TEST-ARM-CTL": _arm_units("TEST-ARM-CTL", units_per_arm),
    }
    all_units = sorted(arm_units["TEST-ARM-IDX"] + arm_units["TEST-ARM-CTL"])
    index_units = sorted(arm_units["TEST-ARM-IDX"])
    assignment_components = []
    units = []
    for unit_id in all_units:
        component_id = f"TEST-CMP-{unit_id}"
        assignment_components.append({
            "component_id": component_id,
            "component_kind": "cage",
            "clusters_units": True,
            "provenance": measured_provenance(f"component-{component_id}"),
            "description": f"{TEST_ONLY} unique cage/cluster component for {unit_id}.",
        })
        units.append({
            "unit_id": unit_id,
            "stratum_id": stratum_id,
            "cohort_id": cohort_id,
            "time_origin_id": time_origin_id,
            "assignment_component_ids": [component_id],
            "terminal_disposition": "survived_to_horizon",
            "terminal_time": Decimal(8),
            "necropsied": True,
            "provenance": measured_provenance(f"unit-{unit_id}"),
            "description": f"{TEST_ONLY} invented animal unit {unit_id}.",
        })
    arms = []
    for arm_id in ["TEST-ARM-IDX", "TEST-ARM-CTL"]:
        unit_ids = sorted(arm_units[arm_id])
        is_index = arm_id == "TEST-ARM-IDX"
        arms.append({
            "arm_id": arm_id,
            "stratum_id": stratum_id,
            "cohort_id": cohort_id,
            "exposure_group": "index_exposure" if is_index else "control",
            "control_kind": None if is_index else "vehicle",
            "component_keys": list(component_keys) if is_index else [],
            "allocation_basis": "researcher_assigned",
            "randomization_declared": True,
            "allocation_blinding_declared": True,
            "rationale": f"{TEST_ONLY} declared {'index exposure' if is_index else 'vehicle control'} arm.",
            "enrolled_unit_ids": list(unit_ids),
            "allocated_unit_ids": list(unit_ids),
            "dosed_unit_ids": list(unit_ids),
            "examined_unit_ids": list(unit_ids),
            "necropsied_unit_ids": list(unit_ids),
            "exclusions": [],
            "analyzed_unit_ids": list(unit_ids),
            "unknown_analysis_unit_ids": [],
            "provenance": measured_provenance(f"arm-{arm_id}"),
            "description": f"{TEST_ONLY} invented arm {arm_id}.",
        })
    design_reporting = {
        "sample_size_rationale_status": "declared_complete",
        "sample_size_rationale": f"{TEST_ONLY} two independent units per arm is a completeness floor, never power.",
        "allocation_reporting_status": "declared_complete",
        "allocation_reporting": f"{TEST_ONLY} exact enrolled/allocated/dosed/examined/necropsied/analyzed sets declared.",
        "blinding_reporting_status": "declared_complete",
        "blinding_reporting": f"{TEST_ONLY} informed independent peer pathology review declared; blinded=false.",
        "independent_unit_floor_rationale": f"{TEST_ONLY} completeness floor only; no power calculation or model.",
        "provenance": measured_provenance("design-reporting"),
    }
    variant_scope = {
        "human_variant_aware": False,
        "reference_build": "TEST-build-1",
        "reference_accession": "TEST-accession-1",
        "coordinate_scope": f"{TEST_ONLY} declared coordinate scope",
        "nomination_database_version": "TEST-db-version-1",
        "nominated_loci": ["TEST-locus-offtarget-1", "TEST-locus-offtarget-2"],
        "confirmation_scope": "targeted_nominated_loci_only",
        "rationale": f"{TEST_ONLY} declared reference/nomination scope.",
    }
    pathology_scope = {
        "taxonomy_system": "INHAND",
        "taxonomy_version": "TEST-INHAND-version-1",
        "organ_tissue_ids": [organ_id],
        "organ_tissue_exclusions": {},
        "coverage_rationale": f"{TEST_ONLY} one declared organ/tissue scope; no universal organ panel.",
    }
    required_d2 = set(_required_roles(D2)) - {"damage_marker_supporting_only"}
    d2_classes = {}
    for class_name in empirical.D2_STRUCTURAL_CLASSES:
        required = class_name in required_d2
        if required:
            trigger = "vector" if class_name == "vector_integration_host_deletion_vector_rearrangement" else "mechanism"
            rationale = f"{TEST_ONLY} {trigger}-triggered structural class declared required."
        else:
            trigger = "not_applicable"
            rationale = f"{TEST_ONLY} prospective N/A rationale for this dataset scope; not a universal panel."
        d2_classes[class_name] = {"required": required, "trigger": trigger, "rationale": rationale}
    research_scope = {
        "description": f"{TEST_ONLY} complete animal in-vivo scope for tests.",
        "rationale": f"{TEST_ONLY} all six core domains are applicable; declarations are invented, not authenticated.",
        "domain_applicability": {
            code: {
                "applicable": True,
                "rationale": f"{TEST_ONLY} core domain {code} applicable to this animal scope.",
                "arm_ids": sorted(arm_ids),
                "stratum_ids": [stratum_id],
            }
            for code in sorted(empirical.DOMAIN_CODES)
        },
        "control_scope": {
            "vehicle": {
                "required": True,
                "rationale": f"{TEST_ONLY} vehicle control is required by the declared component/control scope.",
            },
        },
        "d2_structural_classes": d2_classes,
        "variant_nomination_scope": variant_scope,
        "pathology_scope": pathology_scope,
    }
    vector_state = "persistent" if exposures_persistent else "cleared"
    persistent_index_ids = list(index_units) if vector_state == "persistent" else []
    edit_persistent_ids = list(index_units) if edit_persistence_state == "persistent" else []
    clone_lesion_persistent = clone_persistence_state == "persistent" or lesion_persistence_state == "persistent"
    lesion_persistent_ids = list(index_units) if clone_lesion_persistent else []
    late_risk_sets = []
    for arm in arms:
        unit_ids = sorted(arm["allocated_unit_ids"])
        late_risk_sets.append({
            "arm_id": arm["arm_id"],
            "allocated_unit_ids": list(unit_ids),
            "at_risk_through_final_unit_ids": list(unit_ids),
            "death_before_late_unit_ids": [],
            "death_during_late_unit_ids": [],
            "lost_to_followup_unit_ids": [],
            "withdrawn_unit_ids": [],
            "competing_event_unit_ids": [],
            "unknown_late_status_unit_ids": [],
            "per_organ_covered_unit_ids": {organ_id: list(unit_ids)},
        })
    cessation_design = {
        "cessation_event_id": "TEST-CESSATION-1",
        "administration_cessation_status": "closed",
        "administration_cessation_time": Decimal(3),
        "activity_clearance": {
            "editor_state": "ceased",
            "editor_clearance_time": Decimal(3),
            "vector_state": "ceased",
            "vector_clearance_time": Decimal(3),
            "method": f"{TEST_ONLY} declared activity clearance method",
            "rationale": f"{TEST_ONLY} editor and vector activity clearance declared separate from cessation.",
        },
        "vector_persistence": {
            "state": vector_state,
            "measured": True,
            "persistent_unit_ids": persistent_index_ids,
            "method": f"{TEST_ONLY} declared vector persistence method",
            "rationale": f"{TEST_ONLY} persistent vector is not cessation.",
        },
        "edit_persistence": {
            "state": edit_persistence_state,
            "measured": True,
            "persistent_unit_ids": edit_persistent_ids,
            "method": f"{TEST_ONLY} declared edit persistence method",
            "rationale": f"{TEST_ONLY} permanent edit is not clone/lesion persistence.",
        },
        "lesion_clone_persistence": {
            "clone_state": clone_persistence_state,
            "lesion_state": lesion_persistence_state,
            "measured": True,
            "persistent_unit_ids": lesion_persistent_ids,
            "method": f"{TEST_ONLY} declared lesion/clone persistence method",
            "rationale": f"{TEST_ONLY} clone/lesion persistence remains separate from edit persistence.",
        },
        "late_surveillance": {
            "risk_based_late_horizon": Decimal(8),
            "late_horizon_rationale": f"{TEST_ONLY} risk-based late horizon declared; not a universal duration.",
            "late_period_start_time": Decimal(3),
            "final_ascertainment_time": Decimal(8),
            "post_cessation_ascertainment_times": [Decimal(4), Decimal(8)],
            "continuous_registry_or_vital_coverage": False,
            "continuous_coverage_start": None,
            "continuous_coverage_end": None,
            "continuous_coverage_source": None,
            "late_risk_sets": late_risk_sets,
        },
        "provenance": measured_provenance("cessation-design"),
        "description": f"{TEST_ONLY} cessation and late-surveillance design.",
    }
    role_specs = [(domain, role) for domain in EMPIRICAL_DOMAINS for role in _required_roles(domain)]
    role_assay_id = {}
    assays = []
    for index, (domain, role) in enumerate(role_specs, 1):
        assay_id = f"TEST-A-{index:03d}"
        role_assay_id[(domain, role)] = assay_id
        assays.append(_assay_for(domain, role, assay_id, unit_kind, research_scope))
    assays_by_id = {item["assay_id"]: item for item in assays}
    requirements = []
    requirement_counter = 0
    for arm in arms:
        for domain, role in role_specs:
            requirement_counter += 1
            requirement_id = f"TEST-R-{requirement_counter:03d}"
            assay_id = role_assay_id[(domain, role)]
            requirements.append({
                "requirement_id": requirement_id,
                "domain": domain,
                "role": role,
                "arm_id": arm["arm_id"],
                "stratum_id": stratum_id,
                "cohort_id": cohort_id,
                "assay_id": assay_id,
                "native_unit": unit_kind,
                "schedule": _schedule_for(domain, role),
                "provenance": measured_provenance(f"requirement-{requirement_id}"),
                "description": f"{TEST_ONLY} prespecified requirement {role} in {arm['arm_id']}.",
            })
    units_by_id = {item["unit_id"]: item for item in units}
    arms_by_id = {item["arm_id"]: item for item in arms}
    qc_records = []
    qc_counter = 0
    for requirement in requirements:
        assay = assays_by_id[requirement["assay_id"]]
        for component in sorted(empirical.QC_PROFILE_COMPONENTS[assay["qc_profile"]]):
            qc_counter += 1
            qc_records.append({
                "qc_id": f"TEST-QC-{qc_counter:04d}",
                "requirement_id": requirement["requirement_id"],
                "assay_id": requirement["assay_id"],
                "arm_id": requirement["arm_id"],
                "stratum_id": requirement["stratum_id"],
                "cohort_id": requirement["cohort_id"],
                "component": component,
                "status": "passed",
                "provenance": measured_provenance(f"qc-{component}"),
                "direct_empirical": True,
                "direct_measurement": True,
                "description": f"{TEST_ONLY} invented QC component {component} passed.",
            })
    observations = []
    observation_counter = 0

    def add_observation(
        requirement: dict[str, object], unit_id: str, entry: dict[str, object], overrides: dict[str, object],
    ) -> None:
        nonlocal observation_counter
        observation_counter += 1
        assay = assays_by_id[requirement["assay_id"]]
        unit = units_by_id[unit_id]
        base = _observation_base(
            requirement, assay, unit, entry, f"TEST-O-{observation_counter:05d}", unit_kind, time_origin_id,
        )
        base.update(overrides)
        observations.append(base)

    def fill_d1(requirement, arm, unit_id, entry) -> dict[str, object]:
        role = requirement["role"]
        kind = empirical.D1_MEASUREMENT_KIND_BY_ROLE[role]
        is_index = arm["exposure_group"] == "index_exposure"
        values: dict[str, object] = {"measurement_kind": kind}
        if role in empirical.D1_BASELINE_ROLES:
            values["baseline_time_before_exposure"] = True
            values["disease_temporality"] = "baseline_prevalent"
            if role == "baseline_pre_existing_lesions":
                values.update(
                    detection_status="positive",
                    baseline_prevalence_status="present",
                    native_text=f"{TEST_ONLY} baseline prevalent pre-existing lesion measured.",
                )
            else:
                values.update(
                    detection_status="negative",
                    baseline_prevalence_status="absent",
                    native_text=f"{TEST_ONLY} no baseline {role} detected.",
                )
            return values
        values["baseline_prevalence_status"] = "not_applicable"
        values["disease_temporality"] = "not_applicable"
        if role == "downstream_clone_lesion_persistence":
            values["persistence_evidence_basis"] = "direct_clone_persistence"
            if is_index and clone_lesion_persistent:
                values.update(detection_status="positive", persistence_state="persistent",
                              native_text=f"{TEST_ONLY} downstream clone/lesion persistence measured.")
            else:
                values.update(detection_status="negative", persistence_state="absent",
                              native_text=f"{TEST_ONLY} no downstream clone/lesion persistence detected.")
        elif role == "edit_persistence":
            values["persistence_evidence_basis"] = "direct_edit"
            if is_index and edit_persistence_state == "persistent":
                values.update(detection_status="positive", persistence_state="persistent",
                              native_text=f"{TEST_ONLY} persistent edit measured.")
            else:
                values.update(detection_status="negative", persistence_state="absent",
                              native_text=f"{TEST_ONLY} edit persistence absent/cleared.")
        elif role == "integration_presence":
            values["persistence_evidence_basis"] = "direct_integration"
            values.update(detection_status="negative", persistence_state="absent",
                          native_text=f"{TEST_ONLY} no vector integration detected.")
        else:
            values["persistence_evidence_basis"] = empirical.D1_EVIDENCE_BASIS_BY_ROLE[role]
            if is_index:
                values.update(detection_status="positive", persistence_state="present",
                              native_text=f"{TEST_ONLY} measured index exposure {role} present.")
            else:
                values.update(detection_status="negative", persistence_state="absent",
                              native_text=f"{TEST_ONLY} control absent for {role}.")
        return values

    def fill_d2(requirement, arm, unit_id, entry) -> dict[str, object]:
        role = requirement["role"]
        assay = assays_by_id[requirement["assay_id"]]
        time = entry["time"]
        if role == "damage_marker_supporting_only":
            if time == 0:
                return {
                    "structural_event_class": "not_applicable",
                    "structural_measurement_basis": "damage_marker",
                    "breakpoint_resolved": False,
                    "detection_status": "observed_zero",
                    "native_value": Decimal(0),
                    "native_text": f"{TEST_ONLY} supporting damage marker zero at baseline; not a fixed lesion.",
                }
            return {
                "structural_event_class": "not_applicable",
                "structural_measurement_basis": "damage_marker",
                "breakpoint_resolved": False,
                "detection_status": "positive",
                "native_value": Decimal("2.5"),
                "native_text": f"{TEST_ONLY} supporting damage marker positive; not a fixed lesion.",
            }
        is_vector = role == "vector_integration_host_deletion_vector_rearrangement"
        values = {
            "structural_event_class": role,
            "structural_measurement_basis": "fixed_structural_lesion",
            "event_id": f"TEST-EVT-D2-{role}-{unit_id}",
            "sequence_size_bp": None if is_vector else 1000,
            "breakpoint_resolved": True if is_vector else False,
            "genome_build": assay["genome_build"],
            "reference_accession": assay["reference_accession"],
            "coordinate_scope": assay["coordinate_scope"],
            "native_text": f"{TEST_ONLY} fixed structural class {role} measured.",
        }
        if time == 0:
            values.update(detection_status="observed_zero", native_value=Decimal(0))
        else:
            values.update(detection_status="positive", native_value=Decimal("100.5"))
        return values

    def fill_d3(requirement, arm, unit_id, entry) -> dict[str, object]:
        role = requirement["role"]
        assay = assays_by_id[requirement["assay_id"]]
        values: dict[str, object] = {
            "genome_build": assay["genome_build"],
            "reference_accession": assay["reference_accession"],
            "coordinate_scope": assay["coordinate_scope"],
            "bulk_limitation": f"{TEST_ONLY} bulk sequencing limitation declared.",
        }
        if role == "baseline_germline_exclusion":
            return {
                "lesion_class": "not_applicable",
                "lesion_origin": "not_applicable",
                "measurement_basis": "direct_sequence_mutation",
                "germline_excluded": True,
                "baseline_origin_status": "not_applicable",
                "detection_status": "assessed",
                "native_text": f"{TEST_ONLY} baseline/germline exclusion performed.",
            }
        if role == "variant_nomination_scope":
            return {
                "lesion_class": "not_applicable",
                "nomination_level": "in_silico",
                "confirmation_status": "nominated_only",
                "confirmed_loci": [],
                "detection_status": "assessed",
                "native_text": f"{TEST_ONLY} in-silico variant nomination scope declared; not confirmation.",
            }
        if role == "direct_relevant_cell_confirmation":
            return {
                "lesion_class": "not_applicable",
                "nomination_level": "direct_relevant_cell",
                "confirmation_status": "direct_relevant_cell_confirmed",
                "confirmed_loci": ["TEST-locus-offtarget-1"],
                "detection_status": "assessed",
                "native_text": f"{TEST_ONLY} direct relevant-cell confirmation of nominated locus.",
            }
        lesion_class = empirical.D3_LESION_ROLE_TO_CLASS[role]
        values.update(
            lesion_class=lesion_class,
            sequence_size_bp=2,
            breakpoint_resolved=False,
            event_id=f"TEST-EVT-D3-{role}-{unit_id}",
        )
        if role == "pre_existing_germline_or_somatic":
            values.update(
                lesion_origin="somatic",
                measurement_basis="direct_sequence_mutation",
                germline_excluded=True,
                baseline_origin_status="pre_existing",
                detection_status="positive",
                native_value=Decimal("0.05"),
                native_text=f"{TEST_ONLY} pre-existing lesion measured at baseline; prevalent, not incident.",
            )
            return values
        if role == "technical_artifact":
            values.update(
                lesion_origin="technical",
                measurement_basis="direct_sequence_mutation",
                germline_excluded=True,
                baseline_origin_status="incident",
                detection_status="observed_zero",
                native_value=Decimal(0),
                native_text=f"{TEST_ONLY} zero technical artifacts observed.",
            )
            return values
        if role == "unknown_origin":
            values.update(
                lesion_origin="unknown",
                measurement_basis="direct_sequence_mutation",
                germline_excluded=False,
                baseline_origin_status="unknown",
                detection_status="negative",
                native_value=None,
                native_text=f"{TEST_ONLY} no unknown-origin sequence lesion detected.",
            )
            return values
        basis = "direct_sequence_edit" if role in {"intended_on_target_edit", "on_target_bystander_edit"} else "direct_sequence_mutation"
        positive_values = {
            "intended_on_target_edit": Decimal("0.8"),
            "on_target_bystander_edit": Decimal("0.1"),
            "unintended_on_target_indel": Decimal("0.05"),
            "off_target_snv_indel": Decimal("0.02"),
            "spontaneous_or_de_novo_mutation": Decimal("0.01"),
        }
        values.update(
            lesion_origin="somatic",
            measurement_basis=basis,
            germline_excluded=True,
            baseline_origin_status="incident",
            detection_status="positive",
            native_value=positive_values[role],
            native_text=f"{TEST_ONLY} incident somatic sequence change {lesion_class} measured.",
        )
        return values

    def fill_d4(requirement, arm, unit_id, entry) -> dict[str, object]:
        role = requirement["role"]
        base = {
            "clone_identity_basis": "direct",
            "clone_edited_state": "mixed",
            "tissue_region_id": "TEST-region-1",
        }
        if role == "clone_identity_and_edited_state":
            return {
                **base,
                "clone_id": f"TEST-clone-identity-{unit_id}",
                "clone_edited_state": "edited",
                "detection_status": "positive",
                "native_text": f"{TEST_ONLY} edited clone identity measured directly.",
            }
        if role == "variant_allele_fraction":
            return {
                **base,
                "clone_id": f"TEST-clone-vaf-{unit_id}",
                "vaf": Decimal("0.2"),
                "detection_status": "positive",
                "native_value": Decimal("0.2"),
                "native_text": f"{TEST_ONLY} measured VAF; VAF is not CCF or clone identity.",
            }
        if role == "cancer_cell_fraction_and_purity":
            return {
                **base,
                "clone_id": f"TEST-clone-ccf-{unit_id}",
                "vaf": Decimal("0.15"),
                "ccf": Decimal("0.3"),
                "purity": Decimal("0.8"),
                "allele_specific_cn_ploidy": f"{TEST_ONLY} allele-specific CN=2 ploidy=2 declared",
                "mutant_allele_multiplicity": 1,
                "detection_status": "positive",
                "native_value": Decimal("0.3"),
                "native_text": f"{TEST_ONLY} CCF with purity, allele-specific CN/ploidy, and multiplicity.",
            }
        if role == "driver_and_selection_scope":
            return {
                **base,
                "clone_id": f"TEST-clone-driver-{unit_id}",
                "clone_edited_state": "edited",
                "clone_role": "driver",
                "selection_scope": "TP53",
                "selection_evidence": f"{TEST_ONLY} TP53/oncogene selection evidence declared.",
                "detection_status": "positive",
                "native_text": f"{TEST_ONLY} TP53-scoped driver clone evidence measured.",
            }
        if role == "longitudinal_clone_expansion":
            vaf = Decimal("0.05") if entry["time"] == Decimal(2) else Decimal("0.15")
            return {
                **base,
                "clone_id": f"TEST-clone-expansion-{unit_id}",
                "vaf": vaf,
                "detection_status": "positive",
                "native_value": vaf,
                "native_text": f"{TEST_ONLY} same clone measured positive at comparable expansion timepoint.",
            }
        if role == "tissue_region_clone_distribution":
            return {
                **base,
                "clone_id": f"TEST-clone-dist-{unit_id}",
                "vaf": Decimal("0.4"),
                "detection_status": "positive",
                "native_value": Decimal("0.4"),
                "native_text": f"{TEST_ONLY} per-region clone distribution measured.",
            }
        if role == "edited_unmodified_population_separation":
            return {
                **base,
                "clone_id": f"TEST-clone-pop-{unit_id}",
                "vaf": Decimal("0.5"),
                "edited_population_fraction": Decimal("0.7"),
                "unmodified_population_fraction": Decimal("0.3"),
                "detection_status": "positive",
                "native_value": Decimal("0.5"),
                "native_text": f"{TEST_ONLY} edited and unmodified populations measured separately.",
            }
        raise AssertionError(role)

    def fill_d5(requirement, arm, unit_id, entry) -> dict[str, object]:
        role = requirement["role"]
        is_index = arm["exposure_group"] == "index_exposure"
        source = "biopsy" if role == "baseline_prevalent_neoplasia" else "scheduled_necropsy"
        common_organ = {"organ_tissue_id": organ_id, "ascertainment_source": source}
        if role == "pathology_taxonomy_and_review":
            return {
                **common_organ,
                "detection_status": "assessed",
                "pathology_confirmation_status": "not_applicable",
                "lesion_behaviour": "not_applicable",
                "lesion_relation": "not_applicable",
                "organism_incidence_status": "not_applicable",
                "disease_temporality": "not_applicable",
                "baseline_prevalence_status": "not_applicable",
                "native_text": f"{TEST_ONLY} qualified peer pathology review and INHAND taxonomy declared.",
            }
        if role == "baseline_prevalent_neoplasia":
            return {
                **common_organ,
                "disease_temporality": "baseline_prevalent",
                "baseline_prevalence_status": "absent",
                "pathology_confirmation_status": "confirmed_negative",
                "lesion_behaviour": "not_applicable",
                "lesion_relation": "not_applicable",
                "organism_incidence_status": "not_applicable",
                "detection_status": "negative",
                "native_text": f"{TEST_ONLY} no baseline prevalent neoplasm detected.",
            }
        if role == "terminal_disposition_ascertainment":
            unit = units_by_id[unit_id]
            return {
                **common_organ,
                "detection_status": "assessed",
                "terminal_disposition_confirmed": True,
                "terminal_disposition_observed": unit["terminal_disposition"],
                "native_text": f"{TEST_ONLY} terminal disposition ascertained without animal procedure fabrication.",
            }
        common_positive_or_negative = {
            **common_organ,
            "disease_temporality": "incident",
            "baseline_prevalence_status": "absent",
            "detection_status": "positive" if is_index else "negative",
            "pathology_confirmation_status": "confirmed_positive" if is_index else "confirmed_negative",
            "organism_incidence_status": "positive" if is_index else "negative",
            "lesion_behaviour": "malignant" if is_index else "not_applicable",
            "lesion_relation": "primary" if is_index else "not_applicable",
            "native_text": (
                f"{TEST_ONLY} pathology-confirmed malignant primary neoplasm."
                if is_index else f"{TEST_ONLY} no pathology-confirmed neoplasm detected."
            ),
        }
        if role == "organ_examined_incidence":
            common_positive_or_negative["organ_examined"] = True
        elif role == "multiplicity_latency":
            common_positive_or_negative["lesion_multiplicity"] = 1 if is_index else 0
            common_positive_or_negative["latency_time"] = Decimal(5) if is_index else None
        elif role == "metastasis_and_cause":
            common_positive_or_negative["metastasis_present"] = False
            common_positive_or_negative["cause_attribution"] = (
                f"{TEST_ONLY} declared primary neoplasm cause." if is_index else f"{TEST_ONLY} no neoplasm observed."
            )
        return common_positive_or_negative

    def fill_d6(requirement, arm, unit_id, entry) -> dict[str, object]:
        role = requirement["role"]
        is_control = arm["exposure_group"] == "control"

        def expected_persistence(design_state: str, persistent_ids: list[str]) -> str:
            if is_control:
                return "absent" if design_state in {"persistent", "absent", "cleared", "resolved"} else design_state
            if design_state == "persistent":
                return "persistent" if unit_id in persistent_ids else "absent"
            return design_state

        if role == "administration_cessation":
            return {
                "detection_status": "assessed",
                "cessation_status_observed": "closed",
                "native_text": f"{TEST_ONLY} administration cessation observed closed.",
            }
        if role == "editor_and_vector_activity_clearance":
            return {
                "detection_status": "assessed",
                "editor_activity_state": (
                    "not_applicable" if is_control
                    else cessation_design["activity_clearance"]["editor_state"]
                ),
                "vector_activity_state": (
                    "not_applicable" if is_control
                    else cessation_design["activity_clearance"]["vector_state"]
                ),
                "native_text": f"{TEST_ONLY} editor/vector activity clearance observed separately from cessation.",
            }
        if role == "vector_genome_persistence":
            persistence = cessation_design["vector_persistence"]
            return {
                "detection_status": "assessed",
                "persistence_state": expected_persistence(
                    persistence["state"], persistence["persistent_unit_ids"]
                ),
                "native_text": f"{TEST_ONLY} vector genome persistence state measured separately.",
            }
        if role == "edit_persistence":
            persistence = cessation_design["edit_persistence"]
            return {
                "detection_status": "assessed",
                "persistence_state": expected_persistence(
                    persistence["state"], persistence["persistent_unit_ids"]
                ),
                "persistence_evidence_basis": "direct_edit",
                "native_text": f"{TEST_ONLY} edit persistence measured directly; permanent edit is not clone persistence.",
            }
        if role == "lesion_clone_persistence":
            persistence = cessation_design["lesion_clone_persistence"]
            expected_clone_state = expected_persistence(
                persistence["clone_state"], persistence["persistent_unit_ids"]
            )
            expected_lesion_state = expected_persistence(
                persistence["lesion_state"], persistence["persistent_unit_ids"]
            )
            if expected_clone_state == "persistent" and expected_lesion_state == "persistent":
                basis = "direct_clone_lesion_persistence"
            elif expected_clone_state == "persistent":
                basis = "direct_clone_persistence"
            elif expected_lesion_state == "persistent":
                basis = "direct_lesion_persistence"
            else:
                basis = "direct_clone_lesion_persistence"
            return {
                "detection_status": "assessed",
                "clone_persistence_state": expected_clone_state,
                "lesion_persistence_state": expected_lesion_state,
                "persistence_evidence_basis": basis,
                "native_text": f"{TEST_ONLY} lesion/clone persistence measured separately from edit persistence.",
            }
        if role == "late_surveillance_ascertainment":
            if arm["exposure_group"] == "index_exposure" and entry["time"] == Decimal(8):
                return {
                    "detection_status": "positive",
                    "late_event_type": "new_primary",
                    "index_linkage_status": "not_applicable",
                    "late_unit_risk_status": "at_risk",
                    "native_text": f"{TEST_ONLY} pathology-confirmed late new primary neoplasm at final ascertainment.",
                }
            return {
                "detection_status": "negative",
                "late_event_type": "none",
                "index_linkage_status": "not_applicable",
                "late_unit_risk_status": "at_risk",
                "native_text": f"{TEST_ONLY} no late neoplasm event at scheduled ascertainment.",
            }
        raise AssertionError(role)

    for requirement in requirements:
        arm = arms_by_id[requirement["arm_id"]]
        for unit_id in arm["analyzed_unit_ids"]:
            for entry in requirement["schedule"]:
                domain = requirement["domain"]
                if domain == D1:
                    overrides = fill_d1(requirement, arm, unit_id, entry)
                elif domain == D2:
                    overrides = fill_d2(requirement, arm, unit_id, entry)
                elif domain == D3:
                    overrides = fill_d3(requirement, arm, unit_id, entry)
                elif domain == D4:
                    overrides = fill_d4(requirement, arm, unit_id, entry)
                elif domain == D5:
                    overrides = fill_d5(requirement, arm, unit_id, entry)
                else:
                    overrides = fill_d6(requirement, arm, unit_id, entry)
                add_observation(requirement, unit_id, entry, overrides)
    ledger = {}
    for domain in EMPIRICAL_DOMAINS:
        key = DOMAIN_LEDGER_KEYS[domain]
        ledger[key] = {
            "status": "sufficient_for_research_evidence",
            "provenance": measured_provenance(f"ledger-{domain}"),
            "requirements_prespecified": True,
            "arm_ids": sorted(arm_ids),
            "stratum_ids": [stratum_id],
            "required_requirement_ids": sorted(
                item["requirement_id"] for item in requirements if item["domain"] == domain
            ),
            "limitations": f"{TEST_ONLY} declared ledger limitation for {domain}; no biological claim.",
        }
    inventory_records = [{
        "inventory_id": "TEST-INV-1",
        "context": "ex_vivo",
        "description": f"{TEST_ONLY} ex-vivo inventory record; inventoried only and never satisfies native recipient outcome gates.",
        "provenance": measured_provenance("inventory-ex-vivo"),
    }]
    return {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": "SYNTHETIC-TEST-ONLY-animal-complete",
        "scope_id": "SYNTHETIC-TEST-ONLY-animal-scope",
        "model_class": "animal",
        "design_class": "animal_in_vivo",
        "species_id": species_id,
        "taxonomic_class": f"{TEST_ONLY} taxonomic class",
        "model_id": model_id,
        "branch_id": branch_id,
        "tissue_or_organ_id": tissue_or_organ_id,
        "population_id": population_id,
        "population_description": f"{TEST_ONLY} invented animal population; not biological data.",
        "unit_kind": unit_kind,
        "time_origin_id": time_origin_id,
        "time_unit": f"{TEST_ONLY} time unit",
        "maximum_followup": Decimal(8),
        "index_exposure": index_exposure,
        "research_scope": research_scope,
        "design_reporting": design_reporting,
        "observational_design": None,
        "cessation_design": cessation_design,
        "provenance": measured_provenance("dataset"),
        "strata": strata,
        "arms": arms,
        "assignment_components": assignment_components,
        "units": units,
        "requirements": requirements,
        "assays": assays,
        "qc_records": qc_records,
        "observations": observations,
        "inventory_records": inventory_records,
        "evidence_ledger": ledger,
        "limitations": f"{TEST_ONLY} invented complete animal fixture; no biological, causal, risk, safety, efficacy, readiness, or clinical claim.",
    }


def _measured_human_document(design_class: str) -> dict[str, object]:
    if design_class not in {"human_observational", "human_interventional"}:
        raise ValueError("TEST fixture requires human_observational or human_interventional design")
    document = copy.deepcopy(measured_animal_document())
    observational = design_class == "human_observational"
    species_id = "TEST-human-species-1"
    model_id = "TEST-human-model-1"
    document["dataset_id"] = f"SYNTHETIC-TEST-ONLY-{design_class.replace('_', '-')}-complete"
    document["scope_id"] = f"SYNTHETIC-TEST-ONLY-{design_class.replace('_', '-')}-scope"
    document["model_class"] = "human"
    document["design_class"] = design_class
    document["species_id"] = species_id
    document["taxonomic_class"] = f"{TEST_ONLY} human taxonomic class"
    document["model_id"] = model_id
    document["population_id"] = f"{TEST_ONLY} human population"
    document["population_description"] = f"{TEST_ONLY} invented human population; not biological or clinical data."
    document["unit_kind"] = "participant"
    document["strata"][0].update(
        species_id=species_id,
        model_id=model_id,
        sex=f"{TEST_ONLY} human sex",
        age_or_stage=f"{TEST_ONLY} human age/stage",
        comorbidity=f"{TEST_ONLY} human comorbidity",
        setting=f"{TEST_ONLY} human {'observational' if observational else 'interventional'} setting",
        description=f"{TEST_ONLY} one declared native human stratum.",
    )
    for component in document["assignment_components"]:
        component["component_kind"] = "site"
        component["clusters_units"] = True
        component["description"] = f"{TEST_ONLY} unique human site/cluster component for {component['component_id']}."
    for unit in document["units"]:
        unit["necropsied"] = None
        unit["description"] = f"{TEST_ONLY} invented human participant {unit['unit_id']}."
    for arm in document["arms"]:
        is_index = arm["exposure_group"] == "index_exposure"
        arm["necropsied_unit_ids"] = []
        if observational:
            arm["allocation_basis"] = "observed_exposure"
            arm["randomization_declared"] = False
            arm["allocation_blinding_declared"] = False
            if not is_index:
                arm["control_kind"] = "unexposed_reference"
                arm["dosed_unit_ids"] = []
            arm["rationale"] = (
                f"{TEST_ONLY} declared human observational {'index exposure' if is_index else 'unexposed reference'} arm."
            )
        else:
            arm["allocation_basis"] = "researcher_assigned"
            arm["randomization_declared"] = True
            arm["allocation_blinding_declared"] = True
            if not is_index:
                arm["control_kind"] = "vehicle"
            arm["rationale"] = (
                f"{TEST_ONLY} declared human interventional {'index exposure' if is_index else 'vehicle comparator'} arm."
            )
    document["research_scope"]["description"] = f"{TEST_ONLY} complete {design_class} human scope for tests."
    document["research_scope"]["control_scope"] = (
        {
            "unexposed_reference": {
                "required": True,
                "rationale": f"{TEST_ONLY} human observational unexposed reference is required by the declared control scope.",
            },
        }
        if observational
        else {
            "vehicle": {
                "required": True,
                "rationale": f"{TEST_ONLY} human interventional vehicle comparator is required by the declared control scope.",
            },
        }
    )
    document["research_scope"]["variant_nomination_scope"].update(
        human_variant_aware=True,
        nomination_database_version="TEST-human-db-version-1",
        rationale=f"{TEST_ONLY} human variant-aware nomination scope declared with exact build/accession.",
    )
    document["research_scope"]["pathology_scope"].update(
        taxonomy_system="WHO_ICD-O",
        taxonomy_version="TEST-WHO-ICDO-version-1",
        coverage_rationale=f"{TEST_ONLY} one declared human organ/tissue scope; no universal organ panel.",
    )
    document["observational_design"] = (
        {
            "design_type": "incident_new_user_cohort",
            "new_user_or_incident": True,
            "exposure_user_status": "new_user",
            "time_zero_aligned": True,
            "followup_aligned": True,
            "comparator_definition": f"{TEST_ONLY} declared unexposed reference comparator definition.",
            "index_definition": f"{TEST_ONLY} declared index exposure definition.",
            "calendar_time_handling": f"{TEST_ONLY} declared calendar-time stratification.",
            "confounding_control_assessed": True,
            "confounding_method": f"{TEST_ONLY} declared measured confounding-control method.",
            "immortal_time_bias_handled": True,
            "immortal_time_method": f"{TEST_ONLY} declared time-zero/landmark immortal-time method.",
            "design_rationale": f"{TEST_ONLY} incident new-user human observational design rationale.",
            "provenance": measured_provenance("observational-design"),
            "description": f"{TEST_ONLY} invented human observational design; not a real study.",
        }
        if observational
        else None
    )
    for assay in document["assays"]:
        if assay["endpoint_kind"] in empirical.D5_ENDPOINT_KINDS:
            assay["taxonomy_system"] = "WHO_ICD-O"
            assay["taxonomy_version"] = "TEST-WHO-ICDO-version-1"
    requirement_roles = {item["requirement_id"]: item["role"] for item in document["requirements"]}
    for observation in document["observations"]:
        if observation["domain"] != D5:
            continue
        role = requirement_roles[observation["requirement_id"]]
        if observational:
            observation["ascertainment_source"] = "registry"
        elif role == "terminal_disposition_ascertainment":
            observation["ascertainment_source"] = "clinical"
        else:
            observation["ascertainment_source"] = "biopsy"
    return document


def measured_human_observational_document() -> dict[str, object]:
    """Build one complete synthetic TEST-ONLY human observational dataset."""
    return _measured_human_document("human_observational")


def measured_human_interventional_document() -> dict[str, object]:
    """Build one complete synthetic TEST-ONLY human interventional dataset."""
    return _measured_human_document("human_interventional")


def delete_requirement(document: dict[str, object], requirement_id: str) -> None:
    requirement = next(item for item in document["requirements"] if item["requirement_id"] == requirement_id)
    document["requirements"].remove(requirement)
    document["qc_records"] = [item for item in document["qc_records"] if item["requirement_id"] != requirement_id]
    document["observations"] = [item for item in document["observations"] if item["requirement_id"] != requirement_id]
    key = DOMAIN_LEDGER_KEYS[requirement["domain"]]
    ledger = document["evidence_ledger"][key]
    ledger["required_requirement_ids"] = [
        item for item in ledger["required_requirement_ids"] if item != requirement_id
    ]


def substitute_requirement_role(document: dict[str, object], requirement_id: str, new_role: str) -> None:
    requirement = next(item for item in document["requirements"] if item["requirement_id"] == requirement_id)
    requirement["role"] = new_role
    for observation in document["observations"]:
        if observation["requirement_id"] == requirement_id:
            observation["role"] = new_role


def measured_animal_two_stratum_document() -> dict[str, object]:
    """Extend the complete animal fixture with a second independent stratum."""
    document = measured_animal_document()
    base_stratum = document["strata"][0]
    second_stratum = copy.deepcopy(base_stratum)
    second_stratum.update(
        stratum_id="TEST-S2",
        cohort_id="TEST-C2",
        sex=f"{TEST_ONLY} second-stratum sex",
        description=f"{TEST_ONLY} second independent animal stratum.",
    )
    document["strata"].append(second_stratum)
    unit_map: dict[str, str] = {}
    for unit in list(document["units"]):
        new_unit = copy.deepcopy(unit)
        new_id = f"S2-{unit['unit_id']}"
        unit_map[unit["unit_id"]] = new_id
        new_unit["unit_id"] = new_id
        new_unit["stratum_id"] = "TEST-S2"
        new_unit["cohort_id"] = "TEST-C2"
        original_component_id = unit["assignment_component_ids"][0]
        original_component = next(
            item for item in document["assignment_components"] if item["component_id"] == original_component_id
        )
        new_component = copy.deepcopy(original_component)
        new_component_id = f"S2-{original_component_id}"
        new_component["component_id"] = new_component_id
        new_component["description"] = f"{TEST_ONLY} second-stratum component for {new_id}."
        new_unit["assignment_component_ids"] = [new_component_id]
        document["assignment_components"].append(new_component)
        document["units"].append(new_unit)
    arm_map: dict[str, str] = {}
    for arm in list(document["arms"]):
        new_arm = copy.deepcopy(arm)
        new_arm_id = f"S2-{arm['arm_id']}"
        arm_map[arm["arm_id"]] = new_arm_id
        new_arm["arm_id"] = new_arm_id
        new_arm["stratum_id"] = "TEST-S2"
        new_arm["cohort_id"] = "TEST-C2"
        for field in (
            "enrolled_unit_ids", "allocated_unit_ids", "dosed_unit_ids", "examined_unit_ids",
            "necropsied_unit_ids", "analyzed_unit_ids", "unknown_analysis_unit_ids",
        ):
            new_arm[field] = sorted(unit_map[unit_id] for unit_id in arm[field])
        new_arm["exclusions"] = [
            {**entry, "unit_id": unit_map[entry["unit_id"]]} for entry in arm["exclusions"]
        ]
        document["arms"].append(new_arm)
    requirement_map: dict[str, str] = {}
    for index, requirement in enumerate(list(document["requirements"]), 1):
        new_requirement = copy.deepcopy(requirement)
        new_id = f"S2-R-{index:03d}"
        requirement_map[requirement["requirement_id"]] = new_id
        new_requirement["requirement_id"] = new_id
        new_requirement["arm_id"] = arm_map[requirement["arm_id"]]
        new_requirement["stratum_id"] = "TEST-S2"
        new_requirement["cohort_id"] = "TEST-C2"
        document["requirements"].append(new_requirement)
    for index, qc in enumerate(list(document["qc_records"]), 1):
        new_qc = copy.deepcopy(qc)
        new_qc["qc_id"] = f"S2-QC-{index:05d}"
        new_qc["requirement_id"] = requirement_map[qc["requirement_id"]]
        new_qc["arm_id"] = arm_map[qc["arm_id"]]
        new_qc["stratum_id"] = "TEST-S2"
        new_qc["cohort_id"] = "TEST-C2"
        document["qc_records"].append(new_qc)
    for index, observation in enumerate(list(document["observations"]), 1):
        new_observation = copy.deepcopy(observation)
        new_observation["observation_id"] = f"S2-O-{index:05d}"
        new_observation["requirement_id"] = requirement_map[observation["requirement_id"]]
        new_observation["arm_id"] = arm_map[observation["arm_id"]]
        new_observation["stratum_id"] = "TEST-S2"
        new_observation["cohort_id"] = "TEST-C2"
        new_observation["unit_id"] = unit_map[observation["unit_id"]]
        if new_observation["event_id"] is not None:
            new_observation["event_id"] = f"S2-{new_observation['event_id']}"
        if new_observation["clone_id"] is not None:
            new_observation["clone_id"] = f"S2-{new_observation['clone_id']}"
        document["observations"].append(new_observation)
    for domain in EMPIRICAL_DOMAINS:
        entry = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]
        new_arm_ids = sorted(arm_map[arm_id] for arm_id in entry["arm_ids"])
        entry["arm_ids"] = sorted(set(entry["arm_ids"]) | set(new_arm_ids))
        entry["stratum_ids"] = sorted(set(entry["stratum_ids"]) | {"TEST-S2"})
        new_requirement_ids = sorted(
            requirement_map[requirement_id] for requirement_id in entry["required_requirement_ids"]
        )
        entry["required_requirement_ids"] = sorted(
            set(entry["required_requirement_ids"]) | set(new_requirement_ids)
        )
    for scope in document["research_scope"]["domain_applicability"].values():
        new_arm_ids = sorted(arm_map[arm_id] for arm_id in scope["arm_ids"])
        scope["arm_ids"] = sorted(set(scope["arm_ids"]) | set(new_arm_ids))
        scope["stratum_ids"] = sorted(set(scope["stratum_ids"]) | {"TEST-S2"})
    late = document["cessation_design"]["late_surveillance"]
    for risk_set in list(late["late_risk_sets"]):
        new_risk_set = copy.deepcopy(risk_set)
        new_risk_set["arm_id"] = arm_map[risk_set["arm_id"]]
        for field in (
            "allocated_unit_ids", "at_risk_through_final_unit_ids", "death_before_late_unit_ids",
            "death_during_late_unit_ids", "lost_to_followup_unit_ids", "withdrawn_unit_ids",
            "competing_event_unit_ids", "unknown_late_status_unit_ids",
        ):
            new_risk_set[field] = sorted(unit_map[unit_id] for unit_id in risk_set[field])
        new_risk_set["per_organ_covered_unit_ids"] = {
            organ: sorted(unit_map[unit_id] for unit_id in unit_ids)
            for organ, unit_ids in risk_set["per_organ_covered_unit_ids"].items()
        }
        late["late_risk_sets"].append(new_risk_set)
    for field in ("vector_persistence", "edit_persistence", "lesion_clone_persistence"):
        entry = document["cessation_design"][field]
        if entry["persistent_unit_ids"]:
            mapped = sorted(unit_map[unit_id] for unit_id in entry["persistent_unit_ids"])
            entry["persistent_unit_ids"] = sorted(set(entry["persistent_unit_ids"]) | set(mapped))
    return document


def blocked_codes(report: dict[str, object]) -> set[str]:
    codes: set[str] = set()
    for gate in report["evidence_gates"].values():
        codes.update(gate["blocking_codes"])
    for row in report["observation_assessments"]:
        codes.update(row["blocking_codes"])
    return codes


class GenomicInstabilityAnimalCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()
        cls.report = assess_genomic_instability_oncogenic_empirical_input(cls.animal)

    def test_identity_exports_and_complete_animal_eligibility(self):
        self.assertEqual("baseevidence-genomic-instability-oncogenic-empirical/1", SCHEMA_ID)
        self.assertEqual("baseevidence-genomic-instability-oncogenic-empirical-input/1", INPUT_SCHEMA_ID)
        self.assertEqual("genomic_instability_oncogenic_empirical", SCOPE_KEY)
        self.assertEqual(empirical.ANALYSIS_KIND, ANALYSIS_KIND)
        self.assertEqual("eligible_for_scoped_human_review", MAXIMUM_POSITIVE_CLAIM)
        self.assertEqual([D1, D2, D3, D4, D5, D6], list(EMPIRICAL_DOMAINS))
        self.assertEqual(set(EMPIRICAL_DOMAINS), set(DOMAIN_LEDGER_KEYS))
        self.assertTrue(DOMAIN_LEDGER_KEYS[D1].startswith(f"{SCOPE_KEY}."))
        self.assertIn("independent_unit_floor_not_power", NONCLAIMS)
        self.assertGreaterEqual(len(LIMITATIONS), 5)
        self.assertEqual("SYNTHETIC-TEST-ONLY-animal-complete", self.report["dataset_id"])
        self.assertTrue(self.report["research_only"])
        self.assertEqual("declared_unverified", self.report["scope_provenance"])
        self.assertFalse(self.report["scope_authenticated"])
        self.assertEqual("measured_complete_for_research_evidence", self.report["research_completeness"]["evidence_status"])
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, self.report["research_completeness"]["maximum_positive_claim"])
        self.assertTrue(self.report["research_completeness"]["overall_gate_passed_for_research_evidence"])
        self.assertTrue(self.report["research_completeness"]["treated_index_exposure_measured"])
        self.assertTrue(self.report["research_completeness"]["native_eligible_design"])
        self.assertTrue(self.report["research_completeness"]["all_core_domains_applicable"])
        self.assertEqual(["D1", "D2", "D3", "D4", "D5", "D6"], self.report["research_completeness"]["completed_domain_codes"])
        self.assertEqual([], self.report["research_completeness"]["blocking_domain_codes"])
        self.assertEqual([], self.report["research_completeness"]["blocking_reasons"])
        self.assertEqual(set(), blocked_codes(self.report))
        for domain in EMPIRICAL_DOMAINS:
            gate = self.report["evidence_gates"][domain]
            self.assertEqual("measured_complete_for_research_evidence", gate["evidence_status"], domain)
            self.assertTrue(gate["gate_passed_for_research_evidence"], domain)
            self.assertTrue(gate["applicable"], domain)
            self.assertEqual([], gate["blocking_codes"], domain)
            self.assertEqual([], gate["blocking_reasons"], domain)
        self.assertTrue(all(value is False for value in self.report["claim_flags"].values()))
        self.assertTrue(all(item["claim_supported"] is False for item in self.report["readiness"].values()))
        self.assertFalse(self.report["research_completeness"]["no_survival_or_risk_model"] is False)
        self.assertTrue(self.report["cessation_summary"]["persistent_vector_or_activity_is_not_cessation"])
        self.assertTrue(self.report["cessation_summary"]["permanent_edit_is_not_clone_persistence"])

    def test_domain_summaries_and_independent_unit_accounting(self):
        for domain in EMPIRICAL_DOMAINS:
            summary = self.report["domain_summaries"][domain]
            self.assertGreater(summary["required_role_slot_count"], 0)
            self.assertEqual(summary["required_role_slot_count"], summary["fulfilled_role_slot_count"], domain)
            self.assertEqual(0, summary["gap_count"], domain)
            for row in summary["requirement_rows"]:
                self.assertTrue(row["complete"], row["requirement_id"])
                self.assertGreaterEqual(row["common_completer_n"], 2)
                self.assertGreaterEqual(row["common_completer_independent_component_n"], 2)
                self.assertEqual(2, len(row["expected_analyzed_unit_ids"]))
        self.assertEqual(4, len(self.report["units"]))
        for row in self.report["independence_accounting"]:
            self.assertEqual(2, row["allocated_n"] if "allocated_n" in row else len(row["allocated_unit_ids"]))
            self.assertEqual(2, row["analyzed_independent_component_n"])
            self.assertEqual(len(row["analyzed_unit_ids"]), len(set(row["analyzed_unit_ids"])))
        for row in self.report["allocation_conservation"]:
            self.assertEqual(2, row["allocated_n"])
            self.assertEqual(2, row["analyzed_n"])
            self.assertTrue(row["allocation_partition_conservation"])
            self.assertTrue(row["enrollment_allocation_conservation"])
            self.assertEqual(2, row["terminal_disposition_counts"]["survived_to_horizon"])
        d5_summary = self.report["domain_summaries"][D5]
        self.assertTrue(d5_summary["positive_record_ids"])
        self.assertTrue(d5_summary["negative_record_ids"])
        self.assertTrue(d5_summary["assessed_record_ids"])
        self.assertIn("malignant", d5_summary["lesion_behaviour_counts"])
        d3_summary = self.report["domain_summaries"][D3]
        self.assertTrue(d3_summary["observed_zero_record_ids"])
        self.assertTrue(d3_summary["negative_record_ids"])
        self.assertTrue(d3_summary["positive_record_ids"])
        self.assertGreater(d3_summary["lesion_origin_counts"].get("somatic", 0), 0)
        d4_summary = self.report["domain_summaries"][D4]
        self.assertGreaterEqual(d4_summary["distinct_clone_n"], 2)
        self.assertGreater(d4_summary["clone_record_n"], d4_summary["distinct_clone_n"])
        d2_summary = self.report["domain_summaries"][D2]
        self.assertTrue(d2_summary["observed_zero_record_ids"])
        self.assertTrue(d2_summary["positive_record_ids"])
        d6_summary = self.report["domain_summaries"][D6]
        self.assertEqual(6, d6_summary["late_event_type_counts"].get("none", 0))
        self.assertEqual(2, d6_summary["late_event_type_counts"].get("new_primary", 0))
        self.assertTrue(all(
            len(row["at_risk_through_final_unit_ids"]) == 2
            and not row["unknown_late_status_unit_ids"]
            for row in d6_summary["late_risk_set_mirror"]
        ))
        input_summary = self.report["input_summary"]
        self.assertFalse(input_summary["pairwise_interaction_claims"])
        self.assertTrue(input_summary["nested_artifacts_and_clones_never_inflate_independent_n"])
        self.assertTrue(input_summary["d2_d3_size_convention"].startswith("<=50 bp"))

    def test_positive_outcomes_are_complete_measured_evidence_not_risk_or_safety(self):
        report = self.report
        self.assertIn("confirmed_positive", report["domain_summaries"][D5]["pathology_confirmation_counts"])
        self.assertGreater(report["domain_summaries"][D5]["pathology_confirmation_counts"]["confirmed_positive"], 0)
        self.assertTrue(report["domain_summaries"][D3]["positive_record_ids"])
        self.assertTrue(report["domain_summaries"][D4]["positive_record_ids"])
        self.assertTrue(any(
            item["domain"] == D5 and item["detection_status"] == "positive" and item["empirical_status"] == "measured_eligible"
            for item in report["observation_assessments"]
        ))
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        self.assertTrue(all(value is False for value in report["claim_flags"].values()))
        self.assertTrue(all(item["claim_supported"] is False for item in report["readiness"].values()))
        self.assertEqual(dict(NONCLAIMS), report["nonclaims"])

    def test_encoder_replay_and_private_validator_reject_forged_mirrors(self):
        encoded_first = encode_genomic_instability_oncogenic_empirical(self.report)
        encoded_second = encode_genomic_instability_oncogenic_empirical(self.report)
        self.assertEqual(encoded_first, encoded_second)
        self.assertTrue(encoded_first.endswith(b"\n"))
        decoded = json.loads(encoded_first.decode("utf-8"))
        self.assertEqual(self.report["research_completeness"]["maximum_positive_claim"],
                         decoded["research_completeness"]["maximum_positive_claim"])
        self.assertIs(self.report, empirical._validate_emitted_report(self.report))
        for path, value in (
            (("research_completeness", "maximum_positive_claim"), "SYNTHETIC-TEST-ONLY-forged-claim"),
            (("evidence_gates", D1, "gate_passed_for_research_evidence"), False),
            (("domain_summaries", D5, "gap_count"), 99),
            (("resource_usage", "budget", "required_combinations"), 1),
            (("claim_flags", "genomic_instability_established"), True),
            (("readiness", "clinical_safety_established", "claim_supported"), True),
            (("allocation_conservation", 0, "analyzed_n"), 99),
            (("cessation_summary", "permanent_edit_is_not_clone_persistence"), False),
        ):
            with self.subTest(path=path):
                forged = copy.deepcopy(self.report)
                target = forged
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                with self.assertRaisesRegex(ValueError, "inconsistent"):
                    empirical._validate_emitted_report(forged)
        with self.assertRaises(ValueError):
            encode_genomic_instability_oncogenic_empirical("SYNTHETIC TEST-ONLY not a report")

    def test_modern_demo_is_synthetic_not_assessed_and_byte_deterministic(self):
        source = EXAMPLE_PATH.read_bytes()
        self.assertIn(b"SYNTHETIC TEST-ONLY", source)
        document = empirical.load_genomic_instability_oncogenic_empirical_input(EXAMPLE_PATH)
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("not_assessed", report["research_completeness"]["evidence_status"])
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertEqual("not_assessed", report["evidence_gates"][domain]["evidence_status"])
            self.assertFalse(report["evidence_gates"][domain]["gate_passed_for_research_evidence"])
        self.assertTrue(all(value is False for value in report["claim_flags"].values()))
        first = encode_genomic_instability_oncogenic_empirical(report)
        second = encode_genomic_instability_oncogenic_empirical(assess_genomic_instability_oncogenic_empirical_input(document))
        self.assertEqual(first, second)
        self.assertGreater(len(first), 1000)
        self.assertEqual(hashlib.sha256(first).hexdigest(), hashlib.sha256(second).hexdigest())


class GenomicInstabilityHumanBranchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observational_document = measured_human_observational_document()
        cls.interventional_document = measured_human_interventional_document()
        cls.observational_report = assess_genomic_instability_oncogenic_empirical_input(cls.observational_document)
        cls.interventional_report = assess_genomic_instability_oncogenic_empirical_input(cls.interventional_document)

    def assert_eligible(self, report):
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        self.assertTrue(report["research_completeness"]["overall_gate_passed_for_research_evidence"])
        self.assertEqual(["D1", "D2", "D3", "D4", "D5", "D6"], report["research_completeness"]["completed_domain_codes"])
        for domain in EMPIRICAL_DOMAINS:
            gate = report["evidence_gates"][domain]
            self.assertEqual("measured_complete_for_research_evidence", gate["evidence_status"], domain)
            self.assertTrue(gate["gate_passed_for_research_evidence"], domain)
            self.assertEqual([], gate["blocking_codes"], domain)
        self.assertTrue(all(value is False for value in report["claim_flags"].values()))
        self.assertTrue(all(item["claim_supported"] is False for item in report["readiness"].values()))
        self.assertEqual(set(), blocked_codes(report))

    def test_human_observational_complete_eligible_with_actual_design_fields(self):
        report = self.observational_report
        self.assert_eligible(report)
        design = report["observational_design"]
        self.assertIsNotNone(design)
        self.assertEqual("measured", design["provenance"]["record_kind"])
        self.assertEqual("incident_new_user_cohort", design["design_type"])
        self.assertTrue(design["new_user_or_incident"])
        self.assertEqual("new_user", design["exposure_user_status"])
        self.assertTrue(design["time_zero_aligned"])
        self.assertTrue(design["followup_aligned"])
        self.assertTrue(design["confounding_control_assessed"])
        self.assertTrue(design["immortal_time_bias_handled"])
        for field in ("comparator_definition", "index_definition", "calendar_time_handling", "confounding_method", "immortal_time_method"):
            self.assertTrue(design[field].strip(), field)
        for arm in report["arms"]:
            self.assertEqual("observed_exposure", arm["allocation_basis"])
            self.assertFalse(arm["randomization_declared"])
            if arm["exposure_group"] == "control":
                self.assertEqual("unexposed_reference", arm["control_kind"])
                self.assertEqual([], arm["dosed_unit_ids"])
            self.assertNotIn(arm["control_kind"], {"sham", "positive_hazard"})
        self.assertEqual({"site"}, {item["component_kind"] for item in report["assignment_components"]})
        self.assertTrue(all(unit["necropsied"] is not True for unit in report["units"]))
        self.assertTrue(all(unit["terminal_disposition"] in empirical.HUMAN_TERMINAL_DISPOSITIONS for unit in report["units"]))
        d5_sources = {
            observation["ascertainment_source"]
            for observation in report["observations"] if observation["domain"] == D5
        }
        self.assertEqual({"registry"}, d5_sources)
        self.assertTrue(d5_sources <= empirical.HUMAN_ASCERTAINMENT_SOURCES)
        for assay in report["assays"]:
            if assay["endpoint_kind"] in empirical.D5_ENDPOINT_KINDS:
                self.assertEqual("WHO_ICD-O", assay["taxonomy_system"])
                self.assertEqual("TEST-WHO-ICDO-version-1", assay["taxonomy_version"])
                self.assertIn(assay["review_mode"], {"masked", "informed_independent_multi_level_peer"})
                if assay["review_mode"] == "informed_independent_multi_level_peer":
                    self.assertFalse(assay["blinded"])
                    self.assertTrue(assay["review_protocol_prespecified"])
        late = report["cessation_design"]["late_surveillance"]
        self.assertEqual([Decimal(4), Decimal(8)], late["post_cessation_ascertainment_times"])
        self.assertEqual(Decimal(8), late["final_ascertainment_time"])
        self.assertIn(Decimal(8), late["post_cessation_ascertainment_times"])
        self.assertTrue(report["domain_summaries"][D5]["positive_record_ids"])
        self.assertEqual("TEST-human-db-version-1", report["research_scope"]["variant_nomination_scope"]["nomination_database_version"])

    def test_human_interventional_complete_eligible_with_actual_clinical_pathology(self):
        report = self.interventional_report
        self.assert_eligible(report)
        self.assertIsNone(report["observational_design"])
        for arm in report["arms"]:
            self.assertEqual("researcher_assigned", arm["allocation_basis"])
            self.assertTrue(arm["randomization_declared"])
            if arm["exposure_group"] == "control":
                self.assertEqual("vehicle", arm["control_kind"])
            self.assertNotIn(arm["control_kind"], {"sham", "positive_hazard"})
        self.assertEqual({"site"}, {item["component_kind"] for item in report["assignment_components"]})
        self.assertTrue(all(unit["necropsied"] is not True for unit in report["units"]))
        self.assertTrue(all(unit["terminal_disposition"] in empirical.HUMAN_TERMINAL_DISPOSITIONS for unit in report["units"]))
        d5_observations = [observation for observation in report["observations"] if observation["domain"] == D5]
        d5_sources = {observation["ascertainment_source"] for observation in d5_observations}
        self.assertEqual({"biopsy", "clinical"}, d5_sources)
        self.assertTrue(d5_sources <= empirical.HUMAN_ASCERTAINMENT_SOURCES)
        self.assertNotIn("scheduled_necropsy", d5_sources)
        self.assertNotIn("morbid_necropsy", d5_sources)
        for assay in report["assays"]:
            if assay["endpoint_kind"] in empirical.D5_ENDPOINT_KINDS:
                self.assertEqual("WHO_ICD-O", assay["taxonomy_system"])
                self.assertEqual("TEST-WHO-ICDO-version-1", assay["taxonomy_version"])
        late = report["cessation_design"]["late_surveillance"]
        self.assertGreaterEqual(len(late["post_cessation_ascertainment_times"]), 2)
        self.assertIn(late["final_ascertainment_time"], late["post_cessation_ascertainment_times"])
        self.assertTrue(report["domain_summaries"][D5]["positive_record_ids"])
        self.assertTrue(report["domain_summaries"][D5]["negative_record_ids"])
        self.assertTrue(all(
            row["at_risk_through_final_unit_ids"] for row in report["domain_summaries"][D6]["late_risk_set_mirror"]
        ))

    def test_human_branch_semantics_and_fabricated_procedure_fail_closed(self):
        document = measured_human_observational_document()
        document["observational_design"]["time_zero_aligned"] = False
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn("observational_time_zero_not_aligned", blocked_codes(report))

        document = measured_human_observational_document()
        document["observational_design"]["confounding_control_assessed"] = False
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertIn("observational_confounding_not_handled", blocked_codes(report))

        document = measured_human_observational_document()
        document["observational_design"]["immortal_time_bias_handled"] = False
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertIn("observational_immortal_time_not_handled", blocked_codes(report))

        document = measured_human_observational_document()
        document["observational_design"]["comparator_definition"] = " "
        with self.assertRaisesRegex(ValueError, "nonempty"):
            assess_genomic_instability_oncogenic_empirical_input(document)

        document = measured_human_observational_document()
        document["units"][0]["necropsied"] = True
        with self.assertRaisesRegex(ValueError, "cannot fabricate necropsy"):
            assess_genomic_instability_oncogenic_empirical_input(document)

        document = measured_human_observational_document()
        document["assignment_components"][0]["component_kind"] = "cage"
        document["assignment_components"][0]["clusters_units"] = True
        with self.assertRaisesRegex(ValueError, "cannot declare cage"):
            assess_genomic_instability_oncogenic_empirical_input(document)

        document = measured_human_observational_document()
        control_arm = next(item for item in document["arms"] if item["exposure_group"] == "control")
        control_arm["control_kind"] = "vehicle"
        with self.assertRaisesRegex(ValueError, "cannot invent procedural control kind"):
            assess_genomic_instability_oncogenic_empirical_input(document)

        document = measured_human_observational_document()
        document["arms"][0]["allocation_basis"] = "researcher_assigned"
        with self.assertRaisesRegex(ValueError, "observed_exposure"):
            assess_genomic_instability_oncogenic_empirical_input(document)

        document = measured_human_observational_document()
        document["arms"][0]["randomization_declared"] = True
        with self.assertRaisesRegex(ValueError, "cannot invent randomization"):
            assess_genomic_instability_oncogenic_empirical_input(document)

        document = measured_human_interventional_document()
        control_arm = next(item for item in document["arms"] if item["exposure_group"] == "control")
        control_arm["control_kind"] = "sham"
        with self.assertRaisesRegex(ValueError, "cannot fabricate animal control kind"):
            assess_genomic_instability_oncogenic_empirical_input(document)

        document = measured_human_observational_document()
        d5_observation = next(item for item in document["observations"] if item["domain"] == D5)
        d5_observation["ascertainment_source"] = "scheduled_necropsy"
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        codes = blocked_codes(report)
        self.assertIn("d5_ascertainment_source_mismatch", codes)
        self.assertIn("human_animal_procedure_fabricated", codes)

        document = measured_human_observational_document()
        document["research_scope"]["pathology_scope"]["taxonomy_system"] = "INHAND"
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn("d5_taxonomy_model_mismatch", blocked_codes(report))

    def test_human_continuous_registry_or_vital_late_coverage(self):
        document = measured_human_observational_document()
        late = document["cessation_design"]["late_surveillance"]
        late.update(
            continuous_registry_or_vital_coverage=True,
            continuous_coverage_start=Decimal(3),
            continuous_coverage_end=Decimal(8),
            continuous_coverage_source="actual_registry",
            post_cessation_ascertainment_times=[Decimal(8)],
        )
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assert_eligible(report)
        self.assertTrue(report["cessation_design"]["late_surveillance"]["continuous_registry_or_vital_coverage"])
        self.assertEqual("actual_registry", report["cessation_design"]["late_surveillance"]["continuous_coverage_source"])

        document = measured_human_observational_document()
        late = document["cessation_design"]["late_surveillance"]
        late.update(
            continuous_registry_or_vital_coverage=True,
            continuous_coverage_start=Decimal(3),
            continuous_coverage_end=Decimal(8),
            continuous_coverage_source="declared_only",
            post_cessation_ascertainment_times=[Decimal(8)],
        )
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        codes = blocked_codes(report)
        self.assertIn("continuous_coverage_invalid", codes)
        self.assertIn("repeated_post_cessation_times_missing", codes)

    def test_exvivo_modified_cell_recipient_inventory_and_native_outcome_boundary(self):
        document = measured_human_interventional_document()
        exposure = document["index_exposure"]
        exposure["product_mode"] = "ex_vivo_modified_cell_recipient"
        exposure["editing_modality"] = "cell_product"
        exposure["component_set"]["cell_product"] = {
            "component_id": "TEST-EXP-COMP-cell-product",
            "component_type": "cell_product",
            "identity": f"{TEST_ONLY} nonreal modified cell product identity",
            "version": f"{TEST_ONLY}-version-1",
            "provenance": measured_provenance("exposure-cell-product"),
            "description": f"{TEST_ONLY} invented ex-vivo modified-cell product component.",
        }
        keys = sorted(exposure["component_set"])
        for arm in document["arms"]:
            if arm["exposure_group"] == "index_exposure":
                arm["component_keys"] = keys
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assert_eligible(report)
        self.assertIn("cell_product", report["input_summary"]["declared_component_keys"])
        inventory = report["inventory_records"]
        self.assertTrue(any(item["inventory_id"] == "TEST-INV-1" and item["context"] == "ex_vivo" for item in inventory))
        self.assertIn("ex_vivo", report["input_summary"]["inventory_only_contexts"])
        self.assertNotIn("TEST-INV-1", {item["observation_id"] for item in report["observation_assessments"]})

        broken = copy.deepcopy(document)
        requirement = next(
            item for item in broken["requirements"] if item["domain"] == D2 and item["role"] == "large_deletion"
        )
        assay = next(item for item in broken["assays"] if item["assay_id"] == requirement["assay_id"])
        assay["post_administration_in_vivo"] = False
        report = assess_genomic_instability_oncogenic_empirical_input(broken)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn("recipient_requires_post_administration_in_vivo", blocked_codes(report))


class GenomicInstabilityD1D3AdversarialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()
        cls.two_stratum = measured_animal_two_stratum_document()
        cls.human_observational = measured_human_observational_document()

    def assert_eligible(self, document):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        self.assertTrue(all(value is False for value in report["claim_flags"].values()))
        return report

    def assert_domain_blocked(self, document, domain, code, *, status="insufficient"):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual(status, report["research_completeness"]["evidence_status"])
        gate = report["evidence_gates"][domain]
        self.assertEqual("insufficient", gate["evidence_status"], domain)
        self.assertFalse(gate["gate_passed_for_research_evidence"], domain)
        self.assertIn(code, gate["blocking_codes"], gate["blocking_codes"])
        self.assertTrue(all(value is False for value in report["claim_flags"].values()))
        self.assertTrue(all(item["claim_supported"] is False for item in report["readiness"].values()))
        return report

    @staticmethod
    def requirement(document, domain, role, arm_id=None, stratum_id=None):
        return next(
            item for item in document["requirements"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
            and (stratum_id is None or item["stratum_id"] == stratum_id)
        )

    @staticmethod
    def assay_for(document, requirement):
        return next(item for item in document["assays"] if item["assay_id"] == requirement["assay_id"])

    @staticmethod
    def observation(document, domain, role, arm_id=None, unit_id=None, time=None):
        return next(
            item for item in document["observations"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
            and (unit_id is None or item["unit_id"] == unit_id)
            and (time is None or item["scheduled_time"] == Decimal(time))
        )

    def test_required_role_deletion_and_substitution_per_arm_and_stratum(self):
        two_report = self.assert_eligible(copy.deepcopy(self.two_stratum))
        self.assertEqual(2, len(two_report["strata"]))
        self.assertEqual(4, len(two_report["arms"]))
        for domain in (D1, D2, D3):
            for role in _required_roles(domain):
                with self.subTest(domain=domain, role=role, mutation="delete-all-roles"):
                    document = copy.deepcopy(self.animal)
                    target = self.requirement(document, domain, role, arm_id="TEST-ARM-IDX")
                    delete_requirement(document, target["requirement_id"])
                    self.assert_domain_blocked(document, domain, "mandatory_domain_role_missing")
        substitutions = {
            D1: ("editor_biological_activity", "vector_biological_activity"),
            D2: ("cnv_gain_loss", "ploidy"),
            D3: ("off_target_snv_indel", "on_target_bystander_edit"),
        }
        for domain, (role, new_role) in substitutions.items():
            for arm_id in ("TEST-ARM-IDX", "TEST-ARM-CTL"):
                with self.subTest(domain=domain, arm=arm_id, mutation="delete"):
                    document = copy.deepcopy(self.animal)
                    target = self.requirement(document, domain, role, arm_id=arm_id)
                    delete_requirement(document, target["requirement_id"])
                    self.assert_domain_blocked(document, domain, "mandatory_domain_role_missing")
                with self.subTest(domain=domain, arm=arm_id, mutation="substitute"):
                    document = copy.deepcopy(self.animal)
                    target = self.requirement(document, domain, role, arm_id=arm_id)
                    substitute_requirement_role(document, target["requirement_id"], new_role)
                    report = self.assert_domain_blocked(document, domain, "mandatory_domain_role_missing")
                    codes = set(report["evidence_gates"][domain]["blocking_codes"])
                    self.assertTrue(
                        "duplicate_requirement_scope" in codes or "unexpected_or_misbound_requirement" in codes,
                        codes,
                    )
            for arm_id in ("S2-TEST-ARM-IDX", "S2-TEST-ARM-CTL"):
                with self.subTest(domain=domain, arm=arm_id, mutation="stratum-delete"):
                    document = copy.deepcopy(self.two_stratum)
                    target = self.requirement(document, domain, role, arm_id=arm_id, stratum_id="TEST-S2")
                    delete_requirement(document, target["requirement_id"])
                    self.assert_domain_blocked(document, domain, "mandatory_domain_role_missing")
                with self.subTest(domain=domain, arm=arm_id, mutation="stratum-substitute"):
                    document = copy.deepcopy(self.two_stratum)
                    target = self.requirement(document, domain, role, arm_id=arm_id, stratum_id="TEST-S2")
                    substitute_requirement_role(document, target["requirement_id"], new_role)
                    report = self.assert_domain_blocked(document, domain, "mandatory_domain_role_missing")
                    codes = set(report["evidence_gates"][domain]["blocking_codes"])
                    self.assertTrue(
                        "duplicate_requirement_scope" in codes or "unexpected_or_misbound_requirement" in codes,
                        codes,
                    )

    def test_d1_layer_baseline_control_and_n_aliasing(self):
        document = copy.deepcopy(self.animal)
        vector_activity = self.observation(document, D1, "vector_biological_activity", arm_id="TEST-ARM-IDX")
        vector_activity["measurement_kind"] = "editor_activity"
        self.assert_domain_blocked(document, D1, "d1_measurement_kind_mismatch")

        document = copy.deepcopy(self.animal)
        vector_genome = self.observation(document, D1, "vector_genome_presence", arm_id="TEST-ARM-IDX")
        vector_genome["persistence_evidence_basis"] = "direct_activity"
        self.assert_domain_blocked(document, D1, "d1_persistence_basis_mismatch")

        document = copy.deepcopy(self.animal)
        integration_requirement = self.requirement(document, D1, "integration_presence", arm_id="TEST-ARM-IDX")
        self.assay_for(document, integration_requirement)["measurement_target"] = "copy_number"
        self.assert_domain_blocked(document, D1, "integration_requires_integration_junction")

        document = copy.deepcopy(self.animal)
        edit_evidence = self.observation(document, D1, "edit_persistence", arm_id="TEST-ARM-IDX")
        edit_evidence["persistence_evidence_basis"] = "direct_clone_persistence"
        self.assert_domain_blocked(document, D1, "d1_persistence_basis_mismatch")

        document = copy.deepcopy(self.animal)
        downstream = self.observation(document, D1, "downstream_clone_lesion_persistence", arm_id="TEST-ARM-IDX")
        downstream["persistence_evidence_basis"] = "edit_presence_only"
        self.assert_domain_blocked(document, D1, "permanent_edit_not_clone_persistence")

        document = copy.deepcopy(self.animal)
        baseline = self.observation(document, D1, "baseline_somatic_mutation", arm_id="TEST-ARM-IDX", time=0)
        baseline["actual_time"] = Decimal(1)
        self.assert_domain_blocked(document, D1, "d1_baseline_before_exposure_missing")

        document = copy.deepcopy(self.animal)
        baseline_positive = self.observation(document, D1, "baseline_pre_existing_lesions", arm_id="TEST-ARM-IDX", time=0)
        baseline_positive["disease_temporality"] = "incident"
        self.assert_domain_blocked(document, D1, "d1_baseline_temporality_invalid")

        document = copy.deepcopy(self.animal)
        control_arm = next(item for item in document["arms"] if item["exposure_group"] == "control")
        control_arm["control_kind"] = "untreated"
        report = self.assert_domain_blocked(document, D1, "undeclared_control_kind")
        self.assertIn("required_control_arm_missing", report["evidence_gates"][D1]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        control_exposure = self.observation(
            document, D1, "administration_and_index_exposure", arm_id="TEST-ARM-CTL",
        )
        control_exposure.update(
            detection_status="positive",
            persistence_state="present",
            native_text=f"{TEST_ONLY} control falsely declared positive index exposure.",
        )
        self.assert_domain_blocked(document, D1, "d1_control_exposure_mislabeled")

        document = copy.deepcopy(self.animal)
        document["research_scope"]["domain_applicability"]["D1"]["applicable"] = False
        report = self.assert_domain_blocked(document, D1, "populated_domain_marked_not_applicable")
        self.assertIn("core_domain_not_applicable", report["evidence_gates"][D1]["blocking_codes"])
        self.assertFalse(report["research_completeness"]["all_core_domains_applicable"])

        for kind in ("technical_repeat", "organ", "library", "cell", "timepoint", "visit"):
            with self.subTest(artifact_kind=kind):
                artifact_document = copy.deepcopy(self.animal)
                artifact = self.observation(
                    artifact_document, D1, "editor_biological_activity", arm_id="TEST-ARM-IDX",
                )
                artifact["technical_artifact_kind"] = kind
                artifact["technical_artifact_count"] = 9
                report = self.assert_eligible(artifact_document)
                allocation = next(
                    row for row in report["allocation_conservation"] if row["arm_id"] == "TEST-ARM-IDX"
                )
                self.assertEqual(2, allocation["analyzed_n"])
                self.assertEqual(2, next(
                    row for row in report["independence_accounting"] if row["arm_id"] == "TEST-ARM-IDX"
                )["analyzed_independent_component_n"])

        document = copy.deepcopy(self.animal)
        artifact = self.observation(document, D1, "editor_biological_activity", arm_id="TEST-ARM-IDX")
        artifact["technical_artifact_kind"] = "technical_repeat"
        artifact["technical_artifact_count"] = 0
        self.assert_domain_blocked(document, D1, "technical_artifact_mismatch")

        for kind in ("cage", "litter", "site", "run"):
            with self.subTest(cluster_kind=kind, aliasing="within-arm"):
                alias_document = copy.deepcopy(self.animal)
                units = [unit for unit in alias_document["units"] if unit["unit_id"].startswith("TEST-U-IDX-")]
                first_component_id = units[0]["assignment_component_ids"][0]
                component = next(
                    item for item in alias_document["assignment_components"]
                    if item["component_id"] == first_component_id
                )
                component["component_kind"] = kind
                component["clusters_units"] = True
                units[1]["assignment_component_ids"] = [first_component_id]
                self.assert_domain_blocked(alias_document, D1, "analysis_independent_unit_floor")
            with self.subTest(cluster_kind=kind, aliasing="cross-arm"):
                alias_document = copy.deepcopy(self.animal)
                index_unit = next(unit for unit in alias_document["units"] if unit["unit_id"] == "TEST-U-IDX-1")
                control_unit = next(unit for unit in alias_document["units"] if unit["unit_id"] == "TEST-U-CTL-1")
                component_id = index_unit["assignment_component_ids"][0]
                component = next(
                    item for item in alias_document["assignment_components"] if item["component_id"] == component_id
                )
                component["component_kind"] = kind
                component["clusters_units"] = True
                control_unit["assignment_component_ids"] = [component_id]
                self.assert_domain_blocked(alias_document, D1, "cross_arm_assignment_alias")

    def test_d1_allocation_conservation_and_observational_alignment(self):
        document = copy.deepcopy(self.animal)
        index_arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-IDX")
        control_unit_id = next(
            unit["unit_id"] for unit in document["units"] if unit["unit_id"].startswith("TEST-U-CTL-")
        )
        index_arm["enrolled_unit_ids"].append(control_unit_id)
        self.assert_domain_blocked(document, D1, "enrolled_not_allocated")

        document = copy.deepcopy(self.animal)
        index_arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-IDX")
        index_arm["analyzed_unit_ids"].pop()
        self.assert_domain_blocked(document, D1, "allocation_conservation")

        document = copy.deepcopy(self.animal)
        index_arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-IDX")
        moved = index_arm["analyzed_unit_ids"].pop()
        index_arm["unknown_analysis_unit_ids"].append(moved)
        self.assert_domain_blocked(document, D1, "unresolved_unknown_analysis_units")

        document = copy.deepcopy(self.animal)
        index_arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-IDX")
        index_arm["dosed_unit_ids"].remove(index_arm["analyzed_unit_ids"][0])
        self.assert_domain_blocked(document, D1, "index_analyzed_dosed_conservation")

        document = copy.deepcopy(self.animal)
        index_arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-IDX")
        index_arm["examined_unit_ids"].remove(index_arm["analyzed_unit_ids"][0])
        report = self.assert_domain_blocked(document, D1, "dosed_examined_conservation")
        self.assertIn("necropsy_conservation", report["evidence_gates"][D1]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        index_arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-IDX")
        index_arm["exclusions"].append({
            "unit_id": index_arm["analyzed_unit_ids"][0],
            "reason": f"{TEST_ONLY} overlapping exclusion without removal.",
        })
        self.assert_domain_blocked(document, D1, "allocation_conservation")

        document = copy.deepcopy(self.animal)
        unknown_unit = document["units"][0]
        unknown_unit["terminal_disposition"] = "unknown"
        report = self.assert_domain_blocked(document, D1, "unknown_terminal_disposition")
        allocation = next(
            row for row in report["allocation_conservation"]
            if unknown_unit["unit_id"] in row["allocated_unit_ids"]
        )
        self.assertIn(unknown_unit["unit_id"], allocation["unknown_terminal_unit_ids"])

        document = copy.deepcopy(self.animal)
        died_unit = next(unit for unit in document["units"] if unit["unit_id"].startswith("TEST-U-CTL-"))
        died_unit["terminal_disposition"] = "died"
        died_unit["terminal_time"] = None
        self.assert_domain_blocked(document, D1, "terminal_time_missing")

        document = copy.deepcopy(self.animal)
        target_id = "TEST-U-CTL-2"
        target_unit = next(unit for unit in document["units"] if unit["unit_id"] == target_id)
        target_unit["terminal_disposition"] = "lost_to_followup"
        target_unit["terminal_time"] = Decimal(8)
        terminal_obs = self.observation(document, D5, "terminal_disposition_ascertainment", unit_id=target_id)
        terminal_obs["terminal_disposition_observed"] = "lost_to_followup"
        risk_set = next(
            item for item in document["cessation_design"]["late_surveillance"]["late_risk_sets"]
            if item["arm_id"] == "TEST-ARM-CTL"
        )
        risk_set["at_risk_through_final_unit_ids"].remove(target_id)
        risk_set["lost_to_followup_unit_ids"].append(target_id)
        risk_set["lost_to_followup_unit_ids"].sort()
        for observation in document["observations"]:
            if (
                observation["domain"] == D6
                and observation["role"] == "late_surveillance_ascertainment"
                and observation["unit_id"] == target_id
            ):
                observation["late_unit_risk_status"] = "lost_to_followup"
                observation["detection_status"] = "not_applicable"
        report = self.assert_eligible(document)
        allocation = next(
            row for row in report["allocation_conservation"] if row["arm_id"] == "TEST-ARM-CTL"
        )
        self.assertIn(target_id, allocation["lost_to_followup_unit_ids"])
        self.assertIn(target_id, allocation["analyzed_unit_ids"])
        self.assertEqual(2, allocation["analyzed_n"])

        document = copy.deepcopy(self.human_observational)
        document["observational_design"]["time_zero_aligned"] = False
        self.assert_domain_blocked(document, D1, "observational_time_zero_not_aligned")

        document = copy.deepcopy(self.human_observational)
        document["observational_design"]["followup_aligned"] = False
        self.assert_domain_blocked(document, D1, "observational_followup_not_aligned")

        document = copy.deepcopy(self.human_observational)
        document["observational_design"]["comparator_definition"] = " "
        with self.assertRaisesRegex(ValueError, "nonempty"):
            assess_genomic_instability_oncogenic_empirical_input(document)

    def test_d2_structural_semantics_and_assay_scope_qc(self):
        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D2, "large_deletion", arm_id="TEST-ARM-IDX", time=2)
        observation["structural_measurement_basis"] = "damage_marker"
        self.assert_domain_blocked(document, D2, "d2_damage_marker_not_fixed_lesion")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D2, "large_deletion", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["assay_scope"] = "genome_wide"
        self.assert_domain_blocked(document, D2, "targeted_scope_genome_wide_mismatch")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D2, "large_deletion", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["method_class"] = "short_amplicon"
        self.assert_domain_blocked(document, D2, "short_amplicon_not_large_sv")

        substitution_pairs = (
            ("cnv_gain_loss", "aneuploidy"),
            ("aneuploidy", "cnv_gain_loss"),
            ("cnv_gain_loss", "ploidy"),
            ("cnv_gain_loss", "intrachromosomal_translocation"),
            ("cnv_gain_loss", "interchromosomal_translocation"),
            ("cnv_gain_loss", "inversion"),
        )
        for role, wrong_class in substitution_pairs:
            with self.subTest(role=role, wrong_class=wrong_class):
                document = copy.deepcopy(self.animal)
                observation = self.observation(document, D2, role, arm_id="TEST-ARM-IDX", time=2)
                observation["structural_event_class"] = wrong_class
                self.assert_domain_blocked(document, D2, "d2_structural_class_role_mismatch")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D2, "aneuploidy", arm_id="TEST-ARM-IDX")
        requirement["schedule"] = [{"time": Decimal(2), "phase": "on_exposure"}]
        self.assert_domain_blocked(document, D2, "d2_schedule_invalid")

        document = copy.deepcopy(self.animal)
        document["research_scope"]["d2_structural_classes"]["ploidy"] = {
            "required": True,
            "trigger": "mechanism",
            "rationale": f"{TEST_ONLY} ploidy made required without adding its requirement.",
        }
        self.assert_domain_blocked(document, D2, "mandatory_domain_role_missing")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D2, "large_deletion", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["genome_build"] = "WRONG-build"
        self.assert_domain_blocked(document, D2, "genomic_reference_scope_mismatch")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D2, "large_deletion", arm_id="TEST-ARM-IDX", time=2)
        observation["genome_build"] = "WRONG-build"
        self.assert_domain_blocked(document, D2, "d2_observation_reference_scope_mismatch")

        for field, value in (
            ("callable_scope", None),
            ("depth", None),
            ("callable_quantity", None),
        ):
            with self.subTest(field=field):
                document = copy.deepcopy(self.animal)
                requirement = self.requirement(document, D2, "large_deletion", arm_id="TEST-ARM-IDX")
                self.assay_for(document, requirement)[field] = value
                self.assert_domain_blocked(document, D2, "genomic_assay_field_missing")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D2, "large_deletion", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["lod"] = None
        self.assert_domain_blocked(document, D2, "assay_sensitivity_lod_missing")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D2, "large_deletion", arm_id="TEST-ARM-IDX")
        qc = next(
            item for item in document["qc_records"]
            if item["requirement_id"] == requirement["requirement_id"]
        )
        qc["status"] = "failed"
        self.assert_domain_blocked(document, D2, "invalid_qc")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D2, "large_deletion", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["cellular_resolution"] = "not_applicable"
        self.assert_domain_blocked(document, D2, "genomic_resolution_invalid")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D1, "integration_presence", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["measurement_target"] = "copy_number"
        self.assert_domain_blocked(document, D1, "integration_requires_integration_junction")

    def test_d3_lesion_origin_nomination_scope_and_boundaries(self):
        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "on_target_bystander_edit", arm_id="TEST-ARM-IDX")
        observation["lesion_class"] = "off_target_snv_indel"
        self.assert_domain_blocked(document, D3, "d3_lesion_class_role_mismatch")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "intended_on_target_edit", arm_id="TEST-ARM-IDX")
        observation["measurement_basis"] = "editing_efficiency_surrogate"
        self.assert_domain_blocked(document, D3, "editing_efficiency_not_mutation_burden")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "pre_existing_germline_or_somatic", arm_id="TEST-ARM-IDX")
        observation["baseline_origin_status"] = "incident"
        self.assert_domain_blocked(document, D3, "d3_preexisting_origin_required")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
        observation["lesion_origin"] = "germline"
        self.assert_domain_blocked(document, D3, "d3_somatic_origin_required")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "direct_relevant_cell_confirmation", arm_id="TEST-ARM-IDX")
        observation["confirmation_status"] = "nominated_only"
        self.assert_domain_blocked(document, D3, "d3_direct_confirmation_required")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "variant_nomination_scope", arm_id="TEST-ARM-IDX")
        observation["nomination_level"] = "direct_relevant_cell"
        self.assert_domain_blocked(document, D3, "d3_nomination_level_invalid")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D3, "direct_relevant_cell_confirmation", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["assay_scope"] = "genome_wide"
        self.assert_domain_blocked(document, D3, "targeted_scope_genome_wide_mismatch")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "direct_relevant_cell_confirmation", arm_id="TEST-ARM-IDX")
        observation["confirmed_loci"] = ["TEST-locus-not-nominated"]
        self.assert_domain_blocked(document, D3, "confirmation_outside_nominated_loci")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["genome_build"] = "WRONG-build"
        self.assert_domain_blocked(document, D3, "genomic_reference_scope_mismatch")

        document = copy.deepcopy(self.human_observational)
        document["research_scope"]["variant_nomination_scope"]["human_variant_aware"] = False
        self.assert_domain_blocked(document, D3, "human_variant_aware_nomination_missing")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
        observation["bulk_limitation"] = None
        self.assert_domain_blocked(document, D3, "bulk_limitation_missing")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["cellular_resolution"] = "single_cell"
        self.assert_domain_blocked(document, D3, "single_cell_wga_dropout_missing")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "intended_on_target_edit", arm_id="TEST-ARM-IDX")
        observation["sequence_size_bp"] = 51
        self.assert_domain_blocked(document, D3, "d3_event_size_or_breakpoint_invalid")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "intended_on_target_edit", arm_id="TEST-ARM-IDX")
        observation["breakpoint_resolved"] = True
        self.assert_domain_blocked(document, D3, "d3_event_size_or_breakpoint_invalid")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D2, "large_deletion", arm_id="TEST-ARM-IDX", time=2)
        observation["sequence_size_bp"] = 50
        observation["breakpoint_resolved"] = False
        self.assert_domain_blocked(document, D2, "d2_event_size_or_breakpoint_invalid")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D2, "large_deletion", arm_id="TEST-ARM-IDX", time=2)
        observation["sequence_size_bp"] = 40
        observation["breakpoint_resolved"] = True
        self.assert_eligible(document)

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "intended_on_target_edit", arm_id="TEST-ARM-IDX")
        observation["sequence_size_bp"] = 50
        self.assert_eligible(document)

        document = copy.deepcopy(self.animal)
        d2_observation = self.observation(document, D2, "large_deletion", arm_id="TEST-ARM-IDX", time=2)
        d3_observation = self.observation(document, D3, "intended_on_target_edit", arm_id="TEST-ARM-IDX")
        d3_observation["event_id"] = d2_observation["event_id"]
        self.assert_domain_blocked(document, D3, "d2_d3_event_double_count")

    def test_provenance_laundering_and_state_distinctions(self):
        mutations = (
            ("dataset-synthetic", lambda d: d["provenance"].__setitem__("record_kind", "synthetic"), D1, "nonmeasured_provenance"),
            ("component-model", lambda d: d["index_exposure"]["component_set"]["editor"]["provenance"].__setitem__("record_kind", "model"), D1, "nonmeasured_provenance"),
            ("unit-derived", lambda d: d["units"][0]["provenance"].__setitem__("record_kind", "derived"), D1, "nonmeasured_provenance"),
            ("requirement-inferred", lambda d: d["requirements"][0]["provenance"].__setitem__("record_kind", "inferred"), D1, "nonmeasured_provenance"),
            ("observation-qc-only", lambda d: d["observations"][0]["provenance"].__setitem__("record_kind", "qc_only"), D1, "nonmeasured_or_indirect_record"),
            ("assay-direct-flag", lambda d: next(a for a in d["assays"] if a["endpoint_kind"] == "sequence_lesion").__setitem__("direct_empirical", False), D3, "non_direct_measurement"),
            ("qc-proxy", lambda d: d["qc_records"][0]["provenance"].__setitem__("record_kind", "proxy"), D1, "invalid_qc"),
        )
        for label, mutate, domain, code in mutations:
            with self.subTest(label=label):
                document = copy.deepcopy(self.animal)
                mutate(document)
                report = self.assert_domain_blocked(document, domain, code)
                self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])

        for record_kind in ("synthetic", "derived", "model", "qc_only", "proxy", "inferred"):
            with self.subTest(observation_provenance=record_kind):
                document = copy.deepcopy(self.animal)
                observation = self.observation(document, D2, "large_deletion", arm_id="TEST-ARM-IDX", time=2)
                observation["provenance"]["record_kind"] = record_kind
                self.assert_domain_blocked(document, D2, "nonmeasured_or_indirect_record")

        for status in ("missing", "unknown", "not_assessed", "unevaluable", "conflicting"):
            with self.subTest(nonmeasured_status=status):
                document = copy.deepcopy(self.animal)
                observation = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
                observation.update(
                    status=status,
                    status_reason=f"{TEST_ONLY} {status} native reason.",
                    detection_status="unknown",
                    native_value=None,
                    native_text=None,
                )
                report = self.assert_domain_blocked(document, D3, "nonmeasured_required_record")
                summary = report["domain_summaries"][D3]
                self.assertIn(observation["observation_id"], summary["nonmeasured_record_ids"])
                self.assertNotIn(observation["observation_id"], summary["observed_zero_record_ids"])
                assessment = next(
                    row for row in report["observation_assessments"]
                    if row["observation_id"] == observation["observation_id"]
                )
                self.assertEqual("not_measured_or_ineligible", assessment["empirical_status"])

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
        observation.update(
            status="unknown",
            status_reason=f"{TEST_ONLY} unknown with laundered value.",
            detection_status="unknown",
            native_value=Decimal(0),
            native_text=None,
        )
        report = self.assert_domain_blocked(document, D3, "nonmeasured_value_laundering")
        self.assertIn("nonmeasured_required_record", report["evidence_gates"][D3]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
        observation.update(detection_status="unknown", native_value=None, native_text=f"{TEST_ONLY} measured unknown detection.")
        self.assert_domain_blocked(document, D3, "measured_detection_unknown")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
        observation.update(detection_status="below_lod", native_value=None, native_text=None)
        report = self.assert_eligible(document)
        summary = report["domain_summaries"][D3]
        self.assertIn(observation["observation_id"], summary["below_lod_record_ids"])
        self.assertNotIn(observation["observation_id"], summary["observed_zero_record_ids"])

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
        observation.update(detection_status="below_loq", native_value=None, native_text=None)
        report = self.assert_eligible(document)
        self.assertIn(observation["observation_id"], report["domain_summaries"][D3]["below_loq_record_ids"])
        self.assertNotIn(observation["observation_id"], report["domain_summaries"][D3]["observed_zero_record_ids"])

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
        observation.update(detection_status="below_lod", native_value=Decimal(0), native_text=None)
        self.assert_domain_blocked(document, D3, "invalid_bound_result")

        document = copy.deepcopy(self.animal)
        technical = self.observation(document, D3, "technical_artifact", arm_id="TEST-ARM-IDX")
        technical["native_value"] = Decimal("0.1")
        self.assert_domain_blocked(document, D3, "invalid_observed_zero")
        technical_report = assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))
        technical_id = next(
            item["observation_id"] for item in self.animal["observations"]
            if item["domain"] == D3 and item["role"] == "technical_artifact"
            and item["arm_id"] == "TEST-ARM-IDX"
        )
        self.assertIn(technical_id, technical_report["domain_summaries"][D3]["observed_zero_record_ids"])
        self.assertNotIn(technical_id, technical_report["domain_summaries"][D3]["below_lod_record_ids"])


class GenomicInstabilityD4D6AdversarialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()
        cls.persistent = measured_animal_document(exposures_persistent=True)
        cls.human_observational = measured_human_observational_document()

    def assert_eligible(self, document):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        self.assertTrue(all(value is False for value in report["claim_flags"].values()))
        return report

    def assert_domain_blocked(self, document, domain, code, *, status="insufficient"):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual(status, report["research_completeness"]["evidence_status"])
        gate = report["evidence_gates"][domain]
        self.assertEqual("insufficient", gate["evidence_status"], domain)
        self.assertFalse(gate["gate_passed_for_research_evidence"], domain)
        self.assertIn(code, gate["blocking_codes"], gate["blocking_codes"])
        self.assertTrue(all(value is False for value in report["claim_flags"].values()))
        self.assertTrue(all(item["claim_supported"] is False for item in report["readiness"].values()))
        return report

    @staticmethod
    def requirement(document, domain, role, arm_id=None, stratum_id=None):
        return next(
            item for item in document["requirements"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
            and (stratum_id is None or item["stratum_id"] == stratum_id)
        )

    @staticmethod
    def assay_for(document, requirement):
        return next(item for item in document["assays"] if item["assay_id"] == requirement["assay_id"])

    @staticmethod
    def observation(document, domain, role, arm_id=None, unit_id=None, time=None):
        return next(
            item for item in document["observations"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
            and (unit_id is None or item["unit_id"] == unit_id)
            and (time is None or item["scheduled_time"] == Decimal(time))
        )

    def test_d4_clone_vaf_ccf_expansion_and_n_semantics(self):
        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "clone_identity_and_edited_state", arm_id="TEST-ARM-IDX")
        observation["clone_identity_basis"] = "inferred"
        self.assert_domain_blocked(document, D4, "d4_inferred_clone_identity")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "clone_identity_and_edited_state", arm_id="TEST-ARM-IDX")
        observation["clone_edited_state"] = "unknown"
        self.assert_domain_blocked(document, D4, "d4_clone_edited_state_unresolved")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX")
        observation["ccf"] = Decimal("0.2")
        self.assert_domain_blocked(document, D4, "ccf_requirements_missing")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "cancer_cell_fraction_and_purity", arm_id="TEST-ARM-IDX")
        observation["purity"] = None
        self.assert_domain_blocked(document, D4, "ccf_requirements_missing")

        document = copy.deepcopy(self.animal)
        early = self.observation(
            document, D4, "longitudinal_clone_expansion", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", time=2,
        )
        document["observations"].remove(early)
        report = self.assert_domain_blocked(document, D4, "expansion_requires_two_timepoints")
        self.assertIn("missing_required_record", report["evidence_gates"][D4]["blocking_codes"])

        for label, update in (
            ("below_lod_baseline", {"detection_status": "below_lod", "native_value": None, "native_text": None}),
            ("threshold_crossing", {"detection_status": "observed_zero", "native_value": Decimal(0)}),
        ):
            with self.subTest(expansion_baseline=label):
                document = copy.deepcopy(self.animal)
                early = self.observation(
                    document, D4, "longitudinal_clone_expansion", arm_id="TEST-ARM-IDX",
                    unit_id="TEST-U-IDX-1", time=2,
                )
                early.update(update)
                self.assert_domain_blocked(document, D4, "expansion_requires_two_positive_timepoints")

        document = copy.deepcopy(self.animal)
        later = self.observation(
            document, D4, "longitudinal_clone_expansion", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", time=4,
        )
        later["tissue_region_id"] = "TEST-region-2"
        self.assert_domain_blocked(document, D4, "expansion_tissue_mismatch")

        document = copy.deepcopy(self.animal)
        later = self.observation(
            document, D4, "longitudinal_clone_expansion", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", time=4,
        )
        later["clone_id"] = "TEST-clone-other"
        self.assert_domain_blocked(document, D4, "expansion_clone_identity_mismatch")

        document = copy.deepcopy(self.animal)
        other_requirement = self.requirement(document, D4, "clone_identity_and_edited_state", arm_id="TEST-ARM-IDX")
        later = self.observation(
            document, D4, "longitudinal_clone_expansion", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", time=4,
        )
        later["assay_id"] = other_requirement["assay_id"]
        self.assert_domain_blocked(document, D4, "observation_assay_mismatch")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "edited_unmodified_population_separation", arm_id="TEST-ARM-IDX")
        observation["clone_edited_state"] = "edited"
        self.assert_domain_blocked(document, D4, "d4_edited_unmodified_state_mismatch")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "edited_unmodified_population_separation", arm_id="TEST-ARM-IDX")
        observation["unmodified_population_fraction"] = Decimal("0.2")
        self.assert_domain_blocked(document, D4, "d4_edited_unmodified_sum_invalid")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "driver_and_selection_scope", arm_id="TEST-ARM-IDX")
        observation["clone_role"] = "unknown"
        self.assert_domain_blocked(document, D4, "d4_clone_role_unknown")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "driver_and_selection_scope", arm_id="TEST-ARM-IDX")
        observation["selection_scope"] = "not_applicable"
        self.assert_domain_blocked(document, D4, "d4_selection_scope_missing")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "driver_and_selection_scope", arm_id="TEST-ARM-IDX")
        observation["selection_evidence"] = None
        self.assert_domain_blocked(document, D4, "d4_selection_evidence_missing")

        baseline_report = self.assert_eligible(copy.deepcopy(self.animal))
        baseline_summary = baseline_report["domain_summaries"][D4]
        for kind in ("clone", "timepoint", "technical_repeat"):
            with self.subTest(artifact_kind=kind):
                document = copy.deepcopy(self.animal)
                observation = self.observation(document, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX")
                observation["technical_artifact_kind"] = kind
                observation["technical_artifact_count"] = 19
                report = self.assert_eligible(document)
                self.assertEqual(2, next(
                    row for row in report["allocation_conservation"] if row["arm_id"] == "TEST-ARM-IDX"
                )["analyzed_n"])
                self.assertEqual(2, next(
                    row for row in report["independence_accounting"] if row["arm_id"] == "TEST-ARM-IDX"
                )["analyzed_independent_component_n"])
                self.assertEqual(
                    baseline_summary["distinct_clone_n"],
                    report["domain_summaries"][D4]["distinct_clone_n"],
                )

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "tissue_region_clone_distribution", arm_id="TEST-ARM-IDX")
        observation["tissue_region_id"] = None
        self.assert_domain_blocked(document, D4, "d4_distribution_tissue_missing")

        control_expansion = self.observation(
            self.animal, D4, "longitudinal_clone_expansion", arm_id="TEST-ARM-CTL", time=4,
        )
        control_neoplasm = self.observation(
            self.animal, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-CTL", time=8,
        )
        self.assertEqual("positive", control_expansion["detection_status"])
        self.assertEqual("negative", control_neoplasm["detection_status"])
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, self.assert_eligible(copy.deepcopy(self.animal))["research_completeness"]["maximum_positive_claim"])

    def test_d5_pathology_confirmation_review_taxonomy_and_disease_semantics(self):
        document = copy.deepcopy(self.human_observational)
        positive = next(
            item for item in document["observations"]
            if item["domain"] == D5 and item["role"] == "incident_neoplasia_incidence"
            and item["arm_id"] == "TEST-ARM-IDX"
        )
        self.assertEqual("registry", positive["ascertainment_source"])
        positive["pathology_confirmation_status"] = "not_confirmed"
        self.assert_domain_blocked(document, D5, "pathology_confirmation_mismatch")

        for source in ("imaging", "cytology"):
            with self.subTest(confirmation_source=source):
                document = copy.deepcopy(self.human_observational)
                target = next(
                    item for item in document["observations"]
                    if item["domain"] == D5 and item["role"] == "incident_neoplasia_incidence"
                    and item["arm_id"] == "TEST-ARM-IDX"
                )
                target["ascertainment_source"] = source
                self.assert_domain_blocked(document, D5, "d5_ascertainment_source_mismatch")

        review_mutations = (
            ("unqualified", {"qualified": False}, "assay_not_qualified"),
            ("false_masked", {"review_mode": "masked", "blinded": False}, "pathology_masked_review_not_blinded"),
            ("peer_labeled_blinded", {"review_mode": "informed_independent_multi_level_peer", "blinded": True}, "informed_peer_review_labeled_blinded"),
            ("peer_not_prespecified", {"review_mode": "informed_independent_multi_level_peer", "evidence": None, "review_protocol_prespecified": False}, "informed_peer_review_not_prespecified"),
            ("review_mode_omitted", {"review_mode": "not_applicable"}, "d5_review_mode_required"),
        )
        for label, update, code in review_mutations:
            with self.subTest(review=label):
                document = copy.deepcopy(self.animal)
                requirement = self.requirement(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-IDX")
                assay = self.assay_for(document, requirement)
                assay.update({key: value for key, value in update.items() if key != "evidence"})
                self.assert_domain_blocked(document, D5, code)

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-IDX")
        assay = self.assay_for(document, requirement)
        assay.update(review_mode="masked", blinded=True, review_protocol_prespecified=True)
        self.assert_eligible(document)
        self.assert_eligible(copy.deepcopy(self.animal))

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["taxonomy_version"] = "TEST-OTHER-version"
        self.assert_domain_blocked(document, D5, "d5_taxonomy_mismatch")

        for behaviour in ("hyperplasia", "benign", "borderline", "unclassified"):
            with self.subTest(substituted_behaviour=behaviour):
                document = copy.deepcopy(self.animal)
                observation = self.observation(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-IDX")
                observation["lesion_behaviour"] = behaviour
                self.assert_domain_blocked(document, D5, "d5_cross_role_inconsistent")

        for value in ("benign", "borderline", "malignant"):
            with self.subTest(all_role_behaviour=value):
                document = copy.deepcopy(self.animal)
                for role in (
                    "incident_neoplasia_incidence", "organ_examined_incidence",
                    "multiplicity_latency", "metastasis_and_cause",
                ):
                    observation = self.observation(document, D5, role, arm_id="TEST-ARM-IDX")
                    observation["lesion_behaviour"] = value
                self.assert_eligible(document)
        for value in ("hyperplasia", "unclassified"):
            with self.subTest(all_role_non_neoplastic=value):
                document = copy.deepcopy(self.animal)
                for role in (
                    "incident_neoplasia_incidence", "organ_examined_incidence",
                    "multiplicity_latency", "metastasis_and_cause",
                ):
                    observation = self.observation(document, D5, role, arm_id="TEST-ARM-IDX")
                    observation["lesion_behaviour"] = value
                self.assert_domain_blocked(
                    document, D5, "d5_non_neoplastic_or_unclassified_not_neoplasia_positive"
                )

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D5, "metastasis_and_cause", arm_id="TEST-ARM-IDX")
        observation["lesion_relation"] = "metastasis"
        self.assert_domain_blocked(document, D5, "metastasis_relation_mismatch")

        for relation in ("metastasis", "recurrence", "new_primary", "persistence"):
            with self.subTest(substituted_relation=relation):
                document = copy.deepcopy(self.animal)
                observation = self.observation(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-IDX")
                observation["lesion_relation"] = relation
                self.assert_domain_blocked(document, D5, "d5_cross_role_inconsistent")

        document = copy.deepcopy(self.animal)
        observation = self.observation(self.animal, D5, "baseline_prevalent_neoplasia", arm_id="TEST-ARM-IDX")
        document = copy.deepcopy(self.animal)
        baseline = self.observation(document, D5, "baseline_prevalent_neoplasia", arm_id="TEST-ARM-IDX")
        baseline["disease_temporality"] = "incident"
        self.assert_domain_blocked(document, D5, "baseline_prevalence_incident_laundering")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D5, "multiplicity_latency", arm_id="TEST-ARM-IDX")
        observation["disease_temporality"] = "terminal_detected_unknown_onset"
        self.assert_domain_blocked(document, D5, "terminal_unknown_onset_latency_present")

        document = copy.deepcopy(self.animal)
        for role in (
            "incident_neoplasia_incidence", "organ_examined_incidence",
            "multiplicity_latency", "metastasis_and_cause",
        ):
            for observation in document["observations"]:
                if (
                    observation["domain"] == D5 and observation["role"] == role
                    and observation["arm_id"] == "TEST-ARM-IDX"
                ):
                    observation["disease_temporality"] = "terminal_detected_unknown_onset"
                    if role == "multiplicity_latency":
                        observation["latency_time"] = None
        self.assert_eligible(document)

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D5, "multiplicity_latency", arm_id="TEST-ARM-IDX")
        observation["lesion_multiplicity"] = 0
        self.assert_domain_blocked(document, D5, "incidence_multiplicity_mismatch")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D5, "organ_examined_incidence", arm_id="TEST-ARM-CTL")
        observation["organism_incidence_status"] = "positive"
        self.assert_domain_blocked(document, D5, "organism_incidence_multiplicity_mismatch")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D5, "organ_examined_incidence", arm_id="TEST-ARM-CTL")
        observation["organ_examined"] = False
        self.assert_domain_blocked(document, D5, "missing_organ_not_negative")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D5, "organ_examined_incidence", arm_id="TEST-ARM-CTL")
        observation["organ_examined"] = False
        observation["detection_status"] = "not_applicable"
        observation["pathology_confirmation_status"] = "confirmed_negative"
        observation["native_text"] = f"{TEST_ONLY} autolyzed organ not examined; cannot be negative."
        self.assert_domain_blocked(document, D5, "missing_organ_not_negative")

        for label, disposition in (
            ("early_death", "died"),
            ("moribund", "euthanized_morbid"),
            ("competing_death", "died"),
        ):
            with self.subTest(exclusion=label):
                document = copy.deepcopy(self.animal)
                control_arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-CTL")
                target_id = control_arm["analyzed_unit_ids"][0]
                unit = next(item for item in document["units"] if item["unit_id"] == target_id)
                unit["terminal_disposition"] = disposition
                unit["terminal_time"] = Decimal(8)
                control_arm["analyzed_unit_ids"].remove(target_id)
                control_arm["exclusions"].append({
                    "unit_id": target_id,
                    "reason": f"{TEST_ONLY} {label} excluded from D5 denominator.",
                })
                self.assert_domain_blocked(document, D5, "common_completer_floor")

        document = copy.deepcopy(self.animal)
        document["research_scope"]["control_scope"]["positive_hazard"] = {
            "required": False,
            "rationale": f"{TEST_ONLY} optional positive-hazard arm is informative only and not required.",
        }
        report = self.assert_eligible(document)
        self.assertTrue(report["evidence_gates"][D5]["gate_passed_for_research_evidence"])
        self.assertFalse(any(arm["control_kind"] == "positive_hazard" for arm in report["arms"]))

    def test_d6_cessation_clearance_persistence_and_late_coverage(self):
        document = copy.deepcopy(self.persistent)
        report = self.assert_eligible(document)
        self.assertTrue(report["cessation_design"]["edit_persistence"]["state"] == "persistent")
        self.assertTrue(report["cessation_design"]["vector_persistence"]["state"] == "persistent")

        document = copy.deepcopy(self.persistent)
        target = self.requirement(document, D6, "late_surveillance_ascertainment", arm_id="TEST-ARM-IDX")
        delete_requirement(document, target["requirement_id"])
        self.assert_domain_blocked(document, D6, "mandatory_domain_role_missing")

        document = copy.deepcopy(self.animal)
        document["research_scope"]["domain_applicability"]["D6"]["applicable"] = False
        self.assert_domain_blocked(document, D6, "populated_domain_marked_not_applicable")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D6, "editor_and_vector_activity_clearance", arm_id="TEST-ARM-IDX")
        observation["editor_activity_state"] = "persistent"
        self.assert_domain_blocked(document, D6, "d6_activity_clearance_observation_mismatch")

        document = copy.deepcopy(self.animal)
        document["cessation_design"]["activity_clearance"]["editor_state"] = "persistent"
        document["cessation_design"]["activity_clearance"]["editor_clearance_time"] = None
        for observation in document["observations"]:
            if (
                observation["domain"] == D6
                and observation["role"] == "editor_and_vector_activity_clearance"
                and observation["arm_id"] == "TEST-ARM-IDX"
            ):
                observation["editor_activity_state"] = "persistent"
        report = self.assert_eligible(document)
        self.assertTrue(report["cessation_summary"]["administration_cessation_distinct_from_activity_vector_edit_lesion_persistence"])

        document = copy.deepcopy(self.animal)
        document["cessation_design"]["late_surveillance"]["post_cessation_ascertainment_times"] = [Decimal(4)]
        self.assert_domain_blocked(document, D6, "repeated_post_cessation_times_missing")

        document = copy.deepcopy(self.animal)
        document["observations"] = [
            observation for observation in document["observations"]
            if not (
                observation["domain"] == D6
                and observation["role"] == "late_surveillance_ascertainment"
                and observation["scheduled_time"] == Decimal(8)
            )
        ]
        report = self.assert_domain_blocked(document, D6, "missing_required_record")
        self.assertTrue(report["evidence_gates"][D5]["gate_passed_for_research_evidence"])

        document = copy.deepcopy(self.animal)
        late = document["cessation_design"]["late_surveillance"]
        late.update(
            continuous_registry_or_vital_coverage=True,
            continuous_coverage_start=Decimal(3),
            continuous_coverage_end=Decimal(7),
            continuous_coverage_source="actual_registry",
        )
        self.assert_domain_blocked(document, D6, "continuous_coverage_invalid")

        for bucket, disposition, terminal_time in (
            ("lost_to_followup_unit_ids", "lost_to_followup", Decimal(8)),
            ("death_before_late_unit_ids", "died", Decimal(2)),
            ("death_during_late_unit_ids", "died", Decimal(8)),
            ("withdrawn_unit_ids", "withdrawn", Decimal(8)),
            ("competing_event_unit_ids", "died", Decimal(8)),
            ("unknown_late_status_unit_ids", "unknown", None),
        ):
            with self.subTest(erased_bucket=bucket):
                document = copy.deepcopy(self.animal)
                target_id = "TEST-U-CTL-2"
                unit = next(item for item in document["units"] if item["unit_id"] == target_id)
                unit["terminal_disposition"] = disposition
                unit["terminal_time"] = terminal_time
                risk_set = next(
                    item for item in document["cessation_design"]["late_surveillance"]["late_risk_sets"]
                    if item["arm_id"] == "TEST-ARM-CTL"
                )
                risk_set["at_risk_through_final_unit_ids"].remove(target_id)
                risk_set[bucket].append(target_id)
                risk_set[bucket].remove(target_id)
                self.assert_domain_blocked(document, D6, "late_risk_set_conservation")

        document = copy.deepcopy(self.animal)
        risk_set = next(
            item for item in document["cessation_design"]["late_surveillance"]["late_risk_sets"]
            if item["arm_id"] == "TEST-ARM-CTL"
        )
        survivor_only = [risk_set["at_risk_through_final_unit_ids"][0]]
        risk_set["allocated_unit_ids"] = list(survivor_only)
        risk_set["at_risk_through_final_unit_ids"] = list(survivor_only)
        risk_set["per_organ_covered_unit_ids"] = {"TEST-organ-1": list(survivor_only)}
        self.assert_domain_blocked(document, D6, "late_risk_set_conservation")

        for event_type in ("recurrence", "metastasis", "persistence"):
            with self.subTest(late_event=event_type):
                document = copy.deepcopy(self.animal)
                observation = self.observation(
                    document, D6, "late_surveillance_ascertainment", arm_id="TEST-ARM-IDX",
                    unit_id="TEST-U-IDX-1", time=8,
                )
                observation.update(
                    late_event_type=event_type,
                    detection_status="positive",
                    native_text=f"{TEST_ONLY} late {event_type} without index linkage.",
                    index_linkage_status="not_applicable",
                )
                self.assert_domain_blocked(document, D6, "late_event_index_linkage_missing")

        document = copy.deepcopy(self.animal)
        observation = self.observation(
            document, D6, "late_surveillance_ascertainment", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", time=8,
        )
        observation.update(
            late_event_type="recurrence",
            detection_status="positive",
            native_text=f"{TEST_ONLY} late recurrence declared linked.",
            index_linkage_status="linked",
            index_linkage_id="TEST-index-link-1",
        )
        for role in (
            "incident_neoplasia_incidence", "organ_examined_incidence",
            "multiplicity_latency", "metastasis_and_cause",
        ):
            d5_observation = self.observation(
                document, D5, role, arm_id="TEST-ARM-IDX", unit_id="TEST-U-IDX-1", time=8,
            )
            d5_observation["lesion_relation"] = "recurrence"
            if role == "metastasis_and_cause":
                d5_observation["metastasis_present"] = False
        report = self.assert_eligible(document)
        self.assertEqual(1, report["domain_summaries"][D6]["late_event_type_counts"].get("recurrence", 0))

        document = copy.deepcopy(self.animal)
        risk_set = next(
            item for item in document["cessation_design"]["late_surveillance"]["late_risk_sets"]
            if item["arm_id"] == "TEST-ARM-CTL"
        )
        risk_set["per_organ_covered_unit_ids"] = {}
        self.assert_domain_blocked(document, D6, "late_per_organ_coverage_conservation")

        document = copy.deepcopy(self.animal)
        document["observations"] = [
            observation for observation in document["observations"]
            if not (
                observation["domain"] == D6
                and observation["role"] == "late_surveillance_ascertainment"
                and observation["scheduled_time"] == Decimal(8)
            )
        ]
        report = self.assert_domain_blocked(document, D6, "missing_required_record")
        self.assertTrue(report["evidence_gates"][D5]["gate_passed_for_research_evidence"])

        document = copy.deepcopy(self.animal)
        document["observations"] = [
            observation for observation in document["observations"]
            if not (
                observation["domain"] == D5
                and observation["role"] == "terminal_disposition_ascertainment"
            )
        ]
        report = self.assert_domain_blocked(document, D5, "missing_required_record")
        self.assertTrue(report["evidence_gates"][D6]["gate_passed_for_research_evidence"])

    def test_positive_zero_and_bounded_remain_complete_without_safety_or_risk_claim(self):
        document = copy.deepcopy(self.animal)
        bounded = self.observation(document, D4, "tissue_region_clone_distribution", arm_id="TEST-ARM-IDX")
        bounded.update(detection_status="below_lod", native_value=None, native_text=None, vaf=None)
        report = self.assert_eligible(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        self.assertIn(bounded["observation_id"], report["domain_summaries"][D4]["below_lod_record_ids"])
        self.assertTrue(report["domain_summaries"][D2]["observed_zero_record_ids"])
        self.assertTrue(report["domain_summaries"][D3]["observed_zero_record_ids"])
        self.assertTrue(report["domain_summaries"][D3]["positive_record_ids"])
        self.assertTrue(report["domain_summaries"][D4]["positive_record_ids"])
        self.assertTrue(report["domain_summaries"][D5]["positive_record_ids"])
        self.assertGreater(report["domain_summaries"][D5]["pathology_confirmation_counts"].get("confirmed_positive", 0), 0)
        self.assertTrue(all(value is False for value in report["claim_flags"].values()))
        self.assertTrue(all(item["claim_supported"] is False for item in report["readiness"].values()))
        self.assertTrue(report["research_completeness"]["no_survival_or_risk_model"])


class GenomicInstabilityParserAndForgeryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()
        cls.report = assess_genomic_instability_oncogenic_empirical_input(cls.animal)

    def test_strict_bounded_parser_and_file_paths(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON object key"):
            empirical._bounded_json_loads(b'{"a":1,"a":2}')
        for payload in (b'{"a":NaN}', b'{"a":Infinity}', b'{"a":-Infinity}'):
            with self.subTest(payload=payload):
                with self.assertRaisesRegex(ValueError, "non-finite"):
                    empirical._bounded_json_loads(payload)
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
        with mock.patch.object(empirical, "MAX_JSON_STRING_CHARS", 3):
            with self.assertRaisesRegex(ValueError, "decoded string exceeds 3"):
                empirical._bounded_json_loads(b'"\\u0041\\u0042\\u0043\\u0044"')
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
                load_genomic_instability_oncogenic_empirical_input(malformed)
            bad_utf8 = root / "bad-utf8.json"
            bad_utf8.write_bytes(b"\xff")
            with self.assertRaisesRegex(ValueError, "UTF-8"):
                load_genomic_instability_oncogenic_empirical_input(bad_utf8)
            with self.assertRaisesRegex(ValueError, "regular file"):
                load_genomic_instability_oncogenic_empirical_input(root)
            missing = root / "missing.json"
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_genomic_instability_oncogenic_empirical_input(missing)
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "absent.json")
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_genomic_instability_oncogenic_empirical_input(dangling)
            oversized = root / "large.json"
            oversized.write_bytes(b"1234567890")
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 5):
                with self.assertRaisesRegex(ValueError, "exceeds 5 bytes"):
                    load_genomic_instability_oncogenic_empirical_input(oversized)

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
            ("input_interaction_claim", lambda report: report["input_summary"].update(pairwise_interaction_claims=True)),
            ("resource_registry_counts", lambda report: report["resource_usage"]["registry_counts"].update(units=99)),
            ("resource_record_kind_counts", lambda report: report["resource_usage"]["record_kind_counts"].update(measured=99)),
            ("resource_required_combinations", lambda report: report["resource_usage"]["budget"].update(required_combinations=0)),
            ("resource_candidate_scopes", lambda report: report["resource_usage"]["budget"].update(candidate_scopes=0)),
            ("resource_graph_work", lambda report: report["resource_usage"]["budget"].update(graph_work=0)),
            ("resource_index_work", lambda report: report["resource_usage"]["budget"].update(index_work=0)),
            ("resource_blocking_reasons", lambda report: report["resource_usage"]["budget"].update(blocking_reasons=1)),
            ("resource_common_work", lambda report: report["resource_usage"]["budget"].update(common_completer_work=0)),
            ("resource_schedule_work", lambda report: report["resource_usage"]["budget"].update(schedule_work=0)),
            ("resource_clone_work", lambda report: report["resource_usage"]["budget"].update(clone_work=0)),
            ("resource_lesion_work", lambda report: report["resource_usage"]["budget"].update(lesion_work=0)),
            ("resource_pathology_work", lambda report: report["resource_usage"]["budget"].update(pathology_work=0)),
            ("resource_terminal_work", lambda report: report["resource_usage"]["budget"].update(terminal_work=0)),
            ("resource_organ_work", lambda report: report["resource_usage"]["budget"].update(organ_tissue_work=0)),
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
            ("arm_registry", lambda report: report["arms"][0]["analyzed_unit_ids"].append("TEST-U-IDX-1")),
            ("ledger_registry", lambda report: report["evidence_ledger"][DOMAIN_LEDGER_KEYS[D1]].update(status="not_assessed")),
            ("index_exposure_version", lambda report: report["index_exposure"].update(exposure_version="forged")),
            ("cessation_design_mirror", lambda report: report["cessation_design"]["late_surveillance"].update(risk_based_late_horizon=Decimal(9))),
            ("research_scope_mirror", lambda report: report["research_scope"]["control_scope"]["vehicle"].update(required=False)),
            ("domain_gap_count", lambda report: report["domain_summaries"][D1].update(gap_count=99)),
            ("domain_fulfilled_count", lambda report: report["domain_summaries"][D1].update(fulfilled_role_slot_count=0)),
            ("domain_positive_ids", lambda report: report["domain_summaries"][D3]["positive_record_ids"].append("forged")),
            ("domain_structural_counts", lambda report: report["domain_summaries"][D2]["structural_event_class_counts"].update(large_deletion=99)),
            ("domain_origin_counts", lambda report: report["domain_summaries"][D3]["lesion_origin_counts"].update(somatic=99)),
            ("domain_clone_mirror", lambda report: report["domain_summaries"][D4].update(distinct_clone_n=99)),
            ("domain_pathology_counts", lambda report: report["domain_summaries"][D5]["pathology_confirmation_counts"].update(confirmed_positive=99)),
            ("domain_risk_mirror", lambda report: report["domain_summaries"][D6].update(late_risk_set_mirror=[])),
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
            ("completeness_treated", lambda report: report["research_completeness"].update(treated_index_exposure_measured=False)),
            ("completeness_reasons", lambda report: report["research_completeness"]["blocking_reasons"].append("forged")),
            ("completeness_risk_model", lambda report: report["research_completeness"].update(no_survival_or_risk_model=False)),
            ("claim_flag", lambda report: report["claim_flags"].update(genomic_instability_established=True)),
            ("claim_flag_clinical", lambda report: report["claim_flags"].update(treatment_authorization_established=True)),
            ("readiness_supported", lambda report: report["readiness"]["clinical_safety_established"].update(claim_supported=True)),
            ("readiness_status", lambda report: report["readiness"]["clinical_safety_established"].update(status="supported")),
            ("readiness_reasons", lambda report: report["readiness"]["clinical_safety_established"]["blocking_reasons"].append("forged")),
            ("nonclaims", lambda report: report["nonclaims"].update(unknown_null_not_zero="forged")),
            ("method_limitations", lambda report: report["method_limitations"].append("forged")),
            ("limitations", lambda report: report.update(limitations="forged")),
            ("cessation_summary", lambda report: report["cessation_summary"].update(permanent_edit_is_not_clone_persistence=False)),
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
            assess_genomic_instability_oncogenic_empirical_input(None)
        with self.assertRaisesRegex(ValueError, "must be an object"):
            assess_genomic_instability_oncogenic_empirical_input([])
        document = copy.deepcopy(self.animal)
        del document["observations"]
        with self.assertRaisesRegex(ValueError, "missing required field"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["unexpected"] = True
        with self.assertRaisesRegex(ValueError, "unknown field"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["schema_id"] = "wrong-schema"
        with self.assertRaisesRegex(ValueError, "schema_id"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["model_class"] = "forged"
        with self.assertRaisesRegex(ValueError, "model_class|design_class"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["strata"] = {}
        with self.assertRaisesRegex(ValueError, "must be an array"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["observations"][0]["requirement_id"] = "TEST-orphan-requirement"
        with self.assertRaisesRegex(ValueError, "orphan requirement"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        other_domain_requirement = next(
            item for item in document["requirements"] if item["domain"] == D2
        )
        document["observations"][0]["requirement_id"] = other_domain_requirement["requirement_id"]
        with self.assertRaisesRegex(ValueError, "crosses domain scope"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        other_arm_observation = next(
            item for item in document["observations"] if item["arm_id"] == "TEST-ARM-CTL"
        )
        document["observations"][0]["arm_id"] = "TEST-ARM-CTL"
        self.assertIsNotNone(other_arm_observation)
        with self.assertRaisesRegex(ValueError, "crosses arm/stratum/cohort scope"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["strata"][0]["species_id"] = "TEST-other-species"
        with self.assertRaisesRegex(ValueError, "crosses species/model/branch/tissue-or-organ identity"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["requirements"][0]["schedule"] = []
        with self.assertRaisesRegex(ValueError, "schedule must contain"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["assays"][0]["endpoint_kind"] = "forged"
        with self.assertRaisesRegex(ValueError, "endpoint_kind is unsupported"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        document = copy.deepcopy(self.animal)
        del document["observations"][0]["native_text"]
        with self.assertRaisesRegex(ValueError, "missing required field"):
            assess_genomic_instability_oncogenic_empirical_input(document)
        forged = copy.deepcopy(self.report)
        del forged["observations"]
        with self.assertRaisesRegex(ValueError, "missing native report fields"):
            empirical._validate_emitted_report(forged)
        with self.assertRaisesRegex(ValueError, "must be an object"):
            encode_genomic_instability_oncogenic_empirical("forged")


class GenomicInstabilityDeterminismAndResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()
        cls.report = assess_genomic_instability_oncogenic_empirical_input(cls.animal)

    def assert_eligible(self, document):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        return report

    def test_recursive_unordered_input_reorder_is_canonical(self):
        builders = (
            ("animal", measured_animal_document),
            ("two_stratum", measured_animal_two_stratum_document),
            ("human_observational", measured_human_observational_document),
            ("human_interventional", measured_human_interventional_document),
        )
        for label, builder in builders:
            with self.subTest(fixture=label):
                document = builder()
                reordered = reverse_arrays(copy.deepcopy(document))
                first = encode_genomic_instability_oncogenic_empirical(
                    assess_genomic_instability_oncogenic_empirical_input(document)
                )
                second = encode_genomic_instability_oncogenic_empirical(
                    assess_genomic_instability_oncogenic_empirical_input(reordered)
                )
                self.assertEqual(first, second)
                self.assertEqual(hashlib.sha256(first).hexdigest(), hashlib.sha256(second).hexdigest())

    def test_decimal_context_independence_and_exact_lexemes(self):
        raw = (
            '{"i":123456789012345678901234567890,"d":'
            + format(Decimal("1e-30"), "f")
            + ',"e":1e-30,"neg":-42,"z":0,"f":1.2300}'
        ).encode("ascii")
        parsed = empirical._bounded_json_loads(raw)
        self.assertIs(type(parsed["i"]), int)
        self.assertEqual(123456789012345678901234567890, parsed["i"])
        self.assertIs(type(parsed["d"]), Decimal)
        self.assertIs(type(parsed["e"]), Decimal)
        self.assertEqual(Decimal("1e-30"), parsed["d"])
        self.assertEqual(Decimal("1e-30"), parsed["e"])
        self.assertEqual(Decimal("1.2300"), parsed["f"])
        small = ("0." + "0" * 29 + "1").encode("ascii")
        expected = (
            b'{"d":' + small + b',"e":' + small
            + b',"f":1.23,"i":123456789012345678901234567890,"neg":-42,"z":0}'
        )
        self.assertEqual(expected, empirical._canonical_json(parsed))
        self.assertEqual("123456789012345678901234567890", empirical._canonical_number(parsed["i"]))
        self.assertEqual("0", empirical._canonical_number(0))
        self.assertEqual("-42", empirical._canonical_number(-42))

        valid = copy.deepcopy(self.animal)
        edited_obs = next(
            item for item in valid["observations"]
            if item["domain"] == D4 and item["role"] == "edited_unmodified_population_separation"
            and item["arm_id"] == "TEST-ARM-IDX"
        )
        edited = Decimal("0.333333333333333333333333333333")
        unmodified = Decimal("0.666666666666666666666666666667")
        edited_obs["edited_population_fraction"] = edited
        edited_obs["unmodified_population_fraction"] = unmodified
        vaf_obs = next(
            item for item in valid["observations"]
            if item["domain"] == D4 and item["role"] == "variant_allele_fraction"
            and item["arm_id"] == "TEST-ARM-IDX"
        )
        long_vaf = Decimal("0.123456789012345678901234567891")
        vaf_obs["vaf"] = long_vaf
        vaf_obs["native_value"] = long_vaf
        d2_obs = next(
            item for item in valid["observations"]
            if item["domain"] == D2 and item["role"] == "large_deletion"
            and item["arm_id"] == "TEST-ARM-IDX" and item["scheduled_time"] == Decimal(2)
        )
        long_d2 = Decimal("123.456789012345678901234567891")
        d2_obs["native_value"] = long_d2
        outputs = []
        for precision, rounding in (
            (6, ROUND_DOWN),
            (6, ROUND_UP),
            (28, ROUND_HALF_EVEN),
            (50, ROUND_UP),
        ):
            with self.subTest(precision=precision, rounding=rounding):
                with localcontext() as context:
                    context.prec = precision
                    context.rounding = rounding
                    report = self.assert_eligible(copy.deepcopy(valid))
                    encoded = encode_genomic_instability_oncogenic_empirical(report)
                outputs.append(encoded)
                self.assertIn(b"123.456789012345678901234567891", encoded)
                self.assertIn(b"0.123456789012345678901234567891", encoded)
                self.assertIn(b"0.333333333333333333333333333333", encoded)
                self.assertIn(b"0.666666666666666666666666666667", encoded)
        self.assertEqual(1, len(set(outputs)))

        invalid = copy.deepcopy(valid)
        invalid_obs = next(
            item for item in invalid["observations"]
            if item["domain"] == D4 and item["role"] == "edited_unmodified_population_separation"
            and item["arm_id"] == "TEST-ARM-IDX"
        )
        invalid_obs["unmodified_population_fraction"] = Decimal("0.666666666666666666666666666666")
        invalid_outputs = []
        for precision, rounding in ((6, ROUND_DOWN), (28, ROUND_HALF_EVEN), (50, ROUND_UP)):
            with self.subTest(invalid_precision=precision, invalid_rounding=rounding):
                with localcontext() as context:
                    context.prec = precision
                    context.rounding = rounding
                    report = assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(invalid))
                    self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
                    self.assertIn("d4_edited_unmodified_sum_invalid", report["evidence_gates"][D4]["blocking_codes"])
                    invalid_outputs.append(encode_genomic_instability_oncogenic_empirical(report))
        self.assertEqual(1, len(set(invalid_outputs)))

    def test_unicode_canonical_sizing_parity(self):
        document = copy.deepcopy(self.animal)
        observation = next(
            item for item in document["observations"]
            if item["domain"] == D3 and item["role"] == "off_target_snv_indel"
            and item["arm_id"] == "TEST-ARM-IDX"
        )
        unicode_text = f"{TEST_ONLY} Unicode 😀 café 漢字 — bounded sizing parity"
        observation["native_text"] = unicode_text
        observation["description"] = unicode_text
        report = self.assert_eligible(document)
        encoded = encode_genomic_instability_oncogenic_empirical(report)
        self.assertTrue(encoded.endswith(b"\n"))
        report_bytes = encoded[:-1]
        self.assertIn("😀".encode("utf-8"), encoded)
        self.assertEqual(report_bytes, empirical._canonical_json(report))
        size_writer = empirical._CanonicalSizeWriter(len(report_bytes))
        empirical._emit_canonical(report, size_writer)
        self.assertEqual(len(report_bytes), size_writer.finish())
        with self.assertRaisesRegex(ValueError, "serialized bytes"):
            empirical._emit_canonical(report, empirical._CanonicalSizeWriter(len(report_bytes) - 1))
        writer = empirical._CanonicalWriter(len(encoded))
        empirical._emit_canonical(report, writer)
        writer.write(b"\n")
        self.assertEqual(encoded, writer.finish())

    def test_hashseed_replay_complete_and_demo(self):
        source_bytes = EXAMPLE_PATH.read_bytes()
        self.assertEqual(DEMO_INPUT_SIZE, len(source_bytes))
        self.assertEqual(DEMO_INPUT_SHA256, hashlib.sha256(source_bytes).hexdigest())
        expected_demo = encode_genomic_instability_oncogenic_empirical(
            assess_genomic_instability_oncogenic_empirical_input(
                load_genomic_instability_oncogenic_empirical_input(EXAMPLE_PATH)
            )
        )
        self.assertEqual(DEMO_REPORT_SIZE, len(expected_demo))
        self.assertEqual(DEMO_REPORT_SHA256, hashlib.sha256(expected_demo).hexdigest())
        self.assertEqual(
            expected_demo,
            encode_genomic_instability_oncogenic_empirical(
                assess_genomic_instability_oncogenic_empirical_input(
                    load_genomic_instability_oncogenic_empirical_input(EXAMPLE_PATH)
                )
            ),
        )
        animal = measured_animal_document()
        expected_complete = encode_genomic_instability_oncogenic_empirical(
            assess_genomic_instability_oncogenic_empirical_input(animal)
        )
        script = (
            "import hashlib,sys; from baseevidence.genomic_instability_oncogenic_empirical import "
            "assess_genomic_instability_oncogenic_empirical_input, encode_genomic_instability_oncogenic_empirical, "
            "load_genomic_instability_oncogenic_empirical_input; "
            "r=assess_genomic_instability_oncogenic_empirical_input(load_genomic_instability_oncogenic_empirical_input(sys.argv[1])); "
            "print(hashlib.sha256(encode_genomic_instability_oncogenic_empirical(r)).hexdigest())"
        )
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "complete.json"
            source.write_bytes(empirical._canonical_json(animal) + b"\n")
            complete_outputs = []
            for seed in ("0", "1", "42", "777"):
                with self.subTest(seed=seed, replay="complete"):
                    environment = dict(
                        os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED=seed
                    )
                    output = subprocess.check_output(
                        [sys.executable, "-B", "-c", script, str(source)], env=environment
                    ).strip()
                    complete_outputs.append(output)
                    self.assertEqual(hashlib.sha256(expected_complete).hexdigest().encode("ascii"), output)
                    environment_cli = dict(environment, PYTHONIOENCODING="ascii")
                    completed = subprocess.run(
                        [
                            sys.executable, "-B", "-m", "baseevidence.cli",
                            "assess-genomic-instability-oncogenic-evidence", "--dataset", str(EXAMPLE_PATH),
                        ],
                        env=environment_cli, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                    )
                    self.assertEqual(0, completed.returncode, completed.stderr.decode("utf-8", "replace"))
                    self.assertEqual(expected_demo, completed.stdout)
                    self.assertNotIn(b"Traceback", completed.stderr)
            self.assertEqual(1, len(set(complete_outputs)))

    def test_all_na_and_inventory_only_overall_rejection(self):
        document = copy.deepcopy(self.animal)
        for code in empirical.DOMAIN_CODES:
            document["research_scope"]["domain_applicability"][code]["applicable"] = False
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("insufficient", report["research_completeness"]["evidence_status"])
        self.assertEqual([], report["research_completeness"]["completed_domain_codes"])
        self.assertFalse(report["research_completeness"]["all_core_domains_applicable"])
        for domain in EMPIRICAL_DOMAINS:
            gate = report["evidence_gates"][domain]
            self.assertEqual("insufficient", gate["evidence_status"])
            self.assertFalse(gate["gate_passed_for_research_evidence"])
            self.assertIn("populated_domain_marked_not_applicable", gate["blocking_codes"])

        demo = load_genomic_instability_oncogenic_empirical_input(EXAMPLE_PATH)
        demo["inventory_records"] = [{
            "inventory_id": "TEST-INV-only",
            "context": "ex_vivo",
            "description": f"{TEST_ONLY} inventory-only record cannot satisfy native gates.",
            "provenance": measured_provenance("inventory-only"),
        }]
        report = assess_genomic_instability_oncogenic_empirical_input(demo)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("insufficient", report["research_completeness"]["evidence_status"])
        self.assertEqual([], report["observations"])
        self.assertEqual(["ex_vivo"], report["input_summary"]["inventory_only_contexts"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertEqual("not_assessed", report["evidence_gates"][domain]["evidence_status"])

    def test_pre_materialization_resource_caps_exact_and_minus_one(self):
        work_specs = (
            ("MAX_REQUIRED_COMBINATIONS", "required_combinations", "required observation work"),
            ("MAX_CANDIDATE_SCOPES", "candidate_scopes", "candidate scope work"),
            ("MAX_INDEX_WORK", "index_work", "registry indexing exceeds pre-index budget"),
            ("MAX_ANALYZED_UNIT_WORK", "analyzed_unit_work", "analyzed-unit loop work"),
            ("MAX_COMMON_COMPLETERS", "common_completer_work", "common-completer work"),
            ("MAX_SCHEDULE_WORK", "schedule_work", "schedule work"),
            ("MAX_CLONE_WORK", "clone_work", "clone/lesion work"),
            ("MAX_LESION_WORK", "lesion_work", "structural/sequence lesion work"),
            ("MAX_PATHOLOGY_WORK", "pathology_work", "pathology work"),
            ("MAX_TERMINAL_WORK", "terminal_work", "terminal disposition work"),
            ("MAX_ORGAN_TISSUE_WORK", "organ_tissue_work", "organ/tissue work"),
        )
        budget = self.report["resource_usage"]["budget"]
        for cap_name, budget_key, message in work_specs:
            limit = budget[budget_key]
            with self.subTest(cap=cap_name, mode="exact"):
                with mock.patch.object(empirical, cap_name, limit):
                    self.assert_eligible(copy.deepcopy(self.animal))
            with self.subTest(cap=cap_name, mode="minus-one"):
                with mock.patch.object(empirical, cap_name, limit - 1):
                    with self.assertRaisesRegex(ValueError, message):
                        assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))
        graph_limit = budget["graph_work"]
        with self.subTest(cap="MAX_GRAPH_WORK", mode="exact"):
            with mock.patch.object(empirical, "MAX_GRAPH_WORK", graph_limit):
                self.assert_eligible(copy.deepcopy(self.animal))
        with self.subTest(cap="MAX_GRAPH_WORK", mode="minus-one"):
            with mock.patch.object(empirical, "MAX_GRAPH_WORK", graph_limit - 1):
                with self.assertRaisesRegex(ValueError, "independence graph exceeds pre-traversal budget"):
                    assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))

        document = self.animal
        max_per_unit: dict[str, int] = {}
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
            (
                "MAX_SCHEDULE_ASSESSMENTS",
                max(len(item["schedule"]) for item in document["requirements"]),
                "schedule must contain",
            ),
            (
                "MAX_ORGAN_TISSUE_IDS",
                len(document["research_scope"]["pathology_scope"]["organ_tissue_ids"]),
                "organ_tissue_ids exceeds",
            ),
            (
                "MAX_LATE_RISK_SETS",
                len(document["cessation_design"]["late_surveillance"]["late_risk_sets"]),
                "late_risk_sets exceeds",
            ),
        )
        for cap_name, limit, message in exact_registry_limits:
            with self.subTest(cap=cap_name, mode="exact"):
                with mock.patch.object(empirical, cap_name, limit):
                    self.assert_eligible(copy.deepcopy(self.animal))
            with self.subTest(cap=cap_name, mode="minus-one"):
                with mock.patch.object(empirical, cap_name, limit - 1):
                    with self.assertRaisesRegex(ValueError, message):
                        assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))

        for cap_name in (
            "MAX_REQUIRED_COMBINATIONS", "MAX_CANDIDATE_SCOPES", "MAX_INDEX_WORK",
            "MAX_ANALYZED_UNIT_WORK", "MAX_COMMON_COMPLETERS", "MAX_SCHEDULE_WORK",
            "MAX_CLONE_WORK", "MAX_LESION_WORK", "MAX_PATHOLOGY_WORK", "MAX_TERMINAL_WORK",
            "MAX_ORGAN_TISSUE_WORK", "MAX_GRAPH_WORK",
        ):
            with self.subTest(cap=cap_name, mode="pre-materialization"):
                with mock.patch.object(empirical, cap_name, 1), mock.patch.object(
                    empirical, "_observation_issues", side_effect=AssertionError("observation expansion should not run")
                ):
                    with self.assertRaises(ValueError):
                        assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))

        broken = copy.deepcopy(self.animal)
        broken["observations"] = [
            item for item in broken["observations"] if item["domain"] != D1
        ]
        broken_report = assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(broken))
        reason_count = broken_report["resource_usage"]["budget"]["blocking_reasons"]
        self.assertGreater(reason_count, 0)
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", reason_count):
            self.assertEqual(
                "none",
                assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(broken))[
                    "research_completeness"
                ]["maximum_positive_claim"],
            )
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", reason_count - 1):
            with self.assertRaisesRegex(ValueError, "blocking reasons exceed"):
                assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(broken))
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 2):
            truncated = assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(broken))
        summary = truncated["domain_summaries"][D1]
        self.assertGreater(summary["gap_count"], 2)
        self.assertTrue(summary["gaps_truncated"])
        self.assertEqual(2, len(summary["gaps"]))


class GenomicInstabilityCliTests(unittest.TestCase):
    def setUp(self):
        self.environment = dict(
            os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING="utf-8"
        )
        self.command = [
            sys.executable, "-B", "-m", "baseevidence.cli",
            "assess-genomic-instability-oncogenic-evidence", "--dataset", str(EXAMPLE_PATH),
        ]
        self.expected = encode_genomic_instability_oncogenic_empirical(
            assess_genomic_instability_oncogenic_empirical_input(
                load_genomic_instability_oncogenic_empirical_input(EXAMPLE_PATH)
            )
        )

    def assert_no_traceback(self, stderr_bytes):
        self.assertNotIn(b"Traceback", stderr_bytes)

    def test_cli_stdout_out_identity_no_clobber_and_dangling_symlink(self):
        direct = subprocess.run(
            self.command, env=self.environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False
        )
        self.assertEqual(0, direct.returncode, direct.stderr.decode("utf-8", "replace"))
        self.assert_no_traceback(direct.stderr)
        self.assertEqual(self.expected, direct.stdout)
        parsed = json.loads(direct.stdout.decode("utf-8"))
        self.assertEqual("none", parsed["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("not_assessed", parsed["research_completeness"]["evidence_status"])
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

    def test_cli_race_winner_and_malformed_input_no_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "raced.json"
            winner = b"SYNTHETIC TEST-ONLY concurrent race winner"
            real_write = cli_module._write_exclusive

            def racing_write(path, data):
                real_write(path, data)
                target.write_bytes(winner)

            captured_stdout = io.StringIO()
            captured_stderr = io.StringIO()
            with mock.patch.object(cli_module, "_write_exclusive", side_effect=racing_write), \
                    redirect_stdout(captured_stdout), redirect_stderr(captured_stderr):
                with self.assertRaises(SystemExit) as caught:
                    main([
                        "assess-genomic-instability-oncogenic-evidence",
                        "--dataset", str(EXAMPLE_PATH), "--out", str(target),
                    ])
            self.assertEqual(2, caught.exception.code)
            self.assertEqual("", captured_stdout.getvalue())
            self.assertNotIn("Traceback", captured_stderr.getvalue())
            self.assertEqual(winner, target.read_bytes())
            self.assertFalse(any(
                item.name.startswith(f".{target.name}.tmp-") for item in root.iterdir()
            ))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            malformed = root / "malformed.json"
            malformed.write_bytes(b"{")
            target = root / "malformed-output.json"
            run = subprocess.run(
                [
                    sys.executable, "-B", "-m", "baseevidence.cli",
                    "assess-genomic-instability-oncogenic-evidence",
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
                    "assess-genomic-instability-oncogenic-evidence", "--dataset", str(malformed),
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
                    "assess-genomic-instability-oncogenic-evidence", "--dataset", str(dangling_dataset),
                ],
                env=self.environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(2, dangling_run.returncode)
            self.assertEqual(b"", dangling_run.stdout)
            self.assert_no_traceback(dangling_run.stderr)


class GenomicInstabilityScientificAuditRemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()
        cls.human_observational = measured_human_observational_document()
        cls.persistent = measured_animal_document(exposures_persistent=True)

    def assert_eligible(self, document):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        return report

    def assert_domain_blocked(self, document, domain, code):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("insufficient", report["research_completeness"]["evidence_status"])
        gate = report["evidence_gates"][domain]
        self.assertEqual("insufficient", gate["evidence_status"], domain)
        self.assertFalse(gate["gate_passed_for_research_evidence"], domain)
        self.assertIn(code, gate["blocking_codes"], gate["blocking_codes"])
        return report

    @staticmethod
    def requirement(document, domain, role, arm_id=None, stratum_id=None):
        return next(
            item for item in document["requirements"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
            and (stratum_id is None or item["stratum_id"] == stratum_id)
        )

    @staticmethod
    def assay_for(document, requirement):
        return next(item for item in document["assays"] if item["assay_id"] == requirement["assay_id"])

    @staticmethod
    def observation(document, domain, role, arm_id=None, unit_id=None, time=None):
        return next(
            item for item in document["observations"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
            and (unit_id is None or item["unit_id"] == unit_id)
            and (time is None or item["scheduled_time"] == Decimal(time))
        )

    def test_d1_d6_persistence_and_edit_vector_activity_agreement(self):
        report = self.assert_eligible(copy.deepcopy(self.animal))
        d1_down = self.observation(self.animal, D1, "downstream_clone_lesion_persistence", arm_id="TEST-ARM-IDX")
        d6_lesion = self.observation(self.animal, D6, "lesion_clone_persistence", arm_id="TEST-ARM-IDX")
        self.assertEqual((Decimal(4), Decimal(4)), (d1_down["scheduled_time"], d6_lesion["scheduled_time"]))
        self.assertEqual("persistent", d6_lesion["clone_persistence_state"])
        control_d6_edit = self.observation(self.animal, D6, "edit_persistence", arm_id="TEST-ARM-CTL")
        self.assertEqual("absent", control_d6_edit["persistence_state"])

        document = copy.deepcopy(self.animal)
        for observation in document["observations"]:
            if (
                observation["domain"] == D6 and observation["role"] == "lesion_clone_persistence"
                and observation["arm_id"] == "TEST-ARM-IDX"
            ):
                observation["clone_persistence_state"] = "absent"
                observation["lesion_persistence_state"] = "absent"
        self.assert_domain_blocked(document, D1, "d1_d6_persistence_mismatch")

        document = copy.deepcopy(self.animal)
        target = self.observation(document, D1, "downstream_clone_lesion_persistence", arm_id="TEST-ARM-IDX")
        target.update(
            detection_status="negative",
            persistence_state="absent",
            native_text=f"{TEST_ONLY} downstream persistence falsely absent while D6 persists.",
        )
        self.assert_domain_blocked(document, D1, "d1_d6_persistence_mismatch")

        document = copy.deepcopy(self.animal)
        document["cessation_design"]["edit_persistence"]["state"] = "cleared"
        document["cessation_design"]["edit_persistence"]["persistent_unit_ids"] = []
        for observation in document["observations"]:
            if (
                observation["domain"] == D6 and observation["role"] == "edit_persistence"
                and observation["arm_id"] == "TEST-ARM-IDX"
            ):
                observation["persistence_state"] = "cleared"
        self.assert_eligible(document)

        document = copy.deepcopy(self.animal)
        target = self.observation(document, D1, "edit_persistence", arm_id="TEST-ARM-IDX")
        target.update(
            detection_status="negative",
            persistence_state="absent",
            native_text=f"{TEST_ONLY} D1 edit persistence falsely absent.",
        )
        self.assert_domain_blocked(document, D1, "d1_d6_edit_persistence_mismatch")

        document = copy.deepcopy(self.persistent)
        target = self.observation(document, D1, "vector_genome_presence", arm_id="TEST-ARM-IDX")
        target.update(
            detection_status="negative",
            persistence_state="absent",
            native_text=f"{TEST_ONLY} D1 vector genome falsely absent while D6 persists.",
        )
        self.assert_domain_blocked(document, D1, "d1_d6_vector_persistence_mismatch")

        document = copy.deepcopy(self.animal)
        document["cessation_design"]["activity_clearance"]["editor_state"] = "persistent"
        document["cessation_design"]["activity_clearance"]["editor_clearance_time"] = None
        activity = self.observation(document, D6, "editor_and_vector_activity_clearance", arm_id="TEST-ARM-IDX")
        activity["editor_activity_state"] = "persistent"
        d1_editor = self.observation(document, D1, "editor_biological_activity", arm_id="TEST-ARM-IDX")
        d1_editor.update(
            detection_status="negative",
            persistence_state="absent",
            native_text=f"{TEST_ONLY} D1 editor activity falsely absent while D6 persists.",
        )
        self.assert_domain_blocked(document, D1, "d1_d6_activity_state_mismatch")
        self.assertTrue(report["cessation_summary"]["persistent_vector_or_activity_is_not_cessation"])

    def test_d1_genomic_roles_require_substantive_genomic_assays(self):
        report = self.assert_eligible(copy.deepcopy(self.animal))
        for role in sorted(empirical.D1_GENOMIC_ROLES):
            assay = self.assay_for(report, self.requirement(report, D1, role, arm_id="TEST-ARM-IDX"))
            self.assertNotEqual("not_applicable", assay["method_class"], role)
            self.assertIn(assay["assay_scope"], {"targeted", "genome_wide"}, role)
            self.assertIn(assay["cellular_resolution"], {"bulk", "single_cell"}, role)
            for field in ("mechanism", "callable_scope", "tissue_or_cell_type", "genome_build", "reference_accession", "coordinate_scope"):
                self.assertIsNotNone(assay[field], (role, field))
            self.assertIsNotNone(assay["callable_quantity"], role)
            self.assertIsNotNone(assay["depth"], role)

        cases = (
            ("integration_presence", "method_class", "not_applicable", "d1_genomic_method_incompatible"),
            ("baseline_somatic_mutation", "method_class", "not_applicable", "d1_genomic_method_incompatible"),
            ("baseline_somatic_mutation", "method_class", "pathology_review", "d1_genomic_method_incompatible"),
            ("integration_presence", "callable_scope", None, "genomic_assay_field_missing"),
            ("baseline_somatic_mutation", "depth", None, "genomic_assay_field_missing"),
            ("baseline_somatic_mutation", "callable_quantity", None, "genomic_assay_field_missing"),
            ("integration_presence", "mechanism", None, "genomic_assay_field_missing"),
            ("baseline_somatic_mutation", "tissue_or_cell_type", None, "genomic_assay_field_missing"),
            ("baseline_somatic_mutation", "genome_build", "WRONG-build", "genomic_reference_scope_mismatch"),
            ("integration_presence", "assay_scope", "not_applicable", "genomic_assay_scope_invalid"),
            ("integration_presence", "cellular_resolution", "not_applicable", "genomic_resolution_invalid"),
            ("integration_presence", "lod", None, "assay_sensitivity_lod_missing"),
            ("administration_and_index_exposure", "method_class", "not_applicable", "d1_assay_method_incompatible"),
            ("baseline_pre_existing_lesions", "method_class", "flow_cytometry", "d1_assay_method_incompatible"),
        )
        for role, field, value, code in cases:
            with self.subTest(role=role, field=field, value=value):
                document = copy.deepcopy(self.animal)
                requirement = self.requirement(document, D1, role, arm_id="TEST-ARM-IDX")
                self.assay_for(document, requirement)[field] = value
                self.assert_domain_blocked(document, D1, code)

    def test_d2_d3_method_compatibility_and_aneuploidy_scope(self):
        report = self.assert_eligible(copy.deepcopy(self.animal))
        aneuploidy_assay = self.assay_for(report, self.requirement(report, D2, "aneuploidy", arm_id="TEST-ARM-IDX"))
        self.assertEqual("whole_genome_sequencing", aneuploidy_assay["method_class"])
        self.assertEqual("genome_wide", aneuploidy_assay["assay_scope"])
        self.assertTrue(aneuploidy_assay["genome_wide_coverage"])
        translocation_assay = self.assay_for(
            report, self.requirement(report, D2, "intrachromosomal_translocation", arm_id="TEST-ARM-IDX")
        )
        self.assertEqual("targeted_capture", translocation_assay["method_class"])
        self.assertEqual("targeted", translocation_assay["assay_scope"])

        for method in ("pathology_review", "immunohistochemistry", "flow_cytometry"):
            with self.subTest(domain="D3", method=method):
                document = copy.deepcopy(self.animal)
                requirement = self.requirement(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX")
                self.assay_for(document, requirement)["method_class"] = method
                self.assert_domain_blocked(document, D3, "d3_sequence_method_incompatible")
            with self.subTest(domain="D2", method=method):
                document = copy.deepcopy(self.animal)
                requirement = self.requirement(document, D2, "aneuploidy", arm_id="TEST-ARM-IDX")
                self.assay_for(document, requirement)["method_class"] = method
                self.assert_domain_blocked(document, D2, "d2_genomic_method_incompatible")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D2, "aneuploidy", arm_id="TEST-ARM-IDX")
        assay = self.assay_for(document, requirement)
        assay["assay_scope"] = "targeted"
        assay["genome_wide_coverage"] = False
        self.assert_domain_blocked(document, D2, "d2_genome_wide_coverage_required")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D2, "intrachromosomal_translocation", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["method_class"] = "short_amplicon"
        self.assert_domain_blocked(document, D2, "d2_genomic_method_incompatible")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D3, "variant_nomination_scope", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["method_class"] = "pathology_review"
        self.assert_domain_blocked(document, D3, "d3_sequence_method_incompatible")

    def test_d3_event_identity_unit_scope_and_baseline_prevalence_bidirectional(self):
        document = copy.deepcopy(self.animal)
        first = self.observation(document, D3, "intended_on_target_edit", unit_id="TEST-U-IDX-1")
        second = self.observation(document, D3, "off_target_snv_indel", unit_id="TEST-U-IDX-1")
        second["event_id"] = first["event_id"]
        self.assert_domain_blocked(document, D3, "d3_event_identity_class_role_conflict")

        document = copy.deepcopy(self.animal)
        first = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX", unit_id="TEST-U-IDX-1")
        second = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-CTL", unit_id="TEST-U-CTL-1")
        second["event_id"] = first["event_id"]
        self.assert_domain_blocked(document, D3, "d3_event_identity_reused_across_units")

        document = copy.deepcopy(self.animal)
        first = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX", unit_id="TEST-U-IDX-1")
        second = self.observation(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX", unit_id="TEST-U-IDX-2")
        second["event_id"] = first["event_id"]
        self.assert_domain_blocked(document, D3, "d3_event_identity_reused_across_units")

        document = copy.deepcopy(self.animal)
        baseline = self.observation(document, D1, "baseline_somatic_mutation", arm_id="TEST-ARM-IDX", time=0)
        baseline["baseline_prevalence_status"] = "present"
        baseline["detection_status"] = "assessed"
        baseline["native_text"] = f"{TEST_ONLY} invented baseline assessed with present prevalence."
        self.assert_domain_blocked(document, D1, "baseline_prevalence_mismatch")

        for detection, prevalence in (
            ("assessed", "absent"),
            ("positive", "absent"),
            ("negative", "present"),
        ):
            with self.subTest(detection=detection, prevalence=prevalence):
                document = copy.deepcopy(self.animal)
                baseline = self.observation(document, D1, "baseline_somatic_mutation", arm_id="TEST-ARM-IDX", time=0)
                baseline["baseline_prevalence_status"] = prevalence
                baseline["detection_status"] = detection
                if detection == "negative":
                    baseline["native_text"] = f"{TEST_ONLY} negative baseline with present prevalence mismatch."
                else:
                    baseline["native_text"] = f"{TEST_ONLY} baseline prevalence mismatch."
                self.assert_domain_blocked(document, D1, "baseline_prevalence_mismatch")

        self.assert_eligible(copy.deepcopy(self.animal))

    def test_human_observational_reference_blinding_and_nonincident_designs(self):
        report = self.assert_eligible(copy.deepcopy(self.human_observational))
        control_arm = next(item for item in report["arms"] if item["exposure_group"] == "control")
        self.assertEqual("unexposed_reference", control_arm["control_kind"])
        self.assertEqual([], control_arm["dosed_unit_ids"])
        self.assertTrue(all(arm["allocation_blinding_declared"] is False for arm in report["arms"]))

        document = copy.deepcopy(self.human_observational)
        control = next(item for item in document["arms"] if item["exposure_group"] == "control")
        control["dosed_unit_ids"] = list(control["allocated_unit_ids"])
        self.assert_domain_blocked(document, D1, "observational_unexposed_reference_dosed")

        document = copy.deepcopy(self.human_observational)
        for arm in document["arms"]:
            arm["allocation_blinding_declared"] = True
        self.assert_domain_blocked(document, D1, "observational_allocation_blinding_declared")

        for design_type in (
            "nested_case_control",
            "self_controlled_case_series",
            "other_declared_native_observational",
        ):
            with self.subTest(design_type=design_type):
                document = copy.deepcopy(self.human_observational)
                document["observational_design"]["design_type"] = design_type
                document["observational_design"]["new_user_or_incident"] = True
                document["observational_design"]["exposure_user_status"] = "new_user"
                self.assert_domain_blocked(document, D1, "observational_new_user_design_contradiction")
        self.assertIn("nested_case_control", empirical.INCIDENT_EXPLICIT_NON_INCIDENT_DESIGNS)
        self.assertIn("self_controlled_case_series", empirical.INCIDENT_EXPLICIT_NON_INCIDENT_DESIGNS)
        self.assertIn("other_declared_native_observational", empirical.INCIDENT_EXPLICIT_NON_INCIDENT_DESIGNS)


class GenomicInstabilityScientificAuditD4D6RemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()
        cls.human_observational = measured_human_observational_document()
        cls.human_interventional = measured_human_interventional_document()

    def assert_eligible(self, document):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        return report

    def assert_domain_blocked(self, document, domain, code):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("insufficient", report["research_completeness"]["evidence_status"])
        gate = report["evidence_gates"][domain]
        self.assertEqual("insufficient", gate["evidence_status"], domain)
        self.assertFalse(gate["gate_passed_for_research_evidence"], domain)
        self.assertIn(code, gate["blocking_codes"], gate["blocking_codes"])
        return report

    @staticmethod
    def observation(document, domain, role, arm_id=None, unit_id=None, time=None):
        return next(
            item for item in document["observations"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
            and (unit_id is None or item["unit_id"] == unit_id)
            and (time is None or item["scheduled_time"] == Decimal(time))
        )

    def test_d5_non_neoplastic_unclassified_and_organism_incidence_consistency(self):
        report = self.assert_eligible(copy.deepcopy(self.animal))
        self.assertTrue(report["domain_summaries"][D5]["neoplasia_positive_record_ids"])
        self.assertFalse(report["domain_summaries"][D5]["non_neoplastic_record_ids"])
        self.assertFalse(report["domain_summaries"][D5]["unclassified_record_ids"])

        for value in ("hyperplasia", "unclassified"):
            with self.subTest(positive_non_neoplastic=value):
                document = copy.deepcopy(self.animal)
                for role in (
                    "incident_neoplasia_incidence", "organ_examined_incidence",
                    "multiplicity_latency", "metastasis_and_cause",
                ):
                    observation = self.observation(document, D5, role, arm_id="TEST-ARM-IDX")
                    observation["lesion_behaviour"] = value
                self.assert_domain_blocked(
                    document, D5, "d5_non_neoplastic_or_unclassified_not_neoplasia_positive"
                )

        for value, summary_key in (
            ("hyperplasia", "non_neoplastic_record_ids"),
            ("unclassified", "unclassified_record_ids"),
        ):
            with self.subTest(negative_non_neoplastic=value):
                document = copy.deepcopy(self.animal)
                control_ids = []
                for role in (
                    "incident_neoplasia_incidence", "organ_examined_incidence",
                    "multiplicity_latency", "metastasis_and_cause",
                ):
                    observation = self.observation(document, D5, role, arm_id="TEST-ARM-CTL")
                    observation.update(
                        detection_status="negative",
                        pathology_confirmation_status="confirmed_negative",
                        organism_incidence_status="negative",
                        lesion_behaviour=value,
                        lesion_relation="not_applicable",
                        native_text=f"{TEST_ONLY} negative neoplasia with {value} finding.",
                    )
                    if role == "multiplicity_latency":
                        observation["lesion_multiplicity"] = 0
                        observation["latency_time"] = None
                    if role == "metastasis_and_cause":
                        observation["metastasis_present"] = False
                    if role == "organ_examined_incidence":
                        observation["organ_examined"] = True
                    control_ids.append(observation["observation_id"])
                report = self.assert_eligible(document)
                summary = report["domain_summaries"][D5]
                self.assertTrue(set(control_ids).issubset(summary[summary_key]))
                self.assertTrue(set(control_ids).isdisjoint(summary["neoplasia_positive_record_ids"]))
                self.assertGreater(summary["lesion_behaviour_counts"].get(value, 0), 0)

        for role in ("multiplicity_latency", "metastasis_and_cause"):
            with self.subTest(organism_incidence_role=role):
                document = copy.deepcopy(self.animal)
                observation = self.observation(document, D5, role, arm_id="TEST-ARM-CTL")
                observation["organism_incidence_status"] = "positive"
                self.assert_domain_blocked(document, D5, "organism_incidence_multiplicity_mismatch")

    def test_d5_d6_neoplasia_consistency_and_progression_linkage(self):
        report = self.assert_eligible(copy.deepcopy(self.animal))
        self.assertTrue(report["domain_summaries"][D5]["neoplasia_positive_record_ids"])
        self.assertEqual(2, report["domain_summaries"][D6]["late_event_type_counts"].get("new_primary", 0))

        document = copy.deepcopy(self.animal)
        d6_positive = self.observation(
            document, D6, "late_surveillance_ascertainment", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", time=8,
        )
        d6_positive.update(
            detection_status="negative",
            late_event_type="none",
            native_text=f"{TEST_ONLY} D6 falsely negative while D5 neoplasia is positive.",
        )
        report = self.assert_domain_blocked(document, D5, "d5_d6_neoplasia_mismatch")
        self.assertIn("d5_d6_neoplasia_mismatch", report["evidence_gates"][D6]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        control_late = self.observation(
            document, D6, "late_surveillance_ascertainment", arm_id="TEST-ARM-CTL",
            unit_id="TEST-U-CTL-1", time=8,
        )
        control_late.update(
            detection_status="positive",
            late_event_type="new_primary",
            native_text=f"{TEST_ONLY} D6 positive neoplasm without D5 pathology confirmation.",
        )
        self.assert_domain_blocked(document, D6, "d6_late_neoplasm_confirmation_missing")

        document = copy.deepcopy(self.animal)
        progression = self.observation(
            document, D6, "late_surveillance_ascertainment", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", time=8,
        )
        progression.update(
            late_event_type="progression",
            detection_status="positive",
            native_text=f"{TEST_ONLY} late progression without index linkage.",
            index_linkage_status="not_applicable",
        )
        self.assert_domain_blocked(document, D6, "late_event_index_linkage_missing")

        progression["index_linkage_status"] = "linked"
        progression["index_linkage_id"] = "TEST-index-link-progression"
        report = self.assert_eligible(document)
        self.assertEqual(1, report["domain_summaries"][D6]["late_event_type_counts"].get("progression", 0))

    def test_d4_expansion_monotonicity_clone_scope_and_vaf_consistency(self):
        self.assert_eligible(copy.deepcopy(self.animal))

        for later_vaf in (Decimal("0.04"), Decimal("0.05")):
            with self.subTest(expansion_later_vaf=later_vaf):
                document = copy.deepcopy(self.animal)
                later = self.observation(
                    document, D4, "longitudinal_clone_expansion", arm_id="TEST-ARM-IDX",
                    unit_id="TEST-U-IDX-1", time=4,
                )
                later["vaf"] = later_vaf
                later["native_value"] = later_vaf
                self.assert_domain_blocked(document, D4, "expansion_vaf_not_increasing")

        document = copy.deepcopy(self.animal)
        later = self.observation(
            document, D4, "longitudinal_clone_expansion", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", time=4,
        )
        later["clone_edited_state"] = "edited"
        self.assert_domain_blocked(document, D4, "expansion_clone_edited_state_changed")

        document = copy.deepcopy(self.animal)
        later = self.observation(
            document, D4, "longitudinal_clone_expansion", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", time=4,
        )
        later["clone_identity_basis"] = "inferred"
        self.assert_domain_blocked(document, D4, "expansion_clone_identity_changed")

        document = copy.deepcopy(self.animal)
        shared_clone_id = self.observation(
            document, D4, "longitudinal_clone_expansion", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", time=2,
        )["clone_id"]
        for observation in document["observations"]:
            if observation["domain"] == D4 and observation["role"] == "longitudinal_clone_expansion":
                observation["clone_id"] = shared_clone_id
        self.assert_domain_blocked(document, D4, "d4_clone_identity_reused_across_units")

        vaf_mutations = (
            (Decimal("0"), Decimal("0.2"), "vaf_positive_requires_positive_value"),
            (Decimal("0.2"), Decimal("0.8"), "vaf_native_value_mismatch"),
            (Decimal("0.0005"), Decimal("0.0005"), "vaf_below_lod"),
        )
        for vaf, native_value, code in vaf_mutations:
            with self.subTest(vaf=vaf, native_value=native_value):
                document = copy.deepcopy(self.animal)
                observation = self.observation(
                    document, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX",
                )
                observation["vaf"] = vaf
                observation["native_value"] = native_value
                self.assert_domain_blocked(document, D4, code)

    def test_d5_multi_organ_exclusions_d6_per_organ_and_ghost_risk_sets(self):
        document = copy.deepcopy(self.animal)
        document["research_scope"]["pathology_scope"]["organ_tissue_ids"] = ["TEST-organ-1", "TEST-organ-2"]
        report = self.assert_domain_blocked(document, D5, "d5_organ_coverage_missing")
        self.assertIn("late_per_organ_coverage_conservation", report["evidence_gates"][D6]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        document["research_scope"]["pathology_scope"]["organ_tissue_ids"] = ["TEST-organ-1", "TEST-organ-2"]
        document["research_scope"]["pathology_scope"]["organ_tissue_exclusions"] = {
            "TEST-organ-2": f"{TEST_ONLY} typed per-organ exclusion rationale for this scope.",
        }
        report = self.assert_eligible(document)
        self.assertIn("TEST-organ-2", report["research_scope"]["pathology_scope"]["organ_tissue_exclusions"])

        document = copy.deepcopy(self.animal)
        risk_set = next(
            item for item in document["cessation_design"]["late_surveillance"]["late_risk_sets"]
            if item["arm_id"] == "TEST-ARM-CTL"
        )
        risk_set["per_organ_covered_unit_ids"] = {"TEST-organ-1": []}
        self.assert_domain_blocked(document, D6, "late_per_organ_at_risk_erased")

        document = copy.deepcopy(self.animal)
        risk_set = next(
            item for item in document["cessation_design"]["late_surveillance"]["late_risk_sets"]
            if item["arm_id"] == "TEST-ARM-CTL"
        )
        ghost = copy.deepcopy(risk_set)
        ghost["arm_id"] = "TEST-ARM-GHOST"
        document["cessation_design"]["late_surveillance"]["late_risk_sets"].append(ghost)
        self.assert_domain_blocked(document, D6, "late_risk_set_ghost_arm")

    def test_d5_pathology_source_and_terminal_binding(self):
        self.assert_eligible(copy.deepcopy(self.animal))
        self.assert_eligible(copy.deepcopy(self.human_observational))
        self.assert_eligible(copy.deepcopy(self.human_interventional))

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-IDX")
        observation["ascertainment_source"] = "clinical"
        self.assert_domain_blocked(document, D5, "d5_pathology_source_required")

        document = copy.deepcopy(self.human_interventional)
        observation = self.observation(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-IDX")
        observation["ascertainment_source"] = "clinical"
        self.assert_domain_blocked(document, D5, "d5_pathology_source_required")

        document = copy.deepcopy(self.animal)
        baseline = self.observation(document, D5, "baseline_prevalent_neoplasia", arm_id="TEST-ARM-IDX")
        baseline["ascertainment_source"] = "scheduled_necropsy"
        self.assert_domain_blocked(document, D5, "d5_terminal_binding_mismatch")

        document = copy.deepcopy(self.human_observational)
        observation = self.observation(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-IDX")
        observation["ascertainment_source"] = "autopsy"
        self.assert_domain_blocked(document, D5, "d5_terminal_binding_mismatch")


class GenomicInstabilitySecurityRemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()
        cls.report = assess_genomic_instability_oncogenic_empirical_input(cls.animal)

    def assert_eligible(self, document):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        return report

    def test_output_preflight_separation_and_unmocked_exact_output_cap(self):
        encoded = encode_genomic_instability_oncogenic_empirical(self.report)
        estimate = empirical._preflight_serialized_ceiling(self.animal)
        self.assertGreater(estimate, len(encoded))
        self.assertLessEqual(estimate, empirical.MAX_PREFLIGHT_ALLOCATION_ESTIMATE)
        exact_cap = len(encoded)
        for _ in range(5):
            with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", exact_cap):
                candidate_report = assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))
                candidate = encode_genomic_instability_oncogenic_empirical(candidate_report)
            if len(candidate) == exact_cap:
                break
            exact_cap = len(candidate)
        self.assertEqual(exact_cap, len(candidate))
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", exact_cap):
            exact_report = assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))
            self.assertEqual(exact_cap, len(encode_genomic_instability_oncogenic_empirical(exact_report)))
            self.assertEqual(exact_cap, exact_report["resource_usage"]["limits"]["max_output_bytes"])
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", exact_cap - 1):
            short_report = assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))
            with self.assertRaisesRegex(ValueError, "plus newline"):
                encode_genomic_instability_oncogenic_empirical(short_report)
        with mock.patch.object(empirical, "MAX_PREFLIGHT_ALLOCATION_ESTIMATE", estimate):
            self.assert_eligible(copy.deepcopy(self.animal))
        with mock.patch.object(empirical, "MAX_PREFLIGHT_ALLOCATION_ESTIMATE", estimate - 1):
            with self.assertRaisesRegex(ValueError, "preflight allocation estimate"):
                assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))

        large = measured_animal_document(units_per_arm=8)
        large_estimate = empirical._preflight_serialized_ceiling(large)
        self.assertGreater(large_estimate, empirical.MAX_OUTPUT_BYTES)
        self.assertLessEqual(large_estimate, empirical.MAX_PREFLIGHT_ALLOCATION_ESTIMATE)
        large_report = self.assert_eligible(large)
        self.assertGreater(len(large_report["observations"]), 500)
        large_encoded = encode_genomic_instability_oncogenic_empirical(large_report)
        self.assertLess(len(large_encoded), empirical.MAX_OUTPUT_BYTES)
        self.assertGreater(len(large_encoded), 1_000_000)

    def test_independent_index_graph_analyzed_budgets_and_graph_precharge(self):
        budget = self.report["resource_usage"]["budget"]
        self.assertGreater(budget["graph_work"], 0)
        self.assertGreater(budget["index_work"], 0)
        self.assertGreater(budget["analyzed_unit_work"], 0)
        arm_by_id = {arm["arm_id"]: arm for arm in self.animal["arms"]}
        expected_analyzed_work = sum(len(arm["analyzed_unit_ids"]) for arm in self.animal["arms"])
        for requirement in self.animal["requirements"]:
            arm = arm_by_id[requirement["arm_id"]]
            if requirement["domain"] == D4 and requirement["role"] == "longitudinal_clone_expansion":
                expected_analyzed_work += len(arm["analyzed_unit_ids"])
            elif requirement["domain"] == D5 and requirement["role"] == "organ_examined_incidence":
                expected_analyzed_work += len(arm["analyzed_unit_ids"]) * len(requirement["schedule"])
        self.assertEqual(expected_analyzed_work, budget["analyzed_unit_work"])

        for cap_name, budget_key, message in (
            ("MAX_INDEX_WORK", "index_work", "registry indexing exceeds pre-index budget"),
            ("MAX_GRAPH_WORK", "graph_work", "independence graph exceeds pre-traversal budget"),
            ("MAX_ANALYZED_UNIT_WORK", "analyzed_unit_work", "analyzed-unit loop work"),
        ):
            limit = budget[budget_key]
            with self.subTest(cap=cap_name, mode="exact"):
                with mock.patch.object(empirical, cap_name, limit):
                    self.assert_eligible(copy.deepcopy(self.animal))
            with self.subTest(cap=cap_name, mode="minus-one"):
                with mock.patch.object(empirical, cap_name, limit - 1):
                    with self.assertRaisesRegex(ValueError, message):
                        assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))
            with self.subTest(cap=cap_name, mode="pre-materialization"):
                with mock.patch.object(empirical, cap_name, 1), mock.patch.object(
                    empirical, "_observation_issues", side_effect=AssertionError("observation expansion should not run")
                ):
                    with self.assertRaisesRegex(
                        ValueError,
                        "registry indexing exceeds pre-index budget"
                        if cap_name == "MAX_INDEX_WORK"
                        else (
                            "analyzed-unit loop work exceeds pre-materialization budget"
                            if cap_name == "MAX_ANALYZED_UNIT_WORK"
                            else "independence graph exceeds pre-traversal budget"
                        ),
                    ):
                        assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(self.animal))

    def test_surrogate_pair_scalar_bounds_and_direct_encoding_errors(self):
        raw_emoji = '"\U0001F600"'.encode("utf-8")
        escaped_emoji = b'"\\ud83d\\ude00"'
        with mock.patch.object(empirical, "MAX_JSON_STRING_CHARS", 1):
            self.assertEqual("😀", empirical._bounded_json_loads(raw_emoji))
            self.assertEqual("😀", empirical._bounded_json_loads(escaped_emoji))
            with self.assertRaisesRegex(ValueError, "decoded string exceeds 1"):
                empirical._bounded_json_loads('"\U0001F600\U0001F600"'.encode("utf-8"))
            with self.assertRaisesRegex(ValueError, "decoded string exceeds 1"):
                empirical._bounded_json_loads(b'"\\ud83d\\ude00\\ud83d\\ude00"')
        with mock.patch.object(empirical, "MAX_JSON_KEY_CHARS", 1):
            self.assertEqual({"😀": 1}, empirical._bounded_json_loads(b'{"\\ud83d\\ude00":1}'))
        for value in ({"a": "\ud800"}, {"\ud800": "a"}, ["ok", "\udfff"], "\ud800", {1: "x"}):
            with self.subTest(value=value):
                with self.assertRaises(ValueError) as caught:
                    empirical._canonical_json(value)
                self.assertIs(type(caught.exception), ValueError)
        with self.assertRaises(ValueError) as caught:
            empirical._emit_canonical({"a": "\ud800"}, empirical._CanonicalSizeWriter(1000))
        self.assertIs(type(caught.exception), ValueError)
        for value in ({"a": "\ud800"}, {"\ud800": "a"}, {"nested": [{"key": ["\udfff"]}]}):
            with self.subTest(preflight_value=value):
                with self.assertRaises(ValueError) as preflight_error:
                    empirical._preflight_serialized_ceiling(value)
                self.assertIs(type(preflight_error.exception), ValueError)

    def test_orphan_unit_error_selection_is_hashseed_deterministic(self):
        document = measured_animal_document()
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-IDX")
        arm["enrolled_unit_ids"].extend(["TEST-ZZ-orphan", "TEST-AA-orphan"])
        with self.assertRaises(ValueError) as caught:
            assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(document))
        self.assertIn("TEST-AA-orphan", str(caught.exception))
        self.assertNotIn("TEST-ZZ-orphan", str(caught.exception))
        script = (
            "import sys; from baseevidence.genomic_instability_oncogenic_empirical import "
            "assess_genomic_instability_oncogenic_empirical_input, load_genomic_instability_oncogenic_empirical_input; "
            "doc=load_genomic_instability_oncogenic_empirical_input(sys.argv[1]); "
            "\ntry:\n assess_genomic_instability_oncogenic_empirical_input(doc)\n"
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

    def test_cli_post_link_revalidation_failure_cleans_only_created_inode(self):
        real_pass = cli_module._native_verification_pass
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "content-failure.json"
            calls = {"n": 0}

            def corrupting_pass(*args, **kwargs):
                result = real_pass(*args, **kwargs)
                calls["n"] += 1
                if calls["n"] == 1:
                    target.write_bytes(b"corrupted after first verification pass")
                return result

            captured_stdout = io.StringIO()
            captured_stderr = io.StringIO()
            with mock.patch.object(cli_module, "_native_verification_pass", side_effect=corrupting_pass), \
                    redirect_stdout(captured_stdout), redirect_stderr(captured_stderr):
                with self.assertRaises(SystemExit) as caught:
                    main([
                        "assess-genomic-instability-oncogenic-evidence",
                        "--dataset", str(EXAMPLE_PATH), "--out", str(target),
                    ])
            self.assertEqual(2, caught.exception.code)
            self.assertEqual("", captured_stdout.getvalue())
            self.assertNotIn("Traceback", captured_stderr.getvalue())
            self.assertFalse(target.exists())
            self.assertFalse(any(item.name.startswith(f".{target.name}.tmp-") for item in root.iterdir()))

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "racer-replacement.json"
            winner = b"SYNTHETIC TEST-ONLY racer replacement after link"
            calls = {"n": 0}

            def racing_pass(*args, **kwargs):
                result = real_pass(*args, **kwargs)
                calls["n"] += 1
                if calls["n"] == 1:
                    target.unlink()
                    target.write_bytes(winner)
                return result

            captured_stdout = io.StringIO()
            captured_stderr = io.StringIO()
            with mock.patch.object(cli_module, "_native_verification_pass", side_effect=racing_pass), \
                    redirect_stdout(captured_stdout), redirect_stderr(captured_stderr):
                with self.assertRaises(SystemExit) as caught:
                    main([
                        "assess-genomic-instability-oncogenic-evidence",
                        "--dataset", str(EXAMPLE_PATH), "--out", str(target),
                    ])
            self.assertEqual(2, caught.exception.code)
            self.assertEqual("", captured_stdout.getvalue())
            self.assertNotIn("Traceback", captured_stderr.getvalue())
            self.assertEqual(winner, target.read_bytes())
            self.assertFalse(any(item.name.startswith(f".{target.name}.tmp-") for item in root.iterdir()))


class GenomicInstabilitySecondReauditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()

    def assert_eligible(self, document):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        return report

    def assert_domain_blocked(self, document, domain, code):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        gate = report["evidence_gates"][domain]
        self.assertEqual("insufficient", gate["evidence_status"], domain)
        self.assertIn(code, gate["blocking_codes"], gate["blocking_codes"])
        return report

    @staticmethod
    def requirement(document, domain, role, arm_id=None):
        return next(
            item for item in document["requirements"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
        )

    @staticmethod
    def assay_for(document, requirement):
        return next(item for item in document["assays"] if item["assay_id"] == requirement["assay_id"])

    @staticmethod
    def observations(document, domain, role, arm_id=None, unit_id=None, time=None):
        return [
            item for item in document["observations"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
            and (unit_id is None or item["unit_id"] == unit_id)
            and (time is None or item["scheduled_time"] == Decimal(time))
        ]

    def test_multi_organ_positive_fixture_organ_aware_matching(self):
        document = copy.deepcopy(self.animal)
        organs = ["TEST-organ-1", "TEST-organ-2"]
        document["research_scope"]["pathology_scope"]["organ_tissue_ids"] = organs
        for assay in document["assays"]:
            if assay["endpoint_kind"] in empirical.D5_ENDPOINT_KINDS:
                assay["covered_organ_tissue_ids"] = list(organs)
        for risk_set in document["cessation_design"]["late_surveillance"]["late_risk_sets"]:
            allocated = list(risk_set["allocated_unit_ids"])
            risk_set["per_organ_covered_unit_ids"] = {organ: list(allocated) for organ in organs}
        extra = []
        for observation in list(self.observations(document, D5, "organ_examined_incidence")):
            second = copy.deepcopy(observation)
            second["observation_id"] = observation["observation_id"] + "-ORGAN2"
            second["organ_tissue_id"] = "TEST-organ-2"
            second["native_text"] = observation["native_text"] + " organ2"
            extra.append(second)
        document["observations"].extend(extra)
        report = self.assert_eligible(document)
        organ_observations = self.observations(report, D5, "organ_examined_incidence")
        self.assertEqual(8, len(organ_observations))
        self.assertEqual(
            {"TEST-organ-1", "TEST-organ-2"},
            {item["organ_tissue_id"] for item in organ_observations},
        )
        self.assertNotIn("duplicate_record_best_of_n", report["evidence_gates"][D5]["blocking_codes"])
        for row in report["domain_summaries"][D5]["requirement_rows"]:
            if row["role"] == "organ_examined_incidence":
                self.assertTrue(row["complete"])

    def test_d5_relation_d6_event_and_repeated_positive_late_events(self):
        self.assert_eligible(copy.deepcopy(self.animal))

        document = copy.deepcopy(self.animal)
        for role in (
            "incident_neoplasia_incidence", "organ_examined_incidence",
            "multiplicity_latency", "metastasis_and_cause",
        ):
            for observation in self.observations(document, D5, role, arm_id="TEST-ARM-IDX"):
                observation["lesion_relation"] = "metastasis"
                if role == "metastasis_and_cause":
                    observation["metastasis_present"] = True
        report = self.assert_domain_blocked(document, D5, "d5_d6_neoplasia_mismatch")
        self.assertIn("d5_d6_neoplasia_mismatch", report["evidence_gates"][D6]["blocking_codes"])

        for event_type, relation in (
            ("recurrence", "recurrence"),
            ("metastasis", "metastasis"),
            ("persistence", "persistence"),
            ("progression", "primary"),
        ):
            with self.subTest(relation_event=event_type):
                document = copy.deepcopy(self.animal)
                for role in (
                    "incident_neoplasia_incidence", "organ_examined_incidence",
                    "multiplicity_latency", "metastasis_and_cause",
                ):
                    for observation in self.observations(document, D5, role, arm_id="TEST-ARM-IDX"):
                        observation["lesion_relation"] = relation
                        if role == "metastasis_and_cause":
                            observation["metastasis_present"] = relation == "metastasis"
                for late in self.observations(
                    document, D6, "late_surveillance_ascertainment", arm_id="TEST-ARM-IDX", time=8
                ):
                    late.update(
                        late_event_type=event_type,
                        detection_status="positive",
                        index_linkage_status="indeterminate",
                        native_text=f"{TEST_ONLY} positive late {event_type} with indeterminate index linkage.",
                    )
                self.assert_eligible(document)

        document = copy.deepcopy(self.animal)
        for late in self.observations(document, D6, "late_surveillance_ascertainment", time=4):
            if late["arm_id"] == "TEST-ARM-IDX":
                late.update(
                    detection_status="positive",
                    late_event_type="new_primary",
                    native_text=f"{TEST_ONLY} positive intermediate late new primary.",
                )
        for requirement in document["requirements"]:
            if requirement["domain"] == D5 and requirement["role"] == "incident_neoplasia_incidence":
                requirement["schedule"] = [
                    {"time": Decimal(4), "phase": "terminal"},
                    {"time": Decimal(8), "phase": "terminal"},
                ]
        extra = []
        for observation in list(self.observations(document, D5, "incident_neoplasia_incidence", time=8)):
            duplicated = copy.deepcopy(observation)
            duplicated["observation_id"] = observation["observation_id"] + "-T4"
            duplicated["scheduled_time"] = Decimal(4)
            duplicated["actual_time"] = Decimal(4)
            duplicated["phase"] = "terminal"
            duplicated["ascertainment_source"] = "biopsy"
            duplicated["native_text"] = observation["native_text"] + " at intermediate time."
            extra.append(duplicated)
        document["observations"].extend(extra)
        report = self.assert_eligible(document)
        self.assertEqual(4, report["domain_summaries"][D6]["late_event_type_counts"].get("new_primary", 0))
        self.assertEqual(4, report["domain_summaries"][D6]["late_event_type_counts"].get("none", 0))

        document = copy.deepcopy(self.animal)
        for late in self.observations(document, D6, "late_surveillance_ascertainment", time=4):
            if late["arm_id"] == "TEST-ARM-IDX":
                late.update(
                    detection_status="positive",
                    late_event_type="new_primary",
                    native_text=f"{TEST_ONLY} intermediate positive without intermediate D5 confirmation.",
                )
        self.assert_domain_blocked(document, D6, "d6_late_neoplasm_confirmation_missing")

    def test_d4_vaf_ccf_detection_states_and_bounds(self):
        self.assert_eligible(copy.deepcopy(self.animal))

        document = copy.deepcopy(self.animal)
        for observation in self.observations(document, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX"):
            observation.update(
                detection_status="negative", native_value=None, vaf=Decimal("0.2"),
                native_text=f"{TEST_ONLY} negative VAF record carrying positive vaf.",
            )
        self.assert_domain_blocked(document, D4, "vaf_nonpositive_value_present")

        document = copy.deepcopy(self.animal)
        for observation in self.observations(document, D4, "cancer_cell_fraction_and_purity", arm_id="TEST-ARM-IDX"):
            observation.update(
                detection_status="negative", native_value=None, ccf=Decimal("0.4"),
                native_text=f"{TEST_ONLY} negative CCF record carrying positive ccf.",
            )
        self.assert_domain_blocked(document, D4, "ccf_nonpositive_value_present")

        for role, field in (("variant_allele_fraction", "vaf"), ("cancer_cell_fraction_and_purity", "ccf")):
            with self.subTest(role=role, observed_zero="valid"):
                document = copy.deepcopy(self.animal)
                for observation in self.observations(document, D4, role, arm_id="TEST-ARM-IDX"):
                    observation.update(
                        detection_status="observed_zero", native_value=Decimal(0),
                        vaf=Decimal(0), ccf=Decimal(0) if field == "ccf" else observation["ccf"],
                    )
                report = self.assert_eligible(document)
                self.assertTrue(report["domain_summaries"][D4]["observed_zero_record_ids"])

        for role, update, code in (
            (
                "variant_allele_fraction",
                {"detection_status": "observed_zero", "native_value": Decimal(0), "vaf": Decimal("0.1")},
                "vaf_observed_zero_requires_zero",
            ),
            (
                "cancer_cell_fraction_and_purity",
                {"detection_status": "observed_zero", "native_value": Decimal(0), "vaf": Decimal(0), "ccf": Decimal("0.2")},
                "ccf_observed_zero_requires_zero",
            ),
            (
                "variant_allele_fraction",
                {"detection_status": "below_lod", "native_value": None, "vaf": Decimal("0.2"), "native_text": None},
                "vaf_nonpositive_value_present",
            ),
            (
                "cancer_cell_fraction_and_purity",
                {"detection_status": "positive", "native_value": Decimal("0.2"), "ccf": Decimal("0.3"), "vaf": Decimal("0.3")},
                "ccf_native_value_mismatch",
            ),
        ):
            with self.subTest(role=role, code=code):
                document = copy.deepcopy(self.animal)
                for observation in self.observations(document, D4, role, arm_id="TEST-ARM-IDX"):
                    observation.update(update)
                self.assert_domain_blocked(document, D4, code)

        document = copy.deepcopy(self.animal)
        for observation in self.observations(document, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX"):
            observation.update(
                detection_status="below_lod", native_value=None, vaf=None, native_text=None,
            )
        report = self.assert_eligible(document)
        self.assertTrue(report["domain_summaries"][D4]["below_lod_record_ids"])

        document = copy.deepcopy(self.animal)
        for observation in self.observations(document, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX"):
            observation.update(
                detection_status="negative", native_value=None, vaf=None,
                native_text=f"{TEST_ONLY} negative VAF with null numeric VAF.",
            )
        report = self.assert_eligible(document)
        self.assertTrue(report["domain_summaries"][D4]["negative_record_ids"])

    def test_d2_d3_event_identity_scope_and_longitudinal_same_class(self):
        document = copy.deepcopy(self.animal)
        index_event_id = self.observations(
            document, D2, "large_deletion", arm_id="TEST-ARM-IDX", unit_id="TEST-U-IDX-1",
        )[0]["event_id"]
        for observation in self.observations(document, D2, "large_deletion", arm_id="TEST-ARM-CTL"):
            observation["event_id"] = index_event_id
        self.assert_domain_blocked(document, D2, "d2_event_identity_reused_across_units")

        document = copy.deepcopy(self.animal)
        intended = self.observations(document, D3, "intended_on_target_edit", arm_id="TEST-ARM-IDX", unit_id="TEST-U-IDX-1")[0]
        off_target = self.observations(document, D3, "off_target_snv_indel", arm_id="TEST-ARM-IDX", unit_id="TEST-U-IDX-1")[0]
        off_target["event_id"] = intended["event_id"]
        self.assert_domain_blocked(document, D3, "d3_event_identity_class_role_conflict")

        document = copy.deepcopy(self.animal)
        for requirement in document["requirements"]:
            if requirement["domain"] == D3 and requirement["role"] == "intended_on_target_edit":
                requirement["schedule"] = [
                    {"time": Decimal(2), "phase": "on_exposure"},
                    {"time": Decimal(4), "phase": "post_cessation"},
                ]
        extra = []
        for observation in list(self.observations(document, D3, "intended_on_target_edit", time=2)):
            duplicated = copy.deepcopy(observation)
            duplicated["observation_id"] = observation["observation_id"] + "-T4"
            duplicated["scheduled_time"] = Decimal(4)
            duplicated["actual_time"] = Decimal(4)
            duplicated["phase"] = "post_cessation"
            duplicated["native_text"] = observation["native_text"] + " longitudinal same-class event."
            extra.append(duplicated)
        document["observations"].extend(extra)
        self.assert_eligible(document)

    def test_pathology_assays_sources_and_necropsy_binding(self):
        self.assert_eligible(copy.deepcopy(self.animal))

        for method in ("flow_cytometry", "whole_genome_sequencing", "not_applicable"):
            with self.subTest(d5_method=method):
                document = copy.deepcopy(self.animal)
                requirement = self.requirement(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-IDX")
                self.assay_for(document, requirement)["method_class"] = method
                self.assert_domain_blocked(document, D5, "d5_pathology_method_required")
        for method in ("flow_cytometry", "not_applicable"):
            with self.subTest(d6_method=method):
                document = copy.deepcopy(self.animal)
                requirement = self.requirement(document, D6, "late_surveillance_ascertainment", arm_id="TEST-ARM-IDX")
                self.assay_for(document, requirement)["method_class"] = method
                self.assert_domain_blocked(document, D6, "d6_pathology_method_required")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["measurement_target"] = "mutation"
        self.assert_domain_blocked(document, D5, "d5_pathology_target_required")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D6, "late_surveillance_ascertainment", arm_id="TEST-ARM-IDX")
        self.assay_for(document, requirement)["measurement_target"] = "exposure_state"
        self.assert_domain_blocked(document, D6, "d6_pathology_target_required")

        document = copy.deepcopy(self.animal)
        for observation in self.observations(document, D5, "incident_neoplasia_incidence", arm_id="TEST-ARM-CTL"):
            observation["ascertainment_source"] = "clinical"
        self.assert_domain_blocked(document, D5, "d5_pathology_source_required")

        document = copy.deepcopy(self.animal)
        unit = next(item for item in document["units"] if item["unit_id"] == "TEST-U-IDX-1")
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-IDX")
        unit["necropsied"] = False
        arm["necropsied_unit_ids"] = [item for item in arm["necropsied_unit_ids"] if item != "TEST-U-IDX-1"]
        self.assert_domain_blocked(document, D5, "d5_necropsy_binding_mismatch")

    def test_genome_wide_method_binding_and_confirmation_scope_alignment(self):
        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D1, "baseline_somatic_mutation", arm_id="TEST-ARM-IDX")
        assay = self.assay_for(document, requirement)
        assay.update(method_class="short_amplicon", assay_scope="genome_wide", genome_wide_coverage=True)
        self.assert_domain_blocked(document, D1, "genome_wide_method_mismatch")

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D3, "direct_relevant_cell_confirmation", arm_id="TEST-ARM-IDX")
        assay = self.assay_for(document, requirement)
        assay.update(assay_scope="genome_wide", genome_wide_coverage=True)
        for observation in self.observations(
            document, D3, "direct_relevant_cell_confirmation", arm_id="TEST-ARM-IDX"
        ):
            observation["confirmed_loci"] = list(observation["confirmed_loci"]) + ["TEST-locus-outside-nominated"]
        report = self.assert_domain_blocked(document, D3, "d3_confirmation_scope_mismatch")
        self.assertIn("genome_wide_method_mismatch", report["evidence_gates"][D3]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        document["research_scope"]["variant_nomination_scope"]["confirmation_scope"] = "genome_wide"
        requirement = self.requirement(document, D3, "direct_relevant_cell_confirmation", arm_id="TEST-ARM-IDX")
        assay = self.assay_for(document, requirement)
        assay.update(method_class="whole_genome_sequencing", assay_scope="genome_wide", genome_wide_coverage=True)
        for observation in self.observations(
            document, D3, "direct_relevant_cell_confirmation", arm_id="TEST-ARM-IDX"
        ):
            observation["confirmed_loci"] = list(observation["confirmed_loci"]) + ["TEST-locus-outside-nominated"]
        self.assert_eligible(document)

    def test_d1_d6_one_way_edit_activity_and_downstream_time_awareness(self):
        document = copy.deepcopy(self.animal)
        document["cessation_design"]["edit_persistence"]["state"] = "cleared"
        document["cessation_design"]["edit_persistence"]["persistent_unit_ids"] = []
        for observation in self.observations(document, D6, "edit_persistence", arm_id="TEST-ARM-IDX"):
            observation["persistence_state"] = "cleared"
        self.assert_eligible(document)

        document = copy.deepcopy(self.animal)
        for observation in self.observations(document, D1, "edit_persistence", arm_id="TEST-ARM-IDX"):
            observation.update(
                detection_status="negative", persistence_state="absent",
                native_text=f"{TEST_ONLY} D1 edit absent while D6 edit persists.",
            )
        self.assert_domain_blocked(document, D1, "d1_d6_edit_persistence_mismatch")

        document = copy.deepcopy(self.animal)
        for role in ("editor_biological_activity", "vector_biological_activity"):
            for observation in self.observations(document, D1, role, arm_id="TEST-ARM-IDX"):
                observation.update(
                    detection_status="negative", persistence_state="absent",
                    native_text=f"{TEST_ONLY} absent D1 {role} while D6 reports ceased activity.",
                )
        self.assert_domain_blocked(document, D1, "d1_d6_activity_state_mismatch")

        document = copy.deepcopy(self.animal)
        document["cessation_design"]["lesion_clone_persistence"]["clone_state"] = "absent"
        document["cessation_design"]["lesion_clone_persistence"]["lesion_state"] = "absent"
        document["cessation_design"]["lesion_clone_persistence"]["persistent_unit_ids"] = []
        for requirement in document["requirements"]:
            if requirement["domain"] == D6 and requirement["role"] == "lesion_clone_persistence":
                requirement["schedule"] = [{"time": Decimal(5), "phase": "post_cessation"}]
        for observation in self.observations(document, D6, "lesion_clone_persistence"):
            observation["scheduled_time"] = Decimal(5)
            observation["actual_time"] = Decimal(5)
            observation["clone_persistence_state"] = "absent"
            observation["lesion_persistence_state"] = "absent"
            observation["persistence_evidence_basis"] = "direct_clone_lesion_persistence"
        self.assert_eligible(document)

    def test_d1_downstream_target_and_d6_persistence_basis_alignment(self):
        self.assert_eligible(copy.deepcopy(self.animal))

        document = copy.deepcopy(self.animal)
        requirement = self.requirement(document, D1, "downstream_clone_lesion_persistence", arm_id="TEST-ARM-IDX")
        assay = self.assay_for(document, requirement)
        assay.update(measurement_target="pathology", method_class="pathology_review")
        report = self.assert_domain_blocked(document, D1, "d1_measurement_target_mismatch")
        self.assertIn("d1_genomic_method_incompatible", report["evidence_gates"][D1]["blocking_codes"])

        document = copy.deepcopy(self.animal)
        document["cessation_design"]["lesion_clone_persistence"]["clone_state"] = "persistent"
        document["cessation_design"]["lesion_clone_persistence"]["lesion_state"] = "absent"
        for observation in self.observations(document, D6, "lesion_clone_persistence"):
            if observation["arm_id"] == "TEST-ARM-IDX":
                observation["clone_persistence_state"] = "persistent"
                observation["lesion_persistence_state"] = "absent"
                observation["persistence_evidence_basis"] = "direct_lesion_persistence"
            else:
                observation["clone_persistence_state"] = "absent"
                observation["lesion_persistence_state"] = "absent"
                observation["persistence_evidence_basis"] = "direct_clone_lesion_persistence"
        self.assert_domain_blocked(document, D6, "d6_lesion_clone_persistence_basis_mismatch")

        for observation in self.observations(document, D6, "lesion_clone_persistence"):
            if observation["arm_id"] == "TEST-ARM-IDX":
                observation["persistence_evidence_basis"] = "direct_clone_persistence"
        self.assert_eligible(document)


class GenomicInstabilityThirdReauditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()

    def assert_eligible(self, document):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        return report

    def assert_domain_blocked(self, document, domain, code):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        gate = report["evidence_gates"][domain]
        self.assertEqual("insufficient", gate["evidence_status"], domain)
        self.assertIn(code, gate["blocking_codes"], gate["blocking_codes"])
        return report

    @staticmethod
    def observations(document, domain, role, arm_id=None, unit_id=None, time=None, organ=None):
        return [
            item for item in document["observations"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
            and (unit_id is None or item["unit_id"] == unit_id)
            and (time is None or item["scheduled_time"] == Decimal(time))
            and (organ is None or item["organ_tissue_id"] == organ)
        ]

    def two_organ_positive_like(self):
        document = copy.deepcopy(self.animal)
        organs = ["TEST-organ-1", "TEST-organ-2"]
        document["research_scope"]["pathology_scope"]["organ_tissue_ids"] = organs
        for assay in document["assays"]:
            if assay["endpoint_kind"] in empirical.D5_ENDPOINT_KINDS:
                assay["covered_organ_tissue_ids"] = list(organs)
        for risk_set in document["cessation_design"]["late_surveillance"]["late_risk_sets"]:
            allocated = list(risk_set["allocated_unit_ids"])
            risk_set["per_organ_covered_unit_ids"] = {organ: list(allocated) for organ in organs}
        extra = []
        for observation in list(self.observations(document, D5, "organ_examined_incidence")):
            second = copy.deepcopy(observation)
            second["observation_id"] = observation["observation_id"] + "-ORGAN2"
            second["organ_tissue_id"] = "TEST-organ-2"
            second["native_text"] = observation["native_text"] + " organ2"
            extra.append(second)
        document["observations"].extend(extra)
        return document

    def test_round3_d4_vaf_ccf_distinct_metric_binding(self):
        self.assert_eligible(copy.deepcopy(self.animal))
        fixture_ccf = self.observations(self.animal, D4, "cancer_cell_fraction_and_purity", arm_id="TEST-ARM-IDX")[0]
        self.assertEqual(Decimal("0.15"), fixture_ccf["vaf"])
        self.assertEqual(Decimal("0.30"), fixture_ccf["ccf"])
        self.assertEqual(Decimal("0.30"), fixture_ccf["native_value"])
        self.assertIsNotNone(fixture_ccf["purity"])
        self.assertIsNotNone(fixture_ccf["allele_specific_cn_ploidy"])
        self.assertIsNotNone(fixture_ccf["mutant_allele_multiplicity"])

        document = copy.deepcopy(self.animal)
        for observation in self.observations(document, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX"):
            observation.update(
                vaf=Decimal("0.15"), native_value=Decimal("0.15"), ccf=Decimal("0.30"),
                purity=Decimal("0.8"),
                allele_specific_cn_ploidy=f"{TEST_ONLY} allele-specific CN=2 ploidy=2 for companion CCF",
                mutant_allele_multiplicity=1,
            )
        report = self.assert_eligible(document)
        records = self.observations(report, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX")
        self.assertTrue(all(
            item["vaf"] == Decimal("0.15") and item["ccf"] == Decimal("0.30")
            and item["native_value"] == Decimal("0.15")
            for item in records
        ))

        document = copy.deepcopy(self.animal)
        for observation in self.observations(document, D4, "cancer_cell_fraction_and_purity", arm_id="TEST-ARM-IDX"):
            observation["vaf"] = Decimal("0.0005")
        self.assert_domain_blocked(document, D4, "vaf_below_lod")

        document = copy.deepcopy(self.animal)
        for observation in self.observations(document, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX"):
            observation.update(
                ccf=Decimal(0), purity=Decimal("0.8"),
                allele_specific_cn_ploidy=f"{TEST_ONLY} allele-specific CN=2 ploidy=2",
                mutant_allele_multiplicity=1,
            )
        self.assert_domain_blocked(document, D4, "ccf_positive_requires_positive_value")

    def test_round3_d5_mixed_multi_organ_outcome_passes(self):
        document = self.two_organ_positive_like()
        for observation in self.observations(
            document, D5, "organ_examined_incidence", arm_id="TEST-ARM-IDX", organ="TEST-organ-2"
        ):
            observation.update(
                detection_status="negative",
                pathology_confirmation_status="confirmed_negative",
                organism_incidence_status="negative",
                lesion_behaviour="not_applicable",
                lesion_relation="not_applicable",
                organ_examined=True,
                native_text=f"{TEST_ONLY} mixed multi-organ: organ2 negative while organ1 positive.",
            )
        report = self.assert_eligible(document)
        self.assertNotIn("d5_cross_role_inconsistent", report["evidence_gates"][D5]["blocking_codes"])
        organ1 = self.observations(
            report, D5, "organ_examined_incidence", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", organ="TEST-organ-1",
        )
        organ2 = self.observations(
            report, D5, "organ_examined_incidence", arm_id="TEST-ARM-IDX",
            unit_id="TEST-U-IDX-1", organ="TEST-organ-2",
        )
        self.assertEqual("positive", organ1[0]["detection_status"])
        self.assertEqual("negative", organ2[0]["detection_status"])
        self.assertEqual(8, len(self.observations(report, D5, "organ_examined_incidence")))
        self.assertTrue(report["domain_summaries"][D5]["positive_record_ids"])
        self.assertTrue(report["domain_summaries"][D5]["negative_record_ids"])

    def test_round3_d2_event_identity_class_role_conflict(self):
        document = copy.deepcopy(self.animal)
        shared_event_id = self.observations(
            document, D2, "large_deletion", arm_id="TEST-ARM-IDX", unit_id="TEST-U-IDX-1",
        )[0]["event_id"]
        for observation in self.observations(
            document, D2, "cnv_gain_loss", arm_id="TEST-ARM-IDX", unit_id="TEST-U-IDX-1",
        ):
            observation["event_id"] = shared_event_id
        self.assert_domain_blocked(document, D2, "d2_event_identity_class_role_conflict")
        self.assert_eligible(copy.deepcopy(self.animal))

    def test_round4_d5_organ_aggregate_reconciliation_p1_p2_p3(self):
        self.assert_eligible(copy.deepcopy(self.animal))

        # P1: global positive but every required examined organ negative.
        document = copy.deepcopy(self.animal)
        for observation in self.observations(
            document, D5, "organ_examined_incidence", arm_id="TEST-ARM-IDX"
        ):
            observation.update(
                detection_status="negative",
                pathology_confirmation_status="confirmed_negative",
                organism_incidence_status="negative",
                lesion_behaviour="not_applicable",
                lesion_relation="not_applicable",
                organ_examined=True,
                native_text=f"{TEST_ONLY} P1 all examined organs negative while global incidence positive.",
            )
        self.assert_domain_blocked(document, D5, "d5_organ_aggregate_mismatch")

        # P2: global negative but an examined organ is positive.
        document = copy.deepcopy(self.animal)
        for observation in self.observations(
            document, D5, "organ_examined_incidence", arm_id="TEST-ARM-CTL"
        ):
            observation.update(
                detection_status="positive",
                pathology_confirmation_status="confirmed_positive",
                organism_incidence_status="positive",
                lesion_behaviour="malignant",
                lesion_relation="primary",
                organ_examined=True,
                native_text=f"{TEST_ONLY} P2 examined organ positive while global incidence negative.",
            )
        self.assert_domain_blocked(document, D5, "d5_organ_aggregate_mismatch")

        # P3: positive organ record alone must not confirm D6 neoplasia while global incidence is negative.
        for late in self.observations(document, D6, "late_surveillance_ascertainment", arm_id="TEST-ARM-CTL", time=8):
            late.update(
                detection_status="positive",
                late_event_type="new_primary",
                index_linkage_status="not_applicable",
                native_text=f"{TEST_ONLY} P3 late positive without global incident neoplasia.",
            )
        report = self.assert_domain_blocked(document, D6, "d6_late_neoplasm_confirmation_missing")
        self.assertIn("d5_organ_aggregate_mismatch", report["evidence_gates"][D5]["blocking_codes"])

        # Positive control: mixed two-organ result remains valid with global positive.
        mixed = self.two_organ_positive_like()
        for observation in self.observations(
            mixed, D5, "organ_examined_incidence", arm_id="TEST-ARM-IDX", organ="TEST-organ-2"
        ):
            observation.update(
                detection_status="negative",
                pathology_confirmation_status="confirmed_negative",
                organism_incidence_status="negative",
                lesion_behaviour="not_applicable",
                lesion_relation="not_applicable",
                organ_examined=True,
                native_text=f"{TEST_ONLY} positive control mixed organ2 negative with global positive.",
            )
        self.assert_eligible(mixed)

    def test_round3_d5_review_source_and_morbid_necropsy_binding(self):
        document = copy.deepcopy(self.animal)
        for observation in self.observations(document, D5, "pathology_taxonomy_and_review", arm_id="TEST-ARM-IDX"):
            observation["ascertainment_source"] = "clinical"
        self.assert_domain_blocked(document, D5, "d5_pathology_source_required")

        def morbid_document(necropsied_flag, include_in_arm_set):
            document = copy.deepcopy(self.animal)
            unit = next(item for item in document["units"] if item["unit_id"] == "TEST-U-CTL-1")
            unit["terminal_disposition"] = "died"
            unit["terminal_time"] = Decimal(8)
            unit["necropsied"] = necropsied_flag
            arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-CTL")
            if not include_in_arm_set:
                arm["necropsied_unit_ids"] = [
                    item for item in arm["necropsied_unit_ids"] if item != "TEST-U-CTL-1"
                ]
            for observation in document["observations"]:
                if observation["domain"] == D5 and observation["unit_id"] == "TEST-U-CTL-1":
                    if observation["role"] == "baseline_prevalent_neoplasia":
                        continue
                    observation["ascertainment_source"] = "morbid_necropsy"
                    if observation["role"] == "terminal_disposition_ascertainment":
                        observation["terminal_disposition_observed"] = "died"
                if (
                    observation["domain"] == D6
                    and observation["role"] == "late_surveillance_ascertainment"
                    and observation["unit_id"] == "TEST-U-CTL-1"
                ):
                    observation["late_unit_risk_status"] = "death_during_late"
            risk_set = next(
                item for item in document["cessation_design"]["late_surveillance"]["late_risk_sets"]
                if item["arm_id"] == "TEST-ARM-CTL"
            )
            risk_set["at_risk_through_final_unit_ids"] = [
                item for item in risk_set["at_risk_through_final_unit_ids"] if item != "TEST-U-CTL-1"
            ]
            risk_set["death_during_late_unit_ids"] = ["TEST-U-CTL-1"]
            return document

        self.assert_domain_blocked(morbid_document(False, True), D5, "d5_necropsy_binding_mismatch")
        self.assert_domain_blocked(morbid_document(True, False), D5, "d5_necropsy_binding_mismatch")
        self.assert_eligible(morbid_document(True, True))


class GenomicInstabilityWave28ReviewRemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_animal_document()
        cls.persistent = measured_animal_document(exposures_persistent=True)

    def assert_eligible(self, document):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual(MAXIMUM_POSITIVE_CLAIM, report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        for domain in EMPIRICAL_DOMAINS:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        return report

    def assert_domain_blocked(self, document, domain, code):
        report = assess_genomic_instability_oncogenic_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("insufficient", report["research_completeness"]["evidence_status"])
        gate = report["evidence_gates"][domain]
        self.assertEqual("insufficient", gate["evidence_status"], domain)
        self.assertFalse(gate["gate_passed_for_research_evidence"], domain)
        self.assertIn(code, gate["blocking_codes"], gate["blocking_codes"])
        return report

    @staticmethod
    def observation(document, domain, role, arm_id=None, unit_id=None, time=None):
        return next(
            item for item in document["observations"]
            if item["domain"] == domain and item["role"] == role
            and (arm_id is None or item["arm_id"] == arm_id)
            and (unit_id is None or item["unit_id"] == unit_id)
            and (time is None or item["scheduled_time"] == Decimal(time))
        )

    def test_enrollment_allocation_conservation_blocks_allocated_not_enrolled(self):
        self.assert_eligible(copy.deepcopy(self.animal))
        document = copy.deepcopy(self.animal)
        extra_id = "TEST-U-IDX-EXTRA"
        component_id = f"TEST-CMP-{extra_id}"
        document["assignment_components"].append({
            "component_id": component_id,
            "component_kind": "cage",
            "clusters_units": True,
            "provenance": measured_provenance(f"component-{component_id}"),
            "description": f"{TEST_ONLY} extra declared component for allocation conservation regression.",
        })
        document["units"].append({
            "unit_id": extra_id,
            "stratum_id": "TEST-S1",
            "cohort_id": "TEST-C1",
            "time_origin_id": "TEST-T0",
            "assignment_component_ids": [component_id],
            "terminal_disposition": "survived_to_horizon",
            "terminal_time": Decimal(8),
            "necropsied": True,
            "provenance": measured_provenance(f"unit-{extra_id}"),
            "description": f"{TEST_ONLY} declared allocated-but-not-enrolled unit for conservation regression.",
        })
        index_arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-ARM-IDX")
        index_arm["allocated_unit_ids"].append(extra_id)
        index_arm["exclusions"].append({
            "unit_id": extra_id,
            "reason": f"{TEST_ONLY} excluded declared allocated-but-not-enrolled unit.",
        })
        report = self.assert_domain_blocked(document, D1, "enrollment_allocation_conservation")
        allocation = next(
            row for row in report["allocation_conservation"] if row["arm_id"] == "TEST-ARM-IDX"
        )
        self.assertEqual(0, allocation["not_allocated_n"])
        self.assertFalse(allocation["enrollment_allocation_conservation"])
        self.assertNotIn(extra_id, allocation["enrolled_unit_ids"])
        self.assertIn(extra_id, allocation["allocated_unit_ids"])
        self.assertNotIn("enrolled_not_allocated", report["evidence_gates"][D1]["blocking_codes"])

    def test_d4_edited_unmodified_fraction_sum_enforced_on_all_roles(self):
        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX")
        observation["edited_population_fraction"] = Decimal("0.9")
        observation["unmodified_population_fraction"] = Decimal("0.9")
        self.assert_domain_blocked(document, D4, "d4_edited_unmodified_sum_invalid")

        document = copy.deepcopy(self.animal)
        observation = self.observation(document, D4, "variant_allele_fraction", arm_id="TEST-ARM-IDX")
        observation["edited_population_fraction"] = Decimal("0.9")
        observation["unmodified_population_fraction"] = Decimal("0.1")
        self.assert_eligible(document)

    def test_d6_persistent_unit_ids_must_be_declared_and_allocated(self):
        self.assert_eligible(copy.deepcopy(self.persistent))
        self.assert_eligible(measured_animal_two_stratum_document())
        for field in ("vector_persistence", "edit_persistence", "lesion_clone_persistence"):
            with self.subTest(field=field, case="ghost"):
                document = copy.deepcopy(self.persistent)
                document["cessation_design"][field]["persistent_unit_ids"].append("TEST-U-GHOST")
                report = self.assert_domain_blocked(document, D6, "persistent_unit_identity_invalid")
                self.assertIn("TEST-U-GHOST", " ".join(report["evidence_gates"][D6]["blocking_reasons"]))
        for field in ("vector_persistence", "edit_persistence", "lesion_clone_persistence"):
            with self.subTest(field=field, case="unallocated-cross-scope"):
                document = copy.deepcopy(self.persistent)
                extra_id = "TEST-U-UNALLOCATED"
                component_id = f"TEST-CMP-{extra_id}"
                document["assignment_components"].append({
                    "component_id": component_id,
                    "component_kind": "cage",
                    "clusters_units": True,
                    "provenance": measured_provenance(f"component-{component_id}"),
                    "description": f"{TEST_ONLY} declared component for unallocated unit regression.",
                })
                document["units"].append({
                    "unit_id": extra_id,
                    "stratum_id": "TEST-S1",
                    "cohort_id": "TEST-C1",
                    "time_origin_id": "TEST-T0",
                    "assignment_component_ids": [component_id],
                    "terminal_disposition": "survived_to_horizon",
                    "terminal_time": Decimal(8),
                    "necropsied": True,
                    "provenance": measured_provenance(f"unit-{extra_id}"),
                    "description": f"{TEST_ONLY} declared but unallocated unit for persistent identity regression.",
                })
                document["cessation_design"][field]["persistent_unit_ids"].append(extra_id)
                report = self.assert_domain_blocked(document, D6, "persistent_unit_identity_invalid")
                self.assertIn(extra_id, " ".join(report["evidence_gates"][D6]["blocking_reasons"]))
        for field in ("vector_persistence", "edit_persistence", "lesion_clone_persistence"):
            with self.subTest(field=field, case="control-arm"):
                document = copy.deepcopy(self.persistent)
                document["cessation_design"][field]["persistent_unit_ids"].append("TEST-U-CTL-1")
                report = self.assert_domain_blocked(document, D6, "persistent_unit_identity_invalid")
                self.assertIn("TEST-U-CTL-1", " ".join(report["evidence_gates"][D6]["blocking_reasons"]))

    def test_d3_unknown_origin_requires_unknown_lesion_origin(self):
        self.assert_eligible(copy.deepcopy(self.animal))
        for origin in ("somatic", "germline"):
            with self.subTest(origin=origin):
                document = copy.deepcopy(self.animal)
                observation = self.observation(document, D3, "unknown_origin", arm_id="TEST-ARM-IDX")
                observation["lesion_origin"] = origin
                self.assert_domain_blocked(document, D3, "d3_unknown_origin_origin_invalid")

    def test_encoder_malformed_unhashable_arm_ids_raise_value_error(self):
        report = self.assert_eligible(copy.deepcopy(self.animal))
        for field in ("arms", "requirements"):
            for bad in ([], {}):
                with self.subTest(field=field, value_type=type(bad).__name__):
                    forged = copy.deepcopy(report)
                    forged[field][0]["arm_id"] = bad
                    with self.assertRaises(ValueError) as caught:
                        encode_genomic_instability_oncogenic_empirical(forged)
                    self.assertIs(type(caught.exception), ValueError)

    def test_d5_organ_coverage_diagnostics_are_bounded_and_fail_closed(self):
        document = copy.deepcopy(self.animal)
        organs = ["TEST-organ-1"] + [f"TEST-organ-{index:03d}" for index in range(2, 65)]
        document["research_scope"]["pathology_scope"]["organ_tissue_ids"] = organs
        for assay in document["assays"]:
            if assay["endpoint_kind"] in empirical.D5_ENDPOINT_KINDS:
                assay["covered_organ_tissue_ids"] = list(organs)
        for risk_set in document["cessation_design"]["late_surveillance"]["late_risk_sets"]:
            allocated_units = list(risk_set["allocated_unit_ids"])
            risk_set["per_organ_covered_unit_ids"] = {
                organ: list(allocated_units) for organ in organs
            }
        report = self.assert_domain_blocked(document, D5, "d5_organ_coverage_missing")
        coverage_reasons = [
            reason for reason in report["evidence_gates"][D5]["blocking_reasons"]
            if "organ_examined_incidence coverage" in reason
        ]
        self.assertEqual(4, len(coverage_reasons))
        for reason in coverage_reasons:
            self.assertLess(len(reason), 1000)
            self.assertIn("missing_n=63", reason)
            self.assertIn("extra_n=0", reason)

    @staticmethod
    def _rename_identifier(value, old, new):
        if isinstance(value, dict):
            return {
                new if key == old else key: GenomicInstabilityWave28ReviewRemediationTests._rename_identifier(child, old, new)
                for key, child in value.items()
            }
        if isinstance(value, list):
            return [
                GenomicInstabilityWave28ReviewRemediationTests._rename_identifier(child, old, new)
                for child in value
            ]
        return new if value == old else value

    def _long_d5_document(self):
        long_arm = "TEST-ARM-IDX-" + "A" * 180
        long_unit = "TEST-U-IDX-1-" + "U" * 180
        long_organ = "TEST-organ-1-" + "漢" * 150
        missing_organ = "TEST-organ-missing-" + "é" * 140
        document = copy.deepcopy(self.animal)
        document = self._rename_identifier(document, "TEST-ARM-IDX", long_arm)
        document = self._rename_identifier(document, "TEST-U-IDX-1", long_unit)
        document = self._rename_identifier(document, "TEST-organ-1", long_organ)
        document["research_scope"]["pathology_scope"]["organ_tissue_ids"].append(missing_organ)
        for assay in document["assays"]:
            if assay["endpoint_kind"] in empirical.D5_ENDPOINT_KINDS:
                assay["covered_organ_tissue_ids"].append(missing_organ)
        long_time = Decimal("8." + "0" * 1000)
        organ_requirement_ids = {
            item["requirement_id"] for item in document["requirements"]
            if item["domain"] == D5 and item["role"] == "organ_examined_incidence"
        }
        for requirement in document["requirements"]:
            if requirement["requirement_id"] in organ_requirement_ids:
                for entry in requirement["schedule"]:
                    entry["time"] = long_time
        for observation in document["observations"]:
            if observation["requirement_id"] in organ_requirement_ids:
                observation["scheduled_time"] = long_time
                observation["actual_time"] = long_time
        for risk_set in document["cessation_design"]["late_surveillance"]["late_risk_sets"]:
            risk_set["per_organ_covered_unit_ids"][missing_organ] = list(risk_set["allocated_unit_ids"])
        return document

    def test_d5_long_decimal_and_identifier_diagnostics_stay_bounded(self):
        document = self._long_d5_document()
        report = self.assert_domain_blocked(document, D5, "d5_organ_coverage_missing")
        for gate in report["evidence_gates"].values():
            for reason in gate["blocking_reasons"]:
                self.assertLessEqual(
                    len(reason.encode("utf-8")), empirical.MAX_BLOCKING_REASON_TEXT_BYTES
                )
        coverage_reasons = [
            reason for reason in report["evidence_gates"][D5]["blocking_reasons"]
            if "organ_examined_incidence coverage" in reason
        ]
        self.assertEqual(4, len(coverage_reasons))
        for reason in coverage_reasons:
            self.assertIn("missing_n=1", reason)
            self.assertIn("extra_n=0", reason)
        encode_genomic_instability_oncogenic_empirical(report)

    def test_domain_gate_row_reasons_use_bounded_central_text(self):
        document = self._long_d5_document()
        report = self.assert_domain_blocked(document, D5, "missing_required_record")
        gate_reasons = set(report["evidence_gates"][D5]["blocking_reasons"])
        rows = report["domain_summaries"][D5]["requirement_rows"]
        row_reasons = {reason for row in rows for reason in row["blocking_reasons"]}
        time_reasons = {
            reason for row in rows for time_row in row["time_rows"]
            for reason in time_row["blocking_reasons"]
        }
        missing_row_reasons = {
            reason for reason in row_reasons if "lacks a scheduled record" in reason
        }
        self.assertTrue(missing_row_reasons)
        for reason in row_reasons | time_reasons:
            self.assertLessEqual(
                len(reason.encode("utf-8")), empirical.MAX_BLOCKING_REASON_TEXT_BYTES
            )
        for reason in missing_row_reasons:
            self.assertIn(reason, time_reasons)
            self.assertIn(reason, gate_reasons)
        for assessment in report["observation_assessments"]:
            for reason in assessment["blocking_reasons"]:
                self.assertLessEqual(
                    len(reason.encode("utf-8")), empirical.MAX_BLOCKING_REASON_TEXT_BYTES
                )
        for qc in report["qc_assessments"]:
            for reason in qc["blocking_reasons"]:
                self.assertLessEqual(
                    len(reason.encode("utf-8")), empirical.MAX_BLOCKING_REASON_TEXT_BYTES
                )

    def test_diagnostic_helpers_preserve_normal_output_and_bound_utf8(self):
        self.assertEqual("abc", empirical._truncate_utf8_bytes("abc"))
        truncated = empirical._truncate_utf8_bytes("a" * 1500)
        self.assertEqual(1024, len(truncated.encode("utf-8")))
        self.assertTrue(truncated.endswith("..."))
        multibyte = "a" * 1019 + "漢" * 10
        truncated_multi = empirical._truncate_utf8_bytes(multibyte)
        self.assertLessEqual(len(truncated_multi.encode("utf-8")), 1024)
        self.assertEqual(truncated_multi, truncated_multi.encode("utf-8").decode("utf-8"))
        self.assertTrue(truncated_multi.endswith("..."))
        self.assertNotIn("\ufffd", truncated_multi)
        normal_token = "abcdefghijklmnopqrstuvwxy"
        self.assertEqual(normal_token, empirical._compact_diagnostic_token(normal_token))
        long_token = "a" * 200
        compact_long = empirical._compact_diagnostic_token(long_token)
        self.assertLessEqual(len(compact_long.encode("utf-8")), 160)
        self.assertIn("...", compact_long)
        self.assertTrue(compact_long.startswith("a"))
        self.assertTrue(compact_long.endswith("a"))
        compact_multi = empirical._compact_diagnostic_token("漢" * 60)
        self.assertLessEqual(len(compact_multi.encode("utf-8")), 160)
        self.assertIn("...", compact_multi)
        self.assertEqual(compact_multi, compact_multi.encode("utf-8").decode("utf-8"))
        # M4.3: >24-byte IDs sharing prefix/suffix remain distinct without collision in blocking_reasons
        distinct_a = "TEST-LONG-UNIT-ID-ALPHA-000001-END"
        distinct_b = "TEST-LONG-UNIT-ID-BRAVO-000001-END"
        self.assertGreater(len(distinct_a.encode("utf-8")), 24)
        self.assertNotEqual(
            empirical._compact_diagnostic_token(distinct_a),
            empirical._compact_diagnostic_token(distinct_b),
        )

    def test_compact_diagnostic_decimal_uses_bounded_tuple_metadata(self):
        class NoFullStringDecimal(Decimal):
            def __str__(self):
                raise AssertionError("full Decimal string conversion used")

        digits = "1234567890123456789" + "9876543210" * 400
        value = NoFullStringDecimal(digits + "E-1000")
        compact = empirical._compact_diagnostic_decimal(value)
        self.assertEqual(
            f"1.234567890123456789...e{len(digits) - 1 - 1000:+d}",
            compact,
        )
        self.assertLess(len(compact), 64)
        self.assertEqual("8", empirical._compact_diagnostic_decimal(Decimal("8")))
        self.assertEqual("8.00", empirical._compact_diagnostic_decimal(Decimal("8.00")))
        self.assertEqual("0.000001", empirical._compact_diagnostic_decimal(Decimal("0.000001")))
        self.assertEqual("1E-7", empirical._compact_diagnostic_decimal(Decimal("1E-7")))

    def test_d5_reason_key_is_computed_only_for_emitted_issues(self):
        with mock.patch.object(empirical, "_d5_reason_key", wraps=empirical._d5_reason_key) as key_mock:
            self.assert_eligible(copy.deepcopy(self.animal))
        self.assertEqual(0, key_mock.call_count)
        document = self._long_d5_document()
        global_roles = {
            "incident_neoplasia_incidence", "multiplicity_latency", "metastasis_and_cause",
        }
        document["observations"] = [
            item for item in document["observations"]
            if not (item["domain"] == D5 and item["role"] in global_roles)
        ]
        with mock.patch.object(empirical, "_d5_reason_key", wraps=empirical._d5_reason_key) as key_mock:
            self.assert_domain_blocked(document, D5, "d5_organ_coverage_missing")
        self.assertEqual(4, key_mock.call_count)

    def test_blocking_reason_byte_budget_is_enforced_at_exact_boundary(self):
        broken = copy.deepcopy(self.animal)
        broken["observations"] = [
            item for item in broken["observations"] if item["domain"] != D1
        ]
        report = assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(broken))
        stored_bytes = sum(
            len(reason.encode("utf-8"))
            for gate in report["evidence_gates"].values()
            for reason in gate["blocking_reasons"]
        )
        self.assertGreater(stored_bytes, 0)
        with mock.patch.object(empirical, "MAX_BLOCKING_REASON_BYTES", stored_bytes):
            exact = assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(broken))
            self.assertEqual("none", exact["research_completeness"]["maximum_positive_claim"])
        with mock.patch.object(empirical, "MAX_BLOCKING_REASON_BYTES", stored_bytes - 1):
            with self.assertRaisesRegex(ValueError, "blocking reason bytes exceed"):
                assess_genomic_instability_oncogenic_empirical_input(copy.deepcopy(broken))

    def test_native_keys_many_long_unknown_keys_raise_bounded_value_error(self):
        unknown = {
            f"unknown-{index:04d}-" + "x" * 2000: index
            for index in range(512)
        }
        with self.assertRaises(ValueError) as caught:
            empirical._keys(unknown, required=set(), name="probe object")
        self.assertIs(type(caught.exception), ValueError)
        message = str(caught.exception)
        self.assertIn("unknown field(s)", message)
        self.assertIn("504 omitted; 512 total", message)
        self.assertLessEqual(len(message.encode("utf-8")), empirical.MAX_BLOCKING_REASON_TEXT_BYTES)

    def test_d2_d3_diagnostics_stream_compact_identifiers_and_long_decimals(self):
        long_arm = "ARM-" + "A" * 196
        long_stratum = "STRATUM-" + "S" * 192
        long_event = "EVENT-" + "E" * 194
        long_time = NoFullStringDecimal("8." + "0" * 1000)
        locations = [
            (long_arm, long_stratum, f"UNIT-{index:03d}-" + "U" * 190)
            for index in range(24)
        ]
        observations = []
        for arm, stratum, unit in locations:
            observations.append({
                "domain": D2, "event_id": long_event, "arm_id": arm, "stratum_id": stratum,
                "unit_id": unit, "scheduled_time": Decimal(8), "structural_event_class": "large_deletion",
                "role": "large_deletion",
            })
        for class_name in ("large_deletion", "cnv_gain_loss"):
            observations.append({
                "domain": D2, "event_id": "SLOT-D2-EVENT", "arm_id": long_arm,
                "stratum_id": long_stratum, "unit_id": locations[0][2],
                "scheduled_time": long_time, "structural_event_class": class_name, "role": class_name,
            })
        for index in range(12):
            event_id = f"DOUBLE-{index:02d}-" + "E" * 180
            location = (long_arm, long_stratum, f"D-UNIT-{index:02d}-" + "U" * 185)
            for domain, field, value in (
                (D2, "structural_event_class", "large_deletion"),
                (D3, "lesion_class", "intended_on_target_edit"),
            ):
                observations.append({
                    "domain": domain, "event_id": event_id, "arm_id": location[0],
                    "stratum_id": location[1], "unit_id": location[2],
                    "scheduled_time": Decimal(8), "role": value, field: value,
                })
        for arm, stratum, unit in locations:
            observations.append({
                "domain": D3, "event_id": long_event, "arm_id": arm, "stratum_id": stratum,
                "unit_id": unit, "scheduled_time": Decimal(8),
                "lesion_class": "intended_on_target_edit", "role": "intended_on_target_edit",
            })
        for lesion_class in ("intended_on_target_edit", "off_target_snv_indel"):
            observations.append({
                "domain": D3, "event_id": "SLOT-D3-EVENT", "arm_id": long_arm,
                "stratum_id": long_stratum, "unit_id": locations[0][2],
                "scheduled_time": long_time, "lesion_class": lesion_class,
                "role": "intended_on_target_edit",
            })
        d2_document = {
            "research_scope": {
                "d2_structural_classes": {
                    name: {"required": False, "trigger": "not_applicable"}
                    for name in empirical.D2_STRUCTURAL_CLASSES
                },
            },
            "index_exposure": {"multiplex": False, "component_set": {}},
        }
        d3_document = {"model_class": "animal"}
        registries = {"observations": observations}
        for label, helper, document in (
            ("D2", empirical._add_d2_specific_issues, d2_document),
            ("D3", empirical._add_d3_specific_issues, d3_document),
        ):
            with self.subTest(helper=label):
                issues = RecordingIssues(empirical._WorkBudget())
                self.assertIsNone(helper(document, registries, issues))
                self.assertTrue(issues.reasons)
                self.assertTrue(issues.raw_message_bytes)
                self.assertLessEqual(
                    max(issues.raw_message_bytes), empirical.MAX_BLOCKING_REASON_TEXT_BYTES
                )
                for reason in issues.reasons:
                    self.assertLessEqual(
                        len(reason.encode("utf-8")), empirical.MAX_BLOCKING_REASON_TEXT_BYTES
                    )
                    self.assertNotIn("0" * 100, reason)
        with mock.patch.object(empirical, "MAX_BLOCKING_REASON_BYTES", 64):
            with self.assertRaisesRegex(ValueError, "blocking reason bytes exceed"):
                empirical._add_d2_specific_issues(
                    d2_document, registries, empirical._Issues(empirical._WorkBudget())
                )

    def test_d5_d6_neoplasia_diagnostics_compact_decimal_and_identifier(self):
        long_unit = "UNIT-" + "U" * 195
        long_time = NoFullStringDecimal("8." + "0" * 1000)
        missing_time = NoFullStringDecimal("9." + "0" * 1000)
        registries = {
            "requirements": [{"requirement_id": "R5", "role": "incident_neoplasia_incidence"}],
            "observations": [
                {
                    "domain": D5, "requirement_id": "R5", "detection_status": "positive",
                    "pathology_confirmation_status": "confirmed_positive", "lesion_behaviour": "malignant",
                    "organism_incidence_status": "positive", "ascertainment_source": "autopsy",
                    "unit_id": long_unit, "scheduled_time": long_time, "lesion_relation": "primary",
                },
                {
                    "domain": D6, "role": "late_surveillance_ascertainment", "unit_id": long_unit,
                    "scheduled_time": missing_time, "late_event_type": "new_primary",
                    "detection_status": "positive",
                },
                {
                    "domain": D6, "role": "late_surveillance_ascertainment", "unit_id": long_unit,
                    "scheduled_time": long_time, "late_event_type": "metastasis",
                    "detection_status": "positive",
                },
                {
                    "domain": D6, "role": "late_surveillance_ascertainment", "unit_id": long_unit,
                    "scheduled_time": long_time, "late_event_type": "none",
                    "detection_status": "negative",
                },
            ],
        }
        issues = RecordingIssues(empirical._WorkBudget())
        self.assertIsNone(
            empirical._add_d5_d6_neoplasia_consistency_issues(registries, issues)
        )
        self.assertEqual(3, len(issues.reasons))
        self.assertIn("d6_late_neoplasm_confirmation_missing", issues.codes)
        self.assertIn("d5_d6_neoplasia_mismatch", issues.codes)
        self.assertLessEqual(
            max(issues.raw_message_bytes), empirical.MAX_BLOCKING_REASON_TEXT_BYTES
        )
        for reason in issues.reasons:
            self.assertLessEqual(
                len(reason.encode("utf-8")), empirical.MAX_BLOCKING_REASON_TEXT_BYTES
            )
            self.assertNotIn("0" * 100, reason)

    def test_d6_at_risk_collection_streams_within_transient_memory_bound(self):
        long_ids = [f"UNIT-{index:04d}-" + "U" * 180 for index in range(400)]
        units = [
            {"unit_id": unit_id, "terminal_disposition": "survived_to_horizon", "terminal_time": Decimal(10)}
            for unit_id in long_ids
        ]
        arms = [
            {"arm_id": f"ARM-{index:03d}", "exposure_group": "index_exposure", "allocated_unit_ids": []}
            for index in range(64)
        ]
        risk_sets = [
            {
                "arm_id": f"ARM-{index:03d}",
                "allocated_unit_ids": [],
                "at_risk_through_final_unit_ids": list(long_ids),
                "death_before_late_unit_ids": [],
                "death_during_late_unit_ids": [],
                "lost_to_followup_unit_ids": [],
                "withdrawn_unit_ids": [],
                "competing_event_unit_ids": [],
                "unknown_late_status_unit_ids": [],
                "per_organ_covered_unit_ids": {"ORGAN": []},
            }
            for index in range(64)
        ]
        cessation = {
            "provenance": {"record_kind": "measured", "source_description": "probe", "source_locator": "probe"},
            "administration_cessation_status": "closed",
            "administration_cessation_time": Decimal(5),
            "activity_clearance": {
                "editor_state": "ceased", "editor_clearance_time": Decimal(6),
                "vector_state": "ceased", "vector_clearance_time": Decimal(6),
            },
            "vector_persistence": {"measured": True, "state": "absent", "persistent_unit_ids": []},
            "edit_persistence": {"measured": True, "state": "absent", "persistent_unit_ids": []},
            "lesion_clone_persistence": {
                "measured": True, "clone_state": "absent", "lesion_state": "absent", "persistent_unit_ids": [],
            },
            "late_surveillance": {
                "final_ascertainment_time": Decimal(10),
                "risk_based_late_horizon": Decimal(10),
                "late_period_start_time": Decimal(6),
                "post_cessation_ascertainment_times": [Decimal(6), Decimal(10)],
                "continuous_registry_or_vital_coverage": False,
                "continuous_coverage_source": None,
                "continuous_coverage_start": None,
                "continuous_coverage_end": None,
                "late_risk_sets": risk_sets,
            },
        }
        document = {
            "maximum_followup": Decimal(100),
            "index_exposure": {"administration_times": [Decimal(1)]},
            "research_scope": {
                "pathology_scope": {"organ_tissue_ids": ["ORGAN"], "organ_tissue_exclusions": {}},
            },
        }
        registries = {
            "cessation_design": cessation,
            "units": units,
            "arms": arms,
            "observations": [],
            "requirements": [],
        }
        issues = RecordingIssues(empirical._WorkBudget())
        tracemalloc.start()
        try:
            self.assertIsNone(empirical._add_d6_specific_issues(document, registries, issues))
            _current, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 1_500_000)
        erased = [reason for reason in issues.reasons if "erases at-risk units" in reason]
        self.assertEqual(64, len(erased))
        self.assertTrue(all("(400 total, 392 omitted)" in reason for reason in erased))
        self.assertLessEqual(max(issues.raw_message_bytes), empirical.MAX_BLOCKING_REASON_TEXT_BYTES)
        self.assertLess(issues.reason_bytes, empirical.MAX_BLOCKING_REASON_BYTES)

    def test_diagnostic_decimal_compaction_is_lazy_on_no_issue_paths(self):
        with mock.patch.object(
            empirical, "_compact_diagnostic_decimal", wraps=empirical._compact_diagnostic_decimal
        ) as decimal_mock:
            self.assert_eligible(copy.deepcopy(self.animal))
        self.assertEqual(0, decimal_mock.call_count)

        class ProbeDecimal(Decimal):
            as_tuple_calls = 0

            def as_tuple(self):
                type(self).as_tuple_calls += 1
                return super().as_tuple()

            def __str__(self):
                raise AssertionError("full Decimal string conversion used")

            def __repr__(self):
                raise AssertionError("full Decimal repr conversion used")

            def __format__(self, spec):
                raise AssertionError("full Decimal format conversion used")

        ProbeDecimal.as_tuple_calls = 0
        d1_d6_observations = [
            {
                "domain": D1, "role": "downstream_clone_lesion_persistence", "unit_id": "TEST-U-ELIGIBLE",
                "scheduled_time": ProbeDecimal(1), "detection_status": "positive", "persistence_state": "present",
            },
            {
                "domain": D6, "role": "lesion_clone_persistence", "unit_id": "TEST-U-ELIGIBLE",
                "scheduled_time": ProbeDecimal(2), "clone_persistence_state": "persistent",
                "lesion_persistence_state": "persistent",
            },
            {
                "domain": D1, "role": "edit_persistence", "unit_id": "TEST-U-ELIGIBLE",
                "scheduled_time": ProbeDecimal(1), "detection_status": "positive", "persistence_state": "present",
            },
            {
                "domain": D6, "role": "edit_persistence", "unit_id": "TEST-U-ELIGIBLE",
                "scheduled_time": ProbeDecimal(2), "persistence_state": "persistent",
            },
            {
                "domain": D1, "role": "vector_genome_presence", "unit_id": "TEST-U-ELIGIBLE",
                "scheduled_time": ProbeDecimal(1), "detection_status": "positive", "persistence_state": "present",
            },
            {
                "domain": D6, "role": "vector_genome_persistence", "unit_id": "TEST-U-ELIGIBLE",
                "scheduled_time": ProbeDecimal(2), "persistence_state": "persistent",
            },
            {
                "domain": D1, "role": "editor_biological_activity", "unit_id": "TEST-U-ELIGIBLE",
                "scheduled_time": ProbeDecimal(1), "detection_status": "positive", "persistence_state": "present",
            },
            {
                "domain": D1, "role": "vector_biological_activity", "unit_id": "TEST-U-ELIGIBLE",
                "scheduled_time": ProbeDecimal(1), "detection_status": "positive", "persistence_state": "present",
            },
            {
                "domain": D6, "role": "editor_and_vector_activity_clearance", "unit_id": "TEST-U-ELIGIBLE",
                "scheduled_time": ProbeDecimal(2), "editor_activity_state": "persistent",
                "vector_activity_state": "persistent",
            },
        ]
        issues = empirical._Issues(empirical._WorkBudget())
        self.assertIsNone(
            empirical._add_d1_d6_consistency_issues({"observations": d1_d6_observations}, issues)
        )
        self.assertEqual([], issues.reasons)
        neoplasia_registries = {
            "requirements": [{"requirement_id": "R5", "role": "incident_neoplasia_incidence"}],
            "observations": [
                {
                    "domain": D5, "requirement_id": "R5", "detection_status": "positive",
                    "pathology_confirmation_status": "confirmed_positive", "lesion_behaviour": "malignant",
                    "organism_incidence_status": "positive", "ascertainment_source": "autopsy",
                    "unit_id": "TEST-U-ELIGIBLE", "scheduled_time": ProbeDecimal(1),
                    "lesion_relation": "primary",
                },
                {
                    "domain": D6, "role": "late_surveillance_ascertainment", "unit_id": "TEST-U-ELIGIBLE",
                    "scheduled_time": ProbeDecimal(1), "late_event_type": "new_primary",
                    "detection_status": "positive",
                },
            ],
        }
        neoplasia_issues = empirical._Issues(empirical._WorkBudget())
        self.assertIsNone(
            empirical._add_d5_d6_neoplasia_consistency_issues(neoplasia_registries, neoplasia_issues)
        )
        self.assertEqual([], neoplasia_issues.reasons)
        self.assertEqual(0, ProbeDecimal.as_tuple_calls)

    def test_issues_reason_bytes_are_per_instance_while_budget_aggregates(self):
        budget = empirical._WorkBudget()
        first = empirical._Issues(budget)
        second = empirical._Issues(budget)
        first.add("first_code", "a" * 20)
        second.add("second_code", "b" * 30)
        self.assertEqual(20, first.reason_bytes)
        self.assertEqual(30, second.reason_bytes)
        self.assertEqual(50, budget.blocking_reason_bytes)
        first.add("first_code", "a" * 20)
        self.assertEqual(20, first.reason_bytes)
        self.assertEqual(30, second.reason_bytes)
        self.assertEqual(50, budget.blocking_reason_bytes)

        capped_budget = empirical._WorkBudget()
        one = empirical._Issues(capped_budget)
        two = empirical._Issues(capped_budget)
        with mock.patch.object(empirical, "MAX_BLOCKING_REASON_BYTES", 50):
            one.add("one_code", "x" * 25)
            two.add("two_code", "y" * 25)
            self.assertEqual(25, one.reason_bytes)
            self.assertEqual(25, two.reason_bytes)
            self.assertEqual(50, capped_budget.blocking_reason_bytes)
            with self.assertRaisesRegex(ValueError, "blocking reason bytes exceed"):
                two.add("overflow_code", "z")
            self.assertEqual(25, one.reason_bytes)
            self.assertEqual(25, two.reason_bytes)
            self.assertEqual(50, capped_budget.blocking_reason_bytes)
            self.assertEqual(1, len(two.reasons))

    def test_issue_reason_budget_charging_is_atomic_on_count_and_byte_failures(self):
        count_budget = empirical._WorkBudget()
        count_issues = empirical._Issues(count_budget)
        with (
            mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 2),
            mock.patch.object(empirical, "MAX_BLOCKING_REASON_BYTES", 1_000),
        ):
            count_issues.add("first_code", "first")
            count_issues.add("second_code", "second")
            prior_reasons = list(count_issues.reasons)
            prior_codes = list(count_issues.codes)
            prior_reason_bytes = count_issues.reason_bytes
            prior_budget_count = count_budget.blocking_reasons
            prior_budget_bytes = count_budget.blocking_reason_bytes
            self.assertEqual(prior_budget_count, 2)
            self.assertGreater(prior_budget_bytes, 0)
            with self.assertRaisesRegex(ValueError, "blocking reasons exceed 2"):
                count_issues.add("third_code", "third")
            self.assertEqual(count_budget.blocking_reasons, prior_budget_count)
            self.assertEqual(count_budget.blocking_reason_bytes, prior_budget_bytes)
            self.assertEqual(count_issues.reason_bytes, prior_reason_bytes)
            self.assertEqual(count_issues.reasons, prior_reasons)
            self.assertEqual(count_issues.codes, prior_codes)
            self.assertNotIn("third", count_issues._reason_set)
            self.assertNotIn("third_code", count_issues.codes)
        byte_budget = empirical._WorkBudget()
        byte_issues = empirical._Issues(byte_budget)
        with (
            mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 10),
            mock.patch.object(empirical, "MAX_BLOCKING_REASON_BYTES", 10),
        ):
            byte_issues.add("first_code", "12345")
            prior_reasons = list(byte_issues.reasons)
            prior_codes = list(byte_issues.codes)
            prior_reason_bytes = byte_issues.reason_bytes
            prior_budget_count = byte_budget.blocking_reasons
            prior_budget_bytes = byte_budget.blocking_reason_bytes
            self.assertEqual(prior_budget_count, 1)
            self.assertEqual(prior_budget_bytes, 5)
            with self.assertRaisesRegex(ValueError, "blocking reason bytes exceed 10"):
                byte_issues.add("second_code", "123456")
            self.assertEqual(byte_budget.blocking_reasons, prior_budget_count)
            self.assertEqual(byte_budget.blocking_reason_bytes, prior_budget_bytes)
            self.assertEqual(byte_issues.reason_bytes, prior_reason_bytes)
            self.assertEqual(byte_issues.reasons, prior_reasons)
            self.assertEqual(byte_issues.codes, prior_codes)
            self.assertNotIn("123456", byte_issues._reason_set)
            self.assertNotIn("second_code", byte_issues.codes)

    def test_d1_d6_consistency_indexes_avoid_per_record_rescans(self):
        class CountingDecimal(Decimal):
            comparisons = 0

            def __lt__(self, other):
                type(self).comparisons += 1
                return Decimal.__lt__(self, other)

            def __le__(self, other):
                type(self).comparisons += 1
                return Decimal.__le__(self, other)

            def __gt__(self, other):
                type(self).comparisons += 1
                return Decimal.__gt__(self, other)

            def __ge__(self, other):
                type(self).comparisons += 1
                return Decimal.__ge__(self, other)

            def __eq__(self, other):
                type(self).comparisons += 1
                return Decimal.__eq__(self, other)

            __hash__ = Decimal.__hash__

        class CountingObservation(dict):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.reads = {}

            def __getitem__(self, key):
                self.reads[key] = self.reads.get(key, 0) + 1
                return super().__getitem__(key)

        class CountingObservations(list):
            def __init__(self, values):
                super().__init__(values)
                self.iterations = 0

            def __iter__(self):
                self.iterations += 1
                return super().__iter__()

        d1_count = 64
        d6_count = 16
        unit_id = "TEST-U-PERF"
        observations = []
        d1_records_by_role = {}
        for role in (
            "downstream_clone_lesion_persistence",
            "edit_persistence",
            "vector_genome_presence",
            "editor_biological_activity",
            "vector_biological_activity",
        ):
            records = []
            for index in range(d1_count):
                record = CountingObservation(
                    domain=D1, role=role, unit_id=unit_id,
                    scheduled_time=CountingDecimal(100 + index),
                    detection_status="positive", persistence_state="present",
                )
                records.append(record)
                observations.append(record)
            d1_records_by_role[role] = records
        for time_index in range(d6_count):
            d6_time = Decimal(time_index)
            observations.append({
                "domain": D6, "role": "lesion_clone_persistence", "unit_id": unit_id,
                "scheduled_time": d6_time, "clone_persistence_state": "persistent",
                "lesion_persistence_state": "persistent",
            })
            for role in ("edit_persistence", "vector_genome_persistence"):
                observations.append({
                    "domain": D6, "role": role, "unit_id": unit_id,
                    "scheduled_time": d6_time, "persistence_state": "persistent",
                })
            observations.append({
                "domain": D6, "role": "editor_and_vector_activity_clearance", "unit_id": unit_id,
                "scheduled_time": d6_time, "editor_activity_state": "persistent",
                "vector_activity_state": "persistent",
            })
        countable_observations = CountingObservations(observations)
        issues = empirical._Issues(empirical._WorkBudget())
        CountingDecimal.comparisons = 0
        self.assertIsNone(
            empirical._add_d1_d6_consistency_issues({"observations": countable_observations}, issues)
        )
        comparison_count = CountingDecimal.comparisons
        self.assertEqual(
            {
                "d1_d6_persistence_mismatch", "d1_d6_edit_persistence_mismatch",
                "d1_d6_vector_persistence_mismatch", "d1_d6_activity_state_mismatch",
            },
            set(issues.codes),
        )
        self.assertLessEqual(countable_observations.iterations, 1)
        for role, records in d1_records_by_role.items():
            reads = sum(record.reads.get("scheduled_time", 0) for record in records)
            self.assertLessEqual(reads, d1_count, role)
        self.assertLessEqual(comparison_count, 12 * (d1_count + d6_count))

    def test_h4_provenance_record_kind_counts_and_m4_unique_blocking_reasons(self):
        demo_doc = load_genomic_instability_oncogenic_empirical_input(EXAMPLE_PATH)
        demo_report = assess_genomic_instability_oncogenic_empirical_input(demo_doc)
        self.assertEqual({"synthetic": 10}, demo_report["resource_usage"]["record_kind_counts"])
        self.assertEqual(
            len(demo_report["research_completeness"]["blocking_reasons"]),
            len(set(demo_report["research_completeness"]["blocking_reasons"])),
        )
        measured_root = copy.deepcopy(demo_doc)
        measured_root["provenance"]["record_kind"] = "measured"
        measured_report = assess_genomic_instability_oncogenic_empirical_input(measured_root)
        self.assertEqual(
            {"measured": 1, "synthetic": 9},
            measured_report["resource_usage"]["record_kind_counts"],
        )

    def test_m1_3_ansi_escape_and_100kb_key_bounded_escaped_error(self):
        huge_ansi_key = "\x1b[31m" + ("k" * 100_000)
        doc = copy.deepcopy(load_genomic_instability_oncogenic_empirical_input(EXAMPLE_PATH))
        doc[huge_ansi_key] = 1
        with self.assertRaises(ValueError) as caught:
            assess_genomic_instability_oncogenic_empirical_input(doc)
        msg = str(caught.exception)
        self.assertNotIn("\x1b", msg)
        self.assertIn("\\x1b", msg)
        self.assertLessEqual(len(msg.encode("utf-8")), 512)

        escaped_key = "\\u001b[31m" + ("k" * 100_000)
        dup_raw = f'{{"{escaped_key}": 1, "{escaped_key}": 2}}'.encode("utf-8")
        with mock.patch.object(empirical, "MAX_JSON_KEY_CHARS", 200_000):
            with self.assertRaises(ValueError) as dup_caught:
                empirical._bounded_json_loads(dup_raw)
        dup_msg = str(dup_caught.exception)
        self.assertNotIn("\x1b", dup_msg)
        self.assertIn("\\x1b", dup_msg)
        self.assertLessEqual(len(dup_msg.encode("utf-8")), 256)

    def test_non_ascii_utf8_cli_under_ascii_stdio_encoding(self):
        document = copy.deepcopy(load_genomic_instability_oncogenic_empirical_input(EXAMPLE_PATH))
        document["provenance"]["source_description"] = "SYNTHETIC TEST-ONLY Δ漢字🙂 provenance"
        expected = encode_genomic_instability_oncogenic_empirical(
            assess_genomic_instability_oncogenic_empirical_input(document)
        )
        self.assertIn("Δ漢字🙂".encode("utf-8"), expected)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "nonascii-input.json"
            target = root / "nonascii-report.json"
            source.write_bytes(
                (json.dumps(document, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
            )
            env = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING="ascii")
            run = subprocess.run(
                [sys.executable, "-B", "-m", "baseevidence.cli",
                 "assess-genomic-instability-oncogenic-evidence",
                 "--dataset", str(source), "--out", str(target)],
                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(0, run.returncode, run.stderr.decode("utf-8", "replace"))
            self.assertEqual(expected, run.stdout)
            self.assertEqual(expected, target.read_bytes())

    def test_h8_design_reporting_and_d2_specific_negative_gates(self):
        base = measured_animal_document()
        for field, value, expected_code in (
            ("provenance", {**base["design_reporting"]["provenance"], "record_kind": "synthetic"}, "design_reporting_provenance_not_measured"),
            ("sample_size_rationale_status", "incomplete", "missing_sample_size_rationale"),
            ("allocation_reporting_status", "incomplete", "missing_allocation_reporting"),
            ("blinding_reporting_status", "incomplete", "missing_blinding_reporting"),
        ):
            with self.subTest(design_reporting_field=field):
                doc = copy.deepcopy(base)
                doc["design_reporting"][field] = value
                report = assess_genomic_instability_oncogenic_empirical_input(doc)
                self.assertFalse(report["evidence_gates"][D1]["gate_passed_for_research_evidence"])
                self.assertIn(expected_code, report["evidence_gates"][D1]["blocking_codes"])

        # D2-specific negative gates:
        # 1) Missing required fixed structural classes
        doc_no_d2 = copy.deepcopy(base)
        for cls_spec in doc_no_d2["research_scope"]["d2_structural_classes"].values():
            cls_spec["required"] = False
            cls_spec["trigger"] = "not_applicable"
        rep_no_d2 = assess_genomic_instability_oncogenic_empirical_input(doc_no_d2)
        self.assertIn("d2_fixed_structural_class_missing", rep_no_d2["evidence_gates"][D2]["blocking_codes"])

        # 2) Multiplex trigger mismatch when index_exposure.multiplex is False
        doc_multiplex = copy.deepcopy(base)
        doc_multiplex["index_exposure"]["multiplex"] = False
        first_d2 = next(iter(doc_multiplex["research_scope"]["d2_structural_classes"].values()))
        first_d2["required"] = True
        first_d2["trigger"] = "multiplex"
        rep_multiplex = assess_genomic_instability_oncogenic_empirical_input(doc_multiplex)
        self.assertIn("d2_multiplex_trigger_mismatch", rep_multiplex["evidence_gates"][D2]["blocking_codes"])

        # 3) D2 event_id reused across different units & class/role conflict within unit
        doc_reuse = copy.deepcopy(base)
        d2_obs = [item for item in doc_reuse["observations"] if item["domain"] == D2 and item["event_id"] is not None]
        self.assertGreaterEqual(len(d2_obs), 2)
        other_unit = next(item for item in d2_obs if item["unit_id"] != d2_obs[0]["unit_id"])
        other_unit["event_id"] = d2_obs[0]["event_id"]
        rep_reuse = assess_genomic_instability_oncogenic_empirical_input(doc_reuse)
        self.assertIn("d2_event_identity_reused_across_units", rep_reuse["evidence_gates"][D2]["blocking_codes"])

        doc_conflict = copy.deepcopy(base)
        d2_same = [item for item in doc_conflict["observations"] if item["domain"] == D2 and item["event_id"] is not None]
        same_unit = [item for item in d2_same if item["unit_id"] == d2_same[0]["unit_id"]]
        self.assertGreaterEqual(len(same_unit), 2)
        same_unit[1]["event_id"] = same_unit[0]["event_id"]
        same_unit[1]["structural_event_class"] = (
            "intrachromosomal_translocation"
            if same_unit[0]["structural_event_class"] != "intrachromosomal_translocation"
            else "large_deletion"
        )
        rep_conflict = assess_genomic_instability_oncogenic_empirical_input(doc_conflict)
        self.assertIn("d2_event_identity_class_role_conflict", rep_conflict["evidence_gates"][D2]["blocking_codes"])

    def test_followup_d1_d6_consistency_zero_d1_persistent_and_ceased_vs_present(self):
        # 1) D6 persistent units with ZERO D1 records across lesion/edit/vector persistence roles
        zero_d1_observations = [
            {
                "domain": D6, "role": "lesion_clone_persistence", "unit_id": "TEST-U-ZERO-D1",
                "scheduled_time": Decimal(4), "clone_persistence_state": "persistent",
                "lesion_persistence_state": "persistent",
            },
            {
                "domain": D6, "role": "edit_persistence", "unit_id": "TEST-U-ZERO-D1",
                "scheduled_time": Decimal(4), "persistence_state": "persistent",
            },
            {
                "domain": D6, "role": "vector_genome_persistence", "unit_id": "TEST-U-ZERO-D1",
                "scheduled_time": Decimal(4), "persistence_state": "persistent",
            },
        ]
        issues = empirical._Issues(empirical._WorkBudget())
        empirical._add_d1_d6_consistency_issues({"observations": zero_d1_observations}, issues)
        self.assertEqual(
            {
                "d1_d6_persistence_mismatch",
                "d1_d6_edit_persistence_mismatch",
                "d1_d6_vector_persistence_mismatch",
            },
            set(issues.codes),
        )

        # 2) Same-time transition contradiction: D1 downstream positive/present at t=4 vs D6 ceased (non-persistent) at t=4
        ceased_vs_present = [
            {
                "domain": D1, "role": "downstream_clone_lesion_persistence", "unit_id": "TEST-U-CEASED",
                "scheduled_time": Decimal(4), "detection_status": "positive", "persistence_state": "present",
            },
            {
                "domain": D6, "role": "lesion_clone_persistence", "unit_id": "TEST-U-CEASED",
                "scheduled_time": Decimal(4), "clone_persistence_state": "ceased",
                "lesion_persistence_state": "ceased",
            },
        ]
        issues2 = empirical._Issues(empirical._WorkBudget())
        empirical._add_d1_d6_consistency_issues({"observations": ceased_vs_present}, issues2)
        self.assertIn("d1_d6_persistence_mismatch", set(issues2.codes))


class GenomicInstabilityNativeOutputPublicationTests(
    NativeOutputPublicationRegressionMixin, unittest.TestCase
):
    native_command = "assess-genomic-instability-oncogenic-evidence"
    native_dataset = EXAMPLE_PATH
    native_temporary_prefix = ""


if __name__ == "__main__":
    unittest.main()
