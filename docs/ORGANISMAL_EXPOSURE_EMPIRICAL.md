# Organismal-exposure empirical evidence intake

## Research-only boundary

`basehub assess-organismal-exposure-evidence` is a deterministic, offline,
pure-standard-library CLI for declared-record, independent-unit organismal
exposure evidence accounting. It validates native records, reconciles doses,
schedules, cohorts, assays and QC, inventories gaps, and recomputes six research
completeness gates. It does **not** authenticate provenance or create biological
evidence. It does **not** fit pharmacokinetic models, calculate AUC, estimate a
half-life or clearance rate, infer exposure response or risk, pool scopes, or
compute a composite safety/readiness score.

- Input schema: `baseevidence-organismal-exposure-empirical-input/1`
- Output schema: `baseevidence-organismal-exposure-empirical/1`
- Analysis kind:
  `offline_deterministic_organismal_exposure_independent_unit_evidence_accounting`
- Implementation: `src/baseevidence/organismal_exposure_empirical.py`
- Synthetic failing input: `examples/organismal_exposure_empirical_demo.json`
- Separate ledger artifacts:
  `examples/cross_model_safety_ledger/organismal_exposure_empirical.json` and
  `examples/cross_model_safety_ledger/request_organismal_exposure.json`

The committed input is visibly `SYNTHETIC`, `TEST-ONLY`, unverified, and
**animal** scoped. Its registries and observations are empty, every native gate
is `not_assessed`, research completeness fails, and its maximum positive claim
is `none`. It is not human, plant, crop, habitat, iris, clinical, or biological
evidence. TEST-ONLY measured-looking fixtures in the native and ledger tests
are wholly invented gate tests; their `measured` labels do not authenticate a
source or supply a biological result.

```sh
# Print canonical JSON without creating a file; this committed demo fails closed.
basehub assess-organismal-exposure-evidence \
  --dataset examples/organismal_exposure_empirical_demo.json

# Also create a new output; an existing path is never overwritten.
basehub assess-organismal-exposure-evidence \
  --dataset examples/organismal_exposure_empirical_demo.json \
  --out artifacts/organismal-exposure-empirical.json
```

Stdout and `--out` contain identical compact, sorted-key, strict-finite UTF-8
JSON with exact decimal lexemes and a trailing newline. Input reading,
validation, accounting, and encoding finish before output creation. The writer
uses exclusive creation; an existing, dangling-symlink, or racing output is
preserved. Errors use exit 2 without a traceback or partial output.

## One native scope, never a pooled exposure estimate

One report declares exactly one `species_id`, one `model_class` (`human`,
`animal`, or `plant`), one intervention and formulation, one administration
route, one target site, and one native `time_unit`. Every arm and administration
must reconcile to that route/site/formulation scope. Species, routes, analytes,
matrices, organs, compartments, generations, arms, and strata remain separate;
the report explicitly performs no cross-scope pooling or parameter transfer.

The structured root inventories independent units and their
stratum/generation/provenance, treated and comparator arm allocations, analyte
and matrix registries, native requirements and exact schedules, assays,
matrix-bound QC, administration records, observations, source PK summaries,
and the six-domain evidence ledger. Native concentration, burden, dose, time,
amount, recovery, and unit fields are retained without unit conversion. Proxy
roles—including delivered dose, editing efficiency, expression product,
reporter expression, nominal dose, and model output—remain visible but never
substitute for direct D2–D6 measurements.

### Exact input root-key contract

Unknown or missing root fields fail closed (`REQUIRED_INPUT_KEYS` = 22 keys; `OPTIONAL_INPUT_KEYS` = `[]`). Inspect the machine-generated schema via `basehub schema --contract organismal_exposure_empirical`.

| Field group | Exact root keys |
| --- | --- |
| Identity & context | `schema_id`, `dataset_id`, `scope_id`, `species_id`, `model_class`, `intervention`, `administration_route`, `target_site`, `time_unit` |
| Registries | `arms`, `independent_units`, `analytes`, `matrices` |
| Administrations, assays, QC & observations | `administration_records`, `requirements`, `assays`, `qc_records`, `observations`, `source_pk_summaries` |
| Provenance, ledger & boundary | `provenance`, `evidence_ledger`, `limitations` |

## Six independent native domains

The accepted domain identifiers are exactly:

