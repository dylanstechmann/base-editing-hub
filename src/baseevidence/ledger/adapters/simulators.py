"""Wave 11-15 simulator and calibration adapters (clonal, spatial, epigenetic, calibration, pigmentation)."""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from typing import Any

from baseevidence import (
    _simulator_core,
    clonal_dynamics,
    epigenetic_calibration,
    epigenetic_dynamics,
    pigmentation_dynamics,
    spatial_clonal_dynamics,
)

from ..config import LedgerConfig
from ..helpers import (
    SourcePlan,
    _base_source,
    _boolean,
    _count,
    _json_exact_equal,
    _mapping,
    _measured_domain,
    _sequence,
    _string_array,
    _text,
)
from ..vocab import (
    CALIBRATION_DOMAINS,
    CALIBRATION_GATE_NAMES,
    CALIBRATION_SCHEMA,
    CLONAL_DOMAIN,
    CLONAL_SCHEMA,
    EPIGENETIC_DOMAIN,
    EPIGENETIC_SCHEMA,
    PIGMENTATION_DOMAINS,
    PIGMENTATION_GATE_NAMES,
    PIGMENTATION_SCHEMA,
    SPATIAL_DOMAIN,
    SPATIAL_SCHEMA,
)


def _model_domain(
    domain: str,
    pointer: str,
    identifiers: dict[str, list[str]],
    id_statuses: list[dict[str, str]],
    *,
    version: int = 1,
) -> dict[str, Any]:
    base = {
        "domain": domain,
        "json_pointer": pointer,
        "evidence_status": "present_model_only",
        "native_statuses": ["present_model_only"],
        "identifier_inventory": identifiers,
        "native_identifier_statuses": id_statuses,
        "native_gate": None,
    }
    if version >= 2:
        return base
    return {
        **base,
        "native_evidence_snapshot": {"in_silico_only": True, "evidence_status": "present_model_only"},
        "native_gate_snapshot": None,
    }


def _validate_claim_gate_map(value: Any, name: str, *, expected_status: str) -> dict[str, Any]:
    gates = _mapping(value, name)
    validated: dict[str, Any] = {}
    for gate_name in sorted(gates):
        gate = _mapping(gates[gate_name], f"{name}.{gate_name}")
        keys_missing = {"status", "claim_supported", "blocking_reasons"} - gate.keys()
        keys_extra = gate.keys() - {"status", "claim_supported", "blocking_reasons"}
        if keys_missing:
            raise ValueError(f"{name}.{gate_name} is missing required field(s): {', '.join(sorted(keys_missing))}")
        if keys_extra:
            raise ValueError(f"{name}.{gate_name} has unknown field(s): {', '.join(sorted(keys_extra))}")
        if gate["status"] != expected_status:
            raise ValueError(f"{name}.{gate_name}.status must be {expected_status}")
        if _boolean(gate["claim_supported"], f"{name}.{gate_name}.claim_supported") is not False:
            raise ValueError(f"{name}.{gate_name}.claim_supported must remain false")
        reasons = _string_array(gate["blocking_reasons"], f"{name}.{gate_name}.blocking_reasons")
        if not reasons:
            raise ValueError(f"{name}.{gate_name}.blocking_reasons must be nonempty")
        validated[gate_name] = {
            "status": gate["status"],
            "claim_supported": False,
            "blocking_reasons": reasons,
        }
    return validated


def _validate_false_readiness(value: Any, name: str, expected_keys: set[str]) -> dict[str, bool]:
    readiness = _mapping(value, name)
    if set(readiness) != expected_keys:
        missing = sorted(expected_keys - readiness.keys())
        extra = sorted(readiness.keys() - expected_keys)
        if missing:
            raise ValueError(f"{name} is missing required field(s): {', '.join(missing)}")
        raise ValueError(f"{name} has unknown field(s): {', '.join(extra)}")
    return {key: _boolean(readiness[key], f"{name}.{key}") for key in sorted(readiness)}


def _to_v2_source(
    result: dict[str, Any],
    *,
    native_scope: Any = None,
    native_scope_key: str | None = None,
    registry_counts: Mapping[str, int] | None = None,
) -> dict[str, Any]:
    """Project a simulator/calibration source into the compact /2 envelope."""
    domains_v2 = []
    id_index: dict[str, dict[str, list[str]]] = {}
    domain_gates: dict[str, Any] = {}
    for dom in result.get("native_domains", ()):
        dom_copy = {
            "domain": dom["domain"],
            "json_pointer": dom["json_pointer"],
            "evidence_status": dom["evidence_status"],
            "native_statuses": dom["native_statuses"],
            "identifier_inventory": dom["identifier_inventory"],
            "native_identifier_statuses": dom["native_identifier_statuses"],
            "native_gate": dom["native_gate"],
        }
        domains_v2.append(dom_copy)
        id_index[dom["domain"]] = dom["identifier_inventory"]
        domain_gates[dom["domain"]] = {
            "evidence_status": dom["evidence_status"],
            "native_gate": dom["native_gate"],
        }
    compact = dict(result)
    compact["native_domains"] = domains_v2
    compact["native_scope"] = native_scope
    compact["native_scope_key"] = native_scope_key or result["schema_id"]
    compact["native_registry_counts"] = dict(registry_counts or {})
    compact["native_domain_gates"] = domain_gates
    compact["native_identifier_index"] = id_index
    return compact


# ---------------------------------------------------------------------------
# Wave 11: Clonal Dynamics
# ---------------------------------------------------------------------------

