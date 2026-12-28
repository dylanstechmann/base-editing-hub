"""Deterministic normalized spatial clonal-dynamics scenario arithmetic.

Selection is an exact global replicator update followed by synchronous,
conservative directed movement. This is first-order operator splitting, not a
coupled spatial ODE. All values are hypothetical normalized global cell masses;
no absolute-count, tissue-function, oncogenic, or clinical claim is made.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

from ._simulator_core import (
    CLONE_ROLES,
    bounded_missing_extra_message,
    comparison_delta,
    encode_simulator_report,
    linear_from_log,
    load_simulator_json,
    log_sum_exp,
    preflight_active_id_budgets,
    require_fraction,
    require_keys,
    require_mapping,
    require_number,
    require_sequence,
    require_text,
    role_log_totals,
    validate_simulator_input_limits,
    validate_time_grid,
    validate_window_bounds,
)
from ._strict_json import bounded_repr

SCHEMA_ID = "baseevidence-spatial-clonal-simulation/1"
INPUT_SCHEMA_ID = "baseevidence-spatial-clonal-input/1"

MAX_SCENARIOS = 16
MAX_REGIONS_PER_SCENARIO = 16
MAX_CLONES_PER_SCENARIO = 64
MAX_EXPOSURE_WINDOWS_PER_REGION = 64
MAX_MOVEMENT_WINDOWS_PER_CLONE = 64
MAX_MOVEMENT_WINDOWS_PER_SCENARIO = 1024
MAX_EDGES_PER_MOVEMENT_WINDOW = 256
MAX_EDGES_PER_SCENARIO = 4096
MAX_STEPS = 10_000
MAX_REGIONAL_CLONE_SAMPLES = 250_000
MAX_HORIZON_YEARS = 1_000.0
MAX_RATE_ABS = 1_000_000.0
MAX_INPUT_BYTES = 10_000_000
MAX_REPORT_BYTES = 64_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_ACTIVE_ID_REFERENCES = 250_000
MAX_ACTIVE_ID_CHARACTERS = 4_000_000
MAX_ACTIVE_ID_JSON_BYTES = 20_000_000
_INITIAL_SUM_TOLERANCE = 1e-12
_THRESHOLD_LOG_TOLERANCE = 1e-12

LIMITATIONS = (
    "All states are normalized global cell masses summing to one; there are no absolute cell counts or region sizes.",
    "Regions are labels on a directed rate network: there is no geometry, distance, diffusion length, spatial extent, or delivery map.",
    "No mutation acquisition or clone creation occurs; a globally zero clone remains zero, while movement can introduce an existing clone into a zero-mass region.",
    "No immune surveillance, immune clearance, or immune-mediated selection is modeled.",
    "No lineage transitions, differentiation, epigenetic-state coupling, or pigmentation coupling is modeled.",
    "No tissue-function, malignant-conversion, neoplasia, metastasis, clinical-risk, or clinical-readiness inference is made.",
    "Selection followed by movement is documented first-order operator splitting, not a coupled spatial ODE; movement and sampled timing are grid dependent.",
    "Growth rates, exposure multipliers, movement rates, surveillance fractions, thresholds, and initial masses are arbitrary hypothetical inputs unless independently calibrated.",
    "Within-region detection thresholds are not assay sensitivity, sequencing sensitivity, or detection probabilities; surveillance coverage is not sensitivity or probability.",
    "Non-detection is not absence. Unevaluated and below-threshold states remain in the model, and observability is not biological risk.",
    "Detected lower bounds and unresolved upper bounds are observability bookkeeping, not true spatial extent, metastasis, safety, or clinical outcome estimates.",
    "Linear floats can underflow positive states to display zero; finite logs and underflow flags preserve the distinction from structural zero.",
    "Regional totals and within-region fractions are reported separately; no regional averaging or safe/unsafe ranking is performed.",
)


def _claim_assessment() -> dict[str, Any]:
    reasons = {
        "spatial_delivery_editing": [
            "Normalized regional masses and directed rates do not measure delivery, editing efficiency, geometry, distance, or true spatial extent."
        ],
        "clone_movement": [
            "Movement is hypothetical first-order operator-split rate arithmetic, not an observed migration process or a coupled spatial ODE."
        ],
        "tissue_function": [
            "No tissue-state, physiological-function, lineage, or functional-rescue model or measured functional denominator is supplied."
        ],
        "oncogenic_outcomes": [
            "No malignant conversion, neoplasia, metastasis, pathology, immune, or oncogenic outcome model or cohort evidence is supplied."
        ],
        "clinical_readiness": [
            "Synthetic normalized scenario arithmetic supplies no clinical efficacy, safety, risk, dosing, or readiness evidence."
        ],
    }
    return {
        name: {
            "status": "not_assessed",
            "claim_supported": False,
            "blocking_reasons": reason_list,
        }
        for name, reason_list in reasons.items()
    }


def load_spatial_clonal_dynamics_input(path: str | Path) -> dict[str, Any]:
    """Load bounded UTF-8 JSON, rejecting duplicates, pipes/non-regular files, and NaN/Infinity."""
    return load_simulator_json(
        path,
        max_bytes=MAX_INPUT_BYTES,
        label="spatial-clonal input",
        nesting_error="JSON nesting is too deep",
    )


def _bounded_rate(value: Any, name: str, *, nonnegative: bool = False) -> float:
    number = require_number(value, name)
    if abs(number) > MAX_RATE_ABS or (nonnegative and number < 0.0):
        qualifier = "nonnegative and at most" if nonnegative else "have absolute value at most"
        raise ValueError(f"{name} must be {qualifier} {MAX_RATE_ABS}")
    return number


def _validate_clone(value: Any, ploidy: int, name: str) -> dict[str, Any]:
    clone = require_mapping(value, name)
    require_keys(
        clone,
        required={
            "id",
            "role",
            "locus",
            "initial_global_cell_fraction",
            "altered_alleles_per_cell",
            "baseline_net_growth_per_year",
            "notes",
        },
        name=name,
    )
    clone_id = require_text(clone["id"], f"{name}.id")
    role = clone["role"]
    if role not in CLONE_ROLES:
        raise ValueError(f"{name}.role must be one of {', '.join(CLONE_ROLES)} (got {bounded_repr(role)})")
    locus = require_text(clone["locus"], f"{name}.locus")
    initial = require_fraction(clone["initial_global_cell_fraction"], f"{name}.initial_global_cell_fraction")
    altered = clone["altered_alleles_per_cell"]
    if type(altered) is not int or not 0 <= altered <= ploidy:
        raise ValueError(f"{name}.altered_alleles_per_cell must be an integer from 0 to ploidy")
    growth = _bounded_rate(clone["baseline_net_growth_per_year"], f"{name}.baseline_net_growth_per_year")
    notes = require_text(clone["notes"], f"{name}.notes", maximum=4000, allow_empty=True)
    return {
        "id": clone_id,
        "role": role,
        "locus": locus,
        "initial_global_cell_fraction": initial,
        "altered_alleles_per_cell": altered,
        "baseline_net_growth_per_year": growth,
        "notes": notes,
    }


def _window_bounds(
    window: Mapping[str, Any],
    *,
    horizon: float,
    step: float,
    step_count: int,
    name: str,
) -> tuple[float, float, int, int]:
    return validate_window_bounds(
        window,
        horizon=horizon,
        step=step,
        step_count=step_count,
        name=name,
        horizon_field="horizon_years",
        step_field="step_years",
    )


def _validate_exposure(
    value: Any,
    clone_ids: set[str],
    *,
    horizon: float,
    step: float,
    step_count: int,
    name: str,
) -> dict[str, Any]:
    exposure = require_mapping(value, name)
    require_keys(
        exposure,
        required={"id", "start_year", "end_year", "clone_net_growth_multipliers"},
        optional={"notes"},
        name=name,
    )
    exposure_id = require_text(exposure["id"], f"{name}.id")
    start, end, start_step, end_step = _window_bounds(
        exposure, horizon=horizon, step=step, step_count=step_count, name=name
    )
    raw_multipliers = require_mapping(exposure["clone_net_growth_multipliers"], f"{name}.clone_net_growth_multipliers")
    if set(raw_multipliers) != clone_ids:
        raise ValueError(
            bounded_missing_extra_message(
                f"{name} multipliers must cover every region clone exactly",
                clone_ids - raw_multipliers.keys(),
                raw_multipliers.keys() - clone_ids,
            )
        )
    multipliers: dict[str, float] = {}
    for clone_id in sorted(clone_ids):
        multipliers[clone_id] = _bounded_rate(
            raw_multipliers[clone_id],
            f"{name}.clone_net_growth_multipliers.{bounded_repr(clone_id)}",
            nonnegative=True,
        )
    notes = require_text(exposure.get("notes", ""), f"{name}.notes", maximum=4000, allow_empty=True)
    return {
        "id": exposure_id,
        "start_year": start,
        "end_year": end,
        "start_step": start_step,
        "end_step": end_step,
        "clone_net_growth_multipliers": multipliers,
        "notes": notes,
    }


def _validate_movement(
    value: Any,
    clone_ids: set[str],
    region_ids: set[str],
    *,
    horizon: float,
    step: float,
    step_count: int,
    name: str,
) -> dict[str, Any]:
    movement = require_mapping(value, name)
    require_keys(
        movement,
        required={"id", "clone_id", "start_year", "end_year", "edges"},
        optional={"notes"},
        name=name,
    )
    movement_id = require_text(movement["id"], f"{name}.id")
    clone_id = require_text(movement["clone_id"], f"{name}.clone_id")
    if clone_id not in clone_ids:
        raise ValueError(f"{name}.clone_id is unknown: {bounded_repr(clone_id)}")
    start, end, start_step, end_step = _window_bounds(
        movement, horizon=horizon, step=step, step_count=step_count, name=name
    )
    raw_edges = require_sequence(movement["edges"], f"{name}.edges")
    if len(raw_edges) > MAX_EDGES_PER_MOVEMENT_WINDOW:
        raise ValueError(f"{name} exceeds {MAX_EDGES_PER_MOVEMENT_WINDOW} edges")
    edges: list[dict[str, Any]] = []
    directed_pairs: set[tuple[str, str]] = set()
    for edge_index, raw_edge in enumerate(raw_edges):
        edge_name = f"{name}.edges[{edge_index}]"
        edge = require_mapping(raw_edge, edge_name)
        require_keys(edge, required={"from", "to", "rate"}, name=edge_name)
        source = require_text(edge["from"], f"{edge_name}.from")
        destination = require_text(edge["to"], f"{edge_name}.to")
        if source not in region_ids or destination not in region_ids:
            raise ValueError(f"{edge_name} has an unknown region endpoint")
        if source == destination:
            raise ValueError(f"{edge_name} must not be a self edge")
        pair = (source, destination)
        if pair in directed_pairs:
            raise ValueError(
                f"{name} has a duplicate directed edge: {bounded_repr(source)} -> {bounded_repr(destination)}"
            )
        directed_pairs.add(pair)
        rate = _bounded_rate(edge["rate"], f"{edge_name}.rate", nonnegative=True)
        edges.append({"from": source, "to": destination, "rate": rate})
    notes = require_text(movement.get("notes", ""), f"{name}.notes", maximum=4000, allow_empty=True)
    return {
        "id": movement_id,
        "clone_id": clone_id,
        "start_year": start,
        "end_year": end,
        "start_step": start_step,
        "end_step": end_step,
        "edges": edges,
        "notes": notes,
    }


def _require_full_coverage(windows: Sequence[Mapping[str, Any]], step_count: int, name: str) -> None:
    covered = [False] * step_count
    for window in windows:
        for index in range(window["start_step"], window["end_step"]):
            covered[index] = True
    if not all(covered):
        first_missing = covered.index(False)
        raise ValueError(f"{name} must cover every integration interval; first missing step is {first_missing}")


def _identity(clone: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "role": clone["role"],
        "locus": clone["locus"],
        "altered_alleles_per_cell": clone["altered_alleles_per_cell"],
        "baseline_net_growth_per_year": clone["baseline_net_growth_per_year"],
    }


def _validate_scenarios(
    scenarios: Sequence[Mapping[str, Any]],
    *,
    ploidy: int,
    horizon: float,
    step: float,
    step_count: int,
) -> list[dict[str, Any]]:
    if not scenarios:
        raise ValueError("scenarios must be nonempty")
    if len(scenarios) > MAX_SCENARIOS:
        raise ValueError(f"at most {MAX_SCENARIOS} scenarios are allowed")
    validated: list[dict[str, Any]] = []
    scenario_ids: set[str] = set()
    total_samples = 0
    for scenario_index, raw_scenario in enumerate(scenarios):
        name = f"scenarios[{scenario_index}]"
        scenario = require_mapping(raw_scenario, name)
        require_keys(scenario, required={"id", "description", "regions", "movement_windows"}, name=name)
        scenario_id = require_text(scenario["id"], f"{name}.id")
        if scenario_id in scenario_ids:
            raise ValueError(f"duplicate scenario id: {bounded_repr(scenario_id)}")
        scenario_ids.add(scenario_id)
        description = require_text(scenario["description"], f"{name}.description", maximum=4000)
        raw_regions = require_sequence(scenario["regions"], f"{name}.regions")
        if not raw_regions:
            raise ValueError(f"{name}.regions must be nonempty")
        if len(raw_regions) > MAX_REGIONS_PER_SCENARIO:
            raise ValueError(f"{name} exceeds {MAX_REGIONS_PER_SCENARIO} regions")

        regions: list[dict[str, Any]] = []
        region_ids: set[str] = set()
        canonical_identities: dict[str, dict[str, Any]] | None = None
        initial_total = 0.0
        for region_index, raw_region in enumerate(raw_regions):
            region_name = f"{name}.regions[{region_index}]"
            region = require_mapping(raw_region, region_name)
            require_keys(
                region,
                required={
                    "id",
                    "surveillance_cell_fraction",
                    "detection_threshold_cell_fraction",
                    "clones",
                    "exposure_windows",
                },
                name=region_name,
            )
            region_id = require_text(region["id"], f"{region_name}.id")
            if region_id in region_ids:
                raise ValueError(f"{name} has duplicate region id: {bounded_repr(region_id)}")
            region_ids.add(region_id)
            coverage = require_fraction(region["surveillance_cell_fraction"], f"{region_name}.surveillance_cell_fraction")
            raw_clones = require_sequence(region["clones"], f"{region_name}.clones")
            if not raw_clones:
                raise ValueError(f"{region_name}.clones must be nonempty")
            if canonical_identities is None and len(raw_clones) > MAX_CLONES_PER_SCENARIO:
                raise ValueError(f"{name} exceeds {MAX_CLONES_PER_SCENARIO} clones")
            clones: list[dict[str, Any]] = []
            identities: dict[str, dict[str, Any]] = {}
            for clone_index, raw_clone in enumerate(raw_clones):
                clone = _validate_clone(raw_clone, ploidy, f"{region_name}.clones[{clone_index}]")
                clone_id = clone["id"]
                if clone_id in identities:
                    raise ValueError(f"{region_name} has duplicate clone id: {bounded_repr(clone_id)}")
                identities[clone_id] = _identity(clone)
                clones.append(clone)
            if canonical_identities is None:
                canonical_identities = identities
            elif identities != canonical_identities:
                missing = [bounded_repr(k) for k in sorted(canonical_identities.keys() - identities.keys())[:8]]
                extra = [bounded_repr(k) for k in sorted(identities.keys() - canonical_identities.keys())[:8]]
                mismatched = [
                    bounded_repr(clone_id)
                    for clone_id in sorted(canonical_identities.keys() & identities.keys())[:8]
                    if identities[clone_id] != canonical_identities[clone_id]
                ]
                raise ValueError(
                    f"{region_name} clones must match the first region exactly in IDs/role/locus/zygosity/baseline growth "
                    f"(missing={missing}, unknown={extra}, mismatched={mismatched})"
                )
            assert canonical_identities is not None
            clone_ids = set(canonical_identities)
            raw_thresholds = require_mapping(
                region["detection_threshold_cell_fraction"], f"{region_name}.detection_threshold_cell_fraction"
            )
            loci = {identity["locus"] for identity in canonical_identities.values()}
            if set(raw_thresholds) != loci:
                raise ValueError(
                    bounded_missing_extra_message(
                        f"{region_name} detection thresholds must cover every tracked locus exactly",
                        loci - raw_thresholds.keys(),
                        raw_thresholds.keys() - loci,
                    )
                )
            thresholds = {
                locus: require_fraction(
                    raw_thresholds[locus],
                    f"{region_name}.detection_threshold_cell_fraction.{bounded_repr(locus)}",
                )
                for locus in sorted(loci)
            }
            clones.sort(key=lambda clone: clone["id"])
            initial_total = math.fsum(
                [initial_total, *[clone["initial_global_cell_fraction"] for clone in clones]]
            )
            raw_exposures = require_sequence(region["exposure_windows"], f"{region_name}.exposure_windows")
            if not raw_exposures:
                raise ValueError(f"{region_name}.exposure_windows must cover every interval")
            if len(raw_exposures) > MAX_EXPOSURE_WINDOWS_PER_REGION:
                raise ValueError(f"{region_name} exceeds {MAX_EXPOSURE_WINDOWS_PER_REGION} exposure windows")
            exposures: list[dict[str, Any]] = []
            exposure_ids: set[str] = set()
            for exposure_index, raw_exposure in enumerate(raw_exposures):
                exposure = _validate_exposure(
                    raw_exposure,
                    clone_ids,
                    horizon=horizon,
                    step=step,
                    step_count=step_count,
                    name=f"{region_name}.exposure_windows[{exposure_index}]",
                )
                if exposure["id"] in exposure_ids:
                    raise ValueError(f"{region_name} has duplicate exposure id: {bounded_repr(exposure['id'])}")
                exposure_ids.add(exposure["id"])
                exposures.append(exposure)
            _require_full_coverage(exposures, step_count, f"{region_name}.exposure_windows")
            regions.append(
                {
                    "id": region_id,
                    "surveillance_cell_fraction": coverage,
                    "detection_threshold_cell_fraction": thresholds,
                    "clones": clones,
                    "exposure_windows": exposures,
                }
            )

        if not math.isfinite(initial_total) or not math.isclose(
            initial_total, 1.0, rel_tol=0.0, abs_tol=_INITIAL_SUM_TOLERANCE
        ):
            raise ValueError(f"{name} initial_global_cell_fraction values must sum to 1 within {_INITIAL_SUM_TOLERANCE}")
        for region in regions:
            for clone in region["clones"]:
                clone["initial_global_cell_fraction"] /= initial_total

        assert canonical_identities is not None
        clone_ids = set(canonical_identities)
        raw_movements = require_sequence(scenario["movement_windows"], f"{name}.movement_windows")
        if not raw_movements:
            raise ValueError(f"{name}.movement_windows must cover every clone and interval")
        if len(raw_movements) > MAX_MOVEMENT_WINDOWS_PER_SCENARIO:
            raise ValueError(f"{name} exceeds {MAX_MOVEMENT_WINDOWS_PER_SCENARIO} movement windows")
        movements: list[dict[str, Any]] = []
        movement_ids: set[str] = set()
        per_clone_counts = {clone_id: 0 for clone_id in clone_ids}
        total_edges = 0
        for movement_index, raw_movement in enumerate(raw_movements):
            movement = _validate_movement(
                raw_movement,
                clone_ids,
                region_ids,
                horizon=horizon,
                step=step,
                step_count=step_count,
                name=f"{name}.movement_windows[{movement_index}]",
            )
            if movement["id"] in movement_ids:
                raise ValueError(f"{name} has duplicate scenario-wide movement id: {bounded_repr(movement['id'])}")
            movement_ids.add(movement["id"])
            per_clone_counts[movement["clone_id"]] += 1
            if per_clone_counts[movement["clone_id"]] > MAX_MOVEMENT_WINDOWS_PER_CLONE:
                raise ValueError(
                    f"{name} exceeds {MAX_MOVEMENT_WINDOWS_PER_CLONE} movement windows for {bounded_repr(movement['clone_id'])}"
                )
            total_edges += len(movement["edges"])
            if total_edges > MAX_EDGES_PER_SCENARIO:
                raise ValueError(f"{name} exceeds {MAX_EDGES_PER_SCENARIO} movement edges")
            movements.append(movement)
        for clone_id in sorted(clone_ids):
            clone_movements = [movement for movement in movements if movement["clone_id"] == clone_id]
            if not clone_movements:
                raise ValueError(f"{name}.movement_windows missing clone {bounded_repr(clone_id)}")
            _require_full_coverage(clone_movements, step_count, f"{name}.movement_windows for clone {bounded_repr(clone_id)}")

        total_samples += (step_count + 1) * len(regions) * len(clone_ids)
        if total_samples > MAX_REGIONAL_CLONE_SAMPLES:
            raise ValueError(
                f"simulation would exceed {MAX_REGIONAL_CLONE_SAMPLES} regional clone samples; "
                "reduce scenarios, regions, clones, or steps"
            )
        validated.append(
            {
                "id": scenario_id,
                "description": description,
                "regions": regions,
                "movement_windows": movements,
                "clone_identities": canonical_identities,
            }
        )
    return validated


def _metric(log_value: float | None, prefix: str, *, null_for_none: bool = False) -> dict[str, Any]:
    linear, underflow = linear_from_log(log_value, null_for_none=null_for_none)
    return {
        prefix: linear,
        f"log_{prefix}": log_value,
        f"{prefix}_float_underflow": underflow,
    }


def _vaf_metric(log_fraction: float | None, altered: int, ploidy: int, prefix: str, *, null_for_none: bool = False) -> dict[str, Any]:
    if altered > 0 and log_fraction is not None:
        log_vaf = log_fraction + math.log(altered / ploidy)
    else:
        log_vaf = None
    return _metric(log_vaf, prefix, null_for_none=null_for_none)


def _role_metrics(role_logs: Mapping[str, float | None], prefix: str = "role_global_cell_fractions") -> dict[str, Any]:
    values: dict[str, float] = {}
    logs: dict[str, float | None] = {}
    underflow: dict[str, bool] = {}
    for role in CLONE_ROLES:
        log_value = role_logs[role]
        value, flag = linear_from_log(log_value)
        assert isinstance(value, float)
        values[role] = value
        logs[role] = log_value
        underflow[role] = flag
    log_prefix = f"log_{prefix}"
    return {
        prefix: values,
        log_prefix: logs,
        f"{prefix[:-1]}_float_underflow": underflow,
    }


def _aggregate_metrics(log_value: float | None, prefix: str) -> dict[str, Any]:
    return _metric(log_value, prefix)


def _active_exposure_ids(region: Mapping[str, Any], step_index: int, step_count: int) -> list[str]:
    if step_index >= step_count:
        return []
    return [
        exposure["id"]
        for exposure in region["exposure_windows"]
        if exposure["start_step"] <= step_index < exposure["end_step"]
    ]


def _active_movement_ids(scenario: Mapping[str, Any], clone_id: str, step_index: int, step_count: int) -> list[str]:
    if step_index >= step_count:
        return []
    return [
        movement["id"]
        for movement in scenario["movement_windows"]
        if movement["clone_id"] == clone_id
        and movement["start_step"] <= step_index < movement["end_step"]
    ]


def _preflight_active_id_budgets(scenarios: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """Count sampled active-ID references, characters, and JSON bytes without building samples."""
    window_collections = [
        [exposure for region in scenario["regions"] for exposure in region["exposure_windows"]]
        for scenario in scenarios
    ]
    window_collections.extend(scenario["movement_windows"] for scenario in scenarios)
    return preflight_active_id_budgets(
        window_collections,
        max_references=MAX_ACTIVE_ID_REFERENCES,
        max_characters=MAX_ACTIVE_ID_CHARACTERS,
        max_json_bytes=MAX_ACTIVE_ID_JSON_BYTES,
        reference_error=(
            f"sampled active-ID reference budget exceeds {MAX_ACTIVE_ID_REFERENCES} across scenarios; "
            "reduce overlapping windows or steps"
        ),
        character_error=(
            f"sampled active-ID character budget exceeds {MAX_ACTIVE_ID_CHARACTERS} across scenarios; "
            "reduce ID lengths, overlapping windows, or steps"
        ),
        json_bytes_error=(
            f"sampled active-ID JSON byte budget exceeds {MAX_ACTIVE_ID_JSON_BYTES} across scenarios; "
            "reduce ID lengths, overlapping windows, or steps"
        ),
    )


def _selection_exponent(
    clone: Mapping[str, Any],
    active: Sequence[Mapping[str, Any]],
    step: float,
    step_index: int,
) -> float:
    """Compose exposure multipliers in log space before exponentiation."""
    growth = clone["baseline_net_growth_per_year"]
    if growth == 0.0:
        return 0.0
    multipliers = [exposure["clone_net_growth_multipliers"][clone["id"]] for exposure in active]
    if any(multiplier == 0.0 for multiplier in multipliers):
        return 0.0
    log_multiplier = math.fsum(math.log(multiplier) for multiplier in multipliers)
    log_magnitude = math.fsum([math.log(abs(growth)), math.log(step), log_multiplier])
    if not math.isfinite(log_magnitude):
        raise ValueError(f"non-finite log selection exponent for {bounded_repr(clone['id'])} at step {step_index}")
    try:
        magnitude = math.exp(log_magnitude)
    except OverflowError as error:
        raise ValueError(
            f"effective selection exponent exceeds finite float range for {bounded_repr(clone['id'])} at step {step_index}"
        ) from error
    if not math.isfinite(magnitude):
        raise ValueError(f"effective selection exponent exceeds finite float range for {bounded_repr(clone['id'])} at step {step_index}")
    return magnitude if growth > 0.0 else -magnitude


def _outgoing_log_coefficients(total_rate: float, step: float) -> tuple[float, float]:
    """Return log(retention) and log(total outgoing fraction), preserving tiny rates."""
    product = total_rate * step
    if not math.isfinite(product):
        raise ValueError("total outgoing movement rate times step_years must be finite")
    if product > 0.0:
        outgoing = -math.expm1(-product)
        if outgoing > 0.0:
            return -product, math.log(outgoing)
    with localcontext() as context:
        context.prec = 800
        exact_product = Decimal.from_float(total_rate) * Decimal.from_float(step)
        exact_outgoing = -((-exact_product).exp() - Decimal(1))
        log_outgoing = float(exact_outgoing.ln())
        retention = -float(exact_product)
    if not math.isfinite(log_outgoing):
        raise ValueError("movement outgoing logarithm must be finite")
    return retention, log_outgoing


def _select_and_move(
    scenario: Mapping[str, Any],
    log_masses: Sequence[Sequence[float | None]],
    step: float,
    step_index: int,
) -> list[list[float | None]]:
    regions = scenario["regions"]
    clone_ids = [clone["id"] for clone in regions[0]["clones"]]
    log_weights: list[list[float | None]] = []
    flat_weights: list[float | None] = []
    for region_index, region in enumerate(regions):
        active = [
            exposure
            for exposure in region["exposure_windows"]
            if exposure["start_step"] <= step_index < exposure["end_step"]
        ]
        region_weights: list[float | None] = []
        for clone_index, clone in enumerate(region["clones"]):
            log_mass = log_masses[region_index][clone_index]
            if log_mass is None:
                region_weights.append(None)
                flat_weights.append(None)
                continue
            exponent = _selection_exponent(clone, active, step, step_index)
            log_weight = log_mass + exponent
            if not math.isfinite(log_weight):
                raise ValueError(f"non-finite effective log weight for {bounded_repr(clone['id'])} at step {step_index}")
            region_weights.append(log_weight)
            flat_weights.append(log_weight)
        log_weights.append(region_weights)
    normalizer = log_sum_exp(flat_weights, error_message="log-sum-exp produced a non-finite value")
    if normalizer is None:
        raise ValueError(f"global normalization failed at step {step_index}: all states are structural zero")
    selected = [
        [None if value is None else value - normalizer for value in region_weights]
        for region_weights in log_weights
    ]

    moved: list[list[float | None]] = [[None] * len(clone_ids) for _ in regions]
    region_indices = {region["id"]: index for index, region in enumerate(regions)}
    for clone_index, clone_id in enumerate(clone_ids):
        active_movements = [
            movement
            for movement in scenario["movement_windows"]
            if movement["clone_id"] == clone_id
            and movement["start_step"] <= step_index < movement["end_step"]
        ]
        outgoing: list[dict[int, list[float]]] = [dict() for _ in regions]
        for movement in active_movements:
            for edge in movement["edges"]:
                if edge["rate"] == 0.0:
                    continue
                source = region_indices[edge["from"]]
                destination = region_indices[edge["to"]]
                outgoing[source].setdefault(destination, []).append(edge["rate"])
        contributions: list[list[float | None]] = [[] for _ in regions]
        for source in range(len(regions)):
            source_log = selected[source][clone_index]
            if source_log is None:
                continue
            edge_rates = {
                destination: math.fsum(rates)
                for destination, rates in outgoing[source].items()
            }
            total_rate = math.fsum(edge_rates.values())
            if not math.isfinite(total_rate):
                raise ValueError(f"non-finite total outgoing movement rate for {bounded_repr(clone_id)} at step {step_index}")
            if total_rate == 0.0:
                contributions[source].append(source_log)
                continue
            retention, log_outgoing_fraction = _outgoing_log_coefficients(total_rate, step)
            retained_log = source_log + retention
            if not math.isfinite(retained_log):
                raise ValueError(f"non-finite retained movement log state for {bounded_repr(clone_id)} at step {step_index}")
            contributions[source].append(retained_log)
            log_total_rate = math.log(total_rate)
            for destination, edge_rate in edge_rates.items():
                if edge_rate == 0.0:
                    continue
                transfer_log = source_log + log_outgoing_fraction + math.log(edge_rate) - log_total_rate
                if not math.isfinite(transfer_log):
                    raise ValueError(f"non-finite transferred movement log state for {bounded_repr(clone_id)} at step {step_index}")
                contributions[destination].append(transfer_log)
        for destination in range(len(regions)):
            moved[destination][clone_index] = log_sum_exp(
                contributions[destination],
                error_message="log-sum-exp produced a non-finite value",
            )
    return moved


def _sample(
    scenario: Mapping[str, Any],
    log_masses: Sequence[Sequence[float | None]],
    ploidy: int,
    time_years: float,
    step_index: int,
    step_count: int,
) -> dict[str, Any]:
    regions = scenario["regions"]
    clone_ids = [clone["id"] for clone in regions[0]["clones"]]
    region_samples: dict[str, Any] = {}
    regional_role_logs: list[dict[str, float | None]] = []
    for region_index, region in enumerate(regions):
        region_log_masses = log_masses[region_index]
        total_log = log_sum_exp(list(region_log_masses), error_message="log-sum-exp produced a non-finite value")
        coverage = region["surveillance_cell_fraction"]
        log_evaluated = total_log + math.log(coverage) if total_log is not None and coverage > 0.0 else None
        log_unevaluated = total_log + math.log1p(-coverage) if total_log is not None and coverage < 1.0 else None
        clone_samples: dict[str, Any] = {}
        for clone_index, clone in enumerate(region["clones"]):
            clone_id = clone["id"]
            log_mass = region_log_masses[clone_index]
            log_within = log_mass - total_log if log_mass is not None and total_log is not None else None
            zero_total = total_log is None
            log_detected_evaluated = (
                log_mass + math.log(coverage) if log_mass is not None and coverage > 0.0 else None
            )
            threshold = region["detection_threshold_cell_fraction"][clone["locus"]]
            threshold_met = (
                log_within is not None
                and coverage > 0.0
                and (
                    threshold == 0.0
                    or log_within >= math.log(threshold) - _THRESHOLD_LOG_TOLERANCE
                )
            )
            value: dict[str, Any] = {
                **_metric(log_mass, "global_cell_fraction"),
                **_metric(log_within, "within_region_cell_fraction", null_for_none=zero_total),
                **_vaf_metric(
                    log_within,
                    clone["altered_alleles_per_cell"],
                    ploidy,
                    "regional_locus_variant_allele_fraction",
                    null_for_none=zero_total,
                ),
                "clone_threshold_met": threshold_met,
            }
            detected_observable_log = log_detected_evaluated if threshold_met else None
            value.update(_metric(detected_observable_log, "clone_threshold_observable_global_cell_fraction", null_for_none=True))
            within_observable_log = log_within if threshold_met else None
            value.update(_metric(within_observable_log, "clone_threshold_observable_within_region_cell_fraction", null_for_none=True))
            if threshold_met and clone["altered_alleles_per_cell"] > 0 and log_within is not None:
                observable_vaf_log = log_within + math.log(clone["altered_alleles_per_cell"] / ploidy)
            else:
                observable_vaf_log = None
            value.update(
                _metric(
                    observable_vaf_log,
                    "clone_threshold_observable_regional_locus_variant_allele_fraction",
                    null_for_none=True,
                )
            )
            clone_samples[clone_id] = value
        role_logs = role_log_totals(region["clones"], region_log_masses)
        regional_role_logs.append(role_logs)
        unintended_log = log_sum_exp(
            [role_logs["unintended_bystander"], role_logs["unintended_off_target"]],
            error_message="log-sum-exp produced a non-finite value",
        )
        region_samples[region["id"]] = {
            **_metric(total_log, "regional_total_global_cell_fraction"),
            **_metric(log_evaluated, "evaluated_global_cell_fraction"),
            **_metric(log_unevaluated, "unevaluated_global_cell_fraction"),
            "surveillance_cell_fraction": coverage,
            "clones": clone_samples,
            **_role_metrics(role_logs),
            **_aggregate_metrics(role_logs["intended_clean"], "intended_clean_global_cell_fraction"),
            **_aggregate_metrics(unintended_log, "unintended_edit_global_cell_fraction"),
        }

    global_clone_samples: dict[str, Any] = {}
    global_role_logs = {
        role: log_sum_exp(
            [region_roles[role] for region_roles in regional_role_logs],
            error_message="log-sum-exp produced a non-finite value",
        )
        for role in CLONE_ROLES
    }
    for clone_index, clone_id in enumerate(clone_ids):
        identity = scenario["clone_identities"][clone_id]
        regional_logs = [log_masses[region_index][clone_index] for region_index in range(len(regions))]
        global_log = log_sum_exp(regional_logs, error_message="log-sum-exp produced a non-finite value")
        detected_components: list[float | None] = []
        unresolved_components: list[float | None] = []
        threshold_positive_ids: list[str] = []
        unevaluated_region_ids: list[str] = []
        for region_index, region in enumerate(regions):
            region_id = region["id"]
            region_clone = region_samples[region_id]["clones"][clone_id]
            coverage = region["surveillance_cell_fraction"]
            if coverage < 1.0:
                unevaluated_region_ids.append(region_id)
            if region_clone["clone_threshold_met"]:
                threshold_positive_ids.append(region_id)
            log_mass = regional_logs[region_index]
            evaluated_log = log_mass + math.log(coverage) if log_mass is not None and coverage > 0.0 else None
            unevaluated_log = log_mass + math.log1p(-coverage) if log_mass is not None and coverage < 1.0 else None
            if region_clone["clone_threshold_met"]:
                detected_components.append(evaluated_log)
                unresolved_components.append(evaluated_log)
            else:
                unresolved_components.append(evaluated_log)
            unresolved_components.append(unevaluated_log)
        detected_log = log_sum_exp(detected_components, error_message="log-sum-exp produced a non-finite value")
        unresolved_log = log_sum_exp(unresolved_components, error_message="log-sum-exp produced a non-finite value")
        if global_log is not None:
            if detected_log is not None and detected_log > global_log:
                detected_log = global_log
            if unresolved_log is None or unresolved_log < global_log:
                unresolved_log = global_log
        global_clone_samples[clone_id] = {
            **_metric(global_log, "global_cell_fraction"),
            **_vaf_metric(
                global_log,
                identity["altered_alleles_per_cell"],
                ploidy,
                "global_locus_variant_allele_fraction",
            ),
            **_metric(detected_log, "detected_global_cell_fraction_lower_bound"),
            **_metric(unresolved_log, "unresolved_global_cell_fraction_upper_bound"),
            "sampled_threshold_positive_region_ids": threshold_positive_ids,
            "sampled_threshold_positive_region_count": len(threshold_positive_ids),
            "unevaluated_region_ids": unevaluated_region_ids,
        }

    unintended_global_log = log_sum_exp(
        [global_role_logs["unintended_bystander"], global_role_logs["unintended_off_target"]],
        error_message="log-sum-exp produced a non-finite value",
    )
    global_total_log = log_sum_exp(
        [global_clone_samples[clone_id]["log_global_cell_fraction"] for clone_id in clone_ids],
        error_message="log-sum-exp produced a non-finite value",
    )
    return {
        "time_years": time_years,
        "active_exposure_window_ids": {
            region["id"]: _active_exposure_ids(region, step_index, step_count)
            for region in regions
        },
        "active_movement_window_ids": {
            clone_id: _active_movement_ids(scenario, clone_id, step_index, step_count)
            for clone_id in clone_ids
        },
        **_metric(global_total_log, "global_total_cell_fraction"),
        "regions": region_samples,
        "global_clones": global_clone_samples,
        **_role_metrics(global_role_logs),
        **_aggregate_metrics(global_role_logs["intended_clean"], "intended_clean_global_cell_fraction"),
        **_aggregate_metrics(unintended_global_log, "unintended_edit_global_cell_fraction"),
    }


def _state_summary(entries: Sequence[tuple[float | None, float | None, bool]], prefix: str) -> dict[str, Any]:
    initial_linear, initial_log, initial_underflow = entries[0]
    final_linear, final_log, final_underflow = entries[-1]
    max_log = max((entry[1] for entry in entries if entry[1] is not None), default=None)
    if max_log is not None:
        max_linear, max_underflow = linear_from_log(max_log)
    else:
        has_defined_zero = any(entry[0] is not None for entry in entries)
        max_linear = 0.0 if has_defined_zero else None
        max_underflow = False
    return {
        f"initial_{prefix}": initial_linear,
        f"initial_log_{prefix}": initial_log,
        f"initial_{prefix}_float_underflow": initial_underflow,
        f"final_{prefix}": final_linear,
        f"final_log_{prefix}": final_log,
        f"final_{prefix}_float_underflow": final_underflow,
        f"max_{prefix}": max_linear,
        f"max_log_{prefix}": max_log,
        f"max_{prefix}_float_underflow": max_underflow,
    }


def _summary_entries(values: Sequence[Mapping[str, Any]], prefix: str) -> list[tuple[float | None, float | None, bool]]:
    return [
        (value[prefix], value[f"log_{prefix}"], value[f"{prefix}_float_underflow"])
        for value in values
    ]


def _scenario_summaries(scenario: Mapping[str, Any], samples: Sequence[Mapping[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    region_summary: dict[str, Any] = {}
    global_summary: dict[str, Any] = {}
    clone_ids = list(scenario["clone_identities"])
    for region in scenario["regions"]:
        region_id = region["id"]
        region_summary[region_id] = {}
        regional_values = [sample["regions"][region_id]["clones"] for sample in samples]
        for clone_id in clone_ids:
            values = [value[clone_id] for value in regional_values]
            first_regional = next(
                (sample["time_years"] for sample, value in zip(samples, values, strict=True) if value["clone_threshold_met"]),
                None,
            )
            region_summary[region_id][clone_id] = {
                **_state_summary(_summary_entries(values, "global_cell_fraction"), "global_cell_fraction"),
                **_state_summary(_summary_entries(values, "within_region_cell_fraction"), "within_region_cell_fraction"),
                **_state_summary(
                    _summary_entries(values, "regional_locus_variant_allele_fraction"),
                    "regional_locus_variant_allele_fraction",
                ),
                "first_sampled_regional_threshold_year": first_regional,
            }
    for clone_id in clone_ids:
        values = [sample["global_clones"][clone_id] for sample in samples]
        first_detected = next(
            (
                sample["time_years"]
                for sample, value in zip(samples, values, strict=True)
                if value["sampled_threshold_positive_region_count"] > 0
            ),
            None,
        )
        global_summary[clone_id] = {
            **_state_summary(_summary_entries(values, "global_cell_fraction"), "global_cell_fraction"),
            **_state_summary(
                _summary_entries(values, "global_locus_variant_allele_fraction"),
                "global_locus_variant_allele_fraction",
            ),
            **_state_summary(
                _summary_entries(values, "detected_global_cell_fraction_lower_bound"),
                "detected_global_cell_fraction_lower_bound",
            ),
            **_state_summary(
                _summary_entries(values, "unresolved_global_cell_fraction_upper_bound"),
                "unresolved_global_cell_fraction_upper_bound",
            ),
            "first_sampled_detected_threshold_year": first_detected,
        }
    return region_summary, global_summary


def _final_delta(current: Mapping[str, Any], reference: Mapping[str, Any], prefix: str) -> dict[str, Any]:
    period = "final"
    return comparison_delta(
        current[f"{period}_{prefix}"],
        reference[f"{period}_{prefix}"],
        current[f"{period}_log_{prefix}"],
        reference[f"{period}_log_{prefix}"],
        current[f"{period}_{prefix}_float_underflow"],
        reference[f"{period}_{prefix}_float_underflow"],
        null_linear_status="undefined_zero_regional_total",
    )


def _region_compatibility(scenario: Mapping[str, Any], baseline: Mapping[str, Any]) -> tuple[str, list[str], list[str], list[str]]:
    current_regions = {region["id"]: region for region in scenario["regions"]}
    reference_regions = {region["id"]: region for region in baseline["regions"]}
    missing_or_added = sorted(current_regions.keys() ^ reference_regions.keys())
    if missing_or_added:
        return "incompatible_region_definitions", missing_or_added, [], []
    surveillance_mismatches = sorted(
        region_id
        for region_id in current_regions
        if current_regions[region_id]["surveillance_cell_fraction"]
        != reference_regions[region_id]["surveillance_cell_fraction"]
    )
    threshold_mismatches = sorted(
        region_id
        for region_id in current_regions
        if current_regions[region_id]["detection_threshold_cell_fraction"]
        != reference_regions[region_id]["detection_threshold_cell_fraction"]
    )
    if surveillance_mismatches:
        return "incompatible_surveillance_coverage", [], surveillance_mismatches, threshold_mismatches
    if threshold_mismatches:
        return "incompatible_detection_thresholds", [], [], threshold_mismatches
    return "comparable", [], [], []


def _comparison(scenario: Mapping[str, Any], baseline: Mapping[str, Any]) -> dict[str, Any]:
    region_status, region_differences, coverage_differences, threshold_differences = _region_compatibility(
        scenario, baseline
    )
    current_identities = scenario["clone_identities"]
    reference_identities = baseline["clone_identities"]
    clone_ids = list(reference_identities)
    clone_ids.extend(clone_id for clone_id in current_identities if clone_id not in reference_identities)
    global_deltas: dict[str, Any] = {}
    regional_deltas: dict[str, Any] = {}
    for clone_id in clone_ids:
        current_identity = current_identities.get(clone_id)
        reference_identity = reference_identities.get(clone_id)
        if current_identity is None or reference_identity is None:
            status_record = {
                "status": "unmatched",
                "baseline_clone_present": reference_identity is not None,
                "scenario_clone_present": current_identity is not None,
                "deltas": None,
            }
            global_deltas[clone_id] = status_record
            regional_deltas[clone_id] = status_record
            continue
        mismatched = sorted(
            field for field in current_identity if current_identity[field] != reference_identity[field]
        )
        if mismatched:
            status_record = {
                "status": "incompatible_identity",
                "mismatched_identity_fields": mismatched,
                "baseline_identity": reference_identity,
                "scenario_identity": current_identity,
                "deltas": None,
            }
            global_deltas[clone_id] = status_record
            regional_deltas[clone_id] = status_record
            continue
        if region_status != "comparable":
            status_record = {
                "status": region_status,
                "mismatched_region_ids": region_differences,
                "mismatched_surveillance_region_ids": coverage_differences,
                "mismatched_detection_threshold_region_ids": threshold_differences,
                "deltas": None,
            }
            global_deltas[clone_id] = status_record
            regional_deltas[clone_id] = status_record
            continue
        current_global = scenario["global_clone_summary"][clone_id]
        reference_global = baseline["global_clone_summary"][clone_id]
        global_deltas[clone_id] = {
            "status": "comparable",
            "identity": current_identity,
            "deltas": {
                prefix: _final_delta(current_global, reference_global, prefix)
                for prefix in (
                    "global_cell_fraction",
                    "global_locus_variant_allele_fraction",
                    "detected_global_cell_fraction_lower_bound",
                    "unresolved_global_cell_fraction_upper_bound",
                )
            },
        }
        current_regions = scenario["region_clone_summary"]
        reference_regions = baseline["region_clone_summary"]
        regional_deltas[clone_id] = {
            "status": "comparable",
            "identity": current_identity,
            "regions": {
                region_id: {
                    prefix: _final_delta(
                        current_regions[region_id][clone_id],
                        reference_regions[region_id][clone_id],
                        prefix,
                    )
                    for prefix in (
                        "global_cell_fraction",
                        "within_region_cell_fraction",
                        "regional_locus_variant_allele_fraction",
                    )
                }
                for region_id in current_regions
            },
        }
    return {
        "scenario_id": scenario["id"],
        "baseline_scenario_id": baseline["id"],
        "region_compatibility_status": region_status,
        "mismatched_region_ids": region_differences,
        "mismatched_surveillance_region_ids": coverage_differences,
        "mismatched_detection_threshold_region_ids": threshold_differences,
        "global_clone_final_deltas": global_deltas,
        "regional_clone_final_deltas": regional_deltas,
    }


def _public_exposure(exposure: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": exposure["id"],
        "start_year": exposure["start_year"],
        "end_year": exposure["end_year"],
        "clone_net_growth_multipliers": exposure["clone_net_growth_multipliers"],
        "notes": exposure["notes"],
    }


def _public_movement(movement: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": movement["id"],
        "clone_id": movement["clone_id"],
        "start_year": movement["start_year"],
        "end_year": movement["end_year"],
        "edges": movement["edges"],
        "notes": movement["notes"],
    }


def simulate_spatial_clonal_dynamics(
    scenarios: Sequence[Mapping[str, Any]],
    *,
    horizon_years: float,
    step_years: float,
    ploidy: int,
) -> dict[str, Any]:
    """Run exact global selection followed by synchronous conservative movement."""
    if type(ploidy) is not int or ploidy not in (1, 2):
        raise ValueError("ploidy must be integer 1 (haploid) or 2 (diploid)")
    horizon, step, step_count = validate_time_grid(
        horizon_years,
        step_years,
        horizon_field="horizon_years",
        step_field="step_years",
        max_horizon=MAX_HORIZON_YEARS,
        max_steps=MAX_STEPS,
    )
    raw_scenarios = require_sequence(scenarios, "scenarios")
    validated = _validate_scenarios(
        raw_scenarios,
        ploidy=ploidy,
        horizon=horizon,
        step=step,
        step_count=step_count,
    )
    active_id_usage = _preflight_active_id_budgets(validated)
    scenario_reports: list[dict[str, Any]] = []
    for scenario in validated:
        regions = scenario["regions"]
        clone_ids = list(scenario["clone_identities"])
        log_masses = [
            [
                None if clone["initial_global_cell_fraction"] == 0.0 else math.log(clone["initial_global_cell_fraction"])
                for clone in region["clones"]
            ]
            for region in regions
        ]
        samples = [_sample(scenario, log_masses, ploidy, 0.0, 0, step_count)]
        for step_index in range(step_count):
            log_masses = _select_and_move(scenario, log_masses, step, step_index)
            next_step = step_index + 1
            samples.append(
                _sample(
                    scenario,
                    log_masses,
                    ploidy,
                    horizon if next_step == step_count else next_step * step,
                    next_step,
                    step_count,
                )
            )
        region_summary, global_summary = _scenario_summaries(scenario, samples)
        scenario_reports.append(
            {
                "id": scenario["id"],
                "description": scenario["description"],
                "clone_identities": scenario["clone_identities"],
                "regions": [
                    {
                        "id": region["id"],
                        "surveillance_cell_fraction": region["surveillance_cell_fraction"],
                        "detection_threshold_cell_fraction": region["detection_threshold_cell_fraction"],
                        "clones": region["clones"],
                        "exposure_windows": [_public_exposure(exposure) for exposure in region["exposure_windows"]],
                    }
                    for region in regions
                ],
                "movement_windows": [_public_movement(movement) for movement in scenario["movement_windows"]],
                "samples": samples,
                "region_clone_summary": region_summary,
                "global_clone_summary": global_summary,
                "clone_ids": clone_ids,
            }
        )
    comparisons = [_comparison(scenario, scenario_reports[0]) for scenario in scenario_reports[1:]]
    effective_output_cap = min(MAX_REPORT_BYTES, MAX_OUTPUT_BYTES)
    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "model_kind": "normalized_global_mass_replicator_then_synchronous_directed_movement",
        "operator_splitting": "first_order_selection_then_conservative_movement_not_coupled_spatial_ODE",
        "inputs": {
            "horizon_years": horizon,
            "step_years": step,
            "step_count": step_count,
            "ploidy": ploidy,
        },
        "scenarios": scenario_reports,
        "scenario_comparisons": comparisons,
        "resource_usage": {
            "active_id_references": active_id_usage["active_id_references"],
            "active_id_characters": active_id_usage["active_id_characters"],
            "active_id_json_bytes": active_id_usage["active_id_json_bytes"],
            "max_active_id_references": MAX_ACTIVE_ID_REFERENCES,
            "max_active_id_characters": MAX_ACTIVE_ID_CHARACTERS,
            "max_active_id_json_bytes": MAX_ACTIVE_ID_JSON_BYTES,
            "max_report_bytes": effective_output_cap,
            "max_output_bytes": MAX_OUTPUT_BYTES,
        },
        "state_representation": (
            "Finite log masses and log-sum-exp normalization preserve positive states through linear underflow; "
            "null logs denote structural zero. Movement is synchronous per clone and conserves global clone mass."
        ),
        "surveillance_semantics": (
            "Coverage partitions evaluated and unevaluated global mass, not sensitivity or probability. Detection requires "
            "positive coverage and a positive clone at or above threshold with a 1e-12 absolute log equality tolerance; "
            "threshold zero detects every positive covered clone. Non-detection is not absence. Lower/upper bounds are "
            "clamped to true global mass only as a roundoff-only conservative guard, then linear values and flags are derived."
        ),
        "comparison_basis": (
            "Final-only arithmetic deltas against the first scenario require matching clone identity including baseline growth, "
            "region IDs, exact surveillance coverage, and exact regional detection threshold maps. Underflowed linear deltas "
            "are null with log2 ratios retained; undefined zero-total within-region operands are null. No region averaging "
            "or clinical ranking."
        ),
        "claim_assessment": _claim_assessment(),
        "limitations": list(LIMITATIONS),
    }


def simulate_spatial_clonal_dynamics_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a schemaed input object and run the spatial clonal simulator."""
    validate_simulator_input_limits(
        document,
        "spatial-clonal input",
        nesting_error="JSON nesting is too deep",
    )
    document = require_mapping(document, "spatial-clonal input")
    require_keys(
        document,
        required={"schema_id", "horizon_years", "step_years", "ploidy", "scenarios"},
        name="spatial-clonal input",
    )
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    return simulate_spatial_clonal_dynamics(
        document["scenarios"],
        horizon_years=document["horizon_years"],
        step_years=document["step_years"],
        ploidy=document["ploidy"],
    )


def encode_spatial_clonal_dynamics(report: Mapping[str, Any]) -> bytes:
    """Stream deterministic bounded strict-finite JSON plus one newline."""
    return encode_simulator_report(
        report,
        max_bytes=min(MAX_REPORT_BYTES, MAX_OUTPUT_BYTES),
        label="spatial-clonal report",
    )
