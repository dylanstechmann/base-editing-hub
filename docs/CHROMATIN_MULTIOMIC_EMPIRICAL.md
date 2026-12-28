# Chromatin and multi-omic empirical evidence intake

## Research-only boundary

`basehub assess-chromatin-evidence` is a deterministic, offline,
pure-standard-library CLI for declared independent-unit evidence accounting.
It validates structured records, links native observations, inventories gaps,
and recomputes research-completeness gates. It does **not** fit models, normalize
or compare cross-assay values, infer population effects, run simulators or
calibrators, authenticate provenance, or authorize an intervention.

- Input schema: `baseevidence-chromatin-multiomic-empirical-input/1`
- Output schema: `baseevidence-chromatin-multiomic-empirical/1`
- Implementation: `src/baseevidence/chromatin_multiomic_empirical.py`
- Synthetic input: `examples/chromatin_multiomic_empirical_demo.json`

The committed input is visibly `SYNTHETIC`, `TEST-ONLY`, and unverified. Its
chromatin-shaped status declaration remains `synthetic_only`; the other six
domains are explicitly `not_assessed`. It cannot pass a measured gate.
TEST-ONLY measured-looking fixtures exist only in tests, are wholly invented,
and prove gate logic without supplying biological evidence.

```sh
# Print canonical JSON without creating a file.
basehub assess-chromatin-evidence \
  --dataset examples/chromatin_multiomic_empirical_demo.json

# Also create a new output; an existing path is never overwritten.
basehub assess-chromatin-evidence \
  --dataset examples/chromatin_multiomic_empirical_demo.json \
  --out artifacts/chromatin-multiomic-empirical.json
```

Stdout and `--out` contain identical sorted-key, strict-finite UTF-8 JSON with a
trailing newline. Input reading, validation, accounting, and encoding finish
before output creation. The writer uses exclusive creation, and a racing
existing output is preserved. Errors use the CLI's exit-2 path without a
traceback or partial output.

## Structured native input

The root contains exact schema/dataset/scope/tissue/native-time-unit/provenance fields plus:

- `independent_units`: biological units and their native `cell_type_id`;
- `perturbations` and `perturbation_units`: every aliquot, library, construct,
  or longitudinal series links exactly one independent unit and perturbation;
- `arms`: structured treated/comparator allocations, comparator kinds, and
  perturbation-unit membership;
- `features`: native feature registries, including a **separate** off-target
  locus registry and a native physiological endpoint;
- `assays` and `batches`: native assay/cell-type declarations and explicit
  culture, sequencing, library-preparation, processing, and nuclei-isolation
  roles;
- `multiomic_links`: optional valid within-independent-unit pairings;
- `qc_records`: native ATAC/snATAC and off-target coverage QC;
- `observations`: globally unique native observations with per-record
  provenance, `direct_empirical`, and `direct_measurement` flags; and
- `evidence_ledger`: seven independent domain declarations and row-derived
  animal/function/durability cohorts.

Native values and units and `null` are retained. ATAC, RNA,
translation/protein, pathology, and physiology values are never numerically
compared with one another. Unknown values and denominators remain `null`, not
zero. Fraction and clonal-selection records preserve numerator and assessed
denominator; a numerator greater than its denominator is invalid, while an
unknown denominator blocks the affected gate.

Input JSON must be UTF-8 with unique object keys and finite numbers. Duplicate
keys, NaN, Infinity, overflowed floats, invalid UTF-8, excessive nesting,
unknown fields, duplicate registry IDs, invalid links, nested/list/null
identifier containers, and collection-limit violations fail closed with
validation errors rather than uncaught type failures. File input is read in
bounded chunks. Both native and ledger CLIs return exit 2 without a traceback,
stdout, or output file for these failures. Canonical registries are sorted by
explicit stable primary identities—not by mapping key order. In particular,
perturbation units always sort by `perturbation_unit_id`, so object-key
permutation, recursive array reversal, and sorted JSON round trips preserve
native bytes and ledger composition.

## Independent-unit and design accounting

Only independent biological units contribute `n`. Timepoints, nuclei, wells,
libraries, aliquots, constructs, technical replicates, and longitudinal series
never increment it. Every domain explicitly declares either:

- `parallel_independent`: every required treated/comparator arm pair must have
  disjoint independent-unit allocation; or
- `paired_within_unit`: required arms must share the same declared units, with
  within-unit comparisons counted once rather than doubled.

Complete accounting requires **at least two measured-provenance independent
units per required treated/comparator arm**, not two pooled across arms. Every
contributing unit's own `measured`/`synthetic`/`derived`/`model` provenance is
propagated into `independent_unit_assessments`, its domain gate, and the native
ledger. A measured root, assay, or observation cannot launder a nonmeasured
unit. One donor with many libraries remains `n=1`; one treated and one
comparator unit remains `n=1` in each arm. A `declared_matched` text label
without structured comparator observations cannot pass. Pairing across
unrelated donors is not a valid multi-omic link.