| Gate | Native domain | Direct accounting boundary |
| --- | --- | --- |
| D1 | `organismal_exposure_empirical.administered_dose_accounting` | Exact measured formulation concentration, volume, actual delivered dose, lot/preparation QC, formulation identity, and administration schedule. |
| D2 | `organismal_exposure_empirical.whole_organism_exposure` | Serial human/animal systemic parent, metabolite, vector, or payload measurements; a separate plant whole-organism burden branch. |
| D3 | `organismal_exposure_empirical.target_site_exposure` | Direct target-tissue concentration or target-compartment vector/payload burden at the declared target identity. |
| D4 | `organismal_exposure_empirical.off_target_biodistribution` | Prespecified critical off-target burden using the model-specific matrix branch. |
| D5 | `organismal_exposure_empirical.persistence_and_clearance` | Native persistence observations for every direct D2/D3 analyte/matrix pair, with exact withdrawal, declining-phase, post-cessation, horizon, and common-completer rules. |
| D6 | `organismal_exposure_empirical.excretion_shedding_and_environmental_release` | Route-triggered excreta, shedding, and environmental-release observations with numeric recovery and visible mass-balance status. |

Dose, editing, expression/reporter output, and a nominal regimen never replace
direct D2–D6 measurements. Each domain has its own gate, blockers, gap
inventory, cohort accounting, and native summary. Cross-domain treated/
comparator selections and common-completer maps must reconcile; survivor
subsets cannot be stitched into an apparently complete cohort.

### D1: administered dose and comparators

Every selected independent unit and required administration time needs exactly
one eligible administration record. D1 requires direct measured-provenance
formulation identity, a direct quantitative formulation assay, and lot/
preparation QC. Exact native units must satisfy
`concentration_unit == dose_unit/volume_unit`, and exact `Decimal` arithmetic
must satisfy:

`measured_concentration * administered_volume == actual_delivered_dose`

The declared reconciliation flag must also be true. Repeated-dose totals are
calculated exactly per unit only when all native doses use one dose unit and
all values are present; incompatible units or unrepresentable totals produce
`null`, not a rounded or pooled dose. Scheduled and actual administration times
must match the prespecified schedule; unscheduled records block.

Treated and active-comparator administrations require a positive actual
delivered active dose. A matched vehicle/route administration must have zero
active concentration/dose. Formulation IDs must match the arm and scoped
intervention/comparator role, and assay lot identity must match the
administration lot. A nominal concentration or regimen cannot stand in for
these records. Dose accounting does not establish delivery to target cells or
any D2–D6 exposure.

### D2–D4: systemic, target, and off-target matrices

D2 and D3 require serial direct observations (at least two scheduled points per
requirement). D4 requires all declared critical off-target requirements to be
selected and prespecified. The native matrix branches are model-specific:

| Domain | Human | Animal | Plant |
| --- | --- | --- | --- |
| D2 | `blood`, `plasma`, or `serum`, with explicit `systemic_parent`, `systemic_metabolite`, `systemic_vector`, or `systemic_payload` roles as applicable | Same systemic matrix/analyte branch as human | `whole_organism` with the separate `plant_whole_organism_burden` role |
| D3 | `target_tissue`, or `target_compartment` with a compartment ID and coherent vector/payload role | Same target identity rules | Same target identity rules |
| D4 | `accessible_matrix` | `off_target_tissue` | `non_target_tissue` |

D3 tissue/compartment identity must equal the report target. D5 systemic
persistence uses `blood`, `plasma`, or `serum` only for human/animal models;
`whole_organism` persistence is plant-only. Declared-target persistence may use
`target_tissue` or `target_compartment` across models only with the report's
target-site identity, and a target compartment must retain its compartment ID.
Human off-target persistence uses `accessible_matrix`, animal uses
`off_target_tissue`, and plant uses `non_target_tissue`. Any incompatible D5
model/matrix combination emits `model_specific_persistence_matrix`, blocks D5,
and makes overall research completeness incomplete. D6 role/matrix and model
compatibility is exact:

| D6 role | Required matrix | Human/animal support | Plant support |
| --- | --- | --- | --- |
| `urine_excretion` | `urine` | Yes | No |
| `fecal_excretion` | `feces` | Yes | No |
| `other_excreta` | `other_excreta` | Yes | No |
| `vector_shedding` | `shedding` | Yes | No |
| `soil_release` | `soil` | Yes | Yes |
| `water_release` | `water` | Yes | Yes |
| `pollen_release` | `pollen` | No | Yes |
| `other_environmental_release` | `other_environmental` | Yes | Yes |

