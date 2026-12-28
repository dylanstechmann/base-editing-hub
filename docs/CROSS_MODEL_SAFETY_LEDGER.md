# Cross-model safety evidence ledger

## Scope and non-claims

`compose-safety-evidence-ledger` is a **pure-standard-library, deterministic,
offline, CLI-only, read-only composer** for reports that already exist. It
pins exact report bytes, inventories native identifiers and evidence/gate
vocabularies, and places those declarations next to one another for audit.
It never runs a simulator or calibrator, never invokes public empirical
assessment entrypoints, and never invokes `_build_report` during composition.
Native empirical reports are structurally verified once per source via
single-pass `SourcePlan` ingress (`verify_emitted_report_v1`); no biological
evidence is created.

The composer does **not** couple biological states, transfer parameters, pool
numerical metrics, average conflicts, convert units, select a preferred source,
or compute a safety/readiness score. Scope labels and measured-looking
provenance remain declared and unverified. Model trajectories remain
`present_model_only` synthetic evidence and cannot satisfy empirical gates.

- **Contract `/1` (frozen legacy):** Input `baseevidence-cross-model-safety-ledger-input/1`, Output `baseevidence-cross-model-safety-ledger/1` (`MAX_REPORTS = 16`, 32 MB output limit, `indent=2`, `ensure_ascii=True`, flat 259-key requirement selector namespace).
- **Contract `/2` (compact multi-wave):** Input `baseevidence-cross-model-safety-ledger-input/2`, Output `baseevidence-cross-model-safety-ledger/2` (`MAX_REPORTS = 32` supporting all 18 schemas, compact UTF-8 JSON `ensure_ascii=False`, domain-scoped `selectors` envelope omitting empty lists, pointer/ID `context_id` references eliminating `7.9×–10.4×` registry/context duplication, `request_sha256`, `resource_usage["by_schema"]`, `conservative_upper_bound: true` on projections, `immune_candidate_scopes`, and Wave 29 `native_scope` + `preflight_allocation_estimate`). See `examples/cross_model_safety_ledger/request_v2_multiwave_demo.json`.
- **CLI contract discovery & flags:** Inspect registered scopes and live JSON contracts via `basehub schema --list-contracts` and `basehub schema --contract <scope_key>`. Both native and ledger commands support `--quiet` (suppresses stdout when `--out` is passed) and `--summary` (prints compact status JSON while writing full output to `--out`).

## Offline command and committed synthetic example

`examples/cross_model_safety_ledger/` contains the original six small, visibly
synthetic report artifacts and byte/hash-pinned `request.json`, including the
compact `clonal_spatial_empirical.json` emitted by `assess-clonal-evidence`.
A separate `chromatin_multiomic_empirical.json` and
`request_chromatin_multiomic.json` add the seven-domain chromatin/multi-omic
adapter without editing the original request or any original source artifact.
A further separate `organismal_function_empirical.json` and
`request_organismal_function.json` add the seven-domain organismal-function
adapter without editing those earlier requests or artifacts. A further separate
`pigmentation_empirical.json` and `request_pigmentation_empirical.json` add the
seven-domain pigmentation empirical adapter without editing earlier requests or
artifacts; all original pins remain untouched. A further separate
`organismal_exposure_empirical.json` and `request_organismal_exposure.json` add
the six-domain organismal-exposure adapter with exact Decimal native mirrors;
all earlier requests and artifacts remain unchanged. A further separate
`immune_pathology_empirical.json` and `request_immune_pathology.json` add the
six-domain human/animal immune-pathology adapter with exact Decimal native
mirrors and occurrence selectors; all earlier requests and artifacts remain
unchanged. A further separate `reproductive_developmental_empirical.json` and
`request_reproductive_developmental.json` add the eight-domain human/animal
reproductive/developmental adapter with typed lifecycle registries, exact
Decimal native mirrors, and whole-occurrence selectors. A further separate
`plant_regeneration_generational_empirical.json` and
`request_plant_regeneration_generational.json` add the seven-domain plant
adapter with typed lifecycle selectors. A further separate
`longevity_aging_empirical.json` and `request_longevity_aging.json` add the
five-domain longevity/aging adapter with 30 exact selector families, native
mirrors, and two-phase preflight; all earlier requests and artifacts remain
unchanged. A further separate `regenerative_repair_empirical.json` and synthetic
request `examples/regenerative_repair_empirical_ledger_demo.json` (under
`examples/`, not inside `examples/cross_model_safety_ledger/`) add the
seven-domain cutaneous regenerative-repair adapter with 73 exact selectors,
same-context mirrors, and exact full-report projection; all earlier requests and
artifacts remain byte-exact. A further separate
`combination_interaction_empirical.json` and synthetic request
`examples/combination_interaction_empirical_ledger_demo.json` (under `examples/`,
not inside `examples/cross_model_safety_ledger/`) add the five-domain
combination-interaction adapter with 61 exact selectors (7 source-level),
whole-occurrence conjunction before deduplicated union, exact source-digest
namespacing, once-per-source private native validation, and exact projection/
resource caps; all earlier requests and artifacts remain byte-exact. A further
separate `genomic_instability_oncogenic_empirical.json` and synthetic request
`examples/genomic_instability_oncogenic_empirical_ledger_demo.json` (under
`examples/`, not inside `examples/cross_model_safety_ledger/`) add the six-domain
genomic-instability/oncogenic adapter with 100 exact selectors (16 source-level),
whole-occurrence conjunction including locus/region selectors, exact source-
digest namespacing, once-per-source private native validation, source and
aggregate preflight with symbolic sizing, and exact output projection; all
earlier requests and artifacts remain byte-exact. A further separate
`delivery_cell_coverage_empirical.json` and synthetic request
`examples/delivery_cell_coverage_empirical_ledger_demo.json` (under `examples/`,
not inside `examples/cross_model_safety_ledger/`) add the six-domain
delivery-cell coverage adapter with 103 exact selectors (28 source-level),
whole-occurrence conjunction, exact source/scope/pin binding, once-per-source
structural validation via single-pass `SourcePlan` ingress (no `_build_report`
or redundant 3× validation), resource recomputation, symbolic preflight with
exact projection, and no-clobber replay; all earlier requests and artifacts
remain byte-exact. All IDs,
descriptions, and provenance say `SYNTHETIC`; none is an observational or
biological record. Tests that use **declared measured-looking** fixtures mark
them `TEST-ONLY`, synthetic, and unverified. A `measured` string in any fixture
or report is not authentication by this composer.

```sh
# Print deterministic strict-finite JSON without writing a file.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request.json

# Also write a new report. An existing path is never overwritten.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request.json \
  --out artifacts/cross-model-safety-ledger.json

# Separate seven-domain chromatin/multi-omic composition; original pins are untouched.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_chromatin_multiomic.json

# Separate seven-domain organismal-function composition; earlier pins are untouched.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_organismal_function.json

# Separate byte-pinned pigmentation empirical composition; earlier pins are untouched.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_pigmentation_empirical.json

# Separate six-domain organismal-exposure composition; exact Decimal mirrors, earlier pins untouched.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_organismal_exposure.json

# Separate six-domain immune-pathology composition; exact Decimal mirrors, earlier pins untouched.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_immune_pathology.json

# Also write the immune-pathology composition to a new append-only output.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_immune_pathology.json \
  --out artifacts/immune-pathology-safety-ledger.json

# Separate eight-domain reproductive/developmental composition; earlier pins are untouched.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_reproductive_developmental.json

# Also write the reproductive/developmental composition to a new append-only output.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_reproductive_developmental.json \
  --out artifacts/reproductive-developmental-safety-ledger.json

# Separate seven-domain plant regeneration/generational composition; earlier pins are untouched.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json

# Separate five-domain longevity/aging composition with 30 exact selector families.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_longevity_aging.json

# Also write the longevity/aging composition to a new append-only output.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_longevity_aging.json \
  --out artifacts/longevity-aging-safety-ledger.json

# Separate seven-domain cutaneous regenerative-repair composition; earlier pins are untouched.
basehub compose-safety-evidence-ledger \
  --request examples/regenerative_repair_empirical_ledger_demo.json

# Also write the regenerative-repair composition to a new append-only output.
basehub compose-safety-evidence-ledger \
  --request examples/regenerative_repair_empirical_ledger_demo.json \
  --out artifacts/regenerative-repair-safety-ledger.json

# Separate five-domain combination-interaction empirical composition; earlier pins are untouched.
basehub compose-safety-evidence-ledger \
  --request examples/combination_interaction_empirical_ledger_demo.json

# Also write the combination-interaction composition to a new append-only output.
basehub compose-safety-evidence-ledger \
  --request examples/combination_interaction_empirical_ledger_demo.json \
  --out artifacts/combination-interaction-safety-ledger.json

# Separate six-domain genomic-instability/oncogenic empirical composition; earlier pins are untouched.
basehub compose-safety-evidence-ledger \
  --request examples/genomic_instability_oncogenic_empirical_ledger_demo.json

# Also write the genomic-instability/oncogenic composition to a new append-only output.
basehub compose-safety-evidence-ledger \
  --request examples/genomic_instability_oncogenic_empirical_ledger_demo.json \
  --out artifacts/genomic-instability-safety-ledger.json

# Separate six-domain delivery-cell coverage empirical composition; earlier pins are untouched.
basehub compose-safety-evidence-ledger \
  --request examples/delivery_cell_coverage_empirical_ledger_demo.json

# Also write the delivery-cell coverage composition to a new append-only output.
basehub compose-safety-evidence-ledger \
  --request examples/delivery_cell_coverage_empirical_ledger_demo.json \
  --out artifacts/delivery-cell-coverage-safety-ledger.json

# Multi-wave /2 composition across all 18 schemas (compact JSON, selectors envelope, context_id pointers).
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_v2_multiwave_demo.json \
  --out artifacts/cross-model-safety-ledger-v2.json [--quiet | --summary]

# List or inspect machine-generated contract schemas (ledger /1, ledger /2, and all 18 Wave 11-29 schemas).
basehub schema --list-contracts
basehub schema --contract cross_model_safety_ledger_v2
```

The command prints the same JSON to stdout with or without `--out` (unless
`--quiet` with `--out` or `--summary` is passed), routing stdout through
`atomic_io.write_stdout_bytes` without locale re-encoding. It performs no
network access, credential access, browser action, simulation, or calibration.
All request and source validation finishes before `--out` is created via
`atomic_io.write_exclusive_atomic` (staged in a private `0o700` temp directory
respecting process `umask` with mode `0o666`, `fsync`ed, atomically
hard-linked via `dir_fd` with `O_CREAT | O_EXCL` fallback on non-hardlink or
non-`dir_fd` filesystems, and inode-checked cleanup only on post-link
`fsync`/revalidation failure). Existing outputs, dangling symlinks, and racing
files are never overwritten. Ingestion or validation errors use the normal CLI
exit-2 path and do not create the requested output.

**Python `Decimal` and gate-status contract:** Wave 21–29 `assess_*_input` and
`compose_safety_evidence_ledger` accept exact `Decimal` or finite numeric inputs
and return normalized `Decimal` values inside Python dicts (so `json.dumps`
raises `TypeError`; use `encode_safety_evidence_ledger(report)` or `encode_*`,
and pass `Decimal` strings rather than Python `float` values like `0.1`, which
expand via `Decimal.from_float`). In Wave 28–29 reports, distinguish
`evidence_ledger[domain].status` (the caller's input declaration echoed
verbatim) from `evidence_gates[domain].evidence_status` (the computed gate
result after verifying provenance, requirements, observations, QC, and
cross-domain rules).

## Input schema

The root object has exactly four fields:

| Field | Rule |
| --- | --- |
| `schema_id` | Exactly `baseevidence-cross-model-safety-ledger-input/1` or `baseevidence-cross-model-safety-ledger-input/2`. Unknown versions fail closed. |
| `ledger_id` | Unique caller label for this composition. |
| `reports` | Nonempty bounded array of byte-pinned source declarations (`1..16` in `/1`, `1..32` in `/2`). |
| `claims` | Nonempty bounded array of conjunctive claim requests. |

Each report declaration has exactly:

- a unique `source_id`;
- `path`, resolved relative to the resolved request file's directory;
- expected raw byte count `bytes`;
- 64-character lowercase `sha256`; and
- a declared, unverified `scope_id`.

The resolved target must remain below the request directory (`O_NOFOLLOW` +
`dir_fd` step-by-step traversal rejecting absolute paths, `\\`, empty
segments, and `..` up front with uniform containment errors). Directories,
FIFOs, devices, sockets, and other special files are not reports. The reader
uses bounded chunks and verifies both exact `opened_stat.st_size` and SHA-256.
Whitespace-only changes therefore change the pin and must be explicitly
repinned; semantic JSON equality is not byte equality. Output retains only the
byte count/digest and caller IDs, never the source's absolute path.

Each claim has exactly:

- a unique `claim_id`;
- `claim_kind`, either `research_evidence_completeness` or
  `biological_or_clinical`;
- a declared, unverified `scope_id`; and
- a nonempty bounded `requirements` array.

A requirement contains a native `domain` and may contain exact unique
`region_ids`, `locus_ids`, and `axis_ids`. Chromatin/multi-omic empirical
requirements additionally accept exact unique `feature_ids`, `cell_type_ids`,
and `perturbation_ids`; genes, proteins, and other native features are never
overloaded into `axis_ids`. Organismal-function empirical requirements
additionally accept exact unique `endpoint_ids`, `outcome_ids`, `organ_ids`,
`unit_ids`, and `assay_ids`; these newer ID kinds are rejected for older
schemas rather than silently reinterpreted. Pigmentation-empirical requirements
accept exact unique `endpoint_ids`, `unit_ids`, and `assay_ids` alongside
`region_ids`, `locus_ids`, and `axis_ids`; `outcome_ids`, `organ_ids`,
`feature_ids`, `cell_type_ids`, and `perturbation_ids` are rejected for
pigmentation-empirical domains. Organismal-exposure requirements accept exact
unique `analyte_ids`, `matrix_ids`, `unit_ids`, and `assay_ids`; `analyte_ids`
is exclusive to exposure domains, `matrix_ids` is shared across
`organismal_exposure_empirical`, `immune_pathology_empirical`,
`combination_interaction_empirical`, `genomic_instability_oncogenic_empirical`,
and `delivery_cell_coverage_empirical`, unit/assay IDs retain their older
supported schemas, D1 supports only unit/assay selection, and endpoint/outcome/
organ IDs are rejected for exposure. Exposure selectors are conjunctive within
one native occurrence, as specified in the additive Wave 21 section below.
Immune-pathology requirements accept exact unique `antigen_ids`, `matrix_ids`,
`cell_type_ids`, `endpoint_ids`, `outcome_ids`, `organ_ids`, `unit_ids`, and
`assay_ids`. Antigen selectors are exclusive to immune-pathology domains;
matrix/cell selectors retain their separate schema guards. Every nonempty immune
selector kind must match within one native occurrence before qualifying
occurrences are unioned for requested-ID coverage, as specified in the additive
Wave 22 section below. Reproductive/developmental requirements accept only
exact unique `parent_ids`, `mating_ids`, `pregnancy_ids`, `birth_cohort_ids`,
`conceptus_ids`, `offspring_ids`, `generation_ids`, `support_episode_ids`,
`endpoint_ids`, `unit_ids`, and `assay_ids`; every nonempty selector kind must
match within one native occurrence before qualifying occurrences are unioned,
as specified in the additive Wave 23 section below. Plant regeneration/
generational requirements accept exactly unique `donor_ids`, `founder_ids`,
`culture_ids`, `assignment_cluster_ids`, `lineage_ids`, `generation_ids`,
`clonal_cycle_ids`, `explant_ids`, `propagule_ids`, `cross_ids`, `seed_ids`,
`endpoint_ids`, `assay_ids`, `unit_ids`, and `qc_ids`; every nonempty selector
kind must match within one native observation-assessment occurrence before
qualifying occurrences are unioned and deduplicated for requested-ID coverage,
as specified in the additive Wave 24 section below. Longevity/aging empirical
requirements accept exactly thirty unique selector kinds: `unit_ids`, `arm_ids`,
`stratum_ids`, `site_ids`, `assignment_component_ids`, `cage_ids`, `litter_ids`,
`husbandry_ids`, `challenge_run_ids`, `risk_interval_ids`,
`source_aggregate_ids`, `terminal_disposition_unit_ids`, `requirement_ids`,
`assay_ids`, `qc_ids`, `observation_ids`, `challenge_ids`, `pathology_ids`,
`organ_ids`, `disease_ids`, `cause_pathology_ids`, `frailty_item_ids`,
`assay_batch_ids`, `necropsy_batch_ids`, `mirrors_requirement_ids`,
`mirrors_assay_ids`, `mirrors_qc_ids`, `mirrors_observation_ids`,
`mirrors_pathology_ids`, and `mirrors_interval_ids`. Every nonempty selector
kind must match within one native observation, pathology, risk-interval,
terminal-disposition, or source-aggregate occurrence before qualifying
occurrences are unioned and deduplicated for requested-ID coverage, as specified
in the additive Wave 25 section below. Regenerative-repair empirical requirements
accept exactly seventy-three unique selector kinds: eleven source-level
population/design/tissue/intervention selectors (`model_class_ids`,
`design_class_ids`, `species_ids`, `taxonomic_class_ids`, `target_tissue_ids`,
`target_region_ids`, `intervention_ids`, `formulation_ids`, `implant_state_ids`,
`implant_ids`, `implant_removal_event_ids`) plus sixty-two occurrence-level
cohort/allocation/unit/site/endpoint/assay/QC/time/lifecycle/mirror/provenance/
flag/analysis selectors. Every nonempty selector must match within one native
observation, adverse-record, or terminal-disposition occurrence before
qualifying occurrences are unioned and deduplicated; mirrors additionally bind
same arm/stratum/cohort or organism/wound-site scope and time horizon, as
specified in the additive Wave 26 section below. Combination-interaction
empirical requirements accept exactly sixty-one unique selector kinds: seven
source-level selectors (`model_class_ids`, `design_class_ids`, `species_ids`,
`taxonomic_class_ids`, `model_ids`, `population_ids`, `regimen_ids`) plus
fifty-four occurrence-level regimen/component/component-set/control/arm/stratum/
cohort/allocation/unit/requirement/role/assay/endpoint/measurement/matrix/
compartment/QC/observation/adverse/harm/risk/time/dose/exposure-interval/
cessation/persistence/rechallenge/terminal/mirror/provenance selectors. Every
nonempty selector must match within one native observation, adverse-record, or
D5 terminal/mirror occurrence before qualifying occurrences are unioned and
deduplicated; requesting both component member IDs does not select AB — the
exact `component_set_ids` selector is required, as specified in the additive
Wave 27 section below. Genomic-instability/oncogenic empirical requirements
accept 100 exact selector kinds (16 source-level, 84 occurrence-level), and
delivery-cell coverage empirical requirements accept 103 exact selector kinds
(28 source-level, 75 occurrence-level), as specified in the Wave 28 and Wave 29
sections below. Native snapshots also inventory `compartment_ids` and
`clone_ids`. In `/2`, requirements use `{"domain": ..., "scope_id"?: ..., "selectors": {...}}`
and omit empty selector lists. In both `/1` and `/2`, a requirement accepts an
optional `scope_id` field (validated to match the enclosing claim's exact
`scope_id`, or inherited from the enclosing claim when omitted). Empty or omitted
ID arrays impose no additional ID restriction. Expressions, unit conversions,
arbitrary mapping keys, and caller-defined evidence mappings are not accepted.

The accepted native domains are:

- `clonal_dynamics.model_output`;
- `spatial_clonal_dynamics.model_output`;
- `epigenetic_dynamics.model_output`;
- `epigenetic_calibration.chromatin_longitudinal`;
- `epigenetic_calibration.lineage_identity`;
- `epigenetic_calibration.oncogenic_safety`;
- `epigenetic_calibration.tissue_function`;
- `epigenetic_calibration.post_withdrawal_durability`;
- `pigmentation_dynamics.editing_spatial_coverage`;
- `pigmentation_dynamics.exposure_phenotype_measurement`;
- `pigmentation_dynamics.oncogenic_outcomes`;
- `clonal_spatial_empirical.clone_cell_counts`;
- `clonal_spatial_empirical.regional_sampling`;
- `clonal_spatial_empirical.oncogenic_outcomes`;
- `clonal_spatial_empirical.tissue_function`;
- `clonal_spatial_empirical.post_withdrawal_durability`;
- `chromatin_multiomic_empirical.chromatin_state`;
- `chromatin_multiomic_empirical.off_target_chromatin_changes`;
- `chromatin_multiomic_empirical.transcriptional_translational_effects`;
- `chromatin_multiomic_empirical.lineage_specificity`;
- `chromatin_multiomic_empirical.oncogenic_outcomes`;
- `chromatin_multiomic_empirical.tissue_function`;
- `chromatin_multiomic_empirical.post_withdrawal_durability`;
- `organismal_function_empirical.neuromuscular_function`;
- `organismal_function_empirical.cardiopulmonary_reserve`;
- `organismal_function_empirical.metabolic_homeostasis`;
- `organismal_function_empirical.immune_competence`;
- `organismal_function_empirical.neurocognitive_function`;
- `organismal_function_empirical.adverse_outcomes`;
- `organismal_function_empirical.post_withdrawal_durability`;
- `pigmentation_evidence.visible_color_phenotype`;
- `pigmentation_evidence.melanocyte_and_melanin_state`;
- `pigmentation_evidence.clonal_spatial_distribution`;
- `pigmentation_evidence.genomic_chromatin_safety`;
- `pigmentation_evidence.tissue_specific_function`;
- `pigmentation_evidence.oncogenic_outcomes`;
- `pigmentation_evidence.post_withdrawal_durability`;
- `organismal_exposure_empirical.administered_dose_accounting`;
- `organismal_exposure_empirical.whole_organism_exposure`;
- `organismal_exposure_empirical.target_site_exposure`;
- `organismal_exposure_empirical.off_target_biodistribution`;
- `organismal_exposure_empirical.persistence_and_clearance`;
- `organismal_exposure_empirical.excretion_shedding_and_environmental_release`;
- `immune_pathology_empirical.acute_systemic_and_local_reactogenicity`;
- `immune_pathology_empirical.antigen_specific_humoral_immunogenicity`;
- `immune_pathology_empirical.antigen_specific_cellular_and_graft_immunity`;
- `immune_pathology_empirical.hematologic_and_lymphoid_injury`;
- `immune_pathology_empirical.immune_mediated_organ_pathology`;
- `immune_pathology_empirical.post_cessation_resolution_and_rechallenge`;
- `reproductive_developmental_empirical.parental_fertility_and_reproductive_function`;
- `reproductive_developmental_empirical.germline_editing_and_reproductive_lineage`;
- `reproductive_developmental_empirical.mating_conception_and_in_utero_pregnancy`;
- `reproductive_developmental_empirical.ex_utero_embryo_and_fetal_support`;
- `reproductive_developmental_empirical.pregnancy_loss_and_developmental_attrition`;
- `reproductive_developmental_empirical.birth_and_litter_outcomes`;
- `reproductive_developmental_empirical.offspring_growth_and_development`;
- `reproductive_developmental_empirical.offspring_fertility_and_multigenerational_reproduction`;
- `plant_regeneration_generational_empirical.explant_callus_and_regeneration`;
- `plant_regeneration_generational_empirical.plantlet_rooting_acclimatization_and_establishment`;
- `plant_regeneration_generational_empirical.somaclonal_genomic_and_epigenomic_instability`;
- `plant_regeneration_generational_empirical.regenerated_plant_phenotype_and_function`;
- `plant_regeneration_generational_empirical.reproductive_development_and_fertility`;
- `plant_regeneration_generational_empirical.clonal_propagation_and_cycle_stability`;
- `plant_regeneration_generational_empirical.sexual_transmission_and_generational_outcomes`;
- `longevity_aging_empirical.full_survival_and_lifespan`;
- `longevity_aging_empirical.longitudinal_healthspan_and_frailty`;
- `longevity_aging_empirical.challenge_specific_resilience_and_recovery`;
- `longevity_aging_empirical.late_life_pathology_and_cause_of_death`;
- `longevity_aging_empirical.post_withdrawal_durability_with_survival_and_pathology`;
- `regenerative_repair_empirical.macroscopic_wound_closure_and_epithelial_coverage`;
- `regenerative_repair_empirical.reepithelialization_and_tissue_architecture`;
- `regenerative_repair_empirical.appendage_neogenesis_and_patterning`;
- `regenerative_repair_empirical.vascular_and_neural_integration`;
- `regenerative_repair_empirical.tissue_specific_function_and_mechanical_competence`;
- `regenerative_repair_empirical.scar_fibrosis_contracture_and_adverse_remodeling`;
- `regenerative_repair_empirical.post_withdrawal_repair_durability_and_reinjury_response`;
- `combination_interaction_empirical.component_resolved_design_allocation_and_exposure_attribution`;
- `combination_interaction_empirical.component_specific_pharmacology_and_overlap_exposure`;
- `combination_interaction_empirical.genomic_instability_clonal_expansion_and_neoplasia`;
- `combination_interaction_empirical.multi_system_adverse_outcomes_and_functional_harm`;
- `combination_interaction_empirical.post_cessation_resolution_rechallenge_and_late_onset_surveillance`;
- `genomic_instability_oncogenic_empirical.exposure_persistence_baseline_and_independent_unit_denominator`;
- `genomic_instability_oncogenic_empirical.chromosomal_structural_instability`;
- `genomic_instability_oncogenic_empirical.somatic_sequence_mutation_and_off_target_editing`;
- `genomic_instability_oncogenic_empirical.clonal_selection_and_expansion`;
- `genomic_instability_oncogenic_empirical.pathology_confirmed_neoplasia_and_tissue_incidence`;
- `genomic_instability_oncogenic_empirical.post_cessation_latency_and_late_surveillance_denominator`;
- `delivery_cell_coverage_empirical.target_population_sampling_frame_and_scope_binding`;
- `delivery_cell_coverage_empirical.direct_target_cell_reach_primary_time`;
- `delivery_cell_coverage_empirical.cell_resolved_intended_edit`;
- `delivery_cell_coverage_empirical.intended_only_target_partition`;
- `delivery_cell_coverage_empirical.spatial_regional_uniformity_mosaicism`; and
- `delivery_cell_coverage_empirical.longitudinal_coverage_redosing_durability`.

