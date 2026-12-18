import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path
from unittest import mock

from baseevidence import cli as cli_module
from baseevidence import organismal_exposure_empirical as empirical
from baseevidence.cli import main
from baseevidence.organismal_exposure_empirical import (
    D1,
    D2,
    D3,
    D4,
    D5,
    D6,
    EMPIRICAL_DOMAINS,
    INPUT_SCHEMA_ID,
    SCHEMA_ID,
    assess_organismal_exposure_empirical_input,
    encode_organismal_exposure_empirical,
    load_organismal_exposure_empirical_input,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_PATH = REPO_ROOT / "examples" / "organismal_exposure_empirical_demo.json"


def provenance(kind="measured"):
    return {
        "record_kind": kind,
        "source_description": f"TEST-ONLY declared {kind}-provenance fixture; wholly invented and not biological evidence.",
        "source_locator": f"TEST-ONLY://invented/organismal-exposure/{kind}",
    }


def encoded(document):
    return empirical._canonical_json(document) + b"\n"


def _unit_rows():
    return [
        {"unit_id": unit_id, "arm_id": arm_id, "dosed": True, "completed": True, "excluded": False, "reason": None}
        for arm_id, unit_ids in (("TEST-arm-treated", ("TEST-T1", "TEST-T2")), ("TEST-arm-control", ("TEST-C1", "TEST-C2")))
        for unit_id in unit_ids
    ]


def _requirement(requirement_id, domain, role, analyte_id, matrix_id, schedule, *, critical=False, recovery=False):
    return {
        "requirement_id": requirement_id, "domain": domain, "role": role, "analyte_id": analyte_id,
        "matrix_id": matrix_id, "native_unit": "TEST-native-concentration-unit", "schedule": schedule,
        "critical": critical, "prespecified": True, "recovery_required": recovery,
        "description": "TEST-ONLY prespecified native direct requirement; no real study exists.",
    }


def measured_document(model_class="animal"):
    """Measured-provenance valid fixture; all records are invented test data."""
    if model_class not in ("human", "animal", "plant"):
        raise ValueError(model_class)
    plant = model_class == "plant"
    systemic_matrix = "TEST-matrix-whole" if plant else "TEST-matrix-plasma"
    offtarget_kind = "non_target_tissue" if plant else ("accessible_matrix" if model_class == "human" else "off_target_tissue")
    doc = {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": f"TEST-ONLY-DECLARED-MEASURED-{model_class}-ORGANISMAL-EXPOSURE-UNVERIFIED",
        "scope_id": f"TEST-ONLY-{model_class}-single-scope",
        "species_id": f"TEST-ONLY-invented-{model_class}-species",
        "model_class": model_class,
        "intervention": {
            "intervention_id": "TEST-intervention", "formulation_id": "TEST-formulation",
            "description": "TEST-ONLY invented intervention declaration.",
        },
        "administration_route": {
            "route_id": "TEST-route",
            "release_triggers": {
                "excreta": not plant, "shedding": not plant, "environmental_release": plant,
            },
            "description": "TEST-ONLY single administration route with explicit release triggers.",
        },
        "target_site": {"site_id": "TEST-target-site", "description": "TEST-ONLY invented target compartment/site."},
        "time_unit": "TEST-native-time-unit",
        "provenance": provenance(),
        "independent_units": [
            {
                "unit_id": unit_id, "stratum_id": "TEST-stratum", "generation_id": "TEST-generation",
                "provenance": provenance(), "description": "TEST-ONLY one declared independent unit; serial records never inflate n.",
            }
            for unit_id in ("TEST-T1", "TEST-T2", "TEST-C1", "TEST-C2")
        ],
        "arms": [
            {
                "arm_id": "TEST-arm-treated", "role": "treated", "control_kind": None,
                "formulation_id": "TEST-formulation",
                "route_id": "TEST-route", "site_id": "TEST-target-site", "unit_ids": ["TEST-T1", "TEST-T2"],
                "description": "TEST-ONLY treated arm with two independent units.",
            },
            {
                "arm_id": "TEST-arm-control", "role": "comparator", "control_kind": "matched_vehicle_route",
                "formulation_id": "TEST-vehicle-formulation",
                "route_id": "TEST-route", "site_id": "TEST-target-site", "unit_ids": ["TEST-C1", "TEST-C2"],
                "description": "TEST-ONLY matched vehicle/route comparator with disjoint units.",
            },
        ],
        "analytes": [
            {"analyte_id": "TEST-parent", "role": "parent", "systemic_required": True, "description": "TEST-ONLY explicit parent analyte."},
            {"analyte_id": "TEST-vector", "role": "vector", "systemic_required": True, "description": "TEST-ONLY explicit vector analyte."},
            {"analyte_id": "TEST-payload", "role": "payload", "systemic_required": False, "description": "TEST-ONLY explicit payload analyte."},
            {"analyte_id": "TEST-reporter", "role": "reporter", "systemic_required": False, "description": "TEST-ONLY reporter can never silently replace payload/vector."},
        ],
        "matrices": [
            {"matrix_id": systemic_matrix, "kind": "whole_organism" if plant else "plasma", "site_id": None, "compartment_id": None, "description": "TEST-ONLY systemic or plant whole-organism matrix."},
            {"matrix_id": "TEST-matrix-target", "kind": "target_compartment", "site_id": "TEST-target-site", "compartment_id": "TEST-target-compartment", "description": "TEST-ONLY direct target compartment."},
            {"matrix_id": "TEST-matrix-off1", "kind": offtarget_kind, "site_id": None, "compartment_id": "TEST-critical-off-target", "description": "TEST-ONLY critical non-target compartment retained separately."},
            {"matrix_id": "TEST-matrix-off2", "kind": offtarget_kind, "site_id": None, "compartment_id": "TEST-second-off-target", "description": "TEST-ONLY second non-target compartment retained separately."},
        ],
        "requirements": [],
        "assays": [],
        "qc_records": [],
        "administration_records": [],
        "observations": [],
        "source_pk_summaries": [],
        "evidence_ledger": {},
        "limitations": "TEST-ONLY wholly invented measured-provenance fixture; completeness is unverified and never biological, clinical, agronomic, ecological, or authorization evidence.",
    }
    if plant:
        doc["matrices"].extend([
            {"matrix_id": "TEST-matrix-soil", "kind": "soil", "site_id": None, "compartment_id": None, "description": "TEST-ONLY soil-release matrix."},
            {"matrix_id": "TEST-matrix-pollen", "kind": "pollen", "site_id": None, "compartment_id": None, "description": "TEST-ONLY pollen-release matrix."},
        ])
    else:
        doc["matrices"].extend([
            {"matrix_id": "TEST-matrix-urine", "kind": "urine", "site_id": None, "compartment_id": None, "description": "TEST-ONLY urine matrix."},
            {"matrix_id": "TEST-matrix-shedding", "kind": "shedding", "site_id": None, "compartment_id": None, "description": "TEST-ONLY vector-shedding matrix."},
        ])
    if plant:
        d2_roles = [("parent", "plant_whole_organism_burden"), ("vector", "plant_whole_organism_burden")]
        d6 = [("parent", "soil_release", "TEST-matrix-soil"), ("vector", "pollen_release", "TEST-matrix-pollen")]
    else:
        d2_roles = [("parent", "systemic_parent"), ("vector", "systemic_vector")]
        d6 = [("parent", "urine_excretion", "TEST-matrix-urine"), ("vector", "vector_shedding", "TEST-matrix-shedding")]
    requirements = []
    for analyte, role in d2_roles:
        requirements.append(_requirement(f"TEST-req-d2-{analyte}", D2, role, f"TEST-{analyte}", systemic_matrix, [0, 2, 5]))
    requirements.append(_requirement("TEST-req-d3-payload", D3, "target_compartment_payload_burden", "TEST-payload", "TEST-matrix-target", [0, 2, 5]))
    for suffix, matrix in (("off1", "TEST-matrix-off1"), ("off2", "TEST-matrix-off2")):
        requirements.append(_requirement(f"TEST-req-d4-{suffix}", D4, "off_target_matrix_burden", "TEST-parent", matrix, [2, 5], critical=suffix == "off1"))
    requirements.extend([
        _requirement("TEST-req-d5-systemic", D5, "persistence_concentration_or_burden", "TEST-parent", systemic_matrix, [4, 6, 10]),
        _requirement("TEST-req-d5-systemic-vector", D5, "persistence_concentration_or_burden", "TEST-vector", systemic_matrix, [4, 6, 10]),
        _requirement("TEST-req-d5-target", D5, "persistence_concentration_or_burden", "TEST-payload", "TEST-matrix-target", [4, 6, 10]),
    ])
    for analyte, role, matrix in d6:
        requirements.append(_requirement(f"TEST-req-d6-{analyte}", D6, role, f"TEST-{analyte}", matrix, [6], recovery=True))
    doc["requirements"] = requirements
    for domain in EMPIRICAL_DOMAINS:
        assay_id = "TEST-assay-" + domain.rsplit(".", 1)[-1]
        doc["assays"].append({
            "assay_id": assay_id, "domain": domain,
            "kind": "direct_formulation_quantitative" if domain == D1 else "direct_quantitative_exposure",
            "lot_id": "TEST-lot" if domain == D1 else None, "matrix_appropriate": True, "quantitative": True,
            "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
            "description": "TEST-ONLY declared direct quantitative native assay; no assay exists.",
        })
        qc_matrices = [None] if domain == D1 else sorted({
            item["matrix_id"] for item in requirements if item["domain"] == domain
        })
        for matrix_id in qc_matrices:
            matrix_slug = "dose" if matrix_id is None else matrix_id
            for component in sorted(empirical.QC_COMPONENTS):
                doc["qc_records"].append({
                    "qc_id": f"TEST-qc-{domain.rsplit('.', 1)[-1]}-{matrix_slug}-{component}",
                    "assay_id": assay_id, "matrix_id": matrix_id, "component": component,
                    "status": "passed", "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
                    "description": "TEST-ONLY declared passing matrix-bound native assay QC component.",
                })
    arm_units = {"TEST-arm-treated": ("TEST-T1", "TEST-T2"), "TEST-arm-control": ("TEST-C1", "TEST-C2")}
    assay_by_domain = {item["domain"]: item["assay_id"] for item in doc["assays"]}
    for arm_id, unit_ids in arm_units.items():
        for unit_id in unit_ids:
            for time in (0, 5):
                treated = arm_id == "TEST-arm-treated"
                concentration = 2 if treated else 0
                doc["administration_records"].append({
                    "administration_id": f"TEST-dose-{arm_id}-{unit_id}-{time}", "unit_id": unit_id, "arm_id": arm_id,
                    "assay_id": assay_by_domain[D1],
                    "formulation_id": "TEST-formulation" if treated else "TEST-vehicle-formulation", "lot_id": "TEST-lot",
                    "formulation_role": "intervention" if treated else "matched_vehicle", "formulation_identity_verified": True,
                    "scheduled_time": time, "actual_time": time, "route_id": "TEST-route", "site_id": "TEST-target-site",
                    "status": "measured", "status_reason": None, "provenance": provenance(),
                    "direct_empirical": True, "direct_measurement": True, "measured_concentration": concentration,
                    "concentration_unit": "TEST-dose/TEST-volume", "administered_volume": 3, "volume_unit": "TEST-volume",
                    "actual_delivered_dose": concentration * 3, "dose_unit": "TEST-dose", "nominal_concentration": concentration,
                    "dose_reconciled": True, "description": "TEST-ONLY direct formulation/volume/dose and actual-time record.",
                })
    common = {
        "status": "sufficient_for_research_evidence", "provenance": provenance(),
        "design": {"mode": "parallel_independent", "description": "TEST-ONLY disjoint matched allocation."},
        "treated_arm_ids": ["TEST-arm-treated"], "comparator_arm_ids": ["TEST-arm-control"],
        "units": _unit_rows(), "limitations": "TEST-ONLY native gate; no biological inference.",
    }
    doc["evidence_ledger"]["administered_dose_accounting"] = {
        **copy.deepcopy(common), "required_administration_times": [0, 5],
        "nominal_regimen_text": "TEST-ONLY nominal regimen text is present but cannot replace measured formulation/dose records.",
    }
    for domain, key in ((D2, "whole_organism_exposure"), (D3, "target_site_exposure"), (D4, "off_target_biodistribution")):
        doc["evidence_ledger"][key] = {
            **copy.deepcopy(common), "required_requirement_ids": [item["requirement_id"] for item in requirements if item["domain"] == domain],
            "requirements_prespecified": True,
        }
    doc["evidence_ledger"]["persistence_and_clearance"] = {
        **copy.deepcopy(common), "required_requirement_ids": ["TEST-req-d5-systemic", "TEST-req-d5-systemic-vector", "TEST-req-d5-target"],
        "requirements_prespecified": True, "withdrawal_start_time": 5, "last_administration_time": 5, "final_horizon": 10,
        "declared_common_completer_unit_ids": ["TEST-C1", "TEST-C2", "TEST-T1", "TEST-T2"],
    }
    doc["evidence_ledger"]["excretion_shedding_and_environmental_release"] = {
        **copy.deepcopy(common), "required_requirement_ids": [item["requirement_id"] for item in requirements if item["domain"] == D6],
        "requirements_prespecified": True,
        "applicability": {
            "excreta": not plant, "shedding": not plant, "environmental_release": plant,
            "rationale": "TEST-ONLY route/model applicability declaration; measurements, not rationale, satisfy applicable matrices.",
        },
    }
    for requirement in requirements:
        domain = requirement["domain"]
        for arm_id, unit_ids in arm_units.items():
            for unit_id in unit_ids:
                for time in requirement["schedule"]:
                    observation_id = f"TEST-obs-{requirement['requirement_id']}-{arm_id}-{unit_id}-{time}"
                    doc["observations"].append({
                        "observation_id": observation_id, "domain": domain, "requirement_id": requirement["requirement_id"],
                        "assay_id": assay_by_domain[domain], "unit_id": unit_id, "arm_id": arm_id, "generation_id": "TEST-generation",
                        "measurement_kind": "serial_direct" if len(requirement["schedule"]) > 1 else "single_direct",
                        "scheduled_time": time, "actual_time": time, "status": "measured", "status_reason": None,
                        "detection_status": "positive", "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
                        "native_value": 1, "native_unit": requirement["native_unit"], "lod": Decimal("0.01"), "loq": Decimal("0.05"),
                        "assessed_sample_count": 1, "sampled_amount": 10, "callable_amount": 10, "amount_unit": "TEST-sample-amount",
                        "recovery_fraction": Decimal("0.25") if domain == D6 else Decimal("0.8"),
                        "mass_balance_status": "incomplete" if domain == D6 else "not_applicable",
                        "description": "TEST-ONLY positive native per-occurrence measurement; positive findings imply neither safety nor harm.",
                    })
    doc["source_pk_summaries"] = [{
        "summary_id": "TEST-source-half-life", "summary_kind": "half_life", "analyte_id": "TEST-parent", "matrix_id": systemic_matrix,
        "native_value": 2, "native_unit": "TEST-source-native-time", "provenance": provenance(),
        "description": "TEST-ONLY source-reported native summary inventory; never replaces serial observations.",
    }]
    return doc


def synthetic_document():
    ledger = {}
    for domain in EMPIRICAL_DOMAINS:
        key = empirical.DOMAIN_LEDGER_KEYS[domain]
        entry = {
            "status": "not_assessed", "provenance": provenance("synthetic"),
            "design": {"mode": "parallel_independent", "description": "SYNTHETIC no allocated units."},
            "treated_arm_ids": [], "comparator_arm_ids": [], "units": [],
            "limitations": "SYNTHETIC empty domain; not assessed and not biological evidence.",
        }
        if domain == D1:
            entry.update(required_administration_times=[], nominal_regimen_text="SYNTHETIC nominal text only; no dose record.")
        else:
            entry.update(required_requirement_ids=[], requirements_prespecified=False)
        if domain == D5:
            entry.update(withdrawal_start_time=None, last_administration_time=None, final_horizon=None, declared_common_completer_unit_ids=[])
        if domain == D6:
            entry["applicability"] = {
                "excreta": True, "shedding": True, "environmental_release": False,
                "rationale": "SYNTHETIC applicable domains remain unmeasured; rationale cannot substitute for observations.",
            }
        ledger[key] = entry
    return {
        "schema_id": INPUT_SCHEMA_ID, "dataset_id": "SYNTHETIC-organismal-exposure-demo-not-biological-evidence",
        "scope_id": "SYNTHETIC-exposure-empty-scope", "species_id": "SYNTHETIC-not-a-species", "model_class": "animal",
        "intervention": {
            "intervention_id": "SYNTHETIC-no-intervention", "formulation_id": "SYNTHETIC-no-formulation",
            "description": "SYNTHETIC placeholder only.",
        },
        "administration_route": {
            "route_id": "SYNTHETIC-no-route", "release_triggers": {"excreta": True, "shedding": True, "environmental_release": False},
            "description": "SYNTHETIC route placeholder; applicable shedding/excretion is deliberately unmeasured.",
        },
        "target_site": {"site_id": "SYNTHETIC-no-site", "description": "SYNTHETIC target placeholder only."},
        "time_unit": "SYNTHETIC-time-unit", "provenance": provenance("synthetic"),
        "independent_units": [], "arms": [], "analytes": [], "matrices": [], "requirements": [], "assays": [],
        "qc_records": [], "administration_records": [], "observations": [], "source_pk_summaries": [],
        "evidence_ledger": ledger,
        "limitations": "ENTIRELY SYNTHETIC FAILING SOFTWARE DEMO. No organism, administration, matrix, assay, observation, QC, or biological evidence exists.",
    }


def paired_document():
    doc = copy.deepcopy(measured_document())
    mapping = {"TEST-C1": "TEST-T1", "TEST-C2": "TEST-T2"}
    doc["independent_units"] = [item for item in doc["independent_units"] if item["unit_id"] in mapping.values()]
    next(item for item in doc["arms"] if item["arm_id"] == "TEST-arm-control")["unit_ids"] = ["TEST-T1", "TEST-T2"]
    for collection in (doc["administration_records"], doc["observations"]):
        for item in collection:
            if item["arm_id"] == "TEST-arm-control":
                item["unit_id"] = mapping[item["unit_id"]]
    for entry in doc["evidence_ledger"].values():
        entry["design"] = {"mode": "paired_within_unit", "description": "TEST-ONLY identical within-unit allocation."}
        for row in entry["units"]:
            if row["arm_id"] == "TEST-arm-control":
                row["unit_id"] = mapping[row["unit_id"]]
    doc["evidence_ledger"]["persistence_and_clearance"]["declared_common_completer_unit_ids"] = ["TEST-T1", "TEST-T2"]
    return doc


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [reverse_arrays(item) for item in reversed(value)]
    return value


class OrganismalExposureEmpiricalTests(unittest.TestCase):
    def assert_complete(self, document, label="valid"):
        report = assess_organismal_exposure_empirical_input(document)
        self.assertTrue(report["research_completeness"]["gate_passed_for_research_evidence"], report["research_completeness"]["blocking_reasons"])
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review", label)
        self.assertTrue(all(gate["gate_passed_for_research_evidence"] for gate in report["evidence_gates"].values()))
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        self.assertTrue(all(value["claim_supported"] is False for value in report["biological_and_clinical_claim_gates"].values()))
        return report

    def assert_blocked(self, document, domain, *codes):
        report = assess_organismal_exposure_empirical_input(document)
        gate = report["evidence_gates"][domain]
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        for code in codes:
            self.assertIn(code, gate["blocking_codes"], gate)
        self.assertNotEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        return report

    def test_valid_human_animal_plant_complete_and_all_claims_false(self):
        for model in ("human", "animal", "plant"):
            with self.subTest(model=model):
                report = self.assert_complete(measured_document(model), model)
                self.assertEqual(report["model_class"], model)
                self.assertEqual(report["analysis_kind"], empirical.ANALYSIS_KIND)
                self.assertEqual(set(report["evidence_gates"]), set(EMPIRICAL_DOMAINS))
                self.assertEqual(report["input_summary"]["source_pk_summary_count"], 1)
                self.assertEqual(report["domain_summaries"][D5]["source_pk_summary_ids_used_as_serial_observations"], [])

    def test_paired_design_requires_identical_allocation(self):
        self.assert_complete(paired_document(), "paired")
        doc = paired_document()
        next(item for item in doc["arms"] if item["arm_id"] == "TEST-arm-control")["unit_ids"] = ["TEST-T1"]
        for entry in doc["evidence_ledger"].values():
            entry["units"] = [row for row in entry["units"] if not (row["arm_id"] == "TEST-arm-control" and row["unit_id"] == "TEST-T2")]
        doc["evidence_ledger"]["persistence_and_clearance"]["declared_common_completer_unit_ids"] = ["TEST-T1", "TEST-T2"]
        for collection in (doc["administration_records"], doc["observations"]):
            collection[:] = [item for item in collection if not (item["arm_id"] == "TEST-arm-control" and item["unit_id"] == "TEST-T2")]
        self.assert_blocked(doc, D2, "paired_allocation_mismatch", "insufficient_independent_units")

    def test_each_domain_not_assessed_vs_present_weak(self):
        for domain in EMPIRICAL_DOMAINS:
            with self.subTest(domain=domain):
                missing = measured_document()
                missing["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[domain]]["status"] = "not_assessed"
                report = assess_organismal_exposure_empirical_input(missing)
                self.assertEqual(report["evidence_gates"][domain]["evidence_status"], "not_assessed")
                self.assertIn("not_assessed", report["evidence_gates"][domain]["blocking_codes"])
        weak_cases = {
            D1: lambda doc: doc["administration_records"][0].update(measured_concentration=None),
            D2: lambda doc: doc["observations"].__setitem__(0, {**doc["observations"][0], "measurement_kind": "proxy"}),
            D3: lambda doc: doc["requirements"][2].update(role="bulk_tissue_concentration"),
            D4: lambda doc: [item.update(critical=False) for item in doc["requirements"] if item["domain"] == D4],
            D5: lambda doc: doc["evidence_ledger"]["persistence_and_clearance"].update(final_horizon=9),
            D6: lambda doc: doc["evidence_ledger"]["excretion_shedding_and_environmental_release"].update(required_requirement_ids=[]),
        }
        for domain, mutation in weak_cases.items():
            with self.subTest(weak=domain):
                doc = measured_document()
                mutation(doc)
                self.assertEqual(self.assert_blocked(doc, domain)["evidence_gates"][domain]["evidence_status"], "insufficient")

    def test_synthetic_and_model_root_provenance_are_distinct(self):
        for kind, status in (("synthetic", "synthetic_only"), ("model", "inferred_only"), ("derived", "inferred_only")):
            with self.subTest(kind=kind):
                doc = measured_document()
                doc["provenance"] = provenance(kind)
                report = assess_organismal_exposure_empirical_input(doc)
                self.assertTrue(all(gate["evidence_status"] == status for gate in report["evidence_gates"].values()))
                self.assertTrue(all("nonmeasured_domain_provenance" in gate["blocking_codes"] for gate in report["evidence_gates"].values()))

    def test_nonmeasured_unit_assay_observation_and_qc_provenance(self):
        mutations = {
            "unit": lambda doc: doc["independent_units"][0].update(provenance=provenance("synthetic")),
            "assay": lambda doc: next(item for item in doc["assays"] if item["domain"] == D2).update(provenance=provenance("model")),
            "observation": lambda doc: next(item for item in doc["observations"] if item["domain"] == D2).update(provenance=provenance("derived")),
            "qc": lambda doc: next(item for item in doc["qc_records"] if item["assay_id"] == "TEST-assay-whole_organism_exposure").update(provenance=provenance("synthetic")),
        }
        for label, mutation in mutations.items():
            with self.subTest(label=label):
                doc = measured_document()
                mutation(doc)
                self.assert_blocked(doc, D2, "nonmeasured_provenance" if label != "qc" else "nonmeasured_qc")

    def test_d1_nominal_only_and_actual_dose_reconciliation(self):
        doc = measured_document()
        doc["administration_records"][0].update(measured_concentration=None, administered_volume=None, actual_delivered_dose=None)
        self.assert_blocked(doc, D1, "actual_dose_unavailable")
        doc = measured_document()
        doc["administration_records"][0]["actual_delivered_dose"] = Decimal("6.0000000000000000001")
        self.assert_blocked(doc, D1, "delivered_dose_reconciliation")
        doc = measured_document()
        doc["administration_records"][0]["assay_id"] = "TEST-assay-nominal"
        with self.assertRaisesRegex(ValueError, "invalid unit, arm, or D1 assay"):
            assess_organismal_exposure_empirical_input(doc)

    def test_d1_actual_times_formulation_lot_qc_and_controls(self):
        doc = measured_document()
        next(item for item in doc["administration_records"] if item["arm_id"] == "TEST-arm-treated" and item["scheduled_time"] == 5)["actual_time"] = Decimal("5.0000000000000000001")
        self.assert_blocked(doc, D1, "actual_dosing_time_mismatch")
        self.assert_blocked(doc, D5, "withdrawal_not_exact_last_administration")
        doc = measured_document()
        extra = copy.deepcopy(doc["administration_records"][0])
        extra.update(administration_id="TEST-unscheduled-dose", scheduled_time=3, actual_time=3)
        doc["administration_records"].append(extra)
        self.assert_blocked(doc, D1, "unscheduled_administration_record")
        doc = measured_document()
        doc["administration_records"][0]["formulation_identity_verified"] = False
        self.assert_blocked(doc, D1, "formulation_identity_unverified")
        doc = measured_document()
        doc["qc_records"] = [item for item in doc["qc_records"] if not (item["assay_id"] == "TEST-assay-administered_dose_accounting" and item["component"] == "lot_preparation")]
        self.assert_blocked(doc, D1, "missing_assay_qc")

    def test_d2_reporter_expression_cannot_substitute_for_analyte(self):
        doc = measured_document()
        requirement = next(item for item in doc["requirements"] if item["domain"] == D2)
        requirement.update(role="expression_product_or_reporter", analyte_id="TEST-reporter")
        next(item for item in doc["assays"] if item["domain"] == D2)["kind"] = "reporter_expression"
        self.assert_blocked(doc, D2, "proxy_role_cannot_substitute", "proxy_assay_cannot_substitute", "missing_required_systemic_analyte")

    def test_d2_model_specific_matrix_and_plant_subgate(self):
        doc = measured_document("animal")
        next(item for item in doc["matrices"] if item["matrix_id"] == "TEST-matrix-plasma")["kind"] = "whole_organism"
        self.assert_blocked(doc, D2, "systemic_matrix_or_analyte_mismatch")
        doc = measured_document("plant")
        next(item for item in doc["matrices"] if item["matrix_id"] == "TEST-matrix-whole")["kind"] = "serum"
        self.assert_blocked(doc, D2, "plant_whole_organism_subgate")

    def test_d3_bulk_reporter_editing_and_delivered_dose_are_distinct(self):
        for role, kind in (
            ("bulk_tissue_concentration", "direct_quantitative_exposure"),
            ("reporter_expression", "reporter_expression"),
            ("editing_efficiency", "editing_efficiency"),
            ("delivered_dose", "nominal_dose"),
        ):
            with self.subTest(role=role):
                doc = measured_document()
                next(item for item in doc["requirements"] if item["domain"] == D3)["role"] = role
                next(item for item in doc["assays"] if item["domain"] == D3)["kind"] = kind
                self.assert_blocked(doc, D3, "proxy_role_cannot_substitute", "missing_direct_target_exposure")

    def test_d4_critical_matrix_required_and_positive_accumulation_visible(self):
        report = self.assert_complete(measured_document())
        positives = report["domain_summaries"][D4]["positive_detection_observation_ids"]
        self.assertTrue(positives)
        self.assertTrue(report["domain_summaries"][D4]["positive_findings_are_visible_not_safety_or_harm"])
        doc = measured_document()
        next(item for item in doc["requirements"] if item["requirement_id"] == "TEST-req-d4-off1")["critical"] = False
        self.assert_blocked(doc, D4, "missing_critical_off_target_matrix")

    def test_serial_domains_and_release_require_nonempty_schedules(self):
        doc = measured_document()
        next(item for item in doc["requirements"] if item["domain"] == D2)["schedule"] = [0]
        self.assert_blocked(doc, D2, "serial_measurements_required")
        doc = measured_document()
        next(item for item in doc["requirements"] if item["domain"] == D3)["schedule"] = [0]
        self.assert_blocked(doc, D3, "serial_measurements_required")
        doc = measured_document()
        next(item for item in doc["requirements"] if item["domain"] == D6)["schedule"] = []
        self.assert_blocked(doc, D6, "empty_requirement_schedule")

    def test_not_applicable_release_domain_is_explicit_not_measured(self):
        doc = measured_document()
        doc["administration_route"]["release_triggers"] = {"excreta": False, "shedding": False, "environmental_release": False}
        applicability = doc["evidence_ledger"]["excretion_shedding_and_environmental_release"]["applicability"]
        applicability.update(excreta=False, shedding=False, environmental_release=False)
        doc["evidence_ledger"]["excretion_shedding_and_environmental_release"]["required_requirement_ids"] = []
        doc["observations"] = [item for item in doc["observations"] if item["domain"] != D6]
        report = self.assert_complete(doc, "explicit-not-applicable-release")
        self.assertEqual(report["evidence_gates"][D6]["evidence_status"], "not_applicable_with_declared_rationale")
        self.assertFalse(report["research_completeness"]["all_six_native_domains_measured_complete"])
        self.assertTrue(report["research_completeness"]["all_six_native_domains_satisfied"])

    def test_d6_all_inapplicable_scope_rejects_selected_requirements_and_occurrences(self):
        for retained in ("requirements_and_observations", "requirements_only", "observations_only"):
            with self.subTest(retained=retained):
                doc = measured_document()
                doc["administration_route"]["release_triggers"] = {
                    "excreta": False, "shedding": False, "environmental_release": False,
                }
                applicability = doc["evidence_ledger"]["excretion_shedding_and_environmental_release"]["applicability"]
                applicability.update(excreta=False, shedding=False, environmental_release=False)
                if retained == "observations_only":
                    doc["evidence_ledger"]["excretion_shedding_and_environmental_release"]["required_requirement_ids"] = []
                if retained == "requirements_only":
                    doc["observations"] = [item for item in doc["observations"] if item["domain"] != D6]
                report = assess_organismal_exposure_empirical_input(doc)
                gate = report["evidence_gates"][D6]
                self.assertIn("applicability_occurrence_mismatch", gate["blocking_codes"])
                self.assertNotEqual(gate["evidence_status"], "not_applicable_with_declared_rationale")
                self.assertFalse(gate["gate_passed_for_research_evidence"])
                completeness = report["research_completeness"]
                self.assertFalse(completeness["gate_passed_for_research_evidence"])
                self.assertFalse(completeness["all_six_native_domains_satisfied"])
                self.assertEqual(completeness["maximum_positive_claim"], "none")
                self.assertIn(D6, completeness["blocking_domains"])
                if retained != "requirements_only":
                    self.assertEqual(len(report["domain_summaries"][D6]["positive_detection_observation_ids"]), 8)

    def test_unrepresentable_exact_dose_total_is_null_with_issue(self):
        doc = measured_document()
        for record in doc["administration_records"]:
            if record["arm_id"] == "TEST-arm-treated":
                record.update(
                    measured_concentration=10 ** 300, administered_volume=1,
                    actual_delivered_dose=10 ** 300, dose_reconciled=True,
                )
        report = self.assert_blocked(doc, D1, "unrepresentable_dose_total")
        totals = [item for item in report["domain_summaries"][D1]["actual_delivered_dose_totals"] if item["arm_id"] == "TEST-arm-treated"]
        self.assertTrue(all(item["actual_delivered_dose_total"] is None for item in totals))
        encode_organismal_exposure_empirical(report)
        doc = measured_document()
        next(item for item in doc["administration_records"] if item["arm_id"] == "TEST-arm-treated" and item["scheduled_time"] == 5)["dose_unit"] = "TEST-other-dose-unit"
        report = self.assert_blocked(doc, D1, "incompatible_dose_units", "dose_unit_mismatch")
        totals = [item for item in report["domain_summaries"][D1]["actual_delivered_dose_totals"] if item["arm_id"] == "TEST-arm-treated"]
        self.assertTrue(any(item["actual_delivered_dose_total"] is None for item in totals))

    def test_d5_first_dose_is_not_last_dose_with_repeated_administration(self):
        doc = measured_document()
        doc["evidence_ledger"]["persistence_and_clearance"].update(withdrawal_start_time=0, last_administration_time=0)
        self.assert_blocked(doc, D5, "withdrawal_not_exact_last_administration", "missing_declining_phase")

    def test_d5_missing_interim_final_and_short_positive_followup(self):
        for target in (6, 10):
            with self.subTest(missing=target):
                doc = measured_document()
                doc["observations"] = [item for item in doc["observations"] if not (item["domain"] == D5 and item["scheduled_time"] == target)]
                self.assert_blocked(doc, D5, "missing_required_observation")
        doc = measured_document()
        for item in doc["requirements"]:
            if item["domain"] == D5:
                item["schedule"] = [4, 6, 9]
        for item in doc["observations"]:
            if item["domain"] == D5 and item["scheduled_time"] == 10:
                item.update(scheduled_time=9, actual_time=9)
        self.assert_blocked(doc, D5, "post_cessation_schedule")

    def test_d5_survivor_stitching_cannot_form_endpoint_set(self):
        doc = measured_document()
        doc["observations"] = [
            item for item in doc["observations"] if not (
                item["domain"] == D5 and item["requirement_id"] == "TEST-req-d5-systemic"
                and item["unit_id"] == "TEST-T2" and item["scheduled_time"] == 10
            )
        ]
        report = self.assert_blocked(doc, D5, "missing_required_observation", "common_completer_mismatch", "insufficient_independent_units")
        treated = next(item for item in report["domain_summaries"][D5]["common_completer_map"] if item["arm_id"] == "TEST-arm-treated")
        self.assertNotIn("TEST-T2", treated["unit_ids"])

    def test_d5_exact_decimal_and_very_large_horizons(self):
        doc = measured_document()
        huge = 10 ** 100
        for item in doc["requirements"]:
            if item["domain"] == D5:
                item["schedule"] = [4, 6, huge]
        for item in doc["observations"]:
            if item["domain"] == D5 and item["scheduled_time"] == 10:
                item.update(scheduled_time=huge, actual_time=huge)
        doc["evidence_ledger"]["persistence_and_clearance"]["final_horizon"] = huge
        report = self.assert_complete(doc, "very-large-exact-horizon")
        self.assertIn(str(huge), encode_organismal_exposure_empirical(report).decode("ascii"))
        doc["evidence_ledger"]["persistence_and_clearance"]["final_horizon"] = huge - 1
        self.assert_blocked(doc, D5, "post_cessation_schedule")
        doc = measured_document()
        next(item for item in doc["observations"] if item["domain"] == D5 and item["scheduled_time"] == 6)["actual_time"] = Decimal("6.0000000000000000000000000001")
        self.assert_blocked(doc, D5, "actual_sampling_time_mismatch")

    def test_d5_source_pk_summary_never_replaces_serial_observations(self):
        doc = measured_document()
        doc["observations"] = [item for item in doc["observations"] if item["requirement_id"] != "TEST-req-d5-systemic"]
        report = self.assert_blocked(doc, D5, "missing_required_observation")
        self.assertEqual(report["input_summary"]["source_pk_summary_count"], 1)
        self.assertEqual(report["domain_summaries"][D5]["source_pk_summary_ids_used_as_serial_observations"], [])

    def test_d6_applicable_missing_incomplete_recovery_and_positive_shedding(self):
        report = self.assert_complete(measured_document())
        self.assertTrue(report["domain_summaries"][D6]["positive_detection_observation_ids"])
        self.assertTrue(all(item["mass_balance_status"] == "incomplete" for item in report["observations"] if item["domain"] == D6))
        doc = measured_document()
        doc["observations"] = [item for item in doc["observations"] if item["domain"] != D6]
        self.assert_blocked(doc, D6, "missing_required_observation")
        doc = measured_document()
        next(item for item in doc["observations"] if item["domain"] == D6)["recovery_fraction"] = None
        self.assert_blocked(doc, D6, "recovery_unknown")

    def test_d6_applicability_rationale_cannot_replace_measurements(self):
        doc = measured_document("plant")
        doc["evidence_ledger"]["excretion_shedding_and_environmental_release"]["required_requirement_ids"] = []
        self.assert_blocked(doc, D6, "applicable_measurements_missing", "missing_required_measurements")
        doc["evidence_ledger"]["excretion_shedding_and_environmental_release"]["applicability"]["environmental_release"] = False
        self.assert_blocked(doc, D6, "applicability_mismatch")

    def test_lod_loq_bounds_are_retained_not_zero_or_clearance(self):
        doc = measured_document()
        observation = next(item for item in doc["observations"] if item["domain"] == D5 and item["scheduled_time"] == 10)
        observation.update(native_value=None, detection_status="below_lod", status_reason="TEST-ONLY below native LOD bound")
        report = self.assert_complete(doc, "bound-is-not-clearance")
        self.assertIn(observation["observation_id"], report["domain_summaries"][D5]["bound_only_observation_ids"])
        self.assertIsNone(observation["native_value"])
        self.assertFalse(report["readiness"]["durable_function_established"])
        self.assertFalse(report["inference_boundaries"]["below_lod_or_loq_treated_as_zero_absence_or_clearance"])

    def test_observed_zero_requires_assessed_denominator_and_null_is_not_zero(self):
        doc = measured_document()
        observation = next(item for item in doc["observations"] if item["domain"] == D2)
        observation.update(native_value=0, detection_status="observed_zero", assessed_sample_count=None)
        self.assert_blocked(doc, D2, "unknown_or_inadequate_denominator")
        self.assertIsNone(observation["assessed_sample_count"])
        doc = measured_document()
        observation = next(item for item in doc["observations"] if item["domain"] == D2)
        observation.update(native_value=None, detection_status="positive")
        with self.assertRaisesRegex(ValueError, "positive detection requires"):
            assess_organismal_exposure_empirical_input(doc)

    def test_missing_unknown_unevaluable_conflicting_and_inferred_remain_distinct(self):
        for status in ("not_assessed", "unknown", "unevaluable", "conflicting"):
            with self.subTest(status=status):
                doc = measured_document()
                next(item for item in doc["observations"] if item["domain"] == D2).update(
                    status=status, status_reason=f"TEST-ONLY {status}", native_value=None, detection_status="not_applicable",
                )
                self.assert_blocked(doc, D2, "observation_not_measured")
        doc = measured_document()
        next(item for item in doc["observations"] if item["domain"] == D2)["direct_measurement"] = False
        self.assert_blocked(doc, D2, "not_direct_measurement")

    def test_n_duplication_never_inflates_independent_units(self):
        doc = measured_document()
        original = next(item for item in doc["observations"] if item["domain"] == D2 and item["unit_id"] == "TEST-T1")
        duplicate = copy.deepcopy(original)
        duplicate["observation_id"] = "TEST-technical-repeat-same-unit"
        doc["observations"].append(duplicate)
        report = self.assert_blocked(doc, D2, "duplicate_serial_or_technical_repeat")
        treated = next(item for item in report["domain_summaries"][D2]["cohort_accounting"] if item["arm_id"] == "TEST-arm-treated")
        self.assertEqual(treated["eligible_independent_unit_n"], 1)
        self.assertEqual(len(doc["independent_units"]), 4)

    def test_one_unit_and_arm_stratum_pooling_fail_closed(self):
        doc = measured_document()
        doc["observations"] = [item for item in doc["observations"] if not (item["domain"] == D2 and item["unit_id"] == "TEST-T2")]
        self.assert_blocked(doc, D2, "insufficient_independent_units")
        doc = measured_document()
        next(item for item in doc["independent_units"] if item["unit_id"] == "TEST-T2")["stratum_id"] = "TEST-other-stratum"
        self.assert_blocked(doc, D2, "unmatched_arm_strata", "insufficient_independent_units")

    def test_failed_qc_and_matrix_effect_are_not_silent(self):
        doc = measured_document()
        next(item for item in doc["qc_records"] if item["assay_id"] == "TEST-assay-target_site_exposure" and item["component"] == "perfusion_washing")["status"] = "failed"
        self.assert_blocked(doc, D3, "qc_not_passed")
        doc = measured_document()
        next(item for item in doc["qc_records"] if item["assay_id"] == "TEST-assay-whole_organism_exposure" and item["component"] == "matrix_effect")["status"] = "not_assessed"
        self.assert_blocked(doc, D2, "qc_not_passed")

    def test_h1_unselected_treated_arm_controls_dose_scope_and_withdrawal(self):
        doc = measured_document()
        treated_arm = next(item for item in doc["arms"] if item["role"] == "treated")
        late_units = []
        for source_id, unit_id in (("TEST-T1", "TEST-late-T1"), ("TEST-T2", "TEST-late-T2")):
            unit = copy.deepcopy(next(item for item in doc["independent_units"] if item["unit_id"] == source_id))
            unit["unit_id"] = unit_id
            late_units.append(unit)
            dose = copy.deepcopy(next(
                item for item in doc["administration_records"]
                if item["unit_id"] == source_id and item["scheduled_time"] == 5
            ))
            dose.update(
                administration_id=f"TEST-late-dose-{unit_id}", unit_id=unit_id,
                arm_id="TEST-arm-treated-late", scheduled_time=20, actual_time=20,
            )
            doc["administration_records"].append(dose)
        doc["independent_units"].extend(late_units)
        late_arm = copy.deepcopy(treated_arm)
        late_arm.update(arm_id="TEST-arm-treated-late", unit_ids=[item["unit_id"] for item in late_units])
        doc["arms"].append(late_arm)
        report = assess_organismal_exposure_empirical_input(doc)
        for domain in EMPIRICAL_DOMAINS:
            with self.subTest(domain=domain):
                self.assertIn("unselected_treated_arm", report["evidence_gates"][domain]["blocking_codes"])
                self.assertFalse(report["evidence_gates"][domain]["gate_passed_for_research_evidence"])
        self.assertIn("unscheduled_administration_record", report["evidence_gates"][D1]["blocking_codes"])
        self.assertIn("withdrawal_not_exact_last_administration", report["evidence_gates"][D5]["blocking_codes"])

    def test_h2_reporter_cannot_satisfy_direct_plant_exposure_branches(self):
        for domain in (D2, D3, D4, D5, D6):
            with self.subTest(model="plant", domain=domain):
                doc = measured_document("plant")
                requirement = next(item for item in doc["requirements"] if item["domain"] == domain)
                requirement["analyte_id"] = "TEST-reporter"
                if domain == D3:
                    requirement["role"] = "target_tissue_concentration"
                    next(item for item in doc["matrices"] if item["matrix_id"] == requirement["matrix_id"])["kind"] = "target_tissue"
                self.assert_blocked(doc, domain, "incompatible_exposure_analyte")
        doc = measured_document("animal")
        next(item for item in doc["requirements"] if item["requirement_id"] == "TEST-req-d2-vector")["analyte_id"] = "TEST-parent"
        self.assert_blocked(doc, D2, "systemic_matrix_or_analyte_mismatch")
        doc = measured_document("animal")
        next(item for item in doc["requirements"] if item["domain"] == D3)["analyte_id"] = "TEST-vector"
        self.assert_blocked(doc, D3, "target_matrix_or_analyte_mismatch")

    def test_h3_treated_and_active_comparator_dose_positive_and_matched_vehicle_zero(self):
        doc = measured_document()
        dose = next(item for item in doc["administration_records"] if item["arm_id"] == "TEST-arm-treated")
        dose.update(measured_concentration=0, actual_delivered_dose=0, dose_reconciled=True)
        self.assert_blocked(doc, D1, "nonpositive_intervention_dose")
        doc = measured_document()
        dose = next(item for item in doc["administration_records"] if item["arm_id"] == "TEST-arm-control")
        dose.update(
            measured_concentration=1, actual_delivered_dose=3,
            nominal_concentration=1, dose_reconciled=True,
        )
        self.assert_blocked(doc, D1, "vehicle_contains_active_intervention")
        doc = measured_document()
        comparator = next(item for item in doc["arms"] if item["arm_id"] == "TEST-arm-control")
        comparator.update(control_kind="active_comparator", formulation_id="TEST-active-comparator-formulation")
        for dose in doc["administration_records"]:
            if dose["arm_id"] == "TEST-arm-control":
                dose.update(
                    formulation_id="TEST-active-comparator-formulation", formulation_role="active_comparator",
                    measured_concentration=1, actual_delivered_dose=3,
                    nominal_concentration=1, dose_reconciled=True,
                )
        self.assert_complete(doc, "declared-active-comparator")
        dose = next(item for item in doc["administration_records"] if item["arm_id"] == "TEST-arm-control")
        dose.update(measured_concentration=0, actual_delivered_dose=0)
        report = self.assert_blocked(doc, D1, "nonpositive_active_comparator_dose")
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")

    def test_h4_formulation_binds_to_intervention_and_each_scoped_arm(self):
        doc = measured_document()
        next(item for item in doc["arms"] if item["arm_id"] == "TEST-arm-treated")["formulation_id"] = "TEST-unrelated-formulation"
        for dose in doc["administration_records"]:
            if dose["arm_id"] == "TEST-arm-treated":
                dose["formulation_id"] = "TEST-unrelated-formulation"
        self.assert_blocked(doc, D1, "formulation_scope_mismatch")
        doc = measured_document()
        next(item for item in doc["administration_records"] if item["arm_id"] == "TEST-arm-treated")["formulation_id"] = "TEST-inconsistent-formulation"
        self.assert_blocked(doc, D1, "formulation_scope_mismatch")

    def test_h5_declared_critical_off_target_cannot_be_deselected(self):
        doc = measured_document()
        requirement = next(item for item in doc["requirements"] if item["requirement_id"] == "TEST-req-d4-off1")
        requirement["prespecified"] = False
        selected = doc["evidence_ledger"]["off_target_biodistribution"]["required_requirement_ids"]
        selected.remove(requirement["requirement_id"])
        self.assert_blocked(doc, D4, "critical_off_target_not_selected", "critical_off_target_not_prespecified")

    def test_h6_persistence_mirrors_every_primary_exposure_scope(self):
        for requirement_id in ("TEST-req-d5-target", "TEST-req-d5-systemic-vector"):
            with self.subTest(removed=requirement_id):
                doc = measured_document()
                doc["evidence_ledger"]["persistence_and_clearance"]["required_requirement_ids"].remove(requirement_id)
                self.assert_blocked(doc, D5, "missing_persistence_scope")

    def test_d5_persistence_matrices_are_model_specific(self):
        for model in ("human", "animal", "plant"):
            with self.subTest(model=model, matrix="valid-model-off-target"):
                doc = measured_document(model)
                source_requirement = next(item for item in doc["requirements"] if item["requirement_id"] == "TEST-req-d5-systemic")
                requirement = copy.deepcopy(source_requirement)
                requirement.update(requirement_id="TEST-req-d5-off-target", matrix_id="TEST-matrix-off1")
                doc["requirements"].append(requirement)
                doc["evidence_ledger"]["persistence_and_clearance"]["required_requirement_ids"].append(requirement["requirement_id"])
                qc_additions = []
                for qc in doc["qc_records"]:
                    if qc["assay_id"] == "TEST-assay-persistence_and_clearance" and qc["matrix_id"] == source_requirement["matrix_id"]:
                        addition = copy.deepcopy(qc)
                        addition.update(
                            qc_id=qc["qc_id"].replace(source_requirement["matrix_id"], "TEST-matrix-off1"),
                            matrix_id="TEST-matrix-off1",
                        )
                        qc_additions.append(addition)
                doc["qc_records"].extend(qc_additions)
                observation_additions = []
                for observation in doc["observations"]:
                    if observation["requirement_id"] == source_requirement["requirement_id"]:
                        addition = copy.deepcopy(observation)
                        addition.update(
                            observation_id=observation["observation_id"].replace(source_requirement["requirement_id"], requirement["requirement_id"]),
                            requirement_id=requirement["requirement_id"],
                        )
                        observation_additions.append(addition)
                doc["observations"].extend(observation_additions)
                self.assert_complete(doc, f"valid-{model}-off-target-persistence")

        cases = (
            ("human", "TEST-matrix-plasma", "off_target_tissue"),
            ("animal", "TEST-matrix-plasma", "accessible_matrix"),
            ("animal", "TEST-matrix-plasma", "whole_organism"),
            ("human", "TEST-matrix-plasma", "whole_organism"),
            ("plant", "TEST-matrix-whole", "plasma"),
        )
        for model, matrix_id, incompatible_kind in cases:
            with self.subTest(model=model, matrix=incompatible_kind):
                doc = measured_document(model)
                next(item for item in doc["matrices"] if item["matrix_id"] == matrix_id)["kind"] = incompatible_kind
                report = self.assert_blocked(doc, D5, "model_specific_persistence_matrix")
                self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
                self.assertIn(D5, report["research_completeness"]["blocking_domains"])

    def test_h7_release_roles_and_matrices_are_model_specific(self):
        doc = measured_document("plant")
        requirement = next(item for item in doc["requirements"] if item["domain"] == D6)
        requirement["role"] = "urine_excretion"
        next(item for item in doc["matrices"] if item["matrix_id"] == requirement["matrix_id"])["kind"] = "urine"
        self.assert_blocked(doc, D6, "model_specific_release_matrix")
        for model in ("human", "animal"):
            with self.subTest(model=model, matrix="pollen"):
                doc = measured_document(model)
                requirement = next(item for item in doc["requirements"] if item["domain"] == D6)
                requirement["role"] = "pollen_release"
                next(item for item in doc["matrices"] if item["matrix_id"] == requirement["matrix_id"])["kind"] = "pollen"
                self.assert_blocked(doc, D6, "model_specific_release_matrix")

    def test_h8_recovery_flag_cannot_waive_numeric_recovery(self):
        for mass_balance_status in ("complete", "incomplete"):
            with self.subTest(mass_balance_status=mass_balance_status):
                doc = measured_document()
                for requirement in doc["requirements"]:
                    if requirement["domain"] == D6:
                        requirement["recovery_required"] = False
                observation = next(item for item in doc["observations"] if item["domain"] == D6)
                observation.update(recovery_fraction=None, mass_balance_status=mass_balance_status)
                codes = ["recovery_unknown"]
                if mass_balance_status == "complete":
                    codes.append("complete_mass_balance_without_recovery")
                self.assert_blocked(doc, D6, *codes)

    def test_h9_exact_lod_loq_value_status_contradictions_block(self):
        doc = measured_document()
        observation = next(item for item in doc["observations"] if item["domain"] == D5 and item["scheduled_time"] == 10)
        observation.update(native_value=Decimal(0), detection_status="observed_zero")
        self.assert_blocked(doc, D5, "observed_zero_with_detection_bound")
        doc = measured_document()
        observation = next(item for item in doc["observations"] if item["domain"] == D5)
        observation.update(native_value=Decimal("0.001"), detection_status="positive")
        self.assert_blocked(doc, D5, "positive_below_lod", "positive_below_loq")

    def test_m1_callable_amount_cannot_exceed_same_unit_sampled_amount(self):
        doc = measured_document()
        observation = next(item for item in doc["observations"] if item["domain"] == D2)
        observation.update(
            sampled_amount=Decimal("1.0000000000000000000"),
            callable_amount=Decimal("1.0000000000000000001"),
        )
        with self.assertRaisesRegex(ValueError, "callable_amount cannot exceed sampled_amount in the same amount_unit"):
            assess_organismal_exposure_empirical_input(doc)

    def test_m2_exact_withdrawal_administration_time_is_not_declining(self):
        doc = measured_document()
        for requirement in doc["requirements"]:
            if requirement["domain"] == D5:
                requirement["schedule"] = [5, 6, 10]
        for observation in doc["observations"]:
            if observation["domain"] == D5 and observation["scheduled_time"] == 4:
                observation.update(scheduled_time=5, actual_time=5)
        self.assert_blocked(doc, D5, "missing_declining_phase")

    def test_m3_unscheduled_and_post_final_observations_block_every_domain(self):
        for domain in (D2, D3, D4, D5, D6):
            with self.subTest(domain=domain, actual_time=20):
                doc = measured_document()
                observation = next(item for item in doc["observations"] if item["domain"] == domain)
                observation.update(scheduled_time=20, actual_time=20)
                codes = ["unscheduled_observation"]
                if domain == D5:
                    codes.append("post_final_observation")
                self.assert_blocked(doc, domain, *codes)

    def test_m4_qc_is_bound_to_exact_assay_matrix_component(self):
        doc = measured_document()
        assay_id = "TEST-assay-persistence_and_clearance"
        doc["qc_records"] = [
            item for item in doc["qc_records"]
            if not (
                item["assay_id"] == assay_id and item["matrix_id"] == "TEST-matrix-target"
                and item["component"] == "matrix_effect"
            )
        ]
        report = self.assert_blocked(doc, D5, "missing_assay_qc")
        self.assertTrue(any(
            item["assay_id"] == assay_id and item["matrix_id"] == "TEST-matrix-plasma"
            and item["component"] == "matrix_effect" and item["status"] == "passed"
            for item in report["qc_records"]
        ))

    def test_private_builder_and_forged_reports_fail_closed(self):
        doc = measured_document()
        report = assess_organismal_exposure_empirical_input(doc)
        self.assertEqual(empirical._build_report(copy.deepcopy(doc)), report)
        self.assertEqual(empirical._validate_emitted_report(copy.deepcopy(report)), report)
        for mutate in (
            lambda forged: forged["evidence_gates"][D5].update(gate_passed_for_research_evidence=False),
            lambda forged: forged["readiness"].update(clinical_ready=True),
            lambda forged: forged["observation_assessments"][0].update(actual_time=999),
            lambda forged: forged["domain_summaries"][D5].update(source_pk_summary_ids_used_as_serial_observations=["forged"]),
        ):
            forged = copy.deepcopy(report)
            mutate(forged)
            with self.assertRaisesRegex(ValueError, "native identities"):
                empirical._validate_emitted_report(forged)
        with self.assertRaisesRegex(ValueError, "missing native report fields"):
            empirical._validate_emitted_report({"schema_id": SCHEMA_ID})

    def test_deterministic_permuted_input_and_canonical_bytes(self):
        doc = measured_document()
        first = assess_organismal_exposure_empirical_input(doc)
        canonical = encode_organismal_exposure_empirical(first)
        for variant in (reverse_arrays(doc), reverse_arrays(reverse_arrays(doc))):
            self.assertEqual(encode_organismal_exposure_empirical(assess_organismal_exposure_empirical_input(variant)), canonical)
        roundtrip = load_organismal_exposure_empirical_input(self._write_temp(canonical))
        self.assertEqual(roundtrip, json.loads(canonical, parse_float=Decimal, parse_int=int))
        self.assertEqual(empirical._validate_emitted_report(roundtrip), first)

    def _write_temp(self, raw):
        directory = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(directory))
        path = Path(directory) / "artifact.json"
        path.write_bytes(raw)
        return path

    def test_strict_schema_and_numeric_errors(self):
        doc = measured_document()
        doc["schema_id"] = "wrong"
        with self.assertRaisesRegex(ValueError, "schema_id must be"):
            assess_organismal_exposure_empirical_input(doc)
        doc = measured_document()
        doc["observations"][0]["assessed_sample_count"] = True
        with self.assertRaisesRegex(ValueError, "booleans are not integers"):
            assess_organismal_exposure_empirical_input(doc)
        doc = measured_document()
        doc["observations"][0]["actual_time"] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite"):
            assess_organismal_exposure_empirical_input(doc)
        doc = measured_document()
        doc["observations"][0]["actual_time"] = 10 ** 400
        with self.assertRaisesRegex(ValueError, "native decimal/digit bound"):
            assess_organismal_exposure_empirical_input(doc)

    def test_loader_rejects_nonfinite_duplicate_nesting_and_size(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for raw, pattern in (
                (b'{"x":1,"x":2}', "duplicate JSON object key"),
                (b'{"x":NaN}', "non-finite JSON number"),
                (b'{"x":Infinity}', "non-finite JSON number"),
                (b'{"x":1e9999}', "native bound|native decimal/digit bound"),
                (b'{"x":1e-9999}', "native bound|native decimal/digit bound"),
                (b"\xff{}", "must be UTF-8 JSON"),
                (b"[" * 10000 + b"]" * 10000, "nesting is too deep|nesting exceeds"),
            ):
                path.write_bytes(raw)
                with self.subTest(raw=raw[:20]), self.assertRaisesRegex(ValueError, pattern):
                    load_organismal_exposure_empirical_input(path)
            path.write_bytes(b" " * 100)
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 10), self.assertRaisesRegex(ValueError, "exceeds 10 bytes"):
                load_organismal_exposure_empirical_input(path)

    def test_resource_ceilings_and_bounded_gaps(self):
        for constant, limit, pattern in (
            ("MAX_UNITS", 0, "independent_units exceeds 0"),
            ("MAX_ARMS", 0, "arms exceeds 0"),
            ("MAX_ANALYTES", 0, "analytes exceeds 0"),
            ("MAX_MATRICES", 0, "matrices exceeds 0"),
            ("MAX_REQUIREMENTS", 0, "requirements exceeds 0"),
            ("MAX_ASSAYS", 0, "assays exceeds 0"),
            ("MAX_QC_RECORDS", 0, "qc_records exceeds 0"),
            ("MAX_OBSERVATIONS", 0, "observations exceeds 0"),
            ("MAX_DOSE_RECORDS", 0, "administration_records exceeds 0"),
            ("MAX_PK_SUMMARIES", 0, "source_pk_summaries exceeds 0"),
            ("MAX_OBSERVATIONS_PER_UNIT", 1, "exceed 1"),
            ("MAX_SCHEDULE_ASSESSMENTS", 0, "schedule exceeds 0"),
        ):
            with self.subTest(constant=constant), mock.patch.object(empirical, constant, limit), self.assertRaisesRegex(ValueError, pattern):
                assess_organismal_exposure_empirical_input(measured_document())
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS", 1), self.assertRaisesRegex(ValueError, "pre-materialization budget"):
            assess_organismal_exposure_empirical_input(measured_document())
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 1), self.assertRaisesRegex(ValueError, "blocking reasons"):
            assess_organismal_exposure_empirical_input(synthetic_document())
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 20), self.assertRaisesRegex(ValueError, "serialized bytes"):
            encode_organismal_exposure_empirical({"payload": "x" * 100})
        doc = measured_document()
        doc["observations"] = [item for item in doc["observations"] if not (item["domain"] == D2 and item["unit_id"] in ("TEST-T1", "TEST-T2"))]
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 2):
            summary = assess_organismal_exposure_empirical_input(doc)["domain_summaries"][D2]
            self.assertGreater(summary["gap_count"], 2)
            self.assertEqual(len(summary["gaps"]), 2)
            self.assertTrue(summary["gaps_truncated"])

    def test_demo_is_visibly_synthetic_failing_and_not_biological_evidence(self):
        self.assertTrue(EXAMPLE_PATH.is_file())
        doc = load_organismal_exposure_empirical_input(EXAMPLE_PATH)
        self.assertEqual(doc["provenance"]["record_kind"], "synthetic")
        self.assertIn("SYNTHETIC", doc["dataset_id"])
        report = assess_organismal_exposure_empirical_input(doc)
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertTrue(all(gate["evidence_status"] == "not_assessed" for gate in report["evidence_gates"].values()))
        self.assertTrue(all(value is False for value in report["readiness"].values()))

    def test_cli_help_stdout_file_replay_no_clobber_race_and_malformed(self):
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
            main(["assess-organismal-exposure-evidence", "--help"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn("baseevidence-organismal-exposure-empirical-input/1", stdout.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.json"
            dataset.write_bytes(encoded(measured_document()))
            outputs = []
            for name in ("first.json", "second.json"):
                target = root / name
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main(["assess-organismal-exposure-evidence", "--dataset", str(dataset), "--out", str(target)]), 0)
                self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            original = (root / "first.json").read_bytes()
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-organismal-exposure-evidence", "--dataset", str(dataset), "--out", str(root / "first.json")])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("append-only", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertEqual((root / "first.json").read_bytes(), original)
            racing = root / "racing.json"
            real_write = cli_module._write_exclusive

            def competing_write(path, block):
                path.write_bytes(b"winner-bytes")
                return real_write(path, block)

            with mock.patch.object(cli_module, "_write_exclusive", side_effect=competing_write), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-organismal-exposure-evidence", "--dataset", str(dataset), "--out", str(racing)])
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(racing.read_bytes(), b"winner-bytes")
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "missing.json")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-organismal-exposure-evidence", "--dataset", str(dataset), "--out", str(dangling)])
            self.assertIn("append-only", stderr.getvalue())
            self.assertTrue(dangling.is_symlink())
            malformed = root / "malformed.json"
            malformed.write_bytes(b'{"x":NaN}')
            absent = root / "absent" / "report.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-organismal-exposure-evidence", "--dataset", str(malformed), "--out", str(absent)])
            self.assertIn("non-finite JSON number", stderr.getvalue())
            self.assertFalse(absent.exists())

    def test_demo_cli_is_deterministic_and_failing(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "demo-report.json"
            with redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main(["assess-organismal-exposure-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)]), 0)
            self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
            report = json.loads(target.read_bytes())
            self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
            self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")


if __name__ == "__main__":
    unittest.main()
