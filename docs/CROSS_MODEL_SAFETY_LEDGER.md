# Cross-model safety evidence ledger

## Scope and non-claims

`compose-safety-evidence-ledger` is a **pure-standard-library, deterministic,
offline, CLI-only, read-only composer** for reports that already exist. It
pins exact report bytes, inventories native identifiers and evidence/gate
vocabularies, and places those declarations next to one another for audit.
It never runs a simulator or calibrator and never invokes public empirical assessment entrypoints. Native empirical validation is transparently recomputed through the private builder; no biological evidence is created.

The composer does **not** couple biological states, transfer parameters, pool
numerical metrics, average conflicts, convert units, select a preferred source,
or compute a safety/readiness score. Scope labels and measured-looking
provenance remain declared and unverified. Model trajectories remain
`present_model_only` synthetic evidence and cannot satisfy empirical gates.

Input schema: `baseevidence-cross-model-safety-ledger-input/1`.
Output schema: `baseevidence-cross-model-safety-ledger/1`.

## Offline command and committed synthetic example

`examples/cross_model_safety_ledger/` contains the original six small, visibly
synthetic report artifacts and byte/hash-pinned `request.json`, including the
compact `clonal_spatial_empirical.json` emitted by `assess-clonal-evidence`.
A separate `chromatin_multiomic_empirical.json` and
`request_chromatin_multiomic.json` add the seven-domain chromatin/multi-omic
adapter without editing the original request or any original source artifact.
A further separate `organismal_function_empirical.json` and
`request_organismal_function.json` add the seven-domain organismal-function
adapter without editing those earlier requests or artifacts. All IDs,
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
```

The command prints the same JSON to stdout with or without `--out`. It performs
no network access, credential access, browser action, simulation, or
calibration. All request and source validation finishes before `--out` is
created. Output is sorted-key, strict-finite, bounded UTF-8 JSON with a trailing
newline. The writer uses a same-directory temporary file, flush/fsync, and an
exclusive hard link, so an existing output—including a racing creation—is never
clobbered. Ingestion or validation errors use the normal CLI exit-2 path and do
not create the requested output.

## Input schema

The root object has exactly four fields:

| Field | Rule |
| --- | --- |
| `schema_id` | Exactly `baseevidence-cross-model-safety-ledger-input/1`. Unknown versions fail closed. |
| `ledger_id` | Unique caller label for this composition. |
| `reports` | Nonempty bounded array of byte-pinned source declarations. |
| `claims` | Nonempty bounded array of conjunctive claim requests. |

Each report declaration has exactly:

- a unique `source_id`;
- `path`, resolved relative to the resolved request file's directory;
- expected raw byte count `bytes`;
- 64-character lowercase `sha256`; and
- a declared, unverified `scope_id`.

The resolved target must remain below the request directory, including every
symlink resolution. Absolute paths, `..` escapes, and symlinks that resolve
outside are refused. Directories, FIFOs, devices, sockets, and other special
files are not reports. The pre-open `st_dev`/`st_ino` pair must exactly match
the opened file's `fstat`, so a symlink swapped between validation and open is
rejected rather than allowed to escape containment. The reader uses bounded
chunks and verifies both exact raw byte count and SHA-256. Whitespace-only
changes therefore change the pin and must be explicitly repinned; semantic
JSON equality is not byte equality.
Output retains only the byte count/digest and caller IDs, never the source's
absolute path.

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
schemas rather than silently reinterpreted. A requirement has no scope field:
it inherits the enclosing claim's exact `scope_id`. Empty or omitted ID arrays
impose no additional ID restriction. Expressions, unit conversions, arbitrary
mapping keys, and caller-defined evidence mappings are not accepted.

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
- `organismal_function_empirical.adverse_outcomes`; and
- `organismal_function_empirical.post_withdrawal_durability`.

### Exact supported report versions

Only these source schemas are accepted, with a secondary exact
`model_kind`/`analysis_kind` check:

- `baseevidence-clonal-dynamics-simulation/1`;
- `baseevidence-spatial-clonal-simulation/1`;
- `baseevidence-epigenetic-dynamics-simulation/1`;
- `baseevidence-epigenetic-calibration/1`;
- `baseevidence-pigmentation-dynamics-simulation/1`;
- `baseevidence-clonal-spatial-empirical/1`;
- `baseevidence-chromatin-multiomic-empirical/1`; and
- `baseevidence-organismal-function-empirical/1`.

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
retaining `declared_unverified` and `scope_authenticated: false`. Its native
validator reconstructs the strict declared-input view and exactly revalidates
unit/region/clone/locus/assay identities, directness, regional and unit cell
partitions, animal/function/durability cohort conservation, row-derived
summaries, sample-LOD bounds, native gates, claim gates, readiness, and
inference mirrors. This validation explicitly recomputes the private empirical
builder; it does not call the public empirical assessment entrypoint or any
simulator/calibrator. Forged statuses, counts, bounds, gates, directness,
readiness, or numeric boolean lookalikes therefore fail closed. Native snapshots
retain exact region gaps and every measured, synthetic, inferred, insufficient,
unevaluable, or not-assessed occurrence. See
[`CLONAL_SPATIAL_EMPIRICAL.md`](CLONAL_SPATIAL_EMPIRICAL.md).

The chromatin/multi-omic adapter likewise requires exact scope-label equality
and byte pins, then privately rebuilds every native identity, registry,
independent-unit/arm link, directness flag, QC declaration, multi-omic pairing,
cohort summary, domain gate, nonclaim, and readiness mirror. It inventories all
seven native domains with compact summaries, per-observation statuses, and
per-domain independent-unit provenance assessments. Synthetic, derived, and
model units therefore remain visible blockers rather than being laundered by
measured-looking observations.
Exact `feature_ids`, `cell_type_ids`, and `perturbation_ids` participate in the
same missing-ID, mixed-provenance, duplicate, and contradictory-source rules as
the older native ID kinds. Native chromatin, off-target, RNA,
translation/protein, lineage, pathology, and physiology values remain separate;
cross-schema comparisons authorize no normalization, parameter transfer,
metric pooling, state coupling, averaging, or composite score. See
[`CHROMATIN_MULTIOMIC_EMPIRICAL.md`](CHROMATIN_MULTIOMIC_EMPIRICAL.md).

The organismal-function adapter likewise requires exact scope-label equality and
byte pins, then privately rebuilds all seven native domains, matched
`(sex, strain_id, model_class, age_cohort_class)` strata, per-stratum final and
post-withdrawal completer denominators, full ITT/adverse documents, eight-organ/
lesion pathology, intervention/control metadata, schedules, gates, nonclaims,
and readiness mirrors. It supports exact `endpoint_ids`, `outcome_ids`,
`organ_ids`, `unit_ids`, and `assay_ids`. Adverse outcome inventory is the
canonical union of required IDs, declared definitions, and actual row records;
every inventoried outcome is reconciled against every applicable nonexcluded ITT
row and stratum, with missing, unknown, and measured absence kept distinct.
Native functional values remain native and separate; no proxy/molecular
substitution, cross-model normalization, parameter transfer, metric pooling,
state coupling, or composite score is authorized. See
[`ORGANISMAL_FUNCTION_EMPIRICAL.md`](ORGANISMAL_FUNCTION_EMPIRICAL.md).

All JSON inputs must be UTF-8 with unique object keys and finite numbers.
NaN, Infinity, non-JSON values, invalid UTF-8, non-object reports, and excessive
nesting fail closed. Missing or unknown evidence is never converted to zero.

## Output inventory and byte pins

`sources[]` is sorted by `source_id`. Each entry contains:

- exact schema and native model/analysis kind;
- raw `bytes` and `sha256`;
- `scope_id`, `scope_provenance: declared_unverified`, and
  `scope_authenticated: false`;
- native scenario, clone, region, locus, axis, series, feature, cell-type, perturbation, endpoint, outcome, organ, independent-unit, and assay identifier inventories as applicable, plus exact required-region inventories;
- native comparison direction and semantic snapshots;
- native domain inventories with JSON Pointers, covered-ID inventories,
  native evidence snapshots, native gate snapshots, and native gate booleans;
- native claim gates/readiness where those schemas carry them; and
- native limitations.

Coverage and conflict references contain `source_id`, raw `sha256`, and a JSON
Pointer into that exact report. These refs provide an audit trail without
publishing a filesystem path or claiming that a pointer authenticates biology.

`composition` explicitly records read-only juxtaposition,
`simulations_rerun: false`, `simulation_models_rerun: false`,
`calibration_rerun: false`, `public_assessment_entrypoints_invoked: false`,
`empirical_assessments_recomputed_for_native_validation: true`,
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
- native evidence statuses and native gate declarations;
- exact missing `region_ids`, `locus_ids`, `axis_ids`, and, for the chromatin
  adapter, `feature_ids`, `cell_type_ids`, and `perturbation_ids`, and, for the
  organismal adapter, `endpoint_ids`, `outcome_ids`, `organ_ids`, `unit_ids`,
  and `assay_ids` sets plus prefixed `gap_ids`;
- deterministic `blocking_codes` and human-readable blocking reasons; and
- any associated conflict IDs.

A requirement matches only a source with the same native domain and exact
`scope_id`. A domain found only under another scope yields
`blocked_scope_mismatch`, not coverage. No matching domain yields
`blocked_missing`. Missing requested IDs remain explicit gaps even when the
rest of the native gate is complete.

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
  safety/efficacy/readiness, or intervention authorization.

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

`readiness.nonclaim_codes` and the corresponding `nonclaims` records are stable
machine-readable nonclaims, each with `claim_supported: false`:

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
| `organismal_functional_endpoint_not_proxy_or_molecular_marker` | Organismal functional endpoints are not interchangeable with proxies or molecular/resting markers (added when an organismal source is present). |
| `functional_effect_direction_threshold_declared_not_clinical` | Declared effect direction and research threshold are inputs, not clinical efficacy or readiness (organismal sources). |
| `durability_requires_horizon_not_molecular_persistence_or_early_peak` | Post-withdrawal durability requires declared functional times and the final horizon, not persistence or early peaks (organismal sources). |
| `adverse_outcome_accounting_not_safety` | Complete ITT and multi-organ pathology/cause accounting is not adverse-outcome safety (organismal sources). |

## Resource bounds

Current caps are deliberately finite and checked before output creation:

- request: 4,000,000 bytes;
- each source: 64,000,000 bytes;
- aggregate declared source bytes: 128,000,000 bytes;
- reports: 16; claims: 32; requirements per claim: 64; total requirements: 256;
- each requested ID array: 256 unique IDs; JSON nesting: 128;
- pairwise compatibility records: at most 120 with the report cap; and
- serialized output: 32,000,000 bytes including the trailing newline.

`resource_usage` records used/limit values for these collections and marks the
serialized cap as checked at encoding. Native snapshots are bounded by the
source pins and the final output cap. No source is silently skipped to fit a
budget; any excess is an ingestion error.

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

## Focused verification

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_chromatin_multiomic_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_organismal_function_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v
ruff check src tests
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
