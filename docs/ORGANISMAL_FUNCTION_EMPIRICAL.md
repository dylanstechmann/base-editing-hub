# Organismal-function empirical evidence intake

## Research-only boundary

`basehub assess-organismal-function-evidence` is a deterministic, offline,
pure-standard-library CLI for declared independent-unit organismal physiology
evidence accounting. It validates structured records, links native functional
observations, inventories gaps, reconciles schedules and cohorts, and recomputes
research-completeness gates. It does **not** fit models, convert or compare
cross-assay native values, infer population effects, run simulators or
calibrators, authenticate provenance, or authorize an intervention.

- Input schema: `baseevidence-organismal-function-empirical-input/1`
- Output schema: `baseevidence-organismal-function-empirical/1`
- Implementation: `src/baseevidence/organismal_function_empirical.py`
- Synthetic input: `examples/organismal_function_empirical_demo.json`
- Separate ledger artifacts:
  `examples/cross_model_safety_ledger/organismal_function_empirical.json` and
  `examples/cross_model_safety_ledger/request_organismal_function.json`

The committed input is visibly `SYNTHETIC`, `TEST-ONLY`, and unverified. It has
empty registries/observations, placeholder `SYNTHETIC` pathology organs and
outcome definitions, and null/empty ledger declarations. Its statuses are
`synthetic_only` or `not_assessed`; it cannot pass a measured gate.
TEST-ONLY measured-looking fixtures exist only in tests, are wholly invented,
and prove gate logic without supplying biological evidence. Declared provenance
is unverified. The maximum positive claim is exactly
`eligible_for_scoped_human_review`, and only when all seven native domains are
`measured_complete_for_research_evidence` with empty blocker lists. It is never
clinical efficacy, functional rejuvenation, safety, durable function, clinical
readiness, or intervention authorization.

```sh
# Print canonical JSON without creating a file.
basehub assess-organismal-function-evidence \
  --dataset examples/organismal_function_empirical_demo.json

# Also create a new output; an existing path is never overwritten.
basehub assess-organismal-function-evidence \
  --dataset examples/organismal_function_empirical_demo.json \
  --out artifacts/organismal-function-empirical.json
```

Stdout and `--out` contain identical sorted-key, strict-finite UTF-8 JSON with a
trailing newline. Input reading, validation, accounting, and encoding finish
before output creation. The writer uses exclusive creation, and an existing or
racing output is preserved. Errors use exit 2 without a traceback or partial
output.

## Structured native input

The root contains exact schema/dataset/scope/species/native-time-unit/provenance
fields plus:

- `intervention_metadata`: structured intervention class, delivery-vector and
  reprogramming flags, induction window, regimen, and post-induction follow-up
  safety margin declarations;
- `independent_units`: native biological units, each with measured-or-weaker
  provenance, description, and structured `sex`, `strain_id`, `model_class`, and
  `age_cohort_class`;
- `arms`: treated and comparator arms with explicit unit allocation,
  `comparator_kind`, `control_class`, and `age_matched_to_treated`;
- `endpoints`: study-local endpoint IDs mapped to a functional domain and a
  native direct-functional `role`;
- `assays`: native functional assay registries with directness flags and
  domain-incompatible kind checks;
- `batches`: husbandry, assay-run, and assessment-batch roles;
- `qc_records`: direct measured domain-specific functional assay QC;
- `adverse_outcome_definitions`: study-local outcome IDs mapped to canonical
  adverse outcome kinds;
- `pathology_organs`: study-local organ IDs mapped one-to-one to canonical
  organ kinds in the required multi-organ grid;
- `observations`: globally unique native functional and post-withdrawal records
  with declared arm/unit/endpoint/assay links, exact phase/time, native numeric
  value/unit, provenance, directness flags, and batch IDs; and
- `evidence_ledger`: the seven independent domain declarations and row-derived
  cohorts.

`adverse_outcome_definitions` accepts canonical kinds `mortality`,
`organ_toxicity`, `teratoma`, `dysplasia`, `metaplasia`, `hyperplasia`,
`malignancy`, optional `tumor`, and `other_prespecified_adverse_outcome`.
Required outcomes must cover mortality, organ toxicity, and all five lesion
classes (`teratoma`, `dysplasia`, `metaplasia`, `hyperplasia`, `malignancy`).
`tumor` remains an allowed declared optional outcome; its presence or omission
is reconciled in the ledger inventory without changing required-outcome
semantics.