These are accounting branches, not assertions that any committed measurement
exists. Human/animal systemic exposure does not transfer to plant burden, and
no plant, human, or animal role transfers to another model class.

## Independent units, provenance, QC, denominators, and bounds

Only independent biological units contribute `n`. Serial samples, aliquots,
technical repeats, images, generations, and propagules from one declared unit
never inflate it. Parallel designs require disjoint selected-arm allocation;
paired-within-unit designs require exactly one identical treated/comparator
allocation per unit. Treated and comparator stratum/generation cohorts must
match. Every selected arm/stratum/generation requires at least **two** dosed,
nonexcluded, measured-provenance **common completers** across all required
schedules and requirements. Duplicate records at a required time block rather
than becoming technical-replicate `n`.

Measured status is checked independently at the dataset root/domain,
independent-unit, assay, administration/observation, and QC levels. Direct
empirical/measurement flags are required where applicable. A measured root or
assay cannot launder synthetic, derived, model, proxy, non-direct, or
nonmeasured records. Eligible statuses distinguish measured declarations,
measured bounds, synthetic declarations, inferred-only records, insufficient
records, and unselected occurrences.

Assay QC is keyed by exact `(assay_id, matrix_id, component)` identity. D1 uses
a null QC matrix and adds `formulation_identity` and `lot_preparation` components.
The 12 controlled `QC_COMPONENTS` are: `accuracy_precision`, `blank_carryover`,
`blood_contamination`, `calibration`, `environmental_background`,
`formulation_identity`, `lot_preparation`, `matrix_effect`, `perfusion_washing`,
`recovery`, `stability`, and `tissue_recovery`. Target/off-target tissue
branches require `blood_contamination`, `perfusion_washing`, and
`tissue_recovery` QC; D6 environmental matrices require `environmental_background`
QC alongside `accuracy_precision`, `blank_carryover`, `calibration`,
`matrix_effect`, `recovery`, and `stability`. Every required component must be
direct measured-provenance and `passed`; a QC record for one matrix cannot
rescue another matrix.

Inspect the machine-generated contract (`required_root_keys`, enums, `NONCLAIMS`,
selectors, and limits) via `basehub schema --contract organismal_exposure_empirical`.
The 22 required root keys are: `administration_records`,
`administration_route`, `analytes`, `arms`, `assays`, `dataset_id`,
`evidence_ledger`, `independent_units`, `intervention`, `limitations`,
`matrices`, `model_class`, `observations`, `provenance`, `qc_records`,
`requirements`, `schema_id`, `scope_id`, `source_pk_summaries`, `species_id`,
`target_site`, and `time_unit`. Python API callers of
`assess_organismal_exposure_empirical_input` may pass exact `Decimal` or finite
numeric inputs, receive normalized `Decimal` values inside returned
dictionaries, and should serialize via `encode_organismal_exposure_empirical`
rather than `json.dumps`.

Every exposure observation must retain its native unit and non-null assessed
sample count, sampled amount, and callable amount in a common amount unit.
Sampled amount must be positive, callable amount is nonnegative, and
`callable_amount <= sampled_amount`. Null denominators remain unknown and
block; they never become zero. Scheduled and actual times must agree exactly
with the requirement schedule.

`below_lod` and `below_loq` are measured, null-valued native bounds with the
corresponding positive LOD/LOQ bound. They are not zero, absence, clearance,
or population prevalence. `observed_zero` requires exact zero and cannot carry
an LOD/LOQ bound. A positive native value below its declared LOD or LOQ blocks
rather than satisfying direct quantitative exposure. Positive detections and
bound-only observation IDs remain separately visible.

## D5: exact persistence and cessation accounting

D5 mirrors **every** direct D2/D3 analyte/matrix pair; an omitted persistence
pair blocks even when other pairs are complete. Withdrawal start and the
declared last-administration time must both equal the actual final treated
administration time, using exact `Decimal` comparisons. The final horizon must
be strictly after withdrawal.

For every D5 requirement, the exact schedule must contain:

- at least one prespecified declining-phase measurement strictly after the
  actual first treated-arm administration and strictly before withdrawal,
  excluding every actual treated-arm administration timestamp; comparator
  administration timestamps neither define these anchors nor supply these
  exclusions; and