### Exact supported report versions

Only these source schemas are accepted, with a secondary exact
`model_kind`/`analysis_kind` check:

- `baseevidence-clonal-dynamics-simulation/1`;
- `baseevidence-spatial-clonal-simulation/1`;
- `baseevidence-epigenetic-dynamics-simulation/1`;
- `baseevidence-epigenetic-calibration/1`;
- `baseevidence-pigmentation-dynamics-simulation/1`;
- `baseevidence-clonal-spatial-empirical/1`;
- `baseevidence-chromatin-multiomic-empirical/1`;
- `baseevidence-organismal-function-empirical/1`;
- `baseevidence-pigmentation-evidence/1`;
- `baseevidence-organismal-exposure-empirical/1`;
- `baseevidence-immune-pathology-empirical/1`;
- `baseevidence-reproductive-developmental-empirical/1`;
- `baseevidence-plant-regeneration-generational-empirical/1`;
- `baseevidence-longevity-aging-empirical/1`;
- `baseevidence-regenerative-repair-empirical/1`;
- `baseevidence-combination-interaction-empirical/1`;
- `baseevidence-genomic-instability-oncogenic-empirical/1`; and
- `baseevidence-delivery-coverage-empirical/1`.

Unknown versions do not degrade into approximate adapters. Consumed native
IDs, scope inventories, evidence statuses, provenance kinds, gate booleans,
claim gates, and readiness fields are validated. Calibration and pigmentation
native ledgers are structurally revalidated and their native gate snapshots
must agree with the native rules for those already-emitted ledgers. Comparisons
are recursively JSON-type-exact: `1`, `1.0`, `0`, and `0.0` are never accepted
as native booleans. Calibration also cross-checks provenance/status, fit and
donor inventories, per-axis support, input-summary mirrors, evidence gates,
biological-calibration blocking reasons and interpretation,
`biologically_calibrated`, and readiness mirrors. A native exploratory fit can
pass only when the same native support and evidence gates pass; no additional
empirical criterion is invented. Validation never refits or simulates. A forged
gate boolean, contradictory status/support/readiness mirror, malformed native
claim gate, or non-native readiness value fails the whole composition rather
than becoming coverage.

The empirical adapter requires exact report/request scope-label equality while
retaining `declared_unverified` and `scope_authenticated: false`. Read-only
ledger ingestion validates the emitted report structurally and checks native
conservation/schema invariants through `verify_emitted_report_v1` (`SourcePlan`
ingress) — verifying unit/region/clone/locus/assay identities, directness,
regional and unit cell partitions, animal/function/durability cohort conservation,
row-derived summaries, sample-LOD bounds, native gates, claim gates, readiness,
and inference mirrors — **without** live `_build_report` re-execution, public
assessment entrypoints, or any simulator/calibrator. Forged statuses, counts,
bounds, gates, directness, readiness, or numeric boolean lookalikes therefore
fail closed. Native snapshots retain exact region gaps and every measured,
synthetic, inferred, insufficient, unevaluable, or not-assessed occurrence. See
[`CLONAL_SPATIAL_EMPIRICAL.md`](CLONAL_SPATIAL_EMPIRICAL.md).

The chromatin/multi-omic adapter likewise requires exact scope-label equality
and byte pins, then structurally verifies every native identity, registry,
independent-unit/arm link, directness flag, QC declaration, multi-omic pairing,
cohort summary, domain gate, nonclaim, and readiness mirror via
`verify_emitted_report_v1` / `SourcePlan` ingress (without live `_build_report`
re-execution). It inventories all seven native domains with compact summaries,
per-observation statuses, and per-domain independent-unit provenance
assessments. Synthetic, derived, and model units therefore remain visible
blockers rather than being laundered by measured-looking observations.
Exact `feature_ids`, `cell_type_ids`, and `perturbation_ids` participate in the
same missing-ID, mixed-provenance, duplicate, and contradictory-source rules as
the older native ID kinds. Native chromatin, off-target, RNA,
translation/protein, lineage, pathology, and physiology values remain separate;
cross-schema comparisons authorize no normalization, parameter transfer,
metric pooling, state coupling, averaging, or composite score. See
[`CHROMATIN_MULTIOMIC_EMPIRICAL.md`](CHROMATIN_MULTIOMIC_EMPIRICAL.md).

The organismal-function adapter likewise requires exact scope-label equality and
byte pins, then structurally verifies all seven native domains, matched
`(sex, strain_id, model_class, age_cohort_class)` strata, per-stratum final and
post-withdrawal completer denominators, full ITT/adverse documents, eight-organ/
lesion pathology, intervention/control metadata, schedules, gates, nonclaims,
and readiness mirrors via `verify_emitted_report_v1` / `SourcePlan` ingress
(without live `_build_report` re-execution). It supports exact `endpoint_ids`,
`outcome_ids`, `organ_ids`, `unit_ids`, and `assay_ids`. Adverse outcome
inventory is the canonical union of required IDs, declared definitions, and
actual row records; every inventoried outcome is reconciled against every
applicable nonexcluded ITT row and stratum, with missing, unknown, and measured
absence kept distinct. Native functional values remain native and separate; no
proxy/molecular substitution, cross-model normalization, parameter transfer,
metric pooling, state coupling, or composite score is authorized. See
[`ORGANISMAL_FUNCTION_EMPIRICAL.md`](ORGANISMAL_FUNCTION_EMPIRICAL.md).

The pigmentation-empirical adapter likewise requires exact scope-label equality
and byte pins, then structurally verifies all seven native domains via
`verify_emitted_report_v1` / `SourcePlan` ingress (without live `_build_report`
re-execution): per-observation/per-unit/per-assay statuses, D1 specimen/compartment rules,
D2 [0,1] fraction bounds, D3 clone LOD-only bounds and direct measured clone
registry provenance, D4 distinct-cell batch balance/conflicting batch
duplicates, matched treated/comparator compartment coverage per required
role/time/matched stratum (one-sided or mismatched coverage emits
`unbalanced_required_compartment_coverage`), and all off-target callable/LOD
bounds, D5 selected
subgates/named iris components, D6 human/animal ITT/surveillance/per-stratum
non-dosed negative controls/direct-pathology-only hazard confirmation/blinding
with dosed `hazard_control` versus declared `positive_reference`, and D7 exact
per-endpoint two-time post-withdrawal repetition/common completers with
primary D2/D3 value/unit bounds on every post-withdrawal observation (clear
`d7_d2_*`/`d7_d3_*` codes such as `d7_d2_fraction_out_of_range`,
`d7_d3_fraction_out_of_range`, `d7_d2_density_percent_out_of_range`, and
`d7_d2_value_negative_or_missing`) and washout completion strictly after both
primary horizon and withdrawal start. It
supports exact `endpoint_ids`, `unit_ids`, and `assay_ids` plus `region_ids`,
and inventories native `compartment_ids` and `clone_ids`. It retains final
native resource usage exactly (including the 500,000 observation-lookup
budget charged before every bucket match with `limit`/`used`/`by_domain`/
charge scope and the separate 200,000 required-combination budget/scope), root `cross_domain_consistency` as
`native_cross_domain_consistency` (identical treated arms across D1-D7,
matching D1-D5/D7 core comparators, and D6 retaining all core comparators plus
only declared D6 `positive_hazard_reference` extras), D6 hazard/control
outcomes, D7 visible outcomes/per-endpoint survivor maps/common-completer
details, exact off-target bounds, and canonical observation tissue contexts.
Coverage eligibility is explicit: proxy, unselected, QC-only, and other
non-selected requested IDs are inventoried with per-occurrence native status,
`coverage_eligible`, `coverage_status`, and ineligibility codes, but do not
satisfy measured coverage; QC-only coverage is reported as `not_assessed`/
`insufficient`, and eligibility blocks are not fabricated missing-ID gaps.
Endpoint coverage eligibility is observation-derived: an endpoint occurrence
requires an eligible endpoint role and required endpoint, selected arm, selected
unit, eligible assay/QC, and measured native status; unselected-only or
otherwise ineligible endpoint occurrences remain inventoried with
`native_empirical_status` but emit `endpoint_arm_not_gate_selected`,
`endpoint_unit_not_gate_selected`, `endpoint_assay_not_gate_eligible`, and/or
`endpoint_observation_not_measured` as applicable and cannot satisfy measured
coverage.
Region eligibility is occurrence-derived from a direct D3 spatial/clone role,
required endpoint, selected arm, measured status, eligible assay/QC, and
gate-required measurement kind; proxy/`other_measurement`, non-spatial, and
unselected/hazard-arm region occurrences remain inventoried with native status
but are ineligible (`region_role_not_gate_required`,
`region_endpoint_not_gate_required`, `region_arm_not_gate_selected`,
`region_observation_not_measured`, `region_assay_not_gate_eligible`,
`region_measurement_not_gate_required`) and cannot satisfy measured coverage,
while requested unobserved regions backfill as ineligible/`not_assessed`
(`region_not_observed`). Unit eligibility requires at least one gate-eligible
measured domain observation on a required direct role, selected arm, and
eligible assay/QC; excluded D6 or noncompleter D7 units with zero observations
remain inventoried with native status but are ineligible/`not_assessed`
(`unit_no_gate_eligible_measured_observation`).
Every native visible-color, melanin, clonal/spatial, genomic/chromatin,
tissue-function, oncogenic, and post-withdrawal value remains separate and
non-transferable; no proxy/simulator substitution, cross-scope pooling,
parameter transfer, state coupling, composite score, or safety/readiness claim
is authorized. Valid measured nonresponse/rebound/loss and informative hazard
lesions remain visible research accounting and do not establish
safety/efficacy; contradictory outcomes and missing definitions still block.
See [`PIGMENTATION_EMPIRICAL.md`](PIGMENTATION_EMPIRICAL.md).

The combination-interaction empirical adapter accepts only the exact
`baseevidence-combination-interaction-empirical/1` report with analysis kind
`offline_deterministic_combination_interaction_independent_unit_evidence_accounting`
and scope key `combination_interaction_empirical`, requires exact scope-label
equality and byte pins, and validates each source once structurally via `SourcePlan` ingress without calling `_build_report`. It supports the five ordered noncompensating domains D1–D5 and
61 exact selectors (7 source-level). Whole-occurrence conjunction precedes
deduplicated union; exact component-member and A/B/AB/control regimen contexts
remain distinct; derived dose/exposure-interval IDs are namespaced by exact
source digest; and native `not_assessed`, `not_applicable`, unknown, observed-zero,
negative, bounded, adverse-present, persistent context-only, and competing or
unexpected states remain distinct. No public assessor, simulator, calibrator,
effect estimate, interaction/synergy score, or safety/readiness claim is
produced. See the additive Wave 27 section below.

All JSON inputs must be UTF-8 with unique object keys and finite numbers.
NaN, Infinity, non-JSON values, invalid UTF-8, non-object reports, and excessive
nesting fail closed. Missing or unknown evidence is never converted to zero.

## Output inventory and byte pins

`sources[]` is sorted by `source_id`. Each entry contains:

- exact schema and native model/analysis kind;
- raw `bytes` and `sha256`;
- `scope_id`, `scope_provenance: declared_unverified`, and
  `scope_authenticated: false`;
- native scenario, clone, region, compartment, locus, axis, series, feature,
  cell-type, perturbation, endpoint, outcome, organ, independent-unit, and
  assay identifier inventories as applicable, plus exact required-region
  inventories;
- native comparison direction and semantic snapshots;
- native domain inventories with JSON Pointers, covered-ID inventories,
  native evidence snapshots, native gate snapshots, and native gate booleans;
- native resource-usage accounting and the D5 tissue-specific function subgate,
  D6 hazard-control, and D7 visible-outcome/per-endpoint snapshots where
  present;
- native claim gates/readiness where those schemas carry them; and
- native limitations.

Coverage and conflict references contain `source_id`, raw `sha256`, and a JSON
Pointer into that exact report. These refs provide an audit trail without
publishing a filesystem path or claiming that a pointer authenticates biology.

`composition` explicitly records read-only juxtaposition,
`simulations_rerun: false`, `simulation_models_rerun: false`,
`calibration_rerun: false`, `public_assessment_entrypoints_invoked: false`,
`empirical_assessments_recomputed_for_native_validation: true` (a frozen
compatibility field retained in `composer.py` for `/1` and `/2` pin parity while
live ledger ingress runs structural/conservation `verify_emitted_report_v1` /
`SourcePlan` checks without `_build_report` re-execution),
`parameters_transferred: false`, `biological_states_coupled: false`,
`numerical_metrics_pooled: false`, `scope_links_authenticated: false`, no
conflict averaging/majority vote, and no safety/readiness score.

## Pairwise compatibility is not numerical comparison

`compatibilities[]` contains every unordered source pair in deterministic
order. Each record retains both source refs, schemas, model/analysis kinds,
scope IDs, native comparison directions, and explicit incompatibility codes.
Each `compatibility_id` is the SHA-256 digest of the canonical JSON source-ID
pair, not colon concatenation, and uniqueness is checked before emission.
`numerical_pooling_authorized` and `parameter_transfer_authorized` are always
false. Same labels, normalized unit strings, time-unit strings, IDs, or matching
`scope_id` do not change this. Same-schema duplication also does not establish
identity or comparability.

Cross-schema numeric values are **different semantics, not conflicts**. The
composer does not subtract them, rank them, compare effect directions, average
them, or select the newest/largest/most favorable report. It explicitly retains
these boundaries where relevant:

- fixed-population clonal fractions versus spatial normalized global masses;
- regional versus global VAF;
- bulk allele fractions versus direct cell fractions;
- surveillance coverage versus clone thresholds, assay sensitivity, or pigment
  coverage;
- effective single-segment fitted parameters versus simulator parameters;
- raw epigenetic state-shift withdrawal, measured post-withdrawal functional
  durability, and raw pigment-pool withdrawal as three different semantics;
- pigment pool indices versus appearance or tissue function;
- UV input versus DNA damage, mutation, melanoma, or cancer; and
- skin-region evidence versus iris-stromal transfer.

Pigmentation-empirical sources add pairwise incompatibility codes:
`empirical_pigmentation_not_simulator_or_proxy_substitute`,
`visible_color_vs_melanin_non_substitution`,
`skin_hair_iris_and_human_animal_non_transfer`,
`genomic_chromatin_vs_oncogenic_outcome_non_substitution`, and
`post_withdrawal_measurement_vs_normalized_pigment_pool_persistence`.

Clonal and spatial comparisons are natively scenario-minus-first-baseline;
pigmentation is first-baseline-minus-scenario; calibration has per-series
effective fits rather than scenario deltas. Direction differences are
reported, never sign-normalized.

These pairwise records are audit boundaries, **not automatic research-evidence
completeness failures**. A multi-source research claim can be eligible when
every independently required native domain is measured-complete/gate-true
under the same declared scope and no actual scope, coverage, ID-gap, duplicate,
or conflict block exists. Numerical non-composability still forbids pooling
and still blocks biological/clinical inference.

## Coverage rules

`coverage[]` contains one record per canonically sorted claim requirement.
Requirements and claims are sorted by caller IDs and exact content, so input
array order does not affect output bytes. Every record includes:

- the exact requirement and same-scope source refs;
- native evidence statuses and native gate declarations, plus for the
  pigmentation-empirical adapter per-occurrence `native_empirical_status`,
  `coverage_eligible`, `coverage_status`, and `coverage_ineligibility_codes`
  and the coverage-level `coverage_status`;
- exact missing `region_ids`, `locus_ids`, `axis_ids`, and, for the chromatin
  adapter, `feature_ids`, `cell_type_ids`, and `perturbation_ids`, for the
  organismal adapter, `endpoint_ids`, `outcome_ids`, `organ_ids`, `unit_ids`,
  and `assay_ids`, and for the pigmentation-empirical adapter, `endpoint_ids`,
  `unit_ids`, and `assay_ids` sets plus prefixed `gap_ids`; combination-
  interaction coverage additionally retains missing native selector IDs, prefixed
  `gap_ids`, and `joint_occurrence_gap_ids`;
- deterministic `blocking_codes` and human-readable blocking reasons; and
- any associated conflict IDs.

A requirement matches only a source with the same native domain and exact
`scope_id`. A domain found only under another scope yields
`blocked_scope_mismatch`, not coverage. No matching domain yields
`blocked_missing`. Missing requested IDs remain explicit gaps even when the
rest of the native gate is complete. Pigmentation-empirical exact gaps
distinguish `endpoint_id`, `unit_id`, and `assay_id` from
`region_id`/`locus_id`/`axis_id`; D7 preserves the common-completer set and
per-endpoint survivor subsets. For pigmentation-empirical sources an
inventoried proxy, unselected, wrong-role, QC-only, or otherwise non-selected
requested ID is an eligibility failure rather than a missing-ID gap: it is
retained with its native status and eligibility metadata but does not satisfy
measured coverage (QC-only coverage reports `not_assessed`/`insufficient`).

Model domains yield `blocked_synthetic` with `present_model_only`. Native
`not_assessed` maps to missing evidence, `insufficient` remains insufficient,
`unevaluable` remains unevaluable, empirical `inferred_only` maps explicitly to
`blocked_unevaluable`, and `synthetic_only` remains synthetic.
Measured-complete research vocabulary is never normalized to “safe.”

Requested-ID coverage checks **every native occurrence**. Even when a domain
and gate are measured-complete, a region/locus/axis/feature/cell-type/perturbation/endpoint/outcome/organ/unit/assay occurrence that is
`not_assessed` or missing yields `blocked_missing`; `synthetic_declared`,
`synthetic_only`, or `present_model_only` yields `blocked_synthetic`;
`unevaluable` or empirical `inferred_only` yields `blocked_unevaluable`; and
`insufficient` yields `blocked_insufficient`. A measured-complete domain never overrides those
per-ID statuses. Mixed occurrences within one source or across duplicate
sources therefore block rather than allowing one measured occurrence to stand
in for another. Coverage retains the relevant native ID statuses and pointers.

A single source can satisfy a requirement only when its native evidence status
is exactly one of:

- `measured_complete_for_research_parameterization`; or
- `measured_complete_for_research_evidence`;

and its corresponding native gate boolean is true, all requested IDs are
covered, and every relevant ID occurrence has its accepted native measured
status. That requirement receives `satisfied_measured_complete`; it is a
statement about declared research evidence completeness only.

### Duplicate sources and conflicts

If multiple sources provide the same required domain and scope, the composer
never chooses a winner:

- differing native status/provenance signatures, gate booleans, or requested-ID
  statuses produce an `unresolved_evidence_status_conflict`;
- otherwise, even byte-identical or identically complete declarations produce
  `blocked_ambiguous` and `ambiguous_duplicate_source_coverage`.

Any non-measured requested-ID occurrence in those duplicates also supplies its
own precise missing/synthetic/unevaluable/insufficient block.

For combination-interaction empirical domains, whole-occurrence conjunction
precedes deduplicated union across native observation, adverse-record, and D5
terminal-disposition mirror occurrences; registries, occurrence contexts, arms,
units, strata, timepoints, assays, QC records, mirrors, and sources are never
stitched. Each requested selector ID class must co-occur in one native
occurrence, and requesting both component-member IDs does not select AB — the
exact `component_set_ids` selector is required. Registry backfill, QC-only
records, unselected or unexpected/competing records, persistent context-only
rechallenge context, and terminal or post-discontinuation mirrors do not promote
scheduled measured coverage; mirror and persistent context-only records remain
inventoried and carry their native ineligibility codes. Missing joint tuple
members are retained in `joint_occurrence_gap_ids` and block with
`combination_interaction_joint_occurrence_gap`; scope mismatch takes precedence
over selector/joint-occurrence gaps. Missing/null remains unknown, observed-zero
and negative states remain distinct, below-LOD/LOQ records remain bounded, and
adverse-present measured outcomes remain complete research evidence, never
safety.

`conflicts[]` retains all source refs and native declarations. No averaging,
majority vote, newest/largest/most-favorable selection, or cross-model numeric
“conflict” is performed. Claims and their requirements are conjunctive: one
blocked requirement blocks the claim.

## Claim outcomes

For `research_evidence_completeness`, `claim_supported: true` and status
`eligible_for_scoped_human_review` require every requirement to be
`satisfied_measured_complete`, with no gaps, conflicts, duplicate ambiguity,
or scope mismatch. Independently measured-complete domains from multiple
sources can satisfy this bar while their pairwise numerical incompatibilities
remain visible as non-blocking audit records. Provenance remains
`declared_unverified`; the outcome only makes the package eligible for scoped
human review. It does not authorize intervention or human use. A complete
measured-looking empirical source follows exactly this same upper bound: its
five native domains can satisfy measured research coverage only, never a
  biological/clinical claim, true spatial extent, oncogenic safety, tissue
  restoration, durable function, or clinical readiness. The seven chromatin/
  multi-omic domains have the same upper bound and additionally never establish
  chromatin fidelity, off-target safety, lineage specificity, durable function,
  rejuvenation, or intervention authorization. The seven organismal-function
  domains have the same upper bound and never establish organismal functional
  benefit, durable function, adverse-outcome safety, rejuvenation, clinical
  safety/efficacy/readiness, or intervention authorization. The seven
  pigmentation-empirical domains have the same upper bound:
  `confirmatory_biological_or_clinical_claim_allowed`, `clinical_ready`,
  `oncogenic_safety_established`, `human_efficacy_established`, and all native
  readiness flags remain false. Valid measured nonresponse/rebound/loss and
  informative hazard lesions are visible accounting, never safety/efficacy
  evidence; contradictory outcomes and missing definitions block. The five
  ordered combination-interaction domains share the same upper bound: complete
  measured-looking combination evidence is at most eligible for scoped human
  review and never establishes biological/clinical safety, efficacy, interaction,
  synergy/additivity/antagonism, DDI/PK, readiness, or treatment recommendation;
  all native claim/readiness flags and every effect estimate remain false or
  absent.

Anything else is blocked with stable statuses including
`blocked_missing`, `blocked_unevaluable`, `blocked_insufficient`,
`blocked_synthetic`, `blocked_scope_mismatch`, `blocked_contradictory`, and
`blocked_ambiguous`. Pairwise numerical incompatibility alone never substitutes
for one of these actual coverage failures.

For `biological_or_clinical`, `claim_supported` is **always false** with
`blocked_biological_or_clinical_nonclaim`, even when every native evidence gate
is measured-complete. None of the supported schemas supplies positive
empirical biological or clinical support for such a claim. In particular, a
complete measured-looking oncogenic evidence gate cannot establish oncogenic
safety.

## Exact readiness and nonclaim contract

Every output fixes:

- `confirmatory_biological_or_clinical_claim_allowed: false`;
- `clinical_ready: false`;
- `oncogenic_safety_established: false`; and
- `human_efficacy_established: false`.