Input JSON must be UTF-8 with unique object keys and finite numbers. Duplicate
keys, NaN, Infinity, overflowed floats, invalid UTF-8, excessive nesting,
unknown fields, duplicate registry IDs, invalid links, nested/list/null
identifiers, and collection-limit violations fail closed with validation errors.
File input is read in bounded chunks. Canonical registries, ledger rows,
schedules, observations, and outcome records are sorted by explicit stable
identities, so object-key permutation, recursive array reversal, and sorted JSON
round trips preserve native bytes and ledger composition.

## Direct functional endpoint roles and proxy exclusion

This is organism-level physiology, not another molecular-evidence module. A
molecular, resting, histologic, or surrogate endpoint cannot substitute for a
required functional endpoint. The accepted direct-functional roles per domain
are:

| Native domain | Required direct-functional endpoint roles | Native assay kind | Native QC kind |
| --- | --- | --- | --- |
| `organismal_function_empirical.neuromuscular_function` | `strength_function`, `endurance_function`, or `mobility_function` | `neuromuscular_functional_assay` | `neuromuscular_functional_assay_qc` |
| `organismal_function_empirical.cardiopulmonary_reserve` | `exertional_functional_reserve` | `cardiopulmonary_exertional_assay` | `cardiopulmonary_exertional_qc` |
| `organismal_function_empirical.metabolic_homeostasis` | `physiological_challenge_homeostasis` | `metabolic_challenge_assay` | `metabolic_challenge_qc` |
| `organismal_function_empirical.immune_competence` | `functional_immune_challenge_response` | `immune_functional_challenge_assay` | `immune_functional_challenge_qc` |
| `organismal_function_empirical.neurocognitive_function` | `prespecified_functional_behavioral_cognitive_assessment` | `neurocognitive_functional_assessment` | `neurocognitive_functional_assessment_qc` |

Proxy roles such as muscle mass, resting biomarkers, gene expression,
epigenetic age, molecular/pathway/signaling/analyte markers, cell counts,
cytokines, histology, perfusion, patency, editing efficiency, clock shifts,
ex vivo cytolysis, delivery markers, and exploratory behavior fail closed as
non-functional endpoint roles.

Every functional domain declares baseline, intervention, withdrawal, and final
required assessments plus exposure/follow-up durations. Final required horizon
must equal declared follow-up duration exactly. Final observations must occur at
that boundary; earlier points cannot substitute. Functional effect direction
(`higher_is_better` or `lower_is_better`) is a required declared input and any
research relevance threshold is declared or explicitly null; no hidden effect
size or clinical cutoff exists. A measured native change or threshold crossing is
accounting only, not benefit or efficacy.

## Independent units, matched strata, and per-stratum completers

Only independent biological units contribute `n`. Repeat observations,
timepoints, technical replicates, and longitudinal series never increment it.
Each unit has structured `sex`, `strain_id`, `model_class`, and
`age_cohort_class`. `unknown`/`mixed` metadata fails closed; obviously
inconsistent metadata (for example a declared `wild_type_aged` model with
`young_adult` age class) fails closed, while `progeroid` with `aged_adult` is
allowed. Cohorts are matched on the complete
`(sex, strain_id, model_class, age_cohort_class)` tuple.

Every functional domain and durability requires an age-matched negative
comparator (`control_class: negative_control`, `age_matched_to_treated: true`).
Parallel designs require disjoint arm allocation; paired designs require
identical within-unit allocation and `paired_within_unit` accounting. Each
treated arm must have exactly matched negative-comparator strata on the full
four-field tuple. Initially all allocated measured units are counted in the
initial denominator, but at least two **eligible completers** are required per
treated and matched negative-comparator arm in every required stratum:

- functional completers require explicitly non-attrited/non-excluded/
  non-terminal rows, direct measured final horizon values for every required
  endpoint, and measured unit provenance;
- durability completers require explicitly nonterminal disposition, complete
  required post-withdrawal schedule coverage including the declared horizon, and
  measured unit provenance.

Baseline-only attrited, excluded, or terminal units remain in initial
denominators but never count as completers. Per-stratum initial, measured
initial, final-completer, final-assessed, attrited, excluded, and terminal
denominators are reported with explicit per-stratum blockers. Global totals are
descriptive only (`global_totals_descriptive_only: true`).

