"""Declarative 18-schema adapter registry and auto-derived selector/domain tables."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .adapters.empirical_early import (
    adapt_chromatin_multiomic_empirical,
    adapt_clonal_spatial_empirical,
    adapt_immune_pathology_empirical,
    adapt_organismal_exposure_empirical,
    adapt_organismal_function_empirical,
    adapt_pigmentation_empirical,
    preflight_chromatin_multiomic_empirical,
    preflight_clonal_spatial_empirical,
    preflight_immune_pathology_empirical,
    preflight_organismal_exposure_empirical,
    preflight_organismal_function_empirical,
    preflight_pigmentation_empirical,
)
from .adapters.empirical_genomic_delivery import (
    DELIVERY_SCHEMA_CONFIG,
    GENOMIC_SCHEMA_CONFIG,
    adapt_delivery_cell_coverage_empirical,
    adapt_genomic_instability_oncogenic_empirical,
    enforce_delivery_aggregate_preflight,
    enforce_genomic_aggregate_preflight,
    preflight_delivery_cell_coverage_empirical,
    preflight_genomic_instability_oncogenic_empirical,
)
from .adapters.empirical_lifecycle import (
    adapt_longevity_aging_empirical,
    adapt_plant_regeneration_generational_empirical,
    adapt_reproductive_developmental_empirical,
    enforce_longevity_aggregate_preflight,
    preflight_longevity_aging_empirical,
    preflight_plant_regeneration_generational_empirical,
    preflight_reproductive_developmental_empirical,
)
from .adapters.empirical_regen_combo import (
    COMBINATION_SCHEMA_CONFIG,
    REGENERATIVE_SCHEMA_CONFIG,
    adapt_combination_interaction_empirical,
    adapt_regenerative_repair_empirical,
    enforce_combination_aggregate_preflight,
    enforce_regenerative_aggregate_preflight,
    preflight_combination_interaction_empirical,
    preflight_regenerative_repair_empirical,
)
from .adapters.simulators import (
    adapt_calibration,
    adapt_clonal,
    adapt_epigenetic,
    adapt_pigmentation,
    adapt_spatial,
    preflight_calibration,
    preflight_clonal,
    preflight_epigenetic,
    preflight_pigmentation,
    preflight_spatial,
)
from .config import LedgerConfig
from .helpers import SourcePlan
from .vocab import (
    CALIBRATION_DOMAINS,
    CALIBRATION_SCHEMA,
    CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS,
    CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA,
    CLONAL_DOMAIN,
    CLONAL_SCHEMA,
    CLONAL_SPATIAL_EMPIRICAL_DOMAINS,
    CLONAL_SPATIAL_EMPIRICAL_SCHEMA,
    COMBINATION_INTERACTION_EMPIRICAL_DOMAINS,
    COMBINATION_INTERACTION_EMPIRICAL_LIMITATIONS,
    COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS,
    COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
    COMBINATION_SELECTOR_KINDS,
    COMBINATION_SOURCE_LEVEL_SELECTOR_KINDS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_LIMITATIONS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
    DELIVERY_SELECTOR_KINDS,
    DELIVERY_SOURCE_LEVEL_SELECTOR_KINDS,
    EPIGENETIC_DOMAIN,
    EPIGENETIC_SCHEMA,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_LIMITATIONS,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
    GENOMIC_SELECTOR_KINDS,
    GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS,
    IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS,
    IMMUNE_PATHOLOGY_EMPIRICAL_LIMITATIONS,
    IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS,
    IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
    LONGEVITY_AGING_EMPIRICAL_DOMAINS,
    LONGEVITY_AGING_EMPIRICAL_LIMITATIONS,
    LONGEVITY_AGING_EMPIRICAL_NONCLAIMS,
    LONGEVITY_AGING_EMPIRICAL_SCHEMA,
    LONGEVITY_SELECTOR_KINDS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_LIMITATIONS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
    ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS,
    ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA,
    ORGANISMAL_LIMITATIONS,
    ORGANISMAL_NONCLAIMS,
    PIGMENTATION_DOMAINS,
    PIGMENTATION_EMPIRICAL_DOMAINS,
    PIGMENTATION_EMPIRICAL_LIMITATIONS,
    PIGMENTATION_EMPIRICAL_NONCLAIMS,
    PIGMENTATION_EMPIRICAL_SCHEMA,
    PIGMENTATION_SCHEMA,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_LIMITATIONS,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_NONCLAIMS,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
    PLANT_SELECTOR_KINDS,
    REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS,
    REGENERATIVE_REPAIR_EMPIRICAL_LIMITATIONS,
    REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS,
    REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
    REGENERATIVE_SELECTOR_KINDS,
    REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_LIMITATIONS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_NONCLAIMS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
    REPRODUCTIVE_SELECTOR_KINDS,
    SPATIAL_DOMAIN,
    SPATIAL_SCHEMA,
)

_BASE_3_SELECTORS = ("region_ids", "locus_ids", "axis_ids")
_CHROMATIN_6_SELECTORS = ("region_ids", "locus_ids", "axis_ids", "cell_type_ids", "feature_ids", "perturbation_ids")
_ORGANISMAL_FUNCTION_8_SELECTORS = (
    "region_ids", "locus_ids", "axis_ids", "endpoint_ids", "outcome_ids", "unit_ids", "assay_ids", "organ_ids",
)
_PIGMENTATION_EMPIRICAL_6_SELECTORS = (
    "region_ids", "locus_ids", "axis_ids", "endpoint_ids", "unit_ids", "assay_ids",
)
_EXPOSURE_7_SELECTORS = (
    "region_ids", "locus_ids", "axis_ids", "unit_ids", "assay_ids", "analyte_ids", "matrix_ids",
)
_IMMUNE_11_SELECTORS = (
    "region_ids", "locus_ids", "axis_ids", "cell_type_ids", "endpoint_ids",
    "outcome_ids", "unit_ids", "assay_ids", "organ_ids", "antigen_ids", "matrix_ids",
)


@dataclass(frozen=True, slots=True)
class LedgerAdapter:
    """Declarative metadata and ingress/materialization hooks for one report schema."""

    schema_id: str
    scope_key: str
    label: str
    domains: tuple[str, ...]
    selector_kinds: frozenset[str]
    preflight: Callable[..., SourcePlan]
    adapt_source: Callable[..., dict[str, Any]]
    parse_mode: str = "float"
    source_level_selector_kinds: frozenset[str] = frozenset()
    nonclaims: Mapping[str, str] | Sequence[str] = ()
    limitations: tuple[str, ...] = ()
    schema_config: Mapping[str, Any] | None = None
    projected_output_cap: Callable[[LedgerConfig], int | None] = lambda _cfg: None
    enforce_aggregate_preflight: Callable[[Sequence[Mapping[str, Any]], LedgerConfig], None] | None = None
    resource_usage_key: str | None = None
    eligible_over_context: bool = False


def _genomic_output_cap(cfg: LedgerConfig) -> int:
    return cfg.max_genomic_output_bytes


def _delivery_output_cap(cfg: LedgerConfig) -> int:
    return cfg.max_delivery_output_bytes


ADAPTER_REGISTRY: dict[str, LedgerAdapter] = {
    CLONAL_SCHEMA: LedgerAdapter(
        schema_id=CLONAL_SCHEMA,
        scope_key="clonal_dynamics",
        label="clonal-dynamics simulation",
        domains=(CLONAL_DOMAIN,),
        selector_kinds=frozenset(_BASE_3_SELECTORS),
        preflight=preflight_clonal,
        adapt_source=adapt_clonal,
    ),
    SPATIAL_SCHEMA: LedgerAdapter(
        schema_id=SPATIAL_SCHEMA,
        scope_key="spatial_clonal_dynamics",
        label="spatial clonal simulation",
        domains=(SPATIAL_DOMAIN,),
        selector_kinds=frozenset(_BASE_3_SELECTORS),
        preflight=preflight_spatial,
        adapt_source=adapt_spatial,
    ),
    EPIGENETIC_SCHEMA: LedgerAdapter(
        schema_id=EPIGENETIC_SCHEMA,
        scope_key="epigenetic_dynamics",
        label="epigenetic dynamics simulation",
        domains=(EPIGENETIC_DOMAIN,),
        selector_kinds=frozenset(_BASE_3_SELECTORS),
        preflight=preflight_epigenetic,
        adapt_source=adapt_epigenetic,
    ),
    CALIBRATION_SCHEMA: LedgerAdapter(
        schema_id=CALIBRATION_SCHEMA,
        scope_key="epigenetic_calibration",
        label="epigenetic calibration",
        domains=tuple(CALIBRATION_DOMAINS.values()),
        selector_kinds=frozenset(_BASE_3_SELECTORS),
        preflight=preflight_calibration,
        adapt_source=adapt_calibration,
    ),
    PIGMENTATION_SCHEMA: LedgerAdapter(
        schema_id=PIGMENTATION_SCHEMA,
        scope_key="pigmentation_dynamics",
        label="pigmentation dynamics simulation",
        domains=tuple(PIGMENTATION_DOMAINS.values()),
        selector_kinds=frozenset(_BASE_3_SELECTORS),
        preflight=preflight_pigmentation,
        adapt_source=adapt_pigmentation,
    ),
    CLONAL_SPATIAL_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=CLONAL_SPATIAL_EMPIRICAL_SCHEMA,
        scope_key="clonal_spatial_empirical",
        label="clonal/spatial empirical",
        domains=tuple(CLONAL_SPATIAL_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(_BASE_3_SELECTORS),
        preflight=preflight_clonal_spatial_empirical,
        adapt_source=adapt_clonal_spatial_empirical,
    ),
    CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA,
        scope_key="chromatin_multiomic_empirical",
        label="chromatin/multi-omic empirical",
        domains=tuple(CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(_CHROMATIN_6_SELECTORS),
        preflight=preflight_chromatin_multiomic_empirical,
        adapt_source=adapt_chromatin_multiomic_empirical,
    ),
    ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA,
        scope_key="organismal_function_empirical",
        label="organismal-function empirical",
        domains=tuple(ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(_ORGANISMAL_FUNCTION_8_SELECTORS),
        preflight=preflight_organismal_function_empirical,
        adapt_source=adapt_organismal_function_empirical,
        nonclaims=ORGANISMAL_NONCLAIMS,
        limitations=ORGANISMAL_LIMITATIONS,
    ),
    PIGMENTATION_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=PIGMENTATION_EMPIRICAL_SCHEMA,
        scope_key="pigmentation_evidence",
        label="pigmentation empirical",
        domains=tuple(PIGMENTATION_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(_PIGMENTATION_EMPIRICAL_6_SELECTORS),
        preflight=preflight_pigmentation_empirical,
        adapt_source=adapt_pigmentation_empirical,
        nonclaims=PIGMENTATION_EMPIRICAL_NONCLAIMS,
        limitations=PIGMENTATION_EMPIRICAL_LIMITATIONS,
    ),
    ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
        scope_key="organismal_exposure_empirical",
        label="organismal-exposure",
        domains=tuple(ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(_EXPOSURE_7_SELECTORS),
        preflight=preflight_organismal_exposure_empirical,
        adapt_source=adapt_organismal_exposure_empirical,
        parse_mode="decimal",
        nonclaims=ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS,
        limitations=ORGANISMAL_EXPOSURE_EMPIRICAL_LIMITATIONS,
    ),
    IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
        scope_key="immune_pathology_empirical",
        label="immune-pathology empirical",
        domains=tuple(IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(_IMMUNE_11_SELECTORS),
        preflight=preflight_immune_pathology_empirical,
        adapt_source=adapt_immune_pathology_empirical,
        parse_mode="decimal",
        nonclaims=IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS,
        limitations=IMMUNE_PATHOLOGY_EMPIRICAL_LIMITATIONS,
    ),
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
        scope_key="reproductive_developmental_empirical",
        label="reproductive/developmental empirical",
        domains=tuple(REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(REPRODUCTIVE_SELECTOR_KINDS),
        preflight=preflight_reproductive_developmental_empirical,
        adapt_source=adapt_reproductive_developmental_empirical,
        parse_mode="decimal",
        nonclaims=REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_NONCLAIMS,
        limitations=REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_LIMITATIONS,
    ),
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
        scope_key="plant_regeneration_generational_empirical",
        label="plant regeneration/generational empirical",
        domains=tuple(PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(PLANT_SELECTOR_KINDS),
        preflight=preflight_plant_regeneration_generational_empirical,
        adapt_source=adapt_plant_regeneration_generational_empirical,
        parse_mode="decimal",
        nonclaims=PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_NONCLAIMS,
        limitations=PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_LIMITATIONS,
    ),
    LONGEVITY_AGING_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=LONGEVITY_AGING_EMPIRICAL_SCHEMA,
        scope_key="longevity_aging_empirical",
        label="longevity/aging empirical",
        domains=tuple(LONGEVITY_AGING_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(LONGEVITY_SELECTOR_KINDS),
        preflight=preflight_longevity_aging_empirical,
        adapt_source=adapt_longevity_aging_empirical,
        parse_mode="decimal",
        nonclaims=LONGEVITY_AGING_EMPIRICAL_NONCLAIMS,
        limitations=LONGEVITY_AGING_EMPIRICAL_LIMITATIONS,
        enforce_aggregate_preflight=enforce_longevity_aggregate_preflight,
        resource_usage_key="longevity_adapter_resource_usage",
    ),
    REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
        scope_key="regenerative_repair_empirical",
        label="regenerative-repair empirical",
        domains=tuple(REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(REGENERATIVE_SELECTOR_KINDS),
        source_level_selector_kinds=frozenset(REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS),
        preflight=preflight_regenerative_repair_empirical,
        adapt_source=adapt_regenerative_repair_empirical,
        parse_mode="decimal",
        nonclaims=REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS,
        limitations=REGENERATIVE_REPAIR_EMPIRICAL_LIMITATIONS,
        schema_config=REGENERATIVE_SCHEMA_CONFIG,
        enforce_aggregate_preflight=enforce_regenerative_aggregate_preflight,
        resource_usage_key="regenerative_adapter_resource_usage",
    ),
    COMBINATION_INTERACTION_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
        scope_key="combination_interaction_empirical",
        label="combination-interaction empirical",
        domains=tuple(COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(COMBINATION_SELECTOR_KINDS),
        source_level_selector_kinds=frozenset(COMBINATION_SOURCE_LEVEL_SELECTOR_KINDS),
        preflight=preflight_combination_interaction_empirical,
        adapt_source=adapt_combination_interaction_empirical,
        parse_mode="decimal",
        nonclaims=COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS,
        limitations=COMBINATION_INTERACTION_EMPIRICAL_LIMITATIONS,
        schema_config=COMBINATION_SCHEMA_CONFIG,
        enforce_aggregate_preflight=enforce_combination_aggregate_preflight,
        resource_usage_key="combination_adapter_resource_usage",
        eligible_over_context=True,
    ),
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
        scope_key="genomic_instability_oncogenic_empirical",
        label="genomic-instability/oncogenic empirical",
        domains=tuple(GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(GENOMIC_SELECTOR_KINDS),
        source_level_selector_kinds=frozenset(GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS),
        preflight=preflight_genomic_instability_oncogenic_empirical,
        adapt_source=adapt_genomic_instability_oncogenic_empirical,
        parse_mode="decimal",
        nonclaims=GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS,
        limitations=GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_LIMITATIONS,
        schema_config=GENOMIC_SCHEMA_CONFIG,
        projected_output_cap=_genomic_output_cap,
        enforce_aggregate_preflight=enforce_genomic_aggregate_preflight,
        resource_usage_key="genomic_adapter_resource_usage",
        eligible_over_context=True,
    ),
    DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA: LedgerAdapter(
        schema_id=DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
        scope_key="delivery_cell_coverage_empirical",
        label="delivery-coverage empirical",
        domains=tuple(DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values()),
        selector_kinds=frozenset(DELIVERY_SELECTOR_KINDS),
        source_level_selector_kinds=frozenset(DELIVERY_SOURCE_LEVEL_SELECTOR_KINDS),
        preflight=preflight_delivery_cell_coverage_empirical,
        adapt_source=adapt_delivery_cell_coverage_empirical,
        parse_mode="decimal",
        nonclaims=DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS,
        limitations=DELIVERY_CELL_COVERAGE_EMPIRICAL_LIMITATIONS,
        schema_config=DELIVERY_SCHEMA_CONFIG,
        projected_output_cap=_delivery_output_cap,
        enforce_aggregate_preflight=enforce_delivery_aggregate_preflight,
        resource_usage_key="delivery_adapter_resource_usage",
        eligible_over_context=True,
    ),
}

SUPPORTED_SCHEMAS: frozenset[str] = frozenset(ADAPTER_REGISTRY)

DOMAIN_TO_ADAPTER: dict[str, LedgerAdapter] = {
    domain: adapter
    for adapter in ADAPTER_REGISTRY.values()
    for domain in adapter.domains
}

NATIVE_DOMAINS: frozenset[str] = frozenset(DOMAIN_TO_ADAPTER)

OPTIONAL_REQUIREMENT_SELECTOR_KINDS: frozenset[str] = frozenset(
    selector
    for adapter in ADAPTER_REGISTRY.values()
    for selector in adapter.selector_kinds
)


def _derive_selector_admission_rules() -> tuple[dict[str, Any], ...]:
    """Derive exact allowed-domain selector admission rules directly from ADAPTER_REGISTRY."""
    by_allowed_domains: dict[frozenset[str], list[str]] = {}
    for selector in sorted(OPTIONAL_REQUIREMENT_SELECTOR_KINDS):
        allowed_domains = frozenset(
            domain
            for domain, adapter in DOMAIN_TO_ADAPTER.items()
            if selector in adapter.selector_kinds
        )
        if allowed_domains != NATIVE_DOMAINS:
            by_allowed_domains.setdefault(allowed_domains, []).append(selector)
    rules: list[dict[str, Any]] = []
    for allowed_domains, selectors in sorted(
        by_allowed_domains.items(), key=lambda pair: tuple(pair[1]),
    ):
        allowed_labels = sorted({
            DOMAIN_TO_ADAPTER[domain].label
            for domain in allowed_domains
        })
        selector_tuple = tuple(selectors)
        rules.append({
            "mode": "allowed_domains",
            "selectors": selector_tuple,
            "allowed_domains": allowed_domains,
            "allowed_labels": tuple(allowed_labels),
            "message": (
                f"{', '.join(selector_tuple)} supported only for "
                f"{', '.join(allowed_labels)} domains"
            ),
        })
    return tuple(rules)


_SELECTOR_ADMISSION_RULES: tuple[dict[str, Any], ...] = _derive_selector_admission_rules()


def validate_requirement_selectors(
    domain: str,
    selector_values: Mapping[str, list[str]],
    claim_idx: int,
    req_idx: int,
    *,
    key_prefix: str = "",
) -> None:
    """Validate non-empty selectors for *domain* with exact H10.2 diagnostics."""
    adapter = DOMAIN_TO_ADAPTER[domain]
    for key in sorted(selector_values):
        values = selector_values[key]
        if not values:
            continue
        if key not in adapter.selector_kinds:
            allowed_labels = sorted({
                other.label
                for other in ADAPTER_REGISTRY.values()
                if key in other.selector_kinds
            })
            allowed_domains_list = sorted({
                other_domain
                for other in ADAPTER_REGISTRY.values()
                if key in other.selector_kinds
                for other_domain in other.domains
            })
            field_path = f"claims[{claim_idx}].requirements[{req_idx}].{key_prefix}{key}"
            raise ValueError(
                f"{field_path} is not supported for domain {domain} ({adapter.label}); "
                f"supported only for {', '.join(allowed_labels)} "
                f"(domains: {', '.join(allowed_domains_list[:6])}"
                f"{', ...' if len(allowed_domains_list) > 6 else ''})"
            )
