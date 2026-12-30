# Clonal/spatial empirical evidence intake

## Scope and non-claims

`assess-clonal-evidence` is a deterministic, offline, pure-standard-library,
CLI-only accounting command for **declared** independent-unit empirical records.
It does not run or import a simulator, fit a model, convert units, estimate a
population rate, authenticate provenance, or create biological evidence.
Measured-looking values and source, comparator, pathology, and scope declarations
remain unverified.

Input schema: `baseevidence-clonal-spatial-empirical-input/1`.
Output schema: `baseevidence-clonal-spatial-empirical/1`.

The committed `examples/clonal_spatial_empirical_demo.json` is entirely
**SYNTHETIC**, invented, and unverified. Its complete-looking simulator records
remain `synthetic_only` with `synthetic_declared` occurrences. It contains no
measured cells, animals, donors, pathology, tissue function, patients, or
clinical observations. Tests that flip its declarations to `measured` are
TEST-ONLY adversarial software fixtures, not real measured data or scientific
validation.

```sh
# Print strict-finite deterministic JSON without creating a file.
basehub assess-clonal-evidence \
  --dataset examples/clonal_spatial_empirical_demo.json

# Also create a new report; an existing path is never overwritten.
basehub assess-clonal-evidence \
  --dataset examples/clonal_spatial_empirical_demo.json \
  --out artifacts/clonal-spatial-empirical.json
```

The same JSON bytes go to stdout with or without `--out`. Loading and validation
finish before output creation. The writer reuses the repository's exclusive
same-directory temporary-file/hard-link helper, including racing-existence
handling; malformed input creates no output and an existing file is preserved.

## Root and provenance

The root has exactly:

| Field | Rule |
| --- | --- |
| `schema_id` | Exact input schema ID. |
| `dataset_id`, `scope_id`, `tissue_id` | Bounded nonempty identifiers. Scope remains `declared_unverified` and unauthenticated in output. |
| `provenance` | `record_kind: measured|synthetic`, bounded source description/locator, and one dataset `time_unit`. |
| `required_region_ids` | Nonempty, unique, bounded exact region inventory. |
| `clone_definitions` | Unique `clone_id`, role, `locus_id`, and description. Every declared clone is required in a complete regional observation. |
| `assays` | Unique assay registry described below. |
| `evidence_ledger` | Exactly `clonal_spatial`, `oncogenic_outcomes`, `tissue_function`, and `post_withdrawal_durability`. |
| `limitations` | Required bounded limitation text. |

Each assay declares `kind`, measured/synthetic provenance in the dataset time
unit, `direct_measurement|derived_measurement|model_inference`, source kind,
LOD status, sample-specific integer `lod_clone_cells`, native LOD text, and
limitations. A declared LOD is an integer at least one; otherwise the cell LOD
is null. Simulator sources must be **synthetic + model_inference**. Only
**measured + direct_measurement + direct_empirical** can satisfy direct measured
clone gates. Derived or inferred records become `inferred_only`, never measured.
Native LOD text and other native measurements retain their units and are never
converted into cells.

Every domain uses `not_assessed`, `insufficient`, or
`sufficient_for_research_evidence` as its input declaration. Missing evidence is
not weak evidence; synthetic completeness is not measured completeness. Output
preserves per-occurrence `measured_declared`, `synthetic_declared`,
`inferred_only`, `not_assessed`, `insufficient`, and `unevaluable` states.

## Clonal observations and exact partitions

Each clonal independent unit has a unique `unit_id` and bounded timepoint
observations. Times are nonnull, finite, nonnegative, unique within a unit, and
canonically sorted in output. Repeated timepoints never increment independent
unit n. Each unit observation and each regional record carries nullable
nonnegative integer:

- `total_sampled_cells`;
- `unresolved_cells`; and
- `resolved_other_cells`.