Hazard/reference arms (`control_class: positive_hazard_reference`) are
supplemental and cannot substitute for a negative comparator. Hazard strata
must correspond to treated strata so they do not introduce unmatched silent
pooling.

## Comparator and durability control scope

Comparator classes and permitted native modalities are:

- `negative_control`: `untreated`, `mock`, `vehicle`, `sham`,
  `mock_withdrawal`, `vehicle_withdrawal`, `sham_withdrawal`, `delivery_vector`,
  `delivery_vector_withdrawal`;
- `positive_hazard_reference`: `hazard_control`, `positive_reference`; and
- `young_reference`: `young_reference`.

Durability requires an explicit `control_applicability` declaration and
rationale for each of `mock_withdrawal`, `vehicle`, `delivery_vector`, and
`young_reference`. Applicable controls require a selected comparator arm with
the matching control class and modality. Non-applicable controls require explicit
structured rationale and must be consistent with the intervention class and
flags. A valid untreated negative comparator is accepted. Positive
hazard/reference arms are supplemental and cannot satisfy the negative
comparator requirement.

Intervention class mapping is enforced:

| Intervention class | Delivery vector | Reprogramming | Required durability controls |
| --- | --- | --- | --- |
| `pharmacological` | false | false | `vehicle`, `mock_withdrawal` |
| `genetic_reprogramming` | true | true | `vehicle`, `mock_withdrawal`, `delivery_vector`, `young_reference` |
| `cell_delivery` | false | false | `vehicle`, `mock_withdrawal` |
| `non_delivery_non_reprogramming` | false | false | none |
| `other` | declared flag | declared flag | none beyond flag-triggered controls |

Vector-delivered flags require `delivery_vector` applicability and a
representation arm; reprogramming flags/classes require `young_reference`
applicability and a representation arm. `genetic_reprogramming` also requires
an applicable induction window and positive post-induction follow-up margin.
Non-applicable declarations cannot launder required controls.

Induction start/end must lie inside declared functional exposure duration;
withdrawal assessments must occur at or after induction end; final horizon
follows induction end; and every functional follow-up must provide the declared
positive post-induction safety margin. A non-applicable intervention must
explicitly declare null timing/payload fields with rationale rather than omit
fields.

## Adverse ITT, multi-organ pathology, and lesion classes

The `adverse_outcomes` domain requires `parallel_independent` allocation with
globally unique independent-unit rows: paired rows that duplicate one organism
across arms are rejected. Rows must exactly equal the structured arm allocation
for all allocated independent units, including non-dosed comparators and the
separate required positive hazard/reference control arms. Every unit row declares
`enrolled`, `dosed`, `surviving`, `early_death`, `necropsied`, `excluded`, and
`terminal_disposition` (`surviving`, `early_death`, or `excluded`; `attrited` is
not a valid adverse ITT terminal disposition). Exact conservation requires
`enrolled == surviving + early_death + excluded`, exactly one terminal category,
and `dosed` implies `enrolled`; early deaths remain retained. Mortality outcome
is reconciled: early death requires mortality present, survival requires
mortality absent; excluded and unknown outcomes stay explicit null/unknown and
unknown blocks. Missing is distinct from measured absence (`present=false`) and
unknown (`present=null`).

Pathology requires one study-local organ ID mapped to each of the eight
canonical organ kinds: liver, kidney, pancreas, gut, lung, skin, brain, and
hematopoietic tissue. Every row requires direct measured blinded site-specific
multi-organ assessments for every declared organ and direct measured adjudicated
cause assessment. Required outcomes cover mortality, organ toxicity, teratoma,
dysplasia, metaplasia, hyperplasia, and malignancy; `tumor` is optional/declared.
Missing outcome records and null/unknown outcomes remain blockers. Outcomes and
ITT dispositions are reported separately by cohort stratum with per-stratum
enrolment/known/unknown/missing denominators; global totals are descriptive only.
Removing any required organ kind, organ coverage, lesion kind, or row-level
outcome fails closed.

## Durability and washout boundary

Durability uses the same direct-functional endpoint role contract as functional
domains and must reconcile the exact endpoint set required by all five
functional domains. Washout must be declared positive and starts after the
maximum declared functional follow-up boundary (not a shorter schedule horizon);
durability follow-up and required assessment times must be at or after that
boundary, and final durability horizon must equal durability follow-up. At least
two distinct prespecified post-withdrawal times per completer endpoint are
required, with actual direct measured coverage at every prespecified time and
the final horizon. Earlier peak responses, molecular persistence, or continued
exposure cannot substitute. Rebound definition is prespecified; completer
nonresponse/rebound/loss outcomes are explicit and nonresponse with
rebound/loss is contradictory; valid terminal attrition/exclusion outcomes are
inapplicable rather than unknown.

