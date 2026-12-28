import copy
import hashlib
import io
import json
import math
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence import cli as cli_module
from baseevidence import pigmentation_empirical as empirical
from baseevidence.cli import main
from baseevidence.pigmentation_empirical import (
    D2_QC_COMPONENTS,
    D3_CLONAL_QC_COMPONENTS,
    D3_QC_COMPONENTS,
    D4_QC_COMPONENTS,
    D5_QC_COMPONENTS_BY_TISSUE,
    D5_REQUIRED_ROLES_BY_TISSUE,
    D5_SUBGATE_BY_TISSUE,
    D6_ANIMAL_QC_COMPONENTS,
    D6_HUMAN_QC_COMPONENTS,
    D6_IRIS_LESION_KINDS,
    D6_ORGAN_GRID,
    D6_SKIN_HAIR_LESION_KINDS,
    assess_pigmentation_evidence_input,
    encode_pigmentation_evidence,
    load_pigmentation_evidence_input,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMO_PATH = REPO_ROOT / "examples" / "pigmentation_empirical_demo.json"

D1 = "pigmentation_evidence.visible_color_phenotype"
D2 = "pigmentation_evidence.melanocyte_and_melanin_state"
D3 = "pigmentation_evidence.clonal_spatial_distribution"
D4 = "pigmentation_evidence.genomic_chromatin_safety"
D5 = "pigmentation_evidence.tissue_specific_function"
D6 = "pigmentation_evidence.oncogenic_outcomes"
D7 = "pigmentation_evidence.post_withdrawal_durability"


def encoded(document):
    return (json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def encodes_compact(document):
    return json.dumps(document, separators=(",", ":"), allow_nan=False).encode("utf-8")


def provenance(kind="measured"):
    return {
        "record_kind": kind,
        "source_description": f"TEST-ONLY synthetic {kind}-looking fixture; all values invented",
        "source_locator": "TEST-ONLY://pigmentation/human-skin",
    }


def synthetic_document():
    return json.loads(DEMO_PATH.read_text(encoding="utf-8"))


def unit(uid):
    return {
        "unit_id": uid,
        "provenance": provenance(),
        "description": "TEST-ONLY independent unit",
        "site_id": "site-skin",
        "sex": "female",
        "genetic_background_id": "adult-human-cohort",
        "age_cohort_class": "adult",
        "baseline_pigmentation_class": "medium",
    }


def assert_common(domain, assay_id, kind, qc_kind, components, qc_records, assays):
    assays.append({
        "assay_id": assay_id,
        "domain": domain,
        "kind": kind,
        "provenance": provenance(),
        "direct_empirical": True,
        "direct_measurement": True,
        "description": f"TEST-ONLY direct {domain} assay",
    })
    for index, component in enumerate(components):
        qc_records.append({
            "qc_id": f"qc-{assay_id}-{component}",
            "assay_id": assay_id,
            "kind": qc_kind,
            "component": component,
            "status": "passed",
            "provenance": provenance(),
            "direct_empirical": True,
            "direct_measurement": True,
            "description": f"TEST-ONLY passed {component} QC",
        })


def base_obs(oid, domain, endpoint_id, assay_id, unit_id, arm_id, mk, time, unit_text, *, specimen_context="in_vivo_target_site", compartment_id="comp-skin", region_id=None, batch_id=None, native_value=None, clone_partition=None, color_values=None, surveillance_findings=None):
    record = {
        "observation_id": oid,
        "domain": domain,
        "endpoint_id": endpoint_id,
        "assay_id": assay_id,
        "unit_id": unit_id,
        "arm_id": arm_id,
        "site_id": "site-skin",
        "compartment_id": compartment_id,
        "phase": "baseline" if mk in ("baseline_visible_color", "baseline_measurement") else "post_withdrawal" if mk == "post_withdrawal_measurement" else "final",
        "measurement_kind": mk,
        "time": time,
        "status": "measured",
        "provenance": provenance(),
        "direct_empirical": True,
        "direct_measurement": True,
        "native_unit": unit_text,
        "specimen_context": specimen_context,
    }
    if region_id is not None:
        record["region_id"] = region_id
    if batch_id is not None:
        record["batch_id"] = batch_id
    if native_value is not None:
        record["native_value"] = native_value
    if clone_partition is not None:
        record["clone_partition"] = clone_partition
    if color_values is not None:
        record["color_values"] = color_values
    if surveillance_findings is not None:
        record["surveillance_findings"] = surveillance_findings
    return record


def schedule(horizon, kinds):
    return {
        "prespecified": True,
        "required_assessments": [
            {"time": 0, "measurement_kind": kinds[0]},
            {"time": horizon, "measurement_kind": kinds[1]},
        ],
        "final_required_horizon": horizon,
        "description": "TEST-ONLY prespecified baseline/final schedule",
    }


def common_ledger(status, endpoints):
    return {
        "status": status,
        "provenance": provenance(),
        "design": {"mode": "parallel_independent", "description": "TEST-ONLY parallel arms"},
        "treated_arm_ids": ["arm-treated"],
        "comparator_arm_ids": ["arm-vehicle"],
        "required_endpoint_ids": endpoints,
        "endpoint_prespecified": True,
        "limitations": "TEST-ONLY declaration only.",
    }


def measured_document():
    D1 = "pigmentation_evidence.visible_color_phenotype"
    D2 = "pigmentation_evidence.melanocyte_and_melanin_state"
    D3 = "pigmentation_evidence.clonal_spatial_distribution"
    D4 = "pigmentation_evidence.genomic_chromatin_safety"
    D5 = "pigmentation_evidence.tissue_specific_function"
    D6 = "pigmentation_evidence.oncogenic_outcomes"
    D7 = "pigmentation_evidence.post_withdrawal_durability"
    endpoints = []
    assays = []
    qc_records = []
    observations = []

    def add_observation(record):
        observations.append(record)
        return record

    endpoints.append({
        "endpoint_id": "ep-color",
        "domain": D1,
        "role": "direct_visible_color_skin",
        "site_id": "site-skin",
        "compartment_id": "comp-skin",
        "description": "TEST-ONLY calibrated multi-channel visible color",
    })
    assays.append({
        "assay_id": "assay-color",
        "domain": D1,
        "kind": "calibrated_multi_channel_visible_color_assay",
        "provenance": provenance(),
        "direct_empirical": True,
        "direct_measurement": True,
        "description": "TEST-ONLY calibrated colorimetry",
        "method_id": "colorimetry-1",
        "color_space": "CIELAB",
        "illuminant": "D65",
        "observer_geometry": "10deg_0_45",
        "device": "spectrophotometer-1",
        "calibration_reference": "white-tile",
        "color_channels": ["L", "a", "b"],
        "native_unit": "CIELAB_D65_10deg",
    })
    qc_records.append({
        "qc_id": "qc-color-color_calibration",
        "assay_id": "assay-color",
        "kind": "visible_color_calibration_qc",
        "component": "color_calibration",
        "status": "passed",
        "provenance": provenance(),
        "direct_empirical": True,
        "direct_measurement": True,
        "description": "TEST-ONLY passed color calibration QC",
    })

    d2_specs = [
        ("d2-density", "direct_melanocyte_density_or_fraction", "cells/mm2", 1200.0, 1450.0),
        ("d2-eumelanin", "direct_eumelanin_content", "ng/mm2", 20.0, 30.0),
        ("d2-pheomelanin", "direct_pheomelanin_content", "ng/mm2", 28.0, 26.0),
        ("d2-lineage", "direct_lineage_identity_retention", "fraction", 0.95, 0.96),
    ]
    d2_meta = {}
    for suffix, role, unit_text, base_value, final_value in d2_specs:
        eid = f"ep-{suffix}"
        aid = f"assay-{suffix}"
        d2_meta[suffix] = (eid, aid, role, unit_text, base_value, final_value)
        endpoints.append({
            "endpoint_id": eid,
            "domain": D2,
            "role": role,
            "site_id": "site-skin",
            "compartment_id": "comp-skin",
            "description": f"TEST-ONLY {role}",
        })
        assert_common(D2, aid, "direct_melanocyte_melanin_assay", "direct_melanocyte_melanin_assay_qc", D2_QC_COMPONENTS, qc_records, assays)

    d3_specs = [
        ("d3-mel-dist", "direct_melanocyte_compartment_distribution", "fraction", 0.40, 0.48),
        ("d3-pig-dist", "direct_pigment_compartment_distribution", "fraction", 0.30, 0.35),
    ]
    d3_meta = {}
    for suffix, role, unit_text, base_value, final_value in d3_specs:
        eid = f"ep-{suffix}"
        aid = f"assay-{suffix}"
        d3_meta[suffix] = (eid, aid, role, unit_text, base_value, final_value)
        endpoints.append({
            "endpoint_id": eid,
            "domain": D3,
            "role": role,
            "site_id": "site-skin",
            "compartment_id": None,
            "description": f"TEST-ONLY {role}",
        })
        assert_common(D3, aid, "direct_compartment_spatial_clone_assay", "direct_compartment_spatial_clone_assay_qc", D3_QC_COMPONENTS + D3_CLONAL_QC_COMPONENTS, qc_records, assays)
    # spatial coverage endpoint
    endpoints.append({
        "endpoint_id": "ep-d3-spatial",
        "domain": D3,
        "role": "direct_spatial_coverage",
        "site_id": "site-skin",
        "compartment_id": None,
        "description": "TEST-ONLY direct spatial coverage",
    })
    assert_common(D3, "assay-d3-spatial", "direct_compartment_spatial_clone_assay", "direct_compartment_spatial_clone_assay_qc", D3_QC_COMPONENTS + D3_CLONAL_QC_COMPONENTS, qc_records, assays)
    endpoints.append({
        "endpoint_id": "ep-d3-clone",
        "domain": D3,
        "role": "direct_labeled_clone_partition",
        "site_id": "site-skin",
        "compartment_id": None,
        "description": "TEST-ONLY direct labeled clone partition",
    })
    assert_common(D3, "assay-d3-clone", "direct_compartment_spatial_clone_assay", "direct_compartment_spatial_clone_assay_qc", D3_QC_COMPONENTS + D3_CLONAL_QC_COMPONENTS, qc_records, assays)

    d4_specs = [
        ("d4-dna-damage", "direct_dna_damage", "lesions_per_mb", 0.5, 0.6),
        ("d4-mutation", "direct_mutation_burden", "mutations_per_mb", 1.0, 1.1),
        ("d4-cnv", "direct_copy_number_or_karyotype", "aberrations_per_cell", 0.05, 0.06),
        ("d4-accessibility", "direct_chromatin_accessibility", "fraction", 0.50, 0.52),
        ("d4-heterochromatin", "direct_heterochromatin_integrity", "fraction", 0.80, 0.79),
        ("d4-tp53", "direct_tp53_or_oncogene_clonal_selection", "clones_per_1000_cells", 0.20, 0.21),
    ]
    d4_meta = {}
    for suffix, role, unit_text, base_value, final_value in d4_specs:
        eid = f"ep-{suffix}"
        aid = f"assay-{suffix}"
        d4_meta[suffix] = (eid, aid, role, unit_text, base_value, final_value)
        endpoints.append({
            "endpoint_id": eid,
            "domain": D4,
            "role": role,
            "site_id": "site-skin",
            "compartment_id": "comp-skin",
            "description": f"TEST-ONLY {role}",
        })
        assert_common(D4, aid, "direct_genomic_chromatin_safety_assay", "direct_genomic_chromatin_safety_assay_qc", D4_QC_COMPONENTS, qc_records, assays)

    d5_specs = [
        ("d5-tewl", "direct_tewl", "g/m2/h", 12.0, 10.0),
        ("d5-barrier", "direct_barrier_recovery_challenge", "percent", 40.0, 30.0),
        ("d5-uv-erythema", "direct_uv_erythema_response", "erythema_score", 1.5, 1.2),
    ]
    d5_meta = {}
    for suffix, role, unit_text, base_value, final_value in d5_specs:
        eid = f"ep-{suffix}"
        aid = f"assay-{suffix}"
        d5_meta[suffix] = (eid, aid, role, unit_text, base_value, final_value)
        endpoints.append({
            "endpoint_id": eid,
            "domain": D5,
            "role": role,
            "site_id": "site-skin",
            "compartment_id": "comp-skin",
            "description": f"TEST-ONLY {role}",
        })
        assert_common(
            D5, aid, "direct_tissue_specific_function_assay", "direct_tissue_specific_function_assay_qc",
            D5_QC_COMPONENTS_BY_TISSUE["skin"], qc_records, assays,
        )

    endpoints.append({
        "endpoint_id": "ep-d6-surveillance",
        "domain": D6,
        "role": "direct_standardized_target_organ_surveillance",
        "site_id": "site-skin",
        "compartment_id": "comp-skin",
        "description": "TEST-ONLY standardized direct target-organ skin surveillance",
    })
    assert_common(
        D6, "assay-d6-surveillance", "direct_oncogenic_surveillance_pathology_assay",
        "direct_oncogenic_surveillance_pathology_assay_qc", D6_HUMAN_QC_COMPONENTS, qc_records, assays,
    )
    d6_lesion_definitions = [
        {
            "lesion_id": f"lesion-{kind}",
            "lesion_kind": kind,
            "definition": f"TEST-ONLY prespecified direct definition for {kind}.",
            "core_required": True,
        }
        for kind in sorted(D6_SKIN_HAIR_LESION_KINDS)
    ]
    d7_primary_info = {
        "ep-color": {
            "role": "direct_visible_color_skin", "assay_id": "assay-color", "compartments": ["comp-skin"],
            "kind": "color", "unit_text": "CIELAB_D65_10deg", "value": {"L": 59, "a": 11, "b": 19},
        },
    }
    d7_primary_ids = ["ep-color"]
    for suffix, (eid, aid, role, unit_text, _base, final_value) in d2_meta.items():
        d7_primary_info[eid] = {
            "role": role, "assay_id": aid, "compartments": ["comp-skin"], "kind": "scalar",
            "unit_text": unit_text, "value": final_value,
        }
        d7_primary_ids.append(eid)
    for suffix, (eid, aid, role, unit_text, _base, final_value) in d3_meta.items():
        d7_primary_info[eid] = {
            "role": role, "assay_id": aid, "compartments": ["comp-skin"], "kind": "scalar",
            "unit_text": unit_text, "value": final_value,
        }
        d7_primary_ids.append(eid)
    d7_primary_info["ep-d3-spatial"] = {
        "role": "direct_spatial_coverage", "assay_id": "assay-d3-spatial", "compartments": ["comp-skin"],
        "kind": "spatial", "unit_text": "fraction", "value": 0.45, "regions": ["region-1", "region-2"],
    }
    d7_primary_ids.append("ep-d3-spatial")
    d7_primary_info["ep-d3-clone"] = {
        "role": "direct_labeled_clone_partition", "assay_id": "assay-d3-clone", "compartments": ["comp-skin"],
        "kind": "clone_partition", "unit_text": "cells",
        "clone_counts": {"CLONE-1": 20, "CLONE-2": 10},
        "resolved_other_cells": 65, "unresolved_cells": 5, "total_sampled_cells": 100,
        "lod_bound": 0.01, "lod_unit": "fraction",
    }
    d7_primary_ids.append("ep-d3-clone")
    for suffix, (eid, aid, role, unit_text, _base, final_value) in d4_meta.items():
        d7_primary_info[eid] = {
            "role": role, "assay_id": aid, "compartments": ["comp-skin"], "kind": "scalar",
            "unit_text": unit_text, "value": final_value,
        }
        d7_primary_ids.append(eid)
    for suffix, (eid, aid, role, unit_text, _base, final_value) in d5_meta.items():
        d7_primary_info[eid] = {
            "role": role, "assay_id": aid, "compartments": ["comp-skin"], "kind": "scalar",
            "unit_text": unit_text, "value": final_value,
        }
        d7_primary_ids.append(eid)
    d7_endpoint_map = {}
    d7_endpoint_ids = []
    for index, primary_endpoint_id in enumerate(d7_primary_ids):
        info = d7_primary_info[primary_endpoint_id]
        d7_eid = f"ep-d7-{index}"
        d7_endpoint_map[primary_endpoint_id] = d7_eid
        d7_endpoint_ids.append(d7_eid)
        endpoints.append({
            "endpoint_id": d7_eid,
            "domain": D7,
            "role": info["role"],
            "site_id": "site-skin",
            "compartment_id": None,
            "primary_endpoint_id": primary_endpoint_id,
            "description": f"TEST-ONLY post-withdrawal repetition of {info['role']}",
        })

    units = [unit("u1"), unit("u2"), unit("u3"), unit("u4")]
    arms = []

    def add_arm(arm_id, role, comparator_kind, control_class, matched_to_treated, unit_ids, description):
        arm = {
            "arm_id": arm_id,
            "role": role,
            "comparator_kind": comparator_kind,
            "control_class": control_class,
            "matched_to_treated": matched_to_treated,
            "unit_ids": unit_ids,
            "description": description,
        }
        arms.append(arm)
        return arm

    add_arm("arm-treated", "treated", None, None, None, ["u1", "u2"], "TEST-ONLY treated arm")
    add_arm(
        "arm-vehicle", "comparator", "delivery_vector_withdrawal", "negative_control", True,
        ["u3", "u4"], "TEST-ONLY matched withdrawal comparator",
    )
    arm_units = [("arm-treated", "u1"), ("arm-treated", "u2"), ("arm-vehicle", "u3"), ("arm-vehicle", "u4")]
    for arm_id, uid in arm_units:
        # D1 observations
        for mk, time, values in (
            ("baseline_visible_color", 0, {"L": 60 + int(uid[-1]), "a": 10, "b": 18}),
            ("final_visible_color", 56, {"L": 58 + int(uid[-1]), "a": 12, "b": 20}),
        ):
            add_observation(base_obs(
                f"obs-color-{uid}-{mk}", D1, "ep-color", "assay-color", uid, arm_id, mk, time,
                "CIELAB_D65_10deg", color_values=values,
            ))
        # D2 observations
        for suffix, (eid, aid, role, unit_text, base_value, final_value) in d2_meta.items():
            for mk, time, value in (("baseline_measurement", 0, base_value), ("final_measurement", 56, final_value)):
                add_observation(base_obs(
                    f"obs-{suffix}-{uid}-{mk}", D2, eid, aid, uid, arm_id, mk, time, unit_text, native_value=value,
                ))
        # D3 observations (distribution, pigment, spatial 2 regions, clone partition)
        for suffix, (eid, aid, role, unit_text, base_value, final_value) in d3_meta.items():
            for mk, time, value in (("baseline_measurement", 0, base_value), ("final_measurement", 56, final_value)):
                add_observation(base_obs(
                    f"obs-{suffix}-{uid}-{mk}", D3, eid, aid, uid, arm_id, mk, time, unit_text, native_value=value,
                ))
        for mk, time, shift in (("baseline_measurement", 0, 0.0), ("final_measurement", 56, 0.05)):
            for region_index, region_value in enumerate((0.40, 0.42)):
                add_observation(base_obs(
                    f"obs-d3-spatial-{uid}-{mk}-r{region_index + 1}", D3, "ep-d3-spatial", "assay-d3-spatial", uid, arm_id,
                    mk, time, "fraction", native_value=region_value + shift, region_id=f"region-{region_index + 1}",
                ))
        for mk, time, counts in (
            ("baseline_measurement", 0, {"CLONE-1": 10, "CLONE-2": 5}),
            ("final_measurement", 56, {"CLONE-1": 20, "CLONE-2": 10}),
        ):
            add_observation(base_obs(
                f"obs-d3-clone-{uid}-{mk}", D3, "ep-d3-clone", "assay-d3-clone", uid, arm_id, mk, time, "cells",
                clone_partition={
                    "clone_counts": counts,
                    "resolved_other_cells": 100 - sum(counts.values()) - 5,
                    "unresolved_cells": 5,
                    "total_sampled_cells": 100,
                    "lod_bound": 0.01,
                    "lod_unit": "fraction",
                },
            ))
        # D4 observations
        for suffix, (eid, aid, role, unit_text, base_value, final_value) in d4_meta.items():
            for mk, time, value in (("baseline_measurement", 0, base_value), ("final_measurement", 56, final_value)):
                add_observation(base_obs(
                    f"obs-{suffix}-{uid}-{mk}", D4, eid, aid, uid, arm_id, mk, time, unit_text,
                    native_value=value, batch_id="batch-1",
                ))
        # D5 observations
        for suffix, (eid, aid, role, unit_text, base_value, final_value) in d5_meta.items():
            for mk, time, value in (("baseline_measurement", 0, base_value), ("final_measurement", 56, final_value)):
                add_observation(base_obs(
                    f"obs-{suffix}-{uid}-{mk}", D5, eid, aid, uid, arm_id, mk, time, unit_text,
                    native_value=value, specimen_context="in_vivo_target_site",
                ))
        # D6 human surveillance observations
        baseline_findings = {
            item["lesion_id"]: {
                "present": False,
                "change_status": "absent",
                "histopathologic_confirmation": "not_applicable",
                "blinded_central_review": True,
            }
            for item in d6_lesion_definitions
        }
        final_findings = {}
        for index, item in enumerate(d6_lesion_definitions):
            if index == 0:
                final_findings[item["lesion_id"]] = {
                    "present": True,
                    "change_status": "new_or_changed",
                    "histopathologic_confirmation": "confirmed",
                    "blinded_central_review": True,
                }
            else:
                final_findings[item["lesion_id"]] = {
                    "present": False,
                    "change_status": "absent",
                    "histopathologic_confirmation": "not_applicable",
                    "blinded_central_review": True,
                }
        for mk, time, findings in (
            ("baseline_measurement", 0, baseline_findings),
            ("final_measurement", 56, final_findings),
        ):
            add_observation(base_obs(
                f"obs-d6-{uid}-{mk}", D6, "ep-d6-surveillance", "assay-d6-surveillance", uid, arm_id,
                mk, time, "surveillance_visit", surveillance_findings=findings,
                specimen_context="in_vivo_target_site",
            ))
        # D7 post-withdrawal direct repetitions at two distinct positive times including final horizon.
        for primary_endpoint_id in d7_primary_ids:
            info = d7_primary_info[primary_endpoint_id]
            d7_eid = d7_endpoint_map[primary_endpoint_id]
            aid = info["assay_id"]
            for compartment_id in info["compartments"]:
                for time in (84.0, 112.0):
                    if info["kind"] == "color":
                        add_observation(base_obs(
                            f"obs-d7-{primary_endpoint_id}-{uid}-{compartment_id}-{int(time)}", D7, d7_eid, aid,
                            uid, arm_id, "post_withdrawal_measurement", time, info["unit_text"],
                            compartment_id=compartment_id, color_values=copy.deepcopy(info["value"]),
                            specimen_context="in_vivo_target_site",
                        ))
                    elif info["kind"] == "clone_partition":
                        add_observation(base_obs(
                            f"obs-d7-{primary_endpoint_id}-{uid}-{compartment_id}-{int(time)}", D7, d7_eid, aid,
                            uid, arm_id, "post_withdrawal_measurement", time, info["unit_text"],
                            compartment_id=compartment_id,
                            clone_partition={
                                "clone_counts": copy.deepcopy(info["clone_counts"]),
                                "resolved_other_cells": info["resolved_other_cells"],
                                "unresolved_cells": info["unresolved_cells"],
                                "total_sampled_cells": info["total_sampled_cells"],
                                "lod_bound": info["lod_bound"],
                                "lod_unit": info["lod_unit"],
                            },
                            specimen_context="in_vivo_target_site",
                        ))
                    elif info["kind"] == "spatial":
                        for region_index, region_id in enumerate(info["regions"]):
                            add_observation(base_obs(
                                f"obs-d7-{primary_endpoint_id}-{uid}-{compartment_id}-{int(time)}-r{region_index + 1}",
                                D7, d7_eid, aid, uid, arm_id, "post_withdrawal_measurement", time,
                                info["unit_text"], compartment_id=compartment_id,
                                region_id=region_id, native_value=info["value"] + 0.01 * region_index,
                                specimen_context="in_vivo_target_site",
                            ))
                    else:
                        add_observation(base_obs(
                            f"obs-d7-{primary_endpoint_id}-{uid}-{compartment_id}-{int(time)}", D7, d7_eid, aid,
                            uid, arm_id, "post_withdrawal_measurement", time, info["unit_text"],
                            compartment_id=compartment_id, native_value=info["value"],
                            specimen_context="in_vivo_target_site",
                        ))

    ledger = {
        "visible_color_phenotype": {
            **common_ledger("sufficient_for_research_evidence", ["ep-color"]),
            "follow_up_duration_time_units": 56,
            "schedule": schedule(56, ("baseline_visible_color", "final_visible_color")),
            "color_claim": {
                "claim_made": False, "claim_kind": "none", "primary_color_channels": [], "direction": "none",
                "research_relevance_threshold": None, "target_color_values": None,
                "description": "TEST-ONLY no visible-color claim.",
            },
        },
        "melanocyte_and_melanin_state": {
            **common_ledger("sufficient_for_research_evidence", [v[0] for v in d2_meta.values()]),
            "follow_up_duration_time_units": 56,
            "schedule": schedule(56, ("baseline_measurement", "final_measurement")),
            "old_new_claim_made": False,
        },
        "clonal_spatial_distribution": {
            **common_ledger("sufficient_for_research_evidence", [v[0] for v in d3_meta.values()] + ["ep-d3-spatial", "ep-d3-clone"]),
            "follow_up_duration_time_units": 56,
            "schedule": schedule(56, ("baseline_measurement", "final_measurement")),
            "clonal_applicability": True,
            "clonal_applicability_rationale": "TEST-ONLY cell-delivery modality with directly labeled clones.",
        },
        "genomic_chromatin_safety": {
            **common_ledger("sufficient_for_research_evidence", [v[0] for v in d4_meta.values()]),
            "follow_up_duration_time_units": 56,
            "schedule": schedule(56, ("baseline_measurement", "final_measurement")),
            "uv_exposure_details": {
                "applicable": False,
                "wavelength_resolved": False,
                "wavelengths_nm": [],
                "dose_schedule": None,
                "exposed_area": None,
                "duration_time_units": None,
                "description": "TEST-ONLY no UV exposure.",
            },
        },
        "tissue_specific_function": {
            **common_ledger("sufficient_for_research_evidence", [v[0] for v in d5_meta.values()]),
            "follow_up_duration_time_units": 56,
            "schedule": schedule(56, ("baseline_measurement", "final_measurement")),
            "subgate_details": {
                "barrier_methods": "tewl_and_barrier_recovery",
                "tewl_conditions": "TEST-ONLY standardized 22 C, 50% RH, 20 min acclimation, calibrated tewameter.",
                "barrier_challenge_protocol": "TEST-ONLY standardized tape-strip barrier challenge with direct recovery measurements.",
                "blinded_assessment": True,
                "device_description": "TEST-ONLY calibrated tewameter and UV challenge device.",
                "protocol_description": "TEST-ONLY both arms receive the same UV and barrier challenge protocol.",
                "uv_challenge": {
                    "applicable": True,
                    "wavelength_resolved": True,
                    "wavelengths_nm": [311.0, 365.0],
                    "uv_source": "TEST-ONLY calibrated narrowband UV source",
                    "dose": "TEST-ONLY 1 MED-equivalent dose",
                    "schedule": "TEST-ONLY single challenge at baseline",
                    "exposed_area": "TEST-ONLY 1 cm2 site patch",
                    "blinded_erythema_or_med_assessment": True,
                    "description": "TEST-ONLY wavelength-resolved UV challenge.",
                },
            },
        },
        "oncogenic_outcomes": {
            **common_ledger("sufficient_for_research_evidence", ["ep-d6-surveillance"]),
            "follow_up_duration_time_units": 56,
            "exposure_duration_time_units": 56,
            "schedule": schedule(56, ("baseline_measurement", "final_measurement")),
            "lesion_definitions": d6_lesion_definitions,
            "surveillance_details": {
                "modality": "human_clinical_surveillance",
                "target_organ_exam_method": "TEST-ONLY standardized full-body skin examination.",
                "regional_lymph_node_assessment": True,
                "systemic_surveillance_performed": False,
                "histopathology_protocol": "TEST-ONLY direct dermatopathology with blinded central review.",
                "blinded_central_review": True,
                "baseline_lesion_inventory_separated": True,
                "description": "TEST-ONLY equal human surveillance schedule and coverage; no animal necropsy fields.",
            },
            "arm_accounting": [
                {
                    "arm_id": "arm-treated", "enrolled": 2, "randomized": 2, "dosed": 2, "completers": 2,
                    "withdrawn_or_lost": 0, "died": 0, "excluded": 0,
                },
                {
                    "arm_id": "arm-vehicle", "enrolled": 2, "randomized": 2, "dosed": 0, "completers": 2,
                    "withdrawn_or_lost": 0, "died": 0, "excluded": 0,
                },
            ],
            "units": [
                {
                    "unit_id": uid, "arm_id": arm_id, "enrolled": True, "randomized": True,
                    "dosed": arm_id == "arm-treated", "completer": True, "withdrawn_or_lost": False,
                    "died": False, "excluded": False, "disposition": "completer",
                    "serious_adverse_event": False, "target_relevant_neoplasia": True,
                }
                for arm_id, uid in (("arm-treated", "u1"), ("arm-treated", "u2"), ("arm-vehicle", "u3"), ("arm-vehicle", "u4"))
            ],
        },
        "post_withdrawal_durability": {
            **common_ledger("sufficient_for_research_evidence", d7_endpoint_ids),
            "follow_up_duration_time_units": 112,
            "schedule": {
                "prespecified": True,
                "required_assessments": [
                    {"time": 84, "measurement_kind": "post_withdrawal_measurement"},
                    {"time": 112, "measurement_kind": "post_withdrawal_measurement"},
                ],
                "final_required_horizon": 112,
                "description": "TEST-ONLY prespecified two-time post-withdrawal schedule including final horizon.",
            },
            "washout_duration_time_units": 28,
            "genomic_chromatin_persistence_claim_made": False,
            "withdrawal_control": {
                "off_active_treatment_during_durability": True,
                "same_schedule_as_treated": True,
                "control_matches_intervention": True,
                "applicability_rationale": "TEST-ONLY matched withdrawal control is off active treatment and matches the declared cell-delivery intervention.",
                "description": "TEST-ONLY matched withdrawal control with same schedule.",
            },
            "outcome_definitions": {
                "prespecified": True,
                "nonresponse_definition": "TEST-ONLY prespecified nonresponse definition before durability analysis.",
                "rebound_definition": "TEST-ONLY prespecified rebound definition distinct from nonresponse.",
                "loss_of_effect_definition": "TEST-ONLY prespecified loss-of-effect definition after prior response.",
                "description": "TEST-ONLY prespecified durability outcome definitions.",
            },
            "attrition_accounting": {
                "arms": [
                    {
                        "arm_id": arm_id, "enrolled": 2, "withdrawn": 0, "excluded": 0, "terminal_events": 0,
                        "nonresponse": 0, "rebound": 0, "loss_of_effect": 0, "completers": 2,
                    }
                    for arm_id in ("arm-treated", "arm-vehicle")
                ],
                "units": [
                    {
                        "unit_id": uid, "arm_id": arm_id, "enrolled": True, "withdrawn": False,
                        "excluded": False, "terminal_event": False, "nonresponse": False,
                        "rebound": False, "loss_of_effect": False, "completer": True,
                        "disposition": "completer",
                    }
                    for arm_id, uid in (
                        ("arm-treated", "u1"), ("arm-treated", "u2"),
                        ("arm-vehicle", "u3"), ("arm-vehicle", "u4"),
                    )
                ],
            },
        },
    }
    # Unimplemented entries cannot reference arms with no endpoints? empty endpoints okay, but treated arms refer to valid arms.
    # Keep their arms/units as declared so matching helpers have no issue; unimplemented gate ignores them anyway.
    return {
        "schema_id": "baseevidence-pigmentation-evidence-input/1",
        "dataset_id": "TEST-ONLY-human-skin-pigmentation-evidence-positive",
        "scope_id": "TEST-ONLY:human:skin:forearm",
        "species_id": "homo_sapiens",
        "model_class": "human",
        "intended_use": "cosmetic_pigmentation",
        "time_unit": "day",
        "provenance": provenance(),
        "intervention_metadata": {
            "description": "TEST-ONLY directly labeled mature autologous melanocyte cell delivery; no vector, editing, or UV.",
            "cell_delivery": True,
            "pluripotent_or_reprogramming_derived": False,
            "dna_editing": False,
            "epigenetic_or_transcriptional_editing": False,
            "sequence_modifying_editor_used": False,
            "integrating_vector": False,
            "uv_exposure": False,
            "systemic_exposure": False,
            "withdrawal": {
                "applicable": True,
                "withdrawal_start_time": 56.0,
                "last_administration_time": 56.0,
                "maintenance_after_withdrawal": False,
                "description": "TEST-ONLY actual intervention cessation at last administration.",
            },
        },
        "target_tissue": {"tissue_id": "tissue-skin", "tissue_kind": "skin", "description": "TEST-ONLY skin"},
        "target_site": {"site_id": "site-skin", "anatomical_location": "volar_forearm", "description": "TEST-ONLY site"},
        "sites": [{"site_id": "site-skin", "anatomical_location": "volar_forearm", "description": "TEST-ONLY site"}],
        "compartments": [{
            "compartment_id": "comp-skin", "site_id": "site-skin",
            "compartment_kind": "epidermal_melanocyte_compartment", "description": "TEST-ONLY epidermal melanocyte compartment",
        }],
        "independent_units": units,
        "arms": arms,
        "endpoints": endpoints,
        "assays": assays,
        "clones": [
            {"clone_id": "CLONE-1", "provenance": provenance(), "direct_empirical": True, "direct_measurement": True, "description": "TEST-ONLY directly labeled clone 1"},
            {"clone_id": "CLONE-2", "provenance": provenance(), "direct_empirical": True, "direct_measurement": True, "description": "TEST-ONLY directly labeled clone 2"},
        ],
        "qc_records": qc_records,
        "observations": observations,
        "evidence_ledger": ledger,
        "limitations": "TEST-ONLY measured-looking fixture; all values invented and unverified; no biological evidence exists.",
    }


TISSUE_CONFIG = {
    "skin": {
        "role": "direct_visible_color_skin",
        "compartments": [("comp-skin", "epidermal_melanocyte_compartment")],
        "d4_comp": "comp-skin",
        "d1_comp": "comp-skin",
    },
    "hair_follicle": {
        "role": "direct_visible_color_hair_shaft",
        "compartments": [("comp-bulb", "hair_bulb_matrix"), ("comp-shaft", "hair_shaft")],
        "d4_comp": "comp-bulb",
        "d1_comp": "comp-shaft",
    },
    "iris_eye": {
        "role": "direct_visible_color_iris",
        "compartments": [("comp-ant", "anterior_iris_stroma"), ("comp-post", "posterior_iris_pigment_epithelium")],
        "d4_comp": "comp-ant",
        "d1_comp": "comp-ant",
    },
}


def variant_provenance():
    return {
        "record_kind": "measured",
        "source_description": "TEST-ONLY measured-looking fixture; all values invented",
        "source_locator": "TEST-ONLY://pigmentation/variant",
    }


def meta_flags(**overrides):
    base = {
        "description": "TEST-ONLY intervention metadata",
        "cell_delivery": False,
        "pluripotent_or_reprogramming_derived": False,
        "dna_editing": False,
        "epigenetic_or_transcriptional_editing": False,
        "sequence_modifying_editor_used": False,
        "integrating_vector": False,
        "uv_exposure": False,
        "systemic_exposure": False,
        "withdrawal": {
            "applicable": False,
            "withdrawal_start_time": None,
            "last_administration_time": None,
            "maintenance_after_withdrawal": False,
            "description": "TEST-ONLY no withdrawal; D7 gate pending in bounded D5 step.",
        },
    }
    base.update(overrides)
    return base


def variant_schedule():
    return {
        "prespecified": True,
        "required_assessments": [
            {"time": 0, "measurement_kind": "baseline_measurement"},
            {"time": 56, "measurement_kind": "final_measurement"},
        ],
        "final_required_horizon": 56,
        "description": "TEST-ONLY prespecified baseline/final schedule",
    }


def variant_visible_schedule():
    return {
        "prespecified": True,
        "required_assessments": [
            {"time": 0, "measurement_kind": "baseline_visible_color"},
            {"time": 56, "measurement_kind": "final_visible_color"},
        ],
        "final_required_horizon": 56,
        "description": "TEST-ONLY prespecified baseline/final color schedule",
    }


def variant_add_assay(domain, aid, kind, qc_kind, components, assays, qc_records):
    assays.append({
        "assay_id": aid,
        "domain": domain,
        "kind": kind,
        "provenance": variant_provenance(),
        "direct_empirical": True,
        "direct_measurement": True,
        "description": f"TEST-ONLY direct {domain} assay",
    })
    for component in components:
        qc_records.append({
            "qc_id": f"qc-{aid}-{component}",
            "assay_id": aid,
            "kind": qc_kind,
            "component": component,
            "status": "passed",
            "provenance": variant_provenance(),
            "direct_empirical": True,
            "direct_measurement": True,
            "description": f"TEST-ONLY passed {component} QC",
        })


def variant_document(tissue_kind="skin", model_class="human", meta=None, clonal_applicability=True, old_new_claim_made=False, scope_suffix="variant"):
    meta = copy.deepcopy(meta or meta_flags())
    meta["withdrawal"] = {
        "applicable": True,
        "withdrawal_start_time": 56.0,
        "last_administration_time": 56.0,
        "maintenance_after_withdrawal": False,
        "description": "TEST-ONLY actual intervention cessation at the last administration.",
    }
    config = TISSUE_CONFIG[tissue_kind]
    site_id = "site-target"
    endpoints = []
    assays = []
    qc_records = []
    observations = []
    d2_roles = [
        "direct_melanocyte_density_or_fraction",
        "direct_eumelanin_content",
        "direct_pheomelanin_content",
    ]
    if tissue_kind == "iris_eye" or old_new_claim_made:
        d2_roles.append("direct_old_new_melanin_fraction")
    if meta["cell_delivery"] or meta["pluripotent_or_reprogramming_derived"]:
        d2_roles.append("direct_lineage_identity_retention")
    d2_values = {
        "direct_melanocyte_density_or_fraction": ("cells/mm2", 1200.0, 1450.0),
        "direct_eumelanin_content": ("ng/mm2", 20.0, 30.0),
        "direct_pheomelanin_content": ("ng/mm2", 28.0, 26.0),
        "direct_old_new_melanin_fraction": ("fraction", 0.50, 0.55),
        "direct_lineage_identity_retention": ("fraction", 0.95, 0.96),
    }
    d3_roles = [
        "direct_melanocyte_compartment_distribution",
        "direct_pigment_compartment_distribution",
        "direct_spatial_coverage",
    ]
    if clonal_applicability:
        d3_roles.append("direct_labeled_clone_partition")
    d3_values = {
        "direct_melanocyte_compartment_distribution": ("fraction", 0.40, 0.48),
        "direct_pigment_compartment_distribution": ("fraction", 0.30, 0.35),
    }
    d4_roles = [
        "direct_dna_damage",
        "direct_mutation_burden",
        "direct_copy_number_or_karyotype",
        "direct_chromatin_accessibility",
        "direct_heterochromatin_integrity",
    ]
    seq = meta["dna_editing"] or (meta["epigenetic_or_transcriptional_editing"] and meta["sequence_modifying_editor_used"])
    if seq:
        d4_roles.extend(["direct_on_target_sequence_outcome", "direct_off_target_sequence_outcome", "direct_tp53_or_oncogene_clonal_selection"])
    if meta["integrating_vector"]:
        d4_roles.append("direct_integration_site_profile")
    if meta["cell_delivery"]:
        d4_roles.append("direct_tp53_or_oncogene_clonal_selection")
    if meta["epigenetic_or_transcriptional_editing"]:
        d4_roles.extend(["direct_locus_specific_chromatin_off_target", "direct_repeat_heterochromatin_off_target"])
    uv_details = {
        "applicable": bool(meta["uv_exposure"]),
        "wavelength_resolved": bool(meta["uv_exposure"]),
        "wavelengths_nm": [311.0, 365.0] if meta["uv_exposure"] else [],
        "dose_schedule": "TEST-ONLY two-band dose schedule" if meta["uv_exposure"] else None,
        "exposed_area": "TEST-ONLY 1 cm2 area" if meta["uv_exposure"] else None,
        "duration_time_units": 1.0 if meta["uv_exposure"] else None,
        "description": "TEST-ONLY UV details",
    }
    if meta["uv_exposure"]:
        d4_roles.append("direct_uv_photoproduct_or_mutation")
    d4_roles = sorted(set(d4_roles))
    d4_values = {
        "direct_dna_damage": ("lesions_per_mb", 0.5, 0.6),
        "direct_mutation_burden": ("mutations_per_mb", 1.0, 1.1),
        "direct_copy_number_or_karyotype": ("aberrations_per_cell", 0.05, 0.06),
        "direct_chromatin_accessibility": ("fraction", 0.50, 0.52),
        "direct_heterochromatin_integrity": ("fraction", 0.80, 0.79),
        "direct_on_target_sequence_outcome": ("fraction", 0.60, 0.62),
        "direct_off_target_sequence_outcome": ("fraction", 0.001, 0.002),
        "direct_tp53_or_oncogene_clonal_selection": ("clones_per_1000_cells", 0.20, 0.21),
        "direct_integration_site_profile": ("fraction", 0.10, 0.11),
        "direct_locus_specific_chromatin_off_target": ("fraction", 0.010, 0.012),
        "direct_repeat_heterochromatin_off_target": ("fraction", 0.020, 0.022),
        "direct_uv_photoproduct_or_mutation": ("lesions_per_mb", 5.0, 5.5),
    }
    d5_roles = sorted(D5_REQUIRED_ROLES_BY_TISSUE[tissue_kind])
    d5_values = {
        "direct_tewl": ("g/m2/h", 12.0, 10.0),
        "direct_barrier_recovery_challenge": ("percent", 40.0, 30.0),
        "direct_uv_erythema_response": ("erythema_score", 1.5, 1.2),
        "direct_hair_fiber_growth_rate": ("mm/day", 0.35, 0.42),
        "direct_follicle_cycle_anagen_telogen": ("anagen_fraction", 0.80, 0.72),
        "direct_quantitative_pupillometry": ("mm_contraction", 0.25, 0.27),
        "direct_visual_function": ("logmar", 0.00, 0.02),
        "direct_ocular_structural_safety": ("abnormality_count", 0.0, 0.0),
    }
    d5_comp = config["d4_comp"]
    d6_comp = config["d4_comp"]
    d6_lesion_kinds = list(D6_IRIS_LESION_KINDS if tissue_kind == "iris_eye" else D6_SKIN_HAIR_LESION_KINDS)
    if meta["pluripotent_or_reprogramming_derived"]:
        d6_lesion_kinds.append("teratoma")
    d6_lesion_definitions = [
        {
            "lesion_id": f"lesion-{kind}",
            "lesion_kind": kind,
            "definition": f"TEST-ONLY direct prespecified definition for {kind}.",
            "core_required": True,
        }
        for kind in sorted(d6_lesion_kinds)
    ]
    if tissue_kind == "skin":
        d5_subgate_details = {
            "barrier_methods": "tewl_and_barrier_recovery",
            "tewl_conditions": "TEST-ONLY standardized 22 C, 50% RH, 20 min acclimation.",
            "barrier_challenge_protocol": "TEST-ONLY standardized tape-strip barrier challenge.",
            "blinded_assessment": True,
            "device_description": "TEST-ONLY calibrated tewameter and UV challenge device.",
            "protocol_description": "TEST-ONLY both arms receive the same UV and barrier challenge.",
            "uv_challenge": {
                "applicable": True,
                "wavelength_resolved": True,
                "wavelengths_nm": [311.0, 365.0],
                "uv_source": "TEST-ONLY calibrated UV source",
                "dose": "TEST-ONLY 1 MED-equivalent dose",
                "schedule": "TEST-ONLY single challenge at baseline",
                "exposed_area": "TEST-ONLY 1 cm2 patch",
                "blinded_erythema_or_med_assessment": True,
                "description": "TEST-ONLY wavelength-resolved UV challenge.",
            },
        }
    elif tissue_kind == "hair_follicle":
        d5_subgate_details = {
            "clipped_area_definition": "TEST-ONLY defined 1 cm2 clipped scalp area.",
            "device_description": "TEST-ONLY calibrated macrophotography device.",
            "magnification_device": "TEST-ONLY standardized 20x magnification.",
            "blinded_assessment": True,
            "protocol_description": "TEST-ONLY standardized direct follicle staging and growth protocol.",
        }
    else:
        d5_subgate_details = {
            "pupillometry_conditions": "TEST-ONLY standardized light/dark and chromatic stimuli.",
            "visual_function_method": "TEST-ONLY standardized refraction and best-corrected visual acuity.",
            "ocular_structural_components": [
                "slit_lamp_anterior_segment_exam",
                "intraocular_pressure",
                "dilated_fundus_uveal_exam",
            ],
            "blinded_or_central_review": True,
            "protocol_description": "TEST-ONLY standardized ocular function protocol.",
        }

    def specimen_for(compartment_id, domain):
        if tissue_kind == "hair_follicle":
            if compartment_id == "comp-shaft":
                return "newly_grown_hair"
            return "fresh_tissue_from_target_site"
        if tissue_kind == "iris_eye":
            return "in_vivo_target_site"
        return "fresh_tissue_from_target_site" if domain in (D2, D3, D4) else "in_vivo_target_site"

    def add_endpoint(domain, eid, role, compartment_id):
        endpoints.append({
            "endpoint_id": eid,
            "domain": domain,
            "role": role,
            "site_id": site_id,
            "compartment_id": compartment_id,
            "description": f"TEST-ONLY {role}",
        })

    def add_observation(oid, domain, eid, aid, uid, arm_id, mk, time, unit_text, *, compartment_id, value=None, region_id=None, color_values=None, clone_partition=None, surveillance_findings=None, batch_id=None, specimen_context=None, callable_fraction=None, lod=None, lod_unit=None):
        record = {
            "observation_id": oid,
            "domain": domain,
            "endpoint_id": eid,
            "assay_id": aid,
            "unit_id": uid,
            "arm_id": arm_id,
            "site_id": site_id,
            "compartment_id": compartment_id,
            "phase": "baseline" if mk.startswith("baseline") else "post_withdrawal" if mk == "post_withdrawal_measurement" else "final",
            "measurement_kind": mk,
            "time": time,
            "status": "measured",
            "provenance": variant_provenance(),
            "direct_empirical": True,
            "direct_measurement": True,
            "native_unit": unit_text,
            "specimen_context": specimen_context or specimen_for(compartment_id, domain),
        }
        if value is not None:
            record["native_value"] = value
        if region_id is not None:
            record["region_id"] = region_id
        if color_values is not None:
            record["color_values"] = color_values
        if clone_partition is not None:
            record["clone_partition"] = clone_partition
        if surveillance_findings is not None:
            record["surveillance_findings"] = surveillance_findings
        if batch_id is not None:
            record["batch_id"] = batch_id
        if callable_fraction is not None:
            record["callable_fraction"] = callable_fraction
        if lod is not None:
            record["lod"] = lod
            if lod_unit is not None:
                record["lod_unit"] = lod_unit
        observations.append(record)

    # D1
    d1_comp = config["d1_comp"]
    add_endpoint(D1, "ep-color", config["role"], d1_comp)
    assays.append({
        "assay_id": "assay-color", "domain": D1, "kind": "calibrated_multi_channel_visible_color_assay",
        "provenance": variant_provenance(), "direct_empirical": True, "direct_measurement": True,
        "description": "TEST-ONLY calibrated colorimetry", "method_id": "colorimetry-1",
        "color_space": "CIELAB", "illuminant": "D65", "observer_geometry": "10deg_0_45",
        "device": "spectrophotometer-1", "calibration_reference": "white-tile",
        "color_channels": ["L", "a", "b"], "native_unit": "CIELAB_D65_10deg",
    })
    qc_records.append({
        "qc_id": "qc-color-color_calibration", "assay_id": "assay-color", "kind": "visible_color_calibration_qc",
        "component": "color_calibration", "status": "passed", "provenance": variant_provenance(),
        "direct_empirical": True, "direct_measurement": True, "description": "TEST-ONLY passed color calibration QC",
    })
    # D2
    d2_endpoint_assay = {}
    for index, role in enumerate(d2_roles):
        eid = f"ep-d2-{index}"
        aid = f"assay-d2-{index}"
        d2_endpoint_assay[role] = (eid, aid)
        add_endpoint(D2, eid, role, None)
        variant_add_assay(D2, aid, "direct_melanocyte_melanin_assay", "direct_melanocyte_melanin_assay_qc", D2_QC_COMPONENTS, assays, qc_records)
    # D3
    d3_endpoint_assay = {}
    for index, role in enumerate(d3_roles):
        eid = f"ep-d3-{index}"
        aid = f"assay-d3-{index}"
        d3_endpoint_assay[role] = (eid, aid)
        add_endpoint(D3, eid, role, None)
        variant_add_assay(D3, aid, "direct_compartment_spatial_clone_assay", "direct_compartment_spatial_clone_assay_qc", D3_QC_COMPONENTS + D3_CLONAL_QC_COMPONENTS, assays, qc_records)
    # D4
    d4_endpoint_assay = {}
    d4_comp = config["d4_comp"]
    for index, role in enumerate(d4_roles):
        eid = f"ep-d4-{index}"
        aid = f"assay-d4-{index}"
        d4_endpoint_assay[role] = (eid, aid)
        add_endpoint(D4, eid, role, d4_comp)
        variant_add_assay(D4, aid, "direct_genomic_chromatin_safety_assay", "direct_genomic_chromatin_safety_assay_qc", D4_QC_COMPONENTS, assays, qc_records)
    # D5
    d5_endpoint_assay = {}
    for index, role in enumerate(d5_roles):
        eid = f"ep-d5-{index}"
        aid = f"assay-d5-{index}"
        d5_endpoint_assay[role] = (eid, aid)
        add_endpoint(D5, eid, role, d5_comp)
        variant_add_assay(
            D5, aid, "direct_tissue_specific_function_assay", "direct_tissue_specific_function_assay_qc",
            D5_QC_COMPONENTS_BY_TISSUE[tissue_kind], assays, qc_records,
        )
    # D6
    d6_role = "direct_standardized_target_organ_surveillance" if model_class == "human" else "direct_organ_histopathology"
    add_endpoint(D6, "ep-d6", d6_role, None)
    variant_add_assay(
        D6, "assay-d6", "direct_oncogenic_surveillance_pathology_assay",
        "direct_oncogenic_surveillance_pathology_assay_qc",
        D6_HUMAN_QC_COMPONENTS if model_class == "human" else D6_ANIMAL_QC_COMPONENTS,
        assays, qc_records,
    )
    # D7 primary endpoint/role metadata and D7 endpoints (one per repeated primary endpoint).
    d7_primary_info = {
        "ep-color": {
            "role": config["role"], "assay_id": "assay-color", "compartments": [d1_comp],
            "kind": "color", "unit_text": "CIELAB_D65_10deg",
            "value": {"L": 59, "a": 11, "b": 19},
        },
    }
    d7_primary_ids = ["ep-color"]
    for role in d2_roles:
        eid, aid = d2_endpoint_assay[role]
        unit_text, _base, final_value = d2_values[role]
        d7_primary_info[eid] = {
            "role": role, "assay_id": aid, "compartments": [cid for cid, _kind in config["compartments"]],
            "kind": "scalar", "unit_text": unit_text, "value": final_value,
        }
        d7_primary_ids.append(eid)
    for role in d3_roles:
        eid, aid = d3_endpoint_assay[role]
        if role == "direct_spatial_coverage":
            d7_primary_info[eid] = {
                "role": role, "assay_id": aid, "compartments": [cid for cid, _kind in config["compartments"]],
                "kind": "spatial", "unit_text": "fraction", "value": 0.45,
                "regions": ["region-1", "region-2"],
            }
        elif role == "direct_labeled_clone_partition":
            d7_primary_info[eid] = {
                "role": role, "assay_id": aid, "compartments": [cid for cid, _kind in config["compartments"]],
                "kind": "clone_partition", "unit_text": "cells",
                "clone_counts": {"CLONE-1": 20, "CLONE-2": 10},
                "resolved_other_cells": 65, "unresolved_cells": 5, "total_sampled_cells": 100,
                "lod_bound": 0.01, "lod_unit": "fraction",
            }
        else:
            unit_text, _base, final_value = d3_values[role]
            d7_primary_info[eid] = {
                "role": role, "assay_id": aid, "compartments": [cid for cid, _kind in config["compartments"]],
                "kind": "scalar", "unit_text": unit_text, "value": final_value,
            }
        d7_primary_ids.append(eid)
    for role in d4_roles:
        eid, aid = d4_endpoint_assay[role]
        unit_text, _base, final_value = d4_values[role]
        d7_primary_info[eid] = {
            "role": role, "assay_id": aid, "compartments": [d4_comp],
            "kind": "scalar", "unit_text": unit_text, "value": final_value,
        }
        d7_primary_ids.append(eid)
    for role in d5_roles:
        eid, aid = d5_endpoint_assay[role]
        unit_text, _base, final_value = d5_values[role]
        d7_primary_info[eid] = {
            "role": role, "assay_id": aid, "compartments": [d5_comp],
            "kind": "scalar", "unit_text": unit_text, "value": final_value,
        }
        d7_primary_ids.append(eid)
    d7_endpoint_map = {}
    d7_endpoint_ids = []
    for index, primary_endpoint_id in enumerate(d7_primary_ids):
        info = d7_primary_info[primary_endpoint_id]
        d7_eid = f"ep-d7-{index}"
        d7_endpoint_map[primary_endpoint_id] = d7_eid
        d7_endpoint_ids.append(d7_eid)
        endpoints.append({
            "endpoint_id": d7_eid,
            "domain": D7,
            "role": info["role"],
            "site_id": site_id,
            "compartment_id": None,
            "primary_endpoint_id": primary_endpoint_id,
            "description": f"TEST-ONLY post-withdrawal repetition of {info['role']}",
        })

    units = []
    for index in range(1, 5):
        units.append({
            "unit_id": f"u{index}", "provenance": variant_provenance(), "description": "TEST-ONLY unit",
            "site_id": site_id, "sex": "female", "genetic_background_id": "adult-cohort",
            "age_cohort_class": "adult", "baseline_pigmentation_class": "medium",
        })
    hazard_triggered_modalities = [
        field for field in (
            "pluripotent_or_reprogramming_derived", "dna_editing", "integrating_vector",
            "cell_delivery", "uv_exposure",
        )
        if model_class == "animal" and meta[field] is True
    ]
    use_hazard_arm = bool(hazard_triggered_modalities)
    if use_hazard_arm:
        for index in (5, 6):
            units.append({
                "unit_id": f"u{index}", "provenance": variant_provenance(), "description": "TEST-ONLY hazard-control unit",
                "site_id": site_id, "sex": "female", "genetic_background_id": "adult-cohort",
                "age_cohort_class": "adult", "baseline_pigmentation_class": "medium",
            })
    intervention_modality = any(meta[field] for field in (
        "cell_delivery", "pluripotent_or_reprogramming_derived", "dna_editing",
        "epigenetic_or_transcriptional_editing", "integrating_vector",
    ))
    comparator_kind = "delivery_vector_withdrawal" if intervention_modality else "vehicle_withdrawal"
    arms = []

    def add_arm(arm_id, role, comparator_kind, control_class, matched_to_treated, unit_ids, description):
        arm = {
            "arm_id": arm_id,
            "role": role,
            "comparator_kind": comparator_kind,
            "control_class": control_class,
            "matched_to_treated": matched_to_treated,
            "unit_ids": unit_ids,
            "description": description,
        }
        arms.append(arm)
        return arm

    add_arm("arm-treated", "treated", None, None, None, ["u1", "u2"], "TEST-ONLY treated")
    add_arm(
        "arm-vehicle", "comparator", comparator_kind, "negative_control", True,
        ["u3", "u4"], "TEST-ONLY matched withdrawal comparator",
    )
    if use_hazard_arm:
        add_arm(
            "arm-hazard", "comparator", "hazard_control", "positive_hazard_reference", True,
            ["u5", "u6"], "TEST-ONLY matched informative positive hazard control",
        )
    arm_pairs = [("arm-treated", "u1"), ("arm-treated", "u2"), ("arm-vehicle", "u3"), ("arm-vehicle", "u4")]
    if use_hazard_arm:
        arm_pairs.extend([("arm-hazard", "u5"), ("arm-hazard", "u6")])
    for arm_id, uid in arm_pairs:
        # D1 observations
        for mk, time, values in (
            ("baseline_visible_color", 0, {"L": 60, "a": 10, "b": 18}),
            ("final_visible_color", 56, {"L": 58, "a": 12, "b": 20}),
        ):
            ctx = "newly_grown_hair" if tissue_kind == "hair_follicle" else "in_vivo_target_site"
            add_observation(
                f"obs-color-{uid}-{mk}", D1, "ep-color", "assay-color", uid, arm_id, mk, time,
                "CIELAB_D65_10deg", compartment_id=d1_comp, color_values=values, specimen_context=ctx,
            )
        # D2 observations per required compartment
        for role in d2_roles:
            eid, aid = d2_endpoint_assay[role]
            unit_text, base_value, final_value = d2_values[role]
            for compartment_id, _kind in config["compartments"]:
                for mk, time, value in (("baseline_measurement", 0, base_value), ("final_measurement", 56, final_value)):
                    add_observation(
                        f"obs-d2-{role}-{uid}-{compartment_id}-{mk}", D2, eid, aid, uid, arm_id, mk, time,
                        unit_text, compartment_id=compartment_id, value=value,
                    )
        # D3 observations per required compartment
        for role in d3_roles:
            eid, aid = d3_endpoint_assay[role]
            for compartment_id, _kind in config["compartments"]:
                if role == "direct_spatial_coverage":
                    for mk, time, shift in (("baseline_measurement", 0, 0.0), ("final_measurement", 56, 0.05)):
                        for region_index, region_value in enumerate((0.40, 0.42)):
                            add_observation(
                                f"obs-d3-spatial-{uid}-{compartment_id}-{mk}-r{region_index + 1}", D3, eid, aid, uid,
                                arm_id, mk, time, "fraction", compartment_id=compartment_id,
                                value=region_value + shift, region_id=f"region-{region_index + 1}",
                            )
                elif role == "direct_labeled_clone_partition":
                    for mk, time, counts in (
                        ("baseline_measurement", 0, {"CLONE-1": 10, "CLONE-2": 5}),
                        ("final_measurement", 56, {"CLONE-1": 20, "CLONE-2": 10}),
                    ):
                        add_observation(
                            f"obs-d3-clone-{uid}-{compartment_id}-{mk}", D3, eid, aid, uid, arm_id, mk, time, "cells",
                            compartment_id=compartment_id,
                            clone_partition={
                                "clone_counts": counts,
                                "resolved_other_cells": 100 - sum(counts.values()) - 5,
                                "unresolved_cells": 5,
                                "total_sampled_cells": 100,
                                "lod_bound": 0.01,
                                "lod_unit": "fraction",
                            },
                        )
                else:
                    unit_text, base_value, final_value = d3_values[role]
                    for mk, time, value in (("baseline_measurement", 0, base_value), ("final_measurement", 56, final_value)):
                        add_observation(
                            f"obs-d3-{role}-{uid}-{compartment_id}-{mk}", D3, eid, aid, uid, arm_id, mk, time,
                            unit_text, compartment_id=compartment_id, value=value,
                        )
        # D4 observations
        for role in d4_roles:
            eid, aid = d4_endpoint_assay[role]
            unit_text, base_value, final_value = d4_values[role]
            for mk, time, value in (("baseline_measurement", 0, base_value), ("final_measurement", 56, final_value)):
                extra = {}
                if role in (
                    "direct_off_target_sequence_outcome",
                    "direct_locus_specific_chromatin_off_target",
                    "direct_repeat_heterochromatin_off_target",
                ):
                    extra = {"callable_fraction": 0.90, "lod": 0.001, "lod_unit": "fraction"}
                add_observation(
                    f"obs-d4-{role}-{uid}-{mk}", D4, eid, aid, uid, arm_id, mk, time, unit_text,
                    compartment_id=d4_comp, value=value, batch_id="batch-1", **extra,
                )
        # D5 observations
        for role in d5_roles:
            eid, aid = d5_endpoint_assay[role]
            unit_text, base_value, final_value = d5_values[role]
            for mk, time, value in (("baseline_measurement", 0, base_value), ("final_measurement", 56, final_value)):
                add_observation(
                    f"obs-d5-{role}-{uid}-{mk}", D5, eid, aid, uid, arm_id, mk, time, unit_text,
                    compartment_id=d5_comp, value=value,
                    specimen_context="newly_grown_hair" if tissue_kind == "hair_follicle" else "in_vivo_target_site",
                )
        # D6 surveillance/pathology observations
        baseline_findings = {
            item["lesion_id"]: {
                "present": False,
                "change_status": "absent",
                "histopathologic_confirmation": "not_applicable",
                "blinded_central_review": True,
            }
            for item in d6_lesion_definitions
        }
        final_findings = {}
        for index, item in enumerate(d6_lesion_definitions):
            if index == 0:
                final_findings[item["lesion_id"]] = {
                    "present": True,
                    "change_status": "new_or_changed",
                    "histopathologic_confirmation": "confirmed",
                    "blinded_central_review": True,
                }
            else:
                final_findings[item["lesion_id"]] = {
                    "present": False,
                    "change_status": "absent",
                    "histopathologic_confirmation": "not_applicable",
                    "blinded_central_review": True,
                }
        for mk, time, findings in (
            ("baseline_measurement", 0, baseline_findings),
            ("final_measurement", 56, final_findings),
        ):
            add_observation(
                f"obs-d6-{uid}-{mk}", D6, "ep-d6", "assay-d6", uid, arm_id, mk, time, "surveillance_visit",
                compartment_id=d6_comp, surveillance_findings=findings,
                specimen_context="fresh_tissue_from_target_site" if model_class == "animal" else "in_vivo_target_site",
            )
        # D7 post-withdrawal direct repetitions at two distinct positive times including final horizon.
        for primary_endpoint_id in d7_primary_ids:
            info = d7_primary_info[primary_endpoint_id]
            d7_eid = d7_endpoint_map[primary_endpoint_id]
            aid = info["assay_id"]
            for compartment_id in info["compartments"]:
                for time in (84.0, 112.0):
                    ctx = "newly_grown_hair" if tissue_kind == "hair_follicle" else "in_vivo_target_site"
                    if info["kind"] == "color":
                        add_observation(
                            f"obs-d7-{primary_endpoint_id}-{uid}-{compartment_id}-{int(time)}", D7, d7_eid, aid,
                            uid, arm_id, "post_withdrawal_measurement", time, info["unit_text"],
                            compartment_id=compartment_id, color_values=copy.deepcopy(info["value"]), specimen_context=ctx,
                        )
                    elif info["kind"] == "clone_partition":
                        add_observation(
                            f"obs-d7-{primary_endpoint_id}-{uid}-{compartment_id}-{int(time)}", D7, d7_eid, aid,
                            uid, arm_id, "post_withdrawal_measurement", time, info["unit_text"],
                            compartment_id=compartment_id,
                            clone_partition={
                                "clone_counts": copy.deepcopy(info["clone_counts"]),
                                "resolved_other_cells": info["resolved_other_cells"],
                                "unresolved_cells": info["unresolved_cells"],
                                "total_sampled_cells": info["total_sampled_cells"],
                                "lod_bound": info["lod_bound"],
                                "lod_unit": info["lod_unit"],
                            },
                            specimen_context=ctx,
                        )
                    elif info["kind"] == "spatial":
                        for region_index, region_id in enumerate(info["regions"]):
                            add_observation(
                                f"obs-d7-{primary_endpoint_id}-{uid}-{compartment_id}-{int(time)}-r{region_index + 1}",
                                D7, d7_eid, aid, uid, arm_id, "post_withdrawal_measurement", time,
                                info["unit_text"], compartment_id=compartment_id,
                                value=info["value"] + 0.01 * region_index, region_id=region_id,
                                specimen_context=ctx,
                            )
                    else:
                        extra = {}
                        if info["role"] in (
                            "direct_off_target_sequence_outcome",
                            "direct_locus_specific_chromatin_off_target",
                            "direct_repeat_heterochromatin_off_target",
                        ):
                            extra = {"callable_fraction": 0.90, "lod": 0.001, "lod_unit": "fraction"}
                        add_observation(
                            f"obs-d7-{primary_endpoint_id}-{uid}-{compartment_id}-{int(time)}", D7, d7_eid, aid,
                            uid, arm_id, "post_withdrawal_measurement", time, info["unit_text"],
                            compartment_id=compartment_id, value=info["value"],
                            specimen_context=ctx, **extra,
                        )

    def ledger_common(status, endpoint_ids):
        return {
            "status": status,
            "provenance": variant_provenance(),
            "design": {"mode": "parallel_independent", "description": "TEST-ONLY parallel"},
            "treated_arm_ids": ["arm-treated"],
            "comparator_arm_ids": ["arm-vehicle"],
            "required_endpoint_ids": endpoint_ids,
            "endpoint_prespecified": True,
            "limitations": "TEST-ONLY declaration only.",
        }

    def d6_surveillance_details():
        if model_class == "human":
            return {
                "modality": "human_clinical_surveillance",
                "target_organ_exam_method": "TEST-ONLY standardized direct target-organ examination.",
                "regional_lymph_node_assessment": True,
                "systemic_surveillance_performed": bool(meta["systemic_exposure"]),
                "histopathology_protocol": "TEST-ONLY direct histopathology with blinded central review.",
                "blinded_central_review": True,
                "baseline_lesion_inventory_separated": True,
                "description": "TEST-ONLY equal human surveillance schedule and coverage; no animal necropsy fields.",
            }
        return {
            "modality": "animal_necroscopy_pathology",
            "organ_grid": list(D6_ORGAN_GRID),
            "blinded_review": True,
            "cause_adjudication_performed": True,
            "target_tissue_pathology_included": True,
            "description": "TEST-ONLY complete 9-organ blinded pathology grid with target tissue.",
        }

    def d6_arm_accounting():
        if model_class == "human":
            return [
                {
                    "arm_id": "arm-treated", "enrolled": 2, "randomized": 2, "dosed": 2, "completers": 2,
                    "withdrawn_or_lost": 0, "died": 0, "excluded": 0,
                },
                {
                    "arm_id": "arm-vehicle", "enrolled": 2, "randomized": 2, "dosed": 0, "completers": 2,
                    "withdrawn_or_lost": 0, "died": 0, "excluded": 0,
                },
            ]
        rows = [
            {
                "arm_id": "arm-treated", "enrolled": 2, "dosed": 2, "surviving": 1,
                "early_death": 1, "necropsied": 2, "excluded": 0,
            },
            {
                "arm_id": "arm-vehicle", "enrolled": 2, "dosed": 0, "surviving": 2,
                "early_death": 0, "necropsied": 2, "excluded": 0,
            },
        ]
        if use_hazard_arm:
            rows.append({
                "arm_id": "arm-hazard", "enrolled": 2, "dosed": 2, "surviving": 2,
                "early_death": 0, "necropsied": 2, "excluded": 0,
            })
        return rows

    def d6_unit_rows():
        if model_class == "human":
            return [
                {
                    "unit_id": uid, "arm_id": arm_id, "enrolled": True, "randomized": True,
                    "dosed": arm_id == "arm-treated", "completer": True, "withdrawn_or_lost": False,
                    "died": False, "excluded": False, "disposition": "completer",
                    "serious_adverse_event": False, "target_relevant_neoplasia": True,
                }
                for arm_id, uid in (("arm-treated", "u1"), ("arm-treated", "u2"), ("arm-vehicle", "u3"), ("arm-vehicle", "u4"))
            ]
        rows = [
            {
                "unit_id": "u1", "arm_id": "arm-treated", "enrolled": True, "dosed": True,
                "surviving": True, "early_death": False, "necropsied": True, "excluded": False,
                "terminal_disposition": "surviving_necropsied", "cause_adjudicated": False,
                "serious_adverse_event": False, "target_relevant_neoplasia": True,
            },
            {
                "unit_id": "u2", "arm_id": "arm-treated", "enrolled": True, "dosed": True,
                "surviving": False, "early_death": True, "necropsied": True, "excluded": False,
                "terminal_disposition": "early_death_necropsied", "cause_adjudicated": True,
                "serious_adverse_event": False, "target_relevant_neoplasia": True,
            },
            {
                "unit_id": "u3", "arm_id": "arm-vehicle", "enrolled": True, "dosed": False,
                "surviving": True, "early_death": False, "necropsied": True, "excluded": False,
                "terminal_disposition": "surviving_necropsied", "cause_adjudicated": False,
                "serious_adverse_event": False, "target_relevant_neoplasia": True,
            },
            {
                "unit_id": "u4", "arm_id": "arm-vehicle", "enrolled": True, "dosed": False,
                "surviving": True, "early_death": False, "necropsied": True, "excluded": False,
                "terminal_disposition": "surviving_necropsied", "cause_adjudicated": False,
                "serious_adverse_event": False, "target_relevant_neoplasia": True,
            },
        ]
        if use_hazard_arm:
            for unit_id in ("u5", "u6"):
                rows.append({
                    "unit_id": unit_id, "arm_id": "arm-hazard", "enrolled": True, "dosed": True,
                    "surviving": True, "early_death": False, "necropsied": True, "excluded": False,
                    "terminal_disposition": "surviving_necropsied", "cause_adjudicated": False,
                    "serious_adverse_event": False, "target_relevant_neoplasia": True,
                })
        return rows

    def d6_hazard_assessments():
        if not use_hazard_arm:
            return []
        expected_lesion = d6_lesion_definitions[0]["lesion_kind"]
        return [{
            "arm_id": "arm-hazard",
            "hazard_kind": "hazard_control",
            "applicable_modalities": sorted(hazard_triggered_modalities),
            "reference_status": "informative_positive",
            "expected_lesion_kinds": [expected_lesion],
            "expected_lesion_confirmed": True,
            "description": "TEST-ONLY informative positive hazard reference with direct expected-lesion confirmation.",
        }]

    def d7_schedule():
        return {
            "prespecified": True,
            "required_assessments": [
                {"time": 84, "measurement_kind": "post_withdrawal_measurement"},
                {"time": 112, "measurement_kind": "post_withdrawal_measurement"},
            ],
            "final_required_horizon": 112,
            "description": "TEST-ONLY prespecified two-time post-withdrawal schedule including final horizon.",
        }

    def d7_withdrawal_control():
        return {
            "off_active_treatment_during_durability": True,
            "same_schedule_as_treated": True,
            "control_matches_intervention": True,
            "applicability_rationale": "TEST-ONLY matched withdrawal control is off active treatment and matches the declared intervention modality.",
            "description": "TEST-ONLY matched withdrawal/vehicle control with same post-withdrawal schedule.",
        }

    def d7_outcome_definitions():
        return {
            "prespecified": True,
            "nonresponse_definition": "TEST-ONLY prespecified nonresponse definition before durability analysis.",
            "rebound_definition": "TEST-ONLY prespecified rebound definition distinct from nonresponse.",
            "loss_of_effect_definition": "TEST-ONLY prespecified loss-of-effect definition after prior response.",
            "description": "TEST-ONLY prespecified durability outcome definitions.",
        }

    def d7_attrition_accounting():
        arms_rows = [
            {
                "arm_id": arm_id, "enrolled": 2, "withdrawn": 0, "excluded": 0, "terminal_events": 0,
                "nonresponse": 0, "rebound": 0, "loss_of_effect": 0, "completers": 2,
            }
            for arm_id in ("arm-treated", "arm-vehicle")
        ]
        unit_rows = [
            {
                "unit_id": uid, "arm_id": arm_id, "enrolled": True, "withdrawn": False, "excluded": False,
                "terminal_event": False, "nonresponse": False, "rebound": False, "loss_of_effect": False,
                "completer": True, "disposition": "completer",
            }
            for arm_id, uid in (("arm-treated", "u1"), ("arm-treated", "u2"), ("arm-vehicle", "u3"), ("arm-vehicle", "u4"))
        ]
        return {"arms": arms_rows, "units": unit_rows}

    ledger = {
        "visible_color_phenotype": {
            **ledger_common("sufficient_for_research_evidence", ["ep-color"]),
            "follow_up_duration_time_units": 56,
            "schedule": variant_visible_schedule(),
            "color_claim": {
                "claim_made": False, "claim_kind": "none", "primary_color_channels": [], "direction": "none",
                "research_relevance_threshold": None, "target_color_values": None,
                "description": "TEST-ONLY no claim.",
            },
        },
        "melanocyte_and_melanin_state": {
            **ledger_common("sufficient_for_research_evidence", [d2_endpoint_assay[role][0] for role in d2_roles]),
            "follow_up_duration_time_units": 56,
            "schedule": variant_schedule(),
            "old_new_claim_made": old_new_claim_made,
        },
        "clonal_spatial_distribution": {
            **ledger_common("sufficient_for_research_evidence", [d3_endpoint_assay[role][0] for role in d3_roles]),
            "follow_up_duration_time_units": 56,
            "schedule": variant_schedule(),
            "clonal_applicability": clonal_applicability,
            "clonal_applicability_rationale": "TEST-ONLY clonal applicability declaration.",
        },
        "genomic_chromatin_safety": {
            **ledger_common("sufficient_for_research_evidence", [d4_endpoint_assay[role][0] for role in d4_roles]),
            "follow_up_duration_time_units": 56,
            "schedule": variant_schedule(),
            "uv_exposure_details": uv_details,
        },
        "tissue_specific_function": {
            **ledger_common("sufficient_for_research_evidence", [d5_endpoint_assay[role][0] for role in d5_roles]),
            "follow_up_duration_time_units": 56,
            "schedule": variant_schedule(),
            "subgate_details": d5_subgate_details,
        },
        "oncogenic_outcomes": {
            **ledger_common("sufficient_for_research_evidence", ["ep-d6"]),
            "comparator_arm_ids": ["arm-hazard", "arm-vehicle"] if use_hazard_arm else ["arm-vehicle"],
            "follow_up_duration_time_units": 56,
            "exposure_duration_time_units": 56,
            "schedule": variant_schedule(),
            "lesion_definitions": d6_lesion_definitions,
            "surveillance_details": d6_surveillance_details(),
            "arm_accounting": d6_arm_accounting(),
            "units": d6_unit_rows(),
            **({"hazard_control_assessments": d6_hazard_assessments()} if use_hazard_arm else {}),
        },
        "post_withdrawal_durability": {
            **ledger_common("sufficient_for_research_evidence", d7_endpoint_ids),
            "follow_up_duration_time_units": 112,
            "schedule": d7_schedule(),
            "washout_duration_time_units": 28,
            "genomic_chromatin_persistence_claim_made": False,
            "withdrawal_control": d7_withdrawal_control(),
            "outcome_definitions": d7_outcome_definitions(),
            "attrition_accounting": d7_attrition_accounting(),
        },
    }
    return {
        "schema_id": "baseevidence-pigmentation-evidence-input/1",
        "dataset_id": f"TEST-ONLY-{tissue_kind}-{model_class}-{scope_suffix}",
        "scope_id": f"TEST-ONLY:{model_class}:{tissue_kind}:{scope_suffix}",
        "species_id": "homo_sapiens" if model_class == "human" else "TEST-ONLY-animal-species",
        "model_class": model_class,
        "intended_use": "cosmetic_pigmentation",
        "time_unit": "day",
        "provenance": variant_provenance(),
        "intervention_metadata": meta,
        "target_tissue": {"tissue_id": f"tissue-{tissue_kind}", "tissue_kind": tissue_kind, "description": "TEST-ONLY tissue"},
        "target_site": {"site_id": site_id, "anatomical_location": "TEST-ONLY-location", "description": "TEST-ONLY site"},
        "sites": [{"site_id": site_id, "anatomical_location": "TEST-ONLY-location", "description": "TEST-ONLY site"}],
        "compartments": [
            {"compartment_id": cid, "site_id": site_id, "compartment_kind": kind, "description": "TEST-ONLY compartment"}
            for cid, kind in config["compartments"]
        ],
        "independent_units": units,
        "arms": arms,
        "endpoints": endpoints,
        "assays": assays,
        "clones": [
            {"clone_id": "CLONE-1", "provenance": variant_provenance(), "direct_empirical": True, "direct_measurement": True, "description": "TEST-ONLY clone 1"},
            {"clone_id": "CLONE-2", "provenance": variant_provenance(), "direct_empirical": True, "direct_measurement": True, "description": "TEST-ONLY clone 2"},
        ] if clonal_applicability else [],
        "qc_records": qc_records,
        "observations": observations,
        "evidence_ledger": ledger,
        "limitations": "TEST-ONLY measured-looking fixture; all values invented and unverified.",
    }


def animal_meta():
    return meta_flags(
        cell_delivery=True,
        pluripotent_or_reprogramming_derived=True,
        dna_editing=True,
        epigenetic_or_transcriptional_editing=True,
        sequence_modifying_editor_used=True,
        integrating_vector=True,
        uv_exposure=True,
    )


def human_hair_document():
    return variant_document("hair_follicle", "human", meta_flags(), clonal_applicability=True, scope_suffix="hair")


def human_iris_document():
    return variant_document("iris_eye", "human", meta_flags(), clonal_applicability=True, scope_suffix="iris")


def animal_skin_document():
    return variant_document("skin", "animal", animal_meta(), clonal_applicability=True, scope_suffix="animal-triggers")


def animal_iris_document():
    return variant_document("iris_eye", "animal", meta_flags(), clonal_applicability=True, scope_suffix="animal-iris")


def animal_hair_document():
    return variant_document("hair_follicle", "animal", meta_flags(), clonal_applicability=True, scope_suffix="animal-hair")


def two_stratum_surveillance_document(*, dark_comparator_kind="vehicle_withdrawal", dark_comparator_dosed=False):
    document = copy.deepcopy(measured_document())
    unit_map = {"u1": "u5", "u2": "u6", "u3": "u7", "u4": "u8"}
    for old_unit in ("u1", "u2", "u3", "u4"):
        clone = copy.deepcopy(next(item for item in document["independent_units"] if item["unit_id"] == old_unit))
        clone["unit_id"] = unit_map[old_unit]
        clone["baseline_pigmentation_class"] = "dark"
        clone["description"] = "TEST-ONLY dark-stratum unit"
        document["independent_units"].append(clone)
    treated_arm = next(item for item in document["arms"] if item["arm_id"] == "arm-treated")
    treated_arm["unit_ids"] = ["u1", "u2", "u5", "u6"]
    document["arms"].append({
        "arm_id": "arm-vehicle-dark",
        "role": "comparator",
        "comparator_kind": dark_comparator_kind,
        "control_class": "negative_control",
        "matched_to_treated": True,
        "unit_ids": ["u7", "u8"],
        "description": "TEST-ONLY dark-stratum matched negative comparator",
    })
    cloned_observations = []
    for observation in list(document["observations"]):
        unit_id = observation["unit_id"]
        if unit_id not in unit_map:
            continue
        clone = copy.deepcopy(observation)
        clone["observation_id"] = "dark-" + observation["observation_id"]
        clone["unit_id"] = unit_map[unit_id]
        if observation["arm_id"] == "arm-vehicle":
            clone["arm_id"] = "arm-vehicle-dark"
        cloned_observations.append(clone)
    document["observations"].extend(cloned_observations)
    for entry in document["evidence_ledger"].values():
        comparator_arm_ids = sorted(set(entry["comparator_arm_ids"]) | {"arm-vehicle-dark"})
        entry["comparator_arm_ids"] = comparator_arm_ids
    d6_entry = document["evidence_ledger"]["oncogenic_outcomes"]
    d6_arms = {row["arm_id"]: row for row in d6_entry["arm_accounting"]}
    d6_arms["arm-treated"].update({
        "enrolled": 4, "randomized": 4, "dosed": 4, "completers": 4,
        "withdrawn_or_lost": 0, "died": 0, "excluded": 0,
    })
    d6_arms["arm-vehicle"].update({
        "enrolled": 2, "randomized": 2, "dosed": 0, "completers": 2,
        "withdrawn_or_lost": 0, "died": 0, "excluded": 0,
    })
    d6_arms["arm-vehicle-dark"] = {
        "arm_id": "arm-vehicle-dark", "enrolled": 2, "randomized": 2,
        "dosed": 2 if dark_comparator_dosed else 0, "completers": 2,
        "withdrawn_or_lost": 0, "died": 0, "excluded": 0,
    }
    d6_entry["arm_accounting"] = list(d6_arms.values())
    base_d6_units = {(row["unit_id"], row["arm_id"]): row for row in d6_entry["units"]}
    for old_unit, new_unit in (("u1", "u5"), ("u2", "u6")):
        clone = copy.deepcopy(base_d6_units[(old_unit, "arm-treated")])
        clone["unit_id"] = new_unit
        d6_entry["units"].append(clone)
    for old_unit, new_unit in (("u3", "u7"), ("u4", "u8")):
        clone = copy.deepcopy(base_d6_units[(old_unit, "arm-vehicle")])
        clone["unit_id"] = new_unit
        clone["arm_id"] = "arm-vehicle-dark"
        clone["dosed"] = bool(dark_comparator_dosed)
        d6_entry["units"].append(clone)
    d7_entry = document["evidence_ledger"]["post_withdrawal_durability"]
    d7_arms = {row["arm_id"]: row for row in d7_entry["attrition_accounting"]["arms"]}
    d7_arms["arm-treated"].update({
        "enrolled": 4, "withdrawn": 0, "excluded": 0, "terminal_events": 0,
        "nonresponse": 0, "rebound": 0, "loss_of_effect": 0, "completers": 4,
    })
    d7_arms["arm-vehicle"].update({
        "enrolled": 2, "withdrawn": 0, "excluded": 0, "terminal_events": 0,
        "nonresponse": 0, "rebound": 0, "loss_of_effect": 0, "completers": 2,
    })
    d7_arms["arm-vehicle-dark"] = {
        "arm_id": "arm-vehicle-dark", "enrolled": 2, "withdrawn": 0, "excluded": 0,
        "terminal_events": 0, "nonresponse": 0, "rebound": 0, "loss_of_effect": 0, "completers": 2,
    }
    d7_entry["attrition_accounting"]["arms"] = list(d7_arms.values())
    base_d7_units = {(row["unit_id"], row["arm_id"]): row for row in d7_entry["attrition_accounting"]["units"]}
    for old_unit, new_unit in (("u1", "u5"), ("u2", "u6")):
        clone = copy.deepcopy(base_d7_units[(old_unit, "arm-treated")])
        clone["unit_id"] = new_unit
        d7_entry["attrition_accounting"]["units"].append(clone)
    for old_unit, new_unit in (("u3", "u7"), ("u4", "u8")):
        clone = copy.deepcopy(base_d7_units[(old_unit, "arm-vehicle")])
        clone["unit_id"] = new_unit
        clone["arm_id"] = "arm-vehicle-dark"
        d7_entry["attrition_accounting"]["units"].append(clone)
    return document


def permute_object_keys(value, *, reverse=False):
    if isinstance(value, dict):
        return {key: permute_object_keys(value[key], reverse=reverse) for key in sorted(value, reverse=reverse)}
    if isinstance(value, list):
        return [permute_object_keys(item, reverse=reverse) for item in value]
    return value


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(child) for key, child in value.items()}
    if isinstance(value, list):
        return [reverse_arrays(child) for child in reversed(value)]
    return value


def set_primary_horizon(document, domain, horizon, *, shift_d7=False):
    ledger_keys = {
        D1: "visible_color_phenotype",
        D2: "melanocyte_and_melanin_state",
        D3: "clonal_spatial_distribution",
        D4: "genomic_chromatin_safety",
        D5: "tissue_specific_function",
        D7: "post_withdrawal_durability",
    }
    entry = document["evidence_ledger"][ledger_keys[domain]]
    entry["follow_up_duration_time_units"] = horizon
    entry["schedule"]["final_required_horizon"] = horizon
    for assessment in entry["schedule"]["required_assessments"]:
        if assessment["measurement_kind"] in ("final_measurement", "final_visible_color"):
            assessment["time"] = horizon
    for observation in document["observations"]:
        if observation["domain"] == domain and observation["phase"] == "final":
            observation["time"] = horizon
    if shift_d7:
        d7 = document["evidence_ledger"]["post_withdrawal_durability"]
        washout = d7["washout_duration_time_units"]
        old_times = sorted({item["time"] for item in d7["schedule"]["required_assessments"]})
        spacing = max(old_times[-1] - old_times[0], 14.0) if len(old_times) > 1 else 28.0
        new_times = [horizon + washout + spacing * index for index in range(max(len(old_times), 2))]
        mapping = dict(zip(old_times, new_times))
        for assessment in d7["schedule"]["required_assessments"]:
            assessment["time"] = mapping.get(assessment["time"], assessment["time"])
        d7["schedule"]["final_required_horizon"] = new_times[-1]
        d7["follow_up_duration_time_units"] = new_times[-1]
        for observation in document["observations"]:
            if observation["domain"] == D7 and observation["phase"] == "post_withdrawal":
                observation["time"] = mapping.get(observation["time"], observation["time"])


def d5_endpoint(document, role):
    return next(ep for ep in document["endpoints"] if ep["domain"] == D5 and ep["role"] == role)


def d6_obs(document, unit_id, arm_id, mk="final_measurement"):
    return next(
        o for o in document["observations"]
        if o["domain"] == D6 and o["unit_id"] == unit_id and o["arm_id"] == arm_id and o["measurement_kind"] == mk
    )


def d6_arm_row(document, arm_id):
    return next(row for row in document["evidence_ledger"]["oncogenic_outcomes"]["arm_accounting"] if row["arm_id"] == arm_id)


def d6_unit_row(document, unit_id, arm_id):
    return next(
        row for row in document["evidence_ledger"]["oncogenic_outcomes"]["units"]
        if row["unit_id"] == unit_id and row["arm_id"] == arm_id
    )


def d7_endpoint_by_role(document, role):
    return next(e for e in document["endpoints"] if e["domain"] == D7 and e["role"] == role)


def remove_d7_role(document, role):
    ep = d7_endpoint_by_role(document, role)
    document["evidence_ledger"]["post_withdrawal_durability"]["required_endpoint_ids"].remove(ep["endpoint_id"])


def d7_obs(document, role, unit_id, time, region_id=None):
    ep = d7_endpoint_by_role(document, role)
    return next(
        o for o in document["observations"]
        if o["domain"] == D7 and o["endpoint_id"] == ep["endpoint_id"]
        and o["unit_id"] == unit_id and o["time"] == time
        and (region_id is None or o.get("region_id") == region_id)
    )


def d7_arm_row(document, arm_id):
    return next(
        row for row in document["evidence_ledger"]["post_withdrawal_durability"]["attrition_accounting"]["arms"]
        if row["arm_id"] == arm_id
    )


def d7_unit_row(document, unit_id, arm_id):
    return next(
        row for row in document["evidence_ledger"]["post_withdrawal_durability"]["attrition_accounting"]["units"]
        if row["unit_id"] == unit_id and row["arm_id"] == arm_id
    )


class PigmentationEmpiricalChecks(unittest.TestCase):
    def gate(self, document, domain):
        return assess_pigmentation_evidence_input(document)["evidence_gates"][domain]

    def assert_blocked_contains(self, document, domain, expected_codes, label=""):
        gate = self.gate(document, domain)
        codes = set(gate["blocking_codes"])
        missing = set(expected_codes) - codes
        self.assertFalse(gate["gate_passed_for_research_evidence"], label or str(expected_codes))
        self.assertFalse(missing, f"{label}: missing {sorted(missing)} in {sorted(codes)}")
        return gate

    def assert_exact_blocked(self, document, domain, expected_codes, label=""):
        gate = self.gate(document, domain)
        self.assertFalse(gate["gate_passed_for_research_evidence"], label)
        self.assertEqual(sorted(set(gate["blocking_codes"])), sorted(set(expected_codes)), label)
        self.assertTrue(gate["blocking_reasons"], label)
        self.assertNotEqual(gate["evidence_status"], "measured_complete_for_research_evidence", label)
        return gate

    def assert_all_seven_pass(self, report, label=""):
        for domain in (D1, D2, D3, D4, D5, D6, D7):
            gate = report["evidence_gates"][domain]
            self.assertEqual(gate["evidence_status"], "measured_complete_for_research_evidence", (label, domain, gate["blocking_reasons"]))
            self.assertTrue(gate["gate_passed_for_research_evidence"], (label, domain, gate["blocking_reasons"]))
            self.assertEqual(gate["blocking_reasons"], [])
        self.assertTrue(report["research_completeness"]["gate_passed_for_research_evidence"], label)
        self.assertTrue(report["research_completeness"]["all_seven_native_domains_measured_complete"], label)
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        self.assertEqual(report["research_completeness"]["human_review_status"], "eligible_for_scoped_human_review")
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        self.assertTrue(all(gate["claim_supported"] is False for gate in report["biological_and_clinical_claim_gates"].values()))

    def test_committed_demo_is_synthetic_not_assessed_overall_false_max_none(self):
        report = assess_pigmentation_evidence_input(synthetic_document())
        self.assertEqual(set(report["evidence_gates"]), {D1, D2, D3, D4, D5, D6, D7})
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "not_assessed")
            self.assertFalse(gate["gate_passed_for_research_evidence"])
            self.assertTrue(gate["blocking_reasons"])
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertFalse(report["research_completeness"]["all_seven_native_domains_measured_complete"])
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")
        self.assertEqual(report["research_completeness"]["human_review_status"], "not_eligible")
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        d5 = report["tissue_specific_function_subgates"]
        active = d5["subgates"][d5["active_subgate_id"]]
        self.assertEqual(active["evidence_status"], "not_assessed")
        self.assertTrue(active["applicable_to_target_tissue"])
        unselected = [item for key, item in d5["subgates"].items() if key != d5["active_subgate_id"]]
        self.assertEqual(len(unselected), 2)
        for item in unselected:
            self.assertFalse(item["applicable_to_target_tissue"])
            self.assertEqual(item["evidence_status"], "not_applicable_target_tissue")
            self.assertEqual(item["implementation_status"], "not_applicable_target_tissue")
        self.assertEqual(empirical._validate_emitted_report(copy.deepcopy(report)), report)

    def test_complete_human_skin_measured_fixture_all_seven_pass_and_claim_limits(self):
        report = assess_pigmentation_evidence_input(measured_document())
        self.assert_all_seven_pass(report, "human-skin")
        self.assertEqual(report["scope"]["target_tissue_kind"], "skin")
        self.assertEqual(report["model_class"], "human")
        d5_summary = report["domain_summaries"][D5]
        self.assertEqual(d5_summary["selected_subgate_id"], D5_SUBGATE_BY_TISSUE["skin"])
        self.assertEqual(set(d5_summary["selected_role_ids"]), set(D5_REQUIRED_ROLES_BY_TISSUE["skin"]))
        d5 = report["tissue_specific_function_subgates"]
        active = d5["subgates"][d5["active_subgate_id"]]
        self.assertTrue(active["gate_passed_for_research_evidence"])
        self.assertEqual(active["implementation_status"], "native_subgate_gate_implemented")
        for key, item in d5["subgates"].items():
            if key != d5["active_subgate_id"]:
                self.assertFalse(item["applicable_to_target_tissue"])
                self.assertEqual(item["evidence_status"], "not_applicable_target_tissue")
                self.assertFalse(item["gate_passed_for_research_evidence"])
        d6_summary = report["domain_summaries"][D6]
        self.assertEqual(d6_summary["design_branch"], "human_cohort_or_paired")
        self.assertEqual(d6_summary["surveillance_details"]["modality"], "human_clinical_surveillance")
        self.assertEqual(set(d6_summary["required_lesion_kinds"]), set(D6_SKIN_HAIR_LESION_KINDS))
        d7_summary = report["domain_summaries"][D7]
        self.assertEqual(d7_summary["final_required_horizon"], 112)
        self.assertEqual(d7_summary["follow_up_duration_time_units"], 112)
        self.assertEqual(d7_summary["washout_duration_time_units"], 28)
        self.assertEqual(d7_summary["washout_completion_time_units"], 84)
        self.assertEqual(d7_summary["primary_persistence_horizon_time_units"], 56)
        self.assertEqual(d7_summary["scheduled_post_withdrawal_times"], [84.0, 112.0])
        self.assertEqual(d7_summary["d5_selected_subgate_id"], D5_SUBGATE_BY_TISSUE["skin"])
        self.assertTrue(d7_summary["clone_partition_observations"])
        self.assertTrue(all(item["lod_bound_only"] for item in d7_summary["clone_partition_observations"]))
        self.assertTrue(all(row["initial_unit_count"] == 2 and row["final_assessed_completer_count"] == 2 for row in d7_summary["stratum_accounting"]))
        self.assertEqual(empirical._validate_emitted_report(copy.deepcopy(report)), report)

    def test_encoded_byte_pins_for_demo_and_measured_report(self):
        demo_raw = encode_pigmentation_evidence(assess_pigmentation_evidence_input(synthetic_document()))
        measured_raw = encode_pigmentation_evidence(assess_pigmentation_evidence_input(measured_document()))
        self.assertEqual(len(demo_raw), 131033)
        self.assertEqual(
            hashlib.sha256(demo_raw).hexdigest(),
            "fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881",
        )
        self.assertEqual(len(measured_raw), 743871)
        self.assertEqual(
            hashlib.sha256(measured_raw).hexdigest(),
            "fae16c89013c4b8b0218624e2fc62b443c38953ff6bd3e6a4f3b69af624b2621",
        )

    def test_exact_mixed_int_float_observed_changes_and_d7_washout_schedule(self):
        huge_int = 9007199254740993
        huge_float = 9007199254740994.0
        self.assertEqual(empirical._exact_native_difference(huge_float, huge_int), 1.0)
        self.assertIs(type(empirical._exact_native_difference(huge_float, huge_int)), float)
        self.assertEqual(empirical._exact_native_difference(huge_int, huge_float), -1.0)
        self.assertEqual(empirical._exact_native_difference(9007199254740993, 0.0), 9007199254740993)
        self.assertIs(type(empirical._exact_native_difference(9007199254740993, 0.0)), int)
        self.assertEqual(empirical._exact_native_sum(huge_int, 1.0), huge_float)
        self.assertEqual(empirical._exact_native_sum(9007199254740993, 2.0), 9007199254740995)
        self.assertIs(type(empirical._exact_native_sum(9007199254740993, 2.0)), int)
        with self.assertRaisesRegex(ValueError, "nonintegral and cannot be represented exactly"):
            empirical._exact_native_sum(9007199254740993, 1.4)
        self.assertEqual(empirical._exact_native_difference(1.1, 1.0), 1.1 - 1.0)
        self.assertEqual(empirical._exact_native_sum(1.0, 2.0), 1.0 + 2.0)
        self.assertIsNone(empirical._exact_native_difference(None, 1.0))
        zero_sum = empirical._exact_native_sum(-0.0, 0.0)
        self.assertEqual(zero_sum, 0.0)
        self.assertEqual(math.copysign(1.0, zero_sum), 1.0)

        def observation_for(document, domain, role, unit_id, arm_id, kind):
            endpoint_id = next(
                item["endpoint_id"] for item in document["endpoints"]
                if item["domain"] == domain and item["role"] == role
            )
            return next(
                item for item in document["observations"]
                if item["domain"] == domain and item["endpoint_id"] == endpoint_id
                and item["unit_id"] == unit_id and item["arm_id"] == arm_id
                and item["measurement_kind"] == kind
            )

        for domain, role, kind in (
            (D1, "direct_visible_color_skin", "color"),
            (D2, "direct_melanocyte_density_or_fraction", "scalar"),
            (D4, "direct_dna_damage", "scalar"),
            (D5, "direct_tewl", "scalar"),
        ):
            document = measured_document()
            if kind == "color":
                baseline = observation_for(
                    document, domain, role, "u1", "arm-treated", "baseline_visible_color"
                )
                final = observation_for(
                    document, domain, role, "u1", "arm-treated", "final_visible_color"
                )
                baseline["color_values"] = {"L": huge_int, "a": 1.0, "b": 2.0}
                final["color_values"] = {"L": huge_float, "a": 1.1, "b": 2.2}
            else:
                baseline = observation_for(
                    document, domain, role, "u1", "arm-treated", "baseline_measurement"
                )
                final = observation_for(
                    document, domain, role, "u1", "arm-treated", "final_measurement"
                )
                baseline["native_value"] = huge_int
                final["native_value"] = huge_float
            report = assess_pigmentation_evidence_input(document)
            self.assert_all_seven_pass(report, f"exact-mixed-change-{domain}")
            outcomes = report["domain_summaries"][domain]["observed_outcomes"]
            if kind == "color":
                outcome = next(
                    item for item in outcomes
                    if item["endpoint_id"] == "ep-color"
                    and item["arm_id"] == "arm-treated" and item["unit_id"] == "u1"
                )
                self.assertEqual(outcome["observed_change"]["L"], 1.0)
                self.assertIs(type(outcome["observed_change"]["L"]), float)
                self.assertEqual(outcome["observed_change"]["a"], 1.1 - 1.0)
                self.assertEqual(outcome["observed_change"]["b"], 2.2 - 2.0)
                self.assertIs(type(outcome["baseline_values"]["L"]), int)
                self.assertIs(type(outcome["final_values"]["L"]), float)
            else:
                outcome = next(
                    item for item in outcomes
                    if item["role"] == role and item["arm_id"] == "arm-treated" and item["unit_id"] == "u1"
                )
                self.assertEqual(outcome["observed_change"], 1.0)
                self.assertIs(type(outcome["observed_change"]), float)
                self.assertIs(type(outcome["baseline_value"]), int)
                self.assertIs(type(outcome["final_value"]), float)

        document = measured_document()
        ledger_keys = {
            D1: "visible_color_phenotype",
            D2: "melanocyte_and_melanin_state",
            D3: "clonal_spatial_distribution",
            D4: "genomic_chromatin_safety",
            D5: "tissue_specific_function",
        }
        for domain, ledger_key in ledger_keys.items():
            entry = document["evidence_ledger"][ledger_key]
            entry["follow_up_duration_time_units"] = huge_int
            entry["schedule"]["final_required_horizon"] = huge_int
            for assessment in entry["schedule"]["required_assessments"]:
                if assessment["measurement_kind"] in ("final_measurement", "final_visible_color"):
                    assessment["time"] = huge_int
            for observation in document["observations"]:
                if observation["domain"] == domain and observation["phase"] == "final":
                    observation["time"] = huge_int
        d7_time_1 = 9007199254740994.0
        d7_time_2 = 9007199254740996.0
        d7_time_map = {84: d7_time_1, 112: d7_time_2}
        d7 = document["evidence_ledger"]["post_withdrawal_durability"]
        d7["washout_duration_time_units"] = 1.0
        for assessment in d7["schedule"]["required_assessments"]:
            assessment["time"] = d7_time_map[assessment["time"]]
        d7["schedule"]["final_required_horizon"] = d7_time_2
        d7["follow_up_duration_time_units"] = d7_time_2
        for observation in document["observations"]:
            if observation["domain"] == D7 and observation["phase"] == "post_withdrawal":
                observation["time"] = d7_time_map[observation["time"]]
        report = assess_pigmentation_evidence_input(document)
        self.assert_all_seven_pass(report, "exact-mixed-d7-washout")
        summary = report["domain_summaries"][D7]
        self.assertEqual(summary["primary_persistence_horizon_time_units"], huge_int)
        self.assertEqual(summary["washout_duration_time_units"], 1.0)
        self.assertEqual(summary["washout_completion_time_units"], d7_time_1)
        self.assertIs(type(summary["washout_completion_time_units"]), float)
        self.assertEqual(summary["scheduled_post_withdrawal_times"], [d7_time_1, d7_time_2])

        document = measured_document()
        baseline = observation_for(
            document, D2, "direct_melanocyte_density_or_fraction", "u1", "arm-treated", "baseline_measurement"
        )
        final = observation_for(
            document, D2, "direct_melanocyte_density_or_fraction", "u1", "arm-treated", "final_measurement"
        )
        baseline["native_value"] = 0.0
        final["native_value"] = 9007199254740993
        report = assess_pigmentation_evidence_input(document)
        outcome = next(
            item for item in report["domain_summaries"][D2]["observed_outcomes"]
            if item["role"] == "direct_melanocyte_density_or_fraction"
            and item["arm_id"] == "arm-treated" and item["unit_id"] == "u1"
        )
        self.assertEqual(outcome["observed_change"], 9007199254740993)
        self.assertIs(type(outcome["observed_change"]), int)

        document = measured_document()
        baseline = observation_for(
            document, D2, "direct_melanocyte_density_or_fraction", "u1", "arm-treated", "baseline_measurement"
        )
        final = observation_for(
            document, D2, "direct_melanocyte_density_or_fraction", "u1", "arm-treated", "final_measurement"
        )
        baseline["native_value"] = 0.1
        final["native_value"] = 9007199254740994.0
        report = assess_pigmentation_evidence_input(document)
        outcome = next(
            item for item in report["domain_summaries"][D2]["observed_outcomes"]
            if item["role"] == "direct_melanocyte_density_or_fraction"
            and item["arm_id"] == "arm-treated" and item["unit_id"] == "u1"
        )
        self.assertIsNone(outcome["observed_change"])
        self.assertTrue(report["evidence_gates"][D2]["gate_passed_for_research_evidence"])

    def test_exact_decimal_washout_boundary_and_representability_regressions(self):
        huge_int = 9007199254740993
        ledger_keys = {
            D1: "visible_color_phenotype",
            D2: "melanocyte_and_melanin_state",
            D3: "clonal_spatial_distribution",
            D4: "genomic_chromatin_safety",
            D5: "tissue_specific_function",
        }

        def build(washout, d7_times):
            document = measured_document()
            for domain, ledger_key in ledger_keys.items():
                entry = document["evidence_ledger"][ledger_key]
                entry["follow_up_duration_time_units"] = huge_int
                entry["schedule"]["final_required_horizon"] = huge_int
                for assessment in entry["schedule"]["required_assessments"]:
                    if assessment["measurement_kind"] in ("final_measurement", "final_visible_color"):
                        assessment["time"] = huge_int
                for observation in document["observations"]:
                    if observation["domain"] == domain and observation["phase"] == "final":
                        observation["time"] = huge_int
            d7 = document["evidence_ledger"]["post_withdrawal_durability"]
            d7["washout_duration_time_units"] = washout
            old_times = sorted({item["time"] for item in d7["schedule"]["required_assessments"]})
            time_map = dict(zip(old_times, d7_times, strict=True))
            for assessment in d7["schedule"]["required_assessments"]:
                assessment["time"] = time_map[assessment["time"]]
            d7["schedule"]["final_required_horizon"] = d7_times[-1]
            d7["follow_up_duration_time_units"] = d7_times[-1]
            for observation in document["observations"]:
                if observation["domain"] == D7 and observation["phase"] == "post_withdrawal":
                    observation["time"] = time_map[observation["time"]]
            return document

        exact_integer_times = [9007199254740995, 9007199254740997]
        report = assess_pigmentation_evidence_input(build(2.0, exact_integer_times))
        self.assert_all_seven_pass(report, "exact-decimal-washout-integral-json-int")
        summary = report["domain_summaries"][D7]
        self.assertEqual(summary["washout_completion_time_units"], 9007199254740995)
        self.assertIs(type(summary["washout_completion_time_units"]), int)
        self.assertEqual(summary["scheduled_post_withdrawal_times"], exact_integer_times)

        nonintegral_times = [9007199254740994.0, 9007199254740996.0]
        nonintegral = build(1.4, nonintegral_times)
        self.assert_exact_blocked(
            nonintegral,
            D7,
            ["post_withdrawal_before_washout", "washout_time_not_exactly_representable"],
            "exact-decimal-washout-nonintegral-nonrepresentable",
        )

    def test_d7_required_roles_independently_mirror_d1_d2_primary_requirements(self):
        def omit_primary_and_d7_role(document, primary_domain, ledger_key, role):
            primary_endpoint = next(
                endpoint for endpoint in document["endpoints"]
                if endpoint["domain"] == primary_domain and endpoint["role"] == role
            )
            document["evidence_ledger"][ledger_key]["required_endpoint_ids"].remove(primary_endpoint["endpoint_id"])
            d7_endpoint = next(
                endpoint for endpoint in document["endpoints"]
                if endpoint["domain"] == D7 and endpoint["role"] == role
            )
            document["evidence_ledger"]["post_withdrawal_durability"]["required_endpoint_ids"].remove(
                d7_endpoint["endpoint_id"]
            )

        document = measured_document()
        omit_primary_and_d7_role(document, D1, "visible_color_phenotype", "direct_visible_color_skin")
        self.assert_exact_blocked(
            document,
            D1,
            ["missing_required_endpoints", "no_required_assay_linked_observations"],
            "independent-d7-d1-color-primary",
        )
        gate = self.assert_exact_blocked(
            document,
            D7,
            ["missing_d1_visible_color_durability_role", "missing_required_domain_role"],
            "independent-d7-d1-color-d7",
        )
        self.assertIn("direct_visible_color_skin", gate["blocking_reasons"][0])

        document = measured_document()
        omit_primary_and_d7_role(document, D2, "melanocyte_and_melanin_state", "direct_pheomelanin_content")
        self.assert_exact_blocked(
            document, D2, ["missing_required_domain_role"], "independent-d7-d2-pheomelanin-primary"
        )
        report = assess_pigmentation_evidence_input(document)
        self.assertIn("direct_pheomelanin_content", report["domain_summaries"][D7]["required_role_ids"])
        self.assert_exact_blocked(
            document,
            D7,
            ["missing_d2_melanocyte_melanin_durability_role", "missing_required_domain_role"],
            "independent-d7-d2-pheomelanin-d7",
        )

        old_new = variant_document(
            "skin", "human", meta_flags(), clonal_applicability=False,
            old_new_claim_made=True, scope_suffix="independent-d7-old-new-claim",
        )
        self.assert_all_seven_pass(assess_pigmentation_evidence_input(old_new), "independent-d7-old-new-valid")
        omit_primary_and_d7_role(
            old_new, D2, "melanocyte_and_melanin_state", "direct_old_new_melanin_fraction"
        )
        self.assert_exact_blocked(
            old_new, D2, ["missing_required_domain_role"], "independent-d7-old-new-primary"
        )
        report = assess_pigmentation_evidence_input(old_new)
        self.assertIn("direct_old_new_melanin_fraction", report["domain_summaries"][D7]["required_role_ids"])
        self.assert_exact_blocked(
            old_new,
            D7,
            ["missing_d2_melanocyte_melanin_durability_role", "missing_required_domain_role"],
            "independent-d7-old-new-d7",
        )

        for flag in ("cell_delivery", "pluripotent_or_reprogramming_derived"):
            with self.subTest(lineage_flag=flag):
                lineage = variant_document(
                    "skin", "human", meta_flags(**{flag: True}), clonal_applicability=False,
                    scope_suffix=f"independent-d7-lineage-{flag}",
                )
                self.assert_all_seven_pass(
                    assess_pigmentation_evidence_input(lineage), f"independent-d7-lineage-valid-{flag}"
                )
                omit_primary_and_d7_role(
                    lineage, D2, "melanocyte_and_melanin_state", "direct_lineage_identity_retention"
                )
                self.assert_exact_blocked(
                    lineage, D2, ["missing_required_domain_role"], f"independent-d7-lineage-primary-{flag}"
                )
                report = assess_pigmentation_evidence_input(lineage)
                self.assertIn("direct_lineage_identity_retention", report["domain_summaries"][D7]["required_role_ids"])
                self.assert_exact_blocked(
                    lineage,
                    D7,
                    ["missing_d2_melanocyte_melanin_durability_role", "missing_required_domain_role"],
                    f"independent-d7-lineage-d7-{flag}",
                )

    def test_recursive_key_and_array_order_determinism(self):
        documents = (
            ("measured", measured_document()),
            ("hair", human_hair_document()),
            ("iris", human_iris_document()),
            ("animal", animal_skin_document()),
        )
        for label, document in documents:
            with self.subTest(label=label):
                first = assess_pigmentation_evidence_input(document)
                for variant in (
                    permute_object_keys(document),
                    reverse_arrays(document),
                    reverse_arrays(permute_object_keys(document, reverse=True)),
                ):
                    self.assertEqual(assess_pigmentation_evidence_input(variant), first)
                raw = encode_pigmentation_evidence(first)
                self.assertEqual(raw, encode_pigmentation_evidence(assess_pigmentation_evidence_input(reverse_arrays(document))))
                roundtripped = json.loads(json.dumps(first, sort_keys=True))
                self.assertEqual(empirical._validate_emitted_report(roundtripped), first)

    def test_private_build_report_and_forged_native_reports_fail_closed(self):
        document = measured_document()
        report = assess_pigmentation_evidence_input(document)
        self.assertEqual(empirical._build_report(copy.deepcopy(document)), report)
        with self.assertRaisesRegex(ValueError, "missing required field"):
            empirical._build_report({"schema_id": empirical.INPUT_SCHEMA_ID})
        forged = copy.deepcopy(report)
        forged["evidence_gates"][D1]["gate_passed_for_research_evidence"] = False
        with self.assertRaisesRegex(ValueError, "native identities"):
            empirical._validate_emitted_report(forged)
        forged = copy.deepcopy(report)
        forged["readiness"]["clinical_ready"] = True
        with self.assertRaisesRegex(ValueError, "native identities"):
            empirical._validate_emitted_report(forged)
        forged = copy.deepcopy(report)
        forged["domain_summaries"][D7]["scheduled_post_withdrawal_times"] = [84.0]
        with self.assertRaisesRegex(ValueError, "native identities"):
            empirical._validate_emitted_report(forged)
        forged = copy.deepcopy(report)
        forged["observation_assessments"][0]["time"] = 999
        with self.assertRaisesRegex(ValueError, "native identities"):
            empirical._validate_emitted_report(forged)
        forged = copy.deepcopy(report)
        forged["observations"][0]["time"] = 999
        with self.assertRaisesRegex(ValueError, "time must be zero"):
            empirical._validate_emitted_report(forged)
        with self.assertRaisesRegex(ValueError, "missing native report fields"):
            empirical._validate_emitted_report({"schema_id": empirical.SCHEMA_ID})

    def test_hair_new_growth_iris_old_new_and_animal_itt_variants(self):
        hair_report = assess_pigmentation_evidence_input(human_hair_document())
        self.assert_all_seven_pass(hair_report, "human-hair")
        self.assertEqual(hair_report["target_tissue"]["tissue_kind"], "hair_follicle")
        hair_d2 = hair_report["domain_summaries"][D2]
        self.assertEqual(len(hair_d2["required_compartments"]), 2)
        self.assertEqual({item["compartment_kind"] for item in hair_d2["required_compartments"]}, {"hair_bulb_matrix", "hair_shaft"})
        shaft_observations = [
            o for o in hair_report["observations"]
            if o["domain"] == D2 and o["compartment_id"] == "comp-shaft"
        ]
        self.assertTrue(shaft_observations)
        self.assertTrue(all(o["specimen_context"] == "newly_grown_hair" for o in shaft_observations))
        self.assertEqual(hair_report["domain_summaries"][D5]["selected_subgate_id"], D5_SUBGATE_BY_TISSUE["hair_follicle"])
        self.assertEqual(set(hair_report["domain_summaries"][D5]["selected_role_ids"]), set(D5_REQUIRED_ROLES_BY_TISSUE["hair_follicle"]))
        self.assertEqual(hair_report["domain_summaries"][D6]["design_branch"], "human_cohort_or_paired")
        self.assertIn("direct_hair_fiber_growth_rate", hair_report["domain_summaries"][D7]["required_role_ids"])
        self.assertEqual(len(hair_report["domain_summaries"][D7]["clone_partition_observations"]), 16)

        iris_report = assess_pigmentation_evidence_input(human_iris_document())
        self.assert_all_seven_pass(iris_report, "human-iris")
        self.assertEqual(iris_report["target_tissue"]["tissue_kind"], "iris_eye")
        iris_d2 = iris_report["domain_summaries"][D2]
        self.assertEqual(len(iris_d2["required_compartments"]), 2)
        self.assertEqual({item["compartment_kind"] for item in iris_d2["required_compartments"]}, {"anterior_iris_stroma", "posterior_iris_pigment_epithelium"})
        self.assertIn("direct_old_new_melanin_fraction", iris_d2["required_role_ids"])
        self.assertTrue(iris_d2["old_new_fraction_required"])
        self.assertEqual(iris_report["domain_summaries"][D5]["selected_subgate_id"], D5_SUBGATE_BY_TISSUE["iris_eye"])
        self.assertIn("direct_old_new_melanin_fraction", iris_report["domain_summaries"][D7]["required_role_ids"])
        self.assertIn("direct_visual_function", iris_report["domain_summaries"][D7]["required_role_ids"])

        animal_report = assess_pigmentation_evidence_input(animal_skin_document())
        self.assert_all_seven_pass(animal_report, "animal-skin")
        self.assertEqual(animal_report["model_class"], "animal")
        animal_d6 = animal_report["domain_summaries"][D6]
        self.assertEqual(animal_d6["design_branch"], "animal_itt_pathology")
        self.assertEqual(animal_d6["surveillance_details"]["modality"], "animal_necroscopy_pathology")
        self.assertEqual(set(animal_d6["surveillance_details"]["organ_grid"]), set(D6_ORGAN_GRID))
        self.assertTrue(animal_d6["surveillance_details"]["blinded_review"])
        self.assertTrue(animal_d6["surveillance_details"]["target_tissue_pathology_included"])
        rows = {(row["unit_id"], row["arm_id"]): row for row in animal_d6["unit_disposition_rows"]}
        self.assertEqual(rows[("u2", "arm-treated")]["terminal_disposition"], "early_death_necropsied")
        self.assertTrue(rows[("u2", "arm-treated")]["early_death"])
        self.assertTrue(rows[("u2", "arm-treated")]["necropsied"])
        self.assertTrue(rows[("u2", "arm-treated")]["cause_adjudicated"])
        self.assertFalse(rows[("u3", "arm-vehicle")]["dosed"])
        self.assertEqual(animal_report["domain_summaries"][D4]["triggered_role_ids"], sorted([
            "direct_integration_site_profile",
            "direct_locus_specific_chromatin_off_target",
            "direct_off_target_sequence_outcome",
            "direct_on_target_sequence_outcome",
            "direct_repeat_heterochromatin_off_target",
            "direct_tp53_or_oncogene_clonal_selection",
            "direct_uv_photoproduct_or_mutation",
        ]))
        self.assertTrue(animal_report["domain_summaries"][D4]["off_target_bounds"])
        self.assertIn("direct_mutation_burden", animal_report["domain_summaries"][D7]["required_role_ids"])
        self.assertIn("direct_off_target_sequence_outcome", animal_report["domain_summaries"][D7]["required_role_ids"])
        self.assertTrue(all(item["lod_bound_only"] for item in animal_report["domain_summaries"][D7]["clone_partition_observations"]))

    def test_d6_human_vs_animal_surveillance_disposition_schema_controls(self):
        human = measured_document()
        human_summary = assess_pigmentation_evidence_input(human)["domain_summaries"][D6]
        self.assertEqual(human_summary["design_branch"], "human_cohort_or_paired")
        self.assertEqual(human_summary["surveillance_details"]["modality"], "human_clinical_surveillance")
        self.assertTrue(human_summary["surveillance_details"]["regional_lymph_node_assessment"])
        self.assertTrue(human_summary["surveillance_details"]["blinded_central_review"])
        human_rows = human_summary["unit_disposition_rows"]
        self.assertTrue(all("terminal_disposition" not in row and "surviving" not in row and "necropsied" not in row for row in human_rows))
        self.assertTrue(all(row["completer"] is True for row in human_rows))
        self.assertTrue(all(row["dosed"] is False for row in human_rows if row["arm_id"] == "arm-vehicle"))
        self.assertTrue(all(row["dosed"] is True for row in human_rows if row["arm_id"] == "arm-treated"))
        mixed = copy.deepcopy(human)
        next(row for row in mixed["evidence_ledger"]["oncogenic_outcomes"]["units"] if row["arm_id"] == "arm-treated")["surviving"] = True
        with self.assertRaisesRegex(ValueError, "unknown field.*surviving"):
            assess_pigmentation_evidence_input(mixed)
        animal = animal_skin_document()
        animal_summary = assess_pigmentation_evidence_input(animal)["domain_summaries"][D6]
        self.assertEqual(animal_summary["design_branch"], "animal_itt_pathology")
        self.assertEqual(animal_summary["surveillance_details"]["modality"], "animal_necroscopy_pathology")
        self.assertTrue(animal_summary["surveillance_details"]["cause_adjudication_performed"])
        animal_rows = animal_summary["unit_disposition_rows"]
        self.assertTrue(all("randomized" not in row and "completer" not in row for row in animal_rows))
        self.assertEqual(sum(row["enrolled"] for row in animal_summary["arm_accounting"]), 6)
        self.assertEqual(sum(row["necropsied"] for row in animal_summary["arm_accounting"]), 6)
        self.assertEqual(
            [(row["arm_id"], row["surviving"], row["early_death"], row["excluded"]) for row in animal_summary["arm_accounting"]],
            [("arm-hazard", 2, 0, 0), ("arm-treated", 1, 1, 0), ("arm-vehicle", 2, 0, 0)],
        )
        self.assertIn("arm-hazard", animal_summary["hazard_control_arm_ids"])
        self.assertEqual(animal_summary["hazard_control_outcomes"][0]["reference_status"], "informative_positive")
        self.assertTrue(animal_summary["hazard_control_outcomes"][0]["expected_lesion_confirmed_in_pathology"])
        self.assertTrue(animal_summary["final_lesion_presence_counts"])
        self.assertTrue(any(counts["present_true"] > 0 for counts in animal_summary["final_lesion_presence_counts"].values()))
        self.assertIn(("u5", "arm-hazard"), {(row["unit_id"], row["arm_id"]) for row in animal_rows})

    def test_d7_two_time_washout_common_completers_and_direct_d1_d5_repetition(self):
        document = measured_document()
        report = assess_pigmentation_evidence_input(document)
        d7 = report["domain_summaries"][D7]
        self.assertEqual(d7["scheduled_post_withdrawal_times"], [84.0, 112.0])
        self.assertTrue(all(time > 0 for time in d7["scheduled_post_withdrawal_times"]))
        self.assertEqual(d7["final_required_horizon"], 112)
        self.assertEqual(d7["washout_completion_time_units"], d7["primary_persistence_horizon_time_units"] + d7["washout_duration_time_units"])
        self.assertGreater(d7["washout_completion_time_units"], d7["primary_persistence_horizon_time_units"])
        self.assertTrue(all(time >= d7["washout_completion_time_units"] for time in d7["scheduled_post_withdrawal_times"]))
        self.assertEqual(set(d7["required_role_ids"]), {
            "direct_visible_color_skin",
            "direct_melanocyte_density_or_fraction", "direct_eumelanin_content",
            "direct_pheomelanin_content", "direct_lineage_identity_retention",
            "direct_melanocyte_compartment_distribution", "direct_pigment_compartment_distribution",
            "direct_spatial_coverage", "direct_labeled_clone_partition",
            "direct_dna_damage", "direct_mutation_burden", "direct_copy_number_or_karyotype",
            "direct_chromatin_accessibility", "direct_heterochromatin_integrity",
            "direct_tp53_or_oncogene_clonal_selection",
            "direct_tewl", "direct_barrier_recovery_challenge", "direct_uv_erythema_response",
        })
        self.assertEqual(d7["d5_selected_subgate_id"], D5_SUBGATE_BY_TISSUE["skin"])
        for arm_id in ("arm-treated", "arm-vehicle"):
            declared = {"u1", "u2"} if arm_id == "arm-treated" else {"u3", "u4"}
            for role in d7["required_role_ids"]:
                self.assertEqual(set(d7["survivor_subsets_by_arm_role"][f"{arm_id}|{role}"]), declared)
        d7_observations = [o for o in report["observations"] if o["domain"] == D7]
        self.assertTrue(all(o["status"] == "measured" for o in d7_observations))
        self.assertTrue(all(o["phase"] == "post_withdrawal" for o in d7_observations))
        self.assertEqual({o["time"] for o in d7_observations}, {84.0, 112.0})
        for endpoint_id in d7["required_endpoint_ids"]:
            times = sorted({o["time"] for o in d7_observations if o["endpoint_id"] == endpoint_id})
            self.assertEqual(times, [84.0, 112.0])
        self.assertTrue(all(row["final_assessed_completer_count"] == 2 for row in d7["stratum_accounting"]))
        self.assertEqual(d7["withdrawal_metadata"]["withdrawal_start_time"], d7["withdrawal_metadata"]["last_administration_time"])
        self.assertFalse(d7["withdrawal_metadata"]["maintenance_after_withdrawal"])
        self.assertTrue(d7["withdrawal_control"]["control_matches_intervention"])
        self.assertTrue(d7["outcome_definitions"]["prespecified"])
        self.assertTrue(all(row["nonresponse"] is False and row["rebound"] is False and row["loss_of_effect"] is False for row in d7["attrition_accounting"]["units"]))

    def test_direct_proxy_provenance_and_matched_stratum_failures(self):
        document = measured_document()
        ep = next(e for e in document["endpoints"] if e["endpoint_id"] == "ep-color")
        ep["role"] = "melanin_index"
        gate = self.assert_blocked_contains(document, D1, ["proxy_or_incompatible_endpoint_role"], "d1 proxy")
        self.assertFalse(gate["gate_passed_for_research_evidence"])

        document = measured_document()
        document["observations"][0]["color_values"] = {"L": 60}
        with self.assertRaisesRegex(ValueError, "missing required color channel"):
            assess_pigmentation_evidence_input(document)
        document = measured_document()
        next(a for a in document["assays"] if a["assay_id"] == "assay-color")["color_channels"] = ["L"]
        with self.assertRaisesRegex(ValueError, "at least two calibrated color channels"):
            assess_pigmentation_evidence_input(document)

        document = measured_document()
        next(unit for unit in document["independent_units"] if unit["unit_id"] == "u1")["provenance"] = provenance("synthetic")
        report = assess_pigmentation_evidence_input(document)
        for domain in (D1, D2, D3, D4, D5, D6, D7):
            with self.subTest(domain=domain):
                gate = report["evidence_gates"][domain]
                self.assertEqual(gate["evidence_status"], "synthetic_only")
                self.assertFalse(gate["gate_passed_for_research_evidence"])
                self.assertIn("nonmeasured_independent_unit_provenance", gate["blocking_codes"])
        assessment = next(item for item in report["independent_unit_assessments"] if item["domain"] == D1 and item["unit_id"] == "u1")
        self.assertEqual(assessment["empirical_status"], "synthetic_declared")
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])

        document = measured_document()
        next(unit for unit in document["independent_units"] if unit["unit_id"] == "u3")["baseline_pigmentation_class"] = "dark"
        for domain in (D1, D2, D3, D4, D5, D6, D7):
            with self.subTest(domain=domain, case="matched_stratum"):
                gate = self.assert_blocked_contains(document, domain, ["matched_cohort_stratum_mismatch"])
                self.assertFalse(gate["gate_passed_for_research_evidence"])

        document = measured_document()
        target = next(o for o in document["observations"] if o["domain"] == D5 and o["unit_id"] == "u1" and o["measurement_kind"] == "final_measurement")
        target["direct_measurement"] = False
        self.assert_blocked_contains(document, D5, ["nonmeasured_observation", "missing_or_nonmeasured_required_assessment"], "non-direct D5")


    def test_d2_d4_adversarial_probes_have_exact_reason_codes(self):
        base = measured_document()
        animal = animal_skin_document()
        hair = human_hair_document()
        iris = human_iris_document()

        def probe(name, document, domain, codes):
            with self.subTest(probe=name):
                self.assert_exact_blocked(document, domain, codes, name)

        doc = copy.deepcopy(base)
        target = next(o for o in doc["observations"] if o["domain"] == D3 and o["endpoint_id"] == "ep-d3-clone" and o["arm_id"] == "arm-treated" and o["unit_id"] == "u1" and o["measurement_kind"] == "final_measurement")
        target["clone_partition"]["resolved_other_cells"] += 1
        probe("partition_arithmetic", doc, D3, ["clone_partition_arithmetic_mismatch"])

        doc = copy.deepcopy(base)
        target = next(o for o in doc["observations"] if o["domain"] == D3 and o["endpoint_id"] == "ep-d3-clone")
        target["clone_partition"]["lod_bound"] = 0
        probe("clone_lod_zero", doc, D3, ["invalid_clone_lod_bound"])

        doc = copy.deepcopy(base)
        next(e for e in doc["endpoints"] if e["endpoint_id"] == "ep-d2-eumelanin")["role"] = "melanin_index"
        probe("proxy_melanin", doc, D2, ["proxy_or_incompatible_endpoint_role", "missing_required_domain_role"])

        doc = copy.deepcopy(base)
        doc["evidence_ledger"]["genomic_chromatin_safety"]["required_endpoint_ids"].remove("ep-d4-mutation")
        probe("missing_mutation_role", doc, D4, ["missing_required_domain_role"])

        doc = copy.deepcopy(animal)
        off_ep = next(e["endpoint_id"] for e in doc["endpoints"] if e["role"] == "direct_off_target_sequence_outcome")
        doc["evidence_ledger"]["genomic_chromatin_safety"]["required_endpoint_ids"].remove(off_ep)
        probe("missing_off_target_role", doc, D4, ["missing_required_domain_role"])

        doc = copy.deepcopy(animal)
        target = next(o for o in doc["observations"] if o["domain"] == D4 and o["endpoint_id"] == off_ep and o["unit_id"] == "u1" and o["measurement_kind"] == "final_measurement")
        target["callable_fraction"] = None
        target["lod"] = None
        target["lod_unit"] = None
        probe(
            "off_target_missing_callable_lod",
            doc,
            D4,
            [
                "invalid_off_target_callable_fraction",
                "invalid_off_target_lod_bound",
                "off_target_callable_fraction_or_lod_missing",
            ],
        )

        doc = copy.deepcopy(base)
        next(q for q in doc["qc_records"] if q["component"] == "accessibility_quality" and q["assay_id"] == "assay-d4-mutation")["component"] = "wrong_component"
        probe("wrong_d4_qc_component", doc, D4, ["missing_d4_qc_component"])

        doc = copy.deepcopy(base)
        next(q for q in doc["qc_records"] if q["component"] == "standard_curve" and q["assay_id"] == "assay-d2-eumelanin")["component"] = "wrong_component"
        probe("wrong_d2_qc_component", doc, D2, ["missing_d2_qc_component"])

        doc = copy.deepcopy(base)
        next(q for q in doc["qc_records"] if q["assay_id"] == "assay-color")["kind"] = "direct_melanocyte_melanin_assay_qc"
        with self.assertRaisesRegex(ValueError, "incompatible with its assay domain"):
            assess_pigmentation_evidence_input(doc)

        doc = copy.deepcopy(base)
        doc["observations"] = [
            o for o in doc["observations"]
            if not (o["domain"] == D3 and o["endpoint_id"] == "ep-d3-spatial" and o["region_id"] == "region-2")
        ]
        probe("single_region_spatial", doc, D3, ["single_region_spatial_coverage"])

        doc = copy.deepcopy(hair)
        target = next(o for o in doc["observations"] if o["domain"] == D2 and o["compartment_id"] == "comp-shaft")
        target["specimen_context"] = "retained_old_hair"
        probe("hair_retained_old", doc, D2, ["retained_old_hair_not_allowed", "hair_shaft_not_newly_grown", "non_direct_specimen_context"])

        doc = copy.deepcopy(iris)
        old_ep = next(e["endpoint_id"] for e in doc["endpoints"] if e["role"] == "direct_old_new_melanin_fraction")
        doc["evidence_ledger"]["melanocyte_and_melanin_state"]["required_endpoint_ids"].remove(old_ep)
        probe("iris_missing_old_new", doc, D2, ["missing_required_domain_role"])

        doc = copy.deepcopy(base)
        for observation in doc["observations"]:
            if observation["domain"] == D4:
                observation["batch_id"] = "batch-treated" if observation["arm_id"] == "arm-treated" else "batch-comparator"
        probe("d4_batch_confounding", doc, D4, ["perfect_batch_confounding"])

        doc = copy.deepcopy(animal)
        doc["evidence_ledger"]["genomic_chromatin_safety"]["uv_exposure_details"]["wavelength_resolved"] = False
        probe("uv_not_wavelength_resolved", doc, D4, ["uv_not_wavelength_resolved"])

    def test_d5_adversarial_probes_contain_expected_codes_and_target_subgates(self):
        base = measured_document()

        def probe_contains(name, document, codes):
            with self.subTest(probe=name):
                self.assert_blocked_contains(document, D5, codes, name)

        doc = copy.deepcopy(base)
        ep = d5_endpoint(doc, "direct_tewl")
        doc["evidence_ledger"]["tissue_specific_function"]["required_endpoint_ids"].remove(ep["endpoint_id"])
        probe_contains("missing_direct_function_tewl", doc, ["missing_required_domain_role"])

        doc = copy.deepcopy(base)
        d5_endpoint(doc, "direct_uv_erythema_response")["role"] = "subject_report"
        probe_contains("proxy_function_role", doc, ["proxy_or_incompatible_endpoint_role", "missing_required_domain_role"])

        doc = copy.deepcopy(base)
        d5_endpoint(doc, "direct_tewl")["role"] = "direct_hair_fiber_growth_rate"
        probe_contains("wrong_target_subgate_role", doc, ["wrong_target_subgate_role", "missing_required_domain_role"])

        doc = copy.deepcopy(base)
        next(item for item in doc["independent_units"] if item["unit_id"] == "u3")["baseline_pigmentation_class"] = "dark"
        probe_contains("matched_stratum_mismatch", doc, ["matched_cohort_stratum_mismatch"])

        doc = copy.deepcopy(base)
        next(item for item in doc["independent_units"] if item["unit_id"] == "u1")["provenance"]["record_kind"] = "synthetic"
        probe_contains("synthetic_unit_provenance", doc, ["nonmeasured_independent_unit_provenance"])

        doc = copy.deepcopy(base)
        next(o for o in doc["observations"] if o["domain"] == D5 and o["unit_id"] == "u1" and o["measurement_kind"] == "final_measurement")["direct_measurement"] = False
        probe_contains(
            "non_direct_d5_observation",
            doc,
            ["missing_or_nonmeasured_required_assessment", "nonmeasured_observation"],
        )

        doc = copy.deepcopy(base)
        next(q for q in doc["qc_records"] if q["component"] == "uv_challenge_qc" and q["assay_id"] == "assay-d5-uv-erythema")["component"] = "wrong_component"
        probe_contains("wrong_d5_qc_component", doc, ["missing_d5_qc_component"])

        doc = copy.deepcopy(base)
        doc["evidence_ledger"]["tissue_specific_function"]["subgate_details"]["uv_challenge"]["wavelength_resolved"] = False
        probe_contains("d5_uv_not_wavelength_resolved", doc, ["d5_uv_not_wavelength_resolved"])

        doc = copy.deepcopy(base)
        doc["evidence_ledger"]["tissue_specific_function"]["required_endpoint_ids"].remove(d5_endpoint(doc, "direct_barrier_recovery_challenge")["endpoint_id"])
        report = assess_pigmentation_evidence_input(doc)
        gate = report["evidence_gates"][D5]
        subgates = report["tissue_specific_function_subgates"]
        active = subgates["subgates"][subgates["active_subgate_id"]]
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertTrue(active["applicable_to_target_tissue"])
        self.assertEqual(active["evidence_status"], "insufficient")
        self.assertIn("missing_required_domain_role", active["blocking_codes"])
        self.assertIn("missing_required_domain_role", gate["blocking_codes"])
        self.assertTrue(all(
            item["evidence_status"] == "not_applicable_target_tissue"
            for key, item in subgates["subgates"].items() if key != subgates["active_subgate_id"]
        ))


    def test_d6_adversarial_probes_contain_expected_codes_human_and_animal(self):
        human = measured_document()
        animal = animal_skin_document()
        animal_iris = animal_iris_document()
        animal_hair = animal_hair_document()

        def probe(name, document, codes):
            with self.subTest(probe=name):
                self.assert_blocked_contains(document, D6, codes, name)

        doc = copy.deepcopy(human)
        d6_arm_row(doc, "arm-treated")["enrolled"] = 3
        probe("human_itt_mismatch", doc, ["human_itt_accounting_mismatch"])

        doc = copy.deepcopy(human)
        doc["observations"] = [
            o for o in doc["observations"]
            if not (o["domain"] == D6 and o["arm_id"] == "arm-vehicle" and o["measurement_kind"] == "final_measurement")
        ]
        probe("unequal_surveillance", doc, ["unequal_surveillance_schedule", "missing_or_nonmeasured_required_assessment"])

        doc = copy.deepcopy(human)
        obs = d6_obs(doc, "u1", "arm-treated")
        lesion_id = next(k for k, v in obs["surveillance_findings"].items() if v["present"] is True)
        obs["surveillance_findings"][lesion_id]["histopathologic_confirmation"] = "unknown"
        probe("unknown_histopathology", doc, ["histopathologic_confirmation_missing_or_unknown"])

        doc = copy.deepcopy(human)
        obs = d6_obs(doc, "u1", "arm-treated")
        lesion_id = next(k for k, v in obs["surveillance_findings"].items() if v["present"] is True)
        obs["surveillance_findings"][lesion_id]["present"] = False
        obs["surveillance_findings"][lesion_id]["change_status"] = "new_or_changed"
        obs["surveillance_findings"][lesion_id]["histopathologic_confirmation"] = "not_applicable"
        probe("human_suspicious_lesion_negative", doc, ["suspicious_lesion_treated_as_negative", "final_lesion_change_status_invalid"])

        doc = copy.deepcopy(animal)
        d6_arm_row(doc, "arm-treated")["enrolled"] = 3
        probe("animal_allocation_mismatch", doc, ["animal_itt_accounting_mismatch"])

        doc = copy.deepcopy(animal)
        row = d6_unit_row(doc, "u1", "arm-treated")
        row["surviving"] = False
        row["early_death"] = True
        probe("animal_disposition_mismatch", doc, ["animal_disposition_mismatch"])

        doc = copy.deepcopy(animal)
        d6_unit_row(doc, "u2", "arm-treated")["necropsied"] = False
        probe("early_death_necropsy_omission", doc, ["early_death_not_necropsied", "non_excluded_dosed_not_necropsied"])

        doc = copy.deepcopy(animal)
        doc["observations"] = [
            o for o in doc["observations"]
            if not (o["domain"] == D6 and o["unit_id"] == "u2" and o["measurement_kind"] == "final_measurement")
        ]
        probe("early_death_final_pathology_omission", doc, ["missing_or_nonmeasured_required_assessment"])

        doc = copy.deepcopy(animal)
        doc["evidence_ledger"]["oncogenic_outcomes"]["units"] = [
            row for row in doc["evidence_ledger"]["oncogenic_outcomes"]["units"]
            if not (row["unit_id"] == "u2" and row["arm_id"] == "arm-treated")
        ]
        probe("early_death_row_omitted", doc, ["missing_domain_unit_row", "animal_itt_accounting_mismatch"])

        doc = copy.deepcopy(animal_iris)
        doc["evidence_ledger"]["oncogenic_outcomes"]["surveillance_details"]["organ_grid"].remove("eye_uvea")
        probe("missing_ocular_pathology", doc, ["missing_target_specific_pathology", "incomplete_organ_grid"])

        doc = copy.deepcopy(animal_hair)
        doc["evidence_ledger"]["oncogenic_outcomes"]["surveillance_details"]["organ_grid"].remove("skin")
        probe("missing_hair_follicle_pathology", doc, ["missing_target_specific_pathology", "incomplete_organ_grid"])

        doc = copy.deepcopy(human)
        doc["evidence_ledger"]["oncogenic_outcomes"]["lesion_definitions"].pop(0)
        probe("missing_lesion_class", doc, ["missing_required_lesion_definition"])

        doc = copy.deepcopy(human)
        obs = d6_obs(doc, "u1", "arm-treated")
        lesion_id = next(k for k, v in obs["surveillance_findings"].items() if v["present"] is True)
        obs["surveillance_findings"][lesion_id]["blinded_central_review"] = None
        probe("human_missing_finding_blinding", doc, ["unblinded_histopathologic_review"])

        doc = copy.deepcopy(animal)
        doc["evidence_ledger"]["oncogenic_outcomes"]["surveillance_details"]["blinded_review"] = False
        probe("animal_missing_blinded_review", doc, ["unblinded_histopathology_review"])

        doc = copy.deepcopy(human)
        arm = next(a for a in doc["arms"] if a["arm_id"] == "arm-vehicle")
        arm["control_class"] = "active_comparator"
        arm["comparator_kind"] = "active_comparator"
        probe("human_missing_negative_control", doc, ["missing_matched_negative_comparator", "missing_matched_non_dosed_control"])

        doc = copy.deepcopy(animal)
        for uid in ("u3", "u4"):
            d6_unit_row(doc, uid, "arm-vehicle")["dosed"] = True
        d6_arm_row(doc, "arm-vehicle")["dosed"] = 2
        probe("animal_missing_non_dosed_control", doc, ["missing_matched_non_dosed_control"])

        doc = copy.deepcopy(human)
        next(e for e in doc["endpoints"] if e["domain"] == D6)["role"] = "p53_immunohistochemistry_only"
        probe("human_proxy_surveillance_role", doc, ["proxy_or_incompatible_endpoint_role", "missing_required_domain_role"])

    def test_d7_adversarial_probes_have_exact_reason_codes(self):
        base = measured_document()

        def probe(name, document, codes):
            with self.subTest(probe=name):
                self.assert_exact_blocked(document, D7, codes, name)

        doc = copy.deepcopy(base)
        arm = next(a for a in doc["arms"] if a["arm_id"] == "arm-vehicle")
        arm["control_class"] = "active_comparator"
        arm["comparator_kind"] = "active_comparator"
        probe(
            "no_withdrawal_control",
            doc,
            [
                "missing_matched_negative_comparator",
                "missing_matched_withdrawal_control",
                "missing_matched_withdrawal_control_for_stratum",
            ],
        )

        doc = copy.deepcopy(base)
        doc["intervention_metadata"]["withdrawal"]["maintenance_after_withdrawal"] = True
        probe("continued_exposure", doc, ["maintenance_after_withdrawal"])

        doc = copy.deepcopy(base)
        doc["intervention_metadata"]["withdrawal"]["last_administration_time"] = 55.0
        probe("withdrawal_start_not_last_administration", doc, ["withdrawal_start_not_last_administration"])

        doc = copy.deepcopy(base)
        doc["evidence_ledger"]["post_withdrawal_durability"]["washout_duration_time_units"] = 0
        probe(
            "zero_washout",
            doc,
            [
                "nonpositive_washout_duration",
                "washout_not_after_primary_followup",
                "washout_not_after_withdrawal_start",
            ],
        )

        doc = copy.deepcopy(base)
        doc["evidence_ledger"]["post_withdrawal_durability"]["washout_duration_time_units"] = -5
        probe(
            "negative_washout",
            doc,
            [
                "nonpositive_washout_duration",
                "washout_not_after_primary_followup",
                "washout_not_after_withdrawal_start",
            ],
        )

        doc = copy.deepcopy(base)
        doc["evidence_ledger"]["post_withdrawal_durability"]["schedule"]["required_assessments"] = [
            {"time": 112, "measurement_kind": "post_withdrawal_measurement"}
        ]
        doc["observations"] = [
            o for o in doc["observations"]
            if not (o["domain"] == D7 and o["measurement_kind"] == "post_withdrawal_measurement" and o["time"] == 84.0)
        ]
        probe("one_post_withdrawal_time", doc, ["fewer_than_two_post_withdrawal_times"])

        for name, role, family_code in (
            ("missing_d1_role", "direct_visible_color_skin", "missing_d1_visible_color_durability_role"),
            ("missing_d2_role", "direct_melanocyte_density_or_fraction", "missing_d2_melanocyte_melanin_durability_role"),
            ("missing_d3_role", "direct_labeled_clone_partition", "missing_d3_clonal_spatial_durability_role"),
            ("missing_d4_role", "direct_mutation_burden", "missing_d4_genomic_chromatin_durability_role"),
            ("missing_d5_role", "direct_tewl", "missing_d5_tissue_function_durability_role"),
        ):
            doc = copy.deepcopy(base)
            remove_d7_role(doc, role)
            probe(
                name,
                doc,
                [family_code, "missing_required_domain_role", "durability_primary_endpoint_missing"],
            )

        doc = copy.deepcopy(base)
        d7_endpoint_by_role(doc, "direct_tewl")["primary_endpoint_id"] = d7_endpoint_by_role(doc, "direct_barrier_recovery_challenge")["primary_endpoint_id"]
        probe("changed_endpoint_identity", doc, ["durability_primary_endpoint_mismatch", "durability_primary_endpoint_missing"])

        doc = copy.deepcopy(base)
        d7_obs(doc, "direct_tewl", "u1", 112.0)["assay_id"] = "assay-d5-barrier"
        probe("changed_assay", doc, ["d7_assay_or_method_mismatch"])

        doc = copy.deepcopy(base)
        row = d7_unit_row(doc, "u2", "arm-treated")
        row["withdrawn"] = True
        row["completer"] = False
        row["disposition"] = "withdrawn"
        arm_row = d7_arm_row(doc, "arm-treated")
        arm_row["completers"] = 1
        arm_row["withdrawn"] = 1
        doc["observations"] = [
            o for o in doc["observations"]
            if not (o["domain"] == D7 and o["unit_id"] == "u2" and o["arm_id"] == "arm-treated")
        ]
        probe(
            "fewer_than_two_common_completers",
            doc,
            ["fewer_than_two_post_withdrawal_completers", "fewer_than_two_common_completers_per_stratum"],
        )

        doc = copy.deepcopy(base)
        doc["observations"].remove(d7_obs(doc, "direct_tewl", "u1", 112.0))
        probe(
            "discordant_survivor_subsets",
            doc,
            ["discordant_endpoint_survivor_subsets", "missing_or_nonmeasured_required_assessment", "fewer_than_two_common_completers_per_stratum"],
        )

        doc = copy.deepcopy(base)
        d7_arm_row(doc, "arm-treated")["completers"] = 1
        probe("attrition_mismatch", doc, ["d7_attrition_accounting_mismatch"])

        doc = copy.deepcopy(base)
        row = d7_unit_row(doc, "u3", "arm-vehicle")
        row["completer"] = False
        row["excluded"] = True
        row["disposition"] = "completer"
        arm_row = d7_arm_row(doc, "arm-vehicle")
        arm_row["completers"] = 1
        arm_row["excluded"] = 1
        probe(
            "exclusion_disposition_mismatch",
            doc,
            [
                "d7_disposition_mismatch",
                "discordant_endpoint_survivor_subsets",
                "fewer_than_two_common_completers_per_stratum",
                "fewer_than_two_post_withdrawal_completers",
            ],
        )

        doc = copy.deepcopy(base)
        doc["evidence_ledger"]["post_withdrawal_durability"]["follow_up_duration_time_units"] = 113
        probe("final_durability_horizon_mismatch", doc, ["d7_final_horizon_follow_up_mismatch"])

        doc = copy.deepcopy(base)
        d7_obs(doc, "direct_tewl", "u1", 112.0)["provenance"]["record_kind"] = "synthetic"
        probe(
            "synthetic_post_withdrawal_point",
            doc,
            [
                "discordant_endpoint_survivor_subsets",
                "fewer_than_two_common_completers_per_stratum",
                "missing_or_nonmeasured_required_assessment",
                "nonmeasured_observation",
            ],
        )

        doc = copy.deepcopy(base)
        d7_obs(doc, "direct_tewl", "u1", 112.0)["provenance"]["record_kind"] = "derived"
        probe(
            "derived_post_withdrawal_point",
            doc,
            [
                "discordant_endpoint_survivor_subsets",
                "fewer_than_two_common_completers_per_stratum",
                "missing_or_nonmeasured_required_assessment",
                "nonmeasured_observation",
            ],
        )

        doc = copy.deepcopy(base)
        row = d7_unit_row(doc, "u1", "arm-treated")
        row["nonresponse"] = True
        row["rebound"] = True
        arm_row = d7_arm_row(doc, "arm-treated")
        arm_row["nonresponse"] = 1
        arm_row["rebound"] = 1
        probe("contradictory_nonresponse_rebound", doc, ["contradictory_nonresponse_and_rebound"])

        doc = copy.deepcopy(base)
        row = d7_unit_row(doc, "u1", "arm-treated")
        row["nonresponse"] = True
        row["loss_of_effect"] = True
        arm_row = d7_arm_row(doc, "arm-treated")
        arm_row["nonresponse"] = 1
        arm_row["loss_of_effect"] = 1
        probe("contradictory_nonresponse_loss", doc, ["contradictory_nonresponse_and_loss_of_effect"])

        doc = copy.deepcopy(base)
        partition = d7_obs(doc, "direct_labeled_clone_partition", "u1", 112.0)["clone_partition"]
        partition["clone_counts"].pop("CLONE-2")
        partition["resolved_other_cells"] += 10
        probe("unresolved_clone_set", doc, ["clone_partition_clone_set_mismatch"])

        doc = copy.deepcopy(base)
        d7_obs(doc, "direct_labeled_clone_partition", "u1", 112.0)["clone_partition"]["resolved_other_cells"] += 1
        probe("clone_arithmetic_mismatch", doc, ["clone_partition_arithmetic_mismatch"])

        doc = copy.deepcopy(base)
        d7_obs(doc, "direct_labeled_clone_partition", "u1", 112.0)["clone_partition"]["lod_bound"] = 0
        probe("invalid_clone_lod", doc, ["invalid_clone_lod_bound"])

        doc = copy.deepcopy(base)
        d7_obs(doc, "direct_labeled_clone_partition", "u1", 112.0)["clone_partition"]["lod_unit"] = "mg"
        probe("clone_lod_unit_mismatch", doc, ["d7_clone_lod_unit_mismatch"])

        doc = copy.deepcopy(base)
        d7_obs(doc, "direct_spatial_coverage", "u1", 112.0, region_id="region-2")["region_id"] = "region-3"
        probe("region_mismatch", doc, ["d7_region_mismatch"])

        doc = copy.deepcopy(base)
        doc["evidence_ledger"]["post_withdrawal_durability"]["outcome_definitions"]["prespecified"] = False
        probe("outcome_definitions_not_prespecified", doc, ["outcome_definitions_not_prespecified"])


    def test_nested_null_identifier_fuzz_native_and_cli_fail_closed(self):
        mutations = (
            ("observation.endpoint_id.none", lambda d: d["observations"][0].__setitem__("endpoint_id", None), "endpoint_id must be a nonempty string"),
            ("observation.endpoint_id.list", lambda d: d["observations"][0].__setitem__("endpoint_id", []), "endpoint_id must be a nonempty string"),
            ("observation.assay_id.list", lambda d: d["observations"][0].__setitem__("assay_id", []), "assay_id must be a nonempty string"),
            ("observation.domain.list", lambda d: d["observations"][0].__setitem__("domain", []), "domain must be a nonempty string"),
            ("observation.arm_id.none", lambda d: d["observations"][0].__setitem__("arm_id", None), "arm_id must be a nonempty string"),
            ("observation.unit_id.list", lambda d: d["observations"][0].__setitem__("unit_id", []), "unit_id must be a nonempty string"),
            ("d7_endpoint.primary_endpoint_id.none", lambda d: next(e for e in d["endpoints"] if e["domain"] == D7).__setitem__("primary_endpoint_id", None), "primary_endpoint_id must be a nonempty string"),
            ("d6_unit.unit_id.list", lambda d: d["evidence_ledger"]["oncogenic_outcomes"]["units"][0].__setitem__("unit_id", []), "unit_id must be a nonempty string"),
            ("d6_arm.enrolled.string", lambda d: d["evidence_ledger"]["oncogenic_outcomes"]["arm_accounting"][0].__setitem__("enrolled", "two"), "enrolled must be an integer"),
            ("withdrawal.maintenance.string", lambda d: d["intervention_metadata"]["withdrawal"].__setitem__("maintenance_after_withdrawal", "no"), "maintenance_after_withdrawal must be a boolean"),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, (label, mutate, message) in enumerate(mutations):
                document = measured_document()
                mutate(document)
                with self.subTest(fuzz=label):
                    with self.assertRaisesRegex(ValueError, message):
                        assess_pigmentation_evidence_input(document)
                    dataset = root / f"fuzz-{index}.json"
                    target = root / f"fuzz-output-{index}" / "report.json"
                    dataset.write_bytes(encoded(document))
                    with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                        main(["assess-pigmentation-evidence", "--dataset", str(dataset), "--out", str(target)])
                    self.assertEqual(caught.exception.code, 2)
                    self.assertEqual(stdout.getvalue(), "")
                    self.assertNotIn("Traceback", stderr.getvalue())
                    self.assertIn(message, stderr.getvalue())
                    self.assertFalse(target.exists())
            report = assess_pigmentation_evidence_input(measured_document())
            report["observations"][0]["endpoint_id"] = []
            with self.assertRaisesRegex(ValueError, "endpoint_id must be a nonempty string"):
                empirical._validate_emitted_report(report)

    def test_strict_finite_json_depth_size_and_resource_caps(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for raw, pattern in (
                (b'{"schema_id":1,"schema_id":2}', "duplicate JSON object key"),
                (b'{"x":NaN}', "non-finite JSON number"),
                (b'{"x":Infinity}', "non-finite JSON number"),
                (b'{"x":1e9999}', "non-finite JSON number"),
                (b"\xff{}", "must be UTF-8 JSON"),
                (b"[" * 10000 + b"]" * 10000, "nesting is too deep|nesting exceeds"),
            ):
                path.write_bytes(raw)
                with self.subTest(raw=raw[:30]), self.assertRaisesRegex(ValueError, pattern):
                    load_pigmentation_evidence_input(path)
            path.write_bytes(b" " * 100)
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 10), self.assertRaisesRegex(ValueError, "exceeds 10 bytes"):
                load_pigmentation_evidence_input(path)
        document = measured_document()
        document["observations"][0]["time"] = 10 ** 400
        with self.assertRaisesRegex(ValueError, "finite"):
            assess_pigmentation_evidence_input(document)
        for constant, limit, pattern in (
            ("MAX_SITES", 0, "sites exceeds 0 entries"),
            ("MAX_COMPARTMENTS", 0, "compartments exceeds 0 entries"),
            ("MAX_UNITS", 0, "independent_units exceeds 0 entries"),
            ("MAX_ARMS", 0, "arms exceeds 0 entries"),
            ("MAX_ENDPOINTS", 0, "endpoints exceeds 0 entries"),
            ("MAX_ASSAYS", 0, "assays exceeds 0 entries"),
            ("MAX_CLONES", 0, "clones exceeds 0 entries"),
            ("MAX_QC_RECORDS", 0, "qc_records exceeds 0 entries"),
            ("MAX_OBSERVATIONS", 0, "observations exceeds 0 entries"),
            ("MAX_OBSERVATIONS_PER_UNIT", 1, "exceed 1"),
            ("MAX_LEDGER_ROWS", 0, "units exceeds 0 entries"),
            ("MAX_LESION_DEFINITIONS", 0, "lesion_definitions exceeds 0 entries"),
            ("MAX_UV_WAVELENGTHS", 0, "wavelengths_nm exceeds 0 entries"),
            ("MAX_SCHEDULE_ASSESSMENTS", 0, "required_assessments exceeds 0 entries"),
        ):
            with self.subTest(constant=constant), mock.patch.object(empirical, constant, limit), self.assertRaisesRegex(ValueError, pattern):
                assess_pigmentation_evidence_input(measured_document())
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS", 1), self.assertRaisesRegex(ValueError, "pre-materialization budget"):
            assess_pigmentation_evidence_input(measured_document())
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 1), self.assertRaisesRegex(ValueError, "blocking reasons"):
            assess_pigmentation_evidence_input(synthetic_document())
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 20), self.assertRaisesRegex(ValueError, "serialized bytes"):
            encode_pigmentation_evidence({"payload": "x" * 100})

    def test_cli_help_malformed_stdout_file_replay_no_clobber_and_race(self):
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
            main(["assess-pigmentation-evidence", "--help"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn("assess-pigmentation-evidence", stdout.getvalue())
        self.assertIn("--dataset", stdout.getvalue())
        self.assertIn("pigmentation-evidence-input/1", stdout.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.json"
            dataset.write_bytes(encoded(measured_document()))
            outputs = []
            for name in ("first.json", "second.json"):
                target = root / name
                with redirect_stdout(io.StringIO()) as stdout:
                    result = main(["assess-pigmentation-evidence", "--dataset", str(dataset), "--out", str(target)])
                self.assertEqual(result, 0)
                self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(
                hashlib.sha256(outputs[0]).hexdigest(),
                "fae16c89013c4b8b0218624e2fc62b443c38953ff6bd3e6a4f3b69af624b2621",
            )
            original = (root / "first.json").read_bytes()
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-pigmentation-evidence", "--dataset", str(dataset), "--out", str(root / "first.json")])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("pigmentation empirical reports are append-only", stderr.getvalue())
            self.assertNotIn("dataset artifact", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertEqual((root / "first.json").read_bytes(), original)
            racing = root / "racing.json"
            self.assertFalse(racing.exists())
            real_write = cli_module._write_exclusive

            def competing_write(path, block):
                path.write_bytes(b"winner-bytes")
                return real_write(path, block)

            with mock.patch.object(cli_module, "_write_exclusive", side_effect=competing_write), redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-pigmentation-evidence", "--dataset", str(dataset), "--out", str(racing)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertIn("pigmentation empirical reports are append-only", stderr.getvalue())
            self.assertNotIn("dataset artifact", stderr.getvalue())
            self.assertEqual(racing.read_bytes(), b"winner-bytes")
            self.assertEqual(list(root.glob(".racing.json.*.tmp")), [])
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "missing-target.json")
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-pigmentation-evidence", "--dataset", str(dataset), "--out", str(dangling)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertIn("pigmentation empirical reports are append-only", stderr.getvalue())
            self.assertTrue(dangling.is_symlink())
            self.assertEqual(dangling.readlink(), root / "missing-target.json")
            self.assertFalse(dangling.exists())
            malformed = root / "malformed.json"
            malformed.write_bytes(b'{"x":NaN}')
            absent = root / "absent" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-pigmentation-evidence", "--dataset", str(malformed), "--out", str(absent)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertIn("non-finite JSON number", stderr.getvalue())
            self.assertFalse(absent.exists())
            huge = measured_document()
            huge["observations"][0]["time"] = 10 ** 400
            huge_dataset = root / "huge.json"
            huge_dataset.write_bytes(encoded(huge))
            huge_output = root / "huge-output" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-pigmentation-evidence", "--dataset", str(huge_dataset), "--out", str(huge_output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertFalse(huge_output.exists())


    def test_d7_valid_nonresponse_rebound_loss_outcomes_are_visible_and_do_not_block(self):
        for flag in ("nonresponse", "rebound", "loss_of_effect"):
            with self.subTest(flag=flag):
                document = measured_document()
                row = d7_unit_row(document, "u1", "arm-treated")
                row[flag] = True
                d7_arm_row(document, "arm-treated")[flag] = 1
                report = assess_pigmentation_evidence_input(document)
                self.assert_all_seven_pass(report, f"d7-{flag}")
                summary = report["domain_summaries"][D7]
                arm_counts = {item["arm_id"]: item for item in summary["visible_outcome_summary"]["arm_counts"]}
                self.assertEqual(arm_counts["arm-treated"][flag], 1)
                self.assertEqual(arm_counts["arm-vehicle"][flag], 0)
                self.assertTrue(any(
                    item["arm_id"] == "arm-treated" and item["unit_id"] == "u1" and item[flag] is True
                    for item in summary["visible_outcome_summary"]["unit_outcomes"]
                ))
                self.assertEqual(summary["visible_outcome_summary"]["valid_outcomes_are_visible_not_blocking"], True)
                self.assertTrue(summary["outcome_definitions"]["prespecified"])
                self.assertTrue(all(value is False for value in report["readiness"].values()))

    def test_d7_nonclonal_d3_and_uv_only_d4_requirements_and_horizons(self):
        nonclonal = variant_document(
            "skin", "human", meta_flags(), clonal_applicability=False, scope_suffix="nonclonal-d7"
        )
        report = assess_pigmentation_evidence_input(nonclonal)
        self.assert_all_seven_pass(report, "nonclonal")
        d7_required = set(report["domain_summaries"][D7]["required_role_ids"])
        for role in (
            "direct_melanocyte_compartment_distribution",
            "direct_pigment_compartment_distribution",
            "direct_spatial_coverage",
        ):
            self.assertIn(role, d7_required)
        for role in (
            "direct_dna_damage",
            "direct_mutation_burden",
            "direct_copy_number_or_karyotype",
            "direct_chromatin_accessibility",
            "direct_heterochromatin_integrity",
        ):
            self.assertIn(role, d7_required)
        missing_d3 = copy.deepcopy(nonclonal)
        remove_d7_role(missing_d3, "direct_melanocyte_compartment_distribution")
        self.assert_blocked_contains(
            missing_d3, D7,
            ["missing_d3_clonal_spatial_durability_role", "missing_required_domain_role", "durability_primary_endpoint_missing"],
            "nonclonal-missing-d3-role",
        )
        d3_horizon = variant_document(
            "skin", "human", meta_flags(), clonal_applicability=False, scope_suffix="nonclonal-d3-112"
        )
        set_primary_horizon(d3_horizon, D3, 112)
        report = assess_pigmentation_evidence_input(d3_horizon)
        gate = self.assert_blocked_contains(
            d3_horizon, D7, ["post_withdrawal_before_washout", "post_withdrawal_reuses_primary_final_time"], "nonclonal-d3-horizon"
        )
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertEqual(report["domain_summaries"][D7]["primary_persistence_horizon_time_units"], 112)
        self.assertEqual(report["domain_summaries"][D7]["washout_completion_time_units"], 140)
        set_primary_horizon(d3_horizon, D3, 112, shift_d7=True)
        report = assess_pigmentation_evidence_input(d3_horizon)
        self.assert_all_seven_pass(report, "nonclonal-d3-horizon-shifted")
        self.assertEqual(report["domain_summaries"][D7]["primary_persistence_horizon_time_units"], 112)
        self.assertEqual(report["domain_summaries"][D7]["washout_completion_time_units"], 140)
        self.assertEqual(report["domain_summaries"][D7]["scheduled_post_withdrawal_times"], [140.0, 168.0])

        uv = variant_document(
            "skin", "human", meta_flags(uv_exposure=True), clonal_applicability=False, scope_suffix="uv-only-d7"
        )
        report = assess_pigmentation_evidence_input(uv)
        self.assert_all_seven_pass(report, "uv-only")
        self.assertIn("direct_uv_photoproduct_or_mutation", report["domain_summaries"][D7]["required_role_ids"])
        missing_uv = copy.deepcopy(uv)
        remove_d7_role(missing_uv, "direct_uv_photoproduct_or_mutation")
        self.assert_blocked_contains(
            missing_uv, D7,
            ["missing_d4_genomic_chromatin_durability_role", "missing_required_domain_role", "durability_primary_endpoint_missing"],
            "uv-only-missing-d4-uv-role",
        )
        uv_horizon = variant_document(
            "skin", "human", meta_flags(uv_exposure=True), clonal_applicability=False, scope_suffix="uv-only-d4-112"
        )
        set_primary_horizon(uv_horizon, D4, 112)
        report = assess_pigmentation_evidence_input(uv_horizon)
        gate = self.assert_blocked_contains(
            uv_horizon, D7, ["post_withdrawal_before_washout", "post_withdrawal_reuses_primary_final_time"], "uv-only-d4-horizon"
        )
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertEqual(report["domain_summaries"][D7]["primary_persistence_horizon_time_units"], 112)
        self.assertEqual(report["domain_summaries"][D7]["washout_completion_time_units"], 140)
        set_primary_horizon(uv_horizon, D4, 112, shift_d7=True)
        report = assess_pigmentation_evidence_input(uv_horizon)
        self.assert_all_seven_pass(report, "uv-only-d4-horizon-shifted")
        self.assertEqual(report["domain_summaries"][D7]["primary_persistence_horizon_time_units"], 112)
        self.assertEqual(report["domain_summaries"][D7]["washout_completion_time_units"], 140)

    def test_d7_per_endpoint_mapping_measurement_stitching_and_primary_final_selection(self):
        base = measured_document()

        def add_extra_d5_tewl_endpoint(document, *, copy_primary_observations, add_to_required):
            document["endpoints"].append({
                "endpoint_id": "ep-d5-tewl-extra",
                "domain": D5,
                "role": "direct_tewl",
                "site_id": "site-skin",
                "compartment_id": "comp-skin",
                "description": "TEST-ONLY extra same-role primary endpoint",
            })
            if copy_primary_observations:
                originals = [
                    item for item in document["observations"]
                    if item["domain"] == D5 and item["endpoint_id"] == "ep-d5-tewl"
                ]
                for item in originals:
                    copy_item = copy.deepcopy(item)
                    copy_item["observation_id"] = "obs-extra-" + item["observation_id"]
                    copy_item["endpoint_id"] = "ep-d5-tewl-extra"
                    document["observations"].append(copy_item)
            if add_to_required:
                document["evidence_ledger"]["tissue_specific_function"]["required_endpoint_ids"].append("ep-d5-tewl-extra")

        def add_extra_d7_tewl_endpoint(document, *, add_to_required):
            document["endpoints"].append({
                "endpoint_id": "ep-d7-tewl-extra",
                "domain": D7,
                "role": "direct_tewl",
                "site_id": "site-skin",
                "compartment_id": None,
                "primary_endpoint_id": "ep-d5-tewl-extra",
                "description": "TEST-ONLY extra mapped D7 endpoint",
            })
            if add_to_required:
                document["evidence_ledger"]["post_withdrawal_durability"]["required_endpoint_ids"].append("ep-d7-tewl-extra")

        # Two same-role mapped endpoints where the extra D7 endpoint has zero observations.
        document = copy.deepcopy(base)
        add_extra_d5_tewl_endpoint(document, copy_primary_observations=True, add_to_required=True)
        add_extra_d7_tewl_endpoint(document, add_to_required=True)
        self.assert_blocked_contains(
            document, D7,
            [
                "missing_mapped_durability_endpoint_observations",
                "missing_or_nonmeasured_required_assessment",
                "fewer_than_two_common_completers_per_stratum",
                "discordant_endpoint_survivor_subsets",
            ],
            "zero-observation-same-role-endpoint",
        )

        # Complementary survivor subsets across two required D7 endpoints in the treated stratum.
        document = copy.deepcopy(base)
        tewl_endpoint = d7_endpoint_by_role(document, "direct_tewl")["endpoint_id"]
        barrier_endpoint = d7_endpoint_by_role(document, "direct_barrier_recovery_challenge")["endpoint_id"]
        document["observations"] = [
            item for item in document["observations"]
            if not (
                item["domain"] == D7 and item["arm_id"] == "arm-treated" and item["time"] == 112.0
                and (
                    (item["endpoint_id"] == tewl_endpoint and item["unit_id"] == "u2")
                    or (item["endpoint_id"] == barrier_endpoint and item["unit_id"] == "u1")
                )
            )
        ]
        self.assert_blocked_contains(
            document, D7,
            [
                "discordant_endpoint_survivor_subsets",
                "fewer_than_two_common_completers_per_stratum",
                "missing_or_nonmeasured_required_assessment",
            ],
            "complementary-survivor-subsets",
        )

        # Extra lower-sorting non-required same-role final with different assay/unit must not substitute.
        document = copy.deepcopy(base)
        add_extra_d5_tewl_endpoint(document, copy_primary_observations=False, add_to_required=False)
        document["assays"].append({
            "assay_id": "assay-d5-extra",
            "domain": D5,
            "kind": "direct_tissue_specific_function_assay",
            "provenance": provenance(),
            "direct_empirical": True,
            "direct_measurement": True,
            "description": "TEST-ONLY extra lower-sorting same-role assay",
        })
        document["observations"].append({
            "observation_id": "obs-000-extra-d5-tewl-u1-final",
            "domain": D5,
            "endpoint_id": "ep-d5-tewl-extra",
            "assay_id": "assay-d5-extra",
            "unit_id": "u1",
            "arm_id": "arm-treated",
            "site_id": "site-skin",
            "compartment_id": "comp-skin",
            "phase": "final",
            "measurement_kind": "final_measurement",
            "time": 56.0,
            "status": "measured",
            "provenance": provenance(),
            "direct_empirical": True,
            "direct_measurement": True,
            "native_unit": "other_unit",
            "specimen_context": "in_vivo_target_site",
            "native_value": 99.0,
        })
        report = assess_pigmentation_evidence_input(document)
        self.assert_all_seven_pass(report, "extra-lower-sorting-final-present")
        document = copy.deepcopy(document)
        target = d7_obs(document, "direct_tewl", "u1", 112.0)
        target["assay_id"] = "assay-d5-extra"
        target["native_unit"] = "other_unit"
        self.assert_blocked_contains(
            document, D7,
            ["d7_assay_or_method_mismatch", "native_unit_mismatch"],
            "d7-matches-extra-not-mapped-primary",
        )

        # Conflicting direct primary finals for the mapped primary endpoint fail explicitly.
        document = copy.deepcopy(base)
        original = next(
            item for item in document["observations"]
            if item["domain"] == D5 and item["endpoint_id"] == "ep-d5-tewl"
            and item["arm_id"] == "arm-treated" and item["unit_id"] == "u1"
            and item["measurement_kind"] == "final_measurement"
        )
        conflicting = copy.deepcopy(original)
        conflicting["observation_id"] = "obs-z-conflicting-d5-tewl-u1-final"
        conflicting["native_value"] = 999.0
        document["observations"].append(conflicting)
        gate = self.assert_blocked_contains(
            document, D7, ["d7_conflicting_primary_final"], "conflicting-mapped-primary-final"
        )
        self.assertFalse(gate["gate_passed_for_research_evidence"])


    def test_d1_visible_color_specimen_context_and_compartment_constraints(self):
        base = measured_document()

        def d1_observations(doc):
            return [item for item in doc["observations"] if item["domain"] == D1]
        for specimen_context in ("cultured_cells", "ex_vivo", "organoid"):
            with self.subTest(context=specimen_context):
                document = copy.deepcopy(base)
                for observation in d1_observations(document):
                    observation["specimen_context"] = specimen_context
                self.assert_blocked_contains(
                    document, D1, ["ineligible_visible_color_specimen_context"], f"d1-{specimen_context}"
                )
        document = copy.deepcopy(base)
        for observation in d1_observations(document):
            observation["specimen_context"] = None
        self.assert_blocked_contains(document, D1, ["missing_visible_color_specimen_context"], "d1-missing-context")
        document = copy.deepcopy(base)
        for observation in d1_observations(document):
            observation["compartment_id"] = None
        next(e for e in document["endpoints"] if e["endpoint_id"] == "ep-color")["compartment_id"] = None
        self.assert_blocked_contains(document, D1, ["missing_visible_color_compartment"], "d1-missing-compartment")

        hair = human_hair_document()
        document = copy.deepcopy(hair)
        for observation in d1_observations(document):
            observation["specimen_context"] = "retained_old_hair"
        self.assert_blocked_contains(document, D1, ["ineligible_visible_color_specimen_context"], "d1-retained-old-hair")
        document = copy.deepcopy(hair)
        next(e for e in document["endpoints"] if e["endpoint_id"] == "ep-color")["compartment_id"] = "comp-bulb"
        for observation in d1_observations(document):
            observation["compartment_id"] = "comp-bulb"
        self.assert_blocked_contains(document, D1, ["ineligible_visible_color_compartment"], "d1-hair-bulb")
        hair_positive = assess_pigmentation_evidence_input(hair)
        self.assertTrue(hair_positive["evidence_gates"][D1]["gate_passed_for_research_evidence"])
        self.assertTrue(hair_positive["evidence_gates"][D2]["gate_passed_for_research_evidence"])

        iris = human_iris_document()
        document = copy.deepcopy(iris)
        next(e for e in document["endpoints"] if e["endpoint_id"] == "ep-color")["compartment_id"] = "comp-post"
        for observation in d1_observations(document):
            observation["compartment_id"] = "comp-post"
        self.assert_blocked_contains(document, D1, ["ineligible_visible_color_compartment"], "d1-iris-posterior")
        report = assess_pigmentation_evidence_input(document)
        self.assertTrue(report["evidence_gates"][D2]["gate_passed_for_research_evidence"])
        self.assertEqual(len(report["domain_summaries"][D2]["required_compartments"]), 2)
        self.assertEqual(
            {item["compartment_kind"] for item in report["domain_summaries"][D2]["required_compartments"]},
            {"anterior_iris_stroma", "posterior_iris_pigment_epithelium"},
        )
        iris_positive = assess_pigmentation_evidence_input(iris)
        self.assertTrue(iris_positive["evidence_gates"][D1]["gate_passed_for_research_evidence"])
        self.assertTrue(iris_positive["evidence_gates"][D2]["gate_passed_for_research_evidence"])

    def test_d2_density_fraction_and_percent_bounds(self):
        base = measured_document()
        endpoint = next(
            item for item in base["endpoints"]
            if item["domain"] == D2 and item["role"] == "direct_melanocyte_density_or_fraction"
        )
        def density_observations(doc):
            return [
                item for item in doc["observations"]
                if item["domain"] == D2 and item["endpoint_id"] == endpoint["endpoint_id"]
            ]
        document = copy.deepcopy(base)
        observations = density_observations(document)
        for observation in observations:
            observation["native_unit"] = "fraction"
            observation["native_value"] = 0.5
        observations[0]["native_value"] = 5.0
        self.assert_blocked_contains(document, D2, ["d2_density_fraction_out_of_range"], "d2-density-fraction-5")

        document = copy.deepcopy(base)
        observations = density_observations(document)
        for observation in observations:
            observation["native_unit"] = "percent"
            observation["native_value"] = 50.0
        observations[0]["native_value"] = 105.0
        self.assert_blocked_contains(document, D2, ["d2_density_percent_out_of_range"], "d2-density-percent-105")

        document = copy.deepcopy(base)
        observations = density_observations(document)
        for observation in observations:
            observation["native_unit"] = "fraction"
            observation["native_value"] = 0.5
        self.assertTrue(assess_pigmentation_evidence_input(document)["evidence_gates"][D2]["gate_passed_for_research_evidence"])

        document = copy.deepcopy(base)
        observations = density_observations(document)
        for observation in observations:
            observation["native_unit"] = "percent"
            observation["native_value"] = 50.0
        self.assertTrue(assess_pigmentation_evidence_input(document)["evidence_gates"][D2]["gate_passed_for_research_evidence"])

        document = copy.deepcopy(base)
        observations = density_observations(document)
        for observation in observations:
            observation["native_unit"] = "cells/mm2"
            observation["native_value"] = 1200.0
        observations[0]["native_value"] = -5.0
        self.assert_blocked_contains(document, D2, ["d2_value_negative_or_missing"], "d2-density-negative")

    def test_d4_required_batch_coverage_partial_overlap_and_duplicate_masking(self):
        base = measured_document()

        def set_d4_batches(document, assignment):
            for observation in document["observations"]:
                if observation["domain"] == D4 and observation["batch_id"] is not None:
                    observation["batch_id"] = assignment(observation)

        def d4_obs_for_role(document, role, time=56.0, arm_id=None, unit_id=None):
            endpoint_ids = {
                item["endpoint_id"] for item in document["endpoints"]
                if item["domain"] == D4 and item["role"] == role
            }
            return [
                item for item in document["observations"]
                if item["domain"] == D4 and item["endpoint_id"] in endpoint_ids
                and item["time"] == time
                and (arm_id is None or item["arm_id"] == arm_id)
                and (unit_id is None or item["unit_id"] == unit_id)
            ]

        document = copy.deepcopy(base)
        set_d4_batches(document, lambda item: "treated-batch" if item["arm_id"] == "arm-treated" else "comparator-batch")
        gate = self.assert_blocked_contains(document, D4, ["perfect_batch_confounding"], "d4-confounded")
        self.assertFalse(gate["gate_passed_for_research_evidence"])

        document = copy.deepcopy(base)
        set_d4_batches(document, lambda item: "treated-batch" if item["arm_id"] == "arm-treated" else "comparator-batch")
        original = d4_obs_for_role(document, "direct_dna_damage", arm_id="arm-treated", unit_id="u1")[0]
        extra = copy.deepcopy(original)
        extra["observation_id"] = "obs-extra-mask-d4"
        extra["time"] = 10.0
        extra["batch_id"] = "comparator-batch"
        document["observations"].append(extra)
        gate = self.assert_blocked_contains(document, D4, ["perfect_batch_confounding"], "d4-extra-observation-masking")
        self.assertIn("perfect_batch_confounding", gate["blocking_codes"])

        document = copy.deepcopy(base)
        set_d4_batches(document, lambda item: "treated-batch" if item["arm_id"] == "arm-treated" else "comparator-batch")
        original = d4_obs_for_role(document, "direct_dna_damage", arm_id="arm-treated", unit_id="u1")[0]
        duplicate = copy.deepcopy(original)
        duplicate["observation_id"] = "obs-duplicate-mask-d4"
        duplicate["batch_id"] = "comparator-batch"
        document["observations"].append(duplicate)
        gate = self.assert_blocked_contains(document, D4, ["unbalanced_batch_coverage"], "d4-duplicate-observation-masking")
        self.assertIn("unbalanced_batch_coverage", gate["blocking_codes"])

        document = copy.deepcopy(base)
        split_assignment = {
            "u1": "batch-1", "u2": "batch-2", "u3": "batch-2", "u4": "batch-2",
        }
        set_d4_batches(document, lambda item: split_assignment[item["unit_id"]])
        gate = self.assert_blocked_contains(document, D4, ["unbalanced_batch_coverage"], "d4-partial-overlap")
        self.assertIn("unbalanced_batch_coverage", gate["blocking_codes"])

        document = copy.deepcopy(base)
        balanced_assignment = {"u1": "batch-1", "u2": "batch-2", "u3": "batch-1", "u4": "batch-2"}
        set_d4_batches(document, lambda item: balanced_assignment[item["unit_id"]])
        report = assess_pigmentation_evidence_input(document)
        self.assertTrue(report["evidence_gates"][D4]["gate_passed_for_research_evidence"])
        self.assertTrue(report["evidence_gates"][D7]["gate_passed_for_research_evidence"])

    def test_d4_required_batch_distinct_cell_contradiction_and_balance_controls(self):
        base = measured_document()

        def assign_batches(document, assignment):
            for observation in document["observations"]:
                if observation["domain"] == D4 and observation["batch_id"] is not None:
                    observation["batch_id"] = assignment(observation)

        balanced_assignment = {"u1": "batch-1", "u2": "batch-2", "u3": "batch-1", "u4": "batch-2"}
        document = copy.deepcopy(base)
        assign_batches(document, lambda item: balanced_assignment[item["unit_id"]])
        report = assess_pigmentation_evidence_input(document)
        self.assertTrue(report["evidence_gates"][D4]["gate_passed_for_research_evidence"], "d4-balanced-distinct-cells")
        self.assertEqual(report["evidence_gates"][D4]["blocking_codes"], [])
        self.assertTrue(report["evidence_gates"][D7]["gate_passed_for_research_evidence"])

        duplicate = copy.deepcopy(next(
            observation for observation in document["observations"]
            if observation["domain"] == D4 and observation["arm_id"] == "arm-treated"
            and observation["unit_id"] == "u1" and observation["measurement_kind"] == "final_measurement"
        ))
        duplicate["observation_id"] = "obs-d4-same-cell-same-batch-duplicate"
        document["observations"].append(duplicate)
        report = assess_pigmentation_evidence_input(document)
        self.assertTrue(report["evidence_gates"][D4]["gate_passed_for_research_evidence"], "d4-same-batch-duplicate-dedup")
        self.assertEqual(report["evidence_gates"][D4]["blocking_codes"], [])
        self.assertTrue(report["evidence_gates"][D7]["gate_passed_for_research_evidence"])

        document = copy.deepcopy(base)
        assign_batches(
            document,
            lambda item: "treated-batch" if item["arm_id"] == "arm-treated" else "comparator-batch",
        )
        opposite_batch_duplicates = []
        for observation in document["observations"]:
            if observation["domain"] != D4 or observation["batch_id"] is None:
                continue
            duplicate = copy.deepcopy(observation)
            duplicate["observation_id"] = f"{observation['observation_id']}-opposite-batch-duplicate"
            duplicate["batch_id"] = (
                "comparator-batch" if observation["batch_id"] == "treated-batch" else "treated-batch"
            )
            opposite_batch_duplicates.append(duplicate)
        document["observations"].extend(opposite_batch_duplicates)
        self.assert_exact_blocked(
            document,
            D4,
            ["contradictory_required_batch_records"],
            "d4-symmetric-opposite-batch-duplicates",
        )

    def test_d4_required_compartment_coverage_must_match_per_matched_stratum(self):
        document = measured_document()
        for endpoint in document["endpoints"]:
            if endpoint["domain"] == D4:
                endpoint["compartment_id"] = None
        document["compartments"].append({
            "compartment_id": "comp-basal",
            "site_id": "site-skin",
            "compartment_kind": "epidermal_basal_layer",
            "description": "TEST-ONLY basal layer compartment",
        })
        for observation in document["observations"]:
            if observation["domain"] != D4:
                continue
            if observation["arm_id"] == "arm-treated":
                observation["compartment_id"] = "comp-skin"
                observation["batch_id"] = "treated-batch"
            else:
                observation["compartment_id"] = "comp-basal"
                observation["batch_id"] = "comparator-batch"
        self.assert_exact_blocked(
            document,
            D4,
            ["unbalanced_required_compartment_coverage"],
            "d4-comp-skin-vs-comp-basal-disjoint-batches",
        )
        balanced = copy.deepcopy(document)
        for observation in balanced["observations"]:
            if observation["domain"] == D4:
                observation["compartment_id"] = "comp-skin"
                observation["batch_id"] = "batch-1"
        self.assertTrue(
            assess_pigmentation_evidence_input(balanced)["evidence_gates"][D4]["gate_passed_for_research_evidence"]
        )

    def test_d7_post_withdrawal_observation_value_unit_bounds(self):
        cases = (
            ("lineage_fraction", "direct_lineage_identity_retention", 2.0, None, "d7_d2_fraction_out_of_range"),
            ("spatial_fraction", "direct_spatial_coverage", 2.0, None, "d7_d3_fraction_out_of_range"),
            ("eumelanin_negative", "direct_eumelanin_content", -5.0, None, "d7_d2_value_negative_or_missing"),
        )
        for label, role, value, unit, expected_code in cases:
            with self.subTest(probe=label):
                document = measured_document()
                observation = d7_obs(document, role, "u1", 112.0)
                observation["native_value"] = value
                if unit is not None:
                    observation["native_unit"] = unit
                self.assert_exact_blocked(document, D7, [expected_code], f"d7-bound-{label}")

        document = measured_document()
        primary_endpoint = next(
            endpoint for endpoint in document["endpoints"]
            if endpoint["domain"] == D2 and endpoint["role"] == "direct_melanocyte_density_or_fraction"
        )
        d7_endpoint = d7_endpoint_by_role(document, "direct_melanocyte_density_or_fraction")
        for observation in document["observations"]:
            if observation["endpoint_id"] == primary_endpoint["endpoint_id"]:
                observation["native_unit"] = "percent"
                observation["native_value"] = 90.0
            elif observation["domain"] == D7 and observation["endpoint_id"] == d7_endpoint["endpoint_id"]:
                observation["native_unit"] = "percent"
                observation["native_value"] = 150.0 if observation["time"] == 112.0 else 90.0
        self.assert_exact_blocked(
            document, D7, ["d7_d2_density_percent_out_of_range"], "d7-bound-density-percent-150"
        )

    def test_d4_d7_off_target_callable_fraction_and_lod_for_all_roles(self):
        off_target_roles = (
            "direct_off_target_sequence_outcome",
            "direct_locus_specific_chromatin_off_target",
            "direct_repeat_heterochromatin_off_target",
        )
        base = variant_document("skin", "animal", animal_meta(), clonal_applicability=True, scope_suffix="off-target-wave2")
        report = assess_pigmentation_evidence_input(base)
        self.assert_all_seven_pass(report, "off-target-positive")
        self.assertEqual(
            {item["role"] for item in report["domain_summaries"][D4]["off_target_bounds"]},
            set(off_target_roles),
        )
        for role in off_target_roles:
            with self.subTest(role=role, case="d4-missing"):
                document = copy.deepcopy(base)
                endpoint = next(e for e in document["endpoints"] if e["domain"] == D4 and e["role"] == role)
                target = next(
                    item for item in document["observations"]
                    if item["domain"] == D4 and item["endpoint_id"] == endpoint["endpoint_id"]
                    and item["measurement_kind"] == "final_measurement"
                )
                target["callable_fraction"] = None
                target["lod"] = None
                target["lod_unit"] = None
                report = assess_pigmentation_evidence_input(document)
                self.assert_blocked_contains(document, D4, ["off_target_callable_fraction_or_lod_missing"], f"{role}-d4-missing")
                self.assert_blocked_contains(document, D7, ["d7_primary_off_target_callable_fraction_or_lod_missing"], f"{role}-d7-primary-missing")
            with self.subTest(role=role, case="d4-nonpositive"):
                document = copy.deepcopy(base)
                endpoint = next(e for e in document["endpoints"] if e["domain"] == D4 and e["role"] == role)
                target = next(
                    item for item in document["observations"]
                    if item["domain"] == D4 and item["endpoint_id"] == endpoint["endpoint_id"]
                    and item["measurement_kind"] == "final_measurement"
                )
                target["callable_fraction"] = 0.0
                target["lod"] = 0.0
                self.assert_blocked_contains(
                    document, D4, ["invalid_off_target_callable_fraction", "invalid_off_target_lod_bound"],
                    f"{role}-d4-nonpositive",
                )
            with self.subTest(role=role, case="d7-missing"):
                document = copy.deepcopy(base)
                endpoint = d7_endpoint_by_role(document, role)
                target = next(
                    item for item in document["observations"]
                    if item["domain"] == D7 and item["endpoint_id"] == endpoint["endpoint_id"]
                    and item["time"] == 112.0
                )
                target["callable_fraction"] = None
                target["lod"] = None
                target["lod_unit"] = None
                report = assess_pigmentation_evidence_input(document)
                self.assertTrue(report["evidence_gates"][D4]["gate_passed_for_research_evidence"])
                self.assert_blocked_contains(document, D7, ["d7_off_target_callable_fraction_or_lod_missing"], f"{role}-d7-missing")
            with self.subTest(role=role, case="d7-mismatch"):
                document = copy.deepcopy(base)
                endpoint = d7_endpoint_by_role(document, role)
                target = next(
                    item for item in document["observations"]
                    if item["domain"] == D7 and item["endpoint_id"] == endpoint["endpoint_id"]
                    and item["time"] == 112.0
                )
                target["callable_fraction"] = 0.50
                target["lod"] = 0.002
                target["lod_unit"] = "mg"
                self.assert_blocked_contains(
                    document, D7,
                    [
                        "d7_off_target_callable_fraction_mismatch",
                        "d7_off_target_lod_mismatch",
                        "d7_off_target_lod_unit_mismatch",
                    ],
                    f"{role}-d7-mismatch",
                )

    def test_d5_iris_canonical_structural_components(self):
        iris = human_iris_document()
        self.assertTrue(assess_pigmentation_evidence_input(iris)["evidence_gates"][D5]["gate_passed_for_research_evidence"])
        for components in (
            ["slit_lamp_anterior_segment_exam", "TEST-ONLY-arbitrary", "dilated_fundus_uveal_exam"],
            ["TEST-ONLY-arbitrary-a", "TEST-ONLY-arbitrary-b", "TEST-ONLY-arbitrary-c"],
            ["slit_lamp_anterior_segment_exam", "intraocular_pressure", "extra_declared_component"],
        ):
            with self.subTest(components=components):
                document = copy.deepcopy(iris)
                document["evidence_ledger"]["tissue_specific_function"]["subgate_details"]["ocular_structural_components"] = components
                self.assert_blocked_contains(
                    document, D5, ["d5_ocular_structural_components_incomplete"], str(components)
                )
        document = copy.deepcopy(iris)
        document["evidence_ledger"]["tissue_specific_function"]["subgate_details"]["ocular_structural_components"] = [
            "slit_lamp_anterior_segment_exam",
            "intraocular_pressure",
            "dilated_fundus_uveal_exam",
            "extra_declared_component",
        ]
        report = assess_pigmentation_evidence_input(document)
        self.assertTrue(report["evidence_gates"][D5]["gate_passed_for_research_evidence"])
        self.assertIn(
            "extra_declared_component",
            report["domain_summaries"][D5]["subgate_details"]["ocular_structural_components"],
        )


    def test_d6_d7_per_stratum_non_dosed_negative_and_withdrawal_controls(self):
        positive = two_stratum_surveillance_document(
            dark_comparator_kind="vehicle_withdrawal", dark_comparator_dosed=False
        )
        report = assess_pigmentation_evidence_input(positive)
        self.assert_all_seven_pass(report, "two-stratum-positive")
        self.assertEqual(len(report["domain_summaries"][D7]["stratum_accounting"]), 4)

        d6_doc = two_stratum_surveillance_document(
            dark_comparator_kind="vehicle_withdrawal", dark_comparator_dosed=True
        )
        report = assess_pigmentation_evidence_input(d6_doc)
        gate = self.assert_blocked_contains(
            d6_doc, D6, ["missing_matched_non_dosed_control_for_stratum"], "d6-two-stratum-dosed-dark"
        )
        self.assertNotIn("missing_matched_non_dosed_control", gate["blocking_codes"])
        self.assertTrue(report["evidence_gates"][D7]["gate_passed_for_research_evidence"])

        d7_doc = two_stratum_surveillance_document(
            dark_comparator_kind="vehicle", dark_comparator_dosed=False
        )
        report = assess_pigmentation_evidence_input(d7_doc)
        gate = self.assert_blocked_contains(
            d7_doc, D7, ["missing_matched_withdrawal_control_for_stratum"], "d7-two-stratum-nonwithdrawal-dark"
        )
        self.assertNotIn("missing_matched_withdrawal_control", gate["blocking_codes"])
        self.assertTrue(report["evidence_gates"][D6]["gate_passed_for_research_evidence"])

    def test_d6_animal_hazard_controls_and_visible_outcomes(self):
        animal = animal_skin_document()
        report = assess_pigmentation_evidence_input(animal)
        self.assert_all_seven_pass(report, "animal-hazard-positive")
        d6 = report["domain_summaries"][D6]
        self.assertEqual(d6["hazard_control_arm_ids"], ["arm-hazard"])
        self.assertEqual(d6["hazard_control_outcomes"][0]["reference_status"], "informative_positive")
        self.assertTrue(d6["hazard_control_outcomes"][0]["expected_lesion_confirmed_in_pathology"])
        self.assertTrue(any(
            finding["present"] is True and finding["histopathologic_confirmation"] == "confirmed"
            for finding in d6["hazard_control_outcomes"][0]["hazard_final_findings"]
        ))
        self.assertTrue(any(counts["present_true"] > 0 for counts in d6["final_lesion_presence_counts"].values()))
        self.assertTrue(all(value is False for value in report["readiness"].values()))

        human = measured_document()
        human_report = assess_pigmentation_evidence_input(human)
        self.assert_all_seven_pass(human_report, "human-no-hazard-required")
        self.assertFalse(any(arm["control_class"] == "positive_hazard_reference" for arm in human_report["arms"]))
        self.assertNotIn("hazard_control_arm_ids", human_report["domain_summaries"][D6])

        uv_animal = variant_document(
            "skin", "animal", meta_flags(uv_exposure=True), clonal_applicability=False, scope_suffix="animal-uv-hazard"
        )
        uv_report = assess_pigmentation_evidence_input(uv_animal)
        self.assert_all_seven_pass(uv_report, "animal-uv-hazard")
        self.assertEqual(uv_report["domain_summaries"][D6]["hazard_control_arm_ids"], ["arm-hazard"])
        self.assertEqual(
            uv_report["domain_summaries"][D6]["hazard_control_outcomes"][0]["applicable_modalities"],
            ["uv_exposure"],
        )
        missing_hazard = copy.deepcopy(animal)
        missing_hazard["evidence_ledger"]["oncogenic_outcomes"]["comparator_arm_ids"] = ["arm-vehicle"]
        self.assert_blocked_contains(
            missing_hazard, D6,
            ["missing_required_hazard_control", "unexpected_hazard_control_assessment"],
            "d6-missing-hazard",
        )
        missing_assessment = copy.deepcopy(animal)
        missing_assessment["evidence_ledger"]["oncogenic_outcomes"].pop("hazard_control_assessments")
        self.assert_blocked_contains(
            missing_assessment, D6, ["missing_hazard_control_assessment"], "d6-missing-hazard-assessment"
        )
        wrong_modality = copy.deepcopy(uv_animal)
        wrong_modality["evidence_ledger"]["oncogenic_outcomes"]["hazard_control_assessments"][0]["applicable_modalities"] = ["dna_editing"]
        self.assert_blocked_contains(
            wrong_modality, D6,
            ["hazard_modality_mismatch", "missing_required_hazard_control"],
            "d6-wrong-hazard-modality",
        )
        wrong_kind = copy.deepcopy(animal)
        wrong_kind["evidence_ledger"]["oncogenic_outcomes"]["hazard_control_assessments"][0]["hazard_kind"] = "positive_reference"
        self.assert_blocked_contains(wrong_kind, D6, ["hazard_kind_mismatch"], "d6-hazard-kind-mismatch")
        hollow = copy.deepcopy(animal)
        hollow["evidence_ledger"]["oncogenic_outcomes"]["hazard_control_assessments"][0]["reference_status"] = "hollow"
        self.assert_blocked_contains(hollow, D6, ["hazard_reference_not_informative"], "d6-hollow-hazard")
        informative_false = copy.deepcopy(animal)
        informative_false["evidence_ledger"]["oncogenic_outcomes"]["hazard_control_assessments"][0]["expected_lesion_confirmed"] = False
        self.assert_blocked_contains(
            informative_false, D6, ["hazard_expected_lesion_not_confirmed"], "d6-informative-false-hazard"
        )
        no_expected_lesion = copy.deepcopy(animal)
        for row in no_expected_lesion["evidence_ledger"]["oncogenic_outcomes"]["units"]:
            if row["arm_id"] == "arm-hazard":
                row["target_relevant_neoplasia"] = False
        for observation in no_expected_lesion["observations"]:
            if observation["domain"] == D6 and observation["arm_id"] == "arm-hazard" and observation["phase"] == "final":
                for finding in observation["surveillance_findings"].values():
                    finding["present"] = False
                    finding["change_status"] = "absent"
                    finding["histopathologic_confirmation"] = "not_applicable"
        self.assert_exact_blocked(
            no_expected_lesion, D6, ["hazard_expected_lesion_not_confirmed"], "d6-hazard-no-expected-lesion"
        )
        missing_pathology = copy.deepcopy(animal)
        missing_pathology["observations"] = [
            observation for observation in missing_pathology["observations"]
            if not (
                observation["domain"] == D6 and observation["arm_id"] == "arm-hazard"
                and observation["unit_id"] == "u5" and observation["measurement_kind"] == "final_measurement"
            )
        ]
        self.assert_blocked_contains(
            missing_pathology, D6,
            ["hazard_final_pathology_missing", "missing_or_nonmeasured_required_assessment"],
            "d6-hazard-missing-pathology",
        )
        no_negative = copy.deepcopy(animal)
        vehicle = next(arm for arm in no_negative["arms"] if arm["arm_id"] == "arm-vehicle")
        vehicle["control_class"] = "active_comparator"
        vehicle["comparator_kind"] = "active_comparator"
        self.assert_blocked_contains(
            no_negative, D6,
            ["missing_matched_negative_comparator", "missing_matched_non_dosed_control", "missing_matched_non_dosed_control_for_stratum"],
            "d6-hazard-cannot-replace-negative",
        )

    def test_d6_animal_hazard_control_dosing_and_undosed_positive_reference(self):
        animal = animal_skin_document()

        zero_dosed = copy.deepcopy(animal)
        d6_arm_row(zero_dosed, "arm-hazard")["dosed"] = 0
        for row in zero_dosed["evidence_ledger"]["oncogenic_outcomes"]["units"]:
            if row["arm_id"] == "arm-hazard" and row["excluded"] is False:
                row["dosed"] = False
        self.assert_exact_blocked(
            zero_dosed,
            D6,
            ["hazard_control_not_dosed"],
            "d6-hazard-control-arm-zero-dosed",
        )

        undosed_unit = copy.deepcopy(animal)
        d6_arm_row(undosed_unit, "arm-hazard")["dosed"] = 1
        d6_unit_row(undosed_unit, "u5", "arm-hazard")["dosed"] = False
        self.assert_exact_blocked(
            undosed_unit,
            D6,
            ["hazard_control_not_dosed"],
            "d6-hazard-control-unit-not-dosed",
        )

        positive_reference = copy.deepcopy(animal)
        hazard_arm = next(arm for arm in positive_reference["arms"] if arm["arm_id"] == "arm-hazard")
        hazard_arm["comparator_kind"] = "positive_reference"
        d6_arm_row(positive_reference, "arm-hazard")["dosed"] = 0
        for row in positive_reference["evidence_ledger"]["oncogenic_outcomes"]["units"]:
            if row["arm_id"] == "arm-hazard" and row["excluded"] is False:
                row["dosed"] = False
        positive_reference["evidence_ledger"]["oncogenic_outcomes"]["hazard_control_assessments"][0]["hazard_kind"] = "positive_reference"
        report = assess_pigmentation_evidence_input(positive_reference)
        self.assert_all_seven_pass(report, "d6-positive-reference-undosed")
        self.assertEqual(report["evidence_gates"][D6]["blocking_codes"], [])
        outcome = report["domain_summaries"][D6]["hazard_control_outcomes"][0]
        self.assertEqual(outcome["hazard_kind"], "positive_reference")
        self.assertTrue(outcome["expected_lesion_confirmed_in_pathology"])

        hollow_positive_reference = copy.deepcopy(positive_reference)
        hollow_positive_reference["evidence_ledger"]["oncogenic_outcomes"]["hazard_control_assessments"][0]["reference_status"] = "hollow"
        self.assert_exact_blocked(
            hollow_positive_reference,
            D6,
            ["hazard_reference_not_informative"],
            "d6-undosed-positive-reference-still-needs-informative-status",
        )

    def test_d6_blinding_required_for_all_final_and_confirmed_baseline_findings(self):
        base = measured_document()

        def d6_observation(document, mk):
            return next(
                observation for observation in document["observations"]
                if observation["domain"] == D6 and observation["unit_id"] == "u1"
                and observation["arm_id"] == "arm-treated" and observation["measurement_kind"] == mk
            )

        for blinded in (None, False):
            with self.subTest(case="final-negative", blinded=blinded):
                document = copy.deepcopy(base)
                observation = d6_observation(document, "final_measurement")
                lesion_id = next(key for key, value in observation["surveillance_findings"].items() if value["present"] is False)
                observation["surveillance_findings"][lesion_id]["blinded_central_review"] = blinded
                self.assert_blocked_contains(document, D6, ["unblinded_histopathologic_review"], f"final-negative-{blinded}")
        with self.subTest(case="final-present-false-blinding"):
            document = copy.deepcopy(base)
            observation = d6_observation(document, "final_measurement")
            lesion_id = next(key for key, value in observation["surveillance_findings"].items() if value["present"] is True)
            observation["surveillance_findings"][lesion_id]["blinded_central_review"] = False
            self.assert_blocked_contains(document, D6, ["unblinded_histopathologic_review"], "final-present-false")
        with self.subTest(case="final-unknown-null-blinding"):
            document = copy.deepcopy(base)
            observation = d6_observation(document, "final_measurement")
            lesion_id = next(iter(observation["surveillance_findings"]))
            finding = observation["surveillance_findings"][lesion_id]
            finding["present"] = None
            finding["change_status"] = "unknown"
            finding["histopathologic_confirmation"] = "unknown"
            finding["blinded_central_review"] = None
            report = assess_pigmentation_evidence_input(document)
            self.assertIn("unblinded_histopathologic_review", report["evidence_gates"][D6]["blocking_codes"])
            self.assertIn("unknown_lesion_outcome", report["evidence_gates"][D6]["blocking_codes"])
        for blinded in (None, False):
            with self.subTest(case="baseline-confirmed", blinded=blinded):
                document = copy.deepcopy(base)
                observation = d6_observation(document, "baseline_measurement")
                lesion_id = next(iter(observation["surveillance_findings"]))
                finding = observation["surveillance_findings"][lesion_id]
                finding["present"] = True
                finding["change_status"] = "pre_existing"
                finding["histopathologic_confirmation"] = "confirmed"
                finding["blinded_central_review"] = blinded
                self.assert_blocked_contains(document, D6, ["unblinded_histopathologic_review"], f"baseline-confirmed-{blinded}")


    def test_loader_node_budget_depth_and_iterative_wide_array(self):
        def nested_document(scalar_depth):
            value = 0
            for _ in range(scalar_depth - 2):
                value = [value]
            return {"x": value}

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            path.write_bytes(encodes_compact(nested_document(128)))
            self.assertIsInstance(load_pigmentation_evidence_input(path), dict)
            path.write_bytes(encodes_compact(nested_document(129)))
            with self.assertRaisesRegex(ValueError, "nesting exceeds 128"):
                load_pigmentation_evidence_input(path)
            path.write_bytes(b"[" * 10000 + b"0" + b"]" * 10000)
            with self.assertRaisesRegex(ValueError, "nesting"):
                load_pigmentation_evidence_input(path)
            path.write_bytes(b'{"x":[]}')
            with mock.patch.object(empirical, "MAX_JSON_NODES", 2):
                self.assertEqual(load_pigmentation_evidence_input(path), {"x": []})
            path.write_bytes(b'{"x":[0]}')
            with mock.patch.object(empirical, "MAX_JSON_NODES", 2), self.assertRaisesRegex(ValueError, "exceeds 2 nodes"):
                load_pigmentation_evidence_input(path)
            boundary = empirical.MAX_JSON_NODES
            path.write_bytes(json.dumps({"x": [0] * (boundary - 2)}, separators=(",", ":")).encode("utf-8"))
            loaded = load_pigmentation_evidence_input(path)
            self.assertEqual(len(loaded["x"]), boundary - 2)
            path.write_bytes(json.dumps({"x": [0] * (boundary - 1)}, separators=(",", ":")).encode("utf-8"))
            with self.assertRaisesRegex(ValueError, f"exceeds {boundary} nodes"):
                load_pigmentation_evidence_input(path)

    def test_loader_relative_path_diagnostics_and_mocked_permission(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            absolute = root / "input.json"
            absolute.write_bytes(encoded(measured_document()))
            previous = Path.cwd()
            os.chdir(root)
            try:
                with mock.patch.object(
                    empirical._strict_json.os,
                    "open",
                    side_effect=PermissionError(13, "Permission denied", str(absolute)),
                ):
                    with self.assertRaises(ValueError) as caught:
                        load_pigmentation_evidence_input("input.json")
                message = str(caught.exception)
                self.assertIn("input.json", message)
                self.assertIn("Permission denied", message)
                self.assertNotIn(str(absolute), message)
                output = root / "out.json"
                with mock.patch.object(
                    empirical._strict_json.os,
                    "open",
                    side_effect=PermissionError(13, "Permission denied", str(absolute)),
                ), redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught_cli:
                    main(["assess-pigmentation-evidence", "--dataset", "input.json", "--out", str(output)])
                self.assertEqual(caught_cli.exception.code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertNotIn("Traceback", stderr.getvalue())
                self.assertIn("input.json", stderr.getvalue())
                self.assertNotIn(str(absolute), stderr.getvalue())
                self.assertFalse(output.exists())
            finally:
                os.chdir(previous)

    def test_loader_integer_digits_exact_numbers_and_sign_type_mirrors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "int.json"
            for digits in (4300, 4301):
                path.write_text('{"x":' + "1" * digits + "}", encoding="utf-8")
                with self.subTest(digits=digits), self.assertRaisesRegex(ValueError, "exceeds 4000 digits"):
                    load_pigmentation_evidence_input(path)
            path.write_text('{"x":' + "1" * 4000 + "}", encoding="utf-8")
            self.assertEqual(load_pigmentation_evidence_input(path)["x"], (10 ** 4000 - 1) // 9)
            cli_dataset = root / "digits.json"
            cli_dataset.write_text('{"x":' + "1" * 4300 + "}", encoding="utf-8")
            cli_output = root / "digits-out.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-pigmentation-evidence", "--dataset", str(cli_dataset), "--out", str(cli_output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertIn("exceeds 4000 digits", stderr.getvalue())
            self.assertFalse(cli_output.exists())

            document = measured_document()
            clone_target = next(
                item for item in document["observations"]
                if item["domain"] == D3 and "clone_partition" in item and item["clone_partition"] is not None
            )
            clone_target["clone_partition"]["clone_counts"]["CLONE-1"] = int("9" * 400)
            with self.assertRaisesRegex(ValueError, "within the native bound"):
                assess_pigmentation_evidence_input(document)
            document = measured_document()
            clone_target = next(
                item for item in document["observations"]
                if item["domain"] == D3 and "clone_partition" in item and item["clone_partition"] is not None
            )
            clone_target["clone_partition"]["resolved_other_cells"] += 1
            self.assert_blocked_contains(document, D3, ["clone_partition_arithmetic_mismatch"], "clone-count-mismatch")

        self.assertEqual(empirical._finite_float("-0.0"), 0.0)
        self.assertEqual(math.copysign(1.0, empirical._finite_float("-0.0")), 1.0)
        self.assertFalse(empirical._json_exact_equal(0.0, -0.0))
        self.assertFalse(empirical._json_exact_equal(0, 0.0))
        self.assertFalse(empirical._json_exact_equal(2 ** 53, float(2 ** 53)))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "negative-zero.json"
            path.write_bytes(b'{"x": -0.0}')
            loaded = load_pigmentation_evidence_input(path)
            self.assertEqual(loaded["x"], 0.0)
            self.assertEqual(math.copysign(1.0, loaded["x"]), 1.0)
            document = measured_document()
            for observation in document["observations"]:
                if observation["time"] == 0.0:
                    observation["time"] = -0.0
                    break
            path.write_bytes(encoded(document))
            loaded_report = assess_pigmentation_evidence_input(load_pigmentation_evidence_input(path))
            self.assertEqual(
                encode_pigmentation_evidence(loaded_report),
                encode_pigmentation_evidence(assess_pigmentation_evidence_input(measured_document())),
            )
        report = assess_pigmentation_evidence_input(measured_document())
        for forge in (
            lambda item: item["observations"][0].__setitem__("time", -0.0),
            lambda item: item["observations"][0].__setitem__("time", 0),
            lambda item: item["domain_summaries"][D1]["observed_outcomes"][0].__setitem__("baseline_time", -0.0),
        ):
            forged = copy.deepcopy(report)
            forge(forged)
            with self.assertRaisesRegex(ValueError, "native identities"):
                empirical._validate_emitted_report(forged)

        def document_with_value(value):
            document = measured_document()
            endpoint = next(item for item in document["endpoints"] if item["domain"] == D5 and item["role"] == "direct_tewl")
            for item in document["observations"]:
                if item["domain"] == D5 and item["endpoint_id"] == endpoint["endpoint_id"]:
                    item["native_value"] = value
            return document

        report_float = assess_pigmentation_evidence_input(document_with_value(2 ** 53))
        report_int = assess_pigmentation_evidence_input(document_with_value(2 ** 53 + 1))
        value_float = next(
            item["native_value"] for item in report_float["observations"]
            if item["domain"] == D5 and item["endpoint_id"] == "ep-d5-tewl"
        )
        value_int = next(
            item["native_value"] for item in report_int["observations"]
            if item["domain"] == D5 and item["endpoint_id"] == "ep-d5-tewl"
        )
        self.assertIs(type(value_float), float)
        self.assertIs(type(value_int), int)
        self.assertEqual(value_int, 2 ** 53 + 1)
        raw_float = encode_pigmentation_evidence(report_float)
        raw_int = encode_pigmentation_evidence(report_int)
        self.assertNotEqual(raw_float, raw_int)
        self.assertEqual(empirical._validate_emitted_report(json.loads(raw_float)), report_float)
        self.assertEqual(empirical._validate_emitted_report(json.loads(raw_int)), report_int)

    def test_finite_int_acceptance_and_errors_under_interpreter_digit_limit(self):
        if not hasattr(sys, "set_int_max_str_digits"):
            self.skipTest("interpreter lacks int max-str-digits setting")
        previous = sys.get_int_max_str_digits()
        try:
            sys.set_int_max_str_digits(640)
            thousand_ones = (10 ** 1000 - 1) // 9
            four_thousand_ones = (10 ** 4000 - 1) // 9
            self.assertEqual(empirical._finite_int("1" * 1000), thousand_ones)
            self.assertEqual(empirical._finite_int("-" + "9" * 1000), -(10 ** 1000 - 1))
            self.assertEqual(empirical._finite_int("1" * 4000), four_thousand_ones)
            with self.assertRaisesRegex(ValueError, "exceeds 4000 digits"):
                empirical._finite_int("9" * 4001)
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "digits.json"
                path.write_text('{"x":' + "1" * 1000 + "}", encoding="utf-8")
                self.assertEqual(load_pigmentation_evidence_input(path)["x"], thousand_ones)
                path.write_text('{"x":' + "1" * 4000 + "}", encoding="utf-8")
                self.assertEqual(load_pigmentation_evidence_input(path)["x"], four_thousand_ones)
                path.write_text('{"x":' + "1" * 4001 + "}", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "exceeds 4000 digits"):
                    load_pigmentation_evidence_input(path)
        finally:
            sys.set_int_max_str_digits(previous)

    def test_d7_nonvisible_color_values_clean_rejection_native_and_cli(self):
        base = measured_document()
        document = copy.deepcopy(base)
        target = d7_obs(document, "direct_tewl", "u1", 112.0)
        target["color_values"] = {"L": 50.0, "a": 1.0, "b": 2.0}
        with self.assertRaisesRegex(ValueError, "color_values is only valid for visible-color D7 roles") as caught:
            assess_pigmentation_evidence_input(document)
        self.assertNotIn("color_channels", str(caught.exception))
        with tempfile.TemporaryDirectory() as directory:
            dataset = Path(directory) / "dataset.json"
            dataset.write_bytes(encoded(document))
            output = Path(directory) / "out.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as raised:
                main(["assess-pigmentation-evidence", "--dataset", str(dataset), "--out", str(output)])
            self.assertEqual(raised.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("color_values is only valid for visible-color D7 roles", stderr.getvalue())
            self.assertNotIn("color_channels", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertFalse(output.exists())

    def test_d7_schedule_boundaries_and_parallel_allocation_overlap(self):
        base = measured_document()

        def exact_codes(document, domain=D7):
            return sorted(set(self.gate(document, domain)["blocking_codes"]))

        document = copy.deepcopy(base)
        for assessment in document["evidence_ledger"]["post_withdrawal_durability"]["schedule"]["required_assessments"]:
            if assessment["time"] == 84:
                assessment["time"] = 80
        for observation in document["observations"]:
            if observation["domain"] == D7 and observation["time"] == 84.0:
                observation["time"] = 80.0
        self.assertEqual(exact_codes(document), ["post_withdrawal_before_washout"])

        document = copy.deepcopy(base)
        extra = copy.deepcopy(d7_obs(document, "direct_tewl", "u1", 112.0))
        extra["observation_id"] = "obs-d7-extra-unscheduled"
        extra["time"] = 100.0
        document["observations"].append(extra)
        self.assertEqual(exact_codes(document), ["d7_unscheduled_observation_time"])

        document = copy.deepcopy(base)
        extra = copy.deepcopy(d7_obs(document, "direct_tewl", "u1", 112.0))
        extra["observation_id"] = "obs-d7-extra-after-final"
        extra["time"] = 120.0
        document["observations"].append(extra)
        self.assertEqual(
            exact_codes(document),
            ["d7_observation_after_final_horizon", "d7_unscheduled_observation_time"],
        )

        document = copy.deepcopy(base)
        for assessment in document["evidence_ledger"]["post_withdrawal_durability"]["schedule"]["required_assessments"]:
            if assessment["time"] == 84:
                assessment["time"] = 56
        for observation in document["observations"]:
            if observation["domain"] == D7 and observation["time"] == 84.0:
                observation["time"] = 56.0
        self.assertEqual(
            exact_codes(document),
            [
                "post_withdrawal_before_washout",
                "post_withdrawal_before_withdrawal_start",
                "post_withdrawal_reuses_primary_final_time",
            ],
        )

        document = copy.deepcopy(base)
        next(arm for arm in document["arms"] if arm["arm_id"] == "arm-vehicle")["unit_ids"].append("u1")
        self.assertEqual(
            exact_codes(document, D1),
            ["missing_or_nonmeasured_required_assessment", "parallel_disjoint_allocation_overlap"],
        )

    def test_isolated_animal_trigger_hazard_controls_teratoma_and_old_new_clonal_variants(self):
        for flag in (
            "pluripotent_or_reprogramming_derived",
            "dna_editing",
            "integrating_vector",
            "cell_delivery",
            "uv_exposure",
        ):
            with self.subTest(flag=flag):
                document = variant_document(
                    "skin", "animal", meta_flags(**{flag: True}), clonal_applicability=True,
                    scope_suffix=f"isolated-{flag}",
                )
                report = assess_pigmentation_evidence_input(document)
                self.assert_all_seven_pass(report, f"isolated-{flag}")
                d6 = report["domain_summaries"][D6]
                self.assertEqual(d6["hazard_control_outcomes"][0]["applicable_modalities"], [flag])
                core_kinds = {
                    item["lesion_kind"] for item in d6["lesion_definitions"] if item["core_required"]
                }
                if flag == "pluripotent_or_reprogramming_derived":
                    self.assertIn("teratoma", core_kinds)
                else:
                    self.assertNotIn("teratoma", core_kinds)
                missing = copy.deepcopy(document)
                missing["evidence_ledger"]["oncogenic_outcomes"]["comparator_arm_ids"] = ["arm-vehicle"]
                gate = self.gate(missing, D6)
                self.assertFalse(gate["gate_passed_for_research_evidence"])
                self.assertEqual(
                    sorted(set(gate["blocking_codes"])),
                    [
                        "missing_required_hazard_control",
                        "unexpected_arm_accounting_row",
                        "unexpected_domain_unit_row",
                        "unexpected_hazard_control_assessment",
                    ],
                )
        pluripotent = variant_document(
            "skin", "animal", meta_flags(pluripotent_or_reprogramming_derived=True), clonal_applicability=True,
            scope_suffix="teratoma-required",
        )
        pluripotent["evidence_ledger"]["oncogenic_outcomes"]["lesion_definitions"] = [
            item for item in pluripotent["evidence_ledger"]["oncogenic_outcomes"]["lesion_definitions"]
            if item["lesion_kind"] != "teratoma"
        ]
        self.assertEqual(
            sorted(set(self.gate(pluripotent, D6)["blocking_codes"])),
            ["missing_lesion_assessment", "missing_required_lesion_definition"],
        )
        human_uv = variant_document(
            "skin", "human", meta_flags(uv_exposure=True), clonal_applicability=False, scope_suffix="human-uv-no-hazard"
        )
        human_report = assess_pigmentation_evidence_input(human_uv)
        self.assert_all_seven_pass(human_report, "human-uv-no-hazard")
        self.assertFalse(any(arm["control_class"] == "positive_hazard_reference" for arm in human_report["arms"]))

        old_new = variant_document(
            "skin", "human", meta_flags(), clonal_applicability=True, old_new_claim_made=True,
            scope_suffix="old-new-claim",
        )
        old_new_report = assess_pigmentation_evidence_input(old_new)
        self.assert_all_seven_pass(old_new_report, "old-new-claim")
        self.assertTrue(old_new_report["domain_summaries"][D2]["old_new_fraction_required"])
        self.assertIn("direct_old_new_melanin_fraction", old_new_report["domain_summaries"][D2]["required_role_ids"])
        self.assertIn("direct_old_new_melanin_fraction", old_new_report["domain_summaries"][D7]["required_role_ids"])

        nonclonal = variant_document(
            "skin", "human", meta_flags(), clonal_applicability=False, scope_suffix="nonclonal-semantics"
        )
        nonclonal_report = assess_pigmentation_evidence_input(nonclonal)
        self.assert_all_seven_pass(nonclonal_report, "nonclonal-semantics")
        self.assertFalse(nonclonal_report["domain_summaries"][D3]["clonal_applicability"])
        self.assertEqual(nonclonal_report["domain_summaries"][D3]["declared_clone_ids"], [])
        self.assertEqual(
            set(nonclonal_report["domain_summaries"][D3]["required_role_ids"]),
            {
                "direct_melanocyte_compartment_distribution",
                "direct_pigment_compartment_distribution",
                "direct_spatial_coverage",
            },
        )
        self.assertNotIn("direct_labeled_clone_partition", nonclonal_report["domain_summaries"][D7]["required_role_ids"])

    def test_max_color_channels_and_max_gaps_retained_boundaries(self):
        document = measured_document()
        assay = next(item for item in document["assays"] if item["assay_id"] == "assay-color")
        channels = [f"channel_{index}" for index in range(empirical.MAX_COLOR_CHANNELS)]
        assay["color_channels"] = channels
        for observation in document["observations"]:
            if "color_values" in observation:
                observation["color_values"] = {
                    channel: float(index + 1) for index, channel in enumerate(channels)
                }
        report = assess_pigmentation_evidence_input(document)
        self.assert_all_seven_pass(report, "max-color-channels")
        assay_index = document["assays"].index(assay)
        document["assays"][assay_index] = {**assay, "color_channels": channels + ["channel_extra"]}
        with self.assertRaisesRegex(ValueError, "color_channels exceeds 16 entries"):
            assess_pigmentation_evidence_input(document)
        base = measured_document()
        tewl_endpoint = d7_endpoint_by_role(base, "direct_tewl")["endpoint_id"]
        two_gaps = copy.deepcopy(base)
        two_gaps["observations"] = [
            item for item in two_gaps["observations"]
            if not (
                item["domain"] == D7 and item["endpoint_id"] == tewl_endpoint
                and item["arm_id"] == "arm-treated" and item["unit_id"] == "u1"
            )
        ]
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 2):
            summary = assess_pigmentation_evidence_input(two_gaps)["domain_summaries"][D7]
            self.assertEqual(summary["gap_count"], 2)
            self.assertEqual(len(summary["gaps"]), 2)
            self.assertFalse(summary["gaps_truncated"])
        four_gaps = copy.deepcopy(base)
        four_gaps["observations"] = [
            item for item in four_gaps["observations"]
            if not (
                item["domain"] == D7 and item["endpoint_id"] == tewl_endpoint
                and item["arm_id"] == "arm-treated" and item["unit_id"] in ("u1", "u2")
            )
        ]
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 2):
            summary = assess_pigmentation_evidence_input(four_gaps)["domain_summaries"][D7]
            self.assertEqual(summary["gap_count"], 4)
            self.assertEqual(len(summary["gaps"]), 2)
            self.assertTrue(summary["gaps_truncated"])


    def test_graph_wide_required_combination_budget_and_lookup_resources(self):
        report = assess_pigmentation_evidence_input(measured_document())
        resource = report["resource_usage"]
        required = resource["required_combinations"]
        self.assertEqual(required["limit"], empirical.MAX_REQUIRED_COMBINATIONS)
        self.assertTrue(required["charged_before_required_combination_match"])
        self.assertNotIn("charged_before_match_materialization", required)
        self.assertEqual(
            required["charge_scope"],
            "required-combination loops only; observation lookups are budgeted separately",
        )
        expected_by_domain = {D1: 8, D2: 32, D3: 32, D4: 48, D5: 24, D6: 8, D7: 144}
        self.assertEqual(required["by_domain"], expected_by_domain)
        self.assertEqual(required["used"], sum(expected_by_domain.values()))
        lookups = resource["observation_lookups"]
        self.assertEqual(lookups["limit"], empirical.MAX_OBSERVATION_LOOKUPS)
        self.assertTrue(lookups["charged_before_bucket_materialization"])
        self.assertNotIn("charged_before_match_materialization", lookups)
        self.assertEqual(lookups["charge_scope"], "all _ObservationIndex.match calls before bucket access")
        self.assertEqual(lookups["indexed_observations"], len(report["observations"]))
        self.assertGreater(lookups["match_calls"], 0)
        self.assertEqual(lookups["used"], lookups["match_calls"])
        self.assertEqual(sum(lookups["by_domain"].values()), lookups["used"])
        self.assertEqual(set(lookups["by_domain"]), set(empirical.EMPIRICAL_DOMAINS))
        self.assertGreater(lookups["used"], required["used"])
        self.assertGreater(lookups["by_domain"][D7], required["by_domain"][D7])
        for domain in (D1, D2, D4, D5):
            self.assertGreater(lookups["by_domain"][domain], required["by_domain"][domain])
        with mock.patch.object(
            empirical._ObservationIndex,
            "match",
            autospec=True,
            wraps=empirical._ObservationIndex.match,
        ) as real_match:
            wrapped_report = assess_pigmentation_evidence_input(measured_document())
        wrapped_lookups = wrapped_report["resource_usage"]["observation_lookups"]
        self.assertEqual(real_match.call_count, lookups["used"])
        self.assertEqual(real_match.call_count, wrapped_lookups["used"])
        self.assertEqual(real_match.call_count, wrapped_lookups["match_calls"])
        self.assertEqual(real_match.call_count, sum(wrapped_lookups["by_domain"].values()))
        exact_lookup_budget = lookups["used"]
        with mock.patch.object(empirical, "MAX_OBSERVATION_LOOKUPS", exact_lookup_budget):
            exact_report = assess_pigmentation_evidence_input(measured_document())
        exact_lookups = exact_report["resource_usage"]["observation_lookups"]
        self.assertEqual(exact_lookups["limit"], exact_lookup_budget)
        self.assertEqual(exact_lookups["used"], exact_lookup_budget)
        self.assertEqual(exact_lookups["match_calls"], exact_lookup_budget)
        self.assertEqual(sum(exact_lookups["by_domain"].values()), exact_lookup_budget)
        self.assertTrue(exact_report["evidence_gates"][D7]["gate_passed_for_research_evidence"])
        with mock.patch.object(
            empirical, "MAX_OBSERVATION_LOOKUPS", exact_lookup_budget - 1
        ), self.assertRaisesRegex(
            ValueError,
            f"graph-wide observation-lookup budget of {exact_lookup_budget - 1}",
        ):
            assess_pigmentation_evidence_input(measured_document())
        self.assertGreater(lookups["bucket_observations_inspected"], 0)
        self.assertGreaterEqual(lookups["matched_observations"], 0)
        self.assertLessEqual(lookups["max_bucket_size"], empirical.MAX_OBSERVATIONS_PER_UNIT)
        self.assertEqual(lookups["bucket_limit"], empirical.MAX_OBSERVATIONS_PER_UNIT)
        self.assertTrue(all(0 < value < 200 for value in required["by_domain"].values()))
        self.assertGreater(sum(required["by_domain"].values()), 200)
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS", 200), self.assertRaisesRegex(
            ValueError, "graph-wide pre-materialization budget of 200"
        ):
            assess_pigmentation_evidence_input(measured_document())
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS", 1), mock.patch.object(
            empirical._ObservationIndex, "match", autospec=True, wraps=empirical._ObservationIndex.match
        ) as match:
            with self.assertRaisesRegex(ValueError, "graph-wide pre-materialization budget of 1"):
                assess_pigmentation_evidence_input(measured_document())
            self.assertEqual(match.call_count, 1)
        with mock.patch.object(empirical, "MAX_OBSERVATION_LOOKUPS", 0), mock.patch.object(
            empirical._ObservationIndex, "match", autospec=True, wraps=empirical._ObservationIndex.match
        ) as match:
            with self.assertRaisesRegex(ValueError, "graph-wide observation-lookup budget of 0"):
                assess_pigmentation_evidence_input(measured_document())
            self.assertEqual(match.call_count, 1)
        with mock.patch.object(empirical, "MAX_OBSERVATION_LOOKUPS", required["used"]), self.assertRaisesRegex(
            ValueError, f"graph-wide observation-lookup budget of {required['used']}"
        ):
            assess_pigmentation_evidence_input(measured_document())
        synthetic_lookup = [{
            "observation_id": "obs-1",
            "domain": D2,
            "endpoint_id": "ep-a",
            "arm_id": "arm-a",
            "unit_id": "unit-a",
            "measurement_kind": "baseline_measurement",
            "time": 0.0,
            "compartment_id": "comp-a",
        }]
        zero_budget_index = empirical._ObservationIndex(synthetic_lookup, lookup_limit=0)
        with self.assertRaisesRegex(ValueError, "graph-wide observation-lookup budget of 0"):
            zero_budget_index.match(
                D2, ("ep-a",), "arm-a", "unit-a", "baseline_measurement", 0.0, compartment_id="comp-a"
            )
        self.assertEqual(zero_budget_index.bucket_observations_inspected, 0)
        one_budget_index = empirical._ObservationIndex(synthetic_lookup, lookup_limit=1)
        self.assertEqual(
            len(one_budget_index.match(
                D2, ("ep-a",), "arm-a", "unit-a", "baseline_measurement", 0.0, compartment_id="comp-a"
            )),
            1,
        )
        with self.assertRaisesRegex(ValueError, "graph-wide observation-lookup budget of 1"):
            one_budget_index.match(
                D2, ("ep-a",), "arm-a", "unit-a", "baseline_measurement", 0.0, compartment_id="comp-a"
            )
        self.assertEqual(one_budget_index.bucket_observations_inspected, 1)
        with self.assertRaisesRegex(ValueError, "declare lookup_budget or lookup_limit, not both"):
            empirical._ObservationIndex(
                synthetic_lookup,
                lookup_budget=empirical._ObservationLookupBudget(limit=1),
                lookup_limit=1,
            )

    def test_observation_index_ordered_queries_bucket_bound_and_ordered_replay(self):
        report = assess_pigmentation_evidence_input(measured_document())
        observations = report["observations"]
        index = empirical._ObservationIndex(observations)
        by_domain = {domain: index.ordered(domain) for domain in empirical.EMPIRICAL_DOMAINS}
        queries = 0
        for observation in observations:
            domain = observation["domain"]
            expected = [
                item for item in by_domain[domain]
                if item["endpoint_id"] == observation["endpoint_id"]
                and item["arm_id"] == observation["arm_id"]
                and item["unit_id"] == observation["unit_id"]
                and item["measurement_kind"] == observation["measurement_kind"]
                and item["time"] == observation["time"]
                and item["compartment_id"] == observation["compartment_id"]
            ]
            matched = index.match(
                domain, (observation["endpoint_id"],), observation["arm_id"], observation["unit_id"],
                observation["measurement_kind"], observation["time"], compartment_id=observation["compartment_id"],
            )
            self.assertEqual(matched, expected)
            queries += 1
        self.assertGreater(queries, 0)
        for domain in (D4, D5, D6):
            sample = by_domain[domain][0]
            expected = [
                item for item in by_domain[domain]
                if item["endpoint_id"] == sample["endpoint_id"]
                and item["arm_id"] == sample["arm_id"]
                and item["unit_id"] == sample["unit_id"]
                and item["measurement_kind"] == sample["measurement_kind"]
                and item["time"] == sample["time"]
            ]
            self.assertEqual(
                index.match(
                    domain, (sample["endpoint_id"],), sample["arm_id"], sample["unit_id"],
                    sample["measurement_kind"], sample["time"],
                ),
                expected,
            )
        d1 = by_domain[D1][0]
        expected_d1 = [
            item for item in by_domain[D1]
            if item["endpoint_id"] == d1["endpoint_id"]
            and item["arm_id"] == d1["arm_id"]
            and item["unit_id"] == d1["unit_id"]
            and item["measurement_kind"] == d1["measurement_kind"]
            and item["time"] == d1["time"]
        ]
        self.assertEqual(
            index.match(D1, (d1["endpoint_id"],), d1["arm_id"], d1["unit_id"], d1["measurement_kind"], d1["time"]),
            expected_d1,
        )
        bucket_count = empirical.MAX_OBSERVATIONS_PER_UNIT
        synthetic = [
            {
                "observation_id": f"obs-{position}",
                "domain": D2,
                "endpoint_id": "ep-a" if position % 2 else "ep-b",
                "arm_id": "arm-a",
                "unit_id": "unit-a",
                "measurement_kind": "baseline_measurement",
                "time": 0.0,
                "compartment_id": "comp-a" if position % 2 else "comp-b",
            }
            for position in range(bucket_count)
        ]
        bounded = empirical._ObservationIndex(synthetic)
        self.assertEqual(bounded.bucket_size(D2, "arm-a", "unit-a", "baseline_measurement", 0.0), bucket_count)
        inspected_before = bounded.bucket_observations_inspected
        matched = bounded.match(
            D2, ("ep-a",), "arm-a", "unit-a", "baseline_measurement", 0.0, compartment_id="comp-a"
        )
        self.assertEqual(len(matched), bucket_count // 2)
        self.assertEqual(bounded.bucket_observations_inspected - inspected_before, bucket_count)
        self.assertLessEqual(bucket_count, empirical.MAX_OBSERVATIONS_PER_UNIT)
        with self.assertRaisesRegex(ValueError, "MAX_OBSERVATIONS_PER_UNIT"):
            empirical._ObservationIndex(synthetic + [dict(synthetic[0], observation_id="obs-overflow")])
        canonical_raw = encode_pigmentation_evidence(report)
        document = measured_document()
        for variant in (permute_object_keys(document), reverse_arrays(document)):
            self.assertEqual(encode_pigmentation_evidence(assess_pigmentation_evidence_input(variant)), canonical_raw)


    def test_wave5_cross_domain_cohort_consistency_and_d7_primary_selection(self):
        def add_second_treated(document):
            cloned = copy.deepcopy(document)
            unit_map = {"u1": "u5", "u2": "u6"}
            for old_unit in ("u1", "u2"):
                unit = copy.deepcopy(next(item for item in cloned["independent_units"] if item["unit_id"] == old_unit))
                unit["unit_id"] = unit_map[old_unit]
                unit["description"] = "TEST-ONLY second treated cohort unit"
                cloned["independent_units"].append(unit)
            cloned["arms"].append({
                "arm_id": "arm-treated2", "role": "treated", "comparator_kind": None, "control_class": None,
                "matched_to_treated": None, "unit_ids": ["u5", "u6"],
                "description": "TEST-ONLY disjoint treated arm",
            })
            cloned_observations = []
            for observation in list(cloned["observations"]):
                if observation["unit_id"] in unit_map:
                    clone = copy.deepcopy(observation)
                    clone["observation_id"] = "second-" + observation["observation_id"]
                    clone["unit_id"] = unit_map[observation["unit_id"]]
                    clone["arm_id"] = "arm-treated2"
                    cloned_observations.append(clone)
            cloned["observations"].extend(cloned_observations)
            return cloned

        d6_document = add_second_treated(measured_document())
        d6_entry = d6_document["evidence_ledger"]["oncogenic_outcomes"]
        d6_entry["treated_arm_ids"] = ["arm-treated2"]
        for row in d6_entry["arm_accounting"]:
            if row["arm_id"] == "arm-treated":
                row["arm_id"] = "arm-treated2"
        replaced_units = []
        for row in d6_entry["units"]:
            if row["arm_id"] == "arm-treated":
                clone = copy.deepcopy(row)
                clone["arm_id"] = "arm-treated2"
                clone["unit_id"] = {"u1": "u5", "u2": "u6"}[row["unit_id"]]
                replaced_units.append(clone)
            else:
                replaced_units.append(row)
        d6_entry["units"] = replaced_units
        report = assess_pigmentation_evidence_input(d6_document)
        gate = self.assert_exact_blocked(
            d6_document, D6, ["cross_domain_treated_arm_mismatch"], "d6-treated2"
        )
        self.assertEqual(gate["evidence_status"], "insufficient")
        self.assertTrue(gate["blocking_reasons"])
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertEqual(
            report["cross_domain_consistency"]["blocking_codes"], ["cross_domain_treated_arm_mismatch"]
        )
        self.assertFalse(report["cross_domain_consistency"]["treated_cohort_consistent"])
        self.assertTrue(all(not item["gate_passed_for_research_evidence"] for item in report["evidence_gates"].values()))

        d7_document = add_second_treated(measured_document())
        d7_entry = d7_document["evidence_ledger"]["post_withdrawal_durability"]
        d7_entry["treated_arm_ids"] = ["arm-treated2"]
        attrition = d7_entry["attrition_accounting"]
        for row in attrition["arms"]:
            if row["arm_id"] == "arm-treated":
                row["arm_id"] = "arm-treated2"
        replaced_d7_units = []
        for row in attrition["units"]:
            if row["arm_id"] == "arm-treated":
                clone = copy.deepcopy(row)
                clone["arm_id"] = "arm-treated2"
                clone["unit_id"] = {"u1": "u5", "u2": "u6"}[row["unit_id"]]
                replaced_d7_units.append(clone)
            else:
                replaced_d7_units.append(row)
        attrition["units"] = replaced_d7_units
        report = assess_pigmentation_evidence_input(d7_document)
        self.assert_exact_blocked(
            d7_document, D7,
            [
                "cross_domain_treated_arm_mismatch",
                "missing_or_nonmeasured_required_assessment",
                "missing_primary_final_for_durability_role",
            ],
            "d7-treated2",
        )
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertFalse(report["evidence_gates"][D6]["gate_passed_for_research_evidence"])

        comparator_document = animal_skin_document()
        comparator_document["evidence_ledger"]["oncogenic_outcomes"]["comparator_arm_ids"] = ["arm-hazard"]
        report = assess_pigmentation_evidence_input(comparator_document)
        summary = report["cross_domain_consistency"]
        self.assertEqual(summary["blocking_codes"], ["cross_domain_d6_core_comparator_mismatch"])
        self.assertTrue(summary["treated_cohort_consistent"])
        self.assertTrue(summary["core_comparator_cohort_consistent"])
        self.assertEqual(summary["d6_comparator_arm_ids"], ["arm-hazard"])
        self.assertEqual(summary["d6_missing_core_comparator_arm_ids"], ["arm-vehicle"])
        self.assertEqual(summary["d6_extra_comparator_arm_ids"], ["arm-hazard"])
        self.assertTrue(summary["d6_extra_comparator_hazard_only"])
        self.assertIn(
            "cross_domain_d6_core_comparator_mismatch",
            report["evidence_gates"][D6]["blocking_codes"],
        )
        self.assert_exact_blocked(
            comparator_document,
            D7,
            ["cross_domain_d6_core_comparator_mismatch"],
            "d6-core-comparator-mismatch-d7",
        )
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])

    def test_wave5_cross_domain_core_and_nonhazard_comparator_regressions(self):
        core_mismatch = measured_document()
        core_mismatch["evidence_ledger"]["visible_color_phenotype"]["comparator_arm_ids"] = []
        report = assess_pigmentation_evidence_input(core_mismatch)
        summary = report["cross_domain_consistency"]
        self.assertEqual(summary["blocking_codes"], ["cross_domain_core_comparator_arm_mismatch"])
        self.assertTrue(summary["treated_cohort_consistent"])
        self.assertFalse(summary["core_comparator_cohort_consistent"])
        self.assertEqual(summary["core_comparator_arm_ids_by_domain"][D1], [])
        for domain in (D2, D3, D4, D5, D7):
            self.assertEqual(summary["core_comparator_arm_ids_by_domain"][domain], ["arm-vehicle"])
        self.assertEqual(summary["d6_missing_core_comparator_arm_ids"], [])
        self.assertEqual(summary["d6_extra_comparator_arm_ids"], [])
        self.assertTrue(summary["d6_extra_comparator_hazard_only"])
        self.assert_exact_blocked(
            core_mismatch,
            D2,
            ["cross_domain_core_comparator_arm_mismatch"],
            "cross-domain-core-comparator-mismatch-d2",
        )
        for gate in report["evidence_gates"].values():
            self.assertIn("cross_domain_core_comparator_arm_mismatch", gate["blocking_codes"])
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])

        nonhazard_extra = animal_skin_document()
        hazard_arm = next(arm for arm in nonhazard_extra["arms"] if arm["arm_id"] == "arm-hazard")
        hazard_arm["control_class"] = "negative_control"
        hazard_arm["comparator_kind"] = "vehicle"
        report = assess_pigmentation_evidence_input(nonhazard_extra)
        summary = report["cross_domain_consistency"]
        self.assertEqual(summary["blocking_codes"], ["cross_domain_d6_nonhazard_comparator"])
        self.assertTrue(summary["treated_cohort_consistent"])
        self.assertTrue(summary["core_comparator_cohort_consistent"])
        self.assertEqual(summary["d6_comparator_arm_ids"], ["arm-hazard", "arm-vehicle"])
        self.assertEqual(summary["d6_missing_core_comparator_arm_ids"], [])
        self.assertEqual(summary["d6_extra_comparator_arm_ids"], ["arm-hazard"])
        self.assertFalse(summary["d6_extra_comparator_hazard_only"])
        self.assert_exact_blocked(
            nonhazard_extra,
            D7,
            ["cross_domain_d6_nonhazard_comparator"],
            "cross-domain-d6-nonhazard-comparator-d7",
        )
        self.assertIn("cross_domain_d6_nonhazard_comparator", report["evidence_gates"][D6]["blocking_codes"])
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])

    def test_wave5_hazard_proxy_confirmation_modalities_and_strata(self):
        def hazard_final_proper(animal):
            organ_endpoint = next(
                item["endpoint_id"] for item in animal["endpoints"]
                if item["domain"] == D6 and item["role"] == "direct_organ_histopathology"
            )
            return [
                observation for observation in animal["observations"]
                if observation["domain"] == D6 and observation["arm_id"] == "arm-hazard"
                and observation["phase"] == "final" and observation["endpoint_id"] == organ_endpoint
            ]

        animal = animal_skin_document()
        document = copy.deepcopy(animal)
        d6_entry = document["evidence_ledger"]["oncogenic_outcomes"]
        expected_kind = d6_entry["hazard_control_assessments"][0]["expected_lesion_kinds"][0]
        definitions = {item["lesion_id"]: item["lesion_kind"] for item in d6_entry["lesion_definitions"]}
        expected_lesion_id = next(lesion_id for lesion_id, kind in definitions.items() if kind == expected_kind)
        other_lesion_id = next(lesion_id for lesion_id in definitions if lesion_id != expected_lesion_id)
        proper_final = hazard_final_proper(document)
        original_findings = {item["unit_id"]: copy.deepcopy(item["surveillance_findings"]) for item in proper_final}
        for observation in proper_final:
            for finding in observation["surveillance_findings"].values():
                finding.update({
                    "present": False, "change_status": "absent",
                    "histopathologic_confirmation": "not_applicable", "blinded_central_review": True,
                })
            observation["surveillance_findings"][other_lesion_id].update({
                "present": True, "change_status": "new_or_changed",
                "histopathologic_confirmation": "confirmed", "blinded_central_review": True,
            })
        document["endpoints"].append({
            "endpoint_id": "ep-d6-proxy", "domain": D6, "role": "p53_immunohistochemistry_only",
            "site_id": document["target_site"]["site_id"], "compartment_id": None,
            "description": "TEST-ONLY proxy confirmation endpoint",
        })
        for observation in proper_final:
            clone = copy.deepcopy(observation)
            clone["observation_id"] = "obs-d6-proxy-" + observation["unit_id"] + "-final"
            clone["endpoint_id"] = "ep-d6-proxy"
            clone["surveillance_findings"] = copy.deepcopy(original_findings[observation["unit_id"]])
            document["observations"].append(clone)
        self.assert_exact_blocked(
            document, D6, ["hazard_expected_lesion_not_confirmed"], "hazard-proxy-only-confirmation"
        )

        partial = copy.deepcopy(animal)
        partial["evidence_ledger"]["oncogenic_outcomes"]["hazard_control_assessments"][0]["applicable_modalities"] = ["dna_editing"]
        self.assert_exact_blocked(partial, D6, ["missing_required_hazard_control"], "hazard-partial-modality")

        expected_negative = copy.deepcopy(animal)
        for observation in hazard_final_proper(expected_negative):
            for finding in observation["surveillance_findings"].values():
                finding.update({
                    "present": False, "change_status": "absent",
                    "histopathologic_confirmation": "not_applicable", "blinded_central_review": True,
                })
        for row in expected_negative["evidence_ledger"]["oncogenic_outcomes"]["units"]:
            if row["arm_id"] == "arm-hazard":
                row["target_relevant_neoplasia"] = False
        self.assert_exact_blocked(
            expected_negative, D6, ["hazard_expected_lesion_not_confirmed"], "hazard-expected-negative"
        )

        unmatched = copy.deepcopy(animal)
        next(arm for arm in unmatched["arms"] if arm["arm_id"] == "arm-hazard")["matched_to_treated"] = False
        self.assert_exact_blocked(
            unmatched, D6,
            ["hazard_control_not_matched", "missing_required_hazard_control"],
            "hazard-matched-false",
        )

        multi = copy.deepcopy(animal)
        unit_map = {"u1": "u7", "u2": "u8", "u3": "u9", "u4": "u10"}
        for old_unit in ("u1", "u2", "u3", "u4"):
            clone = copy.deepcopy(next(item for item in multi["independent_units"] if item["unit_id"] == old_unit))
            clone["unit_id"] = unit_map[old_unit]
            clone["baseline_pigmentation_class"] = "dark"
            multi["independent_units"].append(clone)
        next(arm for arm in multi["arms"] if arm["arm_id"] == "arm-treated")["unit_ids"] = ["u1", "u2", "u7", "u8"]
        next(arm for arm in multi["arms"] if arm["arm_id"] == "arm-vehicle")["unit_ids"] = ["u3", "u4", "u9", "u10"]
        cloned_observations = []
        for observation in list(multi["observations"]):
            if observation["unit_id"] in unit_map:
                clone = copy.deepcopy(observation)
                clone["observation_id"] = "dark-" + observation["observation_id"]
                clone["unit_id"] = unit_map[observation["unit_id"]]
                cloned_observations.append(clone)
        multi["observations"].extend(cloned_observations)
        multi_d6 = multi["evidence_ledger"]["oncogenic_outcomes"]
        rows_by_arm = {row["arm_id"]: row for row in multi_d6["arm_accounting"]}
        rows_by_arm["arm-treated"].update({
            "enrolled": 4, "dosed": 4, "surviving": 2, "early_death": 2, "necropsied": 4, "excluded": 0,
        })
        rows_by_arm["arm-vehicle"].update({
            "enrolled": 4, "dosed": 0, "surviving": 4, "early_death": 0, "necropsied": 4, "excluded": 0,
        })
        source_rows = {(row["unit_id"], row["arm_id"]): row for row in multi_d6["units"]}
        for old_unit, new_unit in (("u1", "u7"), ("u2", "u8")):
            clone = copy.deepcopy(source_rows[(old_unit, "arm-treated")])
            clone["unit_id"] = new_unit
            multi_d6["units"].append(clone)
        for old_unit, new_unit in (("u3", "u9"), ("u4", "u10")):
            clone = copy.deepcopy(source_rows[(old_unit, "arm-vehicle")])
            clone["unit_id"] = new_unit
            multi_d6["units"].append(clone)
        self.assert_exact_blocked(
            multi, D6, ["missing_required_hazard_control"], "hazard-one-stratum-only"
        )

    def test_wave5_off_target_bound_conflict_and_washout_after_withdrawal_start(self):
        animal = animal_skin_document()
        document = copy.deepcopy(animal)
        endpoint_id = next(
            item["endpoint_id"] for item in document["endpoints"]
            if item["domain"] == D4 and item["role"] == "direct_off_target_sequence_outcome"
        )
        original = next(
            observation for observation in document["observations"]
            if observation["domain"] == D4 and observation["endpoint_id"] == endpoint_id
            and observation["arm_id"] == "arm-treated" and observation["unit_id"] == "u1"
            and observation["measurement_kind"] == "final_measurement"
        )
        conflicting = copy.deepcopy(original)
        conflicting["observation_id"] = "obs-zz-offtarget-bound-conflict"
        conflicting["callable_fraction"] = 0.50
        document["observations"].append(conflicting)
        self.assert_exact_blocked(
            document, D7, ["d7_conflicting_primary_final"], "off-target-primary-bound-conflict"
        )

        document = copy.deepcopy(measured_document())
        document["intervention_metadata"]["withdrawal"]["withdrawal_start_time"] = 90.0
        document["intervention_metadata"]["withdrawal"]["last_administration_time"] = 90.0
        for assessment in document["evidence_ledger"]["post_withdrawal_durability"]["schedule"]["required_assessments"]:
            if assessment["time"] == 84:
                assessment["time"] = 91
        for observation in document["observations"]:
            if observation["domain"] == D7 and observation["time"] == 84.0:
                observation["time"] = 91.0
        self.assert_exact_blocked(
            document, D7, ["washout_not_after_withdrawal_start"], "washout-before-withdrawal-start"
        )

    def test_wave5_clone_registry_provenance_blocks_d3_and_d7(self):
        report = assess_pigmentation_evidence_input(measured_document())
        self.assert_all_seven_pass(report, "clone-provenance-positive")
        self.assertEqual(
            report["domain_summaries"][D3]["clone_registry_provenance"][0],
            {
                "clone_id": "CLONE-1",
                "record_kind": "measured",
                "direct_empirical": True,
                "direct_measurement": True,
                "source_description": "TEST-ONLY synthetic measured-looking fixture; all values invented",
                "source_locator": "TEST-ONLY://pigmentation/human-skin",
            },
        )
        self.assertTrue(report["domain_summaries"][D7]["clone_registry_provenance"])
        for kind, expected_code, expected_status in (
            ("synthetic", "synthetic_clone_provenance", "synthetic_only"),
            ("derived", "inferred_clone_provenance", "inferred_only"),
            ("model", "inferred_clone_provenance", "inferred_only"),
        ):
            with self.subTest(kind=kind):
                document = copy.deepcopy(measured_document())
                document["clones"][0]["provenance"]["record_kind"] = kind
                report = assess_pigmentation_evidence_input(document)
                for domain in (D3, D7):
                    gate = self.assert_exact_blocked(document, domain, [expected_code], f"{kind}-{domain}")
                    self.assertEqual(gate["evidence_status"], expected_status)
                    self.assertTrue(gate["blocking_reasons"])
                self.assertEqual(
                    report["domain_summaries"][D3]["clone_registry_provenance"][0]["record_kind"], kind
                )
                self.assertEqual(
                    report["domain_summaries"][D7]["clone_registry_provenance"][0]["record_kind"], kind
                )
                self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        for field in ("direct_empirical", "direct_measurement"):
            with self.subTest(field=field):
                document = copy.deepcopy(measured_document())
                document["clones"][0][field] = False
                report = assess_pigmentation_evidence_input(document)
                for domain in (D3, D7):
                    gate = self.assert_exact_blocked(
                        document, domain, ["non_direct_clone_provenance"], f"nondirect-{field}-{domain}"
                    )
                    self.assertEqual(gate["evidence_status"], "inferred_only")
                    self.assertTrue(gate["blocking_reasons"])
                    self.assertFalse(
                        report["domain_summaries"][domain]["clone_registry_provenance"][0][field]
                    )
                self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])

    def test_clone_provenance_without_applicability_and_unused_declared_clones(self):
        nonclonal = variant_document(
            "skin", "human", meta_flags(), clonal_applicability=False, scope_suffix="nonclonal-clone-provenance"
        )
        unused_synthetic = copy.deepcopy(nonclonal)
        unused_synthetic["clones"] = copy.deepcopy(measured_document()["clones"])
        for clone in unused_synthetic["clones"]:
            clone["provenance"]["record_kind"] = "synthetic"
        report = assess_pigmentation_evidence_input(unused_synthetic)
        for domain in (D3, D7):
            gate = self.assert_exact_blocked(
                unused_synthetic, domain, ["synthetic_clone_provenance"], f"unused-synthetic-{domain}"
            )
            self.assertEqual(gate["evidence_status"], "synthetic_only")
            self.assertTrue(gate["blocking_reasons"])
            if domain == D3:
                self.assertFalse(report["domain_summaries"][D3]["clonal_applicability"])
            self.assertEqual(
                [item["record_kind"] for item in report["domain_summaries"][domain]["clone_registry_provenance"]],
                ["synthetic", "synthetic"],
            )
        self.assertNotIn("direct_labeled_clone_partition", report["domain_summaries"][D7]["required_role_ids"])
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])

        valid_unused = copy.deepcopy(nonclonal)
        valid_unused["clones"] = copy.deepcopy(measured_document()["clones"])
        valid_report = assess_pigmentation_evidence_input(valid_unused)
        self.assert_all_seven_pass(valid_report, "unused-valid-measured-clones")
        self.assertEqual(
            [item["record_kind"] for item in valid_report["domain_summaries"][D3]["clone_registry_provenance"]],
            ["measured", "measured"],
        )

        for kind, expected_code, expected_status in (
            ("synthetic", "synthetic_clone_provenance", "synthetic_only"),
            ("derived", "inferred_clone_provenance", "inferred_only"),
            ("model", "inferred_clone_provenance", "inferred_only"),
        ):
            with self.subTest(flag_false_required_clone_endpoints=kind):
                document = copy.deepcopy(measured_document())
                document["evidence_ledger"]["clonal_spatial_distribution"]["clonal_applicability"] = False
                for clone in document["clones"]:
                    clone["provenance"]["record_kind"] = kind
                report = assess_pigmentation_evidence_input(document)
                for domain in (D3, D7):
                    gate = self.assert_exact_blocked(
                        document,
                        domain,
                        [expected_code, "clonal_applicability_false_with_clone_evidence"],
                        f"flag-false-{kind}-{domain}",
                    )
                    self.assertEqual(gate["evidence_status"], expected_status)
                    self.assertTrue(gate["blocking_reasons"])
                self.assertFalse(report["domain_summaries"][D3]["clonal_applicability"])
                self.assertIn("direct_labeled_clone_partition", report["domain_summaries"][D7]["required_role_ids"])

        measured_flag_false = copy.deepcopy(measured_document())
        measured_flag_false["evidence_ledger"]["clonal_spatial_distribution"]["clonal_applicability"] = False
        for domain in (D3, D7):
            gate = self.assert_exact_blocked(
                measured_flag_false,
                domain,
                ["clonal_applicability_false_with_clone_evidence"],
                f"flag-false-measured-clones-{domain}",
            )
            self.assertEqual(gate["evidence_status"], "insufficient")
            self.assertTrue(gate["blocking_reasons"])

    def test_wave5_tissue_specimen_contexts_and_isolated_epigenetic_roles(self):
        for domain in (D2, D3, D4, D5, D6):
            with self.subTest(domain=domain):
                document = copy.deepcopy(measured_document())
                observation = next(item for item in document["observations"] if item["domain"] == domain)
                observation["specimen_context"] = "newly_grown_hair"
                gate = self.assert_exact_blocked(
                    document, domain, ["ineligible_tissue_specimen_context"], f"skin-newly-{domain}"
                )
                self.assertEqual(gate["evidence_status"], "insufficient")
        document = copy.deepcopy(measured_document())
        visible_endpoint = d7_endpoint_by_role(document, "direct_visible_color_skin")["endpoint_id"]
        next(
            item for item in document["observations"]
            if item["domain"] == D7 and item["endpoint_id"] == visible_endpoint
        )["specimen_context"] = "newly_grown_hair"
        self.assert_exact_blocked(
            document, D7, ["ineligible_visible_color_specimen_context"], "d7-skin-visible-newly-grown"
        )
        document = copy.deepcopy(human_iris_document())
        visible_endpoint = d7_endpoint_by_role(document, "direct_visible_color_iris")["endpoint_id"]
        next(
            item for item in document["observations"]
            if item["domain"] == D7 and item["endpoint_id"] == visible_endpoint
        )["specimen_context"] = "fresh_tissue_from_target_site"
        self.assert_exact_blocked(
            document, D7, ["ineligible_visible_color_specimen_context"], "d7-iris-visible-fresh"
        )

        epi_only = variant_document(
            "skin", "human", meta_flags(epigenetic_or_transcriptional_editing=True),
            clonal_applicability=True, scope_suffix="epi-only-wave5",
        )
        report = assess_pigmentation_evidence_input(epi_only)
        self.assert_all_seven_pass(report, "epi-only")
        self.assertEqual(
            set(report["domain_summaries"][D4]["required_role_ids"]),
            {
                "direct_dna_damage", "direct_mutation_burden", "direct_copy_number_or_karyotype",
                "direct_chromatin_accessibility", "direct_heterochromatin_integrity",
                "direct_locus_specific_chromatin_off_target", "direct_repeat_heterochromatin_off_target",
            },
        )
        for role in ("direct_locus_specific_chromatin_off_target", "direct_repeat_heterochromatin_off_target"):
            with self.subTest(epi_only_removal=role):
                document = copy.deepcopy(epi_only)
                endpoint_id = next(
                    item["endpoint_id"] for item in document["endpoints"]
                    if item["domain"] == D4 and item["role"] == role
                )
                document["evidence_ledger"]["genomic_chromatin_safety"]["required_endpoint_ids"].remove(endpoint_id)
                self.assert_exact_blocked(document, D4, ["missing_required_domain_role"], f"epi-only-{role}")

        epi_seq = variant_document(
            "skin", "human",
            meta_flags(epigenetic_or_transcriptional_editing=True, sequence_modifying_editor_used=True),
            clonal_applicability=True, scope_suffix="epi-seq-wave5",
        )
        report = assess_pigmentation_evidence_input(epi_seq)
        self.assert_all_seven_pass(report, "epi-seq")
        self.assertEqual(
            set(report["domain_summaries"][D4]["required_role_ids"]),
            {
                "direct_dna_damage", "direct_mutation_burden", "direct_copy_number_or_karyotype",
                "direct_chromatin_accessibility", "direct_heterochromatin_integrity",
                "direct_locus_specific_chromatin_off_target", "direct_repeat_heterochromatin_off_target",
                "direct_on_target_sequence_outcome", "direct_off_target_sequence_outcome",
                "direct_tp53_or_oncogene_clonal_selection",
            },
        )
        for role in ("direct_on_target_sequence_outcome", "direct_off_target_sequence_outcome"):
            with self.subTest(epi_seq_removal=role):
                document = copy.deepcopy(epi_seq)
                endpoint_id = next(
                    item["endpoint_id"] for item in document["endpoints"]
                    if item["domain"] == D4 and item["role"] == role
                )
                document["evidence_ledger"]["genomic_chromatin_safety"]["required_endpoint_ids"].remove(endpoint_id)
                self.assert_exact_blocked(document, D4, ["missing_required_domain_role"], f"epi-seq-{role}")


if __name__ == "__main__":
    unittest.main()
