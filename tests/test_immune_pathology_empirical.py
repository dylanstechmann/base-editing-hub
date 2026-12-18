import copy
import io
import json
import socket
import tempfile
import tracemalloc
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal, Inexact, Rounded, localcontext
from pathlib import Path
from unittest import mock

from baseevidence import cli as cli_module
from baseevidence import immune_pathology_empirical as empirical
from baseevidence.cli import main
from baseevidence.immune_pathology_empirical import (
    D1,
    D2,
    D3,
    D4,
    D5,
    D6,
    EMPIRICAL_DOMAINS,
    INPUT_SCHEMA_ID,
    SCHEMA_ID,
    assess_immune_pathology_empirical_input,
    encode_immune_pathology_empirical,
    load_immune_pathology_empirical_input,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_PATH = REPO_ROOT / "examples" / "immune_pathology_empirical_demo.json"


def provenance(kind="measured"):
    return {
        "record_kind": kind,
        "source_description": f"TEST-ONLY wholly invented declared {kind} provenance; not biological evidence.",
        "source_locator": f"TEST-ONLY://invented/immune-pathology/{kind}",
    }


def encoded(document):
    return empirical._canonical_json(document) + b"\n"


def _review(status, *, independent=False, blinded=False, site_specific=False):
    return {
        "status": status, "independent": independent, "blinded": blinded, "site_specific": site_specific,
        "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
        "description": "TEST-ONLY invented structured review declaration; unverified and not biological evidence.",
    }


def _requirement(requirement_id, domain, role, schedule, *, antigen=None, matrix="TEST-matrix-clinical",
                 cell_type=None, organ=None, outcome=None, isotype=None, cutpoint=None,
                 mode="clinical", mirror=None):
    return {
        "requirement_id": requirement_id, "domain": domain, "role": role, "antigen_id": antigen,
        "matrix_id": matrix, "cell_type": cell_type, "organ_id": organ, "outcome_kind": outcome or role,
        "isotype": isotype, "assay_cutpoint": cutpoint,
        "native_unit": f"TEST-native-{role}-unit", "collection_mode": mode, "schedule": schedule,
        "prespecified": True, "mirrors_requirement_id": mirror,
        "description": "TEST-ONLY prespecified native requirement; wholly invented, no study or biological result exists.",
    }


def measured_document(model_class="animal"):
    """Wholly invented TEST-ONLY measured-looking positive control; never biological evidence."""
    if model_class not in ("human", "animal"):
        raise ValueError(model_class)
    graft = model_class == "human"
    antigen_roles = ["editor", "payload", "graft"] if graft else ["editor", "vector", "payload"]
    control_kinds = ["vehicle", "editor_null", "unmodified_graft" if graft else "vector_only"]
    arm_specs = [("treated", "treated", None), *[(kind, "comparator", kind) for kind in control_kinds]]
    units = []
    arms = []
    unit_rows = {}
    for arm_code, role, control_kind in arm_specs:
        arm_id = f"TEST-arm-{arm_code}"
        suffixes = ["core1", "core2"] + ([] if model_class == "human" else ["term1", "term2"])
        unit_ids = [f"TEST-{arm_code}-{suffix}" for suffix in suffixes]
        for suffix, unit_id in zip(suffixes, unit_ids, strict=True):
            cohort_id = f"TEST-cohort-{arm_code}-{'terminal' if suffix.startswith('term') else 'core'}"
            units.append({
                "unit_id": unit_id, "stratum_id": "TEST-stratum", "cohort_id": cohort_id,
                "provenance": provenance(),
                "description": "TEST-ONLY one independently allocated invented organism/recipient; technical artifacts never increase n.",
            })
            animal = model_class == "animal"
            terminal_time = (11 if suffix.startswith("term") else 20) if animal else None
            row = {
                "unit_id": unit_id, "arm_id": arm_id, "dosed": True, "early_death": False,
                "withdrawn_or_lost": False, "excluded": False, "unknown_disposition": False,
                "terminal_cohort_id": cohort_id if animal else None,
                "terminal_time": terminal_time, "terminal_prescheduled": True if animal else None,
                "necropsied": True if animal else None,
                "reason": None,
                "pathology_review": _review("measured" if animal else "not_applicable", blinded=animal, site_specific=animal),
                "clinical_surveillance": _review("measured"),
                "cause_adjudication": _review("adjudicated"),
                "specialty_adjudication": _review(
                    "not_applicable" if animal else "adjudicated", independent=model_class == "human",
                ),
            }
            unit_rows[(unit_id, arm_id)] = row
        formulation = "TEST-formulation" if control_kind is None else f"TEST-{control_kind}-formulation"
        graft_id = "TEST-graft" if control_kind is None and graft else ("TEST-unmodified-graft" if control_kind == "unmodified_graft" else None)
        arms.append({
            "arm_id": arm_id, "role": role, "control_kind": control_kind,
            "formulation_id": None if control_kind == "unmodified_graft" else formulation,
            "graft_id": graft_id, "route_id": "TEST-route", "site_id": "TEST-target-site",
            "regimen_id": "TEST-regimen", "unit_ids": unit_ids,
            "description": "TEST-ONLY independently allocated treated or required matched control arm with equivalent schedule/QC.",
        })
    antigens = [
        {
            "antigen_id": f"TEST-antigen-{role}", "role": role, "pre_existing_reactivity_applicable": True,
            "description": f"TEST-ONLY declared {role} antigen; binding and neutralization remain separate.",
        }
        for role in antigen_roles
    ]
    organ_ids = [
        "TEST-organ-systemic", "TEST-organ-target", "TEST-organ-kidney", "TEST-organ-vasculature",
        "TEST-organ-eye", "TEST-organ-skin",
    ] + (["TEST-organ-graft"] if graft else [])
    if model_class == "animal":
        organ_ids.extend(["TEST-organ-marrow", "TEST-organ-spleen", "TEST-organ-thymus", "TEST-organ-draining-node"])
    matrix_ids = {
        "clinical", "serum", "blood", "cells", "marrow", "spleen", "thymus", "draining-node",
        "systemic", "target", "kidney", "vasculature", "eye", "skin", "graft",
    }
    matrices = [
        {
            "matrix_id": f"TEST-matrix-{kind}", "kind": kind,
            "site_id": "TEST-target-site" if kind == "target" else None,
            "organ_id": f"TEST-organ-{kind}" if kind in {
                "marrow", "spleen", "thymus", "draining-node", "systemic", "target",
                "kidney", "vasculature", "eye", "skin", "graft",
            } else None,
            "description": "TEST-ONLY native matrix identity retained separately; no cross-matrix pooling.",
        }
        for kind in sorted(matrix_ids)
    ]
    requirements = []
    for role in sorted(empirical.D1_CLINICAL_ROLES):
        requirements.append(_requirement(f"TEST-req-d1-{role}", D1, role, [0, 1, 5]))
    for role in sorted(empirical.D1_NATIVE_ROLES):
        requirements.append(_requirement(
            f"TEST-req-d1-{role}", D1, role, [0, 1, 5], matrix="TEST-matrix-serum", mode="longitudinal",
        ))
    for role_name in antigen_roles:
        antigen = f"TEST-antigen-{role_name}"
        for role in sorted(empirical.D2_ROLES):
            requirements.append(_requirement(
                f"TEST-req-d2-{role}-{role_name}", D2, role, [0, 1, 5], antigen=antigen,
                matrix="TEST-matrix-serum", isotype="TEST-native-IgG-isotype",
                cutpoint="TEST-native-assay-cutpoint-1.0", mode="longitudinal",
            ))
        requirements.append(_requirement(
            f"TEST-req-d3-cellular-{role_name}", D3, empirical.D3_DIRECT_ROLE, [0, 1, 5], antigen=antigen,
            matrix="TEST-matrix-cells", cell_type="TEST-native-T-cell", mode="ex_vivo_proxy",
        ))
    if graft:
        requirements.extend([
            _requirement("TEST-req-d3-alloreactivity", D3, "alloreactivity", [0, 1, 5], antigen="TEST-antigen-graft",
                         matrix="TEST-matrix-cells", cell_type="TEST-native-alloreactive-T-cell", mode="ex_vivo_proxy"),
            _requirement("TEST-req-d3-graft-clinical", D3, "graft_rejection_clinical", [0, 1, 5], organ="TEST-organ-graft"),
            _requirement("TEST-req-d3-graft-function", D3, "graft_rejection_functional", [0, 1, 5], organ="TEST-organ-graft"),
        ])
    for role in sorted(empirical.D4_CIRCULATING_ROLES):
        requirements.append(_requirement(
            f"TEST-req-d4-{role}", D4, role, [0, 1, 5], matrix="TEST-matrix-blood", mode="longitudinal",
        ))
    if model_class == "animal":
        for role, matrix in (
            ("marrow_cellularity", "marrow"), ("spleen_cellularity", "spleen"),
            ("thymus_cellularity", "thymus"), ("draining_node_cellularity", "draining-node"),
        ):
            requirements.append(_requirement(
                f"TEST-req-d4-{role}", D4, role, [11, 20], matrix=f"TEST-matrix-{matrix}",
                organ=f"TEST-organ-{matrix}", mode="terminal",
            ))
    pathology_scopes = [
        ("hypersensitivity", "systemic"), ("autoimmunity", "target"),
        ("immune_complex_disease", "kidney"), ("vasculitis", "vasculature"),
        ("ocular_skin_immune_injury", "eye"), ("ocular_skin_immune_injury", "skin"),
        ("target_organ_immune_injury", "target"),
    ] + ([("graft_pathology", "graft")] if graft else [])
    for role, organ in pathology_scopes:
        requirements.append(_requirement(
            f"TEST-req-d5-{role}-{organ}-clinical", D5, role, [0, 1, 5, 11, 20],
            matrix="TEST-matrix-clinical", organ=f"TEST-organ-{organ}", mode="clinical",
        ))
        if model_class == "animal":
            requirements.append(_requirement(
                f"TEST-req-d5-{role}-{organ}-terminal", D5, role, [11, 20],
                matrix=f"TEST-matrix-{organ}", organ=f"TEST-organ-{organ}", mode="terminal",
            ))
    primary_requirements = list(requirements)
    for source in primary_requirements:
        mirror = copy.deepcopy(source)
        mirror.update(
            requirement_id=f"TEST-req-d6-mirror-{source['requirement_id']}", domain=D6,
            schedule=[11, 20], mirrors_requirement_id=source["requirement_id"],
            description="TEST-ONLY late native mirror preserving every source antigen/endpoint/outcome/organ/assay scope.",
        )
        requirements.append(mirror)
    requirements.append(_requirement(
        "TEST-req-d6-rechallenge", D6, "rechallenge_outcome", [11, 20], organ="TEST-organ-target",
    ))

    assays = []
    qc_records = []
    for requirement in requirements:
        kind, quantitative = empirical._expected_assay(requirement)
        assay_id = f"TEST-assay-{requirement['requirement_id']}"
        assay = {
            "assay_id": assay_id, "domain": requirement["domain"], "kind": kind,
            "quantitative": quantitative, "matrix_appropriate": True, "provenance": provenance(),
            "direct_empirical": True, "direct_measurement": True,
            "description": "TEST-ONLY declared native assay; wholly invented and unverified.",
        }
        assays.append(assay)
        for component in empirical._required_qc_components(assay, requirement):
            qc_records.append({
                "qc_id": f"TEST-qc-{requirement['requirement_id']}-{component}", "assay_id": assay_id,
                "antigen_id": requirement["antigen_id"], "matrix_id": requirement["matrix_id"],
                "cell_type": requirement["cell_type"], "component": component, "status": "passed",
                "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
                "description": "TEST-ONLY declared passing exact assay/antigen/matrix/cell/component QC.",
            })
    administration_records = []
    for (unit_id, arm_id), row in unit_rows.items():
        for kind, time in (("primary", 1), ("primary", 5), ("rechallenge", 10)):
            administration_records.append({
                "administration_id": f"TEST-admin-{arm_id}-{unit_id}-{kind}-{time}",
                "unit_id": unit_id, "arm_id": arm_id, "administration_kind": kind,
                "scheduled_time": time, "actual_time": time, "status": "measured", "status_reason": None,
                "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
                "description": "TEST-ONLY exact administration/rechallenge timing declaration; not exposure or host response evidence.",
            })
    observations = []
    for requirement in requirements:
        assay_id = f"TEST-assay-{requirement['requirement_id']}"
        quantitative = next(item["quantitative"] for item in assays if item["assay_id"] == assay_id)
        for (unit_id, arm_id), row in unit_rows.items():
            terminal = row["terminal_time"]
            if requirement["collection_mode"] == "terminal":
                times = [terminal] if terminal in requirement["schedule"] else []
            else:
                times = [time for time in requirement["schedule"] if terminal is None or time <= terminal]
            for time in times:
                observation_id = f"TEST-obs-{requirement['requirement_id']}-{arm_id}-{unit_id}-{time}"
                source_context = {
                    "terminal": "terminal", "clinical": "clinical", "ex_vivo_proxy": "ex_vivo",
                }.get(requirement["collection_mode"], "organism_sample")
                stimulation = {
                    empirical.D3_DIRECT_ROLE: "antigen_specific", "alloreactivity": "antigen_specific",
                    "ex_vivo_cytolysis": "antigen_specific", "polyclonal_stimulation": "polyclonal",
                    "bulk_cytokine": "bulk",
                }.get(requirement["role"], "not_applicable")
                observations.append({
                    "observation_id": observation_id, "domain": requirement["domain"],
                    "requirement_id": requirement["requirement_id"], "assay_id": assay_id,
                    "unit_id": unit_id, "arm_id": arm_id, "collection_mode": requirement["collection_mode"],
                    "scheduled_time": time, "actual_time": time, "status": "measured", "status_reason": None,
                    "detection_status": "positive", "provenance": provenance(),
                    "direct_empirical": True, "direct_measurement": True,
                    "native_value": Decimal("1.25") if quantitative else "TEST-ONLY measured positive native finding; observation only, not safety or harm.",
                    "native_unit": requirement["native_unit"],
                    "lod": Decimal("0.01") if quantitative else None,
                    "loq": Decimal("0.05") if quantitative else None,
                    "isotype": requirement["isotype"], "matrix_id": requirement["matrix_id"],
                    "cell_type": requirement["cell_type"], "stimulation_specificity": stimulation,
                    "within_organism_linkage_id": unit_id if requirement["domain"] == D3 else None,
                    "source_context": source_context, "technical_artifact_kind": "technical_replicate",
                    "technical_artifact_count": 1,
                    "description": "TEST-ONLY wholly invented real-looking measured positive immune finding; research-completeness fixture only, never biological evidence or automatic harm.",
                })
    ledger = {}
    all_unit_ids = sorted({unit_id for unit_id, _ in unit_rows})
    for domain in EMPIRICAL_DOMAINS:
        key = empirical.DOMAIN_LEDGER_KEYS[domain]
        rows = []
        for (unit_id, arm_id), source_row in unit_rows.items():
            row = copy.deepcopy(source_row)
            if domain != D5 and not (domain == D6 and model_class == "animal"):
                for field in ("pathology_review", "clinical_surveillance", "cause_adjudication", "specialty_adjudication"):
                    del row[field]
            rows.append(row)
        entry = {
            "status": "sufficient_for_research_evidence", "provenance": provenance(),
            "design": {"mode": "parallel_independent", "description": "TEST-ONLY disjoint independently allocated matched arms/strata."},
            "treated_arm_ids": ["TEST-arm-treated"],
            "comparator_arm_ids": [f"TEST-arm-{kind}" for kind in control_kinds],
            "required_requirement_ids": [item["requirement_id"] for item in requirements if item["domain"] == domain],
            "requirements_prespecified": True, "declared_common_completer_unit_ids": all_unit_ids,
            "units": rows, "limitations": "TEST-ONLY native domain accounting; no immune-risk, safety, efficacy, incidence, or readiness inference.",
        }
        if domain == D6:
            entry.update(last_administration_time=10, cessation_time=10, final_horizon=20)
        ledger[key] = entry
    return {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": f"TEST-ONLY-DECLARED-MEASURED-{model_class}-IMMUNE-PATHOLOGY-UNVERIFIED",
        "scope_id": f"TEST-ONLY-{model_class}-single-immune-pathology-scope",
        "species_id": f"TEST-ONLY-invented-{model_class}-species", "model_class": model_class,
        "intervention": {
            "intervention_id": "TEST-intervention", "formulation_id": "TEST-formulation",
            "graft_id": "TEST-graft" if graft else None,
            "graft_organ_id": "TEST-organ-graft" if graft else None,
            "delivery_kind": "cell_or_tissue" if graft else "non_graft",
            "editor_used": True, "vector_used": not graft, "payload_used": True,
            "description": "TEST-ONLY wholly invented intervention/formulation or graft identity.",
        },
        "administration_route": {"route_id": "TEST-route", "description": "TEST-ONLY one native route; matched route controls required."},
        "target_site": {"site_id": "TEST-target-site", "organ_id": "TEST-organ-target", "description": "TEST-ONLY one native target site."},
        "time_unit": "TEST-native-time-unit",
        "research_scope": {
            "description": "TEST-ONLY declared human/animal immune-pathology research scope; no clinical claim.",
            "required_control_kinds": control_kinds, "required_organ_ids": organ_ids,
            "clinical_tissue_applicable": False, "clinical_tissue_justification": None,
            "rationale": "TEST-ONLY human scope uses clinical surveillance/adjudication without fabricating biopsies; animal scope uses prescheduled independent necropsy cohorts.",
        },
        "regimen": {
            "regimen_id": "TEST-regimen", "design": "repeat_dose", "administration_times": [1, 5],
            "rechallenge_applicable": True, "rechallenge_time": 10,
            "rationale": "TEST-ONLY repeated primary administrations plus declared rechallenge and exact late follow-up.",
        },
        "provenance": provenance(), "strata": [{
            "stratum_id": "TEST-stratum", "species_id": f"TEST-ONLY-invented-{model_class}-species",
            "sex": "TEST-sex", "strain_id": "TEST-strain", "age_cohort": "TEST-age",
            "disease_model_class": "TEST-disease-model", "baseline_serostatus": "TEST-baseline-serostatus",
            "graft_relationship": "TEST-graft-relationship" if graft else "TEST-not-applicable-graft-relationship",
            "description": "TEST-ONLY matched species/sex/strain/age/disease/baseline/graft stratum.",
        }],
        "independent_units": units, "arms": arms, "antigens": antigens, "matrices": matrices,
        "requirements": requirements, "assays": assays, "qc_records": qc_records,
        "administration_records": administration_records, "observations": observations,
        "evidence_ledger": ledger,
        "limitations": "TEST-ONLY wholly invented measured-looking fixture. Measured labels are unverified and no real organism, assay, clinical finding, pathology, or biological evidence exists.",
    }


def remove_requirements(document, predicate):
    source_ids = {item["requirement_id"] for item in document["requirements"] if predicate(item)}
    removed = set(source_ids)
    changed = True
    while changed:
        changed = False
        for item in document["requirements"]:
            if item["mirrors_requirement_id"] in removed and item["requirement_id"] not in removed:
                removed.add(item["requirement_id"])
                changed = True
    assay_ids = {f"TEST-assay-{requirement_id}" for requirement_id in removed}
    document["requirements"] = [item for item in document["requirements"] if item["requirement_id"] not in removed]
    document["assays"] = [item for item in document["assays"] if item["assay_id"] not in assay_ids]
    document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] not in assay_ids]
    document["observations"] = [item for item in document["observations"] if item["requirement_id"] not in removed]
    for entry in document["evidence_ledger"].values():
        entry["required_requirement_ids"] = [item for item in entry["required_requirement_ids"] if item not in removed]
    return removed