- at least two post-cessation measurements strictly after withdrawal, including
  the exact final horizon, with the final horizon as the schedule maximum.

Unscheduled observations and observations after the final horizon block. Within
each selected arm/stratum/generation cohort, common completers are intersected
across every requirement and schedule. The declared D5 common-completer list
must exactly equal the sorted union of those cohort-specific intersection sets,
not one global intersection across cohorts. D1–D6 common-completer maps must
also reconcile across domains. D5 records native persistence observations only:
it does not fit a half-life, clearance rate, AUC, or PK model, and observation
completeness is not persistence safety, efficacy, or biological clearance.

## D6: applicability, recovery, and release

Route `release_triggers` and D6 `applicability` must agree for excreta,
shedding, and environmental release. Every applicable trigger needs selected
requirements for its corresponding roles; a rationale cannot replace required
observations. Requirements and observations must use the model-compatible
role/matrix pairs listed above.

Numeric `recovery_fraction` is required for **every applicable D6 observation**,
regardless of the requirement's `recovery_required` flag. Complete mass balance
with null recovery is contradictory. `mass_balance_status` must remain visibly
`complete` or `incomplete`; `not_assessed` or `not_applicable` cannot satisfy an
applicable measured-release gate. Incomplete recovery/mass balance remains
visible accounting, not a silently complete budget. Positive release,
excretion, or shedding is neither safety nor harm and does not authorize
environmental release.

A genuine all-inapplicable D6 declaration has a rationale and **no selected
requirements or observations**. It receives
`not_applicable_with_declared_rationale`, is not measured-release evidence, and
remains `blocked_insufficient` in composed ledger coverage. If every
applicability flag is false but selected requirements or observations remain,
the native gate instead emits `applicability_occurrence_mismatch` and blocks;
it cannot be labeled not-applicable.

## Source PK summaries are inventory only

`source_pk_summaries` can inventory source-reported `auc`, `half_life`,
`clearance_rate`, or `other` native summaries with their analyte, matrix,
unit, value, and provenance. They never replace required serial direct
observations and are never fitted or reinterpreted by this tool. Native
summaries explicitly keep
`source_pk_summary_ids_used_as_serial_observations: []`.

## Parser, exact arithmetic, output, and resource limits

Input is bounded, chunked, regular-file UTF-8 JSON with unique object keys and
finite numbers. Duplicate keys, NaN/Infinity, invalid UTF-8, excessive nesting
or nodes, oversized integers/decimals, unknown fields, duplicate registry IDs,
invalid links, and collection-limit violations fail closed. JSON integers are
parsed in bounded nine-digit chunks independently of interpreter integer-string
limits. Native decimal scheduling, dose products/totals, bound comparisons, and
horizon decisions use exact `Decimal` arithmetic; canonical output does not
round them through binary floats.

Finite graph-wide limits are:

- 32,000,000 input bytes and 64,000,000 serialized output bytes;
- JSON nesting 128 and 1,000,000 JSON nodes;
- 4,000 JSON-integer digits and 4,000 native decimal digits;
- 128 independent units, 128 arms, 128 analytes, 128 matrices, 128 assays,
  and 128 source PK summaries;
- 256 requirements and 1,024 QC records;
- 8,192 observations and 4,096 administration records;
- 4,096 evidence-ledger unit rows per domain and 128 schedule assessments per
  schedule;
- 512 observations per independent unit;
- 200,000 required combinations graph-wide, charged before materialization;
- 20,000 blocking reasons graph-wide during and after gate materialization;
  and
- 512 retained gaps per domain, with total gap counts and truncation retained.

`resource_usage` records used/limit values, per-domain combination/reason
usage, pre-materialization charging, gap truncation, and encoding checks.
Canonical registries, schedules, observations, dose records, and ledger rows
use stable sorted identities, so recursive input reordering and sorted JSON
round trips preserve native bytes. Output encoding finishes before exclusive
no-clobber file creation; validation or encoding failure creates no partial
report.

## Maximum claim and permanent nonclaims

The maximum native positive claim is exactly
`eligible_for_scoped_human_review` when all six domains are satisfied without
blockers; otherwise it is `none`. A not-applicable D6 is not measured release
evidence. Every readiness flag remains permanently false:

`target_delivery_established`, `target_cell_coverage_established`,
`editing_efficacy_established`, `cosmetic_efficacy_established`,
`functional_rejuvenation_established`, `durable_function_established`,
`clinical_safety_established`, `clinical_efficacy_established`,
`clinical_ready`, `intervention_authorized`,
`agronomic_field_efficacy_established`, `ecological_safety_established`, and
`environmental_release_authorized`.