Regional `clone_cell_counts` reference a declared clone and clone-cell assay.
`not_assessed` and `unevaluable` require a null count. `measured` accepts null
(unknown, never zero) or a nonnegative integer. Clone IDs, region IDs, unit IDs,
assay IDs, timepoints within a unit, and other measurement IDs are unique in
their declared scope. Missing required regions or clones are emitted as exact
gaps, never as zero. Zero sampled cells and null partitions are insufficient.

When all regional cell fields and all required direct clone counts are known,
the intake enforces:

```text
sum(direct required clone counts)
+ resolved_other_cells + unresolved_cells = total_sampled_cells
```

For a complete required-region set with known unit and regional values, each of
the three regional fields also sums exactly to its unit-observation counterpart.
An off-by-one, regional/unit mismatch, or known incomplete partition fails
closed. Optional `other_measurements` retain native value text, units, assay,
and limitations outside this partition.

## Sample-only LOD bookkeeping

For one regional required clone with direct measured count `k = 0`, positive
known sampled cells `N`, known unresolved cells `U`, and declared integer
`L >= 1`:

```text
regional sample_non_detection_upper_bound_cells = min(N, U + L - 1)
```

Only when **every required clone in every required region** has a computable
zero direct measured bound, with all declared per-region LODs and known unit
totals/unresolved cells, does the unit observation use:

```text
unit sample_non_detection_upper_bound_cells
  = min(unit_total, unit_unresolved + sum_over_regions(L_region - 1))
```

Thus the regression fixture has regional `N=1000, U=100, L=10 -> 109`; adding a
second region with `N=500, U=0, L=5` gives the unit
`min(1500, 100 + 9 + 4) = 113`. With `L=1`, unresolved zero can produce a zero
sample bound, but `population_absence_established` and
`non_detection_is_absence` remain false. All unresolved cells remain unresolved;
zero samples, detected clones, unknown counts, non-direct/inferred assays, and
missing total/unresolved/LOD/regions/clones produce explicit null-bound statuses.

These integers are **sample bookkeeping only**. They are not population
prevalence, probabilities, confidence intervals, assay sensitivity, absence,
spatial extent, or a pooled estimate. No simulator bound function is imported
or invoked.

## Independent-unit outcome accounting

### Oncogenic outcomes

Animal rows are the enrolled inventory and have unique unit IDs with nullable
boolean `dosed`, `surviving`, `early_death`, `necropsied`, and `excluded` plus
initial/final neoplasia, teratoma, dysplasia, and tumor values. Non-dosed rows
have null initial outcomes. Excluded and non-necropsied rows have null final
outcomes, never false substitutes.

Every animal must have exactly one terminal disposition among surviving,
early death, and excluded. Overlapping states and fully known unclassified rows
are validation errors; partial/null states remain insufficient. Necropsy is
never consistent with exclusion and, when terminal states are known, must agree
with surviving or early death.

Summaries derive only from rows: initial denominator is dosed; final denominator
is necropsied; `dosed_and_necropsied` and the non-excluded dosed final denominator
are separate row-derived counts. Outcome counts sum explicit `true` values and
retain separate unknown counts. The gate checks positive exposure/follow-up,
animals, at least two dosed-and-necropsied units, blinded site-specific
pathology, a declared matched comparator, and all of:

```text
dosed <= enrolled
enrolled = surviving + early_deaths + excluded
necropsied <= surviving + early_deaths
non_excluded_dosed_and_necropsied = non_excluded_dosed
```

Every non-excluded dosed animal requires final necropsy/pathology coverage;
non-dosed comparator necropsies cannot substitute for treated final coverage.
Null dispositions or assessed-outcome values block research completeness.
Complete accounting still does not establish oncogenic safety.

### Tissue function

A prespecified endpoint, positive exposure and follow-up, and declared matched
comparator are required. Each independent row retains nullable initial/final
functional, attrition, and exclusion values. Attrited/excluded rows have null
final function. Each row must occupy exactly one disjoint terminal category:
final assessed, attrited, or excluded. Attrited+excluded overlap and a null
final with neither terminal disposition are explicit blocking states, so
independent aggregate counts cannot cancel each other. Research completeness
requires at least two independent units assessed initially and finally,
complete initial values and dispositions, and:

```text
final_assessed + attrited + excluded = initial_cohort
```

### Post-withdrawal durability

Durability uses the exact same endpoint ID and description as tissue function,
a prespecified rebound definition, positive exposure and post-withdrawal
duration, and a declared matched comparator. Times are finite, positive,
distinct, ordered in output, and within the declared window. Only nonnull
functional outcomes count as assessed measurements or final assessments;
timestamps alone never satisfy these denominators. Every assessed unit needs at
least two nonnull post-withdrawal measurements, a known rebound outcome, and a
nonnull final outcome. Per-unit and aggregate unknown-measurement counts block
completeness, as do overlapping or unclassified terminal categories. Properly
declared attrited/excluded rows have no measurements and their null rebound is
`not_applicable`, not unknown; thus two complete units plus one fully accounted
attrited unit can pass. Initial/final function, attrition, exclusion, rebound,
unknowns, and initial/final cohort reconciliation remain separate.

## Output gates and permanent boundaries

The five native domains are:

- `clonal_spatial_empirical.clone_cell_counts`;
- `clonal_spatial_empirical.regional_sampling`;
- `clonal_spatial_empirical.oncogenic_outcomes`;
- `clonal_spatial_empirical.tissue_function`; and
- `clonal_spatial_empirical.post_withdrawal_durability`.

Each has `evidence_status`, `gate_passed_for_research_evidence`, and exact
blocking reasons. Only a fully measured direct complete declaration can become
`measured_complete_for_research_evidence`; weak, missing, inferred, and
synthetic records retain their own states. The sole overall gate is research
completeness. Even when true, it establishes only unverified research evidence
completeness.

The following readiness flags are permanently false:
`true_spatial_extent_established`, `oncogenic_safety_established`,
`tissue_function_restoration_established`,
`durable_tissue_function_established`, `clinical_safety_established`,
`clinical_efficacy_established`, and `clinical_ready`.
`timepoints_are_independent_units`,
`simulator_output_promoted_to_empirical`,
`pooled_population_prevalence_established`, and
`pooled_population_prevalence_estimated` are also explicitly false. Stable
machine-readable nonclaims repeat these boundaries; no biological validation,
intervention, human use, biological claim, or clinical claim is enabled.

## Fail-closed cross-model ledger adapter

`compose-safety-evidence-ledger` accepts the empirical output schema and all
five native domains. Its `_adapt_clonal_spatial_empirical` path requires the
report's `scope_id` to equal the byte-pinned request declaration while retaining
`declared_unverified` and `scope_authenticated: false`.

The adapter's native report validator verifies the emitted report structurally
and checks native identity, directness, partition, cohort conservation, summary,
LOD-bound, gate, claim, readiness, and mirror invariants via
`verify_emitted_report_v1` / `SourcePlan` ingress — **without** live
`_build_report` re-execution, the public
`assess_clonal_spatial_empirical_input` entrypoint, or any simulator.
Any forged field, boolean lookalike, count, status, or mirror fails the whole
composition. Clone, region, locus, unit, and assay inventories and per-
occurrence statuses remain attached to native snapshots and exact region gaps
remain visible.

`composition.simulation_models_rerun` and
`composition.public_assessment_entrypoints_invoked` are false, while
`composition.empirical_assessments_recomputed_for_native_validation` remains true
as a frozen compatibility flag in `composer.py` for byte-pinned parity (no live
`_build_report` re-execution runs during read-only ledger ingestion). Simulator domains remain
`present_model_only`/`blocked_synthetic`; empirical `inferred_only` maps to
`blocked_unevaluable`, and synthetic records map to `blocked_synthetic`.
Identical same-scope complete sources are ambiguous; differing declarations
are contradictory. Neither case selects a winner. A single complete measured-
looking source can satisfy only measured research coverage, and a conjunctive
research claim can at most become `eligible_for_scoped_human_review`.
Biological/clinical claims and every readiness/intervention flag remain false.