## Provenance and evidence status

Every observation carries `measured`, `synthetic`, `derived`, or `model`
provenance plus direct empirical/measurement flags. Direct measured status
requires measured observation provenance, measured assay provenance, and both
directness flags. Independent-unit provenance is separately required; a
measured root or assay cannot launder a synthetic, derived, model, or non-direct
record. QC and durability control/arm declarations are directness- and
scope-checked. Each gate reports `not_assessed`, `insufficient`,
`synthetic_only`, `inferred_only`, or
`measured_complete_for_research_evidence`. `gate_passed_for_research_evidence`
is true only with no blockers, all required occurrences direct measured, and
exactly `measured_complete_for_research_evidence`.

## Cross-model safety ledger adapter

`compose-safety-evidence-ledger` accepts the exact native schema and
structurally verifies it with `SourcePlan` / `verify_emitted_report_v1`
(checking exact native identities, conservation, gates, claims, and mirrors
without live `_build_report` re-execution or calling the public assessment
entrypoint). Exact report bytes and SHA-256 pins are
mandatory. The adapter retains compact snapshots for all seven domains,
per-observation and per-unit statuses, pathology grid and cohort summaries, and
per-row adverse outcome reconciliation. Requirements support exact
`endpoint_ids`, `outcome_ids`, `organ_ids`, `unit_ids`, and `assay_ids` in
addition to existing ID kinds. Outcome inventory is the union of required
outcomes, declared definitions, and actual row records; every inventoried
outcome is reconciled against every applicable nonexcluded ITT row and stratum.
Omitted rows materialize canonical missing statuses distinct from measured
absence and unknown; partial optional coverage blocks. Exact scope labels remain
declared/unverified. No parameter transfer, metric pooling, state coupling,
conflict averaging, or composite score is permitted.

The separate committed artifacts are:

- `examples/cross_model_safety_ledger/organismal_function_empirical.json`
  (90,246 bytes; SHA-256
  `619adaec0c36aa7063137aabc29d814be0073af075c13ea3420dd1770e572184`);
- `examples/cross_model_safety_ledger/request_organismal_function.json`
  (1,832 bytes; SHA-256
  `538f84287c4cbe1bf4310aed0cb9c57b749ad4f11e557106c1727a644c0670f9`);
- `examples/organismal_function_empirical_demo.json` (13,485 bytes; SHA-256
  `345b14528e47478bd245eeb92d927579c0250914629595e58b3cb60d570c604c`);
  and the deterministic composed replay is 114,534 bytes with SHA-256
  `418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c`.

```sh
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_organismal_function.json
```

The original `request.json`, all pre-Wave-19 source artifacts, and their replay
hashes are unchanged. Composition flags remain
`simulation_models_rerun=false`, `calibration_rerun=false`,
`public_assessment_entrypoints_invoked=false`, and the frozen compatibility flag
`empirical_assessments_recomputed_for_native_validation=true` (no live
`_build_report` re-execution occurs). No conflict
winner or composite readiness is permitted.

## Resource limits

Finite graph-wide caps are checked before output creation: 32,000,000 input
bytes; JSON nesting 128; 128 independent units; 128 arms; 128 endpoints; 128
assays; 128 batches; 1,024 QC records; 8,192 observations; 256 observations per
independent unit; 128 adverse outcome definitions; 64 pathology organs; 4,096
ledger rows per domain; 128 schedule assessments; 512 retained gap records per
domain; at most 100,000 required combinations per domain and 200,000 graph-wide;
20,000 blocking reasons during and after gate materialization; and 64,000,000
serialized output bytes. `resource_usage` records used/limit values and marks
budget checks as pre-materialization/encoding checks.

## Nonclaims and readiness

`research_completeness.human_review_status` can only reach
`eligible_for_scoped_human_review`; `maximum_positive_claim` is exactly
`eligible_for_scoped_human_review` or `none`. Every readiness flag remains false:
`organismal_function_established`, `durable_function_established`,
`adverse_outcome_safety_established`, `rejuvenation_established`,
`clinical_safety_established`, `clinical_efficacy_established`, `clinical_ready`,
and `intervention_authorized`.