Machine-readable nonclaims all have `claim_supported: false`:

| Code | Boundary retained |
| --- | --- |
| `scoped_review_only` | Complete measured-looking records permit at most scoped human review, not delivery, cell coverage, efficacy, safety, durability, readiness, or authorization. |
| `declared_provenance_unverified` | Measured/source/identity/allocation/assay/observation/schedule/QC declarations are inventoried, not authenticated. |
| `independent_units_only` | Serial samples, technical repeats, generations, and propagules never increase independent-unit n. |
| `positive_findings_not_safety_or_harm` | Positive exposure, accumulation, persistence, and shedding imply neither safety nor harm. |
| `no_pk_or_composite_inference` | No AUC, half-life, clearance, exposure-response, risk, population-prevalence, composite-safety, or readiness inference occurs. |
| `bounds_are_not_zero_or_absence` | Below-LOD/LOQ results are bounds, never zero, absence, clearance, or prevalence; unknown denominators remain null. |
| `no_cross_scope_pooling` | Species, routes, analytes, matrices, organs, compartments, generations, arms, and strata are never pooled. |

## Cross-model safety ledger adapter

`compose-safety-evidence-ledger` accepts the exact native output schema and
analysis kind. It requires exact source bytes, byte count, SHA-256, and matching
report/request scope labels. At ledger ingress, single-pass `SourcePlan`
(`verify_emitted_report_v1`) structurally verifies the emitted report and checks
native conservation invariants once without live `_build_report` re-execution,
the public assessment entrypoint, a simulator, or a calibrator. Exact decimal parsing and
encoding are selected only for exposure reports. Legacy source parsing and
legacy output float formatting are unchanged when no exposure source
participates.

```sh
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_organismal_exposure.json
```

The adapter retains native dose/administration and observation assessments,
QC assessments and status reasons, native bounds, common-completer/cohort maps,
D5/D6 snapshots, source-PK inventory, nonclaims, readiness, and exact native
`resource_usage`. Research coverage is at most measured-complete declared
research evidence for scoped review. Biological/clinical claims remain blocked.
No PK/composite inference, scope pooling, parameter transfer, biological-state
coupling, conflict averaging, or safety/harm inference occurs.

Exposure requirements support exact unique `analyte_ids`, `matrix_ids`,
`unit_ids`, and `assay_ids`. Analyte/matrix selectors are accepted only for
organismal-exposure domains; unit/assay selectors retain their older supported
schemas. D1 inventories and selects only unit/assay IDs; D2–D6 occurrence
inventories include analyte/matrix/unit/assay IDs. Endpoint/outcome/organ IDs
are not exposure selectors.

Supplied exposure selectors filter native occurrences by source and native JSON
Pointer. Each qualifying occurrence must satisfy the conjunction of every
nonempty selector kind by containing at least one requested ID from each kind.
Coverage then unions the eligible qualifying occurrences and requires every
requested ID to appear in that union. Multiple qualifying occurrences can
collectively cover multiple requested analytes, matrices, units, or assays; one
occurrence need not contain every requested ID. Independent registry hits and
nonqualifying occurrence tuples cannot fill the filtered union. If that union is
empty or inadequate, `exposure_joint_occurrence_gap` identifies requested IDs
absent from it in `joint_occurrence_gap_ids`, and coverage is
`blocked_missing`/missing. QC-only or unobserved assays, unselected occurrences,
nonmeasured/synthetic/inferred occurrences, native status reasons and blocking
reasons remain visible. Genuine not-applicable D6 remains composed
`blocked_insufficient`, not measured-complete release evidence.

Committed pins are:

- native artifact
  `examples/cross_model_safety_ledger/organismal_exposure_empirical.json`:
  **33,391 bytes**, SHA-256
  `452f543d3d2b99ff6ba2e9e5d84c058e7e7a25aa9b1cf4754e6e42ac5e1c9070`;
- request
  `examples/cross_model_safety_ledger/request_organismal_exposure.json`:
  **2,183 bytes**, SHA-256
  `6f34cfe0ccac4f614db017f5173004016a821bcbaf078c8c9561d878263efc6a`; and
- deterministic composed replay: **101,035 bytes**, SHA-256
  `e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374`.