def drop_arm(document, arm_id):
    unit_ids = next(item["unit_ids"] for item in document["arms"] if item["arm_id"] == arm_id)
    unit_id_set = set(unit_ids)
    document["arms"] = [item for item in document["arms"] if item["arm_id"] != arm_id]
    document["independent_units"] = [item for item in document["independent_units"] if item["unit_id"] not in unit_id_set]
    document["administration_records"] = [item for item in document["administration_records"] if item["arm_id"] != arm_id]
    document["observations"] = [item for item in document["observations"] if item["arm_id"] != arm_id]
    control_kind = arm_id.removeprefix("TEST-arm-")
    document["research_scope"]["required_control_kinds"] = [
        item for item in document["research_scope"]["required_control_kinds"] if item != control_kind
    ]
    for entry in document["evidence_ledger"].values():
        entry["comparator_arm_ids"] = [item for item in entry["comparator_arm_ids"] if item != arm_id]
        entry["treated_arm_ids"] = [item for item in entry["treated_arm_ids"] if item != arm_id]
        entry["units"] = [item for item in entry["units"] if item["arm_id"] != arm_id]
        entry["declared_common_completer_unit_ids"] = [
            item for item in entry["declared_common_completer_unit_ids"] if item not in unit_id_set
        ]


def two_stratum_human_document():
    """Wholly invented complete n=2 scopes with controls split across two strata."""
    document = measured_document("human")
    stratum_b = copy.deepcopy(document["strata"][0])
    stratum_b.update(stratum_id="TEST-stratum-B", age_cohort="TEST-age-B")
    document["strata"].append(stratum_b)
    original_treated_units = [item for item in document["independent_units"] if "TEST-treated-" in item["unit_id"]]
    cloned_units = []
    for unit in original_treated_units:
        clone = copy.deepcopy(unit)
        clone.update(
            unit_id=unit["unit_id"] + "-B", cohort_id=unit["cohort_id"] + "-B",
            stratum_id="TEST-stratum-B",
        )
        cloned_units.append(clone)
    document["independent_units"].extend(cloned_units)
    treated_arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-treated")
    treated_arm["unit_ids"].extend(item["unit_id"] for item in cloned_units)
    for entry in document["evidence_ledger"].values():
        entry["declared_common_completer_unit_ids"] = list(entry["declared_common_completer_unit_ids"])
    for unit in document["independent_units"]:
        if unit["unit_id"].startswith(("TEST-editor_null-", "TEST-unmodified_graft-")):
            unit["stratum_id"] = "TEST-stratum-B"
    for unit in cloned_units:
        old_id = unit["unit_id"][:-2]
        new_id = unit["unit_id"]
        administration_clones = []
        for record in document["administration_records"]:
            if record["unit_id"] == old_id:
                clone = copy.deepcopy(record)
                clone.update(administration_id=record["administration_id"] + "-B", unit_id=new_id)
                administration_clones.append(clone)
        document["administration_records"].extend(administration_clones)
        observation_clones = []
        for observation in document["observations"]:
            if observation["unit_id"] == old_id:
                clone = copy.deepcopy(observation)
                clone.update(observation_id=observation["observation_id"] + "-B", unit_id=new_id)
                if clone["within_organism_linkage_id"] is not None:
                    clone["within_organism_linkage_id"] = new_id
                observation_clones.append(clone)
        document["observations"].extend(observation_clones)
        for entry in document["evidence_ledger"].values():
            row_template = next(row for row in entry["units"] if row["unit_id"] == old_id)
            row_clone = copy.deepcopy(row_template)
            row_clone.update(unit_id=new_id, terminal_cohort_id=None)
            entry["units"].append(row_clone)
            entry["declared_common_completer_unit_ids"].append(new_id)
    return document