## Resource bounds

Input is bounded at 32,000,000 bytes and output at 64,000,000 bytes including
the trailing newline. JSON nesting is capped at 128. UTF-8, duplicate object
keys, NaN/Infinity and overflowing floats are rejected. Other caps are 64
regions, 256 clones, 256 assays, 256 clonal units, 128 timepoints per clonal
unit, 4,096 total clonal observations, 4,096 other measurements, 4,096 animal
or functional units per domain, 128 durability measurements per unit, and 8,192
total durability measurements. Cell counts are integers from 0 through
1,000,000,000,000,000. IDs, descriptions, limitations, native text, and all
collections are bounded and unknown fields are errors. Oversized integer
durations and non-array `other_measurements` are normal validation failures:
the CLI exits 2 with empty stdout, no traceback, and no output file.

## Nonduplication: clonal/oncogenic evidence is not immune pathology

This guide's direct clone-cell counts, regional partitions, clonal extent,
oncogenic outcomes, tissue function, and post-withdrawal durability remain
separate from the six human/animal domains in
[`IMMUNE_PATHOLOGY_EMPIRICAL.md`](IMMUNE_PATHOLOGY_EMPIRICAL.md). In particular,
D4 hematologic/lymphoid injury and D5 immune-mediated organ pathology are not
clone-count or oncogenic-outcome measurements; D3 graft immunity/rejection is
not an oncogenic endpoint; and D6 resolution/rechallenge is not clonal or
functional durability.

No result transfers between these native scopes. Immune-pathology accounting
cannot supply regional clone denominators, oncogenic lesion outcomes, or
functional durability, and clonal/oncogenic evidence cannot supply
antigen-specific immunity, clinical immune surveillance, lymphoid pathology,
or exact D6 mirrors. Their ledger snapshots retain independent cohort,
denominator, nonclaim, and readiness boundaries without pooling or a composite
safety score. Review eligibility in either scope remains unverified research
completeness only, never oncogenic safety, immune safety, tolerability, graft
acceptance, clinical efficacy/readiness, or intervention authorization.

## Focused verification

```sh
uvx ruff check src/baseevidence/clonal_spatial_empirical.py \
  src/baseevidence/cross_model_safety_ledger.py src/baseevidence/cli.py \
  tests/test_clonal_spatial_empirical.py tests/test_cross_model_safety_ledger.py
PYTHONPATH=src python3 -B -m unittest \
  tests.test_clonal_spatial_empirical tests.test_cross_model_safety_ledger -v
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -B scripts/verify_hub.py
```

Tests cover exact 109/113 and zero/L=1 bounds, denominator and cohort
conservation, null/unknown partitions, direct/derived/inferred/synthetic
comparisons, every required duplicate and gap class, function/durability
windows and attrition, strict JSON/resource caps, deterministic reorder,
CLI/no-clobber behavior, native-report forgery, no assessor/simulator calls,
duplicate ambiguity/conflict, scoped review eligibility, and permanent
biological/clinical nonclaims.

## Contract discovery and exact `NONCLAIMS`

Inspect live contract metadata (`required_root_keys`, enums, `NONCLAIMS`,
selectors, and limits) via `basehub schema --contract clonal_spatial_empirical`.

All 11 machine-readable `NONCLAIMS` codes (each permanently `claim_supported: false`)
are: `cohort_completeness_not_oncogenic_safety`, `declared_scope_unverified`,
`derived_or_inferred_not_direct_measurement`,
`function_and_durability_not_restoration`, `native_values_not_converted_to_cells`,
`no_clinical_safety_efficacy_or_readiness`,
`non_detection_not_absence_or_spatial_extent`,
`research_completeness_not_biological_or_clinical_claim`,
`sample_lod_bound_not_population_prevalence`, `simulator_not_measured_sensitivity`,
`timepoints_not_independent_units`.