When combination-interaction empirical sources participate, the composed
readiness record additionally carries all 14 native combination nonclaim codes
below; every clinical, efficacy, safety, interaction, synergy/additivity/
antagonism, DDI, PK, and authorization flag remains false and the maximum
positive research claim remains `eligible_for_scoped_human_review`.

`readiness.nonclaim_codes` and the corresponding `nonclaims` records are stable
machine-readable nonclaims, each with `claim_supported: false`. On multi-wave
compositions where multiple schemas emit the same `nonclaim_code`,
`readiness.nonclaims[*].blocking_reasons` accumulates all unique statements in
deterministic order rather than silently clobbering earlier statements:

| Code | Boundary retained |
| --- | --- |
| `vaf_not_corrected_cells_or_clone_elimination` | VAF is not corrected cells or clone elimination. |
| `clone_elimination_not_function_or_safety` | Clone decrease/elimination is not function or safety. |
| `bulk_af_not_direct_cell_fraction` | Bulk AF is not direct cell fraction. |
| `regional_vaf_not_global_vaf` | Regional/global VAF stay separate. |
| `surveillance_not_assay_sensitivity_or_pigment_coverage` | Surveillance, sensitivity, and pigment coverage differ. |
| `non_detection_not_absence_or_true_spatial_extent` | Non-detection/bounds are not absence or true extent. |
| `spatial_movement_not_metastasis` | Directed movement is not metastasis. |
| `epigenetic_markers_not_chromatin_fidelity` | Marker shifts are not chromatin fidelity. |
| `surrogate_or_clock_not_functional_rejuvenation` | Surrogates/clocks are not functional rejuvenation. |
| `raw_withdrawal_not_physiological_durability` | Raw withdrawal retention is not physiological durability. |
| `effective_fit_not_simulator_parameters` | Effective fits are not simulator parameters. |
| `synthetic_recovery_not_biological_validation` | Synthetic recovery/replay is not biological validation. |
| `measured_completeness_not_safety_or_efficacy` | Completeness is not safety or efficacy. |
| `complete_oncogenic_evidence_not_oncogenic_safety` | Complete oncogenic evidence is not oncogenic safety. |
| `animal_or_monogenic_rescue_not_human_or_ordinary_aging_efficacy` | Animal/monogenic rescue is not human or ordinary-aging efficacy. |
| `pigment_pool_not_shade_or_appearance` | Pigment indices are not shade/appearance. |
| `no_spf_or_photoprotection` | No SPF or photoprotection is computed. |
| `uv_input_not_damage_mutation_or_cancer` | UV input is not damage/mutation/cancer. |
| `pool_persistence_not_cosmetic_durability` | Pool persistence is not cosmetic durability. |
| `skin_not_iris_transfer` | Skin evidence does not transfer to iris. |
| `no_clinical_safety_efficacy_or_readiness` | No clinical safety/efficacy/readiness. |
| `sample_lod_bound_not_prevalence_absence_or_extent` | Sample LOD bookkeeping is not prevalence, probability, a confidence interval, absence, or extent. |
| `timepoints_not_independent_units_or_population_estimates` | Timepoints do not increase independent-unit n or authorize population estimates. |
| `empirical_research_completeness_not_biological_or_clinical_claim` | Complete declared empirical research evidence is still unverified and nonclinical. |
| `no_intervention_authorization` | No intervention is authorized. |
| `empirical_pigmentation_not_simulator_or_proxy_substitute` | Declared empirical pigmentation intake/direct measurements are not simulator outputs, proxies, or predictions; neither substitutes for the other (pigmentation-empirical sources). |
| `visible_color_not_melanin_content` | Calibrated multi-channel visible color and direct melanocyte/eumelanin/pheomelanin measurements are distinct and non-interchangeable (pigmentation-empirical sources). |
| `skin_hair_iris_and_human_animal_not_transferable` | Skin, hair-follicle, and iris/eye evidence and human versus animal evidence remain separate scopes and never transfer (pigmentation-empirical sources). |
| `genomic_chromatin_not_oncogenic_outcome` | Direct genomic/chromatin safety measurements are not oncogenic lesion outcomes; negative surveillance is not oncogenic safety (pigmentation-empirical sources). |
| `post_withdrawal_measurement_not_normalized_pigment_pool_persistence` | Direct repeated post-withdrawal measurements are not normalized pigment-pool persistence or simulator withdrawal behavior (pigmentation-empirical sources). |
| `independent_units_only_no_cross_scope_pooling` | Only declared independent units contribute n; timepoints, repeats, sections, images, clones, and lesions never increase n and no cross-scope pooling occurs (pigmentation-empirical sources). |
| `no_composite_or_cross_domain_offset` | No composite score, cross-domain offset, pooled effect, or cross-scope impact averaging is computed (pigmentation-empirical sources). |
| `unverified_provenance_declared_only` | Measured-looking provenance, scope IDs, pins, and directness flags are declared records, not authenticated evidence (pigmentation-empirical sources). |
| `pigmentation_completeness_not_cosmetic_efficacy_safety_clinical_readiness_or_rejuvenation` | Complete measured-looking pigmentation evidence is at most eligible for scoped human review; it is not cosmetic efficacy, safety, clinical readiness, or rejuvenation (pigmentation-empirical sources). |
| `organismal_functional_endpoint_not_proxy_or_molecular_marker` | Organismal functional endpoints are not interchangeable with proxies or molecular/resting markers (added when an organismal source is present). |
| `functional_effect_direction_threshold_declared_not_clinical` | Declared effect direction and research threshold are inputs, not clinical efficacy or readiness (organismal sources). |
| `durability_requires_horizon_not_molecular_persistence_or_early_peak` | Post-withdrawal durability requires declared functional times and the final horizon, not persistence or early peaks (organismal sources). |
| `adverse_outcome_accounting_not_safety` | Complete ITT and multi-organ pathology/cause accounting is not adverse-outcome safety (organismal sources). |
| `not_recommendation_or_authority` | The combination-interaction assessor never recommends treatment and is not a safety score, interaction model, or clinical authority. |
| `no_interaction_or_synergy_estimate` | No synergy, additivity, antagonism, DDI score, AUC, half-life, clearance, or fitted PK/interaction estimate is computed. |
| `no_named_compound_claims` | Component labels/class labels are opaque declarations; no biological claim about any named compound is made. |
| `component_attribution_floor` | Claim-specific contrasts are required: AB-vs-A can support added-component effect only; component contribution needs A/B/AB/control or a typed justified alternative; interaction departure needs factorial/crossover or explicit direct-effect/dual-control support. No effect or no-interaction declaration is emitted. |
| `negative_results_retained` | Measured adverse, nonresponse, worse, positive genotoxicity, or tumor findings are complete measured outcomes, not blockers merely for being unfavorable. |
| `negative_genotoxicity_not_safety` | Negative genotoxicity, absence of detected tumors, or zero counts never establish zero risk or offset clonal, tumor, pathology, or follow-up gaps. |
| `unknown_null_not_zero` | Missing, null, unknown, unevaluable, conflicting, 0/0, and below-LOD remain distinct from observed zero and never imply absence or safety. |
| `no_cross_context_transfer` | One report binds one species/model/population/regimen/time origin/unit; no cross-species, disease-to-healthy, animal-to-human, dose, regimen, stratum, arm, visit, assay, or source pooling is inferred. |
| `no_proxy_substitution` | Surrogates such as hormone levels, body composition, inflammatory markers, pathway markers, editing rates, in-vitro DDI, or non-native models never substitute for native domain endpoints. |
| `declared_provenance_unverified` | Every provenance and identity declaration is inventoried, not authenticated (combination-interaction sources). |
| `scoped_review_only` | Complete applicable-domain research accounting permits at most eligible_for_scoped_human_review, meaning scoped human reviewer assessment and never clinical eligibility. |
| `persistent_exposure_not_cessation` | Persistent editor/vector/depot exposure states remain distinct from administration cessation and never exempt late surveillance. |
| `persistent_controls_not_na` | Populated domains or adverse categories cannot be marked not_applicable; all five ordered combination-interaction domains are core and noncompensating. |
| `independent_unit_floor_not_power` | Visits, sites, lesions, samples, assays, cages, litters, runs, and technical repeats never inflate independent n; two independent units/components per required arm/stratum are a completeness floor, never power (combination-interaction sources). |
| `accounting_not_survival_or_frailty_model` | Conserves native records and risk sets; fits no Kaplan-Meier, hazard, frailty, recovery, or composite-score model (`longevity_aging_empirical`). |
| `acute_nadir_not_recovery` | Acute nadir, rechallenge, young reference, or positive-hazard reference cannot substitute for native final recovery (`longevity_aging_empirical`). |
| `direct_function_not_proxy` | Clocks, expression, body weight/mass, cytokines, histology, and editing never substitute for direct function, disability, ADL-IADL, or frailty components (`longevity_aging_empirical`). |
| `independent_organisms_only` | Visits, sections, assays, cages, litters, runs, sites, and technical repeats never inflate independent organism n (`longevity_aging_empirical`). |
| `negative_outcomes_retained` | Shorter survival, worse recovery, increased pathology, rebound, nonresponse, and loss remain measured outcomes (`longevity_aging_empirical`). |
| `no_cross_scope_conversion_or_pooling` | No cross-species, progeroid-to-ordinary-aging, xenograft-to-normal-lifespan, animal-to-human, age conversion, or cross-domain composite offset (`longevity_aging_empirical`). |
| `right_censoring_and_time_origin_retained` | Post-entry survival cannot become birth-to-death lifespan; death, destructive sampling, loss, exclusions, unknowns, and right censoring stay distinct (`longevity_aging_empirical`). |
| `terminal_lesions_not_incidence_or_cause` | Terminal lesions are not incidence or cause-specific mortality; unknown/autolysis/missing tissue/selective necropsy remains unknown (`longevity_aging_empirical`). |
| `withdrawal_not_single_dose_exemption` | Single administration does not exempt post-withdrawal survival, pathology, or durable-benefit mirrors (`longevity_aging_empirical`). |
| `adverse_outcomes_not_offset` | Favorable domains never offset scar, fibrosis, contracture, recurrence, adverse remodeling, or other measured harms (`regenerative_repair_empirical`). |
| `appendage_presence_not_function` | Appendage structure, hair, pigment, or markers do not establish appendage function (`regenerative_repair_empirical`). |
| `closure_not_regeneration` | Area reduction, contraction, graft take, photographs, coverage, or closure alone do not establish regeneration (`regenerative_repair_empirical`). |
| `coverage_not_function` | Epithelial coverage and histologic structure never substitute for tissue-specific physiological function or mechanics (`regenerative_repair_empirical`). |
| `ex_vivo_not_in_vivo` | Ex-vivo constructs and architecture are outside the native in-vivo scope (`regenerative_repair_empirical`). |
| `graft_persistence_not_acceptance_or_durability` | Graft persistence does not establish immune acceptance, durable function, or post-withdrawal repair (`regenerative_repair_empirical`). |
| `independent_organism_floor_not_power` | Wounds, sites, sections, fields, images, constructs, assays, and visits are nested; two organisms/components are a completeness floor (`regenerative_repair_empirical`). |
| `native_structure_not_mechanics` | Native or repaired structure alone does not establish mechanical competence (`regenerative_repair_empirical`). |
| `no_clinical_or_cosmetic_claim` | No clinical safety, efficacy, readiness, cosmetic efficacy, rejuvenation, or intervention authorization (`regenerative_repair_empirical`). |
| `no_cross_organism_transfer` | No animal-to-human, cross-species, developmental-stage, strain, comorbidity, site, or injury transfer (`regenerative_repair_empirical`). |
| `no_effect_or_benefit_inference` | No pooled effect, composite regeneration score, cross-species ranking, benefit, or safety inference (`regenerative_repair_empirical`). |
| `paired_controls_not_bonus_n` | Within-organism contralateral/paired injured controls remain paired and count the organism once (`regenerative_repair_empirical`). |
| `persistent_implant_not_removed` | A persistent implant does not vanish at withdrawal; only administration or temporary support cessation is declared (`regenerative_repair_empirical`). |
| `pigmentation_or_existing_hair_not_neogenesis` | Pigment, pre-existing follicles, displaced follicles, and markers do not establish de novo appendage neogenesis (`regenerative_repair_empirical`). |
| `reporting_guidelines_not_certified` | Design/reporting inventory does not certify ARRIVE 2.0 or WRAHPS compliance (`regenerative_repair_empirical`). |
| `unknown_null_not_zero_or_absence` | Unknown, null, unevaluable, conflicting, missing pathology, 0/0, and loss are never observed zero, absence, or safety (`regenerative_repair_empirical`). |
| `withdrawal_and_reinjury_are_distinct` | Durability requires actual administration/support cessation and post-withdrawal observations; reinjury is a separate challenge mirror (`regenerative_repair_empirical`). |
| `baseline_prevalent_not_incident` | Baseline-positive somatic mutation, mosaicism/CHIP, and lesions are prevalent and never incident (`genomic_instability_oncogenic_empirical`). |
| `bystander_not_off_target` | On-target bystander editing is distinct from off-target SNV/indel attribution (`genomic_instability_oncogenic_empirical`). |
| `damage_marker_supporting_only` | Gamma-H2AX, comet, p53, and other damage markers are supporting only and never fixed structural lesions (`genomic_instability_oncogenic_empirical`). |
| `expansion_not_neoplasia` | Clone expansion requires the same clone at least twice with comparable assay/tissue/resolution/LOD and never establishes neoplasia (`genomic_instability_oncogenic_empirical`). |
| `negative_zero_not_safety` | Negative, absent, or observed-zero results never establish zero risk, no instability, or safety (`genomic_instability_oncogenic_empirical`, `delivery_cell_coverage_empirical`). |
| `no_mutation_rate_or_burden_model` | No mutation rate, mutation burden, exposure-response, clonal-selection, or editing-efficiency model is fitted (`genomic_instability_oncogenic_empirical`). |
| `no_pairwise_interaction_claims` | One versioned index exposure with an explicit component set is inventoried; no A/B/AB or component-interaction claim (`genomic_instability_oncogenic_empirical`). |
| `no_survival_risk_or_latency_model` | No Kaplan-Meier, cumulative-incidence, hazard, risk, latency-effect, or neoplasia-prediction model is fitted (`genomic_instability_oncogenic_empirical`). |
| `pathology_review_dual_mode` | Qualified pathology review permits actual masked review or prespecified informed independent peer review (`genomic_instability_oncogenic_empirical`). |
| `persistent_not_cessation` | Persistent vector/editor activity, permanent edits, single administration, and persistent lesions never make cessation or late surveillance not applicable (`genomic_instability_oncogenic_empirical`). |
| `positive_outcomes_are_complete` | Measured positive mutation, clone, tumor, or coverage/edit results are complete measured accounting, not risk/efficacy/safety conclusions (`genomic_instability_oncogenic_empirical`, `delivery_cell_coverage_empirical`). |
| `size_convention_no_double_count` | Sequence changes <=50 bp are D3 and >50 bp or breakpoint-resolved structural events are D2; one event identity is never double-counted (`genomic_instability_oncogenic_empirical`). |
| `vaf_not_ccf` | VAF is distinct from CCF and clone identity; CCF requires purity, allele-specific CN/ploidy, and multiplicity (`genomic_instability_oncogenic_empirical`). |
| `bulk_proxy_not_direct` | Bulk NGS read fractions, bulk reporter, tissue concentration, nominal dose, and bulk VAF never substitute for cell-resolved reach or intended-edit evidence (`delivery_cell_coverage_empirical`). |
| `mean_not_region_rescue` | A spatial mean never rescues a missing or poor declared region (`delivery_cell_coverage_empirical`). |
| `no_model_or_threshold` | No delivery, editing-efficiency, mosaicism, durability, or exposure-response model is fitted and no universal threshold is imposed (`delivery_cell_coverage_empirical`). |
| `no_wetlab_or_translation_claim` | Does not perform or certify wet-lab validation, efficacy, safety, anti-aging, commercialization, clinical readiness, or human translation (`delivery_cell_coverage_empirical`). |
| `persistence_not_coverage` | Editor/vector persistence is not cell coverage and allele persistence is not coverage durability (`delivery_cell_coverage_empirical`). |

*(Note: conditional Wave 21–24 codes `scoped_review_only`, `declared_provenance_unverified`, `independent_units_only`, `positive_findings_not_safety_or_harm`, `no_pk_or_composite_inference`, `bounds_are_not_zero_or_absence`, `no_cross_scope_pooling`, `immune_competence_not_immune_pathology`, `exposure_not_host_immune_response`, `immune_biomarker_not_clinical_immune_outcome`, `positive_or_negative_immune_findings_not_safety_or_harm`, `bounds_not_zero_seronegativity_or_absence`, `late_resolution_accounting_not_functional_durability`, `no_cross_scope_pooling_or_composite_score`, `parent_exposure_not_transmission`, `edited_embryo_not_safe_heritability`, `genotype_or_pgt_not_developmental_safety`, `biomarkers_not_function`, `ex_utero_in_utero_noninterchangeable`, `support_survival_not_birth_or_development`, `litter_offspring_pseudoreplication`, `unknown_loss_not_absence`, `genotype_persistence_not_multigenerational_safety`, `animal_not_human_safety`, `no_cross_scope_pooling_or_developmental_conversion`, `direct_path_not_callus`, `roots_not_establishment`, `off_types_retained`, `wgs_nondetection_not_stability`, `whole_plant_not_proxy`, `vegetative_cycle_not_generation`, `t1_not_multigenerational`, `independence_floor_not_power`, `technical_replicates_not_n`, and `no_pooling_or_conversion` are documented in the Wave 21–24 sections below and are all emitted dynamically when their schemas participate.)*

## Resource bounds

Current caps are deliberately finite and checked before output creation:

- request: 4,000,000 bytes;
- each source: 64,000,000 bytes;
- aggregate declared source bytes: 128,000,000 bytes;
- reports: **16** in `/1` (`baseevidence-cross-model-safety-ledger/1`), **32** in `/2` (`baseevidence-cross-model-safety-ledger/2`); claims: 32; requirements per claim: 64; total requirements: 256;
- each requested ID array: 256 unique IDs; JSON nesting: 128;
- pairwise compatibility records: at most 120 in `/1` (496 in `/2`); and
- serialized output: tightest active cap (`min(...)` across `MAX_OUTPUT_BYTES = 32,000,000` and all active schema output caps such as `MAX_GENOMIC_OUTPUT_BYTES` and `MAX_DELIVERY_OUTPUT_BYTES`) including the trailing newline, with the live enforced `limit` reported in `resource_usage`. In `/2`, normalized projections appear once at top level under `projected_coverage_bytes` and `projected_serialized_output_bytes` with `conservative_upper_bound: true`, per-schema counters are nested under `resource_usage["by_schema"]`, `request_sha256` is emitted at top level, and immune candidate scopes are prefixed as `immune_candidate_scopes`.

`resource_usage` records used/limit values for these collections and marks the
serialized cap as checked at encoding. Native snapshots are bounded by the
source pins and the final output cap. For pigmentation-empirical sources the
native `resource_usage` is retained exactly, including the 500,000
observation-lookup `limit`/`used`/`by_domain` and charge scope charged before
every bucket match (`used == match_calls == sum(by_domain)`) beside the
separate 200,000 required-combination budget and scope. No source is silently
skipped to fit a budget; any excess is an ingestion error.

For combination-interaction empirical sources, the adapter adds pre-materialization
selector/work ceilings `combination_candidate_scopes=1,000,000`,
`combination_selector_occurrences=1,000,000`,
`combination_selector_gap_work=8,000,000`,
`combination_adapter_status_records=1,000,000`,
`combination_adapter_status_work=8,000,000`, and
`combination_adapter_serialized_lower_bound_bytes=32,000,000`. Source preflight
before occurrence/status materialization enforces `source_bytes=64,000,000`,
`json_nodes=1,000,000`, `json_nesting=128` (maximum, not summed),
`json_string_bytes=32,000,000`, raw registry items 600,000, raw structural work
8,000,000, `occurrences=1,000,000`, `comparisons=4,000,000`,
`unit_components=1,000,000`, `arms_strata=1,000,000`,
`requirements_schedules=2,000,000`, `assay_qc=2,000,000`,
`observations_adverse=2,000,000`, `mirrors=1,000,000`, a `512,000`-byte
scaffolding margin, and a strict non-underestimating symbolic serialized lower
bound. Aggregate preflight sums per-source status records/work, serialized lower
bounds, and each category against the same full ceilings (distinct complete
aggregate caps rather than a per-source division); nesting remains a maximum.
Exact-sum aggregate acceptance and minus-one rejection occur before final domain
materialization. Oversized inputs fail closed before output creation.

## Biological limitations retained