For every molecular domain, **each treated arm × each required comparator arm ×
each declared batch role** is inspected independently for perfect confounding.
A second treated arm cannot hide behind a first arm's shared batches, and a
matched culture batch cannot cancel a sequencing-batch confound. Missing
molecular batch assignments and non-same-batch mock/vehicle comparisons remain
explicit blockers.

## Provenance and evidence status

Each observation carries `measured`, `synthetic`, `derived`, or `model`
provenance and both directness flags. Direct measured status requires measured
observation provenance, measured assay provenance, and direct empirical/direct
measurement flags on both. A measured root or assay cannot launder a synthetic,
derived, model, or non-direct observation. QC and cell-composition handling are
also directness-checked. Independent-unit provenance is a separate required
input to direct measured accounting; synthetic, derived, and model units remain
nonmeasured in every domain and in exact ledger identifier statuses.

Every gate reports one of:

- `not_assessed`;
- `insufficient`;
- `synthetic_only`;
- `inferred_only`; or
- `measured_complete_for_research_evidence`.

`gate_passed_for_research_evidence` is true only when there are no blockers,
all required occurrences are direct measured, and status is exactly
`measured_complete_for_research_evidence`. Status and boolean cannot contradict.
Mixed provenance blocks every affected domain even if another measured-looking
record exists.

## Seven separate native gates

No composite safety or readiness score is computed.

| Native domain | Required research-accounting coverage |
| --- | --- |
| `chromatin_multiomic_empirical.chromatin_state` | Baseline/intervention/post-withdrawal direct measurements for every required feature/cell type/arm/unit; ATAC or snATAC with cell-type-specific TSS enrichment, FRiP, nucleosomal periodicity, and mitochondrial-fraction QC; somatic versus pluripotency enhancers; H3K9me3, H3K27me3, LAD, and LINE-1/ERV roles; same-batch mock/vehicle plus failed-reprogramming or catalytically inactive comparators; direct cell-composition stratification or deconvolution. |
| `chromatin_multiomic_empirical.off_target_chromatin_changes` | Separate required off-target locus features and baseline/final direct coverage in declared relevant cell types with mock, vehicle, or matched-control comparators and off-target QC. A hazard-control arm cannot substitute. On-target and sequence-level-only features cannot satisfy it. Non-detection never yields `off_target_free` or safety. |
| `chromatin_multiomic_empirical.transcriptional_translational_effects` | Independent RNA and translation_or_protein subgates plus full-domain within-unit multi-omic linkage. Layers must share a perturbation unit or an explicit valid within-independent-unit link. RNA-only cannot satisfy the full domain; unrelated donor matching cannot link layers. Only mock, vehicle, or matched-control observations satisfy comparator scope; hazard control cannot substitute. |
| `chromatin_multiomic_empirical.lineage_specificity` | Baseline/final lineage TF and terminal-effector retention; separate exogenous-vector and endogenous pluripotency markers; off-lineage and dedifferentiated fractions; karyotype/CNV/aneuploidy and TP53/oncogene clonal-selection assessed denominators; matched controls and cell-composition handling. Function never overrides these requirements. |
| `chromatin_multiomic_empirical.oncogenic_outcomes` | Exact equality between structured `(unit_id, arm_id)` allocation and ITT rows, with mandatory `parallel_independent` disjoint terminal-animal cohorts (paired oncology is intentionally rejected rather than accepted-but-unsatisfiable). Dosed/surviving/early-death/necropsied/excluded consistency; at least two covered units per required arm; complete direct final blinded multi-organ pathology for **every non-excluded required treated/comparator/hazard animal, whether dosed or not**; early-death retention; positive exposure/follow-up; and scoped controls. Properly inapplicable excluded pathology does not block when enough other covered units remain. |
| `chromatin_multiomic_empirical.tissue_function` | A prespecified native tissue-specific physiological endpoint distinct from chromatin, clocks, RNA, and surrogates; nonnull baseline/final native values/times within exposure/follow-up windows; final coverage exactly at the declared final follow-up horizon; at least two initially and finally assessed measured-provenance units per required arm; matched comparator observations; disjoint final-assessed/attrited/excluded accounting. |
| `chromatin_multiomic_empirical.post_withdrawal_durability` | Exact function endpoint identity, positive declared washout duration after the function final horizon, follow-up bounds, every prespecified required time, distinct direct measured timestamps, at least two nonnull post-withdrawal measurements per completer, and a direct measured assessment at or through the final required horizon. Early points cannot replace a required time or imply durability. Attrition/exclusion/nonresponse/rebound/loss stay explicit; nonresponse with rebound/loss is contradictory, while valid measured nonresponse or rebound/loss classifications remain research accounting only. Correctly inapplicable attrited/excluded outcomes are not unknown. |

QC kinds are assay-checked before gate evaluation: TSS enrichment, FRiP,
nucleosomal periodicity, and mitochondrial fraction accept only ATAC or snATAC;
`off_target_coverage_qc` accepts only `chromatin_off_target`. RNA, protein,
pathology, sequence-only, and ordinary ATAC records cannot substitute for the
wrong native QC role.

A requirement gap blocks only its native domain. For example, missing FRiP
blocks chromatin state, not tissue function; RNA-only blocks the full
transcription/translation domain while retaining a separately visible RNA
subgate; and missing treated necropsy blocks oncogenic outcomes without being
converted to a favorable result.