def coherent_matrix_relabel(document, source_requirement_id, matrix_id):
    source = next(item for item in document["requirements"] if item["requirement_id"] == source_requirement_id)
    mirror = next(item for item in document["requirements"] if item["mirrors_requirement_id"] == source_requirement_id)
    requirement_ids = {source_requirement_id, mirror["requirement_id"]}
    assay_ids = set()
    for requirement in (source, mirror):
        requirement["matrix_id"] = matrix_id
        assay_ids.add(f"TEST-assay-{requirement['requirement_id']}")
    for observation in document["observations"]:
        if observation["requirement_id"] in requirement_ids:
            observation["matrix_id"] = matrix_id
    for qc in document["qc_records"]:
        if qc["assay_id"] in assay_ids:
            qc["matrix_id"] = matrix_id


def add_human_clinical_d4(document, *, justified=True):
    """Add wholly invented clinically obtained marrow D4 plus exact D6 mirror and clinical review."""
    animal = measured_document("animal")
    primary = copy.deepcopy(next(item for item in animal["requirements"] if item["requirement_id"] == "TEST-req-d4-marrow_cellularity"))
    primary.update(collection_mode="clinical", schedule=[Decimal(0), Decimal(1), Decimal(5)])
    mirror = copy.deepcopy(primary)
    mirror.update(
        requirement_id="TEST-req-d6-mirror-TEST-req-d4-marrow_cellularity", domain=D6,
        schedule=[Decimal(11), Decimal(20)], mirrors_requirement_id=primary["requirement_id"],
    )
    document["requirements"].extend([primary, mirror])
    document["research_scope"]["required_organ_ids"].append("TEST-organ-marrow")
    document["research_scope"].update(
        clinical_tissue_applicable=justified,
        clinical_tissue_justification=(
            "TEST-ONLY clinically obtained marrow with site-specific clinical review; no research biopsy or necropsy."
            if justified else None
        ),
    )
    for requirement, schedule in ((primary, [Decimal(0), Decimal(1), Decimal(5)]), (mirror, [Decimal(11), Decimal(20)])):
        assay_id = f"TEST-assay-{requirement['requirement_id']}"
        assay = copy.deepcopy(next(item for item in animal["assays"] if item["assay_id"] == assay_id))
        assay["domain"] = requirement["domain"]
        document["assays"].append(assay)
        document["qc_records"].extend(copy.deepcopy([
            item for item in animal["qc_records"] if item["assay_id"] == assay_id
        ]))
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[requirement["domain"]]]["required_requirement_ids"].append(
            requirement["requirement_id"]
        )
        template = next(
            item for item in animal["observations"]
            if item["requirement_id"] == requirement["requirement_id"] and item["scheduled_time"] == 20
        )
        for unit in document["independent_units"]:
            for arm in document["arms"]:
                if unit["unit_id"] not in arm["unit_ids"]:
                    continue
                for time in schedule:
                    observation = copy.deepcopy(template)
                    observation.update(
                        observation_id=f"TEST-human-clinical-mode-{requirement['requirement_id']}-{arm['arm_id']}-{unit['unit_id']}-{time}",
                        unit_id=unit["unit_id"], arm_id=arm["arm_id"], scheduled_time=time, actual_time=time,
                        collection_mode="clinical", source_context="clinical",
                        description="TEST-ONLY clinically obtained human marrow; no research necropsy or terminal cohort.",
                    )
                    document["observations"].append(observation)
    for domain in (D4, D6):
        for row in document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[domain]]["units"]:
            row.update(
                pathology_review=_review("measured", site_specific=True),
                clinical_surveillance=_review("measured"),
                cause_adjudication=_review("not_applicable"),
                specialty_adjudication=_review("not_applicable"),
            )
    return document


def terminal_scope_probe_document():
    document = measured_document("animal")
    stratum = copy.deepcopy(document["strata"][0])
    stratum["stratum_id"] = "TEST-probe-stratum"
    unit = copy.deepcopy(document["independent_units"][0])
    unit.update(unit_id="TEST-probe-unit", stratum_id="TEST-probe-stratum", cohort_id="TEST-probe-cohort")
    arm = copy.deepcopy(next(item for item in document["arms"] if item["role"] == "comparator"))
    arm.update(arm_id="TEST-probe-arm", role="comparator", control_kind="vehicle", unit_ids=["TEST-probe-unit"])
    requirement = copy.deepcopy(next(
        item for item in document["requirements"] if item["domain"] == D4 and item["collection_mode"] == "terminal"
    ))
    requirement.update(requirement_id="TEST-probe-terminal-requirement", schedule=[Decimal(1000), Decimal(1001)])
    row = copy.deepcopy(document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D4]]["units"][0])
    row.update(
        unit_id="TEST-probe-unit", arm_id="TEST-probe-arm", terminal_cohort_id="TEST-probe-cohort",
        terminal_time=Decimal(1), terminal_prescheduled=True,
    )
    document.update(
        strata=[stratum], independent_units=[unit], arms=[arm], antigens=[], requirements=[requirement],
        assays=[], qc_records=[], administration_records=[], observations=[],
    )
    document["research_scope"]["required_control_kinds"] = ["vehicle"]
    for domain, key in empirical.DOMAIN_LEDGER_KEYS.items():
        entry = document["evidence_ledger"][key]
        entry.update(
            treated_arm_ids=[], comparator_arm_ids=["TEST-probe-arm"] if domain == D4 else [],
            required_requirement_ids=["TEST-probe-terminal-requirement"] if domain == D4 else [],
            declared_common_completer_unit_ids=[], units=[row] if domain == D4 else [],
        )
    return document