The regen-workbench
[epigenetic/chromatin safety-denominator report](https://github.com/dylanstechmann/regen-workbench/blob/main/studies/epigenetic-chromatin-safety-denominators-2026-12-02/REPORT.md)
still controls the evidentiary bar: independent chromatin/heterochromatin and
lineage-fidelity evidence, complete animal-cohort necropsy and
teratoma/dysplasia/tumor accounting, and post-withdrawal physiological
function/durability remain separate. Virtual-cell or simulator output cannot
satisfy those empirical pillars. Clock or surrogate shifts are not functional
rejuvenation. The empirical intake adds direct regional clone counts and
row-derived cohort evidence without weakening that bar: zero direct samples,
null partitions, unresolved cells, overlapping/unclassified dispositions,
missing treated final pathology, and null or single late durability measurements
remain blocking states. Properly declared attrition/exclusion remains accounted
rather than converted to a measured outcome. Sample-only LOD formulas are never
prevalence, absence, or spatial extent.

The mutation-repair boundary also remains: DNA sequence, allele state, clone
fitness, spatial extent, cell phenotype, tissue function, and oncogenic outcomes
are not one scalar. Monogenic animal rescue is not evidence for editing the
heterogeneous lesions of ordinary human aging, and clone removal is not
automatically restorative.

For pigmentation and iris work, total inventory or recovery does not identify
synthesis recovery, free-compound washout, old-pigment turnover, shade, or
visible appearance. Skin-region evidence does not calibrate anterior iris
stroma. See [the iris application guide](../applications/iris-color-change.md)
and [the pigmentation model boundary](PIGMENTATION_DYNAMICS.md).

The pigmentation-empirical intake preserves tissue- and species-scoped D1-D7
direct evidence without weakening that bar: D1 specimen/compartment rules, D2
fraction bounds, D3 LOD-only clone bounds and direct measured clone registry
provenance, D4 distinct-cell batch balance/conflicting required-cell batches,
matched treated/comparator compartment coverage per required role/time/matched
stratum and all off-target bounds, D5 selected subgates/named iris components,
D6 human/animal ITT/surveillance/per-stratum negative controls/direct-pathology-
only hazard confirmation with dosed `hazard_control` versus declared
`positive_reference`, and blinding, and D7 per-endpoint two-time
post-withdrawal repetition with common completers, primary D2/D3 value/unit
bounds on every post-withdrawal observation, and washout completion strictly
after both primary horizon and withdrawal start. Cross-domain
consistency requires identical treated arms across D1-D7, matching D1-D5/D7
core comparators, and D6 retaining every core comparator plus only declared D6
hazard extras. Valid measured nonresponse/rebound/loss and informative hazard
lesions stay visible as research accounting and do not block completeness or
imply safety/efficacy; contradictory outcomes and missing definitions still
block. Skin/hair/iris and human/animal evidence remain non-transferable, and
visible color is not melanin content. See
[`PIGMENTATION_EMPIRICAL.md`](PIGMENTATION_EMPIRICAL.md),
[`../applications/iris-color-change.md`](../applications/iris-color-change.md),
and [`PIGMENTATION_DYNAMICS.md`](PIGMENTATION_DYNAMICS.md).

## Focused verification

```sh
# Waves 11-15 simulators & calibration
PYTHONPATH=src python3 -B -m unittest tests.test_clonal_dynamics tests.test_spatial_clonal_dynamics tests.test_epigenetic_dynamics tests.test_epigenetic_calibration tests.test_pigmentation_dynamics -v

# Waves 17-29 empirical assessors
PYTHONPATH=src python3 -B -m unittest tests.test_clonal_spatial_empirical tests.test_chromatin_multiomic_empirical tests.test_organismal_function_empirical tests.test_pigmentation_empirical tests.test_organismal_exposure_empirical tests.test_immune_pathology_empirical tests.test_reproductive_developmental_empirical tests.test_plant_regeneration_generational_empirical tests.test_longevity_aging_empirical tests.test_regenerative_repair_empirical tests.test_combination_interaction_empirical tests.test_genomic_instability_oncogenic_empirical tests.test_delivery_cell_coverage_empirical -v

# Cross-model safety ledger suites (Waves 16-29), remediation regressions & CLI/schema/dataset suites
PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger tests.test_ledger_v2 tests.test_remediation_regressions tests.test_wave26_regenerative_repair_ledger tests.test_wave27_combination_interaction_ledger tests.test_wave28_genomic_instability_oncogenic_ledger tests.test_wave29_delivery_cell_coverage_ledger tests.test_cli_wiring tests.test_schema tests.test_datasets tests.test_dataset_url -v

ruff check src tests scripts
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -B scripts/verify_hub.py
```

Tests cover every adapter, raw pin/whitespace failures, schema and native-gate
validation, path containment and deterministic symlink-swap rejection,
bounded/deep JSON, no simulator/calibrator calls, order-independent replay,
no-clobber behavior, real CLI success/failure, duplicate conflicts, scope/ID
gaps, measured-looking unverified upper bounds, all-model biological nonclaims,
and the prohibition on parameter transfer or pooled metrics. Audit regressions
also start from genuinely measured-complete pigmentation reports for every
per-ID status and mixed duplicate occurrences; adversarially contradict
calibration provenance, fit/support/readiness mirrors and blocking reasons;
try numeric lookalikes for native booleans; collide colon-containing source-ID
pairs; and prove that independently complete multi-source oncogenic research
coverage is review-eligible while biological/clinical claims remain blocked.
Wave 17 adds the pinned synthetic empirical artifact, all five empirical
domains, exact 109/113 sample-LOD regressions, direct/derived/inferred and
synthetic contrasts, cohort/durability adversaries, native count/bound/gate/
readiness forgeries, exact empirical region gaps, no-assessor/no-simulator
mocks, identical-complete duplicate ambiguity, and contradictory-source
fail-closed behavior. Complete measured-looking empirical research coverage
reaches scoped human review only; clinical and intervention flags stay false.
The chromatin/multi-omic tranche adds all seven domains, exact feature/cell-type/
perturbation coverage and gaps, private native report revalidation, forged
status/gate/directness/readiness mirrors, mixed provenance and independent-unit
provenance propagation, exact ITT allocation and valid exclusions, strict QC-
assay mappings, per-arm-pair batch checks, temporal/horizon/washout schedules,
graph-wide materialization budgets, nested identifier fuzz, identical and
contradictory sources, cross-schema non-composition, RNA-only/unlinked layers,
and valid paired-cohort deterministic replay. The Wave 17 mixed-provenance regional-sampling
regression is also covered without changing either legacy pinned replay hash.
The Wave 19 organismal-function tranche adds all seven native domains, exact
endpoint/outcome/organ/unit/assay coverage and gaps, private report revalidation,
duplicate/contradictory sources, matched four-field cohort strata and per-stratum
final/post-withdrawal completer denominators, eight-organ/lesion pathology, full
ITT conservation/mortality reconciliation, intervention/control consistency,
optional-outcome five-of-six omission and recursive reorder/no-clobber replay.
The independent audit history records ten initial findings, three closure
findings, and two final findings, all remediated, ending in clean closure.

The Wave 20 pigmentation-empirical tranche adds the separate byte-pinned
`pigmentation_empirical.json` and `request_pigmentation_empirical.json`
artifacts, all seven native domains, private report revalidation with no public
assessor/simulator/calibrator invocation, exact `endpoint_ids`/`unit_ids`/
`assay_ids` gaps, native compartment/clone/region inventories, D5
selected/not-applicable subgates, D6 direct-pathology-only hazard and
per-stratum negative-control snapshots, D7 visible-outcome/per-endpoint/
common-completer snapshots, exact native resource-usage retention (including
the 500,000 observation-lookup budget charged before every bucket match and
separate 200,000 required-combination budget), conditional nonclaims, and
duplicate/contradictory/cross-schema replay coverage. The closure/remediation
waves add distinct-cell D4 batch balance with conflicting-duplicate blocking,
dosed `hazard_control` versus declared `positive_reference`, clone direct
measured provenance, cross-domain cohort consistency, coverage-eligibility
metadata, exact Decimal mixed arithmetic, interpreter-independent 4000-digit
integer parsing, and forged-counter/flag rejection for the expanded resource
accounting. The final release-candidate findings add independent D7 D1/D2 role
mirroring (so a D7-only requirement is `blocked_insufficient`, never
`satisfied_measured_complete`, when D7 is incomplete), plus exact end-to-end
Decimal washout comparisons with exact integer preservation and the
`washout_time_not_exactly_representable` fail-closed code for unrepresentable
nonintegral completions. The delayed 45-test audit triage identified four
open/current coverage findings (clone already closed), all independently
closure-verified with no regression: matched D4 compartment coverage, D7
D2/D3 bounds, ledger region eligibility, and ledger unit eligibility. The
follow-up endpoint-coverage audit confirmed the region item already closed,
reproduced the endpoint coverage issue, and independently focused-closure
verified endpoint coverage closed with no regression (selected arm/unit,
eligible assay/QC, and measured observation now required). Focused
verification in the current workspace reports **51 native pigmentation tests**
and **74 ledger tests** passing, full repository discovery passing **881
tests**, and `python3 -B scripts/verify_hub.py` passing **881 tests** while
verifying **20 receipts**, **13 modalities**, **2 vectors**, and
`web_bundle_status: ok`. Focused Ruff and
`py_compile` are clean,
`git diff --check` is clean, deterministic native/ledger stdout-file replay and
no-clobber preservation pass, and all **11 prior artifact pins** plus all
**3 prior composed hashes** remain preserved. The explicit-file Wave20 secrets
scan is clean for all **8 code/test/example paths**; the full-worktree scanner
retains **24 unrelated pre-existing baseline hits** and is not claimed clean
globally. Current artifact pins are: native report 131,033 bytes SHA-256
`fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881`;
request 2,265 bytes SHA-256
`a7bcbcbaba5d86e4a885a9baa37e9110ed46f9866f28775908d37708e59a6aaf`;
composed ledger report 212,608 bytes SHA-256
`e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07`.
Original request.json and chromatin/organismal artifacts retain their prior
pinned replay bytes/hashes (`ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac`,
`69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162`,
`418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c`).
Independent focused Wave 20 closure passed (**all findings closed, including
endpoint coverage, with no material regression**; historical tag
`checkpoint/wave20-pigmentation-empirical-endpoint-coverage-remediation-2026-12-18`).

## Wave 21 organismal-exposure adapter (additive, 2026-12-18)

The additive native contract and application boundaries are in
[`ORGANISMAL_EXPOSURE_EMPIRICAL.md`](ORGANISMAL_EXPOSURE_EMPIRICAL.md). The
adapter accepts only `baseevidence-organismal-exposure-empirical/1` with exact
analysis kind
`offline_deterministic_organismal_exposure_independent_unit_evidence_accounting`.
It inventories six domains:
`organismal_exposure_empirical.administered_dose_accounting`,
`whole_organism_exposure`, `target_site_exposure`,
`off_target_biodistribution`, `persistence_and_clearance`, and
`excretion_shedding_and_environmental_release`, each under the full
`organismal_exposure_empirical.` prefix listed above. The separate artifacts
are `organismal_exposure_empirical.json` and
`request_organismal_exposure.json`; the compose command appears above.

The committed native input and artifact are visibly **SYNTHETIC animal**, with
empty registries/observations, every native gate `not_assessed`, research
completeness failing, and no biological evidence. TEST-ONLY measured-looking
fixtures are invented gate tests. No real measured dataset or biological result
is added.

### Exact pins and private native revalidation

The request must pin exact source bytes, byte count, lowercase SHA-256, and an
exact matching declared scope. During bounded ingress, the ledger adapter runs a
single-pass `SourcePlan` structural validation (`verify_emitted_report_v1` /
`ADAPTER_REGISTRY`) once per source without calling the native `_build_report`
rebuild, the public organismal-exposure assessor, or any simulator/calibrator.
Execution flags record
`public_assessment_entrypoints_invoked: false`,
`simulation_models_rerun: false`, `calibration_rerun: false`, and the frozen
compatibility flag `empirical_assessments_recomputed_for_native_validation: true`
(`composer.py`; no live `_build_report` re-execution occurs during read-only
`SourcePlan` / `verify_emitted_report_v1` ingress).

Only exposure-schema source JSON is reparsed with the native exact Decimal/
bounded-integer parser. Only a composition containing an exposure source uses
the exposure-aware exact-decimal encoder; legacy source parsing and legacy
float lexemes/output encoding are unchanged when exposure is absent. This
preserves deterministic legacy replay rather than reformatting old reports.

### Native snapshots and exact occurrence selectors

The adapter retains the exact native scope, intervention/formulation, route,
target, native time unit, source-PK inventory, requirements, assays, QC,
administration/observation assessments, native status reasons and blockers,
positive/bound-only observations, cohort/common-completer maps, D5/D6
summaries, nonclaims, readiness/inference boundaries, and native
`resource_usage`. Source PK summaries are inventory only and never replace
serial observations. Native units, null-valued below-LOD/LOQ bounds,
`callable_amount <= sampled_amount`, exact dose products/totals, withdrawal and
horizon arithmetic are preserved without binary-float rounding.

Exposure requirements support exact unique `analyte_ids`, `matrix_ids`,
`unit_ids`, and `assay_ids`:

- `analyte_ids` is organismal-exposure-only, while `matrix_ids` is shared across `organismal_exposure`, `immune_pathology`, `combination_interaction`, `genomic_instability_oncogenic`, and `delivery_cell_coverage` (on exposure requirements, `analyte_ids` and `matrix_ids` are accepted only for organismal-exposure domains);
- unit/assay selectors retain their older organismal-function and pigmentation
  support rather than becoming exposure-only fields;
- D1 inventories/selects only unit/assay occurrences and has no analyte/matrix
  requirement inventory;
- D2–D6 occurrence inventories include analyte/matrix/unit/assay; and
- endpoint/outcome/organ IDs are not valid exposure selectors.

Supplied exposure selectors filter native occurrences by source ID and native
JSON Pointer. Each qualifying occurrence must satisfy the conjunction of every
nonempty selector kind by containing at least one requested ID from each kind;
a request does not pass by finding an analyte in one record, its matrix in
another, and unit/assay IDs in independent registries. Coverage then unions the
eligible qualifying occurrences and requires every requested ID to appear in
that union. Multiple qualifying occurrences can collectively cover multiple
requested analytes, matrices, units, or assays, so one occurrence need not
contain every requested ID. If the filtered union is empty or inadequate,
`exposure_joint_occurrence_gap` identifies requested IDs absent from it in
`joint_occurrence_gap_ids`, with status `blocked_missing` and coverage status
`missing`. Independent IDs and nonqualifying occurrence tuples cannot fill that
union. Exact missing-ID gaps, QC-only/unobserved assays, unselected occurrences,
synthetic/inferred/insufficient occurrences, native blocking reasons, and native
status reasons remain separately visible.

A genuine D6 `not_applicable_with_declared_rationale` has no selected
requirements/observations and is not measured-release evidence; composed
coverage remains `blocked_insufficient`. An all-inapplicable declaration that
retains requirements or observations instead carries native
`applicability_occurrence_mismatch` and cannot become not-applicable. Numeric
recovery is required for every applicable D6 observation regardless of the
`recovery_required` flag, and complete/incomplete mass balance stays visible.
Positive exposure, persistence, shedding, or environmental release is neither
safety nor harm.

### Completeness, compatibility, and nonclaims

Native research completeness is at most `eligible_for_scoped_human_review`;
otherwise the maximum native claim is `none`. Target delivery/cell coverage,
editing/cosmetic efficacy, functional rejuvenation/durable function, clinical
safety/efficacy/readiness, intervention authorization, agronomic field
efficacy, ecological safety, and environmental-release authorization remain
false. Biological/clinical composed claims remain
`blocked_biological_or_clinical_nonclaim` even for complete measured-looking
records. There is no PK/AUC/half-life/clearance/risk estimate, composite score,
cross-scope pooling, parameter transfer, biological-state coupling, conflict
averaging, or safety/harm inference.

Exposure compatibility records add `no_pk_or_composite_inference`,
`positive_findings_not_safety_or_harm`, `bounds_are_not_zero_or_absence`, and
`no_cross_scope_pooling` only when an exposure source participates in the pair.
The composed nonclaim inventory likewise adds all seven native exposure
nonclaims only when exposure participates:

| Conditional code | Boundary retained |
| --- | --- |
| `scoped_review_only` | Complete measured-looking records permit at most scoped human review, never delivery, efficacy, safety, durability, readiness, or authorization. |
| `declared_provenance_unverified` | Source, identity, allocation, assay, observation, schedule, QC, and measured declarations are not authenticated. |
| `independent_units_only` | Serial samples, technical repeats, generations, and propagules never increase independent-unit n. |
| `positive_findings_not_safety_or_harm` | Positive exposure, accumulation, persistence, and shedding imply neither safety nor harm. |
| `no_pk_or_composite_inference` | No PK, exposure-response, risk, prevalence, composite-safety, or readiness inference occurs. |
| `bounds_are_not_zero_or_absence` | Below-LOD/LOQ results are measured bounds, never zero, absence, clearance, or prevalence; unknown denominators remain null. |
| `no_cross_scope_pooling` | Species, routes, analytes, matrices, organs, compartments, generations, arms, and strata are not pooled. |

These conditional additions do not appear in legacy compositions and do not
change their bytes.

### Native resources retained by the adapter

Exact native `resource_usage` is retained rather than replaced by composer
budgets: 32,000,000 input bytes; 64,000,000 native output bytes; JSON nesting
128; 1,000,000 JSON nodes; 4,000 JSON-integer/native-decimal digits; 128 each
for independent units, arms, analytes, matrices, assays, and source PK
summaries; 256 requirements; 1,024 QC records; 8,192 observations; 4,096
administration records; 4,096 ledger rows per domain; 128 schedule assessments
per schedule; 512 observations per unit; 200,000 required combinations
precharged graph-wide before materialization; 20,000 blocking reasons
graph-wide; and 512 retained gaps per domain with counts/truncation retained.
The existing composer request/source/output caps remain separate and unchanged.

### Observed verification and exact replay pins

Final Wave 21 documentation-audit verification observed **50 native focused
tests**, **90 ledger tests**, and **947 full-discovery tests**, with
`verify_hub.py` also reporting **947 tests**. Ruff, deterministic native/ledger
replay, stdout/file equality, exclusive no-clobber/race/dangling-symlink and
malformed-input no-output checks, `git diff --check`, and scoped Wave 21
changed-file secrets checks were clean. The empty synthetic native artifact and
composed output remained byte-identical without regeneration; earlier
artifact/request pins and all prior composed hashes were preserved.

Current exact pins are:

- `examples/cross_model_safety_ledger/organismal_exposure_empirical.json`:
  **33,391 bytes**, SHA-256
  `452f543d3d2b99ff6ba2e9e5d84c058e7e7a25aa9b1cf4754e6e42ac5e1c9070`;
- `examples/cross_model_safety_ledger/request_organismal_exposure.json`:
  **2,183 bytes**, SHA-256
  `6f34cfe0ccac4f614db017f5173004016a821bcbaf078c8c9561d878263efc6a`; and
- deterministic composed replay: **101,035 bytes**, SHA-256
  `e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374`.

No digest is added for the synthetic input demo. Existing composed replay
hashes remain unchanged: original
`ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac`;
chromatin `69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162`;
organismal-function
`418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c`; and
pigmentation `e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07`.

No biological validation or real measured dataset is claimed.

## Wave 22 immune-pathology adapter (additive, 2026-12-18)

The native scientific and boundary contract is in
[`IMMUNE_PATHOLOGY_EMPIRICAL.md`](IMMUNE_PATHOLOGY_EMPIRICAL.md). This additive
adapter accepts only `baseevidence-immune-pathology-empirical/1` with exact
analysis kind
`offline_deterministic_immune_pathology_independent_unit_evidence_accounting`.
It inventories exactly six native domains:

- `immune_pathology_empirical.acute_systemic_and_local_reactogenicity`;
- `immune_pathology_empirical.antigen_specific_humoral_immunogenicity`;
- `immune_pathology_empirical.antigen_specific_cellular_and_graft_immunity`;
- `immune_pathology_empirical.hematologic_and_lymphoid_injury`;
- `immune_pathology_empirical.immune_mediated_organ_pathology`; and
- `immune_pathology_empirical.post_cessation_resolution_and_rechallenge`.

The separate artifacts are `immune_pathology_empirical.json` and
`request_immune_pathology.json`; commands with and without `--out` appear above.
The current demo and native artifact are visibly **SYNTHETIC TEST-ONLY
animal**, with empty registries/observations, all six gates `not_assessed`,
research completeness failing, maximum claim `none`, and no biological evidence.
TEST-ONLY measured-looking human/animal fixtures are wholly invented gate tests,
not owner wet-lab or clinical work. Plants are outside this human/animal module
and remain exposure/environmental-release scope only.

### Exact pins and structural native validation

The request must pin exact source raw bytes, byte count, lowercase SHA-256, and
an exact matching declared scope. Whitespace changes are byte changes. At
ledger ingress, a single-pass `SourcePlan` (`verify_emitted_report_v1`) validates
each immune source structurally and checks native conservation invariants once
without live `_build_report` re-execution, the public immune-pathology assessor,
another public assessor, a simulator, or a calibrator.

Composition continues to record
`public_assessment_entrypoints_invoked: false`,
`simulation_models_rerun: false`, `calibration_rerun: false`, and the frozen
compatibility flag `empirical_assessments_recomputed_for_native_validation: true`
(no live `_build_report` re-execution occurs).

The completed pre-publication gate verified these **Wave 22 pins**:

- `examples/cross_model_safety_ledger/immune_pathology_empirical.json`:
  **44,441 bytes**, SHA-256
  `40dc8fc0ce96bbba1363ea1408e9e0ee8b5b3cf357dd89694ef85725a95e38e2`;
- `examples/cross_model_safety_ledger/request_immune_pathology.json`:
  **2,383 bytes**, SHA-256
  `f3468a9a17931143a3204f7913f3becae2edbe84008436f5bbfaf839aa0601da`; and
- deterministic composed replay: **119,949 bytes**, SHA-256
  `2b70e8526d9b15d5d813d41d9b905ba2f958c50194e2ae79ff09898b26fb3072`.

No digest is added for the synthetic input demo. All **15 prior artifact/request
pins** and all **five prior composed replay hashes** were preserved unchanged.

### Native snapshots and exact occurrence selectors

The adapter retains exact native scope, intervention/formulation or graft,
route, target, regimen, native time unit, strata and independent units, antigens,
matrices, requirements, assays, QC records and assessments, administrations and
assessments, observations and observation assessments, cohort/disposition maps,
common-completer maps, D6 schedules/summaries, nonclaims, readiness and inference
boundaries, and native `resource_usage`. Full animal ITT/necropsy/comparator
coverage, registry-authoritative terminal cohorts, exact per-group adjudication,
and the narrow retained-early-death-only D4/D5 terminal `n = 1` exception stay
visible; early deaths are not survivors. Native exact Decimal values and bounds
remain native, null, or bounded rather than becoming zero, seronegativity,
absence, or resolution.

Immune requirements support exact unique selector kinds:

- `antigen_ids` and `matrix_ids`;
- `cell_type_ids`;
- `endpoint_ids` and `outcome_ids`;
- `organ_ids` and `unit_ids`; and
- `assay_ids`.

Empty or omitted arrays impose no additional ID restriction. Antigen selectors
are immune-only; matrix/cell/endpoint/outcome/organ/unit/assay selectors retain
their existing per-schema guards and are not reinterpreted across native
schemas. Native occurrence inventories preserve exact source IDs and JSON
Pointers.

For any request with a nonempty selector, each qualifying occurrence must
satisfy the **conjunction of every nonempty selector kind** by containing at
least one requested ID from each kind. The composer then **unions qualifying
occurrences for requested-ID coverage**. Several qualifying occurrences can
collectively cover several requested IDs, so one occurrence need not contain
every requested ID; every requested ID must nevertheless appear in that union.
An antigen in one occurrence, its matrix in another, and assay/unit identifiers
in unrelated registries or occurrence tuples cannot be stitched together.

If the union is empty or inadequate, coverage emits
**`immune_joint_occurrence_gap`**, status `blocked_missing`/coverage `missing`,
and exact missing tuple members in **`joint_occurrence_gap_ids`** as `kind:id`.
QC-only assays, unobserved identifiers, unselected occurrences, and synthetic,
inferred, proxy, QC-failing, not-assessed, or otherwise unmeasured occurrences
remain visible with their native status, eligibility, reasons, and pointers;
none can satisfy measured coverage.

Identical complete same-scope sources produce duplicate ambiguity; differing
status/provenance/gate/ID declarations produce unresolved conflicts. The
composer never picks a winner, averages conflicts, or majority-votes. Research
review eligibility requires every requirement measured complete with no gaps or
conflicts and reaches at most `eligible_for_scoped_human_review`.
Biological/clinical claims remain `blocked_biological_or_clinical_nonclaim`
regardless of measured-looking completeness.

### Conditional exact Decimal, compatibility, and nonclaims

Only immune-schema source JSON is reparsed with the native exact-Decimal/
bounded-integer parser. Only a composition containing an immune source selects
immune-aware exact-Decimal output encoding. When no immune source participates,
legacy source parsing, legacy float lexemes/output encoding, conditional
nonclaims, and composed bytes remain unchanged.

Immune compatibility records and the composed nonclaim inventory add the
following codes only when an immune source participates. Every code remains
`claim_supported: false`:

| Conditional code | Exact native boundary |
| --- | --- |
| `immune_competence_not_immune_pathology` | Functional immune competence and immune-pathology evidence are separate scopes; neither substitutes for the other. |
| `exposure_not_host_immune_response` | Administered dose, formulation exposure, vector presence, or payload exposure is not a host immune response. |
| `immune_biomarker_not_clinical_immune_outcome` | Cytokine, complement, innate, antibody, cellular, or other biomarkers do not alone establish clinical immune syndromes or outcomes. |
| `positive_or_negative_immune_findings_not_safety_or_harm` | Measured positive and negative immune findings remain observations and imply neither automatic harm nor safety. |
| `bounds_not_zero_seronegativity_or_absence` | Below-LOD/LOQ results retain native bounds and null quantity; they are not zero, seronegativity, resolution, or absence. |
| `late_resolution_accounting_not_functional_durability` | Late persistence, resolution, and rechallenge accounting is not functional durability, rejuvenation, efficacy, or safety. |
| `independent_units_only` | Wells, dilutions, sections, lesions, assays, technical replicates, and timepoints never increase independent organism n. |
| `no_cross_scope_pooling_or_composite_score` | Arms, strata, antigens, matrices, cell types, organs, assays, and times remain separate; no risk, incidence, composite score, or cross-scope pooling is computed. |
| `declared_provenance_unverified` | Measured, identity, allocation, assay, observation, pathology, adjudication, schedule, and QC declarations are inventoried, not authenticated. |
| `scoped_review_only` | Research-record completeness permits at most scoped human review, never safety, tolerability, graft acceptance, efficacy, readiness, or authorization. |

Native maximum positive claim is exactly `eligible_for_scoped_human_review` only
when all six domains are measured complete; otherwise it is `none`.
`immune_safety_established`, `immunological_inertness_established`,
`tolerability_established`, `allograft_acceptance_established`,
`functional_rejuvenation_established`, `clinical_safety_established`,
`clinical_efficacy_established`, `clinical_ready`, and
`intervention_authorized` remain permanently false. No biological model,
immune-risk estimate, incidence comparison, composite score, scope pooling,
parameter transfer, biological-state coupling, conflict averaging,
safety/tolerability/graft-acceptance inference, or provenance authentication is
introduced.

Nonduplication links keep functional immune competence in
[`ORGANISMAL_FUNCTION_EMPIRICAL.md`](ORGANISMAL_FUNCTION_EMPIRICAL.md),
clonal/oncogenic evidence in
[`CLONAL_SPATIAL_EMPIRICAL.md`](CLONAL_SPATIAL_EMPIRICAL.md),
exposure/persistence and plant environmental release in
[`ORGANISMAL_EXPOSURE_EMPIRICAL.md`](ORGANISMAL_EXPOSURE_EMPIRICAL.md), and
pigmentation ocular/skin and cosmetic durability in
[`PIGMENTATION_EMPIRICAL.md`](PIGMENTATION_EMPIRICAL.md) and the
[iris application guide](../applications/iris-color-change.md). None of these
scopes substitutes for another, and cosmetic iris/hair documentation makes no
efficacy, safety, tolerability, or graft-acceptance claim.

### Native resources and composer-specific precharged work

Exact native `resource_usage` is retained: 32,000,000 input bytes; 64,000,000
native output bytes; JSON nesting 128; 1,000,000 JSON nodes; 4,000 JSON-integer
digits; 4,000 native-decimal digits and absolute decimal exponent; native
magnitude at most `1e300`; 128 each independent units, arms, strata, antigens,
matrices, and assays; 512 requirements; 4,096 QC records and 4,096 administration
records; 65,536 observations total and 4,096 per independent unit; 4,096 ledger
rows per domain; 128 schedule assessments; 1,000,000 required combinations and
1,000,000 candidate scopes precharged; 20,000 graph-wide blocking reasons; and
512 retained gaps per domain with counts/truncation retained.

The immune composer adds three separate precharged budgets:

- aggregate immune **candidate scopes: 1,000,000**, summed from native mirrors
  before coverage;
- immune **selector occurrences: 1,000,000**, charged before occurrence
  filtering; and
- immune **selector/gap work: 8,000,000**, also charged before occurrence
  filtering.

Existing composer ceilings are unchanged: request 4,000,000 bytes; each source
64,000,000 bytes; aggregate declared source bytes 128,000,000; 16 reports; 32
claims; 64 requirements per claim; 256 total requirements; 256 unique IDs per
requested-ID array; JSON nesting 128; at most 120 source pairs with the report
cap; and 32,000,000 serialized output bytes including the trailing newline.
Native or composer budget excess fails rather than silently skipping a source.

### Full verification green; Wave 22 checkpoint configuration

The **native independent closure audit is clean**, the **ledger independent
audit is clean**, and the full pre-publication verification gate is green:

- focused independent-reviewed suites passed **46 native immune-pathology
  tests** and **103 cross-model ledger tests**;
- full `uvx ruff check src tests` passed;
- full `PYTHONPATH=src python3 -B -m unittest discover -s tests -v` passed
  **1006 tests**;
- `python3 -B scripts/verify_hub.py` passed **1006 tests**, verified **20
  receipts**, **13 modalities**, and **2 vectors**, and reported **web bundle
  ok**;
- deterministic native regeneration and two composed CLI replays matched;
  no-clobber/append-only behavior passed; and stdout/file bytes matched; and
- the changed-file credential scan found only **two public scientific constant
  identifiers**, which were manually inspected; **no credentials were found**.

Focused coverage also includes exact byte/SHA/scope rejection, once-per-source
private revalidation, native mirror forgeries, selector conjunction/union and
joint gaps, QC-only/unselected/unmeasured occurrences, ambiguous/conflicting
sources, exact Decimal and mixed legacy encoding, conditional nonclaims, and
legacy-byte preservation. The Wave 22 checkpoint configuration is branch
`wave/immune-pathology-empirical-2026-12-18` with annotated tag
`checkpoint/wave22-immune-pathology-empirical-2026-12-18`. No commit hash or
push/publication assertion is embedded here; the external checkpoint manifest
is the publication and remote-state record. This Wave 22 section adds no real
measured dataset, biological result, safety conclusion, or clinical validation.

## Wave 23 reproductive/developmental adapter (additive, 2026-12-19)

The native scientific and boundary contract is in
[`REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md).
This additive adapter accepts only
`baseevidence-reproductive-developmental-empirical/1` with exact analysis kind
`offline_deterministic_reproductive_developmental_independent_unit_evidence_accounting`.
It inventories exactly eight native domains:

- `reproductive_developmental_empirical.parental_fertility_and_reproductive_function`;
- `reproductive_developmental_empirical.germline_editing_and_reproductive_lineage`;
- `reproductive_developmental_empirical.mating_conception_and_in_utero_pregnancy`;
- `reproductive_developmental_empirical.ex_utero_embryo_and_fetal_support`;
- `reproductive_developmental_empirical.pregnancy_loss_and_developmental_attrition`;
- `reproductive_developmental_empirical.birth_and_litter_outcomes`;
- `reproductive_developmental_empirical.offspring_growth_and_development`; and
- `reproductive_developmental_empirical.offspring_fertility_and_multigenerational_reproduction`.

The separate artifacts are `reproductive_developmental_empirical.json` and
`request_reproductive_developmental.json`; commands with and without `--out`
appear above and in the native guide. The current demo and native artifact are
visibly **SYNTHETIC TEST-ONLY animal** with an explicit artificial-womb support
declaration, empty registries/observations, all eight gates `not_assessed`,
research completeness failing, maximum claim `none`, and no biological evidence.
TEST-ONLY measured-looking human/animal fixtures are wholly invented gate tests,
not owner wet-lab or clinical work. Plants are outside this human/animal module.
Artificial-womb and embryo-culture records remain research models and never
establish equivalent gestation, complete ectogenesis, human pregnancy readiness,
clinical use, or intervention authorization.

### Exact source/request pins and once-per-source private native validation

The request must pin exact source raw bytes, byte count, lowercase SHA-256, and
an exact matching declared scope. The request directory contains the source;
absolute paths, `..` escapes, special files, and symlinks resolving outside are
refused. Whitespace changes are byte changes. The adapter checks exact native
schema/analysis identity, `research_only: true`,
`scope_provenance: declared_unverified`, `scope_authenticated: false`, and
`biological_validation_status: not_established_by_this_tool` before adapting.

At ledger ingress, a single-pass `SourcePlan` (`verify_emitted_report_v1`) validates
each reproductive/developmental source structurally and checks native conservation
invariants once without live `_build_report` re-execution, the public
reproductive/developmental assessor, another public assessor, a simulator, or a
calibrator. Composition records
`public_assessment_entrypoints_invoked: false`,
`simulation_models_rerun: false`, `calibration_rerun: false`, and the frozen
compatibility flag `empirical_assessments_recomputed_for_native_validation: true`
(no live `_build_report` re-execution occurs).

The recorded **Wave 23 pins** are:

- native artifact
  `examples/cross_model_safety_ledger/reproductive_developmental_empirical.json`:
  **101,914 bytes**, SHA-256
  `7fbbb72c63eedc51235ceedf091daa387f39ecc63a8a907fb56e2855994170b5`;
- request
  `examples/cross_model_safety_ledger/request_reproductive_developmental.json`:
  **3,047 bytes**, SHA-256
  `69bb8161c3213c5ace920f2cac93499139c1730c8f2de5cf9e233134bbba0637`; and
- deterministic composed output: **213,127 bytes**, SHA-256
  `4abec5bb42d125b7a927d041a21189751d0e632d298301afd884e70f1446dd64`.

No digest is assigned here to the synthetic input demo. The focused legacy
preservation checks retain all **17 prior artifact/request pins** and all
**six prior composed output hashes** unchanged. Those legacy pins remain in
their original sections and are not rewritten by this additive adapter.

### Native snapshots and exact typed occurrence selectors

The adapter retains exact native scope, intervention/formulation, route, target,
native time unit, support/research scope, strata, arms, formulations, assignment
clusters, parents, matings, pregnancies, birth cohorts, conceptuses, support
episodes, offspring, generations, lineage links, stage transitions and their
accounting, requirements, assays, QC records and assessments, observations and
observation assessments, cohort/disposition maps, requirement-time and common-
completer maps, domain summaries, nonclaims, readiness and inference boundaries,
input summary, and native `resource_usage`.

D1 uses parents; D2 conceptuses; D3 matings/pregnancies; D4 support episodes;
D5 stage transitions; D6 birth cohorts/conceptuses; D7 offspring; and D8 the
offspring's own matings, pregnancies, birth cohorts, and offspring. Assignment,
litter, recipient, rearing, device, and culture connected components remain
native independence accounting and are **not** selector `unit_ids`. F0 founding
exposure, F1+ `source_offspring_id`/reproductive-maturation origins, contiguous
F0–Fn generation topology, complete stage-transition conservation, destructive
sampling, negative outcomes, and survivor-only censoring remain visible without
becoming denominator erasure, safety, or harm.

Reproductive/developmental requirements accept only exact unique selector kinds:

- `parent_ids`, `mating_ids`, `pregnancy_ids`, and `birth_cohort_ids`;
- `conceptus_ids`, `offspring_ids`, `generation_ids`, and
  `support_episode_ids`; and
- `endpoint_ids`, `unit_ids`, and `assay_ids`.

Empty or omitted arrays impose no additional ID restriction. The eight typed
subject/generation families are rejected for unrelated schemas. Region, locus,
axis, feature, cell-type, perturbation, outcome, organ, analyte, antigen, and
matrix selectors are rejected for reproductive/developmental domains rather
than being overloaded. Each requested-ID array retains the existing 256-ID cap.
Native occurrence inventories preserve exact source IDs and JSON Pointers.

For any request with a nonempty selector, each qualifying observation occurrence
must satisfy the **conjunction of every nonempty selector kind** by containing
at least one requested ID from every such kind. The composer then **unions
qualifying occurrences for requested-ID coverage**. Several qualifying
occurrences can collectively cover several requested IDs, so one occurrence need
not contain every requested ID; every requested ID must nevertheless appear in
that union. Independent registries, different native occurrences, assignment/
litter/device components, other generations, or other support contexts cannot
be stitched into an apparently complete tuple.

If the union is empty or inadequate, coverage emits
**`reproductive_joint_occurrence_gap`**, status `blocked_missing`/coverage
`missing`, and exact missing tuple members in **`joint_occurrence_gap_ids`** as
`kind:id`. Missing inventoried IDs also remain exact `missing_<selector>` and
`gap_ids` gaps. QC-only assays and unobserved typed subjects, generations,
endpoints, and assays are backfilled once with unique native pointers as
ineligible/`not_assessed`. Unselected requirement/time occurrences emit
`reproductive_requirement_time_not_gate_selected`; synthetic, inferred, proxy,
QC-failing, not-assessed, and otherwise unmeasured occurrences retain native
status/reasons and cannot satisfy measured coverage. Measured negative,
observed-zero, and bounded records remain separately visible research
accounting, never automatic safety, harm, absence, or survival.

Identical complete same-scope sources produce duplicate ambiguity; differing
status/provenance/gate/ID declarations produce unresolved conflicts. The
composer never picks a winner, averages conflicts, or majority-votes. Research
review eligibility requires every requirement measured complete with no gaps or
conflicts and reaches at most `eligible_for_scoped_human_review`.
Biological/clinical claims remain `blocked_biological_or_clinical_nonclaim`
regardless of measured-looking completeness.

### Conditional exact Decimal, nonclaims, resources, and output behavior

Only reproductive/developmental-schema source JSON is reparsed with the native
exact-Decimal/bounded-integer parser. Only a composition containing such a
source selects reproductive-aware exact-Decimal output encoding. Exact schedule,
actual-time, support-duration, native-value, and LOD/LOQ lexemes are retained
without binary-float rounding. Mixed compositions retain legacy float lexemes
for legacy sources. When no reproductive/developmental source participates,
legacy source parsing, legacy float encoding, conditional nonclaims,
limitations, resource fields, and composed bytes remain unchanged.

Reproductive/developmental compatibility records and the composed nonclaim
inventory add all thirteen native codes only when this schema participates;
each remains `claim_supported: false`: `parent_exposure_not_transmission`,
`edited_embryo_not_safe_heritability`,
`genotype_or_pgt_not_developmental_safety`, `biomarkers_not_function`,
`ex_utero_in_utero_noninterchangeable`,
`support_survival_not_birth_or_development`,
`litter_offspring_pseudoreplication`, `unknown_loss_not_absence`,
`genotype_persistence_not_multigenerational_safety`,
`animal_not_human_safety`, `declared_provenance_unverified`,
`scoped_review_only`, and
`no_cross_scope_pooling_or_developmental_conversion`. The exact meanings are
listed in the native guide. Native maximum positive claim is exactly
`eligible_for_scoped_human_review` only under its applicable-domain and genuine
treated-evidence contract; otherwise it is `none`. Every native biological,
clinical, reproductive, developmental, heritable, ectogenesis,
gestational-equivalence, pregnancy-readiness, and authorization flag remains
false. No risk estimate, incidence comparison, cross-species/generation/stage/
support pooling, developmental-age conversion, parameter transfer,
biological-state coupling, metric pooling, composite score, or provenance
authentication is introduced.

The adapter retains exact native resource usage and adds three separate
precharged budgets:

- aggregate reproductive/developmental **candidate scopes: 1,000,000**, summed
  from native mirrors before coverage;
- reproductive/developmental **selector occurrences: 1,000,000**, charged
  before occurrence filtering; and
- reproductive/developmental **selector/gap work: 8,000,000**, also charged
  before occurrence filtering.

Existing composer ceilings are unchanged: request 4,000,000 bytes; each source
64,000,000 bytes; aggregate declared source bytes 128,000,000; 16 reports; 32
claims; 64 requirements per claim; 256 total requirements; 256 unique IDs per
requested-ID array; JSON nesting 128; at most 120 source pairs with the report
cap; and 32,000,000 serialized output bytes including the trailing newline.
Native or composer budget excess fails rather than silently skipping a source,
component, or selector scan.

Composition prints identical sorted-key, strict-finite UTF-8 JSON to stdout and
`--out` with a trailing newline. Request/source validation and bounded encoding
finish before output creation. Exclusive creation, racing creation, and dangling
symlinks never clobber an existing output; malformed input or native-validation
failure exits 2 without a partial file. Duplicate or contradictory sources never
select a winner.

### Example claims, focused history, and final release verification

Both claims in the committed example request remain negative controls: the
research-completeness claim is **`blocked_missing`** with `claim_supported:
false` and every native domain `not_assessed`; the biological/clinical claim is
**`blocked_biological_or_clinical_nonclaim`** with `claim_supported: false`.
The empty synthetic scope does not manufacture a measured record or positive
claim.

The independent native signoff is clean with **104/104 expectations**, the
native focused suite has **56 tests**, the independent ledger review has **no
material findings**, and the ledger suite has **117 tests**. The combined
focused total is **173 tests**. Focused coverage includes all positive native
scopes, once-per-source private rebuilding, every selector and joint-gap case,
QC-only/unselected/unobserved backfills, forged mirrors, exact Decimal and mixed
legacy encoding, resource precharges, deterministic replay, append-only output,
and all 17 legacy artifact/request pins plus six legacy composed outputs.

Final release verification after all fixes is **GO**. Ruff checking of `src`,
`tests`, and `scripts` is clean. Full
`PYTHONPATH=src python3 -B -m unittest discover -s tests -v` passed **1,076
tests**. `python3 -B scripts/verify_hub.py` passed **1,076 tests**, verified
**20 receipts**, **13 modalities**, and **2 vectors**, and reported **web bundle
ok**. `git diff --check` is clean; deterministic native/composed double replay
and no-clobber checks passed; all **17 prior artifact/request pins** and all
**six prior composed outputs** remain preserved with no reproductive/developmental
leakage; and the changed-file secrets scan is clean. The final independent
release audit is **GO**, including **209/209 mandatory-role deletions blocked**,
**40/40 role substitutions failed closed**, and mixed D4 stage cross-binding
probes blocked.

The Wave 23 checkpoint configuration is branch
`wave/reproductive-developmental-empirical-2026-12-19` with annotated tag
`checkpoint/wave23-reproductive-developmental-empirical-2026-12-19`. No commit
hash or push/publication assertion is embedded here; the external checkpoint
manifest is the publication and remote-state record. The final pins above are
unchanged. This record adds no real measured dataset, biological result, safety
conclusion, or clinical validation.
Nonduplication boundaries remain in the native guide: somatic aging/function/
exposure/immune modules do not establish reproductive or descendant outcomes,
and cosmetic and bioprinting claims are unchanged.

## Wave 24 plant regeneration/generational adapter (additive, 2026-12-19)

The complete native scientific, source-rationale, lifecycle, resource, and
nonclaim contract is in
[`PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md).
This additive adapter accepts only
`baseevidence-plant-regeneration-generational-empirical/1` with exact analysis
kind
`offline_deterministic_plant_regeneration_generational_independent_unit_evidence_accounting`.
It inventories exactly seven native domains:

- `plant_regeneration_generational_empirical.explant_callus_and_regeneration`;
- `plant_regeneration_generational_empirical.plantlet_rooting_acclimatization_and_establishment`;
- `plant_regeneration_generational_empirical.somaclonal_genomic_and_epigenomic_instability`;
- `plant_regeneration_generational_empirical.regenerated_plant_phenotype_and_function`;
- `plant_regeneration_generational_empirical.reproductive_development_and_fertility`;
- `plant_regeneration_generational_empirical.clonal_propagation_and_cycle_stability`; and
- `plant_regeneration_generational_empirical.sexual_transmission_and_generational_outcomes`.

The separate artifacts are
[`../examples/cross_model_safety_ledger/plant_regeneration_generational_empirical.json`](../examples/cross_model_safety_ledger/plant_regeneration_generational_empirical.json)
and
[`../examples/cross_model_safety_ledger/request_plant_regeneration_generational.json`](../examples/cross_model_safety_ledger/request_plant_regeneration_generational.json).
The native input is
[`../examples/plant_regeneration_generational_empirical_demo.json`](../examples/plant_regeneration_generational_empirical_demo.json).
The exact public contracts are:

```sh
basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json [--out <PATH>]
```

The committed demo is visibly **SYNTHETIC TEST-ONLY**, empty, failing, and
nonbiological. All seven native gates are `not_assessed`, its maximum positive
claim is `none`, and it supplies no measured plant record. TEST-ONLY
measured-looking fixtures are wholly invented gate tests, not wet-lab work or
owner independent source review.

### Exact source/request pins and once-per-source private native validation

The request must pin exact source raw bytes, byte count, lowercase SHA-256, and
an exact matching declared scope. Relative sources must remain beneath the
request directory after symlink resolution. Absolute paths, `..` escapes,
special files, and symlinks resolving outside are refused. Whitespace changes
are byte changes. The adapter checks exact native schema/analysis identity,
`research_only: true`, `scope_provenance: declared_unverified`,
`scope_authenticated: false`, and
`biological_validation_status: not_established_by_this_tool` before adapting.

At ledger ingress, a single-pass `SourcePlan` validates each plant source once
structurally without calling the native `_build_report` rebuild, the public
plant assessor, another public assessor, a simulator, or a calibrator.
Composition records `public_assessment_entrypoints_invoked: false`,
`simulation_models_rerun: false`, and `calibration_rerun: false`.

The recorded **Wave 24 pins** are:

- native artifact
  `examples/cross_model_safety_ledger/plant_regeneration_generational_empirical.json`:
  **93,721 bytes**, SHA-256
  `4e32df7f1961486cd31f10645dfded6489cf8cb4c30cae8cec65ce6c64495f02`;
- request
  `examples/cross_model_safety_ledger/request_plant_regeneration_generational.json`:
  **2,928 bytes**, SHA-256
  `e4fda03e5a002f94a218e65831c76410d1798b161a7338f43c05f58cf2f88927`; and
- deterministic composed output: **205,019 bytes**, SHA-256
  `56dfa42fb950f968b7dc4fb8069b941c867088620b7fe1752918e75eeb15c0ea`.

The visibly synthetic input demo is **10,873 bytes**; no hash of it is used as a
replay pin. Focused preservation checks retain all **19 prior artifact/request
pins** and all **7 prior composed output pins** unchanged. Legacy pins remain in
their original sections and are not rewritten by this additive adapter.

### Native snapshots and exact typed occurrence selectors

The adapter retains exact native scope, intervention and in-planta/in-vitro/
ex-vitro route, direct-exposure T0/clonal-zero anchors, research scope, arms,
assignment clusters, process batches, all biological registries, lineage links,
transitions and their accounting, requirements, assays, QC records and
assessments, observations and observation assessments, cohort/disposition maps,
requirement-time and common-completer maps, domain summaries, nonclaims,
readiness and inference boundaries, input summary, and native `resource_usage`.

Direct organogenesis and direct somatic embryogenesis cannot acquire fictitious
callus or vessel ancestry. Callus-mediated organogenesis and embryogenesis retain
actual distinct culture identities. Native transitions require exact
`allocated = advanced + resolved_loss + validly_excluded + unknown`, with native
loss reasons and typed parent/child edges. Empty allocation is 0/0 undefined,
not 0%; unknown is not zero loss. Independent connected components preserve
shared donor/culture/process/assay batch, assignment, founding, seed-family,
cycle, and generation dependence. Two components per exact requirement/scope and
two common completers are a completeness floor, not power.

Mosaicism, chimerism, allele dosage, homeolog/haplotype and sector resolution,
ongoing editor/vector integration/expression, destructive sampling, viable
off-types, self/reciprocal/fertile-reference controls, autonomous apomixis versus
sexual generations, and populated-domain N/A conflicts remain visible. Whole-line
D3 completion cannot use sector-specific or unresolved/mixed evidence. T1 alone
cannot complete D7, and one clonal cycle cannot complete D6.

Plant requirements accept exactly fifteen unique selector kinds:

- `donor_ids`, `founder_ids`, `culture_ids`, and `assignment_cluster_ids`;
- `lineage_ids`, `generation_ids`, and `clonal_cycle_ids`;
- `explant_ids`, `propagule_ids`, `cross_ids`, and `seed_ids`; and
- `endpoint_ids`, `assay_ids`, `unit_ids`, and `qc_ids`.

Empty or omitted arrays impose no additional ID restriction. Other selector
families are rejected for plant domains, and plant-only lifecycle/QC selectors
are rejected for unrelated schemas. Each requested-ID array retains the existing
256-ID cap. Native occurrence inventories preserve exact source IDs and JSON
Pointers.

Donors, founding lines, cultures, progeny lines, explants, ramets, crosses, and
seed lots map respectively to donor/founder/culture/lineage/explant/propagule/
cross/seed selectors. Native non-transition subject IDs can be `unit_ids` where
required by the native subject kind. Vessel runs, regeneration events, mosaic
sectors, T0 plants, and propagation cycles have no extra dedicated selector
family. **Transition IDs are intentionally process definitions, not unit_ids**;
a transition occurrence can be reached through its other selectors but cannot
be requested as a selectable transition unit. Independent component IDs are not
`unit_ids` either.

For any request with a nonempty selector, each qualifying native observation-
assessment occurrence, keyed by source and `native_observation_id`, must satisfy
the **conjunction of every nonempty selector kind** by containing at least one
requested ID from every such kind. Registry backfills cannot conjoin. The
composer then **unions qualifying occurrences and deduplicates requested-ID
coverage**. Several qualifying occurrences can collectively cover several
requested IDs, so one occurrence need not contain every requested ID; every
requested ID must nevertheless appear in that union.

Independent registries, ancestors/descendants, shared IDs, sources, treated/
comparator arms, crosses and their seed lots, cycles, or generations cannot be
stitched into an apparently complete tuple. If the union is empty or inadequate,
coverage emits **`plant_regeneration_joint_occurrence_gap`**, status
`blocked_missing`/coverage `missing`, and exact missing tuple members in
`joint_occurrence_gap_ids` as `kind:id`. Missing inventoried IDs also remain
exact `missing_<selector>` and `gap_ids` gaps.

QC-only assays and unobserved typed subjects, endpoints, assays, units, and QC
are backfilled once with unique native pointers as ineligible/`not_assessed`.
Unselected requirement/time occurrences emit
`plant_requirement_time_not_gate_selected`; synthetic, inferred, proxy,
QC-failing, not-assessed, and otherwise unmeasured occurrences retain native
status/reasons and cannot satisfy measured coverage. Measured negative,
observed-zero, and bounded records remain separately visible research
accounting, never automatic safety, harm, absence, or stability.

Identical complete same-scope sources produce duplicate ambiguity; differing
status/provenance/gate/ID declarations produce unresolved conflicts. The
composer never picks a winner, averages conflicts, or majority-votes. Research
review eligibility requires every requirement measured complete with no gaps,
conflicts, duplicate ambiguity, or scope mismatch and reaches at most
`eligible_for_scoped_human_review`. Biological/clinical claims remain
`blocked_biological_or_clinical_nonclaim` regardless of measured-looking
completeness.

### Conditional exact Decimal, nonclaims, resources, and output behavior

Only plant-schema source JSON is reparsed with the native exact-Decimal/bounded-
integer parser. Only a composition containing such a source selects plant-aware
exact-Decimal output encoding. Exact schedule, actual-time, native-value,
denominator, and LOD/LOQ values are retained without binary-float rounding.
Mixed compositions retain legacy float lexemes for legacy sources. When no
plant source participates, legacy source parsing, legacy float encoding,
conditional nonclaims, limitations, resource fields, and composed bytes remain
unchanged.

Plant compatibility records and the composed nonclaim inventory add all thirteen
native codes only when this schema participates; each remains
`claim_supported: false`: `direct_path_not_callus`,
`roots_not_establishment`, `off_types_retained`,
`wgs_nondetection_not_stability`, `whole_plant_not_proxy`,
`vegetative_cycle_not_generation`, `t1_not_multigenerational`,
`independence_floor_not_power`, `technical_replicates_not_n`,
`unknown_null_not_zero`, `declared_provenance_unverified`, `scoped_review_only`,
and `no_pooling_or_conversion`. Exact meanings and the source-rationale map are
in the native guide.

Native maximum positive claim is exactly `eligible_for_scoped_human_review`
only under its applicable-domain and genuine treated-evidence contract;
otherwise it is `none`. Every readiness flag remains permanently false:
biological validation; agronomic and field efficacy; ecological and heritable
safety; environmental-release readiness; human relevance; clinical efficacy,
safety and readiness; lifespan extension; rejuvenation; and intervention
authorization. Food/feed safety and cultivar/commercial readiness likewise are
not established. No composite agronomic/ecological score, cross-species/
generation/cycle/unit conversion, parameter transfer, biological-state coupling,
metric pooling, provenance authentication, or human aging transfer is introduced.

Exact native limits retained by the adapter are: 32,000,000 input bytes;
64,000,000 native output bytes; JSON nesting 128; 1,000,000 JSON nodes; 4,000
JSON-integer/native-decimal digits and absolute decimal exponent; native numeric
magnitude at most `1e300`; 128 arms; 16 species IDs and 128 each genotype/
environment/protocol IDs per domain; 128 generation/cycle/mode scopes per domain;
4,096 assignment clusters and records per biological registry; 4,096 process
batches and transitions; 65,536 lineage links; 4,096 requirements and assays;
65,536 QC records and observations total; 4,096 observations per typed subject;
128 schedule assessments; 1,000,000 required combinations; 1,000,000 candidate
scopes; 1,000,000 typed graph-work units; 20,000 blocking reasons; and 512
retained gaps per domain with total counts/truncation retained.

The plant composer adds three separate precharged budgets:

- aggregate plant **candidate scopes: 1,000,000**, summed from native mirrors
  before coverage;
- plant **selector occurrences: 1,000,000**, charged before occurrence
  filtering; and
- plant **selector/gap work: 8,000,000**, also charged before occurrence
  filtering.

Empty selectors impose no additional ID restriction and no selector-occurrence
or selector/gap scan. Existing composer ceilings are unchanged: request
4,000,000 bytes; each source 64,000,000 bytes; aggregate declared source bytes
128,000,000; 16 reports; 32 claims; 64 requirements per claim; 256 total
requirements; 256 unique IDs per requested-ID array; JSON nesting 128; at most
120 source pairs with the report cap; and 32,000,000 serialized output bytes
including the trailing newline. Native or composer budget excess fails rather
than silently skipping a source, component, or selector scan.

Composition prints identical sorted-key, strict-finite UTF-8 JSON to stdout and
`--out` with a trailing newline. Request/source validation and bounded encoding
finish before output creation. A same-directory temporary file, flush/fsync, and
exclusive hard link preserve existing and racing outputs. Malformed input or
native-validation failure exits 2 without a partial file. Replays require fresh
paths and byte-identical output; reused paths must fail closed without being
clobbered.

### Example claims, focused signoffs, and final-verification boundary

Both claims in the committed example request remain negative controls: the
research-completeness claim is **`blocked_missing`** with `claim_supported:
false` and every native domain `not_assessed`; the biological/clinical claim is
**`blocked_biological_or_clinical_nonclaim`** with `claim_supported: false`.
All coverage rows remain `blocked_missing`. The empty synthetic scope does not
manufacture a measured record or positive claim.

Current observed native evidence is an independent semantic/security/release
**GO with 116/116 tests**. The plant ledger independent functional audit is
**GO with 17/17 tests**. The full focused cross-model ledger suite passed
**134/134 tests**, and Ruff checks on the changed implementation/test files passed.
Different-hash-seed native and composed double replays were byte-identical,
stdout/file bytes matched, and no-clobber behavior was preserved. The focused
adversarial record reports **874/874 transition deletions blocked** and
**789/789 scope-role deletions blocked**. All **19 prior artifact/request pins**
and all **7 prior composed output pins** remain preserved.

Focused verification commands are:

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_plant_regeneration_generational_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v
```

Final release-scope commands were run **after final remediation**:

```sh
uvx ruff check src tests scripts
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -B scripts/verify_hub.py
```

Observed final results are **PASS** for Ruff; **1,209 full-discovery tests OK in
1167.041s**, including native **116/116**, plant ledger **17/17**, and full
ledger **134/134**; and **1,209 `verify_hub.py` tests OK in 1152.387s**, with
**20 receipts**, **13 modalities**, **2 vectors**, and **web bundle OK**.
Independent `PYTHONHASHSEED=0/1` native and composed replay was exact. Stdout
equaled file bytes; every no-clobber retry returned **exit 2 with empty stdout
and an unchanged destination**. The exact native/request/composed pins recorded
above were preserved. All **19 prior artifact/request hashes** and all **7 prior
composed hashes** remained unchanged under both seeds, and no-plant outputs
lacked plant vocabulary.

`git diff --check` was clean. The 21-path secrets-guard review found only the
descriptive `ANALYSIS_KIND` constant as a false positive, with no credentials.

Wave 24 adds offline agent-run research accounting only: no real measured
dataset, wet-lab work, owner independent source review, biological validation,
agronomic/field efficacy, ecological/heritable or food/feed safety,
cultivar/commercial/environmental-release readiness, human clinical claim,
lifespan/rejuvenation result, or authorization.

Nonduplication boundaries remain explicit: Wave 21 retains plant exposure,
persistence/clearance, and environmental release in
[`ORGANISMAL_EXPOSURE_EMPIRICAL.md`](ORGANISMAL_EXPOSURE_EMPIRICAL.md); Wave 23
retains human/animal reproductive and developmental accounting in
[`REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md).
Plant phenotype is not field efficacy. Field/multi-season performance,
environmental release, food/feed assessment, and human aging/clinical transfer
remain separate.

