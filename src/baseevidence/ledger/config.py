"""Explicit configuration limits and facade hook resolution for the safety ledger."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from .._strict_json import DEFAULT_READ_CHUNK_BYTES

SCHEMA_ID = "baseevidence-cross-model-safety-ledger/1"
SCHEMA_ID_V2 = "baseevidence-cross-model-safety-ledger/2"
INPUT_SCHEMA_ID = "baseevidence-cross-model-safety-ledger-input/1"
INPUT_SCHEMA_ID_V2 = "baseevidence-cross-model-safety-ledger-input/2"

DEFAULT_MAX_OUTPUT_BYTES = 32_000_000


@dataclass(frozen=True, slots=True)
class LedgerConfig:
    """Explicit immutable configuration holding all ledger bounds (no globals() lookups)."""

    max_request_bytes: int = 4_000_000
    max_report_bytes: int = 64_000_000
    max_aggregate_report_bytes: int = 128_000_000
    max_output_bytes: int = DEFAULT_MAX_OUTPUT_BYTES
    declared_max_output_bytes: int = DEFAULT_MAX_OUTPUT_BYTES
    max_json_nesting: int = 128
    max_provisional_json_nodes: int = 2_000_000
    max_provisional_json_string_bytes: int = 32_000_000
    max_reports: int = 16
    max_reports_v2: int = 32
    max_claims: int = 32
    max_requirements_per_claim: int = 64
    max_total_requirements: int = 256
    max_ids_per_kind: int = 256
    max_source_pairs: int = 120
    max_gaps_retained: int = 512
    read_chunk_bytes: int = DEFAULT_READ_CHUNK_BYTES
    max_error_text_bytes: int = 256
    max_error_sample_keys: int = 8

    # Wave 19 immune-pathology
    max_immune_candidate_scopes: int = 1_000_000
    max_immune_selector_occurrences: int = 1_000_000
    max_immune_gap_work: int = 8_000_000

    # Wave 23 reproductive/developmental
    max_reproductive_candidate_scopes: int = 1_000_000
    max_reproductive_selector_occurrences: int = 1_000_000
    max_reproductive_selector_gap_work: int = 8_000_000

    # Wave 24 plant regeneration/generational
    max_plant_candidate_scopes: int = 1_000_000
    max_plant_selector_occurrences: int = 1_000_000
    max_plant_selector_gap_work: int = 8_000_000

    # Wave 25 longevity/aging
    max_longevity_candidate_scopes: int = 1_000_000
    max_longevity_selector_occurrences: int = 1_000_000
    max_longevity_selector_gap_work: int = 8_000_000
    max_longevity_adapter_status_records: int = 1_000_000
    max_longevity_adapter_status_work: int = 8_000_000
    max_longevity_adapter_serialized_bytes: int = DEFAULT_MAX_OUTPUT_BYTES
    longevity_adapter_min_status_bytes: int = 256

    # Wave 26 regenerative repair
    max_regenerative_candidate_scopes: int = 1_000_000
    max_regenerative_selector_occurrences: int = 1_000_000
    max_regenerative_selector_gap_work: int = 8_000_000
    max_regenerative_adapter_status_records: int = 1_000_000
    max_regenerative_adapter_status_work: int = 8_000_000
    max_regenerative_adapter_serialized_bytes: int = DEFAULT_MAX_OUTPUT_BYTES
    regenerative_adapter_min_status_bytes: int = 256
    max_regenerative_source_bytes: int = 64_000_000
    max_regenerative_json_nodes: int = 2_000_000
    max_regenerative_json_nesting: int = 128
    max_regenerative_json_string_bytes: int = 32_000_000
    max_regenerative_occurrences: int = 1_000_000
    max_regenerative_comparisons: int = 4_000_000
    max_regenerative_unit_components: int = 1_000_000
    max_regenerative_sites_wounds: int = 1_000_000
    max_regenerative_cohorts_strata: int = 1_000_000
    max_regenerative_modality_batch_qc: int = 2_000_000
    max_regenerative_schedule_terminal: int = 2_000_000
    max_regenerative_support_episodes: int = 1_000_000
    max_regenerative_mirrors: int = 1_000_000
    max_regenerative_analysis_denominators: int = 2_000_000
    max_regenerative_raw_lifecycle_items: int = 512
    max_regenerative_raw_lifecycle_replication_work: int = 200_000
    max_regenerative_serialized_margin_bytes: int = 512_000

    # Wave 27 combination interaction
    max_combination_candidate_scopes: int = 1_000_000
    max_combination_selector_occurrences: int = 1_000_000
    max_combination_selector_gap_work: int = 8_000_000
    max_combination_adapter_status_records: int = 1_000_000
    max_combination_adapter_status_work: int = 8_000_000
    max_combination_adapter_serialized_bytes: int = DEFAULT_MAX_OUTPUT_BYTES
    max_combination_source_bytes: int = 64_000_000
    max_combination_json_nodes: int = 1_000_000
    max_combination_json_nesting: int = 128
    max_combination_json_string_bytes: int = 32_000_000
    max_combination_occurrences: int = 1_000_000
    max_combination_comparisons: int = 4_000_000
    max_combination_unit_components: int = 1_000_000
    max_combination_arms_strata: int = 1_000_000
    max_combination_requirements_schedules: int = 2_000_000
    max_combination_assay_qc: int = 2_000_000
    max_combination_observations_adverse: int = 2_000_000
    max_combination_mirrors: int = 1_000_000
    max_combination_raw_registry_items: int = 600_000
    max_combination_raw_structure_work: int = 8_000_000
    max_combination_serialized_margin_bytes: int = 512_000

    # Wave 28 genomic instability / oncogenic
    max_genomic_candidate_scopes: int = 1_000_000
    max_genomic_selector_occurrences: int = 1_000_000
    max_genomic_selector_gap_work: int = 8_000_000
    max_genomic_adapter_status_records: int = 1_000_000
    max_genomic_adapter_status_work: int = 8_000_000
    max_genomic_adapter_serialized_bytes: int = DEFAULT_MAX_OUTPUT_BYTES
    max_genomic_output_bytes: int = DEFAULT_MAX_OUTPUT_BYTES
    max_genomic_source_bytes: int = 64_000_000
    max_genomic_json_nodes: int = 1_000_000
    max_genomic_json_nesting: int = 128
    max_genomic_json_string_bytes: int = 32_000_000
    max_genomic_occurrences: int = 1_000_000
    max_genomic_comparisons: int = 4_000_000
    max_genomic_clone_work: int = 2_000_000
    max_genomic_lesion_work: int = 2_000_000
    max_genomic_units_assignments: int = 1_000_000
    max_genomic_arms_strata: int = 1_000_000
    max_genomic_requirements_schedules: int = 2_000_000
    max_genomic_assay_qc: int = 2_000_000
    max_genomic_observations: int = 2_000_000
    max_genomic_mirrors: int = 1_000_000
    max_genomic_raw_registry_items: int = 600_000
    max_genomic_raw_structure_work: int = 8_000_000
    max_genomic_serialized_margin_bytes: int = 512_000

    # Wave 29 delivery cell coverage
    max_delivery_candidate_scopes: int = 1_000_000
    max_delivery_selector_occurrences: int = 1_000_000
    max_delivery_selector_gap_work: int = 8_000_000
    max_delivery_adapter_status_records: int = 1_000_000
    max_delivery_adapter_status_work: int = 8_000_000
    max_delivery_adapter_serialized_bytes: int = DEFAULT_MAX_OUTPUT_BYTES
    max_delivery_output_bytes: int = DEFAULT_MAX_OUTPUT_BYTES
    max_delivery_source_bytes: int = 64_000_000
    max_delivery_json_nodes: int = 1_000_000
    max_delivery_json_nesting: int = 128
    max_delivery_json_string_bytes: int = 32_000_000
    max_delivery_occurrences: int = 1_000_000
    max_delivery_comparisons: int = 4_000_000
    max_delivery_units_assignments: int = 1_000_000
    max_delivery_arms_strata: int = 1_000_000
    max_delivery_requirements_schedules: int = 2_000_000
    max_delivery_assay_qc: int = 2_000_000
    max_delivery_observations: int = 2_000_000
    max_delivery_inventory_records: int = 1_000_000
    max_delivery_raw_registry_items: int = 600_000
    max_delivery_raw_structure_work: int = 8_000_000
    max_delivery_serialized_margin_bytes: int = 512_000

    def by_const_name(self, name: str) -> int:
        """Return the config field matching a legacy ``MAX_*`` constant name."""
        attr = name.lstrip("_").lower()
        return getattr(self, attr)

    def report_limit(self, version: int) -> int:
        return self.max_reports_v2 if version >= 2 else self.max_reports

    def source_pairs_limit(self, version: int) -> int:
        if version >= 2:
            return max(self.max_source_pairs, self.max_reports_v2 * (self.max_reports_v2 - 1) // 2)
        return self.max_source_pairs

    def active_output_cap(self, caps: Iterable[int | None]) -> int:
        """Return the tightest (``min``) output byte cap across global and active schema caps."""
        effective = self.max_output_bytes
        for cap in caps:
            if cap is not None and cap < effective:
                effective = cap
        return effective

    @classmethod
    def from_module(cls, mod: Any) -> LedgerConfig:
        """Build a live config snapshot from the compatibility facade module."""
        if mod is None:
            return cls()
        defaults = cls()
        kwargs: dict[str, Any] = {}
        for field_name in defaults.__dataclass_fields__:
            const_name = field_name.upper()
            if field_name in ("longevity_adapter_min_status_bytes", "regenerative_adapter_min_status_bytes"):
                const_name = f"_{const_name}"
            if hasattr(mod, const_name):
                kwargs[field_name] = getattr(mod, const_name)
        return cls(**kwargs)


def resolve_hook(facade: Any, name: str, default: Any) -> Any:
    """Resolve a possibly patched callable from *facade*, falling back to *default*."""
    if facade is not None and hasattr(facade, name):
        candidate = getattr(facade, name)
        if getattr(candidate, "_is_ledger_default", None) is not True:
            return candidate
    return default
