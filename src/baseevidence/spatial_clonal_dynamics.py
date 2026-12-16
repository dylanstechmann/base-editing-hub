"""Deterministic normalized spatial clonal-dynamics scenario arithmetic.

Selection is an exact global replicator update followed by synchronous,
conservative directed movement. This is first-order operator splitting, not a
coupled spatial ODE. All values are hypothetical normalized global cell masses;
no absolute-count, tissue-function, oncogenic, or clinical claim is made.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

SCHEMA_ID = "baseevidence-spatial-clonal-simulation/1"
INPUT_SCHEMA_ID = "baseevidence-spatial-clonal-input/1"

CLONE_ROLES = (
    "resident",
    "preexisting_somatic",
    "intended_clean",
    "unintended_bystander",
    "unintended_off_target",
    "other_engineered",
)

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
MAX_ACTIVE_ID_REFERENCES = 250_000
MAX_ACTIVE_ID_CHARACTERS = 4_000_000
_INITIAL_SUM_TOLERANCE = 1e-12
_GRID_TOLERANCE = 1e-9
_THRESHOLD_LOG_TOLERANCE = 1e-12
_LN2 = math.log(2.0)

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


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not allowed: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def load_spatial_clonal_dynamics_input(path: str | Path) -> dict[str, Any]:
    """Load bounded UTF-8 JSON, rejecting duplicate keys and NaN/Infinity."""
    source = Path(path)
    with source.open("rb") as handle:
        raw = handle.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"spatial-clonal input exceeds {MAX_INPUT_BYTES} bytes")
    try:
        document = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except UnicodeDecodeError as error:
        raise ValueError("spatial-clonal input must be UTF-8 JSON") from error
    except RecursionError as error:
        raise ValueError("JSON nesting is too deep") from error
    if not isinstance(document, dict):
        raise ValueError("spatial-clonal input must be a JSON object")
    return document


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or any(not isinstance(key, str) for key in value):
        raise ValueError(f"{name} must be an object with string keys")
    return value


def _sequence(value: Any, name: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise ValueError(f"{name} must be a sequence")
    return value


def _keys(
    value: Mapping[str, Any],
    *,
    required: set[str],
    optional: set[str] = frozenset(),
    name: str,
) -> None:
    missing = sorted(required - value.keys())
    unknown = sorted(value.keys() - required - optional)
    if missing:
        raise ValueError(f"{name} is missing required field(s): {', '.join(missing)}")
    if unknown:
        raise ValueError(f"{name} has unknown field(s): {', '.join(unknown)}")


def _text(value: Any, name: str, *, maximum: int = 200, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ValueError(f"{name} must be a {'string' if allow_empty else 'nonempty string'}")
    if len(value) > maximum:
        raise ValueError(f"{name} exceeds {maximum} characters")
    return value


def _number(value: Any, name: str) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be a finite number (booleans are not numbers)")
    try:
        number = float(value)
    except (OverflowError, ValueError) as error:
        raise ValueError(f"{name} must be a finite number") from error
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number (booleans are not numbers)")
    return number


def _bounded_rate(value: Any, name: str, *, nonnegative: bool = False) -> float:
    number = _number(value, name)
    if abs(number) > MAX_RATE_ABS or (nonnegative and number < 0.0):
        qualifier = "nonnegative and at most" if nonnegative else "have absolute value at most"
        raise ValueError(f"{name} must be {qualifier} {MAX_RATE_ABS}")
    return number


def _fraction(value: Any, name: str) -> float:
    number = _number(value, name)
    if not 0.0 <= number <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")
    return number


def _grid_index(value: float, step: float, name: str) -> int:
    quotient = value / step
    if not math.isfinite(quotient):
        raise ValueError(f"{name} / step_years must be a finite grid index")
    nearest = round(quotient)
    if not math.isclose(quotient, nearest, rel_tol=0.0, abs_tol=_GRID_TOLERANCE):
        raise ValueError(f"{name} must align with the step_years grid")
    return int(nearest)


def _validate_time(horizon_years: Any, step_years: Any) -> tuple[float, float, int]:
    horizon = _number(horizon_years, "horizon_years")
    step = _number(step_years, "step_years")
    if not 0.0 < horizon <= MAX_HORIZON_YEARS:
        raise ValueError(f"horizon_years must be greater than 0 and at most {MAX_HORIZON_YEARS}")
    if not 0.0 < step <= horizon:
        raise ValueError("step_years must be greater than 0 and no greater than horizon_years")
    step_count = _grid_index(horizon, step, "horizon_years")
    if step_count < 1 or step_count > MAX_STEPS:
        raise ValueError(f"horizon_years / step_years must produce 1..{MAX_STEPS} steps")
    return horizon, step, step_count


def _validate_clone(value: Any, ploidy: int, name: str) -> dict[str, Any]:
    clone = _mapping(value, name)
    _keys(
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
    clone_id = _text(clone["id"], f"{name}.id")
    role = clone["role"]
    if role not in CLONE_ROLES:
        raise ValueError(f"{name}.role must be one of {', '.join(CLONE_ROLES)}")
    locus = _text(clone["locus"], f"{name}.locus")
    initial = _fraction(clone["initial_global_cell_fraction"], f"{name}.initial_global_cell_fraction")
    altered = clone["altered_alleles_per_cell"]
    if type(altered) is not int or not 0 <= altered <= ploidy:
        raise ValueError(f"{name}.altered_alleles_per_cell must be an integer from 0 to ploidy")
    growth = _bounded_rate(clone["baseline_net_growth_per_year"], f"{name}.baseline_net_growth_per_year")
    notes = _text(clone["notes"], f"{name}.notes", maximum=4000, allow_empty=True)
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
    start = _number(window["start_year"], f"{name}.start_year")
    end = _number(window["end_year"], f"{name}.end_year")
    if start < 0.0 or end > horizon or not start < end:
        raise ValueError(f"{name} requires 0 <= start_year < end_year <= horizon_years")
    start_step = _grid_index(start, step, f"{name}.start_year")
    end_step = _grid_index(end, step, f"{name}.end_year")
    if not 0 <= start_step < end_step <= step_count:
        raise ValueError(f"{name} boundaries must describe a nonempty aligned interval")
    return start, end, start_step, end_step


def _validate_exposure(
    value: Any,
    clone_ids: set[str],
    *,
    horizon: float,
    step: float,
    step_count: int,
    name: str,
) -> dict[str, Any]:
    exposure = _mapping(value, name)
    _keys(
        exposure,
        required={"id", "start_year", "end_year", "clone_net_growth_multipliers"},
        optional={"notes"},
        name=name,
    )
    exposure_id = _text(exposure["id"], f"{name}.id")
    start, end, start_step, end_step = _window_bounds(
        exposure, horizon=horizon, step=step, step_count=step_count, name=name
    )
    raw_multipliers = _mapping(exposure["clone_net_growth_multipliers"], f"{name}.clone_net_growth_multipliers")
    if set(raw_multipliers) != clone_ids:
        missing = sorted(clone_ids - raw_multipliers.keys())
        extra = sorted(raw_multipliers.keys() - clone_ids)
        raise ValueError(f"{name} multipliers must cover every region clone exactly (missing={missing}, unknown={extra})")
    multipliers: dict[str, float] = {}
    for clone_id in sorted(clone_ids):
        multipliers[clone_id] = _bounded_rate(
            raw_multipliers[clone_id],
            f"{name}.clone_net_growth_multipliers.{clone_id}",
            nonnegative=True,
        )
    notes = _text(exposure.get("notes", ""), f"{name}.notes", maximum=4000, allow_empty=True)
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
    movement = _mapping(value, name)
    _keys(
        movement,
        required={"id", "clone_id", "start_year", "end_year", "edges"},
        optional={"notes"},
        name=name,
    )
    movement_id = _text(movement["id"], f"{name}.id")
    clone_id = _text(movement["clone_id"], f"{name}.clone_id")
    if clone_id not in clone_ids:
        raise ValueError(f"{name}.clone_id is unknown: {clone_id}")
    start, end, start_step, end_step = _window_bounds(
        movement, horizon=horizon, step=step, step_count=step_count, name=name
    )
    raw_edges = _sequence(movement["edges"], f"{name}.edges")
    if len(raw_edges) > MAX_EDGES_PER_MOVEMENT_WINDOW:
        raise ValueError(f"{name} exceeds {MAX_EDGES_PER_MOVEMENT_WINDOW} edges")
    edges: list[dict[str, Any]] = []
    directed_pairs: set[tuple[str, str]] = set()
    for edge_index, raw_edge in enumerate(raw_edges):
        edge_name = f"{name}.edges[{edge_index}]"
        edge = _mapping(raw_edge, edge_name)
        _keys(edge, required={"from", "to", "rate"}, name=edge_name)
        source = _text(edge["from"], f"{edge_name}.from")
        destination = _text(edge["to"], f"{edge_name}.to")
        if source not in region_ids or destination not in region_ids:
            raise ValueError(f"{edge_name} has an unknown region endpoint")
        if source == destination:
            raise ValueError(f"{edge_name} must not be a self edge")
        pair = (source, destination)
        if pair in directed_pairs:
            raise ValueError(f"{name} has a duplicate directed edge: {source} -> {destination}")
        directed_pairs.add(pair)
        rate = _bounded_rate(edge["rate"], f"{edge_name}.rate", nonnegative=True)
        edges.append({"from": source, "to": destination, "rate": rate})
    notes = _text(movement.get("notes", ""), f"{name}.notes", maximum=4000, allow_empty=True)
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
        scenario = _mapping(raw_scenario, name)
        _keys(scenario, required={"id", "description", "regions", "movement_windows"}, name=name)
        scenario_id = _text(scenario["id"], f"{name}.id")
        if scenario_id in scenario_ids:
            raise ValueError(f"duplicate scenario id: {scenario_id}")
        scenario_ids.add(scenario_id)
        description = _text(scenario["description"], f"{name}.description", maximum=4000)
        raw_regions = _sequence(scenario["regions"], f"{name}.regions")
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
            region = _mapping(raw_region, region_name)
            _keys(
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
            region_id = _text(region["id"], f"{region_name}.id")
            if region_id in region_ids:
                raise ValueError(f"{name} has duplicate region id: {region_id}")
            region_ids.add(region_id)
            coverage = _fraction(region["surveillance_cell_fraction"], f"{region_name}.surveillance_cell_fraction")
            raw_clones = _sequence(region["clones"], f"{region_name}.clones")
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
                    raise ValueError(f"{region_name} has duplicate clone id: {clone_id}")
                identities[clone_id] = _identity(clone)
                clones.append(clone)
            if canonical_identities is None:
                canonical_identities = identities
            elif identities != canonical_identities:
                missing = sorted(canonical_identities.keys() - identities.keys())
                extra = sorted(identities.keys() - canonical_identities.keys())
                mismatched = sorted(
                    clone_id
                    for clone_id in canonical_identities.keys() & identities.keys()
                    if identities[clone_id] != canonical_identities[clone_id]
                )
                raise ValueError(
                    f"{region_name} clones must match the first region exactly in IDs/role/locus/zygosity/baseline growth "
                    f"(missing={missing}, unknown={extra}, mismatched={mismatched})"
                )
            assert canonical_identities is not None
            clone_ids = set(canonical_identities)
            raw_thresholds = _mapping(
                region["detection_threshold_cell_fraction"], f"{region_name}.detection_threshold_cell_fraction"
            )
            loci = {identity["locus"] for identity in canonical_identities.values()}
            if set(raw_thresholds) != loci:
                missing = sorted(loci - raw_thresholds.keys())
                extra = sorted(raw_thresholds.keys() - loci)
                raise ValueError(
                    f"{region_name} detection thresholds must cover every tracked locus exactly "
                    f"(missing={missing}, unknown={extra})"
                )
            thresholds = {
                locus: _fraction(raw_thresholds[locus], f"{region_name}.detection_threshold_cell_fraction.{locus}")
                for locus in sorted(loci)
            }
            clones.sort(key=lambda clone: clone["id"])
            initial_total = math.fsum(
                [initial_total, *[clone["initial_global_cell_fraction"] for clone in clones]]
            )
            raw_exposures = _sequence(region["exposure_windows"], f"{region_name}.exposure_windows")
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
                    raise ValueError(f"{region_name} has duplicate exposure id: {exposure['id']}")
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
        raw_movements = _sequence(scenario["movement_windows"], f"{name}.movement_windows")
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
                raise ValueError(f"{name} has duplicate scenario-wide movement id: {movement['id']}")
            movement_ids.add(movement["id"])
            per_clone_counts[movement["clone_id"]] += 1
            if per_clone_counts[movement["clone_id"]] > MAX_MOVEMENT_WINDOWS_PER_CLONE:
                raise ValueError(f"{name} exceeds {MAX_MOVEMENT_WINDOWS_PER_CLONE} movement windows for {movement['clone_id']}")
            total_edges += len(movement["edges"])
            if total_edges > MAX_EDGES_PER_SCENARIO:
                raise ValueError(f"{name} exceeds {MAX_EDGES_PER_SCENARIO} movement edges")
            movements.append(movement)
        for clone_id in sorted(clone_ids):
            clone_movements = [movement for movement in movements if movement["clone_id"] == clone_id]
            if not clone_movements:
                raise ValueError(f"{name}.movement_windows missing clone {clone_id}")
            _require_full_coverage(clone_movements, step_count, f"{name}.movement_windows for clone {clone_id}")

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


def _log_sum_exp(values: Sequence[float | None]) -> float | None:
    """Return a finite log sum, or None only when every input is structural zero."""
    present = [value for value in values if value is not None]
    if not present:
        return None
    maximum = max(present)
    total = math.fsum(math.exp(value - maximum) for value in present)
    result = maximum + math.log(total)
    if not math.isfinite(result):
        raise ValueError("log-sum-exp produced a non-finite value")
    return result


def _linear_from_log(log_value: float | None, *, null_for_none: bool = False) -> tuple[float | None, bool]:
    if log_value is None:
        return (None if null_for_none else 0.0), False
    linear = math.exp(log_value)
    return linear, linear == 0.0


def _metric(log_value: float | None, prefix: str, *, null_for_none: bool = False) -> dict[str, Any]:
    linear, underflow = _linear_from_log(log_value, null_for_none=null_for_none)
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


def _role_log_totals(clones: Sequence[Mapping[str, Any]], log_masses: Sequence[float | None]) -> dict[str, float | None]:
    return {
        role: _log_sum_exp([
            log_mass
            for clone, log_mass in zip(clones, log_masses, strict=True)
            if clone["role"] == role
        ])
        for role in CLONE_ROLES
    }


def _role_metrics(role_logs: Mapping[str, float | None], prefix: str = "role_global_cell_fractions") -> dict[str, Any]:
    values: dict[str, float] = {}
    logs: dict[str, float | None] = {}
    underflow: dict[str, bool] = {}
    for role in CLONE_ROLES:
        log_value = role_logs[role]
        value, flag = _linear_from_log(log_value)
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
    """Count sampled active-ID references and characters without building samples.

    A window active for N integration intervals contributes one ID reference at
    each of the N corresponding samples; the final horizon sample has none.
    """
    references = 0
    characters = 0
    for scenario in scenarios:
        windows = [
            exposure
            for region in scenario["regions"]
            for exposure in region["exposure_windows"]
        ]
        windows.extend(scenario["movement_windows"])
        for window in windows:
            sampled_references = window["end_step"] - window["start_step"]
            references += sampled_references
            characters += len(window["id"]) * sampled_references
    if references > MAX_ACTIVE_ID_REFERENCES:
        raise ValueError(
            f"sampled active-ID reference budget exceeds {MAX_ACTIVE_ID_REFERENCES} across scenarios; "
            "reduce overlapping windows or steps"
        )
    if characters > MAX_ACTIVE_ID_CHARACTERS:
        raise ValueError(
            f"sampled active-ID character budget exceeds {MAX_ACTIVE_ID_CHARACTERS} across scenarios; "
            "reduce ID lengths, overlapping windows, or steps"
        )
    return {
        "active_id_references": references,
        "active_id_characters": characters,
    }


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
        raise ValueError(f"non-finite log selection exponent for {clone['id']} at step {step_index}")
    try:
        magnitude = math.exp(log_magnitude)
    except OverflowError as error:
        raise ValueError(
            f"effective selection exponent exceeds finite float range for {clone['id']} at step {step_index}"
        ) from error
    if not math.isfinite(magnitude):
        raise ValueError(f"effective selection exponent exceeds finite float range for {clone['id']} at step {step_index}")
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
    # Decimal fallback also covers a positive float product that underflowed to
    # zero. Its logarithm keeps the destination state positive in the log domain.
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
                raise ValueError(f"non-finite effective log weight for {clone['id']} at step {step_index}")
            region_weights.append(log_weight)
            flat_weights.append(log_weight)
        log_weights.append(region_weights)
    normalizer = _log_sum_exp(flat_weights)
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
                raise ValueError(f"non-finite total outgoing movement rate for {clone_id} at step {step_index}")
            if total_rate == 0.0:
                contributions[source].append(source_log)
                continue
            retention, log_outgoing_fraction = _outgoing_log_coefficients(total_rate, step)
            retained_log = source_log + retention
            if not math.isfinite(retained_log):
                raise ValueError(f"non-finite retained movement log state for {clone_id} at step {step_index}")
            contributions[source].append(retained_log)
            log_total_rate = math.log(total_rate)
            for destination, edge_rate in edge_rates.items():
                if edge_rate == 0.0:
                    continue
                transfer_log = source_log + log_outgoing_fraction + math.log(edge_rate) - log_total_rate
                if not math.isfinite(transfer_log):
                    raise ValueError(f"non-finite transferred movement log state for {clone_id} at step {step_index}")
                contributions[destination].append(transfer_log)
        for destination in range(len(regions)):
            moved[destination][clone_index] = _log_sum_exp(contributions[destination])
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
        total_log = _log_sum_exp(list(region_log_masses))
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
        role_logs = _role_log_totals(region["clones"], region_log_masses)
        regional_role_logs.append(role_logs)
        unintended_log = _log_sum_exp([role_logs["unintended_bystander"], role_logs["unintended_off_target"]])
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
        role: _log_sum_exp([region_roles[role] for region_roles in regional_role_logs])
        for role in CLONE_ROLES
    }
    for clone_index, clone_id in enumerate(clone_ids):
        identity = scenario["clone_identities"][clone_id]
        regional_logs = [log_masses[region_index][clone_index] for region_index in range(len(regions))]
        global_log = _log_sum_exp(regional_logs)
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
        detected_log = _log_sum_exp(detected_components)
        unresolved_log = _log_sum_exp(unresolved_components)
        # Roundoff-only conservative guard: the documented components partition
        # true mass, but independently ordered log sums can differ by an ulp.
        # Clamp in log space and derive linear values/underflow flags afterward.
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

    unintended_global_log = _log_sum_exp([
        global_role_logs["unintended_bystander"],
        global_role_logs["unintended_off_target"],
    ])
    global_total_log = _log_sum_exp([
        global_clone_samples[clone_id]["log_global_cell_fraction"] for clone_id in clone_ids
    ])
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
        max_linear, max_underflow = _linear_from_log(max_log)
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


def _log2_difference(final: float, initial: float) -> float | int:
    log_ratio = final - initial
    if math.isfinite(log_ratio):
        result = log_ratio / _LN2
        if math.isfinite(result):
            return result
    scale = max(1.0, abs(final), abs(initial))
    result = ((final / scale) / _LN2 - (initial / scale) / _LN2) * scale
    if math.isfinite(result):
        return result
    with localcontext() as context:
        context.prec = 80
        exact = (Decimal.from_float(final) - Decimal.from_float(initial)) / Decimal.from_float(_LN2)
        as_float = float(exact)
        return as_float if math.isfinite(as_float) else int(exact)


def _comparison_delta(
    current_linear: float | None,
    reference_linear: float | None,
    current_log: float | None,
    reference_log: float | None,
    current_underflow: bool,
    reference_underflow: bool,
) -> dict[str, Any]:
    log2_ratio = (
        _log2_difference(current_log, reference_log)
        if current_log is not None and reference_log is not None
        else None
    )
    if current_linear is None or reference_linear is None:
        return {
            "linear_delta": None,
            "status": "undefined_zero_regional_total",
            "log2_ratio": log2_ratio,
        }
    if current_underflow or reference_underflow:
        return {
            "linear_delta": None,
            "status": "underflowed_operand",
            "log2_ratio": log2_ratio,
        }
    return {
        "linear_delta": current_linear - reference_linear,
        "status": "defined",
        "log2_ratio": log2_ratio,
    }


def _final_delta(current: Mapping[str, Any], reference: Mapping[str, Any], prefix: str) -> dict[str, Any]:
    period = "final"
    return _comparison_delta(
        current[f"{period}_{prefix}"],
        reference[f"{period}_{prefix}"],
        current[f"{period}_log_{prefix}"],
        reference[f"{period}_log_{prefix}"],
        current[f"{period}_{prefix}_float_underflow"],
        reference[f"{period}_{prefix}_float_underflow"],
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
    horizon, step, step_count = _validate_time(horizon_years, step_years)
    raw_scenarios = _sequence(scenarios, "scenarios")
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
            **active_id_usage,
            "max_active_id_references": MAX_ACTIVE_ID_REFERENCES,
            "max_active_id_characters": MAX_ACTIVE_ID_CHARACTERS,
            "max_report_bytes": MAX_REPORT_BYTES,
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
    document = _mapping(document, "spatial-clonal input")
    _keys(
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
    """Incrementally encode bounded deterministic strict JSON plus one newline."""
    encoder = json.JSONEncoder(indent=2, sort_keys=True, allow_nan=False)
    encoded = bytearray()
    for chunk in encoder.iterencode(report):
        chunk_bytes = chunk.encode("utf-8")
        if len(encoded) + len(chunk_bytes) + 1 > MAX_REPORT_BYTES:
            raise ValueError(f"spatial-clonal report exceeds {MAX_REPORT_BYTES} serialized bytes")
        encoded.extend(chunk_bytes)
    encoded.extend(b"\n")
    return bytes(encoded)