## Wave 25 — exact-byte longevity/aging empirical safety-ledger integration

### Native identity and domain keys

The adapter reparses only `baseevidence-longevity-aging-empirical/1` with the native exact `Decimal`/integer parsers and accepts only the native analysis `offline_deterministic_longevity_aging_independent_unit_evidence_accounting`. Its input remains `baseevidence-longevity-aging-empirical-input/1`; the native demo and adapter make no biological, clinical, safety, efficacy, durability, human-relevance, or readiness claim. The request scope is a declared-unverified label with `scope_authenticated=false` and biological validation status `not_established_by_this_tool`.

All five native domain identities are requestable independently:

| Native code | Ledger domain |
| --- | --- |
| D1 | `longevity_aging_empirical.full_survival_and_lifespan` |
| D2 | `longevity_aging_empirical.longitudinal_healthspan_and_frailty` |
| D3 | `longevity_aging_empirical.challenge_specific_resilience_and_recovery` |
| D4 | `longevity_aging_empirical.late_life_pathology_and_cause_of_death` |
| D5 | `longevity_aging_empirical.post_withdrawal_durability_with_survival_and_pathology` |

An exact-byte source pin, matching scope, required native identities, allocation/risk/terminal conservation, gates, snapshots, schedules, observations, pathology, QC, readiness, nonclaims, inference boundaries, and resource usage are validated once structurally per source via `SourcePlan` ingress without calling the native `_build_report` rebuild, any public assessor, simulator, or calibrator.