def preflight_clonal(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
    del facade
    kind = "deterministic_fixed_population_clonal_dynamics_scenario_arithmetic"
    if document.get("model_kind") != kind or document.get("in_silico_only") is not True:
        raise ValueError(f"source {source_id} has inconsistent clonal model identity")
    scenarios = _sequence(document.get("scenarios"), f"source {source_id}.scenarios")
    if not scenarios:
        raise ValueError(f"source {source_id}.scenarios must be nonempty")
    if len(scenarios) > clonal_dynamics.MAX_SCENARIOS:
        raise ValueError(
            f"source {source_id}.scenarios exceeds {clonal_dynamics.MAX_SCENARIOS} scenarios"
        )
    for scenario_index, raw_scenario in enumerate(scenarios):
        scenario = _mapping(raw_scenario, f"source {source_id}.scenarios[{scenario_index}]")
        clones = _sequence(
            scenario.get("clones"),
            f"source {source_id}.scenarios[{scenario_index}].clones",
        )
        if not clones:
            raise ValueError(f"source {source_id}.scenarios[{scenario_index}].clones must be nonempty")
        if len(clones) > clonal_dynamics.MAX_CLONES_PER_SCENARIO:
            raise ValueError(
                f"source {source_id}.scenarios[{scenario_index}].clones exceeds "
                f"{clonal_dynamics.MAX_CLONES_PER_SCENARIO} clones"
            )
    return SourcePlan(
        source_id=source_id,
        schema_id=CLONAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=document,
    )


def adapt_clonal(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        preflight_clonal(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    else:
        document = plan.report
    kind = "deterministic_fixed_population_clonal_dynamics_scenario_arithmetic"
    scenarios = document["scenarios"]
    scenario_ids: list[str] = []
    clone_ids: set[str] = set()
    locus_ids: set[str] = set()
    id_statuses: list[dict[str, str]] = []
    for scenario_index, scenario in enumerate(scenarios):
        scenario_ids.append(_text(scenario.get("id"), f"source {source_id} scenario id"))
        for clone_index, raw_clone in enumerate(scenario["clones"]):
            clone = _mapping(raw_clone, f"source {source_id} clone[{clone_index}]")
            _text(clone.get("id"), f"source {source_id} clone id")
            clone_ids.add(clone["id"])
            locus = _text(clone.get("locus"), f"source {source_id} clone locus")
            locus_ids.add(locus)
            id_statuses.append({
                "id_kind": "locus_id",
                "id": locus,
                "status": "present_model_only",
                "json_pointer": f"/scenarios/{scenario_index}/clones/{clone_index}/locus",
            })
    if len(set(scenario_ids)) != len(scenario_ids):
        raise ValueError(f"source {source_id} has duplicate scenario IDs")
    result = _base_source(source_id, CLONAL_SCHEMA, "model_kind", kind, pin, scope_id)
    result.update({
        "native_identifier_inventory": {
            "scenario_ids": sorted(scenario_ids),
            "clone_ids": sorted(clone_ids),
            "region_ids": [],
            "locus_ids": sorted(locus_ids),
            "axis_ids": [],
            "series_ids": [],
        },
        "native_comparison_direction": "scenario_minus_first_baseline",
        "native_comparison_basis": _text(
            document.get("comparison_basis"),
            f"source {source_id}.comparison_basis",
            maximum=4000,
        ),
        "native_state_semantics": _text(
            document.get("state_representation"),
            f"source {source_id}.state_representation",
            maximum=4000,
        ),
        "native_domains": [
            _model_domain(
                CLONAL_DOMAIN,
                "/scenarios",
                {"region_ids": [], "locus_ids": sorted(locus_ids), "axis_ids": []},
                id_statuses,
                version=version,
            )
        ],
        "native_claim_gates": {},
        "native_readiness": {},
        "native_limitations": _string_array(
            document.get("limitations"), f"source {source_id}.limitations",
        ),
    })
    if version >= 2:
        return _to_v2_source(
            result,
            registry_counts={"scenarios": len(scenario_ids), "clones": len(clone_ids)},
        )
    return result


# ---------------------------------------------------------------------------
# Wave 12: Spatial Clonal Dynamics
# ---------------------------------------------------------------------------

def preflight_spatial(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
    del facade
    kind = "normalized_global_mass_replicator_then_synchronous_directed_movement"
    if document.get("model_kind") != kind or document.get("in_silico_only") is not True:
        raise ValueError(f"source {source_id} has inconsistent spatial-clonal model identity")
    scenarios = _sequence(document.get("scenarios"), f"source {source_id}.scenarios")
    if not scenarios:
        raise ValueError(f"source {source_id}.scenarios must be nonempty")
    if len(scenarios) > spatial_clonal_dynamics.MAX_SCENARIOS:
        raise ValueError(
            f"source {source_id}.scenarios exceeds {spatial_clonal_dynamics.MAX_SCENARIOS} scenarios"
        )
    for scenario_index, raw_scenario in enumerate(scenarios):
        scenario = _mapping(raw_scenario, f"source {source_id}.scenarios[{scenario_index}]")
        regions = _sequence(
            scenario.get("regions"),
            f"source {source_id}.scenarios[{scenario_index}].regions",
        )
        if not regions:
            raise ValueError(f"source {source_id}.scenarios[{scenario_index}].regions must be nonempty")
        if len(regions) > spatial_clonal_dynamics.MAX_REGIONS_PER_SCENARIO:
            raise ValueError(
                f"source {source_id}.scenarios[{scenario_index}].regions exceeds "
                f"{spatial_clonal_dynamics.MAX_REGIONS_PER_SCENARIO} regions"
            )
        for region_index, raw_region in enumerate(regions):
            region = _mapping(raw_region, f"source {source_id} region[{region_index}]")
            clones = _sequence(region.get("clones"), f"source {source_id} region clones")
            if not clones:
                raise ValueError(f"source {source_id} region clones must be nonempty")
            if len(clones) > spatial_clonal_dynamics.MAX_CLONES_PER_SCENARIO:
                raise ValueError(
                    f"source {source_id} region clones exceed "
                    f"{spatial_clonal_dynamics.MAX_CLONES_PER_SCENARIO} clones"
                )
    return SourcePlan(
        source_id=source_id,
        schema_id=SPATIAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=document,
    )


def adapt_spatial(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        preflight_spatial(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    else:
        document = plan.report
    kind = "normalized_global_mass_replicator_then_synchronous_directed_movement"
    expected_claims = {
        "spatial_delivery_editing",
        "clone_movement",
        "tissue_function",
        "oncogenic_outcomes",
        "clinical_readiness",
    }
    raw_claims = _mapping(document.get("claim_assessment"), f"source {source_id}.claim_assessment")
    if set(raw_claims) != expected_claims:
        raise ValueError(f"source {source_id} claim_assessment has an unsupported inventory")
    claims = _validate_claim_gate_map(
        raw_claims, f"source {source_id}.claim_assessment", expected_status="not_assessed",
    )
    scenarios = document["scenarios"]
    scenario_ids: list[str] = []
    clone_ids: set[str] = set()
    region_ids: set[str] = set()
    locus_ids: set[str] = set()
    id_statuses: list[dict[str, str]] = []
    for scenario_index, scenario in enumerate(scenarios):
        scenario_ids.append(_text(scenario.get("id"), f"source {source_id} scenario id"))
        for region_index, region in enumerate(scenario["regions"]):
            region_id = _text(region.get("id"), f"source {source_id} region id")
            region_ids.add(region_id)
            id_statuses.append({
                "id_kind": "region_id",
                "id": region_id,
                "status": "present_model_only",
                "json_pointer": f"/scenarios/{scenario_index}/regions/{region_index}/id",
            })
            for clone_index, raw_clone in enumerate(region["clones"]):
                clone = _mapping(raw_clone, f"source {source_id} spatial clone[{clone_index}]")
                clone_ids.add(_text(clone.get("id"), f"source {source_id} clone id"))
                locus = _text(clone.get("locus"), f"source {source_id} clone locus")
                locus_ids.add(locus)
                id_statuses.append({
                    "id_kind": "locus_id",
                    "id": locus,
                    "status": "present_model_only",
                    "json_pointer": f"/scenarios/{scenario_index}/regions/{region_index}/clones/{clone_index}/locus",
                })
    if len(set(scenario_ids)) != len(scenario_ids):
        raise ValueError(f"source {source_id} has duplicate scenario IDs")
    result = _base_source(source_id, SPATIAL_SCHEMA, "model_kind", kind, pin, scope_id)
    result.update({
        "native_identifier_inventory": {
            "scenario_ids": sorted(scenario_ids),
            "clone_ids": sorted(clone_ids),
            "region_ids": sorted(region_ids),
            "locus_ids": sorted(locus_ids),
            "axis_ids": [],
            "series_ids": [],
        },
        "native_comparison_direction": "scenario_minus_first_baseline",
        "native_comparison_basis": _text(
            document.get("comparison_basis"), f"source {source_id}.comparison_basis", maximum=4000,
        ),
        "native_state_semantics": _text(
            document.get("state_representation"), f"source {source_id}.state_representation", maximum=4000,
        ),
        "native_surveillance_semantics": _text(
            document.get("surveillance_semantics"), f"source {source_id}.surveillance_semantics", maximum=4000,
        ),
        "native_domains": [
            _model_domain(
                SPATIAL_DOMAIN,
                "/scenarios",
                {"region_ids": sorted(region_ids), "locus_ids": sorted(locus_ids), "axis_ids": []},
                id_statuses,
                version=version,
            )
        ],
        "native_claim_gates": claims,
        "native_readiness": {},
        "native_limitations": _string_array(
            document.get("limitations"), f"source {source_id}.limitations",
        ),
    })
    if version >= 2:
        return _to_v2_source(
            result,
            registry_counts={"scenarios": len(scenario_ids), "regions": len(region_ids), "clones": len(clone_ids)},
        )
    return result


# ---------------------------------------------------------------------------
# Wave 13: Epigenetic Dynamics
# ---------------------------------------------------------------------------

def preflight_epigenetic(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
    del facade
    kind = "deterministic_independent_normalized_epigenetic_state_scenario_arithmetic"
    if document.get("model_kind") != kind or document.get("in_silico_only") is not True:
        raise ValueError(f"source {source_id} has inconsistent epigenetic model identity")
    scenarios = _sequence(document.get("scenarios"), f"source {source_id}.scenarios")
    if not scenarios:
        raise ValueError(f"source {source_id}.scenarios must be nonempty")
    if len(scenarios) > epigenetic_dynamics.MAX_SCENARIOS:
        raise ValueError(
            f"source {source_id}.scenarios exceeds {epigenetic_dynamics.MAX_SCENARIOS} scenarios"
        )
    for scenario_index, raw_scenario in enumerate(scenarios):
        scenario = _mapping(raw_scenario, f"source {source_id}.scenarios[{scenario_index}]")
        states = _sequence(
            scenario.get("states"),
            f"source {source_id}.scenarios[{scenario_index}].states",
        )
        if not states:
            raise ValueError(f"source {source_id}.scenarios[{scenario_index}].states must be nonempty")
        if len(states) > epigenetic_dynamics.MAX_STATES_PER_SCENARIO:
            raise ValueError(
                f"source {source_id}.scenarios[{scenario_index}].states exceeds "
                f"{epigenetic_dynamics.MAX_STATES_PER_SCENARIO} states"
            )
    return SourcePlan(
        source_id=source_id,
        schema_id=EPIGENETIC_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=document,
    )


def adapt_epigenetic(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        preflight_epigenetic(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    else:
        document = plan.report
    kind = "deterministic_independent_normalized_epigenetic_state_scenario_arithmetic"
    scenarios = document["scenarios"]
    scenario_ids: list[str] = []
    axis_ids: set[str] = set()
    id_statuses: list[dict[str, str]] = []
    for scenario_index, scenario in enumerate(scenarios):
        scenario_ids.append(_text(scenario.get("id"), f"source {source_id} scenario id"))
        for state_index, raw_state in enumerate(scenario["states"]):
            state = _mapping(raw_state, f"source {source_id} state[{state_index}]")
            axis_id = _text(state.get("id"), f"source {source_id} state id")
            axis_ids.add(axis_id)
            id_statuses.append({
                "id_kind": "axis_id",
                "id": axis_id,
                "status": "present_model_only",
                "json_pointer": f"/scenarios/{scenario_index}/states/{state_index}/id",
            })
    if len(set(scenario_ids)) != len(scenario_ids):
        raise ValueError(f"source {source_id} has duplicate scenario IDs")
    result = _base_source(source_id, EPIGENETIC_SCHEMA, "model_kind", kind, pin, scope_id)
    result.update({
        "native_identifier_inventory": {
            "scenario_ids": sorted(scenario_ids),
            "clone_ids": [],
            "region_ids": [],
            "locus_ids": [],
            "axis_ids": sorted(axis_ids),
            "series_ids": [],
        },
        "native_comparison_direction": "scenario_minus_first_baseline",
        "native_comparison_basis": _text(
            document.get("comparison_basis"), f"source {source_id}.comparison_basis", maximum=4000,
        ),
        "native_state_semantics": _text(
            document.get("post_withdrawal_basis"), f"source {source_id}.post_withdrawal_basis", maximum=4000,
        ),
        "native_surrogate_semantics": _text(
            document.get("surrogate_marker_interpretation"),
            f"source {source_id}.surrogate_marker_interpretation",
            maximum=4000,
        ),
        "native_domains": [
            _model_domain(
                EPIGENETIC_DOMAIN,
                "/scenarios",
                {"region_ids": [], "locus_ids": [], "axis_ids": sorted(axis_ids)},
                id_statuses,
                version=version,
            )
        ],
        "native_claim_gates": {},
        "native_readiness": {},
        "native_limitations": _string_array(
            document.get("limitations"), f"source {source_id}.limitations",
        ),
    })
    if version >= 2:
        return _to_v2_source(
            result,
            registry_counts={"scenarios": len(scenario_ids), "axes": len(axis_ids)},
        )
    return result


# ---------------------------------------------------------------------------
# Wave 14: Epigenetic Calibration (uses _simulator_core + public constants)
# ---------------------------------------------------------------------------

def _validate_calibration_provenance(value: Any, name: str) -> dict[str, Any]:
    return _simulator_core.validate_evidence_provenance(
        value,
        name,
        record_kinds=epigenetic_calibration.RECORD_KINDS,
        extra_fields=(("assay", 1000), ("value_unit", 100), ("time_unit", 100)),
    )


def _validate_calibration_axes(
    raw_axes: Sequence[Any], dataset_provenance: Mapping[str, Any], source_id: str,
) -> list[dict[str, Any]]:
    if not raw_axes:
        raise ValueError(f"source {source_id}.axes must be nonempty")
    if len(raw_axes) > epigenetic_calibration.MAX_AXES:
        raise ValueError(f"source {source_id}.axes exceeds {epigenetic_calibration.MAX_AXES} axes")
    axes: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, raw_axis in enumerate(raw_axes):
        name = f"source {source_id}.axes[{index}]"
        axis = _mapping(raw_axis, name)
        axis_id = _text(axis.get("axis_id"), f"{name}.axis_id")
        if axis_id in seen:
            raise ValueError(f"source {source_id} has duplicate axis id: {axis_id}")
        seen.add(axis_id)
        kind = axis.get("kind")
        if kind not in epigenetic_calibration.STATE_KINDS:
            raise ValueError(f"{name}.kind is unsupported")
        prov = _validate_calibration_provenance(axis.get("provenance"), f"{name}.provenance")
        if prov["value_unit"] != "normalized_fraction" or prov["time_unit"] != dataset_provenance["time_unit"]:
            raise ValueError(f"{name}.provenance units are inconsistent")
        axes.append({"axis_id": axis_id, "kind": kind, "provenance": prov})
    return axes


def _validate_calibration_fit_inventory(
    document: Mapping[str, Any], raw_axes: Sequence[Any], source_id: str,
) -> tuple[int, list[bool]]:
    total_series = 0
    total_fitted = 0
    total_observations = 0
    all_donors: set[str] = set()
    fitted_donors: set[str] = set()
    all_series_ids: list[str] = []
    axis_adequacy: list[bool] = []
    for axis_index, raw_axis in enumerate(raw_axes):
        axis = _mapping(raw_axis, f"source {source_id}.axes[{axis_index}]")
        fits = _sequence(axis.get("series_fits"), f"source {source_id}.axes[{axis_index}].series_fits")
        axis_name = f"source {source_id}.axes[{axis_index}]"
        _count(axis.get("declared_series_count"), f"{axis_name}.declared_series_count", minimum=0, maximum=256)
        if axis["declared_series_count"] != len(fits):
            raise ValueError(f"{axis_name} declared_series_count disagrees with its fit inventory")
        donor_ids = sorted({
            _text(_mapping(fit, f"{axis_name} series fit").get("donor_id"), f"{axis_name} donor id")
            for fit in fits
        })
        fitted_ids: list[str] = []
        fitted_donor_ids: list[str] = []
        inadequate_series: list[str] = []
        fits_by_donor: dict[str, list[Mapping[str, Any]]] = {}
        for fit_index, raw_fit in enumerate(fits):
            fit = _mapping(raw_fit, f"{axis_name}.series_fits[{fit_index}]")
            series_id = _text(fit.get("series_id"), f"{axis_name} series id")
            donor_id = _text(fit.get("donor_id"), f"{axis_name} donor id")
            parameter_fit = fit.get("parameter_fit")
            if parameter_fit is not None:
                _mapping(parameter_fit, f"{axis_name}.series_fits[{fit_index}].parameter_fit")
                fitted_ids.append(series_id)
                fitted_donor_ids.append(donor_id)
                fits_by_donor.setdefault(donor_id, []).append(fit)
                if fit.get("fit_status") != "exploratory_fit":
                    raise ValueError(f"{axis_name} fitted series must retain exploratory_fit status")
            elif fit.get("fit_status") not in ("insufficient_data", "not_identifiable"):
                raise ValueError(f"{axis_name} null parameter fit has inconsistent fit_status")
            adequate = _boolean(
                fit.get("adequate_for_research_parameterization"),
                f"{axis_name}.series_fits[{fit_index}].adequate_for_research_parameterization",
            )
            if adequate and parameter_fit is None:
                raise ValueError(f"{axis_name} null parameter fit cannot be adequate")
            if not adequate:
                inadequate_series.append(series_id)
            total_observations += _count(
                fit.get("observed_n"), f"{axis_name}.series_fits[{fit_index}].observed_n", minimum=0, maximum=512,
            )
            all_series_ids.append(series_id)
            fits_by_donor.setdefault(donor_id, [])
        if len(set(all_series_ids)) != len(all_series_ids):
            raise ValueError(f"source {source_id} has duplicate series IDs")
        if len(all_series_ids) > epigenetic_calibration.MAX_SERIES:
            raise ValueError(f"source {source_id} exceeds {epigenetic_calibration.MAX_SERIES} series")
        unique_fitted_donors = sorted(set(fitted_donor_ids))
        _count(axis.get("declared_independent_donor_count"), f"{axis_name}.declared_independent_donor_count", minimum=0, maximum=256)
        _count(axis.get("fitted_series_count"), f"{axis_name}.fitted_series_count", minimum=0, maximum=256)
        _count(axis.get("fitted_independent_donor_count"), f"{axis_name}.fitted_independent_donor_count", minimum=0, maximum=256)
        if (
            axis["declared_independent_donor_count"] != len(donor_ids)
            or axis["fitted_series_count"] != len(fitted_ids)
            or axis["fitted_independent_donor_count"] != len(unique_fitted_donors)
        ):
            raise ValueError(f"{axis_name} fit or donor counts disagree with its fit inventory")
        support_reasons: list[str] = []
        if len(unique_fitted_donors) < 2:
            support_reasons.append("Fewer than 2 independent donors produced a longitudinal fit.")
        if inadequate_series:
            support_reasons.append(
                "One or more series are sparse, non-identifiable, boundary-limited, or below descriptive fit-quality thresholds: "
                + ", ".join(inadequate_series)
            )
        if _string_array(axis.get("support_blocking_reasons"), f"{axis_name}.support_blocking_reasons") != support_reasons:
            raise ValueError(f"{axis_name}.support_blocking_reasons disagree with native fit support")
        adequate_axis = _boolean(
            axis.get("adequate_multi_donor_support_and_quality"),
            f"{axis_name}.adequate_multi_donor_support_and_quality",
        )
        if adequate_axis is not (not support_reasons):
            raise ValueError(f"{axis_name} adequate support flag disagrees with its blocking reasons")
        axis_adequacy.append(adequate_axis)
        raw_donor_summaries = _sequence(axis.get("donor_summaries"), f"{axis_name}.donor_summaries")
        donor_summaries = [_mapping(item, f"{axis_name} donor summary") for item in raw_donor_summaries]
        summary_donor_ids = sorted(_text(item.get("donor_id"), f"{axis_name} donor summary donor id") for item in donor_summaries)
        if summary_donor_ids != unique_fitted_donors:
            raise ValueError(f"{axis_name} donor summaries disagree with fitted donors")
        for donor_id in unique_fitted_donors:
            summary = next(item for item in donor_summaries if item.get("donor_id") == donor_id)
            donor_fits = fits_by_donor[donor_id]
            expected_series = [fit["series_id"] for fit in donor_fits]
            if _string_array(summary.get("series_ids"), f"{axis_name} donor summary series_ids") != expected_series:
                raise ValueError(f"{axis_name} donor summary series inventory disagrees")
            _count(summary.get("fitted_series_count"), f"{axis_name} donor summary fitted_series_count", minimum=0, maximum=256)
            _count(summary.get("adequate_series_count"), f"{axis_name} donor summary adequate_series_count", minimum=0, maximum=256)
            if (
                summary["fitted_series_count"] != len(donor_fits)
                or summary["adequate_series_count"] != sum(fit["adequate_for_research_parameterization"] for fit in donor_fits)
            ):
                raise ValueError(f"{axis_name} donor summary fit counts disagree")
        total_series += len(fits)
        total_fitted += len(fitted_ids)
        all_donors.update(donor_ids)
        fitted_donors.update(unique_fitted_donors)
    summary = _mapping(document.get("input_summary"), f"source {source_id}.input_summary")
    count_mirrors = {
        "axis_count": len(raw_axes),
        "series_count": total_series,
        "observed_timepoint_count": total_observations,
        "declared_independent_donor_count": len(all_donors),
        "independent_donors_with_any_fit_count": len(fitted_donors),
        "fitted_series_count": total_fitted,
    }
    for field, expected in count_mirrors.items():
        actual = _count(
            summary.get(field), f"source {source_id}.input_summary.{field}", minimum=0, maximum=max(expected, 4096),
        )
        if actual != expected:
            raise ValueError(f"source {source_id}.input_summary.{field} disagrees with native fit inventory")
    for field in ("timepoints_are_independent_donors", "pooled_population_rate_estimated"):
        if _boolean(summary.get(field), f"source {source_id}.input_summary.{field}") is not False:
            raise ValueError(f"source {source_id}.input_summary.{field} must remain false")
    return total_fitted, axis_adequacy


def _validate_calibration_ledger_and_gates(
    raw_ledger: Any,
    axes: Sequence[Mapping[str, Any]],
    synthetic: bool,
    source_id: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    ledger = _mapping(raw_ledger, f"source {source_id}.evidence_ledger")
    required_keys = {
        "chromatin_longitudinal", "lineage_identity", "oncogenic_safety",
        "tissue_function", "post_withdrawal_durability", "method_limitations",
    }
    _simulator_core.require_keys(ledger, required=required_keys, name="evidence_ledger")
    axis_ids = {axis["axis_id"] for axis in axes}
    raw_chrom = _sequence(ledger["chromatin_longitudinal"], "evidence_ledger.chromatin_longitudinal")
    if len(raw_chrom) != len(axis_ids):
        raise ValueError("evidence_ledger.chromatin_longitudinal must contain one entry per axis")

    def _check_status(val: Any, nm: str) -> str:
        if val not in epigenetic_calibration.EVIDENCE_STATUSES:
            raise ValueError(f"{nm} is unsupported")
        return val

    def _check_comp(val: Any, nm: str) -> str:
        if val not in ("not_assessed", "declared"):
            raise ValueError(f"{nm} must be not_assessed or declared")
        return val

    def _cnt(val: Any, nm: str) -> int | None:
        return _simulator_core.require_count(val, nm, nullable=True)

    def _dur(val: Any, nm: str) -> float | None:
        if val is None:
            return None
        num = _simulator_core.require_number(val, nm)
        if num < 0.0:
            raise ValueError(f"{nm} must be null or nonnegative")
        return num

    chrom_entries: list[dict[str, Any]] = []
    seen_axes: set[str] = set()
    for idx, raw_e in enumerate(raw_chrom):
        nm = f"evidence_ledger.chromatin_longitudinal[{idx}]"
        e = _mapping(raw_e, nm)
        _simulator_core.require_keys(
            e,
            required={
                "axis_id", "status", "provenance", "independent_donor_count",
                "minimum_longitudinal_timepoints_per_donor", "initial_denominator",
                "final_denominator", "limitations",
            },
            name=nm,
        )
        aid = e["axis_id"]
        if aid not in axis_ids or aid in seen_axes:
            raise ValueError(f"{nm}.axis_id invalid or duplicate")
        seen_axes.add(aid)
        chrom_entries.append({
            "axis_id": aid,
            "status": _check_status(e["status"], f"{nm}.status"),
            "provenance": _validate_calibration_provenance(e["provenance"], f"{nm}.provenance"),
            "independent_donor_count": _cnt(e["independent_donor_count"], f"{nm}.independent_donor_count"),
            "minimum_longitudinal_timepoints_per_donor": _cnt(e["minimum_longitudinal_timepoints_per_donor"], f"{nm}.minimum_longitudinal_timepoints_per_donor"),
            "initial_denominator": _cnt(e["initial_denominator"], f"{nm}.initial_denominator"),
            "final_denominator": _cnt(e["final_denominator"], f"{nm}.final_denominator"),
            "limitations": _text(e["limitations"], f"{nm}.limitations", maximum=4000),
        })

    lin = _mapping(ledger["lineage_identity"], "evidence_ledger.lineage_identity")
    _simulator_core.require_keys(
        lin,
        required={
            "status", "provenance", "independent_donor_count",
            "initial_identity_cells", "initial_identity_denominator",
            "retained_identity_cells", "retained_identity_denominator",
            "comparator_status", "limitations",
        },
        optional={"comparator_description"},
        name="evidence_ledger.lineage_identity",
    )
    lineage = {
        "status": _check_status(lin["status"], "lineage_identity.status"),
        "provenance": _validate_calibration_provenance(lin["provenance"], "lineage_identity.provenance"),
        "independent_donor_count": _cnt(lin["independent_donor_count"], "lineage.independent_donor_count"),
        "initial_identity_cells": _cnt(lin["initial_identity_cells"], "lineage.initial_identity_cells"),
        "initial_identity_denominator": _cnt(lin["initial_identity_denominator"], "lineage.initial_identity_denominator"),
        "retained_identity_cells": _cnt(lin["retained_identity_cells"], "lineage.retained_identity_cells"),
        "retained_identity_denominator": _cnt(lin["retained_identity_denominator"], "lineage.retained_identity_denominator"),
        "comparator_status": _check_comp(lin["comparator_status"], "lineage.comparator_status"),
        "limitations": _text(lin["limitations"], "lineage.limitations", maximum=4000),
    }
    if "comparator_description" in lin and lin["comparator_description"] is not None:
        lineage["comparator_description"] = _text(lin["comparator_description"], "lineage.comparator_description", maximum=4000)

    onco_raw = _mapping(ledger["oncogenic_safety"], "evidence_ledger.oncogenic_safety")
    onco_counts = (
        "independent_biological_unit_count", "exposure_duration_time_units",
        "follow_up_duration_time_units", "initial_denominator", "final_denominator",
        "initial_neoplasia_count", "initial_teratoma_count", "initial_dysplasia_count",
        "initial_tumor_count", "final_neoplasia_count", "final_teratoma_count",
        "final_dysplasia_count", "final_tumor_count",
    )
    _simulator_core.require_keys(
        onco_raw,
        required={"status", "provenance", "unit_kind", "animal_accounting", *onco_counts, "comparator_status", "limitations"},
        optional={"comparator_description"},
        name="evidence_ledger.oncogenic_safety",
    )
    if onco_raw["unit_kind"] not in ("not_assessed", "cells", "animals"):
        raise ValueError("oncogenic_safety.unit_kind is invalid")
    oncogenic = {
        "status": _check_status(onco_raw["status"], "oncogenic_safety.status"),
        "provenance": _validate_calibration_provenance(onco_raw["provenance"], "oncogenic_safety.provenance"),
        "unit_kind": onco_raw["unit_kind"],
        "animal_accounting": _simulator_core.validate_animal_accounting(onco_raw["animal_accounting"], "oncogenic_safety.animal_accounting"),
        **{
            f: (_dur if "duration_time_units" in f else _cnt)(onco_raw[f], f"oncogenic.{f}")
            for f in onco_counts
        },
        "comparator_status": _check_comp(onco_raw["comparator_status"], "oncogenic.comparator_status"),
        "limitations": _text(onco_raw["limitations"], "oncogenic.limitations", maximum=4000),
    }
    if "comparator_description" in onco_raw and onco_raw["comparator_description"] is not None:
        oncogenic["comparator_description"] = _text(onco_raw["comparator_description"], "oncogenic.comparator_description", maximum=4000)

    func_raw = _mapping(ledger["tissue_function"], "evidence_ledger.tissue_function")
    func_counts = (
        "independent_biological_unit_count", "exposure_duration_time_units",
        "initial_functional_unit_count", "initial_denominator",
        "final_functional_unit_count", "final_denominator",
    )
    _simulator_core.require_keys(
        func_raw,
        required={"status", "provenance", "endpoint_prespecified", *func_counts, "comparator_status", "limitations"},
        optional={"comparator_description", "endpoint_description"},
        name="evidence_ledger.tissue_function",
    )
    tissue_function = {
        "status": _check_status(func_raw["status"], "tissue_function.status"),
        "provenance": _validate_calibration_provenance(func_raw["provenance"], "tissue_function.provenance"),
        "endpoint_prespecified": _boolean(func_raw["endpoint_prespecified"], "tissue_function.endpoint_prespecified"),
        **{
            f: (_dur if "duration_time_units" in f else _cnt)(func_raw[f], f"tissue_function.{f}")
            for f in func_counts
        },
        "comparator_status": _check_comp(func_raw["comparator_status"], "tissue_function.comparator_status"),
        "limitations": _text(func_raw["limitations"], "tissue_function.limitations", maximum=4000),
    }
    if "comparator_description" in func_raw and func_raw["comparator_description"] is not None:
        tissue_function["comparator_description"] = _text(func_raw["comparator_description"], "tissue_function.comparator_description", maximum=4000)
    if "endpoint_description" in func_raw and func_raw["endpoint_description"] is not None:
        tissue_function["endpoint_description"] = _text(func_raw["endpoint_description"], "tissue_function.endpoint_description", maximum=4000)

    dur_raw = _mapping(ledger["post_withdrawal_durability"], "evidence_ledger.post_withdrawal_durability")
    dur_counts = (
        "independent_biological_unit_count", "minimum_post_withdrawal_measurements_per_unit",
        "exposure_duration_time_units", "post_withdrawal_duration_time_units",
        "initial_functional_unit_count", "initial_denominator",
        "final_functional_unit_count", "final_denominator", "attrition_count", "rebound_count",
    )
    _simulator_core.require_keys(
        dur_raw,
        required={"status", "provenance", "endpoint_prespecified", *dur_counts, "comparator_status", "limitations"},
        optional={"comparator_description", "endpoint_description"},
        name="evidence_ledger.post_withdrawal_durability",
    )
    durability = {
        "status": _check_status(dur_raw["status"], "durability.status"),
        "provenance": _validate_calibration_provenance(dur_raw["provenance"], "durability.provenance"),
        "endpoint_prespecified": _boolean(dur_raw["endpoint_prespecified"], "durability.endpoint_prespecified"),
        **{
            f: (_dur if "duration_time_units" in f else _cnt)(dur_raw[f], f"durability.{f}")
            for f in dur_counts
        },
        "comparator_status": _check_comp(dur_raw["comparator_status"], "durability.comparator_status"),
        "limitations": _text(dur_raw["limitations"], "durability.limitations", maximum=4000),
    }
    if "comparator_description" in dur_raw and dur_raw["comparator_description"] is not None:
        durability["comparator_description"] = _text(dur_raw["comparator_description"], "durability.comparator_description", maximum=4000)
    if "endpoint_description" in dur_raw and dur_raw["endpoint_description"] is not None:
        durability["endpoint_description"] = _text(dur_raw["endpoint_description"], "durability.endpoint_description", maximum=4000)

    validated_ledger = {
        "chromatin_longitudinal": chrom_entries,
        "lineage_identity": lineage,
        "oncogenic_safety": oncogenic,
        "tissue_function": tissue_function,
        "post_withdrawal_durability": durability,
        "method_limitations": _string_array(
            ledger["method_limitations"],
            "evidence_ledger.method_limitations",
            maximum_items=epigenetic_calibration.MAX_METHOD_LIMITATIONS,
        ),
    }

    def _base_gate(entry: Mapping[str, Any], name: str) -> tuple[dict[str, Any], list[str]]:
        return _simulator_core.base_simulator_evidence_gate(
            entry,
            name,
            synthetic_root=synthetic,
            synthetic_root_reason="Dataset root or at least one calibrated axis is synthetic; every empirical research-parameterization evidence gate must remain false.",
            synthetic_provenance_reason=f"{name} provenance is {entry['provenance']['record_kind']}, not a direct measured biological record.",
            sufficient_status="sufficient_for_research_parameterization",
            passed_key="gate_passed_for_research_parameterization",
        )

    def _finish(g: dict[str, Any], r: list[str]) -> dict[str, Any]:
        return _simulator_core.finish_simulator_evidence_gate(
            g,
            r,
            passed_key="gate_passed_for_research_parameterization",
            passed_status="measured_complete_for_research_parameterization",
        )

    def _ge2(v: int | None) -> bool:
        return v is not None and v >= 2

    def _pos(v: int | None) -> bool:
        return v is not None and v > 0

    def _nonneg(v: int | None) -> bool:
        return v is not None and v >= 0

    gates: dict[str, Any] = {}
    cg, cr = _base_gate(
        {
            "status": (
                "sufficient_for_research_parameterization"
                if all(e["status"] == "sufficient_for_research_parameterization" for e in chrom_entries)
                else "not_assessed"
                if any(e["status"] == "not_assessed" for e in chrom_entries)
                else "insufficient"
            ),
            "provenance": {
                "record_kind": "measured" if all(e["provenance"]["record_kind"] == "measured" for e in chrom_entries) else "synthetic"
            },
        },
        "measured longitudinal chromatin for every calibrated axis",
    )
    for e in chrom_entries:
        aid = e["axis_id"]
        if e["provenance"]["record_kind"] != "measured":
            cr.append(f"Axis {aid} lacks direct measured longitudinal chromatin provenance.")
        if not _ge2(e["independent_donor_count"]):
            cr.append(f"Axis {aid} lacks at least two independent measured donors.")
        if not _ge2(e["minimum_longitudinal_timepoints_per_donor"]):
            cr.append(f"Axis {aid} lacks at least two longitudinal measurements per donor.")
        if not _pos(e["initial_denominator"]) or not _pos(e["final_denominator"]):
            cr.append(f"Axis {aid} lacks declared initial and final measured denominators.")
    gates["measured_longitudinal_chromatin"] = _finish(cg, cr)

    lg, lr = _base_gate(lineage, "lineage identity fidelity")
    if not _ge2(lineage["independent_donor_count"]):
        lr.append("Lineage evidence lacks at least two independent donors.")
    for init_c, ret_d in (
        (lineage["initial_identity_cells"], lineage["initial_identity_denominator"]),
        (lineage["retained_identity_cells"], lineage["retained_identity_denominator"]),
    ):
        if not _nonneg(init_c) or not _pos(ret_d) or init_c > ret_d:
            lr.append("Lineage evidence requires non-null initial and retained identity counts with positive denominators and counts not exceeding denominators.")
    if lineage["comparator_status"] != "declared":
        lr.append("Lineage evidence lacks a declared matched comparator.")
    gates["lineage_identity_fidelity"] = _finish(lg, lr)

    og, orc = _base_gate(oncogenic, "oncogenic safety evidence")
    if not _ge2(oncogenic["independent_biological_unit_count"]):
        orc.append("Oncogenic evidence lacks at least two independent biological units.")
    if not _pos(oncogenic["exposure_duration_time_units"]):
        orc.append("Oncogenic evidence lacks a positive declared exposure duration.")
    if not _pos(oncogenic["follow_up_duration_time_units"]):
        orc.append("Oncogenic evidence lacks a positive declared follow-up duration.")
    if not _pos(oncogenic["initial_denominator"]) or not _pos(oncogenic["final_denominator"]):
        orc.append("Oncogenic evidence lacks positive initial and final assessed denominators.")
    for period in ("initial", "final"):
        denom = oncogenic[f"{period}_denominator"]
        for outcome in ("neoplasia", "teratoma", "dysplasia", "tumor"):
            cnt = oncogenic[f"{period}_{outcome}_count"]
            if not _nonneg(cnt) or not _pos(denom) or cnt > denom:
                orc.append(f"Oncogenic {period} {outcome} count is null, negative, or exceeds its denominator.")
    _simulator_core.validate_oncogenic_animal_accounting(
        oncogenic,
        orc,
        incomplete_message="Animal enrolled, dosed, surviving, early-death, necropsied, and excluded accounting is incomplete.",
        positive_message="Animal enrolled, dosed, and necropsied counts must be positive for a complete measured gate.",
        initial_denom_message="For animal evidence, the initial oncogenic denominator must equal dosed animals.",
        final_denom_message="For animal evidence, the final oncogenic denominator must equal necropsied animals.",
    )
    if oncogenic["unit_kind"] != "animals":
        orc.append("Research readiness requires full animal safety accounting; cell-only or unassessed oncogenic evidence is insufficient for this gate.")
    if oncogenic["comparator_status"] != "declared":
        orc.append("Oncogenic evidence lacks a declared matched comparator.")
    gates["oncogenic_safety_evidence"] = _finish(og, orc)

    fg, fr = _base_gate(tissue_function, "tissue function evidence")
    if not tissue_function["endpoint_prespecified"]:
        fr.append("The tissue-function endpoint was not declared prespecified.")
    if not _ge2(tissue_function["independent_biological_unit_count"]):
        fr.append("Tissue-function evidence lacks at least two independent biological units.")
    if not _pos(tissue_function["exposure_duration_time_units"]):
        fr.append("Tissue-function evidence lacks a positive exposure duration.")
    for cf, df in (
        ("initial_functional_unit_count", "initial_denominator"),
        ("final_functional_unit_count", "final_denominator"),
    ):
        c, d = tissue_function[cf], tissue_function[df]
        if not _nonneg(c) or not _pos(d) or c > d:
            fr.append(f"Tissue-function {cf} and {df} are incomplete or inconsistent.")
    if tissue_function["comparator_status"] != "declared":
        fr.append("Tissue-function evidence lacks a declared matched comparator.")
    gates["tissue_function_evidence"] = _finish(fg, fr)

    dg, dr = _base_gate(durability, "post-withdrawal functional durability")
    if not durability["endpoint_prespecified"]:
        dr.append("The durability endpoint was not declared prespecified.")
    if not _ge2(durability["independent_biological_unit_count"]):
        dr.append("Durability evidence lacks at least two independent biological units.")
    if not _ge2(durability["minimum_post_withdrawal_measurements_per_unit"]):
        dr.append("Durability requires at least two post-withdrawal measurements per independent unit.")
    if not _pos(durability["exposure_duration_time_units"]):
        dr.append("Durability evidence lacks a positive exposure duration.")
    if not _pos(durability["post_withdrawal_duration_time_units"]):
        dr.append("Durability evidence lacks a positive post-withdrawal washout/follow-up duration.")
    for cf, df in (
        ("initial_functional_unit_count", "initial_denominator"),
        ("final_functional_unit_count", "final_denominator"),
    ):
        c, d = durability[cf], durability[df]
        if not _nonneg(c) or not _pos(d) or c > d:
            dr.append(f"Durability {cf} and {df} are incomplete or inconsistent.")
    if not _nonneg(durability["attrition_count"]) or not _nonneg(durability["rebound_count"]):
        dr.append("Durability attrition and rebound counts are not declared.")
    ac, rc = durability["attrition_count"], durability["rebound_count"]
    id_v, fd_v = durability["initial_denominator"], durability["final_denominator"]
    if ac is not None and id_v is not None and ac > id_v:
        dr.append("Durability attrition_count exceeds initial_denominator.")
    if rc is not None and fd_v is not None and rc > fd_v:
        dr.append("Durability rebound_count exceeds final_denominator.")
    if ac is not None and id_v is not None and fd_v is not None and fd_v + ac > id_v:
        dr.append("Durability final_denominator plus attrition_count exceeds initial_denominator; declared cohort accounting is inconsistent.")
    if durability["comparator_status"] != "declared":
        dr.append("Durability evidence lacks a declared matched comparator.")
    gates["post_withdrawal_functional_durability"] = _finish(dg, dr)

    return validated_ledger, gates


def _expected_calibration_claim_gates() -> dict[str, Any]:
    specs = {
        "chromatin_fidelity": "Curve fitting and a chromatin ledger do not themselves demonstrate preserved locus-specific chromatin or heterochromatin fidelity.",
        "functional_rejuvenation": "Normalized axis fits and functional ledgers do not themselves demonstrate functional rejuvenation or clinical efficacy.",
        "physiological_durability": "Raw relaxation parameters do not demonstrate durable post-withdrawal physiological function.",
        "oncogenic_safety": "No fit establishes absence of neoplasia, teratoma, dysplasia, tumor formation, clonal selection, or long-term oncogenic risk.",
        "clinical_safety": "This research-only command has no clinical trial, delivery, toxicity, or long-term human safety basis.",
        "clinical_efficacy": "This research-only command has no clinical endpoint or therapeutic-efficacy basis.",
    }
    return {
        name: {
            "status": "not_established_by_this_tool",
            "claim_supported": False,
            "blocking_reasons": [reason],
        }
        for name, reason in specs.items()
    }


def preflight_calibration(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
    del facade
    kind = "offline_deterministic_donor_aware_research_parameterization"
    if document.get("analysis_kind") != kind or document.get("research_only") is not True:
        raise ValueError(f"source {source_id} has inconsistent epigenetic-calibration identity")
    if document.get("biological_validation_status") != "not_established_by_this_tool":
        raise ValueError(f"source {source_id} biological_validation_status is unsupported")
    dataset_provenance = _validate_calibration_provenance(
        document.get("dataset_provenance"), f"source {source_id}.dataset_provenance",
    )
    raw_axes = _sequence(document.get("axes"), f"source {source_id}.axes")
    axes = _validate_calibration_axes(raw_axes, dataset_provenance, source_id)
    series_ids: set[str] = set()
    for axis_index, raw_axis in enumerate(raw_axes):
        axis = _mapping(raw_axis, f"source {source_id}.axes[{axis_index}]")
        fits = _sequence(axis.get("series_fits"), f"source {source_id}.axes[{axis_index}].series_fits")
        for fit in fits:
            series_ids.add(
                _text(_mapping(fit, f"source {source_id} series fit").get("series_id"), f"source {source_id} series id")
            )
    total_fitted, axis_adequacy = _validate_calibration_fit_inventory(document, raw_axes, source_id)
    synthetic = dataset_provenance["record_kind"] == "synthetic" or any(
        axis["provenance"]["record_kind"] == "synthetic" for axis in axes
    )
    ledger, expected_gates = _validate_calibration_ledger_and_gates(
        document.get("evidence_ledger"), axes, synthetic, source_id,
    )
    if not _json_exact_equal(document.get("evidence_gates"), expected_gates):
        raise ValueError(f"source {source_id} evidence_gates are inconsistent with its native evidence ledger")
    expected_claims = _expected_calibration_claim_gates()
    if not _json_exact_equal(document.get("biological_claim_gates"), expected_claims):
        raise ValueError(f"source {source_id} biological_claim_gates are inconsistent with the native schema")
    expected_status = "synthetic_only" if synthetic else "insufficient_data" if total_fitted == 0 else "exploratory_fit"
    if document.get("parameterization_status") != expected_status:
        raise ValueError(f"source {source_id}.parameterization_status disagrees with native provenance and fit inventory")
    biological_reasons: list[str] = []
    if synthetic:
        biological_reasons.append("Dataset or axis provenance is synthetic; synthetic equations cannot establish measured biological calibration.")
    for axis, adequate in zip(axes, axis_adequacy, strict=True):
        if not adequate:
            biological_reasons.append(f"Axis {axis['axis_id']} lacks adequate multi-donor support and fit quality.")
    for gate_name, gate in expected_gates.items():
        if not gate["gate_passed_for_research_parameterization"]:
            biological_reasons.append(f"Evidence gate {gate_name} is blocked.")
    expected_biologically_calibrated = not biological_reasons
    if _string_array(
        document.get("biological_calibration_blocking_reasons"),
        f"source {source_id}.biological_calibration_blocking_reasons",
    ) != biological_reasons:
        raise ValueError(f"source {source_id} biological_calibration_blocking_reasons disagree with native gates")
    biologically_calibrated = _boolean(
        document.get("biologically_calibrated"), f"source {source_id}.biologically_calibrated",
    )
    if biologically_calibrated is not expected_biologically_calibrated:
        raise ValueError(f"source {source_id}.biologically_calibrated disagrees with native support and evidence gates")
    expected_interpretation = (
        "Measured research parameterization gates passed; this is not biological validation, clinical efficacy, clinical safety, or readiness for human use."
        if expected_biologically_calibrated
        else "Not biologically calibrated; see every blocking reason. A fit alone is not biological validation."
    )
    if document.get("biological_calibration_interpretation") != expected_interpretation:
        raise ValueError(f"source {source_id} biological_calibration_interpretation disagrees with native gates")
    readiness_keys = {
        "biological_parameterization_gate_passed",
        "chromatin_fidelity_established",
        "functional_rejuvenation_established",
        "physiological_durability_established",
        "oncogenic_safety_established",
        "clinical_safety_established",
        "clinical_efficacy_established",
        "clinical_ready",
    }
    readiness = _validate_false_readiness(document.get("readiness"), f"source {source_id}.readiness", readiness_keys)
    if readiness["biological_parameterization_gate_passed"] is not biologically_calibrated:
        raise ValueError(f"source {source_id} biological calibration flags disagree")
    if any(readiness[key] for key in readiness_keys - {"biological_parameterization_gate_passed"}):
        raise ValueError(f"source {source_id} native biological or clinical readiness must remain false")
    return SourcePlan(
        source_id=source_id,
        schema_id=CALIBRATION_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=document,
        extra={
            "dataset_provenance": dataset_provenance,
            "axes": axes,
            "series_ids": sorted(series_ids),
            "ledger": ledger,
            "expected_gates": expected_gates,
            "expected_claims": expected_claims,
            "readiness": readiness,
            "parameterization_status": document["parameterization_status"],
        },
    )


def adapt_calibration(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        plan = preflight_calibration(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    extra = plan.extra
    dataset_provenance = extra["dataset_provenance"]
    axes = extra["axes"]
    series_ids = extra["series_ids"]
    ledger = extra["ledger"]
    expected_gates = extra["expected_gates"]
    expected_claims = extra["expected_claims"]
    readiness = extra["readiness"]
    parameterization_status = extra["parameterization_status"]
    kind = "offline_deterministic_donor_aware_research_parameterization"

    axis_statuses: list[dict[str, Any]] = []
    for entry_index, entry in enumerate(ledger["chromatin_longitudinal"]):
        axis_statuses.append({
            "id_kind": "axis_id",
            "id": entry["axis_id"],
            "status": (
                entry["status"]
                if entry["status"] in ("not_assessed", "insufficient")
                else ("synthetic_only" if entry["provenance"]["record_kind"] == "synthetic" else entry["status"])
            ),
            "record_kind": entry["provenance"]["record_kind"],
            "json_pointer": f"/evidence_ledger/chromatin_longitudinal/{entry_index}/status",
        })
    domains = []
    for ledger_key, domain in CALIBRATION_DOMAINS.items():
        identifiers = {"region_ids": [], "locus_ids": [], "axis_ids": []}
        statuses = []
        if ledger_key == "chromatin_longitudinal":
            identifiers["axis_ids"] = sorted({axis["axis_id"] for axis in axes})
            statuses = axis_statuses
        domains.append(
            _measured_domain(
                ledger_key,
                domain,
                CALIBRATION_GATE_NAMES[ledger_key],
                ledger,
                expected_gates,
                identifiers,
                statuses,
            )
        )
    domains.sort(key=lambda item: item["domain"])
    model = _mapping(document.get("model"), f"source {source_id}.model")
    result = _base_source(source_id, CALIBRATION_SCHEMA, "analysis_kind", kind, pin, scope_id)
    result.update({
        "dataset_id": _text(document.get("dataset_id"), f"source {source_id}.dataset_id"),
        "dataset_provenance": copy.deepcopy(dataset_provenance),
        "parameterization_status": parameterization_status,
        "native_identifier_inventory": {
            "scenario_ids": [],
            "clone_ids": [],
            "region_ids": [],
            "locus_ids": [],
            "axis_ids": sorted({axis["axis_id"] for axis in axes}),
            "series_ids": series_ids,
        },
        "native_comparison_direction": "per_series_effective_fit_no_scenario_delta",
        "native_comparison_basis": _text(
            model.get("parameter_interpretation"), f"source {source_id} parameter interpretation", maximum=4000,
        ),
        "native_state_semantics": _text(
            document.get("biological_calibration_interpretation"),
            f"source {source_id}.biological_calibration_interpretation",
            maximum=4000,
        ),
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(expected_claims),
        "native_readiness": readiness,
        "native_limitations": _string_array(
            document.get("limitations"), f"source {source_id}.limitations",
        ),
    })
    if version >= 2:
        return _to_v2_source(
            result,
            registry_counts={"axes": len(axes), "series": len(series_ids)},
        )
    return result


# ---------------------------------------------------------------------------
# Wave 15: Pigmentation Dynamics (uses _simulator_core + public constants)
# ---------------------------------------------------------------------------

def _validate_pigmentation_provenance(value: Any, name: str) -> dict[str, Any]:
    return _simulator_core.validate_evidence_provenance(
        value,
        name,
        record_kinds=pigmentation_dynamics.RECORD_KINDS,
        extra_fields=(),
        invalid_kind_message=f"{name}.record_kind must be synthetic or measured",
    )


def _validate_pigmentation_ledger_and_gates(
    raw_ledger: Mapping[str, Any],
    scenarios: Sequence[Mapping[str, Any]],
    synthetic_root: bool,
    source_id: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    _simulator_core.require_keys(
        raw_ledger,
        required={"editing_spatial_coverage", "exposure_phenotype_measurement", "oncogenic_outcomes"},
        optional={"required_region_ids_for_coverage", "required_locus_ids_for_coverage"},
        name=f"source {source_id}.evidence_ledger",
    )
    region_ids = sorted({region["id"] for s in scenarios for region in s["regions"]})
    locus_ids = sorted({
        locus["locus_id"]
        for s in scenarios
        for region in s["regions"]
        for locus in region["static_edit_coverage"]
    })

    def _ev_status(v: Any, nm: str) -> str:
        if v not in pigmentation_dynamics.EVIDENCE_STATUSES:
            raise ValueError(f"{nm} is invalid")
        return v

    def _comp(v: Any, nm: str) -> str:
        if v not in pigmentation_dynamics.COMPARATOR_STATUSES:
            raise ValueError(f"{nm} is invalid")
        return v

    def _cnt(v: Any, nm: str) -> int | None:
        return _simulator_core.require_count(v, nm, nullable=True)

    def _dur(v: Any, nm: str) -> float | None:
        if v is None:
            return None
        num = _simulator_core.require_number(v, nm)
        if num < 0.0:
            raise ValueError(f"{nm} must be null or nonnegative")
        return num

    def _id_arr(v: Any, nm: str) -> list[str]:
        items = _string_array(v, nm, maximum_items=pigmentation_dynamics.MAX_EVIDENCE_IDS, maximum_text=200)
        if len(set(items)) != len(items):
            raise ValueError(f"{nm} must contain unique IDs")
        return sorted(items)

    cov = _mapping(raw_ledger["editing_spatial_coverage"], "evidence_ledger.editing_spatial_coverage")
    _simulator_core.require_keys(
        cov,
        required={
            "status", "provenance", "covered_region_ids", "covered_locus_ids",
            "direct_cell_fraction_measurement_complete", "spatial_area_cell_coverage_complete",
            "bulk_to_cell_conversion_validated", "matched_comparator_status", "limitations",
        },
        name="evidence_ledger.editing_spatial_coverage",
    )
    validated_cov = {
        "status": _ev_status(cov["status"], "cov.status"),
        "provenance": _validate_pigmentation_provenance(cov["provenance"], "cov.provenance"),
        "covered_region_ids": _id_arr(cov["covered_region_ids"], "cov.covered_region_ids"),
        "covered_locus_ids": _id_arr(cov["covered_locus_ids"], "cov.covered_locus_ids"),
        "direct_cell_fraction_measurement_complete": _boolean(cov["direct_cell_fraction_measurement_complete"], "cov.direct_cell"),
        "spatial_area_cell_coverage_complete": _boolean(cov["spatial_area_cell_coverage_complete"], "cov.spatial_area"),
        "bulk_to_cell_conversion_validated": _boolean(cov["bulk_to_cell_conversion_validated"], "cov.bulk_to_cell"),
        "matched_comparator_status": _comp(cov["matched_comparator_status"], "cov.comparator"),
        "limitations": _text(cov["limitations"], "cov.limitations", maximum=4000),
    }

    exp = _mapping(raw_ledger["exposure_phenotype_measurement"], "evidence_ledger.exposure_phenotype_measurement")
    _simulator_core.require_keys(
        exp,
        required={
            "status", "provenance", "covered_region_ids",
            "wavelength_resolved_uv_dose_schedule_area_duration_complete",
            "signaling_measurement_complete", "old_new_pigment_measurement_complete",
            "appearance_measurement_complete", "matched_comparator_status",
            "follow_up_duration_time_units", "initial_denominator", "final_denominator", "limitations",
        },
        name="evidence_ledger.exposure_phenotype_measurement",
    )
    validated_exp = {
        "status": _ev_status(exp["status"], "exp.status"),
        "provenance": _validate_pigmentation_provenance(exp["provenance"], "exp.provenance"),
        "covered_region_ids": _id_arr(exp["covered_region_ids"], "exp.covered_region_ids"),
        "wavelength_resolved_uv_dose_schedule_area_duration_complete": _boolean(exp["wavelength_resolved_uv_dose_schedule_area_duration_complete"], "exp.uv"),
        "signaling_measurement_complete": _boolean(exp["signaling_measurement_complete"], "exp.signaling"),
        "old_new_pigment_measurement_complete": _boolean(exp["old_new_pigment_measurement_complete"], "exp.pigment"),
        "appearance_measurement_complete": _boolean(exp["appearance_measurement_complete"], "exp.appearance"),
        "matched_comparator_status": _comp(exp["matched_comparator_status"], "exp.comparator"),
        "follow_up_duration_time_units": _dur(exp["follow_up_duration_time_units"], "exp.follow_up"),
        "initial_denominator": _cnt(exp["initial_denominator"], "exp.initial_denominator"),
        "final_denominator": _cnt(exp["final_denominator"], "exp.final_denominator"),
        "limitations": _text(exp["limitations"], "exp.limitations", maximum=4000),
    }

    onco = _mapping(raw_ledger["oncogenic_outcomes"], "evidence_ledger.oncogenic_outcomes")
    _simulator_core.require_keys(
        onco,
        required={
            "status", "provenance", "unit_kind", "independent_biological_unit_count",
            "uv_exposure_duration_time_units", "follow_up_duration_time_units",
            "wavelength_resolved_uv_dose_schedule_area_duration_complete",
            "blinded_site_specific_pathology", "animal_accounting",
            "initial_denominator", "final_denominator",
            "initial_positive_count", "final_positive_count",
            "matched_control_status", "limitations",
        },
        name="evidence_ledger.oncogenic_outcomes",
    )
    if onco["unit_kind"] not in ("not_assessed", "cells", "animals"):
        raise ValueError("onco.unit_kind is invalid")
    validated_onco = {
        "status": _ev_status(onco["status"], "onco.status"),
        "provenance": _validate_pigmentation_provenance(onco["provenance"], "onco.provenance"),
        "unit_kind": onco["unit_kind"],
        "independent_biological_unit_count": _cnt(onco["independent_biological_unit_count"], "onco.units"),
        "uv_exposure_duration_time_units": _dur(onco["uv_exposure_duration_time_units"], "onco.uv_dur"),
        "follow_up_duration_time_units": _dur(onco["follow_up_duration_time_units"], "onco.follow_up"),
        "wavelength_resolved_uv_dose_schedule_area_duration_complete": _boolean(onco["wavelength_resolved_uv_dose_schedule_area_duration_complete"], "onco.uv"),
        "blinded_site_specific_pathology": _boolean(onco["blinded_site_specific_pathology"], "onco.pathology"),
        "animal_accounting": _simulator_core.validate_animal_accounting(onco["animal_accounting"], "onco.animal_accounting"),
        "initial_denominator": _cnt(onco["initial_denominator"], "onco.initial_denom"),
        "final_denominator": _cnt(onco["final_denominator"], "onco.final_denom"),
        "initial_positive_count": _cnt(onco["initial_positive_count"], "onco.initial_pos"),
        "final_positive_count": _cnt(onco["final_positive_count"], "onco.final_pos"),
        "matched_control_status": _comp(onco["matched_control_status"], "onco.control"),
        "limitations": _text(onco["limitations"], "onco.limitations", maximum=4000),
    }

    ledger = {
        "editing_spatial_coverage": validated_cov,
        "exposure_phenotype_measurement": validated_exp,
        "oncogenic_outcomes": validated_onco,
        "required_region_ids_for_coverage": region_ids,
        "required_locus_ids_for_coverage": locus_ids,
    }

    def _base_gate(entry: Mapping[str, Any], nm: str) -> tuple[dict[str, Any], list[str]]:
        return _simulator_core.base_simulator_evidence_gate(
            entry,
            nm,
            synthetic_root=synthetic_root,
            synthetic_root_reason="Scenario provenance is synthetic; model output cannot pass an empirical evidence gate.",
            synthetic_provenance_reason=f"{nm} provenance is {entry['provenance']['record_kind']}, not an independent measured record.",
            sufficient_status="sufficient_for_research_evidence",
            passed_key="gate_passed_for_research_evidence",
        )

    def _finish(g: dict[str, Any], r: list[str]) -> dict[str, Any]:
        return _simulator_core.finish_simulator_evidence_gate(
            g,
            r,
            passed_key="gate_passed_for_research_evidence",
            passed_status="measured_complete_for_research_evidence",
        )

    def _pos(v: int | None) -> bool:
        return v is not None and v > 0

    def _nonneg(v: int | None) -> bool:
        return v is not None and v >= 0

    gates: dict[str, Any] = {}
    g1, r1 = _base_gate(validated_cov, "editing and spatial coverage evidence")
    if validated_cov["covered_region_ids"] != region_ids:
        r1.append("Editing/spatial evidence does not cover every declared region exactly.")
    if validated_cov["covered_locus_ids"] != locus_ids:
        r1.append("Editing evidence does not cover every declared locus exactly.")
    for fld, msg in (
        ("direct_cell_fraction_measurement_complete", "Direct region/locus cell-fraction measurement is incomplete."),
        ("spatial_area_cell_coverage_complete", "Spatial area/cell coverage measurement is incomplete."),
        ("bulk_to_cell_conversion_validated", "Bulk allele fractions have no validated conversion to direct cell fractions."),
    ):
        if not validated_cov[fld]:
            r1.append(msg)
    if validated_cov["matched_comparator_status"] != "declared_matched":
        r1.append("Editing/spatial evidence lacks a declared matched comparator.")
    gates["editing_spatial_coverage_evidence"] = _finish(g1, r1)

    g2, r2 = _base_gate(validated_exp, "exposure and phenotype measurement evidence")
    if validated_exp["covered_region_ids"] != region_ids:
        r2.append("Exposure/phenotype evidence does not cover every declared region exactly.")
    for fld, msg in (
        ("wavelength_resolved_uv_dose_schedule_area_duration_complete", "Wavelength-resolved UV dose, schedule, area, and duration are incomplete."),
        ("signaling_measurement_complete", "Direct signaling measurement is incomplete."),
        ("old_new_pigment_measurement_complete", "Separate old/new pigment measurement is incomplete."),
        ("appearance_measurement_complete", "Independent appearance measurement is incomplete."),
    ):
        if not validated_exp[fld]:
            r2.append(msg)
    if validated_exp["matched_comparator_status"] != "declared_matched":
        r2.append("Exposure/phenotype evidence lacks a declared matched comparator.")
    if not _pos(validated_exp["follow_up_duration_time_units"]):
        r2.append("Exposure/phenotype evidence lacks positive follow-up.")
    if not _pos(validated_exp["initial_denominator"]) or not _pos(validated_exp["final_denominator"]):
        r2.append("Exposure/phenotype evidence lacks positive initial and final denominators.")
    gates["exposure_phenotype_measurement_evidence"] = _finish(g2, r2)

    g3, r3 = _base_gate(validated_onco, "oncogenic outcome evidence")
    if validated_onco["unit_kind"] != "animals":
        r3.append("Complete oncogenic outcome evidence requires animals with full cohort accounting, not cell-only or unassessed evidence.")
    if validated_onco["independent_biological_unit_count"] is None or validated_onco["independent_biological_unit_count"] < 2:
        r3.append("Oncogenic evidence lacks at least two independent biological units.")
    if not _pos(validated_onco["uv_exposure_duration_time_units"]):
        r3.append("Oncogenic evidence lacks a positive UV exposure duration.")
    if not _pos(validated_onco["follow_up_duration_time_units"]):
        r3.append("Oncogenic evidence lacks positive outcome follow-up.")
    if not validated_onco["wavelength_resolved_uv_dose_schedule_area_duration_complete"]:
        r3.append("Oncogenic evidence lacks wavelength-resolved UV dose, schedule, exposed area, and duration accounting.")
    if not validated_onco["blinded_site_specific_pathology"]:
        r3.append("Oncogenic evidence lacks blinded site-specific pathology.")
    if not _pos(validated_onco["initial_denominator"]) or not _pos(validated_onco["final_denominator"]):
        r3.append("Oncogenic evidence lacks positive initial and final assessed denominators.")
    for period in ("initial", "final"):
        cnt = validated_onco[f"{period}_positive_count"]
        den = validated_onco[f"{period}_denominator"]
        if not _nonneg(cnt) or not _pos(den) or cnt > den:
            r3.append(f"Oncogenic {period} positive count is null or exceeds its denominator.")
    _simulator_core.validate_oncogenic_animal_accounting(
        validated_onco,
        r3,
        incomplete_message="Animal enrolled, dosed, surviving, early-death, necropsied, and excluded accounting is incomplete.",
        positive_message="Animal enrolled, dosed, and necropsied counts must be positive.",
        initial_denom_message="Initial oncogenic denominator must equal dosed animals.",
        final_denom_message="Final oncogenic denominator must equal necropsied animals.",
    )
    if validated_onco["matched_control_status"] != "declared_matched":
        r3.append("Oncogenic evidence lacks declared matched controls.")
    gates["oncogenic_outcome_evidence"] = _finish(g3, r3)

    return ledger, gates


def preflight_pigmentation(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
    del facade
    kind = "regional_normalized_skin_pigmentation_state_dynamics_with_static_edit_metadata"
    if (
        document.get("model_kind") != kind
        or document.get("in_silico_only") is not True
        or document.get("research_only") is not True
    ):
        raise ValueError(f"source {source_id} has inconsistent pigmentation model identity")
    inputs = _mapping(document.get("inputs"), f"source {source_id}.inputs")
    _horizon, _step, step_count = _simulator_core.validate_time_grid(
        inputs.get("horizon_time_units"),
        inputs.get("step_time_units"),
        horizon_field="horizon_time_units",
        step_field="step_time_units",
        max_horizon=pigmentation_dynamics.MAX_HORIZON_TIME_UNITS,
        max_steps=pigmentation_dynamics.MAX_STEPS,
    )
    if not _json_exact_equal(inputs.get("step_count"), step_count):
        raise ValueError(f"source {source_id} step_count is inconsistent")
    provenance = _validate_pigmentation_provenance(
        inputs.get("provenance"), f"source {source_id}.inputs.provenance",
    )
    raw_scenarios = _sequence(document.get("scenarios"), f"source {source_id}.scenarios")
    if not raw_scenarios:
        raise ValueError(f"source {source_id}.scenarios must be nonempty")
    if len(raw_scenarios) > pigmentation_dynamics.MAX_SCENARIOS:
        raise ValueError(
            f"source {source_id}.scenarios exceeds {pigmentation_dynamics.MAX_SCENARIOS} scenarios"
        )
    scenarios_norm: list[dict[str, Any]] = []
    seen_sids: set[str] = set()
    for scenario_index, raw_scenario in enumerate(raw_scenarios):
        scenario = _mapping(raw_scenario, f"source {source_id}.scenarios[{scenario_index}]")
        sid = _text(scenario.get("id"), f"source {source_id} scenario id")
        if sid in seen_sids:
            raise ValueError(f"source {source_id} has duplicate scenario id")
        seen_sids.add(sid)
        raw_regions = _sequence(
            scenario.get("regions"), f"source {source_id}.scenarios[{scenario_index}].regions",
        )
        if not raw_regions:
            raise ValueError(f"source {source_id}.scenarios[{scenario_index}].regions must be nonempty")
        if len(raw_regions) > pigmentation_dynamics.MAX_REGIONS_PER_SCENARIO:
            raise ValueError(
                f"source {source_id}.scenarios[{scenario_index}].regions exceeds "
                f"{pigmentation_dynamics.MAX_REGIONS_PER_SCENARIO} regions"
            )
        regions_norm: list[dict[str, Any]] = []
        seen_rids: set[str] = set()
        for region_index, raw_region in enumerate(raw_regions):
            region = _mapping(
                raw_region, f"source {source_id}.scenarios[{scenario_index}].regions[{region_index}]",
            )
            rid = _text(region.get("id"), f"source {source_id} region id")
            if rid in seen_rids:
                raise ValueError(f"source {source_id} has duplicate region id")
            seen_rids.add(rid)
            cov = _mapping(region.get("spatial_coverage"), "spatial_coverage")
            if cov.get("cell_fraction_status") not in pigmentation_dynamics.COVERAGE_STATUSES:
                raise ValueError(f"source {source_id} invalid spatial_coverage.cell_fraction_status")
            raw_loci = _sequence(region.get("static_edit_coverage"), "static_edit_coverage")
            if not raw_loci:
                raise ValueError(f"source {source_id} static_edit_coverage must be nonempty")
            if len(raw_loci) > pigmentation_dynamics.MAX_LOCI_PER_REGION:
                raise ValueError(
                    f"source {source_id} static_edit_coverage exceeds "
                    f"{pigmentation_dynamics.MAX_LOCI_PER_REGION} loci"
                )
            loci_norm: list[dict[str, Any]] = []
            seen_lids: set[str] = set()
            for locus in raw_loci:
                l_map = _mapping(locus, "static_edit_coverage[]")
                lid = _text(l_map.get("locus_id"), f"source {source_id} locus id")
                if lid in seen_lids:
                    raise ValueError(f"source {source_id} has duplicate locus id")
                seen_lids.add(lid)
                if l_map.get("evaluation_status") not in pigmentation_dynamics.COVERAGE_STATUSES:
                    raise ValueError(f"source {source_id} invalid evaluation_status")
                loci_norm.append({"locus_id": lid, "evaluation_status": l_map["evaluation_status"]})
            regions_norm.append({
                "id": rid,
                "spatial_coverage": cov,
                "static_edit_coverage": loci_norm,
            })
        scenarios_norm.append({"id": sid, "regions": regions_norm})

    raw_ledger = _mapping(document.get("evidence_ledger"), f"source {source_id}.evidence_ledger")
    ledger, expected_gates = _validate_pigmentation_ledger_and_gates(
        raw_ledger, scenarios_norm, provenance["record_kind"] == "synthetic", source_id,
    )
    if not _json_exact_equal(document.get("evidence_gates"), expected_gates):
        raise ValueError(f"source {source_id} evidence_gates are inconsistent with its native evidence ledger")
    expected_claims = {
        name: {
            "status": "not_established_by_this_simulator",
            "claim_supported": False,
            "blocking_reasons": [reason],
        }
        for name, reason in pigmentation_dynamics.CLAIM_SPECIFICATIONS.items()
    }
    if not _json_exact_equal(document.get("biological_and_clinical_claim_gates"), expected_claims):
        raise ValueError(f"source {source_id} biological_and_clinical_claim_gates are inconsistent with the native schema")
    readiness_keys = {
        "shade_or_fading_calibrated",
        "spf_or_photoprotection_established",
        "uv_dna_damage_or_mutation_established",
        "oncogenic_safety_established",
        "human_cosmetic_efficacy_established",
        "clinical_ready",
        "genotype_to_signaling_coupling_established",
        "spatial_uniformity_established",
        "post_withdrawal_cosmetic_durability_established",
    }
    readiness = _validate_false_readiness(document.get("readiness"), f"source {source_id}.readiness", readiness_keys)
    if any(readiness.values()):
        raise ValueError(f"source {source_id} native readiness must remain false")
    return SourcePlan(
        source_id=source_id,
        schema_id=PIGMENTATION_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=document,
        extra={
            "provenance": provenance,
            "scenarios_norm": scenarios_norm,
            "ledger": ledger,
            "expected_gates": expected_gates,
            "expected_claims": expected_claims,
            "readiness": readiness,
        },
    )


def adapt_pigmentation(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        plan = preflight_pigmentation(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    extra = plan.extra
    provenance = extra["provenance"]
    scenarios_norm = extra["scenarios_norm"]
    ledger = extra["ledger"]
    expected_gates = extra["expected_gates"]
    expected_claims = extra["expected_claims"]
    readiness = extra["readiness"]
    kind = "regional_normalized_skin_pigmentation_state_dynamics_with_static_edit_metadata"

    scenario_ids: list[str] = []
    region_ids: set[str] = set()
    locus_ids: set[str] = set()
    editing_statuses: list[dict[str, Any]] = []
    for scenario_index, scenario in enumerate(scenarios_norm):
        scenario_ids.append(scenario["id"])
        for region_index, region in enumerate(scenario["regions"]):
            region_id = region["id"]
            region_ids.add(region_id)
            coverage = region["spatial_coverage"]
            editing_statuses.append({
                "id_kind": "region_id",
                "id": region_id,
                "status": coverage["cell_fraction_status"],
                "record_kind": provenance["record_kind"],
                "json_pointer": f"/scenarios/{scenario_index}/regions/{region_index}/spatial_coverage/cell_fraction_status",
            })
            for locus_index, locus in enumerate(region["static_edit_coverage"]):
                locus_id = locus["locus_id"]
                locus_ids.add(locus_id)
                editing_statuses.append({
                    "id_kind": "locus_id",
                    "id": locus_id,
                    "status": locus["evaluation_status"],
                    "record_kind": provenance["record_kind"],
                    "json_pointer": f"/scenarios/{scenario_index}/regions/{region_index}/static_edit_coverage/{locus_index}/evaluation_status",
                })
    domains = []
    for ledger_key, domain in PIGMENTATION_DOMAINS.items():
        identifiers = {"region_ids": [], "locus_ids": [], "axis_ids": []}
        statuses: list[dict[str, Any]] = []
        if ledger_key == "editing_spatial_coverage":
            identifiers["region_ids"] = sorted(region_ids | set(ledger[ledger_key]["covered_region_ids"]))
            identifiers["locus_ids"] = sorted(locus_ids | set(ledger[ledger_key]["covered_locus_ids"]))
            statuses = editing_statuses
        elif ledger_key == "exposure_phenotype_measurement":
            identifiers["region_ids"] = sorted(region_ids | set(ledger[ledger_key]["covered_region_ids"]))
        domains.append(
            _measured_domain(
                ledger_key,
                domain,
                PIGMENTATION_GATE_NAMES[ledger_key],
                ledger,
                expected_gates,
                identifiers,
                statuses,
            )
        )
    domains.sort(key=lambda item: item["domain"])
    result = _base_source(source_id, PIGMENTATION_SCHEMA, "model_kind", kind, pin, scope_id)
    result.update({
        "dataset_provenance": copy.deepcopy(provenance),
        "parameterization_status": "present_model_only",
        "native_identifier_inventory": {
            "scenario_ids": sorted(scenario_ids),
            "clone_ids": [],
            "region_ids": sorted(region_ids),
            "locus_ids": sorted(locus_ids),
            "axis_ids": [],
            "series_ids": [],
        },
        "native_comparison_direction": "first_baseline_minus_scenario",
        "native_comparison_basis": _text(
            document.get("comparison_basis"), f"source {source_id}.comparison_basis", maximum=4000,
        ),
        "native_state_semantics": _text(
            document.get("static_genotype_semantics"), f"source {source_id}.static_genotype_semantics", maximum=4000,
        ),
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(expected_claims),
        "native_readiness": readiness,
        "native_limitations": _string_array(
            document.get("limitations"), f"source {source_id}.limitations",
        ),
    })
    if version >= 2:
        return _to_v2_source(
            result,
            registry_counts={"scenarios": len(scenario_ids), "regions": len(region_ids), "loci": len(locus_ids)},
        )
    return result