Machine-readable nonclaims (all `claim_supported: false`):

| Code | Boundary retained |
| --- | --- |
| `organismal_functional_endpoint_not_proxy_or_molecular_substitute` | Muscle mass, resting biomarkers, expression, epigenetic age, molecular/pathway, cell counts, cytokines, histology, and surrogates cannot substitute for functional endpoints. |
| `declared_direction_and_threshold_are_inputs_not_defaults` | Direction is required and threshold is declared or null; no hidden assay cutoff exists. |
| `measured_effect_or_threshold_crossing_not_efficacy_or_readiness` | A measured change or threshold crossing is not clinical efficacy, rejuvenation, safety, restoration, or readiness. |
| `independent_units_are_only_n` | Repeat assessments, timepoints, technical replicates, and series never increase n. |
| `direct_measured_provenance_is_unverified` | Measured, direct, source, comparator, schedule, pathology, blinding, and scope declarations are inventoried, not authenticated. |
| `schedule_reconciliation_is_not_benefit` | Schedule/cohort completeness and favorable points are accounting only, never benefit, safety, or durability. |
| `adverse_outcome_accrual_is_not_safety` | Full ITT, multi-organ pathology/cause, mortality, tumor, organ-toxicity, and lesion accounting is not adverse-outcome freedom or safety. |
| `post_withdrawal_durability_not_molecular_persistence_or_early_peak` | Durability requires every declared post-withdrawal time and the final horizon; molecular persistence, continued exposure, or early peaks cannot substitute. |
| `no_population_effect_or_composite_score` | No population effect, cross-assay composite, pooled arm metric, or aggregate readiness is fitted/inferred. |
| `no_cross_domain_offset_or_composite_score` | No cross-domain offset, surrogate substitution, pooled effect, composite function score, or aggregate readiness is computed. |
| `no_clinical_safety_efficacy_or_readiness` | No clinical safety, efficacy, restoration, rejuvenation, readiness, intervention, or human use is established or authorized. |

Biological/clinical claim gates are always false, and `nonclaims` are retained in
both native and composed reports. Declared provenance and scope remain
unverified; no real measured dataset or clinical result is claimed.

## Nonduplication: immune competence is not immune pathology

The `organismal_function_empirical.immune_competence` domain requires the direct
`functional_immune_challenge_response` endpoint described above. It is a
physiological function scope, not a substitute for reactogenicity,
antigen-specific humoral or cellular/graft immunity, hematologic/lymphoid injury,
immune-mediated organ pathology, or post-cessation resolution/rechallenge.
Those six human/animal native scopes are documented separately in
[`IMMUNE_PATHOLOGY_EMPIRICAL.md`](IMMUNE_PATHOLOGY_EMPIRICAL.md).

Neither module can fill the other's gates. Cytokines, complement, antibodies,
cell counts, histology, or an immune biomarker cannot replace a functional
immune challenge response; a functional challenge response cannot replace
direct immune-pathology observations, cohorts, pathology/adjudication, or exact
D6 mirrors. Cross-model composition keeps both scopes separate and permits no
pooling or composite safety score. Complete-looking records in either module
remain unverified research accounting for at most scoped human review, never
immune competence, immune safety, tolerability, clinical efficacy/readiness, or
intervention authorization.

## Verification

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_organismal_function_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v
uvx ruff check src tests
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -B scripts/verify_hub.py
```

Focused tests exercise all seven gates, the visible synthetic demo, direct
functional/proxy role checks, matched four-field strata, per-stratum final and
post-withdrawal n>=2 with baseline-only terminal units excluded, comparator/
control class and durability control mapping, intervention/induction timing and
safety margins, exact follow-up/washout boundaries, full ITT conservation and
mortality reconciliation, eight-organ/lesion pathology coverage and unknown
semantics, missing/null/absent distinctions, canonical recursive reordering,
strict resource caps, forged-report rejection, metadata/QC/assay validity,
malformed CLI inputs, stdout/file equality, exclusive no-clobber output, private
ledger revalidation, exact ID gaps, optional-outcome omissions, and recursive
ledger replay. The independent audit history comprises ten initial findings,
three closure findings, and two final findings, all remediated, with final clean
closure.

Inspect the machine-generated contract (`required_root_keys`, enums, `NONCLAIMS`,
selectors, and limits) via `basehub schema --contract organismal_function_empirical`.