### Selector identities and whole-occurrence semantics

The thirty selectors below are read only on longevity/aging empirical requirements; canonical requests retain them as exact unique lists. Inventory values carry native JSON Pointers and retain arm/stratum/site/component/cage/litter/husbandry/run and phase/time bindings.

| Selector family | Exact request keys |
| --- | --- |
| Independent organism and allocation scope | `unit_ids`, `arm_ids`, `stratum_ids`, `site_ids`, `assignment_component_ids`, `cage_ids`, `litter_ids`, `husbandry_ids`, `challenge_run_ids` |
| Survival/risk and terminal accounting | `risk_interval_ids`, `source_aggregate_ids`, `terminal_disposition_unit_ids` |
| Requirement and observation chain | `requirement_ids`, `assay_ids`, `qc_ids`, `observation_ids`, `challenge_ids` |
| Pathology, disease, cause, organs, and frailty | `pathology_ids`, `organ_ids`, `disease_ids`, `cause_pathology_ids`, `frailty_item_ids` |
| Native batch identities | `assay_batch_ids`, `necropsy_batch_ids` |
| Withdrawal/post-withdrawal mirrors | `mirrors_requirement_ids`, `mirrors_assay_ids`, `mirrors_qc_ids`, `mirrors_observation_ids`, `mirrors_pathology_ids`, `mirrors_interval_ids` |

The native withdrawal design is retained as a scoped singleton with its exact cessation/final horizon and mirrored schedule; no nonexistent `withdrawal_design_id` is fabricated. D5 retains all six native mirror-reference selector classes above.

Coverage first applies the whole-occurrence conjunction, then the deduplicated union. Every requested ID class must co-occur in the same native observation, pathology, risk-interval, terminal-disposition, or source-aggregate occurrence. Registries are never joined across occurrences, sources, arms, strata, sites, challenges, phases, or times. Risk intervals and terminal dispositions remain different occurrences; pathology and observations remain different occurrences. Shared identifiers, survivor/comparator substitution, ancestor/descendant substitution, QC-only promotion, unobserved backfill, best-of-N selection, and cross-source joins cannot satisfy coverage.

Source aggregates are explicit `blocked_insufficient` inventory and never replace unit-complete survival/risk accounting. Unobserved units and registries receive native `not_assessed` backfills with exact pointers and eligibility reasons. Native summary `gap_count`, retained gaps, and truncation flags are mirrored. Requested-ID and joint-occurrence gaps additionally report exact total and retained counts with `gaps_truncated=false` under the existing bounded request-ID limits.

### Claims, encoding, and limits

- Research completeness is at most `eligible_for_scoped_human_review`, derived only from native eligibility and request coverage. Biological/clinical claims always remain `blocked_biological_or_clinical_nonclaim/false`.
- Measured negative or increased harm, observed zero, exact LOD/LOQ bounds, unknown, conflicting, unevaluable, insufficient, competing, not-assessed, and prospective N/A states remain distinct. They are never converted to benefit, safety, absence, survival, or zero.
- No cross-species, progeroid-to-ordinary-aging, animal-to-human, age-conversion, survivor/comparator transfer, pooled survival/frailty model, or composite longevity score is performed.
- Exact native decimal lexemes and recursive input order are preserved whenever longevity participates. Legacy floats remain legacy floats. No-longevity reports retain their previous encoder, exact bytes, and contain no longevity vocabulary.
- Conditional ceilings are `longevity_candidate_scopes=1,000,000`, `longevity_selector_occurrences=1,000,000`, and `longevity_selector_gap_work=8,000,000`. Candidate scopes, occurrence filtering, inventory scans, and selector/gap work are precharged before iteration. Bare scans charge no selector work. The generic request/source limits and 32,000,000-byte composed-output cap remain unchanged.
- Adapter preflight separately bounds `longevity_adapter_status_records=1,000,000`, `longevity_adapter_status_work=8,000,000`, and `longevity_adapter_serialized_lower_bound_bytes=32,000,000`. Native validation and occurrence planning are cached exactly once per source; all three aggregate caps are enforced before any longevity occurrence, context, status, or domain materialization. The same occurrence plans supply exact deduplicated nested identifier and backfill counts and are verified again during materialization, preventing count drift. Status work derives from those exact counts. The byte charge is a conservative lower bound from exact native-record sizes, repeated context serialization, and minimum overhead for every actual status. Source and composed resource mirrors retain the three preflight counters. Registry object/index maps replace list scans, and each materialized occurrence shares one canonical context instead of deep-copying it per status. Large valid sources and multi-source aggregates whose lower bounds cannot fit are rejected before status construction.
- Backfill JSON Pointers use sorted selected-unit and selected-scope iterations; valid and invalid nonempty shared-challenge reports are replayed byte-exactly under `PYTHONHASHSEED=0`, `PYTHONHASHSEED=1`, and `PYTHONHASHSEED=42`. When no same-scope candidate exists, `blocked_scope_mismatch/scope_mismatch` and its conflict take precedence over requested-ID and joint-occurrence gaps; irrelevant gap lists and counts are suppressed.

### Committed canonical artifacts and replayed request

`examples/cross_model_safety_ledger/longevity_aging_empirical.json` is generated from `examples/longevity_aging_empirical_demo.json` by `assess-longevity-aging-evidence`. `examples/cross_model_safety_ledger/request_longevity_aging.json` requests all five domains for both claim kinds using one exact native source. Its composed report has `public_assessment_entrypoints_invoked=false`, `simulation_models_rerun=false`, `calibration_rerun=false`, and `empirical_assessments_recomputed_for_native_validation=true`; research completeness is `blocked_missing/false` and biological/clinical is `blocked_biological_or_clinical_nonclaim/false`.

The following pins were recorded only after deterministic stdout/file replay under `PYTHONHASHSEED=0` and `1`. No composed output file is committed.

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| `longevity_aging_empirical.json` | 33160 | `c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2` |
| `request_longevity_aging.json` | 2169 | `e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde` |
| deterministic composed request stdout; no composed file is committed | 129002 | `81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d` |

The committed suite checks all 21 preceding artifact/request hashes and all 8 preceding composed hashes, then checks 23 artifact/request hashes and 9 composed hashes including longevity. It also covers every selector positive/unknown/duplicate/cap/wrong-domain path, private-validator call count, forged native mirrors, exact source bytes/SHA/whitespace, mixed legacy/exact-decimal compositions, anti-distributed attacks, QC-only/failed/unobserved backfills, bounded gaps, recursive reorder, deterministic source/claim/requirement reorder, valid and invalid nonempty shared-challenge hash-seed replay, preflight exact/zero/exceeded caps, instrumented large-valid early output-size rejection without status construction, eight-source aggregate rejection before any source materialization, exact nested 512-frailty-item/1024-assay-batch accounting and cap-minus-one early rejection, scope-mismatch precedence, exclusive no-clobber/race/dangling-symlink handling, malformed-input no-partial-output behavior, and the unchanged legacy bytes/no-longevity-vocabulary gate.

### Final Wave 25 post-remediation verification — GO

**FINAL TREE VERIFIED AFTER THE LATE-LIFE LOWER-BOUND REMEDIATION.**

- `uvx ruff check src tests scripts`: **PASS** (wall **1.441s**).
- `PYTHONPATH=src python3 -B -m unittest discover -s tests -v`: **1,277 tests OK** (test **931.370s**; wall **933.637s**).
- `python3 -B scripts/verify_hub.py`: **1,277 tests OK**, `tests_ok:true` (test **893.074s**; wall **895.612s**); **13 modalities**, **20 receipts**, **2 vectors**, and **web bundle OK**.
- Focused results: **49/49 native tests**, **19/19 longevity ledger tests**, and **153/153 full ledger tests**.
- Independent CLI replay under `PYTHONHASHSEED=0`, `1`, and `42`: stdout equaled file bytes and outputs were cross-seed exact. Native artifact `examples/cross_model_safety_ledger/longevity_aging_empirical.json` is **33,160 bytes**, SHA-256 `c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2`; request `examples/cross_model_safety_ledger/request_longevity_aging.json` is **2,169 bytes**, SHA-256 `e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde`; deterministic composed output is **129,002 bytes**, SHA-256 `81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d`. No-clobber returned **exit 2** with **zero stdout** and an unchanged destination.
- All **21 legacy artifact/request pins plus 8 legacy composed pins** are unchanged; current inventory is **23 artifact/request pins plus 9 composed pins**. No-longevity exact bytes and vocabulary are preserved.
- `git diff --check` is clean, with **160 local link targets and 0 missing** and **0 whitespace issues**. The secrets scan had only descriptive `ANALYSIS_KIND` and `PREFIX` false positives; **no credentials** were found.
- Release-candidate re-audit is **GO after the inclusive D4/D5 late-life lower-bound fix**, with **49 native tests** and **5/5 targeted closure probes**.

Historical Wave 24 full-suite and hub-verification results above remain historical and are not Wave 25 results. No biological validation, survival/lifespan/healthspan/resilience benefit, rejuvenation, ordinary-aging reversal, safety, clinical efficacy/readiness, or intervention authorization is added by this documentation.

## Wave 26 — exact-byte regenerative-repair empirical safety-ledger integration

### Native identity and domain keys

The adapter reparses only `baseevidence-regenerative-repair-empirical/1` with the native exact `Decimal`/integer parsers and accepts only the native analysis `offline_deterministic_regenerative_repair_independent_unit_evidence_accounting` and native `scope_key` `regenerative_repair_empirical`. Its input remains `baseevidence-regenerative-repair-empirical-input/1`. The native minimum report, empty synthetic demo, and adapter make no biological, clinical, safety, efficacy, readiness, regeneration, durability, or authorization claim. The request scope is a declared-unverified label with `scope_authenticated=false` and biological validation status `not_established_by_this_tool`. The native maximum positive claim is exactly `eligible_for_scoped_human_review`.

All seven native domain identities are requestable independently and remain in native D1-D7 order in the composed contribution:

| Native code | Ledger domain |
| --- | --- |
| D1 | `regenerative_repair_empirical.macroscopic_wound_closure_and_epithelial_coverage` |
| D2 | `regenerative_repair_empirical.reepithelialization_and_tissue_architecture` |
| D3 | `regenerative_repair_empirical.appendage_neogenesis_and_patterning` |
| D4 | `regenerative_repair_empirical.vascular_and_neural_integration` |
| D5 | `regenerative_repair_empirical.tissue_specific_function_and_mechanical_competence` |
| D6 | `regenerative_repair_empirical.scar_fibrosis_contracture_and_adverse_remodeling` |
| D7 | `regenerative_repair_empirical.post_withdrawal_repair_durability_and_reinjury_response` |

An exact-byte source pin, matching scope, schema/length/frontier checks, and native registry/report structure are validated once per source via `SourcePlan` ingress without calling the native `_build_report` rebuild, any public assessor, simulator, or calibrator. Native report bytes remain unchanged.

### Bounded selector contract and whole-occurrence semantics

Seventy-three explicit selectors are read only on regenerative-repair empirical requirements; canonical requests retain them as exact unique lists. Source-level population/design/tissue/intervention selectors are additionally bound uniformly to every native occurrence of the source domain while occurrence-specific selectors are matched through whole-occurrence identifier sets and occurrence-specific JSON Pointer overrides. Each native observation, adverse-record, and terminal-disposition occurrence binds its exact domain, population/design, tissue/site, wound/region, intervention/control/comparison, independent unit/component/allocation, cohort/stratum, endpoint/modality/batch/QC/reference, time horizon, survival/terminal disposition, support/withdrawal/implant lifecycle, provenance/scope flags, and post-withdrawal mirror references.

| Selector family | Exact request keys |
| --- | --- |
| Population, design, tissue, and intervention | `model_class_ids`, `design_class_ids`, `species_ids`, `taxonomic_class_ids`, `target_tissue_ids`, `target_region_ids`, `intervention_ids`, `formulation_ids`, `implant_state_ids`, `implant_ids`, `implant_removal_event_ids` |
| Cohort, stratum, arm, and allocation | `stratum_ids`, `sex_ids`, `age_or_stage_ids`, `anatomical_site_ids`, `arm_ids`, `arm_role_ids`, `control_kind_ids`, `design_mode_ids`, `assignment_component_ids`, `injury_component_ids`, `parent_allocation_ids`, `cohort_kind_ids`, `exposure_allocation_class_ids`, `cage_ids`, `litter_ids`, `housing_ids`, `operator_ids`, `injury_run_ids` |
| Independent unit, wound, region, and terminal disposition | `unit_ids`, `site_ids`, `pair_ids`, `spatial_target_ids`, `wound_boundary_ids`, `technical_artifact_kind_ids`, `organism_disposition_ids`, `wound_disposition_ids`, `disposition_category_ids`, `disposition_event_time_ids` |
| Endpoint, assay, modality, batch, and QC | `requirement_ids`, `role_ids`, `collection_mode_ids`, `mechanical_endpoint_kind_ids`, `assay_ids`, `assay_kind_ids`, `measurement_target_ids`, `assay_spatial_target_ids`, `qc_profile_ids`, `qc_ids`, `assay_batch_ids`, `imaging_batch_ids`, `pathology_batch_ids`, `mechanics_batch_ids`, `observation_ids`, `adverse_ids`, `adverse_outcome_ids` |
| Time, durability, lifecycle, and mirrors | `phase_ids`, `timepoint_ids`, `durability_status_ids`, `challenge_kind_ids`, `withdrawal_event_ids`, `support_ids`, `persistent_phase_ids`, `reinjury_challenge_ids`, `mirrors_requirement_ids`, `mirrors_assay_ids`, `mirrors_qc_ids`, `mirrors_observation_ids`, `mirrors_adverse_ids` |
| Provenance, scope flags, and analysis set | `provenance_kind_ids`, `flag_ids`, `analysis_inclusion_status_ids`, `analysis_status_ids` |

Coverage applies the whole-occurrence field conjunction before deduplicated union. Every requested ID class must co-occur in the same native observation, adverse-record, or terminal-disposition occurrence; registries and sources are never joined across occurrences. Sharing an organism, wound, arm, sex, age, dose, stratum, phase, time, cohort, terminal cohort, control, support, withdrawal/durability mirror, batch, or QC record cannot substitute for whole-occurrence co-occurrence. Population selectors separate `animal`/`animal_in_vivo`, `human`/`human_observational`, `human`/`human_interventional`, and native `ex_vivo_construct` design classes; unsupported populations or selector values fail closed. Selectors that are missing, unknown, duplicate, unbounded, from the wrong domain, or mismatched across records/sources block the domain rather than best-effort passing.

Observation, adverse-record, and terminal-disposition occurrences bind their same-context disposition IDs/categories/event times; terminal dispositions additionally bind withdrawal, support, persistent-phase, implant-removal, reinjury, and context-scoped mirror IDs plus disposition/withdrawal/reinjury timepoints. Terminal mirrors never import a domain-global union: requirement mirrors require the same arm/stratum and compatible cohort; assay/QC/observation/adverse mirrors require the same organism/wound-site scope and mirror time horizon within that domain, preserving pointer attribution to the real target mirror record. Native observation, adverse, and terminal-disposition occurrences are retained once per native occurrence with exact identifier ID lists, a domain-level JSON Pointer table, and sparse occurrence-specific pointer overrides so repeated values such as analysis status, inclusion status, role, provenance, flags, and disposition categories point to the actual selected occurrence rather than the first record carrying that value. The composed coverage expands only requested IDs into per-ID statuses with exact pointers and whole-occurrence identity. Native synthetic, derived/model/QC-only, unknown, conflicting, unevaluable, insufficient, competing, not-assessed, N/A, observed-zero, negative, bounded LOD/LOQ, and measured adverse-present states remain distinct. Missing or all-N/A analysis sets and zero adverse denominators are never zero evidence or complete coverage. Raw native observation and assay records remain source evidence, never ledger empirical provenance.

### Claims, nonclaims, and resource limits