## Claims and readiness

A complete measured-looking report can only set
`research_completeness.human_review_status` to
`eligible_for_scoped_human_review`. It does not authenticate the declarations
or establish chromatin fidelity, off-target safety, lineage specificity,
oncogenic safety, function restoration, durable function, rejuvenation,
clinical safety, clinical efficacy, clinical readiness, or intervention
authorization. Every biological/clinical readiness flag remains false.

Machine-readable `nonclaims` preserve these boundaries, including independent
unit counting, native assay incompatibility, `null=unknown`, unverified measured
provenance, RNA/translation separation, off-target non-absence, lineage versus
function, cohort completeness versus safety, and the absence of population
effects or a composite score.

## Cross-model safety ledger adapter

`compose-safety-evidence-ledger` accepts the exact native report schema and
validates it structurally and checks native conservation invariants via
`SourcePlan` / `verify_emitted_report_v1` without live `_build_report`
re-execution or invoking the public assessment entrypoint. Exact report byte
count and SHA-256 pins are mandatory. The adapter
retains compact domain summaries, native gates, per-ID occurrence statuses,
independent-unit provenance assessments, and all seven domains. Requirements support exact `feature_ids`,
`cell_type_ids`, and `perturbation_ids`; genes/proteins are never overloaded
into `axis_ids`.

The separate committed artifacts are:

- `examples/cross_model_safety_ledger/chromatin_multiomic_empirical.json`
  (49,699 bytes; SHA-256
  `108f9eacf549265d397b01bd831f9b18761bae2712e240443c707f4f99f687ab`); and
- `examples/cross_model_safety_ledger/request_chromatin_multiomic.json`.

```sh
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_chromatin_multiomic.json
```

The original `request.json`, all original source artifacts, and their replay
hashes are unchanged. The composition flags remain
`simulation_models_rerun=false`, `calibration_rerun=false`,
`public_assessment_entrypoints_invoked=false`, and the frozen compatibility flag
`empirical_assessments_recomputed_for_native_validation=true` (structural/conservation
validation runs without live `_build_report` re-execution). No parameter
transfer, metric pooling, state coupling, averaging, conflict winner, or
composite readiness is permitted.

## Resource limits

Current graph-wide caps are finite and checked: 32,000,000 input bytes; JSON
nesting 128; 128 independent units; 128 perturbations; 2,048 perturbation
units; 128 arms; 512 features; 256 assays; 256 batches; 8,192 observations;
256 observations per independent unit; 1,024 QC records; 256 multi-omic links;
4,096 animal/function/durability rows; and 64,000,000 serialized output bytes.
Strings, native values, required schedules, requested IDs, and retained gap
inventories are separately bounded. Before any Cartesian coverage product is
materialized, the validator enforces at most 100,000 required combinations per
domain and 200,000 graph-wide. Gate construction stops at 20,000 blocking
reasons, and graph-wide reason totals are checked again after each domain.
`resource_usage` records these used/limit values; output size is checked during
streaming encoding.

## Verification

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_chromatin_multiomic_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_clonal_spatial_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v
uvx ruff check src tests
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -B scripts/verify_hub.py
```

Tests include per-domain independent-unit provenance propagation and native
ledger blocking; exact oncogenic ITT allocation, non-dosed final coverage,
parallel-only validation and valid exclusions; every required durability time,
distinct timestamps, function follow-up bounds and positive washout; wrong
RNA/protein/pathology/ATAC QC roles; second-treated-arm batch confounding;
domain-specific comparator substitution; valid and contradictory nonresponse/
rebound/loss classifications; nested/list/null identifier fuzz through both
CLIs; pre-materialization graph budgets; valid paired-cohort replay; one-donor/
many-library and split-arm inflation; unknown denominators; missing features/
QC/composition; RNA-only and unlinked layers; synthetic observations under
measured assays; native report forgery; early-death retention; strict JSON/
resource limits; stdout/file equality; and exclusive no-clobber behavior. Wave 17 regression tests additionally prove that mixed
provenance blocks regional sampling and that early clonal durability points do
not cover the declared horizon while the original pinned reports replay
byte-for-byte.

## Contract discovery and exact `NONCLAIMS`

Inspect live contract metadata (`required_root_keys`, enums, `NONCLAIMS`,
selectors, and limits) via `basehub schema --contract chromatin_multiomic_empirical`.

All 13 machine-readable `NONCLAIMS` codes (each permanently `claim_supported: false`)
are: `chromatin_completeness_not_chromatin_fidelity`,
`cohort_completeness_not_oncogenic_safety`,
`declared_measured_provenance_is_unverified`,
`durability_completeness_not_durable_function`,
`function_completeness_not_restoration`, `function_never_overrides_lineage`,
`independent_units_are_only_n`,
`native_assay_values_are_not_normalized_or_compared`,
`no_clinical_safety_efficacy_or_readiness`,
`no_population_effect_or_composite_score`, `null_remains_unknown`,
`off_target_coverage_not_absence_or_safety`,
`rna_only_not_translation_or_linked_multiomics`.