def single_exposure_document(model="animal"):
    document = measured_document(model)
    document["regimen"].update(
        design="single_exposure", administration_times=[1], rechallenge_applicable=False, rechallenge_time=None,
        rationale="TEST-ONLY coherent single primary exposure; rechallenge not_applicable while late follow-up remains mandatory.",
    )
    document["administration_records"] = [
        item for item in document["administration_records"]
        if item["administration_kind"] == "primary" and item["scheduled_time"] == 1
    ]
    for item in document["requirements"]:
        if item["domain"] in (D1, D2, D3, D4) or (item["domain"] == D5 and item["collection_mode"] == "clinical"):
            item["schedule"] = [time for time in item["schedule"] if time != 5]
    document["observations"] = [
        item for item in document["observations"]
        if not (item["domain"] in (D1, D2, D3, D4, D5) and item["scheduled_time"] == 5)
    ]
    remove_requirements(document, lambda item: item["role"] == "rechallenge_outcome")
    document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D6]].update(
        last_administration_time=1, cessation_time=1, final_horizon=20,
    )
    return document


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [reverse_arrays(item) for item in reversed(value)]
    return value


class ImmunePathologyEmpiricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_documents = {model: measured_document(model) for model in ("human", "animal")}

    def document(self, model="animal"):
        return copy.deepcopy(self.base_documents[model])

    def assert_complete(self, document, label="valid"):
        report = assess_immune_pathology_empirical_input(document)
        self.assertTrue(report["research_completeness"]["gate_passed_for_research_evidence"], report["research_completeness"]["blocking_reasons"][:30])
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review", label)
        self.assertTrue(all(gate["gate_passed_for_research_evidence"] for gate in report["evidence_gates"].values()))
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        self.assertTrue(all(value["claim_supported"] is False for value in report["biological_and_clinical_claim_gates"].values()))
        return report

    def assert_blocked(self, document, domain, *codes):
        report = assess_immune_pathology_empirical_input(document)
        gate = report["evidence_gates"][domain]
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        for code in codes:
            self.assertIn(code, gate["blocking_codes"], gate["blocking_reasons"][:30])
        self.assertNotEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        return report

    def test_wholly_invented_human_and_animal_measured_positive_controls(self):
        for model in ("human", "animal"):
            with self.subTest(model=model):
                document = self.document(model)
                report = self.assert_complete(document, model)
                self.assertEqual(report["analysis_kind"], empirical.ANALYSIS_KIND)
                self.assertEqual(set(report["evidence_gates"]), set(EMPIRICAL_DOMAINS))
                self.assertTrue(report["domain_summaries"][D1]["positive_detection_observation_ids"])
                self.assertTrue(report["domain_summaries"][D5]["positive_detection_observation_ids"])
                all_units = {item["unit_id"] for item in document["independent_units"]}
                core_units = {unit_id for unit_id in all_units if "-core" in unit_id}
                self.assertEqual(set(report["domain_summaries"][D6]["baseline_completer_unit_ids"]), all_units)
                self.assertEqual(set(report["domain_summaries"][D6]["final_completer_unit_ids"]), core_units)
                self.assertEqual(set(report["domain_summaries"][D6]["post_cessation_completer_unit_ids"]), all_units)
                self.assertFalse(report["readiness"]["immune_safety_established"])
                self.assertFalse(report["readiness"]["clinical_ready"])

    def test_demo_is_synthetic_empty_failing_and_not_assessed(self):
        self.assertTrue(EXAMPLE_PATH.is_file())
        document = load_immune_pathology_empirical_input(EXAMPLE_PATH)
        self.assertEqual(document["provenance"]["record_kind"], "synthetic")
        self.assertIn("SYNTHETIC-TEST-ONLY", document["dataset_id"])
        self.assertEqual(document["observations"], [])
        report = assess_immune_pathology_empirical_input(document)
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")
        self.assertTrue(all(gate["evidence_status"] == "not_assessed" for gate in report["evidence_gates"].values()))

    def test_measured_negative_findings_remain_visible_not_safety(self):
        document = self.document("human")
        for observation in document["observations"]:
            observation["detection_status"] = "negative"
            if isinstance(observation["native_value"], Decimal):
                observation["native_value"] = Decimal(0)
            else:
                observation["native_value"] = "TEST-ONLY measured negative native finding; not proof of absence, safety, or tolerance."
        report = self.assert_complete(document, "measured-negative")
        self.assertTrue(report["domain_summaries"][D2]["negative_detection_observation_ids"])
        self.assertFalse(report["readiness"]["immunological_inertness_established"])
        self.assertFalse(report["inference_boundaries"]["safety_or_tolerability_inferred"])

    def test_binding_neutralizing_and_each_antigen_are_separate_subgates(self):
        document = self.document("animal")
        target = next(item for item in document["requirements"] if item["domain"] == D2 and item["role"] == "neutralizing_antibody" and item["antigen_id"] == "TEST-antigen-editor")
        document["observations"] = [
            item for item in document["observations"]
            if not (item["requirement_id"] == target["requirement_id"] and item["arm_id"] == "TEST-arm-treated")
        ]
        report = self.assert_blocked(document, D2, "missing_required_observation", "insufficient_independent_units")
        self.assertTrue(any("binding_antibody" in item for item in report["domain_summaries"][D2]["positive_detection_observation_ids"]))
        document = self.document("animal")
        neutralizing = next(item for item in document["requirements"] if item["domain"] == D2 and item["role"] == "neutralizing_antibody" and item["antigen_id"] == "TEST-antigen-vector")
        neutralizing["antigen_id"] = "TEST-antigen-editor"
        self.assert_blocked(document, D2, "antigen_humoral_subgate_missing")

    def test_matrix_isotype_cutpoint_and_qc_bind_exactly(self):
        for component in ("cutpoint", "matrix", "positive_controls", "negative_controls"):
            with self.subTest(component=component):
                document = self.document("animal")
                qc = next(item for item in document["qc_records"] if item["component"] == component and item["assay_id"].startswith("TEST-assay-TEST-req-d2"))
                qc["status"] = "failed"
                self.assert_blocked(document, D2, "qc_not_passed")
        document = self.document("animal")
        document["qc_records"] = [
            item for item in document["qc_records"]
            if not (item["component"] == "lod" and item["antigen_id"] == "TEST-antigen-editor" and item["assay_id"].startswith("TEST-assay-TEST-req-d2-binding"))
        ]
        self.assert_blocked(document, D2, "missing_assay_qc")
        document = self.document("animal")
        requirement = next(item for item in document["requirements"] if item["domain"] == D2 and item["role"] == "binding_antibody")
        requirement["assay_cutpoint"] = None
        self.assert_blocked(document, D2, "humoral_native_identity_missing")
        document = self.document("animal")
        duplicate_qc = copy.deepcopy(document["qc_records"][0])
        duplicate_qc["qc_id"] = "TEST-duplicate-conflicting-qc"
        duplicate_qc["status"] = "failed"
        document["qc_records"].append(duplicate_qc)
        with self.assertRaisesRegex(ValueError, "duplicates an assay/antigen/matrix/cell/component QC identity"):
            assess_immune_pathology_empirical_input(document)

    def test_d1_clinical_scores_and_molecular_measurements_cannot_substitute(self):
        document = self.document("animal")
        remove_requirements(document, lambda item: item["domain"] == D1 and item["role"] in empirical.D1_NATIVE_ROLES)
        self.assert_blocked(document, D1, "native_molecular_reactogenicity_subgate_missing")
        document = self.document("animal")
        remove_requirements(document, lambda item: item["domain"] == D1 and item["role"] in empirical.D1_CLINICAL_ROLES)
        self.assert_blocked(document, D1, "clinical_reactogenicity_subgate_missing")

    def test_ex_vivo_cytolysis_polyclonal_and_bulk_do_not_establish_graft_rejection(self):
        document = self.document("human")
        remove_requirements(document, lambda item: item["domain"] == D3 and item["role"] in empirical.D3_GRAFT_ROLES)
        report = self.assert_blocked(document, D3, "graft_subgate_missing")
        self.assertTrue(any("cellular" in item for item in report["domain_summaries"][D3]["positive_detection_observation_ids"]))
        self.assertFalse(report["readiness"]["allograft_acceptance_established"])
        document = self.document("human")
        observation = next(item for item in document["observations"] if item["domain"] == D3)
        observation["technical_artifact_kind"] = "well"
        observation["technical_artifact_count"] = 96
        report = self.assert_complete(document, "wells-are-not-independent-n")
        treated = next(item for item in report["domain_summaries"][D3]["cohort_accounting"] if item["arm_id"] == "TEST-arm-treated")
        self.assertEqual(treated["allocated_n"], 2)
        self.assertFalse(report["inference_boundaries"]["ex_vivo_wells_or_cytolysis_establish_in_vivo_rejection_or_pathology"])

    def test_technical_replicates_dilutions_sections_and_timepoints_never_inflate_n(self):
        for artifact in ("technical_replicate", "dilution", "section", "well"):
            with self.subTest(artifact=artifact):
                document = self.document("animal")
                original = next(item for item in document["observations"] if item["domain"] == D2 and item["unit_id"] == "TEST-treated-core1")
                duplicate = copy.deepcopy(original)
                duplicate["observation_id"] = f"TEST-duplicate-{artifact}"
                duplicate["technical_artifact_kind"] = artifact
                duplicate["technical_artifact_count"] = 100
                document["observations"].append(duplicate)
                document["observations"] = [
                    item for item in document["observations"]
                    if not (
                        item["requirement_id"] == original["requirement_id"]
                        and item["unit_id"] in ("TEST-treated-term1", "TEST-treated-term2")
                    )
                ]
                report = self.assert_blocked(document, D2, "duplicate_conflicting_or_technical_repeat", "insufficient_independent_units")
                row = next(item for item in report["domain_summaries"][D2]["requirement_time_accounting"] if item["arm_id"] == "TEST-arm-treated" and item["requirement_id"] == original["requirement_id"] and item["time"] == original["scheduled_time"])
                self.assertEqual(row["measured_provenance_eligible_n"], 1)

    def test_missing_unknown_conflicting_and_unevaluable_fail_closed(self):
        for status in ("not_assessed", "unknown", "unevaluable", "conflicting"):
            with self.subTest(status=status):
                document = self.document("animal")
                observation = next(item for item in document["observations"] if item["domain"] == D2)
                observation.update(status=status, status_reason=f"TEST-ONLY {status}", native_value=None, detection_status="not_applicable", lod=None, loq=None)
                report = self.assert_blocked(document, D2, "observation_not_measured")
                self.assertIn(observation["observation_id"], report["domain_summaries"][D2]["unknown_missing_conflicting_observation_ids"])

    def test_baseline_unknown_disposition_and_plant_scope_fail_closed(self):
        document = self.document("animal")
        baseline = next(item for item in document["observations"] if item["domain"] == D2 and item["unit_id"] == "TEST-treated-core1" and item["scheduled_time"] == 0)
        document["observations"].remove(baseline)
        report = self.assert_blocked(document, D2, "missing_required_observation")
        self.assertNotIn("TEST-treated-core1", report["domain_summaries"][D6]["baseline_completer_unit_ids"])
        document = self.document("animal")
        row = document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D4]]["units"][0]
        row["unknown_disposition"] = True
        self.assert_blocked(document, D4, "unknown_disposition")
        document = self.document("animal")
        document["model_class"] = "plant"
        with self.assertRaisesRegex(ValueError, "plants are outside this wave"):
            assess_immune_pathology_empirical_input(document)

    def test_below_lod_loq_retains_null_quantity_and_bounds_not_seronegativity(self):
        for detection in ("below_lod", "below_loq"):
            with self.subTest(detection=detection):
                document = self.document("human")
                observation = next(item for item in document["observations"] if item["domain"] == D2)
                observation.update(native_value=None, detection_status=detection, status_reason="TEST-ONLY native bound; quantity unknown")
                report = self.assert_complete(document, detection)
                self.assertIn(observation["observation_id"], report["domain_summaries"][D2]["bound_only_observation_ids"])
                self.assertIsNone(observation["native_value"])
                self.assertFalse(report["inference_boundaries"]["below_lod_or_loq_treated_as_zero_seronegativity_absence_or_resolution"])

    def test_zero_bounds_and_positive_below_bound_contradictions(self):
        document = self.document("animal")
        observation = next(item for item in document["observations"] if item["domain"] == D2)
        observation.update(native_value=Decimal(0), detection_status="observed_zero")
        self.assert_blocked(document, D2, "observed_zero_with_detection_bound")
        document = self.document("animal")
        observation = next(item for item in document["observations"] if item["domain"] == D2)
        observation["native_value"] = Decimal("0.001")
        self.assert_blocked(document, D2, "positive_below_lod", "positive_below_loq")
        document = self.document("animal")
        observation = next(item for item in document["observations"] if item["domain"] == D2)
        observation.update(native_value=None, detection_status="negative")
        with self.assertRaisesRegex(ValueError, "negative measured finding requires"):
            assess_immune_pathology_empirical_input(document)

    def test_stimulation_background_viability_and_cellular_qc_fail_closed(self):
        for component in ("stimulation_background", "viability", "specificity", "sensitivity"):
            with self.subTest(component=component):
                document = self.document("animal")
                qc = next(item for item in document["qc_records"] if item["component"] == component and item["assay_id"].startswith("TEST-assay-TEST-req-d3"))
                qc["status"] = "not_assessed"
                self.assert_blocked(document, D3, "qc_not_passed")
        document = self.document("animal")
        observation = next(item for item in document["observations"] if item["domain"] == D3)
        observation["within_organism_linkage_id"] = "TEST-other-organism"
        with self.assertRaisesRegex(ValueError, "link exactly"):
            assess_immune_pathology_empirical_input(document)

    def test_animal_lymphoid_terminal_cohorts_and_human_no_forced_biopsy(self):
        human = self.assert_complete(self.document("human"), "human-no-research-biopsy")
        self.assertFalse(any(item["domain"] == D4 and item["role"] in empirical.D4_TISSUE_ROLES for item in human["requirements"]))
        self.assertTrue(all(item["pathology_review"]["status"] == "not_applicable" for item in human["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D5]]["units"]))
        document = self.document("animal")
        remove_requirements(document, lambda item: item["domain"] == D4 and item["role"] == "thymus_cellularity")
        self.assert_blocked(document, D4, "animal_lymphoid_tissue_subgate_missing")
        document = self.document("animal")
        row = next(item for item in document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D4]]["units"] if item["unit_id"] == "TEST-treated-core1")
        row["terminal_prescheduled"] = False
        self.assert_blocked(document, D4, "unscheduled_terminal_cohort")

    def test_human_requires_clinical_surveillance_and_independent_specialty_cause_adjudication(self):
        document = self.document("human")
        row = document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D5]]["units"][0]
        row["specialty_adjudication"]["independent"] = False
        self.assert_blocked(document, D5, "specialty_not_independent")
        document = self.document("human")
        row = document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D5]]["units"][0]
        row["clinical_surveillance"]["status"] = "not_assessed"
        self.assert_blocked(document, D5, "clinical_surveillance_not_complete")
        document = self.document("human")
        row = document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D5]]["units"][0]
        row["cause_adjudication"]["status"] = "unevaluable"
        self.assert_blocked(document, D5, "cause_adjudication_not_complete")

    def test_animal_itt_early_death_necropsy_and_comparator_coverage(self):
        document = self.document("animal")
        row = next(item for item in document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D5]]["units"] if item["unit_id"] == "TEST-vehicle-core1")
        row["necropsied"] = False
        self.assert_blocked(document, D5, "animal_itt_necropsy_coverage")
        document = self.document("animal")
        target = next(item for item in document["requirements"] if item["domain"] == D5 and item["collection_mode"] == "terminal")
        document["observations"] = [
            item for item in document["observations"]
            if not (item["requirement_id"] == target["requirement_id"] and item["unit_id"] == "TEST-editor_null-core1")
        ]
        self.assert_blocked(document, D5, "missing_required_observation", "animal_itt_terminal_coverage")
        document = self.document("animal")
        row = next(item for item in document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D5]]["units"] if item["unit_id"] == "TEST-treated-core1")
        row["pathology_review"]["blinded"] = False
        self.assert_blocked(document, D5, "pathology_not_blinded_site_specific")

    def test_retained_early_death_with_complete_pathology_is_not_survivor_stitching(self):
        document = self.document("animal")
        unit_ids = {"TEST-vehicle-term1", "TEST-vehicle-term2"}
        for domain in EMPIRICAL_DOMAINS:
            entry = document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[domain]]
            for row in entry["units"]:
                if row["unit_id"] in unit_ids:
                    row.update(early_death=True, terminal_time=7, terminal_prescheduled=False, reason="TEST-ONLY retained early deaths with complete necropsy/pathology")
        retained_observations = []
        for observation in document["observations"]:
            if observation["unit_id"] not in unit_ids:
                retained_observations.append(observation)
                continue
            if observation["domain"] in (D4, D5) and observation["collection_mode"] == "terminal" and observation["scheduled_time"] == 11:
                observation.update(scheduled_time=7, actual_time=7)
                retained_observations.append(observation)
            elif observation["domain"] in (D1, D2, D3, D4) or (observation["domain"] == D5 and observation["scheduled_time"] <= 7):
                retained_observations.append(observation)
        document["observations"] = retained_observations
        document["administration_records"] = [
            item for item in document["administration_records"]
            if not (item["unit_id"] in unit_ids and item["administration_kind"] == "rechallenge")
        ]
        entry = document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D6]]
        entry["declared_common_completer_unit_ids"] = [
            unit_id for unit_id in entry["declared_common_completer_unit_ids"] if unit_id not in unit_ids
        ]
        report = self.assert_complete(document, "retained-early-deaths")
        early_accounting = {
            unit_id for row in report["domain_summaries"][D5]["cohort_accounting"]
            for unit_id in row["early_deaths_unit_ids"]
        }
        self.assertEqual(unit_ids, early_accounting)
        self.assertTrue(unit_ids.isdisjoint(report["domain_summaries"][D6]["final_completer_unit_ids"]))

    def test_late_mirror_final_horizon_and_survivor_stitching_fail_closed(self):
        document = self.document("animal")
        remove_requirements(document, lambda item: item["domain"] == D6 and item["mirrors_requirement_id"] == "TEST-req-d2-binding_antibody-editor")
        self.assert_blocked(document, D6, "late_scope_mirror_missing_or_duplicate")
        document = self.document("animal")
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D6]]["final_horizon"] = 19
        self.assert_blocked(document, D6, "post_cessation_schedule")
        document = self.document("animal")
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D6]]["cessation_time"] = Decimal("10.0000000000000000001")
        self.assert_blocked(document, D6, "cessation_not_exact_last_administration")
        document = self.document("animal")
        document["observations"] = [
            item for item in document["observations"]
            if not (item["domain"] == D6 and item["unit_id"] == "TEST-treated-core1" and item["scheduled_time"] == 20)
        ]
        report = self.assert_blocked(document, D6, "missing_required_observation", "common_completer_mismatch")
        self.assertNotIn("TEST-treated-core1", report["domain_summaries"][D6]["final_completer_unit_ids"])

    def test_coherent_single_exposure_rechallenge_not_applicable_still_has_late_followup(self):
        for model in ("human", "animal"):
            with self.subTest(model=model):
                document = single_exposure_document(model)
                report = self.assert_complete(document, f"single-exposure-{model}")
                self.assertFalse(document["regimen"]["rechallenge_applicable"])
                self.assertTrue(report["domain_summaries"][D6]["post_cessation_completer_unit_ids"])
                self.assertFalse(any(item["role"] == "rechallenge_outcome" for item in report["requirements"]))

    def test_repeat_and_rechallenge_declarations_cannot_contradict_records(self):
        document = self.document("animal")
        document["regimen"]["rechallenge_applicable"] = False
        document["regimen"]["rechallenge_time"] = None
        with self.assertRaisesRegex(ValueError, "repeat_dose requires an explicit validated rechallenge design"):
            assess_immune_pathology_empirical_input(document)
        document = self.document("animal")
        document["administration_records"] = [
            item for item in document["administration_records"]
            if not (item["unit_id"] == "TEST-treated-core1" and item["administration_kind"] == "rechallenge")
        ]
        self.assert_blocked(document, D6, "missing_rechallenge_record")
        document = self.document("animal")
        document["regimen"]["design"] = "single_exposure"
        with self.assertRaisesRegex(ValueError, "single_exposure design requires exactly one"):
            assess_immune_pathology_empirical_input(document)

    def test_provenance_cannot_be_laundered_at_any_level(self):
        for kind, status in (("synthetic", "synthetic_only"), ("derived", "inferred_only"), ("model", "inferred_only")):
            with self.subTest(root=kind):
                document = self.document("animal")
                document["provenance"] = provenance(kind)
                report = assess_immune_pathology_empirical_input(document)
                self.assertTrue(all(gate["evidence_status"] == status for gate in report["evidence_gates"].values()))
        mutations = {
            "unit": lambda doc: doc["independent_units"][0].update(provenance=provenance("synthetic")),
            "assay": lambda doc: next(item for item in doc["assays"] if item["domain"] == D2).update(provenance=provenance("model")),
            "observation": lambda doc: next(item for item in doc["observations"] if item["domain"] == D2).update(provenance=provenance("derived")),
            "qc": lambda doc: next(item for item in doc["qc_records"] if item["assay_id"].startswith("TEST-assay-TEST-req-d2")).update(provenance=provenance("synthetic")),
        }
        for label, mutation in mutations.items():
            with self.subTest(level=label):
                document = self.document("animal")
                mutation(document)
                self.assert_blocked(document, D2, "nonmeasured_provenance" if label != "qc" else "nonmeasured_qc")

    def test_not_assessed_insufficient_and_directness_are_distinct(self):
        for domain in EMPIRICAL_DOMAINS:
            with self.subTest(domain=domain, status="not_assessed"):
                document = self.document("animal")
                document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[domain]]["status"] = "not_assessed"
                report = assess_immune_pathology_empirical_input(document)
                self.assertEqual(report["evidence_gates"][domain]["evidence_status"], "not_assessed")
            with self.subTest(domain=domain, status="insufficient"):
                document = self.document("animal")
                document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[domain]]["status"] = "insufficient"
                report = assess_immune_pathology_empirical_input(document)
                self.assertEqual(report["evidence_gates"][domain]["evidence_status"], "insufficient")
        document = self.document("animal")
        next(item for item in document["observations"] if item["domain"] == D2)["direct_measurement"] = False
        self.assert_blocked(document, D2, "not_direct_measurement")

    def test_strata_controls_and_arm_selection_fail_closed(self):
        document = self.document("animal")
        other_stratum = copy.deepcopy(document["strata"][0])
        other_stratum.update(stratum_id="TEST-other-stratum", age_cohort="TEST-unmatched-age")
        document["strata"].append(other_stratum)
        document["independent_units"][0]["stratum_id"] = "TEST-other-stratum"
        self.assert_blocked(document, D1, "unmatched_arm_strata")
        document = self.document("animal")
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-vehicle")
        arm["control_kind"] = "positive_hazard"
        document["research_scope"]["required_control_kinds"].remove("vehicle")
        self.assert_blocked(document, D1, "missing_matched_negative_control")
        document = self.document("animal")
        for entry in document["evidence_ledger"].values():
            entry["comparator_arm_ids"] = ["TEST-arm-vehicle", "TEST-arm-vector_only"]
            entry["units"] = [row for row in entry["units"] if row["arm_id"] != "TEST-arm-editor_null"]
        document["observations"] = [item for item in document["observations"] if item["arm_id"] != "TEST-arm-editor_null"]
        document["administration_records"] = [item for item in document["administration_records"] if item["arm_id"] != "TEST-arm-editor_null"]
        self.assert_blocked(document, D1, "missing_required_control_kind", "unselected_negative_control")

    def test_private_builder_and_forged_reports_fail_closed(self):
        document = self.document("human")
        report = assess_immune_pathology_empirical_input(document)
        self.assertEqual(empirical._build_report(copy.deepcopy(document)), report)
        self.assertEqual(empirical._validate_emitted_report(copy.deepcopy(report)), report)
        for mutate in (
            lambda forged: forged["evidence_gates"][D6].update(gate_passed_for_research_evidence=False),
            lambda forged: forged["readiness"].update(clinical_ready=True),
            lambda forged: forged["observation_assessments"][0].update(actual_time=999),
            lambda forged: forged["domain_summaries"][D5].update(final_completer_unit_ids=["forged"]),
        ):
            forged = copy.deepcopy(report)
            mutate(forged)
            with self.assertRaisesRegex(ValueError, "native identities"):
                empirical._validate_emitted_report(forged)
        with self.assertRaisesRegex(ValueError, "missing native report fields"):
            empirical._validate_emitted_report({"schema_id": SCHEMA_ID})

    def test_recursive_reorder_exact_decimal_replay_and_large_horizon(self):
        document = self.document("human")
        first = assess_immune_pathology_empirical_input(document)
        canonical = encode_immune_pathology_empirical(first)
        for variant in (reverse_arrays(document), reverse_arrays(reverse_arrays(document))):
            self.assertEqual(encode_immune_pathology_empirical(assess_immune_pathology_empirical_input(variant)), canonical)
        document = self.document("human")
        huge = 10 ** 300
        for requirement in document["requirements"]:
            if requirement["domain"] in (D5, D6):
                requirement["schedule"] = [huge if time == 20 else time for time in requirement["schedule"]]
        for observation in document["observations"]:
            if observation["domain"] in (D5, D6) and observation["scheduled_time"] == 20:
                observation.update(scheduled_time=huge, actual_time=huge)
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D6]]["final_horizon"] = huge
        report = self.assert_complete(document, "very-large-exact-horizon")
        self.assertIn(str(huge), encode_immune_pathology_empirical(report).decode("ascii"))
        document = self.document("human")
        next(item for item in document["observations"] if item["domain"] == D6)["actual_time"] = Decimal("20.0000000000000000000000000001")
        self.assert_blocked(document, D6, "actual_observation_time_mismatch")

    def test_strict_schema_loader_malformed_deep_and_numeric_limits(self):
        document = self.document("human")
        document["schema_id"] = "wrong"
        with self.assertRaisesRegex(ValueError, "schema_id must be"):
            assess_immune_pathology_empirical_input(document)
        document = self.document("human")
        document["observations"][0]["actual_time"] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite"):
            assess_immune_pathology_empirical_input(document)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for raw, pattern in (
                (b'{"x":1,"x":2}', "duplicate JSON object key"),
                (b'{"x":NaN}', "non-finite JSON number"),
                (b'{"x":Infinity}', "non-finite JSON number"),
                (b'{"x":1e9999}', "native bound|native decimal/digit bound"),
                (b"\xff{}", "must be UTF-8 JSON"),
                (b"[" * 10000 + b"]" * 10000, "nesting is too deep|nesting exceeds"),
            ):
                path.write_bytes(raw)
                with self.subTest(raw=raw[:20]), self.assertRaisesRegex(ValueError, pattern):
                    load_immune_pathology_empirical_input(path)
            path.write_bytes(b" " * 100)
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 10), self.assertRaisesRegex(ValueError, "exceeds 10 bytes"):
                load_immune_pathology_empirical_input(path)

    def test_resource_ceilings_bounded_gaps_and_output_limit(self):
        for constant, limit, pattern in (
            ("MAX_UNITS", 0, "independent_units exceeds 0"),
            ("MAX_ARMS", 0, "arms exceeds 0"),
            ("MAX_STRATA", 0, "strata exceeds 0"),
            ("MAX_ANTIGENS", 0, "antigens exceeds 0"),
            ("MAX_MATRICES", 0, "matrices exceeds 0"),
            ("MAX_REQUIREMENTS", 0, "requirements exceeds 0"),
            ("MAX_ASSAYS", 0, "assays exceeds 0"),
            ("MAX_QC_RECORDS", 0, "qc_records exceeds 0"),
            ("MAX_OBSERVATIONS", 0, "observations exceeds 0"),
            ("MAX_ADMINISTRATION_RECORDS", 0, "administration_records exceeds 0"),
            ("MAX_OBSERVATIONS_PER_UNIT", 1, "exceed 1"),
            ("MAX_SCHEDULE_ASSESSMENTS", 0, "administration_times exceeds 0"),
        ):
            with self.subTest(constant=constant), mock.patch.object(empirical, constant, limit), self.assertRaisesRegex(ValueError, pattern):
                assess_immune_pathology_empirical_input(self.document("animal"))
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS", 1), self.assertRaisesRegex(ValueError, "pre-materialization budget"):
            assess_immune_pathology_empirical_input(self.document("animal"))
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 1), self.assertRaisesRegex(ValueError, "blocking reasons"):
            assess_immune_pathology_empirical_input(load_immune_pathology_empirical_input(EXAMPLE_PATH))
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 20), self.assertRaisesRegex(ValueError, "serialized bytes"):
            encode_immune_pathology_empirical({"payload": "x" * 100})
        document = self.document("animal")
        document["observations"] = [item for item in document["observations"] if not (item["domain"] == D2 and item["arm_id"] == "TEST-arm-treated")]
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 2):
            summary = assess_immune_pathology_empirical_input(document)["domain_summaries"][D2]
            self.assertGreater(summary["gap_count"], 2)
            self.assertEqual(len(summary["gaps"]), 2)
            self.assertTrue(summary["gaps_truncated"])

    def test_cli_help_stdout_file_replay_no_clobber_race_and_malformed(self):
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
            main(["assess-immune-pathology-evidence", "--help"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn("baseevidence-immune-pathology-empirical-input/1", stdout.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.json"
            dataset.write_bytes(encoded(self.document("human")))
            outputs = []
            for name in ("first.json", "second.json"):
                target = root / name
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main(["assess-immune-pathology-evidence", "--dataset", str(dataset), "--out", str(target)]), 0)
                self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            original = (root / "first.json").read_bytes()
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-immune-pathology-evidence", "--dataset", str(dataset), "--out", str(root / "first.json")])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual((root / "first.json").read_bytes(), original)
            racing = root / "racing.json"
            real_write = cli_module._write_exclusive

            def competing_write(path, block):
                path.write_bytes(b"winner-bytes")
                return real_write(path, block)

            with mock.patch.object(cli_module, "_write_exclusive", side_effect=competing_write), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-immune-pathology-evidence", "--dataset", str(dataset), "--out", str(racing)])
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(racing.read_bytes(), b"winner-bytes")
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "missing.json")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-immune-pathology-evidence", "--dataset", str(dataset), "--out", str(dangling)])
            self.assertIn("append-only", stderr.getvalue())
            self.assertTrue(dangling.is_symlink())
            malformed = root / "malformed.json"
            malformed.write_bytes(b'{"x":NaN}')
            absent = root / "absent" / "report.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-immune-pathology-evidence", "--dataset", str(malformed), "--out", str(absent)])
            self.assertIn("non-finite JSON number", stderr.getvalue())
            self.assertFalse(absent.exists())

    def test_demo_cli_is_deterministic_and_socket_offline_guarded(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "demo-report.json"
            with mock.patch.object(socket, "create_connection", side_effect=AssertionError("network access attempted")), mock.patch.object(socket, "getaddrinfo", side_effect=AssertionError("DNS attempted")):
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main(["assess-immune-pathology-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)]), 0)
            self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
            report = json.loads(target.read_bytes())
            self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
            self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")

    def test_audit_dispositions_are_coherent_and_never_final_or_post_completers(self):
        document = self.document("animal")
        for entry in document["evidence_ledger"].values():
            for row in entry["units"]:
                if row["unit_id"] == "TEST-treated-core1":
                    row.update(withdrawn_or_lost=True, reason="TEST-ONLY withdrawal with contradictory complete final observations")
        report = self.assert_blocked(document, D6, "disposition_completer_contradiction")
        self.assertNotIn("TEST-treated-core1", report["domain_summaries"][D6]["final_completer_unit_ids"])
        document = self.document("animal")
        for entry in document["evidence_ledger"].values():
            for row in entry["units"]:
                if row["unit_id"] == "TEST-treated-core1":
                    row.update(
                        early_death=True, withdrawn_or_lost=True,
                        reason="TEST-ONLY mutually contradictory death, withdrawal, and complete final observations",
                    )
        report = self.assert_blocked(document, D6, "mutually_exclusive_terminal_dispositions", "disposition_completer_contradiction")
        self.assertNotIn("TEST-treated-core1", report["domain_summaries"][D6]["post_cessation_completer_unit_ids"])

    def test_audit_d6_terminal_mirrors_enforce_necropsy_disposition_and_review(self):
        document = self.document("animal")
        row = next(item for item in document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D6]]["units"] if item["unit_id"] == "TEST-editor_null-core1")
        row["necropsied"] = False
        self.assert_blocked(document, D6, "animal_itt_necropsy_coverage", "animal_terminal_pathology_coverage")
        document = self.document("animal")
        row = next(item for item in document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D6]]["units"] if item["unit_id"] == "TEST-editor_null-core1")
        row["pathology_review"]["blinded"] = False
        self.assert_blocked(document, D6, "pathology_not_blinded_site_specific")

    def test_audit_separate_terminal_cohorts_cannot_pool_to_n2(self):
        document = self.document("animal")
        for unit in document["independent_units"]:
            if unit["unit_id"] in ("TEST-treated-term1", "TEST-treated-term2"):
                unit["cohort_id"] = f"TEST-distinct-terminal-cohort-{unit['unit_id']}"
        for entry in document["evidence_ledger"].values():
            for row in entry["units"]:
                if row["unit_id"] in ("TEST-treated-term1", "TEST-treated-term2"):
                    row["terminal_cohort_id"] = f"TEST-distinct-terminal-cohort-{row['unit_id']}"
        report = self.assert_blocked(document, D4, "insufficient_independent_units", "insufficient_common_completers")
        for domain in (D5, D6):
            self.assertIn("insufficient_independent_units", report["evidence_gates"][domain]["blocking_codes"])
        rows = [
            item for item in report["domain_summaries"][D5]["requirement_time_accounting"]
            if item["arm_id"] == "TEST-arm-treated" and item["collection_mode"] == "terminal" and item["time"] == 11
        ]
        self.assertTrue(rows)
        self.assertEqual({item["measured_provenance_eligible_n"] for item in rows}, {1})
        self.assertGreater(len({item["terminal_cohort_id"] for item in rows}), 1)

    def test_audit_intervention_applicability_derives_antigen_comparator_and_graft_scope(self):
        document = self.document("animal")
        document["antigens"] = [item for item in document["antigens"] if item["antigen_id"] != "TEST-antigen-vector"]
        remove_requirements(document, lambda item: item["antigen_id"] == "TEST-antigen-vector")
        self.assert_blocked(document, D2, "missing_applicable_antigen_scope")
        document = self.document("animal")
        drop_arm(document, "TEST-arm-vector_only")
        self.assert_blocked(document, D1, "missing_applicable_control_scope")
        document = self.document("human")
        document["intervention"].update(delivery_kind="non_graft", graft_id=None, graft_organ_id=None)
        next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-treated")["graft_id"] = None
        document["antigens"] = [item for item in document["antigens"] if item["antigen_id"] != "TEST-antigen-graft"]
        remove_requirements(document, lambda item: item["antigen_id"] == "TEST-antigen-graft")
        self.assert_blocked(document, D3, "inapplicable_graft_requirement", "inapplicable_control_scope")

    def test_audit_role_native_matrices_and_organ_scope_cannot_be_erased_or_relabelled(self):
        document = self.document("animal")
        coherent_matrix_relabel(document, "TEST-req-d4-marrow_cellularity", "TEST-matrix-serum")
        self.assert_blocked(document, D4, "role_inappropriate_matrix_or_organ")
        document = self.document("human")
        source_d5 = {item["requirement_id"] for item in document["requirements"] if item["domain"] == D5}
        for requirement in document["requirements"]:
            if requirement["requirement_id"] in source_d5 or requirement["mirrors_requirement_id"] in source_d5:
                requirement["organ_id"] = None
        document["research_scope"]["required_organ_ids"] = []
        self.assert_blocked(document, D5, "missing_organ_identity", "organ_scope_mismatch", "target_organ_scope_missing")
        document = self.document("human")
        for requirement in document["requirements"]:
            if requirement["requirement_id"] in source_d5 or requirement["mirrors_requirement_id"] in source_d5:
                requirement["organ_id"] = "TEST-organ-systemic"
        document["research_scope"]["required_organ_ids"] = ["TEST-organ-systemic"]
        self.assert_blocked(document, D5, "role_inappropriate_organ", "organ_scope_mismatch", "target_organ_scope_missing")

    def test_audit_d6_final_cannot_precede_primary_followup(self):
        document = self.document("human")
        for requirement in document["requirements"]:
            if requirement["domain"] == D6:
                requirement["schedule"] = [Decimal(12) if time == 20 else time for time in requirement["schedule"]]
        for observation in document["observations"]:
            if observation["domain"] == D6 and observation["scheduled_time"] == 20:
                observation.update(scheduled_time=Decimal(12), actual_time=Decimal(12))
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D6]]["final_horizon"] = Decimal(12)
        self.assert_blocked(document, D6, "final_horizon_precedes_primary_followup")

    def test_audit_repeat_dose_cannot_use_single_exposure_rechallenge_exemption(self):
        document = self.document("animal")
        document["regimen"].update(rechallenge_applicable=False, rechallenge_time=None)
        document["administration_records"] = [item for item in document["administration_records"] if item["administration_kind"] != "rechallenge"]
        remove_requirements(document, lambda item: item["role"] == "rechallenge_outcome")
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D6]].update(last_administration_time=Decimal(5), cessation_time=Decimal(5))
        with self.assertRaisesRegex(ValueError, "repeat_dose requires an explicit validated rechallenge design"):
            assess_immune_pathology_empirical_input(document)

    def test_audit_human_clinical_d4_and_d6_mirror_valid_with_justification(self):
        document = add_human_clinical_d4(self.document("human"), justified=True)
        report = self.assert_complete(document, "human-clinical-D4-and-D6")
        self.assertTrue(any(item["requirement_id"] == "TEST-req-d4-marrow_cellularity" for item in report["requirements"]))
        self.assertTrue(any(item["mirrors_requirement_id"] == "TEST-req-d4-marrow_cellularity" for item in report["requirements"]))
        self.assertTrue(report["domain_summaries"][D6]["post_cessation_completer_unit_ids"])
        document = add_human_clinical_d4(self.document("human"), justified=False)
        self.assert_blocked(document, D4, "human_clinical_tissue_context_required")
        document = add_human_clinical_d4(self.document("human"), justified=True)
        row = document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D4]]["units"][0]
        row["pathology_review"]["site_specific"] = False
        self.assert_blocked(document, D4, "human_tissue_not_site_specific")

    def test_audit_candidate_scope_budget_precedes_row_probing(self):
        document = terminal_scope_probe_document()
        with (
            mock.patch.object(empirical, "MAX_CANDIDATE_SCOPES", 1),
            mock.patch.object(empirical._CombinationBudget, "charge", side_effect=AssertionError("row probing was reached")),
            self.assertRaisesRegex(ValueError, "pre-probe work budget"),
        ):
            assess_immune_pathology_empirical_input(document)
        report = self.assert_complete(self.document("animal"))
        self.assertGreater(report["resource_usage"]["candidate_scopes"]["used"], 0)
        self.assertTrue(report["resource_usage"]["candidate_scopes"]["charged_before_per_group_schedule_probes"])

    def test_audit_decimal_bound_is_context_independent(self):
        for precision in (28, 40, 60):
            with self.subTest(precision=precision), localcontext() as context:
                context.prec = precision
                context.traps[Rounded] = True
                context.traps[Inexact] = True
                self.assertEqual(empirical._decimal(Decimal("1e300"), "test", positive=True), Decimal("1e300"))
                with self.assertRaises(ValueError):
                    empirical._decimal(Decimal("1e301"), "test", positive=True)
                with self.assertRaises(ValueError):
                    empirical._decimal(Decimal("1.0001e300"), "test", positive=True)

    def test_audit_streaming_encoder_early_abort_memory_and_cli_no_output(self):
        payload = {"values": [Decimal("1e-4000") for _ in range(1000)]}
        cap = 32 * 1024
        tracemalloc.start()
        try:
            with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", cap), self.assertRaisesRegex(ValueError, "serialized bytes"):
                encode_immune_pathology_empirical(payload)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 4 * cap)
        self.assertEqual(
            encode_immune_pathology_empirical({"value": Decimal("1.2300")}),
            b'{"value":1.23}\n',
        )
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "must-not-exist.json"
            with (
                mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 1024),
                redirect_stdout(io.StringIO()) as stdout,
                redirect_stderr(io.StringIO()) as stderr,
                self.assertRaises(SystemExit) as caught,
            ):
                main(["assess-immune-pathology-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("serialized bytes", stderr.getvalue())
            self.assertFalse(target.exists())

    def test_audit_cross_mode_and_cross_domain_survivor_stitching_blocks(self):
        document = self.document("animal")
        clinical_reqs = {item["requirement_id"] for item in document["requirements"] if item["domain"] == D1 and item["role"] in empirical.D1_CLINICAL_ROLES}
        native_reqs = {item["requirement_id"] for item in document["requirements"] if item["domain"] == D1 and item["role"] in empirical.D1_NATIVE_ROLES}
        document["observations"] = [item for item in document["observations"] if not (
            (item["requirement_id"] in clinical_reqs and "-term" in item["unit_id"])
            or (item["requirement_id"] in native_reqs and "-core" in item["unit_id"])
        )]
        self.assert_blocked(document, D1, "cross_mode_common_completer_mismatch")
        document = self.document("animal")
        document["observations"] = [item for item in document["observations"] if not (
            (item["domain"] == D1 and "-term" in item["unit_id"])
            or (item["domain"] == D2 and "-core" in item["unit_id"])
        )]
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D1]]["declared_common_completer_unit_ids"] = sorted({
            item["unit_id"] for item in document["independent_units"] if "-core" in item["unit_id"]
        })
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D2]]["declared_common_completer_unit_ids"] = sorted({
            item["unit_id"] for item in document["independent_units"] if "-term" in item["unit_id"]
        })
        self.assert_blocked(document, D2, "cross_domain_common_completer_mismatch")

    def test_closure_registry_only_terminal_cohorts_are_authoritative_n1_scopes(self):
        document = self.document("animal")
        for unit in document["independent_units"]:
            if unit["unit_id"] in ("TEST-treated-term1", "TEST-treated-term2"):
                unit["cohort_id"] = f"TEST-registry-only-distinct-{unit['unit_id']}"
        report = self.assert_blocked(document, D4, "terminal_cohort_identity_mismatch", "insufficient_independent_units")
        for domain in (D5, D6):
            self.assertIn("terminal_cohort_identity_mismatch", report["evidence_gates"][domain]["blocking_codes"])
            self.assertIn("insufficient_independent_units", report["evidence_gates"][domain]["blocking_codes"])
        rows = [
            item for item in report["domain_summaries"][D4]["requirement_time_accounting"]
            if item["arm_id"] == "TEST-arm-treated" and item["collection_mode"] == "terminal" and item["time"] == 11
        ]
        self.assertTrue(rows)
        self.assertEqual({item["allocated_n"] for item in rows}, {1})
        self.assertEqual({item["measured_provenance_eligible_n"] for item in rows}, {1})
        self.assertEqual({item["minimum_required_n"] for item in rows}, {2})
        self.assertGreater(len({item["terminal_cohort_id"] for item in rows}), 1)

    def test_closure_every_required_control_kind_is_required_within_each_stratum(self):
        document = two_stratum_human_document()
        report = self.assert_blocked(document, D1, "matched_control_stratum_missing")
        for domain in (D5, D6):
            self.assertIn("matched_control_stratum_missing", report["evidence_gates"][domain]["blocking_codes"])
        reasons = "\n".join(report["evidence_gates"][D5]["blocking_reasons"])
        self.assertIn("stratum TEST-stratum-B lacks", reasons)
        self.assertIn("stratum TEST-stratum lacks", reasons)
        treated_rows = [
            row for row in report["domain_summaries"][D5]["cohort_accounting"]
            if row["arm_id"] == "TEST-arm-treated"
        ]
        self.assertEqual(len(treated_rows), 2)
        self.assertEqual({row["stratum_id"] for row in treated_rows}, {"TEST-stratum", "TEST-stratum-B"})
        self.assertEqual({row["allocated_n"] for row in treated_rows}, {2})
        for row in treated_rows:
            self.assertTrue(all(scope["independent_unit_n"] == 2 for scope in row["common_completer_scopes"]))

    def test_closure_declared_d5_organs_cannot_collapse_to_target(self):
        document = self.document("human")
        source_d5 = {item["requirement_id"] for item in document["requirements"] if item["domain"] == D5}
        for requirement in document["requirements"]:
            if (
                (requirement["requirement_id"] in source_d5 or requirement["mirrors_requirement_id"] in source_d5)
                and requirement["role"] != "graft_pathology"
            ):
                requirement["organ_id"] = "TEST-organ-target"
        document["research_scope"]["required_organ_ids"] = ["TEST-organ-graft", "TEST-organ-target"]
        report = self.assert_blocked(document, D5, "organ_scope_mismatch", "declared_role_organ_coverage_missing")
        self.assertIn("declared_role_organ_coverage_missing", report["evidence_gates"][D6]["blocking_codes"])

    def test_closure_d5_adjudication_is_exact_within_each_group(self):
        document = two_stratum_human_document()
        report = assess_immune_pathology_empirical_input(document)
        treated_rows = [
            row for row in report["domain_summaries"][D5]["cohort_accounting"]
            if row["arm_id"] == "TEST-arm-treated"
        ]
        self.assertEqual(len(treated_rows), 2)
        for row in treated_rows:
            self.assertEqual(row["adjudicated_unit_ids"], row["allocated_unit_ids"])
            self.assertEqual(row["adjudicated_n"], 2)
            self.assertLessEqual(row["adjudicated_n"], row["allocated_n"])
            self.assertEqual(len(row["adjudicated_unit_ids"]), row["adjudicated_n"])

    def test_permanent_nonclaims_and_readiness_are_exact(self):
        report = self.assert_complete(self.document("human"))
        self.assertEqual(set(report["readiness"]), set(empirical.READINESS_KEYS))
        self.assertEqual({item["code"] for item in report["nonclaims"]}, set(empirical.NONCLAIMS))
        self.assertTrue(all(item["claim_supported"] is False for item in report["nonclaims"]))
        self.assertFalse(report["inference_boundaries"]["fold_rise_computed_from_zero_unknown_or_bounded_baseline"])
        self.assertFalse(report["inference_boundaries"]["immune_risk_estimated"])
        self.assertFalse(report["inference_boundaries"]["incidence_compared"])
        self.assertFalse(report["inference_boundaries"]["composite_score_computed"])


if __name__ == "__main__":
    unittest.main()