- Research completeness is at most `eligible_for_scoped_human_review`; biological/clinical claims always remain `blocked_biological_or_clinical_nonclaim/false`. All readiness, clinical, efficacy, safety, and authorization flags remain false.
- No benefit, harm, regeneration, scar, functional, durability, clinical, or safety inference is made from zero, negative, bounded, measured-present adverse, or missing outcomes. Native domains D1-D7 remain separate; no independent-unit/wound/arm/sex/age/dose/stratum/time/survivor/withdrawal/control/durability-mirror or cross-source stitching is performed.
- Selector/work ceilings added: `regenerative_candidate_scopes=1,000,000`, `regenerative_selector_occurrences=1,000,000`, `regenerative_selector_gap_work=8,000,000`, `regenerative_adapter_status_records=1,000,000`, `regenerative_adapter_status_work=8,000,000`, and `regenerative_adapter_serialized_lower_bound_bytes=32,000,000`. An earliest raw lifecycle-item cap `MAX_REGENERATIVE_RAW_LIFECYCLE_ITEMS=512` and raw lifecycle replication-work cap `MAX_REGENERATIVE_RAW_LIFECYCLE_REPLICATION_WORK=200,000` (raw lifecycle item count × raw observation/adverse/disposition/requirement count plus seven-domain terminal organism/wound-disposition × wound-site replication amplification) reject oversized raw support/withdrawal/implant lifecycle registries before native validation, domain planning, context construction, or occurrence expansion, and support/withdrawal lookup is O(1) through precomputed indexes. Source preflight rejects before occurrence/status materialization when any of these per-source category caps is exceeded: `source_bytes=64,000,000`, `json_nodes=2,000,000`, `json_nesting=128`, `json_string_bytes=32,000,000`, `candidate_scopes=1,000,000`, `occurrences=1,000,000`, `comparisons=4,000,000`, `unit_components=1,000,000`, `sites_wounds=1,000,000`, `cohorts_strata=1,000,000`, `modality_batch_qc=2,000,000`, `schedules_terminal=2,000,000`, `support_withdrawal_episodes=1,000,000`, `mirrors=1,000,000`, `analysis_denominators=2,000,000`, `preflight_status_records=1,000,000`, and `preflight_status_work=8,000,000`. The source preflight serialized charge is a strict non-underestimating calculation matching final `ensure_ascii=True` escaping, two-space indentation, separators, newlines, and all context replication, plus a `512,000`-byte report-scaffolding margin. Before coverage expansion, compose builds a lightweight coverage analysis (no context copies or heavy status materialization) and computes the exact serialized size of the entire report: every materialized/adapted source (legacy or regenerative), compatibility/readiness/limitations/composition scaffold, complete coverage records including echoed requirements, missing maps, gap IDs, blocking reasons, and exact status/context bytes per claim × occurrence × selected unit; conflicts reuse the same exact status-list/context sizing so deep-copied contexts cannot be dropped; claims and resource-usage self-accounting. The exact projected total is checked against the 32,000,000-byte ceiling and reported through `regenerative_projected_coverage_bytes` (exact coverage-section bytes) and `regenerative_projected_serialized_output_bytes` (exact full-report bytes); the final encoder check remains defense in depth. Aggregate preflight sums the same categories plus source bytes, JSON nodes/strings, maximum nesting, candidate scopes, status/work, and strict serialized source bound across regenerative sources before materialization. The generic request 4,000,000-byte, source 64,000,000-byte, aggregate 128,000,000-byte, 16-report, 32-claim, 64-requirements-per-claim, 256-total-requirements, 256-ID/array, 128-nesting, and 32,000,000-byte composed-output caps remain unchanged. Malformed source/request structures and native validator type/shape failures are normalized to clean `ValueError`/CLI exit 2 failures without tracebacks or stdout.
- Native validation, pointers, occurrence planning, and category counts are cached once per source before any occurrence context or status is materialized. The serialized byte charge is a conservative lower bound from exact native-record sizes, repeated context serialization, and minimum status overhead; it is verified again during materialization to prevent count drift. The composed report mirrors native/regenerative resource usage, including the preflight status/work/lower-bound counters and the compact identifier-pointer representation.
- Encoding preserves native exact decimal lexemes and strict-finite UTF-8 JSON whenever regenerative repair participates; exact preflight sizing uses the same strict JSON string escaping and indentation rules as the final encoder. Legacy reports, legacy exact bytes, and legacy pins are unchanged, and no-regenerative outputs contain no regenerative-repair vocabulary.

### Committed synthetic example and pin boundary

`examples/cross_model_safety_ledger/regenerative_repair_empirical.json` is generated from `examples/regenerative_repair_empirical_demo.json` by `assess-regenerative-repair-evidence`. The visibly synthetic, empty, failing ledger request `examples/regenerative_repair_empirical_ledger_demo.json` references that artifact and requests all seven domains for both claim kinds with claim-none semantics. Composition yields `blocked_missing/false` for research completeness, `blocked_biological_or_clinical_nonclaim/false` for biological/clinical claims, all coverage `blocked_missing`, and all readiness flags false.

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| `regenerative_repair_empirical.json` | 59541 | `b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4` |
| `examples/regenerative_repair_empirical_ledger_demo.json` | 2795 | `d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a` |
| deterministic composed request stdout; no composed file is committed | 277957 | `d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e` |

The focused Wave 26 adversarial suite covers native complete TEST-ONLY animal, observational-human, and interventional-human contributions through the ledger, all selector families positive/unknown/duplicate/wrong-domain paths, exact hashes/bytes, strict-finite JSON, stdout/file equality and append-only no-clobber through the existing ledger CLI, repeated-process `PYTHONHASHSEED=0/1` and recursive request/native-input reordering replay, early raw-lifecycle-cap rejection without native validation/planning, 32-claim expansion projection rejection before coverage expansion, non-ASCII/deep exact serialized-size parity and non-underestimation, malformed top-level/field-type clean failures, observation/adverse/terminal whole-occurrence conjunction and pointer-attribution regressions, preflight/aggregate cap rejection before status materialization, exact full-coverage-record/report projection and mixed legacy+regenerative source accounting before encoding, raw lifecycle replication-work rejection before validation/context construction, terminal mirror arm/stratum/cohort/organism/site context scoping positive/negative matrices, synthetic/unknown/conflicting/observed-zero/negative/bounded/adverse-present states, post-removal and persistent implant/support observations, paired wounds, mirror selectors, duplicate/missing/relabelled/malformed artifacts, wrong schema/hash/request pins, truncation, deep/oversize input, NaN/Infinity rejection, zero/all-N/A denominator handling, and cross-record/cross-source borrowing refusal. Every pre-Wave-26 artifact/request/composed pin remains byte-exact. Wave 26 release documentation updates package version `0.9.8`, README, NEXT, REPORT, the application guide, and the native/ledger guides; no commit, tag, push, branch mutation, or sibling-repository edit is performed.

### Complete TEST-ONLY replay references (not committed biological examples)

These generated fixtures are invented test records with declared
measured-looking labels, not datasets, biological results, or committed large
reports:

| TEST-ONLY fixture | Native artifact bytes / SHA-256 | Composed stdout bytes / SHA-256 |
| --- | --- | --- |
| Animal | 3,416,870 / `556115510e3f88f4f5a4711995a3011d6c603cdf5ebf756c50ee5997e346acd2` | 29,724,204 / `ecda573def01da98c4776d3fdb0c5f5ab199dee11fd8a88c097efd67243713b4` |
| Observational human | 3,156,612 / `2412799e928a866a2b1bb603cdb7248eef7296d0cfef5d959ef352c4424e3ad8` | 25,158,548 / `70e6879df46a852948d0d3b4dbf6d5b6bd868150d1f6bdcce1c29b718374075b` |
| Interventional human | 3,156,617 / `07bec86e2d7f90a1d94d2cf8011de7c71484447323bfee7714e0a2f319a86120` | 25,162,253 / `eef349e786665d30cf01acb57c296ff439ed62aa62f28989f3bb907276209656` |

All **23 pre-Wave26 artifact/request pins plus 9 pre-Wave26 composed pins** remain
byte-exact; the current inventory is **25 artifact/request pins plus 10 composed
pins**. The empty synthetic demo pins are recorded above; no composed file is
committed. The Wave 26 release-candidate documentation records package version
`0.9.8`.

### Wave 26 independent audits and final verification — GO

- Native scientific audit: **GO**.
- Native semantic audit: **GO**.
- Native security audit: **GO**.
- Ledger semantic audit: **final GO**.
- Ledger security audit: **final GO**.

Focused commands are:

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_regenerative_repair_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_wave26_regenerative_repair_ledger -v
PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v
uvx ruff check src tests scripts
python3 -B scripts/verify_hub.py
```

Observed Wave 26 verification snapshot: **83/83 native tests** (38.670s), **26/26 Wave 26
ledger tests** (83.228s), **153/153 full ledger tests** (289.314s), and
**1,386/1,386 `verify_hub.py` tests OK**, `tests_ok:true` (test **1636.709s**;
wall **1641.392s**); **13 modalities**, **20 receipts**, **2 vectors**, and **web
bundle OK**. `uvx ruff check src tests scripts` passed; demo artifact/request/composed
pins match exactly; all **23 pre-Wave26 artifact/request pins plus 9 pre-Wave26
composed pins** remain byte-exact (inventory **25 plus 10**); changed-doc links
have **0 missing**; `git diff --check` is clean.

The committed synthetic research/biological claims remain `blocked_missing` /
`blocked_biological_or_clinical_nonclaim`, all readiness flags stay false, and no
regeneration proof, biological validation, clinical/translational claim,
ARRIVE 2.0/SYRCLE/WRAHPS certification, or safety/efficacy conclusion is made.

## Wave 27 — exact-byte combination-interaction empirical safety-ledger integration

### Native identity and domain keys

The adapter reparses only `baseevidence-combination-interaction-empirical/1` with
the native exact `Decimal`/integer parsers and accepts only analysis kind
`offline_deterministic_combination_interaction_independent_unit_evidence_accounting`
and scope key `combination_interaction_empirical`. Its input remains
`baseevidence-combination-interaction-empirical-input/1`. The native minimum
report, empty synthetic demo, and adapter make no biological, clinical, safety,
efficacy, interaction, synergy/additivity/antagonism, DDI, PK, readiness, or
treatment-recommendation claim. The request scope is a declared-unverified label
with `scope_authenticated=false` and biological validation status
`not_established_by_this_tool`. The native maximum positive claim is exactly
`eligible_for_scoped_human_review`; all biological/clinical/claim flags remain
false.

All five native domain identities are requestable independently and remain
ordered and noncompensating in the composed contribution:

| Native code | Ledger domain |
| --- | --- |
| D1 | `combination_interaction_empirical.component_resolved_design_allocation_and_exposure_attribution` |
| D2 | `combination_interaction_empirical.component_specific_pharmacology_and_overlap_exposure` |
| D3 | `combination_interaction_empirical.genomic_instability_clonal_expansion_and_neoplasia` |
| D4 | `combination_interaction_empirical.multi_system_adverse_outcomes_and_functional_harm` |
| D5 | `combination_interaction_empirical.post_cessation_resolution_rechallenge_and_late_onset_surveillance` |

An exact-byte source pin, matching scope, schema/length/frontier checks, and
native registry/report structure are validated once per source via `SourcePlan`
ingress without calling the native `_build_report` rebuild, any public
assessor, simulator, or calibrator. Native report bytes remain aligned with the
current H4-regenerated example artifact.

### Bounded selector contract and whole-occurrence semantics

Sixty-one explicit selectors are read only on combination-interaction empirical
requirements; canonical requests retain them as exact unique lists. Seven
source-level selectors (`model_class_ids`, `design_class_ids`, `species_ids`,
`taxonomic_class_ids`, `model_ids`, `population_ids`, `regimen_ids`) bind the
source population/design/regimen identity, and fifty-four occurrence-level
selectors cover the rest:

| Selector family | Exact request keys |
| --- | --- |
| Source population, design, and regimen | `model_class_ids`, `design_class_ids`, `species_ids`, `taxonomic_class_ids`, `model_ids`, `population_ids`, `regimen_ids` |
| Components, controls, arms, strata, cohorts, and units | `component_ids`, `component_set_ids`, `control_kind_ids`, `arm_role_ids`, `arm_ids`, `component_key_ids`, `stratum_ids`, `cohort_ids`, `assignment_component_ids`, `unit_ids` |
| Requirements, roles, assays, measurement, matrix, QC, and provenance | `requirement_ids`, `role_ids`, `assay_ids`, `endpoint_kind_ids`, `measurement_class_ids`, `matrix_ids`, `compartment_ids`, `qc_profile_ids`, `qc_ids`, `qc_component_ids`, `organ_tissue_ids`, `technical_artifact_kind_ids`, `provenance_kind_ids` |
| Observations, adverse/harm, risk, schedules, doses, and exposure intervals | `observation_ids`, `observation_status_ids`, `detection_status_ids`, `adverse_ids`, `adverse_category_ids`, `adverse_occurrence_kind_ids`, `adverse_endpoint_role_ids`, `harm_outcome_ids`, `adverse_outcome_status_ids`, `risk_context_ids`, `ascertainment_window_ids`, `phase_ids`, `timepoint_ids`, `terminal_timepoint_ids`, `exposure_interval_ids`, `dose_ids`, `dose_unit_ids`, `route_ids`, `native_unit_ids` |
| Cessation, persistence, rechallenge, and terminal/mirror context | `cessation_event_ids`, `persistence_state_ids`, `rechallenge_evidence_role_ids`, `cessation_timepoint_ids`, `rechallenge_timepoint_ids`, `exposure_state_ids`, `activity_cessation_state_ids`, `edit_persistence_state_ids`, `downstream_persistence_state_ids`, `terminal_disposition_ids`, `terminal_disposition_mirror_ids`, `post_discontinuation_mirror_ids` |

Coverage applies the whole-occurrence field conjunction before deduplicated
union. Every requested ID class must co-occur in the same native observation,
adverse-record, or D5 terminal-disposition mirror occurrence; registries and
sources are never joined across occurrences. Exactly two components keep
component-member contexts distinct from exact A/B/AB/control regimen contexts:
requesting both component member IDs does not select AB — the exact
`component_set_ids` selector is required. Control arms use exact `none` component
sets and typed control kinds; component IDs, doses, routes, units, exposure
intervals, arms, strata, cohorts, units, requirements, assays, QC records,
timepoints, mirrors, and sources cannot be stitched into coverage. Derived
dose/exposure-interval IDs are namespaced by exact source digest in their
context-ID preimage, so a whitespace-repinned source produces disjoint derived
IDs rather than aliasing identical logical contexts. Observation, adverse, and
D5 terminal/mirror occurrences retain exact whole-occurrence identifier IDs,
domain pointer tables, and occurrence-specific pointer overrides; mirrors and
persistent context-only rechallenge records remain inventoried as context only
and never promote scheduled measured coverage.

The focused Wave 27 ledger suite covers complete TEST-ONLY animal, observational-
human, and interventional-human coverage and projection; positive/unknown/
duplicate/conflicting/wrong-domain/scope-mismatch paths; whole-occurrence
anti-stitching, exact component-set/control semantics, pointer overrides, and D5
mirror conjunctions; persistent context-only and native-valid `rechallenge=None`
blocked without a crash; missing/negative/observed-zero/below-LOD/adverse states;
registry backfill, QC-only, unselected, unexpected, baseline-prevalent, and
competing-terminal retention; native provenance assertions; strict symbolic
size/Unicode/Decimal parity with recursive reorder and cross-hash-seed replay;
constructor-free exact/minus-one cap checks; raw and aggregate preflight caps;
exact 10-requirement lightweight projection counts before full coverage
expansion; exact `combination_projected_coverage_bytes` and
`combination_projected_serialized_output_bytes`; mixed legacy plus combination
byte-exact replay; and atomic no-clobber/race/dangling-symlink/malformed CLI
behavior.

### Claims, nonclaims, and resource limits

- Research completeness is at most `eligible_for_scoped_human_review`;
  biological/clinical claims always remain
  `blocked_biological_or_clinical_nonclaim/false`. All readiness, clinical,
  efficacy, safety, interaction, synergy/additivity/antagonism, DDI, PK, and
  authorization flags remain false.
- No benefit, harm, interaction, synergy, safety, efficacy, or readiness
  inference is made from zero, negative, bounded, measured-present adverse,
  unknown, or missing outcomes. Unknown/null stays distinct from observed zero.
  The 14 native combination nonclaim codes (`not_recommendation_or_authority`,
  `no_interaction_or_synergy_estimate`, `no_named_compound_claims`,
  `component_attribution_floor`, `negative_results_retained`,
  `negative_genotoxicity_not_safety`, `unknown_null_not_zero`,
  `no_cross_context_transfer`, `no_proxy_substitution`,
  `declared_provenance_unverified`, `scoped_review_only`,
  `persistent_exposure_not_cessation`, `persistent_controls_not_na`,
  `independent_unit_floor_not_power`) are added to `readiness.nonclaim_codes`
  and `nonclaims` whenever a combination source participates.
- Selector/work ceilings: `combination_candidate_scopes=1,000,000`,
  `combination_selector_occurrences=1,000,000`,
  `combination_selector_gap_work=8,000,000`,
  `combination_adapter_status_records=1,000,000`,
  `combination_adapter_status_work=8,000,000`, and
  `combination_adapter_serialized_lower_bound_bytes=32,000,000`. Source preflight
  enforces `source_bytes=64,000,000`, `json_nodes=1,000,000`,
  `json_nesting=128`, `json_string_bytes=32,000,000`, raw registry items
  600,000, raw structural work 8,000,000, `occurrences=1,000,000`,
  `comparisons=4,000,000`, `unit_components=1,000,000`,
  `arms_strata=1,000,000`, `requirements_schedules=2,000,000`,
  `assay_qc=2,000,000`, `observations_adverse=2,000,000`,
  `mirrors=1,000,000`, and a `512,000`-byte serialization margin before
  occurrence/status materialization. Aggregate preflight sums each category,
  status record/work, and serialized lower bound across sources against the
  distinct complete caps (nesting as max); exact-sum acceptance and minus-one
  rejection occur before final domain materialization.
- Constructor-free cap paths are verified at the exact boundary and minus one:
  cap failures occur before score/status/source result construction and before
  status/context materialization. Encoding preserves native exact decimal
  lexemes and strict-finite UTF-8 canonical JSON whenever combination
  participates; symbolic size matches Python `ensure_ascii=True` escaping,
  Unicode, deep nesting, and exact Decimal lexemes. Legacy reports, legacy exact
  bytes, and legacy pins are unchanged, and no-combination outputs contain no
  combination-adapter vocabulary.

### Current in-tree synthetic example and pin boundary

`examples/cross_model_safety_ledger/combination_interaction_empirical.json` is
generated from `examples/combination_interaction_empirical_demo.json` by
`assess-combination-interaction-evidence`. The visibly synthetic, empty, failing
ledger request `examples/combination_interaction_empirical_ledger_demo.json`
references that artifact and requests all five domains for both claim kinds with
claim-none semantics. Composition yields `blocked_missing/false` for research
completeness, `blocked_biological_or_clinical_nonclaim/false` for
biological/clinical claims, all coverage requirements `blocked_missing`, and all
readiness flags false.

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/combination_interaction_empirical_demo.json` | 10,697 | `af2aeb57c78d624a1522663dff53fa39f6993f24825d541d693d79bb6db36b91` |
| `combination_interaction_empirical.json` | 39,365 | `caa28a358b7e4b206e17125b4da3741efa9af2aa46c241bbfb7359ea4a5eea0b` |
| `examples/combination_interaction_empirical_ledger_demo.json` | 2,503 | `7c9b1d067f0dd81d1ff34f15c624d684ef8aa616148a07461542098967ee362e` |
| Deterministic composed request stdout; no composed file is committed | 200,612 | `ded62d6daa7eb7f948f18fda1b4341d80a22412832a077ed413be5ade06ab879` |

*(H4 remediation note: `combination_interaction_empirical.json` and `combination_interaction_empirical_ledger_demo.json` were regenerated after structural `evidence_ledger` / `evidence_gates` separation remediation; composed `/1` output shifted accordingly while all Wave 11–26 and Wave 29 pins remain untouched.)*

All **25 pre-Wave27 artifact/request pins plus 10 pre-Wave27 composed pins**
remain byte-exact under mixed legacy plus combination replay and reordering; the
current inventory is **27 artifact/request pins plus 11 composed pins**. The
current in-tree demo/request are visibly SYNTHETIC TEST-ONLY empty/failing; complete
measured-looking fixtures are invented TEST-ONLY test inputs, not datasets,
biological results, or large in-tree reports. Exa-assisted source discovery
reviewed **135 sources across three focused research passes**; claims are
grounded in the primary FDA/EMA/ICH and peer-reviewed methodology sources listed
in [`COMBINATION_INTERACTION_EMPIRICAL.md`](COMBINATION_INTERACTION_EMPIRICAL.md),
not search-result authority or owner independent review.

### Focused commands, audits, and verification

Focused commands are:

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_combination_interaction_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_wave27_combination_interaction_ledger -v
PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v
uvx ruff check --no-cache src/baseevidence/combination_interaction_empirical.py \
  tests/test_combination_interaction_empirical.py src/baseevidence/cli.py
```

Observed Wave 27 baseline suites covered **41/41 native tests**, **21/21 Wave 27 ledger
tests**, **153/153 existing full ledger tests**, and focused Ruff clean, with
independent replay `run_count=8` cross-seed exact (`PYTHONHASHSEED` + recursive reorder),
CLI no-clobber/race/dangling/malformed checks passing (`exit 2`, empty stdout),
and all **25/25 artifact/request** and **10/10 composed** legacy pins unchanged.
Under Wave 27–29 H4 remediation, regenerated pins are: native
**39,365** bytes SHA-256 `caa28a35...`, request **2,503** bytes SHA-256 `7c9b1d06...`,
and composed `/1` stdout **200,612** bytes SHA-256 `ded62d6d...`.

This is agent-run research accounting only, with no real measured dataset,
wet-lab work, owner independent source review, biological validation, clinical
result, or treatment recommendation.

## Wave 28 — genomic-instability/oncogenic empirical adapter

The separate Wave 28 adapter composes
`examples/cross_model_safety_ledger/genomic_instability_oncogenic_empirical.json`
from the visibly synthetic Wave 28 demo. The native guide is
[`GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md`](GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md).
It exposes six ordered noncompensating domains D1–D6 and never invokes the
public native assessor, a simulator, or a calibrator; at ledger ingress,
a single-pass `SourcePlan` (`verify_emitted_report_v1`) validates each source
structurally once without live `_build_report` re-execution (`composer.py`
retains the frozen compatibility flag `empirical_assessments_recomputed_for_native_validation: true`
for pin parity). Its native
adapter never emits a mutation rate, effect estimate, risk score, causal
attribution, oncogenic-safety conclusion, clinical claim, or treatment
recommendation, and all biological/clinical/readiness flags remain false.

```sh
basehub compose-safety-evidence-ledger \
  --request examples/genomic_instability_oncogenic_empirical_ledger_demo.json [--out <PATH>]