No digest is assigned here to the synthetic input demo. Existing composed
replay hashes remain unchanged:

- original: `ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac`;
- chromatin/multi-omic:
  `69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162`;
- organismal-function:
  `418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c`; and
- pigmentation empirical:
  `e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07`.

Exposure compatibility codes and the seven exposure nonclaims are added only
when an exposure source participates. Composition still reports no public
assessment entrypoint invocation, simulation, calibration, numerical pooling,
parameter transfer, state coupling, or scope-link authentication.

## Nonduplication: exposure/persistence is not host immune response

Administered dose, whole-organism or target-site exposure, off-target
biodistribution, persistence/clearance observations, excretion, shedding, and
environmental release do not measure a host immune response. The separate
human/animal native contract in
[`IMMUNE_PATHOLOGY_EMPIRICAL.md`](IMMUNE_PATHOLOGY_EMPIRICAL.md) accounts acute
reactogenicity, antigen-specific humoral and cellular/graft immunity,
hematologic/lymphoid injury, immune-mediated organ pathology, and
post-cessation resolution/rechallenge.

Neither module substitutes for the other. Exposure or persistence cannot satisfy
D1–D6 immune-pathology observations, antigen/matrix/cell/organ/assay/QC binding,
clinical surveillance, pathology/adjudication, or exact D6 mirrors; immune
biomarkers and clinical immune outcomes cannot supply exposure dose, matrix,
persistence, recovery, or release records. Their ledger adapters preserve
independent native values, cohorts, nonclaims, and resource accounting without
scope pooling, incidence comparison, risk estimation, or a composite score.

**Plants remain in this exposure/environmental-release module only and are
excluded from the human/animal immune-pathology module.** Plant whole-organism
burden, non-target tissue, pollen/soil/water release, and other exposure records
must not be relabeled as human/animal immunogenicity or immune pathology. No
scope establishes exposure safety, host immune safety, tolerability, ecological
safety, clinical readiness, or intervention/environmental authorization.

## Observed implementation and audit verification

Final documentation-audit verification observed **50 native focused tests**,
**90 cross-model ledger tests**, and **947 tests** under both full discovery and
`verify_hub.py`; Ruff, strict deterministic native/ledger replay, stdout/file
equality, exclusive no-clobber/race/dangling-symlink and malformed-input
no-output checks, `git diff --check`, and scoped Wave 21 changed-file secrets
checks were clean. The empty synthetic native artifact and composed output
remained byte-identical without regeneration, and legacy artifact/request pins
and all four earlier composed replay hashes were preserved.

The implementation/audit remediations included exact matrix-bound QC, scoped
formulation/arm binding, direct-exposure analyte restrictions, model-specific
D4/D5/D6 matrices, numeric D6 recovery independent of flags, LOD/LOQ
contradictions, complete treated-arm and critical-D4 selection, D5 full-pair
mirroring and exact cessation schedules, unscheduled/post-final detection,
`callable_amount <= sampled_amount`, positive treated/active-comparator doses,
zero-active vehicle, per-occurrence selector conjunction with multi-occurrence
union coverage, and the D6 all-inapplicable occurrence contradiction. The final
documentation audit also aligned treated-arm timing anchors and cohort-specific
completer-union wording with the implementation. No real measured dataset,
provenance-authenticated source, or biological result was added. This
documentation and the current branch do not claim biological validation or a
published dataset.

## Wave 24 plant regeneration/generational nonduplication

Wave 21 continues to own plant administered dose, whole-organism and non-target-
tissue exposure, persistence/clearance observations, pollen/soil/water or other
environmental release, recovery, and mass-balance accounting. The separate
[`PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md)
contract accounts regeneration pathways, rooting/acclimatization/establishment,
somaclonal genomic/epigenomic instability, regenerated-plant phenotype/function,
reproduction/fertility, clonal cycles, and sexual/apomictic generational outcomes.
It does not duplicate or replace the exposure/persistence/release records above.

Exposure or release is not regenerated-plant establishment, phenotype, fertility,
clonal stability, sexual transmission, or descendant reproduction. Conversely,
plant phenotype is not exposure clearance, agronomic/field efficacy, ecological
safety, or food/feed safety. Field/multi-season performance, environmental
release, food/feed assessment, and cultivar/commercial/environmental-release
readiness remain separate. Neither module supplies a composite agronomic/
ecological score, human aging transfer, clinical claim, or authorization.