```

### Source bytes, selectors, and whole-occurrence conjunction

The adapter requires the exact byte-pinned source and validates its expected
byte count and SHA-256 through the common bounded reader before ingress planning.
It uses **100 exact selectors (`GENOMIC_SELECTOR_KINDS`, including 16
source-level `GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS` and 84 occurrence-level
selectors)**:

| Binding scope | Selector group | Exact request keys |
| --- | --- | --- |
| Source-level (16) | `GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS` | `model_class_ids`, `design_class_ids`, `species_ids`, `taxonomic_class_ids`, `model_ids`, `branch_ids`, `population_ids`, `unit_kind_ids`, `tissue_or_organ_ids`, `exposure_ids`, `exposure_version_ids`, `product_mode_ids`, `editing_modality_ids`, `target_locus_ids`, `exposure_component_ids`, `exposure_component_type_ids` |
| Occurrence-level (84) | Design, arm, cohort, allocation, unit, organ, time origin | `arm_ids`, `arm_role_ids`, `control_kind_ids`, `allocation_basis_ids`, `stratum_ids`, `cohort_ids`, `site_ids`, `assignment_component_ids`, `assignment_component_kind_ids`, `unit_ids`, `organ_tissue_ids`, `time_origin_ids` |
| Occurrence-level (84) | Requirements, domains, assays, matrices, QC, technical artifacts, provenance | `requirement_ids`, `role_ids`, `domain_ids`, `assay_ids`, `endpoint_kind_ids`, `measurement_class_ids`, `measurement_kind_ids`, `matrix_ids`, `method_class_ids`, `measurement_target_ids`, `assay_scope_ids`, `cellular_resolution_ids`, `taxonomy_system_ids`, `qc_profile_ids`, `qc_ids`, `qc_component_ids`, `qc_status_ids`, `native_unit_ids`, `technical_artifact_kind_ids`, `provenance_kind_ids` |
| Occurrence-level (84) | Observations, phases, cessation, persistence, structural/lesion/off-target events, loci/clones/lineages | `observation_ids`, `observation_status_ids`, `detection_status_ids`, `phase_ids`, `timepoint_ids`, `cessation_event_ids`, `cessation_status_ids`, `persistence_state_ids`, `activity_state_ids`, `clone_persistence_state_ids`, `lesion_persistence_state_ids`, `cessation_timepoint_ids`, `late_surveillance_timepoint_ids`, `post_discontinuation_timepoint_ids`, `structural_event_class_ids`, `structural_measurement_basis_ids`, `event_ids`, `lesion_class_ids`, `mutation_class_ids`, `lesion_origin_ids`, `measurement_basis_ids`, `nomination_level_ids`, `confirmation_status_ids`, `locus_ids`, `off_target_locus_ids`, `off_target_observation_ids`, `region_ids`, `clone_ids`, `lineage_ids`, `clone_identity_basis_ids`, `clone_edited_state_ids`, `clone_role_ids`, `selection_scope_ids` |
| Occurrence-level (84) | Pathology, baseline/temporality, ascertainment, genome build, late risk, terminals & mirrors | `lesion_behaviour_ids`, `lesion_relation_ids`, `pathology_confirmation_status_ids`, `organism_incidence_status_ids`, `disease_temporality_ids`, `baseline_prevalence_status_ids`, `baseline_origin_status_ids`, `persistence_evidence_basis_ids`, `ascertainment_source_ids`, `genome_build_ids`, `reference_accession_ids`, `late_event_type_ids`, `late_unit_risk_status_ids`, `late_unit_risk_bucket_status_ids`, `index_linkage_status_ids`, `terminal_disposition_ids`, `terminal_disposition_mirror_ids`, `post_discontinuation_mirror_ids`, `late_risk_set_ids` |

Note that `late_unit_risk_bucket_status_ids` is the derived arm-level late-risk
bucket selector distinct from observation `late_unit_risk_status_ids`, and `matrix_ids`
is shared across `organismal_exposure`, `immune_pathology`, `combination_interaction`,
`genomic_instability_oncogenic`, and `delivery_cell_coverage`. Every requested selector must co-occur within one native observation occurrence
or one D6 terminal/post-discontinuation context mirror before deduplicated
union. Registries, other occurrences, units, arms, strata, tissues, assays,
times, clones, lesions, pathology records, terminals, mirrors, and sources are
never stitched into coverage; a missing conjunction member blocks with a
`genomic_instability_oncogenic_joint_occurrence_gap`. Source-level selectors use
report identity only where the native schema explicitly exposes that identity.

Derived identifiers are namespaced by the exact source digest, including
synthetic lineage IDs, late risk-set IDs, terminal and post-discontinuation
mirror IDs, and D6 mirror occurrence IDs. Two byte-identical sources still
validate separately; two sources with different bytes cannot collide on derived
IDs.

### State visibility, mirrors, and backfill

Coverage and identifier records expose both native state and coverage state:
`native_empirical_status`, `coverage_eligible`, `coverage_status`,
`native_blocking_codes`/`native_blocking_reasons`, `native_status_reason`, and
sorted `coverage_ineligibility_codes`. Measured positive, negative,
observed-zero, below-LOD, below-LOQ, and assessed declarations remain distinct
from missing, unknown, not-assessed, unevaluable, conflicting, synthetic,
derived, model-only, proxy-only, QC-only, inferred, insufficient, and
context-only states. Positive measured outcomes are eligible measured evidence,
not safety or risk conclusions. Every occurrence carries its full native
occurrence context and scope snapshot.

D6 terminal and post-discontinuation mirrors are `occurrence_origin:
"native_genomic_d6_mirror"` with `status: "measured_context_only_genomic_mirror"`
and `coverage_eligible: false`; they are occurrence-local context only and
never substitute for eligible D5/D6 measured coverage. Context-only mirror
records do not poison an otherwise eligible occurrence.

Registry declarations without an eligible native observation are retained as
`native_registry_backfill` statuses with `status: "not_assessed"` and explicit
codes (for example `genomic_assay_qc_only_not_measurement`,
`genomic_assay_no_measurement_observation`, `genomic_qc_only_not_measurement`,
`genomic_unit_id_not_observed`, and per-identifier `*_not_observed` codes).
QC-only assays/records, unobserved units, and declared but unmeasured loci,
organs, regions, clones, and pathology identifiers therefore remain visible as
inventory gaps, not measured coverage, zero, or absence. A request whose
selected IDs are all such backfills reports `coverage_status: "not_assessed"`
rather than measured complete.

### Source and aggregate preflight, symbolic sizing, and output projection

Before native validation the adapter bounds raw source bytes, JSON nodes,
nesting, string bytes, registry item counts (600,000), and raw structural work
(8,000,000). It then charges native budget categories before occurrence/status
materialization: candidate scopes, occurrences, required comparisons, clone and
lesion work, unit/assignment counts, arms/strata, requirements/schedules,
assay/QC, observations, and mirrors (for example 1,000,000 occurrences,
4,000,000 comparisons, 2,000,000 clone/lesion/requirements/assay-QC limits,
1,000,000 units/assignments and mirrors, 600,000 raw registry items). Early
status records and status work are charged before status materialization, with
1,000,000 status records and 8,000,000 status-work limits.

The adapter computes an exact non-underestimating serialized lower bound for the
complete projected source result, including full coverage records, nested
native contexts, conflicts, mirrors, and self-accounting, using the same
strict canonical sizing rules as encoding (sorted keys, UTF-8/Unicode escaping,
exact Decimal lexemes). It converges the symbolic bound with a 512,000-byte
margin and rejects a bound above the 32,000,000-byte composed-output cap before
occurrence/status materialization. Source preflight sums each category, status
record/work, and serialized lower bound across sources against distinct complete
aggregate caps (64,000,000 source bytes, 1,000,000 status records, 8,000,000
status work, 32,000,000 serialized lower bound; nesting as max), with exact-sum
acceptance and minus-one rejection tests. Output projection counts for selector
occurrences, status records, and identifier records are checked against the
preflight plan.

Resolved coverage records are charged during materialization against the same
distinct output and selector/work caps; output encoding enforces the composed
32,000,000-byte bound and exact projection counts. Constructor-free cap checks
fail before materializing status/context/report structures.

### No-clobber, replay, pins, and legacy isolation

Composition accepts only byte-exact sources, sorts deterministic output, and
supports recursive input reordering and hash-seed replay. `--out` uses the
common append-only exclusive writer: a same-directory temporary file, fsync,
exclusive hard link without replacement, and cleanup of an unpublished inode on
failure; existing files, dangling symlinks, and race winners are never
overwritten, and malformed/refused inputs exit 2 without partial stdout.
`stdout` bytes equal `--out` bytes, and mixed legacy plus Wave 28 requests replay
byte-exactly. Requests without genomic-instability sources produce no genomic
adapter vocabulary (no legacy vocabulary leakage), and all pre-Wave 28 pins
remain byte-exact.

Current inventory is **29 artifact/request pins** (25 pre-Wave27 + 2 Wave27 + 2
Wave28) and **12 composed pins** (10 pre-Wave27 + 1 Wave27 + 1 Wave28). All 27
pre-Wave28 artifact/request pins and 11 pre-Wave28 composed pins remain
byte-exact. Exact Wave 28 pins:

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| Input `examples/genomic_instability_oncogenic_empirical_demo.json` | 11,250 | `a3b20feebec186a22406e2e2e391611b75386230243a5bce25859455ccaecac0` |
| Native artifact `examples/cross_model_safety_ledger/genomic_instability_oncogenic_empirical.json` | 41,525 | `87d846aedf217ed24807e9b5d620a1879cfb2c99c19e68c6e0c9973278ba084d` |
| Ledger request `examples/genomic_instability_oncogenic_empirical_ledger_demo.json` | 2,722 | `7e24c5a88ef7d735c0d0a767f928edd67f137bcbd641442a94f551c7aebb2fc5` |
| Deterministic composed request stdout; no composed file is committed | 320,322 | `8b00f8f519b59662e275003b6b79a56f1681bba49bf9438fffb22f9e90dc6579` |

*(H4 remediation note: `genomic_instability_oncogenic_empirical.json` and `genomic_instability_oncogenic_empirical_ledger_demo.json` were regenerated after structural `evidence_ledger` / `evidence_gates` separation remediation; composed `/1` output shifted accordingly while all Wave 11–26 and Wave 29 pins remain untouched.)*

The current in-tree demo/request are visibly SYNTHETIC TEST-ONLY, empty, and
failing; complete measured-looking fixtures are invented TEST-ONLY tests, not
committed biological examples or results. Three delegated Exa passes reviewed
477 returned search results with direct primary-source follow-up; the primary
sources in the native guide motivate gates only and are not software or
biological validation.

Remediation substance across Wave 28 covers: iterative 128-level raw JSON scanner with
first-token provisional node/string budgets and named states; bounded
errors/diagnostics and streaming diagnostic collectors; indexed D1/D6
consistency checks; cached `native_report`/document/source/scope/full-pin binding;
complete identifier-cache shape validation and streaming expected/actual digests
only at materialization; centralized resource/selector registries; and shared
native publication retained only for regenerative/combination/genomic. The **100**
exact selectors and **16** source-level selectors remain enforced; empty canonical
selector round trips remain supported and nonempty unsupported values reject.

Verification snapshots include full `unittest discover` and `scripts/verify_hub.py`,
seed 0/1 deterministic `stdout == file` replay, exclusive no-clobber (`exit 2`),
all **29 artifact/request pins** and **12 composed pins** exact, focused native
**84/84**, Wave 28 ledger **35/35**, shared ledger **159/159**, Wave 27 ledger **21/21**,
and Wave 26 ledger **26/26**, plus isolated Python 3.12/3.15 runtime wheel/sdist checks
and clean secrets scans. The demo/request remain SYNTHETIC TEST-ONLY empty/failing controls;
maximum claim remains `eligible_for_scoped_human_review` (research completeness
only), with no wet-lab validation, mutation-rate/effect/risk scoring, causal
attribution, oncogenic/biological/clinical safety/efficacy/readiness, or
human-translation claim.

## Wave 29 — delivery-cell coverage empirical adapter

The separate Wave 29 adapter composes
`examples/cross_model_safety_ledger/delivery_cell_coverage_empirical.json`
from the visibly synthetic Wave 29 demo. The native guide is
[`DELIVERY_CELL_COVERAGE_EMPIRICAL.md`](DELIVERY_CELL_COVERAGE_EMPIRICAL.md).
It exposes six ordered noncompensating domains D1–D6 and never invokes the
public native assessor, a simulator, or a calibrator. At ledger ingress,
a single-pass `SourcePlan` (`verify_emitted_report_v1`) validates each source
structurally once without live `_build_report` re-execution (`composer.py`
retains the frozen compatibility flag `empirical_assessments_recomputed_for_native_validation: true`
for pin parity). Cached
accounting/preflight/materialization structures reuse that single-pass `SourcePlan`
bound to raw source bytes, `source_id`, `scope_id`, and exact pin without re-invoking
`_build_report`. Its native adapter never emits an editing-efficiency estimate, delivery rate, effect estimate, risk
score, safety/efficacy conclusion, clinical claim, or treatment
recommendation, and all biological/clinical/readiness/translation/commercialization
flags remain false.

```sh
basehub compose-safety-evidence-ledger \
  --request examples/delivery_cell_coverage_empirical_ledger_demo.json [--out <PATH>]
```

### Selector families, whole-occurrence conjunction, and scope binding

The adapter uses **103 exact selectors (`DELIVERY_SELECTOR_KINDS`, including 28
source-level `DELIVERY_SOURCE_LEVEL_SELECTOR_KINDS` and 75 occurrence-level
selectors)**:

| Binding scope | Selector group | Exact request keys |
| --- | --- | --- |
| Source-level (28) | `DELIVERY_SOURCE_LEVEL_SELECTOR_KINDS` | `model_class_ids`, `design_class_ids`, `species_ids`, `model_ids`, `branch_ids`, `target_population_ids`, `target_tissue_ids`, `target_cell_type_ids`, `target_compartment_ids`, `compartment_ids`, `target_region_ids`, `target_construct_ids`, `target_body_site_ids`, `unit_kind_ids`, `time_origin_ids`, `exposure_ids`, `exposure_version_ids`, `product_mode_ids`, `editing_modality_ids`, `route_ids`, `target_locus_ids`, `locus_ids`, `component_key_ids`, `exposure_component_ids`, `exposure_component_type_ids`, `observational_design_type_ids`, `longitudinal_design_ids`, `administration_timepoint_ids` |
| Occurrence-level (75) | Strata, cohorts, demographics, setting, arms, allocation, units, follow-up | `stratum_ids`, `cohort_ids`, `sex_ids`, `age_or_stage_ids`, `setting_ids`, `arm_ids`, `arm_role_ids`, `control_kind_ids`, `allocation_basis_ids`, `assignment_component_ids`, `assignment_component_kind_ids`, `unit_ids`, `followup_disposition_ids` |
| Occurrence-level (75) | Requirements, domains, assays, matrices, resolution, QC, observations, phases | `requirement_ids`, `role_ids`, `domain_ids`, `assay_ids`, `endpoint_kind_ids`, `measurement_class_ids`, `system_context_ids`, `matrix_ids`, `cellular_resolution_ids`, `method_class_ids`, `measurement_target_ids`, `assay_batch_ids`, `qc_profile_ids`, `native_unit_ids`, `qc_ids`, `qc_component_ids`, `qc_status_ids`, `observation_ids`, `observation_status_ids`, `coverage_state_ids`, `detection_status_ids`, `phase_ids`, `timepoint_ids`, `technical_artifact_kind_ids` |
| Occurrence-level (75) | Cell identity, genotype/repair policy, D5 regional & quantile coverage | `target_cell_identity_ids`, `target_cell_identity_basis_ids`, `ploidy_context_ids`, `cell_cycle_context_ids`, `intended_genotype_basis_ids`, `repair_policy_ids`, `region_ids`, `scope_region_ids`, `affected_region_ids`, `regional_pattern_ids`, `coverage_fraction_ids`, `region_coverage_fraction_ids`, `observed_minimum_fraction_ids`, `minimum_region_fraction_ids`, `quantile_level_ids`, `quantile_value_ids` |
| Occurrence-level (75) | Comparators, durability clocks, persistence, component signatures, provenance & inventory | `paired_comparator_arm_ids`, `primary_timepoint_ids`, `followup_timepoint_ids`, `withdrawal_timepoint_ids`, `turnover_timepoint_ids`, `redose_timepoint_ids`, `substrate_transition_timepoint_ids`, `persistence_state_ids`, `editor_persistence_state_ids`, `vector_persistence_state_ids`, `allele_persistence_state_ids`, `coverage_durability_state_ids`, `persistence_evidence_basis_ids`, `editor_component_signature_ids`, `vector_component_signature_ids`, `guide_component_signature_ids`, `product_component_signature_ids`, `formulation_component_signature_ids`, `species_model_branch_identity_ids`, `provenance_kind_ids`, `inventory_ids`, `inventory_context_ids` |

Note that `matrix_ids` is shared across `organismal_exposure`, `immune_pathology`,
`combination_interaction`, `genomic_instability_oncogenic`, and
`delivery_cell_coverage`. Every requested selector must co-occur within one native observation occurrence
before deduplicated union; a missing conjunction member blocks with
`delivery_cell_coverage_joint_occurrence_gap`. Registries, other occurrences,
units, arms, strata, compartments, regions, times, assays, QC records,
comparators, persistence records, inventories, and sources are never stitched
into coverage. Source-level selectors use report identity only where the native
schema explicitly exposes that identity. Derived context IDs are namespaced by
the exact raw source digest, so different raw bytes cannot collide on derived
IDs even when semantic JSON matches, and identical raw sources still validate
separately.

The adapter requires exact source and scope binding before native revalidation:
the request `source_id`, `path`, `bytes`, `sha256`, and `scope_id` must match
the raw report bytes and the report's declared scope. It validates the native
schema, analysis kind, scope key, `research_only`, unauthenticated scope
provenance, nonclaims, nonempty all-false claim flags, and claim ceiling
(`none` or exactly `eligible_for_scoped_human_review`). Source/model/design/
species/target/exposure/strata/arm/unit/requirement/assay/QC/observation and
component signatures remain exact native bindings; no cross-scope or
cross-source substitution is authorized.

Single-pass `SourcePlan` structural validation runs once per source on ingress without calling `_build_report`. Cached plans bind `native_report`, `source_id`, `scope_id`, and the full pin plus an immutable binding snapshot; accounting, preflight, and materialization reuse that `SourcePlan` and re-parse the exact raw source bytes with the native strict bounded JSON parser, requiring exact parsed-document equality and exact raw byte-count/SHA-256 pin equality before use. Whitespace, extra-newline, pretty-printed, compact
reordered-key, and escaped-key raw variants are accepted when the semantic JSON
and exact raw-byte pin agree: raw bytes, not canonical reserialization,
determine `bytes`, `sha256`, and derived-ID namespacing. Malformed trailing
content, document drift, pin drift, coherently rewritten report/pin snapshots,
independent forged reports, tampered cached identifiers, and occurrence-plan
drift fail closed; tampered resource/raw counters are recomputed from the raw
report and source bytes rather than trusted. Identifier-cache shape validation
is complete and expected/actual cache digests are computed only at
materialization.

### State visibility, backfill, and nonclaims

Coverage and identifier records expose native state and coverage state:
`native_empirical_status`, `coverage_eligible`, `coverage_status`,
`native_blocking_codes`/`native_blocking_reasons`, `native_status_reason`, and
sorted `coverage_ineligibility_codes`. Measured positive, negative, observed
zero, below-LOD, below-LOQ, and assessed declarations remain distinct from
missing, unknown, not-assessed, unevaluable, conflicting, synthetic, derived,
model-only, proxy-only, QC-only, inferred, insufficient, not-applicable, and
non-selected states. Every occurrence carries its full native occurrence
context and scope snapshot (`native_observation`, assessment, unit, arm,
stratum, assignment components, requirement/time rows, assay, QC assessments,
allocation/independence records, and D5 spatial or D6 longitudinal snapshots).
Positive measured outcomes are eligible measured evidence, not efficacy or
safety conclusions; observed zero and negative findings never establish zero
risk, no mosaicism, delivery, durability, or safety.

Registry declarations without an eligible native observation are retained as
`native_registry_backfill` statuses with `status: "not_assessed"` and explicit
codes (for example `delivery_assay_qc_only_not_measurement`,
`delivery_assay_no_measurement_observation`,
`delivery_qc_only_not_measurement`, `delivery_unit_id_not_observed`, and
per-identifier `delivery_*_not_observed` codes). QC-only assays/records,
unobserved units, unselected observations, and declared but unmeasured
identities remain visible as inventory gaps, not measured coverage, zero, or
absence. `not_applicable` evidence is not measured coverage; a request whose
selected identifiers are all backfills reports `not_assessed` rather than
measured complete.

### Resource recomputation, symbolic preflight, and projection

The adapter bounds raw source bytes, JSON nodes, nesting, string bytes, raw
registry items (`600,000`), inventory records (`MAX_DELIVERY_INVENTORY_RECORDS = 100,000`, `400,000` raw work units across `observations[]`, `inventory`, and context records), and raw structural work (`8,000,000`) as part of its
bounded raw-source accounting. On `/2` compositions, each source record also exposes `native_scope` and `preflight_allocation_estimate` (`estimate_delivery_cell_coverage_preflight` pre-budget check for exact serialized upper-bound and allocation planning). It accounts raw JSON nodes, nesting, string bytes, and raw work from the exact report, and charges native budget categories
before occurrence/status materialization: candidate scopes, occurrences,
comparisons, units and assignments, arms/strata, requirements/schedules,
assay/QC, observations, inventory records, raw registry items, and raw
structure work. Early status
records and status work are charged before status materialization, with
1,000,000 status records and 8,000,000 status-work limits. Each cached plan
recomputes raw accounting and resource usage rather than trusting cached
counters; test tampering with resource or raw counters produces the same
recomputed usage and aggregate-cap decisions as an uncached run.

The adapter computes an exact non-underestimating serialized lower bound for
the complete projected source result, including full coverage records, nested
native contexts, backfill statuses, conflicts, and self-accounting, using the
same strict canonical sizing rules as encoding (sorted keys, UTF-8/Unicode
escaping, exact Decimal lexemes). It converges the symbolic bound over at most
eight iterations with a 512,000-byte margin and rejects a bound above the
32,000,000-byte composed-output cap before occurrence/status materialization.
Source preflight sums each category, status record/work, and serialized lower
bound across sources against distinct complete aggregate caps (including
1,000,000 candidate scopes, 1,000,000 selector occurrences, 8,000,000 selector
gap work, 1,000,000 status records, 8,000,000 status work, and 32,000,000
serialized lower bound; nesting as max), with exact-sum acceptance and
minus-one rejection tests. Output projection counts for selector occurrences,
status records, and identifier records are checked against the preflight plan.
Resolved coverage records are charged during materialization against distinct
output and selector/work caps; output encoding enforces the composed
32,000,000-byte bound and exact projection counts. Constructor-free cap checks
fail before materializing status/context/report structures.

### No-clobber, replay, pins, and legacy isolation

Composition accepts only byte-exact sources, sorts deterministic output, and
supports recursive input reordering, hash-seed replay, and Decimal-context
independence. `--out` uses the common append-only exclusive writer: a
same-directory temporary file, fsync, exclusive hard link without replacement,
and cleanup of an unpublished inode on failure; existing files, dangling
symlinks, and race winners are never overwritten, and malformed/refused inputs
exit 2 without partial stdout. `stdout` bytes equal `--out` bytes, and mixed
legacy plus Wave 29 requests replay byte-exactly. Requests without
delivery-coverage sources produce no delivery-coverage adapter vocabulary;
Wave 29 requests carry no genomic vocabulary leakage; and all pre-Wave 29 pins
remain byte-exact.

Current inventory after Wave 29 is **31 artifact/request pins** (29 pre-Wave29
+ 2 Wave29) and **13 composed pins** (12 pre-Wave29 + 1 Wave29). All **29
pre-Wave29 artifact/request pins** and **12 pre-Wave29 composed pins** remain
byte-exact (the Wave 28 section's 29/12 counts are its historical state before
Wave 29). Exact Wave 29 pins:

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| Synthetic empty/failing native input `examples/delivery_cell_coverage_empirical_demo.json` | 10,927 | `a1077a48dbcff6cdfe884e66245b4eadbf537945d37e0949f27b2b89d98bc442` |
| Native artifact `examples/cross_model_safety_ledger/delivery_cell_coverage_empirical.json` | 44,166 | `3b5765c2d119609a03caa3c2ca7e649d5077b9aabf872dc5e898e7f5be1666da` |
| Ledger request `examples/delivery_cell_coverage_empirical_ledger_demo.json` | 2,484 | `cee852c8ac82f093d11841589c9a8de88b375d68f4c7db2c737c80dbbfc08315` |
| Deterministic composed request stdout; no composed output file is committed | 368,454 | `213578128ea12a94bdc1165e3c38fdcbec3de60ef7a68e59aea075e0ba54d4ff` |

The current in-tree demo/request are visibly SYNTHETIC TEST-ONLY, empty, and
failing; complete measured-looking animal/human/ex-vivo fixtures are invented
TEST-ONLY tests, not committed biological examples or results. The source
table in the native guide motivates gates only and is not software or
biological validation.

Independent native and ledger adversarial reviews are GO after iterative
remediation. Native focused tests (**45**, including the 5 inherited
publication-regression tests), Wave 29 ledger tests (**21**), and shared
ledger tests (**159**) verify the implementation, Ruff is clean, and all
**31 artifact/request pins** and **13 composed pins** remain byte-exact
(including `3b5765c2...` / `cee852c8...` / `21357812...`). Under `/2`
compositions, requests such as `examples/cross_model_safety_ledger/request_v2_multiwave_demo.json`
compose up to `MAX_REPORTS = 32` reports with `selectors`, pointer/ID
`context_id` references, `by_schema`, `request_sha256`, `conservative_upper_bound`,
`native_scope`, and `preflight_allocation_estimate`. Package and runtime
version is **`0.11.0`**.
Wave 29 adapter closure includes D4 direct-genotype and genotype-resolving-assay
enforcement; D3/D4 allele-state, method-resolution-basis, and denominator
binding; D2 bound/null contradictions including comparator-only records; D5
unresolved-region exact-minimum/quantile/uniform rejection; D6 baseline-target
denominator and clock ordering; target-cell identity orthogonality; multiplex
fail-closed; ex-vivo product/recipient chains; and raw-source-byte-bound cached
plans that reject coherent report/pin forgery and recompute resource/raw
counters. Maximum claim remains exactly `eligible_for_scoped_human_review`
(research evidence completeness only), otherwise `none`, with no biological
validation, efficacy, safety, clinical readiness, anti-aging, cosmetic benefit,
human translation, or commercialization claim.
