# Immune-pathology empirical evidence intake

## Research-only boundary

`basehub assess-immune-pathology-evidence` is a pure-Python-standard-library,
offline, deterministic CLI for declared-record, independent-unit human/animal
immune-pathology evidence accounting. It validates native identities, registries,
administrations, observations, assay QC, pathology and adjudication records;
reconciles exact schedules and independent cohorts; inventories gaps; and
recomputes six research-completeness gates. It does **not** create biological
evidence or authenticate provenance. It runs **no biological model**, estimates
**no immune risk**, performs **no incidence comparison**, and computes **no
composite safety, efficacy, tolerability, or readiness score**.

- Input schema: `baseevidence-immune-pathology-empirical-input/1`
- Output schema: `baseevidence-immune-pathology-empirical/1`
- Analysis kind:
  `offline_deterministic_immune_pathology_independent_unit_evidence_accounting`
- Implementation: `src/baseevidence/immune_pathology_empirical.py`
- Synthetic failing input: `examples/immune_pathology_empirical_demo.json`
- Separate ledger artifact and request:
  `examples/cross_model_safety_ledger/immune_pathology_empirical.json` and
  `examples/cross_model_safety_ledger/request_immune_pathology.json`

The current demo is visibly **SYNTHETIC TEST-ONLY**, unverified, and
**animal** scoped. Its registries and observations are empty, every native gate
is `not_assessed`, research completeness fails, and its maximum positive claim
is `none`. It is not human, plant, iris, hair-follicle, graft, clinical, or
biological evidence. TEST-ONLY measured-looking human and animal fixtures in
native and ledger tests are wholly invented gate tests; their `measured` labels
do not authenticate a source or supply a biological result. This agent-run
accounting belongs to the owner's personal hobby and learning project and does
not imply owner-performed wet-lab, animal, human, or clinical work.

```sh
# Print canonical JSON without creating a file; this demo fails closed.
basehub assess-immune-pathology-evidence \
  --dataset examples/immune_pathology_empirical_demo.json

# Also create a new output; an existing path is never overwritten.
basehub assess-immune-pathology-evidence \
  --dataset examples/immune_pathology_empirical_demo.json \
  --out artifacts/immune-pathology-empirical.json
```

Stdout and `--out` contain identical compact, sorted-key, strict-finite UTF-8
JSON with exact decimal lexemes and a trailing newline. Input reading,
validation, accounting, and bounded streaming encoding finish before output
creation. The writer uses exclusive creation; an existing, dangling-symlink, or
racing output is preserved. Errors use exit 2 without a traceback or partial
output.

## One native scope and intervention-derived applicability

One report declares exactly one `species_id`, one `model_class` (`human` or
`animal`), one intervention/formulation **or** cell/tissue graft, one
administration route, one target site, one regimen, and one native `time_unit`.
Arms must reconcile to those route/site/regimen and formulation/graft identities.
**Plants are excluded from this module.** Plant exposure, persistence,
excretion, shedding, and environmental release remain in
[`ORGANISMAL_EXPOSURE_EMPIRICAL.md`](ORGANISMAL_EXPOSURE_EMPIRICAL.md); they do
not become human/animal immune-pathology evidence by relabeling.

### Exact input root-key contract

Unknown or missing root fields fail closed (`REQUIRED_INPUT_KEYS` = 24 keys; `OPTIONAL_INPUT_KEYS` = `[]`). Inspect the machine-generated schema via `basehub schema --contract immune_pathology_empirical`.

| Field group | Exact root keys |
| --- | --- |
| Identity & scope | `schema_id`, `dataset_id`, `scope_id`, `species_id`, `model_class`, `research_scope` |
| Intervention & context | `intervention`, `regimen`, `administration_route`, `target_site`, `time_unit` |
| Cohorts & registries | `strata`, `arms`, `independent_units`, `antigens`, `matrices` |
| Administrations, assays, QC & observations | `administration_records`, `requirements`, `assays`, `qc_records`, `observations` |
| Provenance, ledger & boundary | `provenance`, `evidence_ledger`, `limitations` |

`delivery_kind` is `non_graft` or `cell_or_tissue`. Non-graft delivery requires
a formulation identity and null graft/graft-organ identities; cell/tissue
delivery requires explicit graft and graft-organ identities. Applicability is
derived from the intervention, not silently inferred from a favorable result:

- `editor_used` requires an `editor` antigen and declared/selected `editor_null`
  comparator scope;
- `vector_used` requires a `vector` antigen and `vector_only` comparator scope;
- `payload_used` requires a `payload` antigen; and
- cell/tissue delivery requires a `graft` antigen, `unmodified_graft` comparator
  scope, and graft-specific cellular, rejection, function, and pathology scope.

An inapplicable antigen, graft requirement, or comparator scope also blocks;
applicability cannot be erased by omission. Registry `other` antigens remain
separate. Antigen identity, matrix, cell type, organ, isotype, native cutpoint,
assay, native unit, collection mode, and exact time never transfer to another
scope.

Treated and comparator arms must cover the same declared strata. Every required
control kind must occur **within every treated stratum**, including a matched
`untreated`, `mock`, `vehicle`, or `route` negative control. Controls cannot be
pooled across strata. Every declared treated arm and negative/control arm must
be selected; a `positive_hazard` arm is supplemental and cannot replace matched
negative controls. Parallel designs require disjoint allocations; paired designs
require exactly the same within-unit treated/comparator allocation. Cross-domain
arm selections and primary nonterminal common-completer allocations must agree.
No species, route, regimen, antigen, matrix, cell, organ, arm, stratum, or time
pooling or scope transfer is performed.

## Six independent native domains

The accepted domain identifiers and direct-measurement boundaries are exactly:

| Gate | Native domain | Required native evidence and non-substitution rule |
| --- | --- | --- |
| D1 | `immune_pathology_empirical.acute_systemic_and_local_reactogenicity` | Separate `local_clinical`, `systemic_clinical`, and `physiological` observations plus direct `cytokine`, `complement`, and `innate` measurements. Clinical scores cannot replace molecular measurements; cytokine/complement/innate measurements cannot replace clinical or physiological reactogenicity. Exposure is not a host response, and no single observation subset establishes a clinical syndrome or tolerance. |
| D2 | `immune_pathology_empirical.antigen_specific_humoral_immunogenicity` | For **every declared antigen**, separate longitudinal `binding_antibody` and `neutralizing_antibody` requirements with exact antigen, serum/plasma matrix, isotype, native assay cutpoint, assay, and QC. Binding does not substitute for neutralization, and one antigen/isotype/matrix does not substitute for another. Baseline and every primary administration time are required. |
| D3 | `immune_pathology_empirical.antigen_specific_cellular_and_graft_immunity` | Direct `antigen_specific_cellular` evidence for every antigen with explicit cell type and within-organism linkage. Cell/tissue delivery additionally requires `alloreactivity`, `graft_rejection_clinical`, and `graft_rejection_functional`. `polyclonal_stimulation`, `bulk_cytokine`, and `ex_vivo_cytolysis` remain ex-vivo proxies and cannot establish antigen-specific in-vivo rejection or pathology. |
| D4 | `immune_pathology_empirical.hematologic_and_lymphoid_injury` | Distinct `circulating_counts`, `blood_smear`, `cytopenia`, and `immune_cell_depletion` observations in blood. Animal reports also require terminal `marrow_cellularity`, `spleen_cellularity`, `thymus_cellularity`, and `draining_node_cellularity` in matching tissue/organ matrices. Circulating hematology is not lymphoid-tissue assessment, and cell counts are not clinical immune outcomes. |
| D5 | `immune_pathology_empirical.immune_mediated_organ_pathology` | Structured clinical surveillance for `hypersensitivity`, `autoimmunity`, `immune_complex_disease`, `vasculitis`, `ocular_skin_immune_injury`, and `target_organ_immune_injury`, plus `graft_pathology` when applicable. Animals additionally require blinded, site-specific terminal histopathology. Clinical observation and tissue pathology are distinct requirements; biomarkers or a clinical score cannot substitute for either. Declared organ/role inventories cannot collapse into the target organ. |
| D6 | `immune_pathology_empirical.post_cessation_resolution_and_rechallenge` | Exactly one late mirror for every D1–D5 primary requirement, preserving its full native scope, plus a clinical `rechallenge_outcome` when rechallenge applies. Late persistence, resolution, and rechallenge accounting is not functional durability, rejuvenation, efficacy, safety, tolerability, or graft acceptance. |

Each domain has its own gate, blockers, gaps, observation assessments, cohort and
common-completer maps, and native summary. Every declared requirement must be
selected and prespecified. Missing evidence remains `not_assessed`; attempted
but weak evidence remains `insufficient`; synthetic records remain
`synthetic_only`; derived/model records remain `inferred_only`. A complete
measured declaration is `measured_complete_for_research_evidence`, not a
biological or clinical conclusion. Positive and negative findings remain visible
without implying automatic harm or safety.

## Native matrix, organ, assay, and QC binding

Requirements bind role, antigen, matrix, cell type, organ, outcome kind, isotype,
assay cutpoint, native unit, collection mode, schedule, and mirror identity.
Observations must exactly match the requirement's domain, collection mode,
unit/arm allocation, isotype, matrix, cell type, native unit, and scheduled time.
D3 observations must link to their exact source organism and use the required
`antigen_specific`, `polyclonal`, `bulk`, or `not_applicable` stimulation
specificity. Assays must have the role-appropriate kind, quantitative flag,
matrix appropriateness, measured provenance, and direct empirical/measurement
flags.

Native role/matrix constraints include:

| Native role group | Required matrix or identity boundary |
| --- | --- |
| D1 local/systemic/physiological, graft clinical/functional rejection, and rechallenge outcome | `clinical`; graft roles also preserve the exact graft organ. |
| D1 cytokine/complement/innate | `serum`, `plasma`, or `blood`. |
| D2 binding/neutralizing antibody | `serum` or `plasma`, plus exact antigen, isotype, and native cutpoint. |
| D3 antigen-specific cellular/alloreactivity and ex-vivo proxies | A native cell-containing matrix (`cells`, `blood`, `marrow`, `spleen`, `thymus`, `draining-node`, `graft`, or `target`), with exact antigen/cell identity where applicable. |
| D4 circulating counts/smear/cytopenia/depletion | `blood`. |
| D4 marrow/spleen/thymus/draining-node cellularity | The same named tissue matrix and matching organ; these cannot be relabeled as blood or another tissue. |
| D5 clinical surveillance | `clinical` with an explicit organ; target injury preserves the target organ and graft pathology preserves the graft organ. |
| D5 terminal pathology | A tissue matrix matching the declared organ, not `clinical`, serum, plasma, blood, or cells. Non-hypersensitivity organ pathology cannot be relabeled `systemic`. |

QC is keyed by exact `(assay_id, antigen_id, matrix_id, cell_type, component)`
identity; duplicate identities and conflicting QC fail closed. Every assay needs
direct measured-provenance, passed `specificity`, `sensitivity`,
`positive_controls`, and `negative_controls`. Quantitative assays additionally
require `cutpoint`, `lod`, `precision`, `matrix`, and `stability`. D3 direct,
alloreactive, and proxy cellular assays additionally require
`stimulation_background` and `viability`. QC for one antigen/matrix/cell/assay
tuple cannot rescue another, and QC-only or unobserved assays are not measured
coverage.

## Native values, bounds, unknowns, and technical artifacts

Quantitative native values are finite, nonnegative exact decimals in the declared
native unit; qualitative findings retain bounded native text. No unit conversion,
normalization, fold-rise inference from zero/unknown/bounded baselines, or
cross-assay clinical-score substitution occurs. Measured records must use an
explicit detection status:

- `positive` requires a positive quantitative value or nonnull qualitative
  finding; a quantitative value below its exact LOD or LOQ blocks;
- `negative` requires a native result, not null;
- `observed_zero` requires exact numeric zero and cannot carry LOD/LOQ bounds;
- `below_lod` and `below_loq` require null `native_value` and the corresponding
  positive native bound; LOD cannot exceed LOQ; and
- nonmeasured `not_assessed`, `unknown`, `unevaluable`, or `conflicting` records
  require null value/bounds and `not_applicable` detection.

Below-LOD/LOQ results are measured bounds, **not zero, seronegativity, absence,
resolution, or clearance**. Missing, null, unknown, conflicting, unevaluable,
synthetic, derived, model, proxy, QC-failing, and duplicate records never become
negative, zero, resolved, or measured evidence. Wells, dilutions, sections,
lesions, assays, technical replicates, and timepoints are inventoried as
technical artifacts and never increase independent organism `n`.

Measured provenance and directness are checked independently at the dataset,
domain, independent-unit, assay, observation/administration, QC, surveillance,
pathology, and adjudication levels. A measured root or assay cannot launder a
synthetic, derived, model, proxy, or nonmeasured record. Declared provenance,
identity, allocation, schedule, blinding, specialty review, cause adjudication,
and source locators remain unauthenticated.

## Independent units, terminal cohorts, ITT, and adjudication

Only independent organisms/recipients contribute `n`. Serial samples and all
technical artifacts remain attached to that unit. For every selected arm and
stratum, accounting intersects eligible units across every requirement, exact
scheduled time, collection mode, and separately allocated terminal cohort.
Normally at least **two** measured-provenance independent common completers are
required per arm/stratum/requirement/time/terminal-cohort scope. Declared common
completers must equal the derived intersections; disjoint survivors cannot be
stitched across times, modes, cohorts, or D1–D5 domains.

The independent-unit registry's `cohort_id` is authoritative for D4/D5/D6
terminal accounting. Ledger terminal-cohort identity must match it. Separate
terminal cohorts cannot be pooled to reach `n >= 2`; two distinct one-animal
terminal cohorts remain two `n = 1` scopes. Terminal observations must match the
unit's exact terminal time and cohort.

A narrow exception applies only to a **retained-early-death-only D4/D5 terminal
scope**: when that scope is outside every scheduled terminal requirement time
and every unit in the exact terminal-cohort/time scope is an early death with
retained complete terminal pathology, minimum `n` is **1**. It is not a general
single-survivor exemption. Early deaths remain in ITT and early-death accounting
and are never final or post-cessation survivors/completers. Early death,
withdrawal/loss, exclusion, and unknown disposition must be coherent and carry
reasons; contradictory late observations block rather than turning an early
death into a survivor.

Animal terminal D4/D5 and D6 mirrors require complete nonexcluded ITT necropsy
and terminal-observation coverage for treated **and** comparator animals. The
minimum of two is not permission to omit other allocated animals. D5 and its D6
terminal mirrors require measured clinical surveillance, measured blinded and
site-specific pathology review, and exact per-group cause adjudication. The D5
`adjudicated_n`/ID inventory is derived for each arm/stratum and cannot be
supplied by a pooled total or another group. Human D5 requires measured clinical
surveillance, cause adjudication, and independent specialty adjudication.

### Human clinically obtained tissue is not a fabricated biopsy requirement

Humans are **never required to undergo a fabricated research biopsy or
necropsy** to satisfy this schema. A human report without D4 tissue requirements
can complete with pathology review `not_applicable` where appropriate. When
clinically obtained human D4 tissue is included, it must use clinical collection
mode and clinical source context, with explicit `clinical_tissue_applicable`
and a dedicated clinical justification. It also requires measured clinical
surveillance, measured site-specific pathology review, and an exact D6 mirror of
the D4 tissue requirement. Human terminal/research-necropsy shortcuts are not
accepted. D5 human clinical surveillance and independent specialty/cause
adjudication remain separate from any such tissue record.

## D6 exact mirrors, cessation, late follow-up, and rechallenge

Every D1–D5 primary requirement has exactly one D6 mirror. The mirror preserves
role, antigen, matrix, cell type, organ, outcome kind, isotype, assay cutpoint,
native unit, and collection mode; a missing, duplicate, changed, or nonprimary
mirror blocks. Role-specific assay kinds and exact QC bindings are re-evaluated
for mirrored observations. Terminal mirrors retain the same necropsy,
pathology-review, surveillance, adjudication, disposition, and
independent-cohort requirements as their primary scopes.

D6 `last_administration_time` and `cessation_time` must both exactly equal the
**actual final treated administration**, including an applicable rechallenge.
`final_horizon` must be strictly after actual cessation and no earlier than the
maximum applicable D1–D5 follow-up or observation time. Every D6 requirement's
schedule must:

- contain only times strictly after cessation;
- contain at least **two** post-cessation assessments, including the exact final
  horizon; and
- have no assessment later than that final horizon.

A repeat-dose regimen requires an explicit applicable rechallenge design and an
exact rechallenge time after the final primary administration. Surviving units
need exactly one coherent rechallenge administration record and clinical
rechallenge outcome coverage. Only a coherent single-exposure design may declare
rechallenge not applicable, with null rechallenge time and no rechallenge
records/requirements. **Rechallenge non-applicability never omits D6 late
follow-up or its post-cessation completers.**

## Strict parser, exact Decimal, output, and resource limits

Input is bounded, chunked, regular-file UTF-8 JSON with unique object keys and
finite numbers. Duplicate keys, NaN/Infinity, invalid UTF-8, excessive nesting or
nodes, oversized integers/decimals, unknown fields, duplicate registry IDs,
invalid links, and collection-limit violations fail closed. JSON integers are
parsed in bounded nine-digit chunks independently of interpreter integer-string
limits. Exact `Decimal` parsing and arithmetic govern schedules, administration
and cessation times, native values, LOD/LOQ comparisons, and final-horizon
decisions without binary-float rounding or dependence on the active decimal
context.

Finite graph-wide limits are:

- **32,000,000 input bytes** and **64,000,000 native serialized output bytes**;
- JSON nesting **128** and **1,000,000 JSON nodes**;
- **4,000 JSON-integer digits**, **4,000 native-decimal digits**, absolute
  native-decimal exponent **4,000**, and absolute native numeric magnitude at
  most **`1e300`**;
- **128 each** independent units, arms, strata, antigens, matrices, and assays;
- **512 requirements**;
- **4,096 QC records** and **4,096 administration records**;
- **65,536 observations total** and **4,096 observations per independent unit**;
- **4,096 evidence-ledger rows per domain** and **128 schedule assessments** per
  schedule;
- **1,000,000 required combinations**, precharged graph-wide before required
  combination materialization, and **1,000,000 candidate scopes**, precharged
  before per-group schedule probes;
- **20,000 blocking reasons graph-wide**, checked during and after gate
  materialization; and
- **512 retained gaps per domain**, with total gap counts and truncation
  retained.

`resource_usage` records limits, use, per-domain required-combination and
candidate-scope charging, reason use, gap truncation, and encoding checks. The
canonical encoder streams sorted-key JSON to a counting sink and aborts at the
output ceiling rather than recursively materializing subtree bytes. Encoding
finishes before exclusive no-clobber creation, so validation or encoding failure
creates no partial report. Structural/conservation
emitted-report validation (`verify_emitted_report_v1`) checks exact native
identities, schedules, values, QC, cohorts, gates, claims, readiness,
summaries, and resource mirrors (without live `_build_report` re-execution);
forged reports fail closed.

## Maximum claim and permanent nonclaims

The maximum native positive claim is exactly
**`eligible_for_scoped_human_review` only when all six native domains are
measured complete with no blockers**; otherwise it is exactly **`none`**.
Research completeness is not biological validation or clinical support.

Every readiness flag is permanently false:

`immune_safety_established`, `immunological_inertness_established`,
`tolerability_established`, `allograft_acceptance_established`,
`functional_rejuvenation_established`, `clinical_safety_established`,
`clinical_efficacy_established`, `clinical_ready`, and
`intervention_authorized`.

All ten machine-readable nonclaims have `claim_supported: false` and these exact
boundaries:

| Code | Meaning retained by the implementation |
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

## Nonduplication with other native evidence guides

These modules are complementary, not interchangeable:

- Functional immune challenge/competence belongs to
  [`ORGANISMAL_FUNCTION_EMPIRICAL.md`](ORGANISMAL_FUNCTION_EMPIRICAL.md), not to
  D1–D6 immune-pathology accounting. Cytokines, antibodies, cell counts, or
  pathology do not substitute for a functional immune challenge response.
- Clone counts, regional sampling, clonal extent, and oncogenic outcomes belong
  to [`CLONAL_SPATIAL_EMPIRICAL.md`](CLONAL_SPATIAL_EMPIRICAL.md). D4/D5 immune
  injury and D3 graft rejection are not clone-count or oncogenic-outcome
  measurements, and neither native scope substitutes for the other.
- Dose, exposure, biodistribution, persistence/clearance observations, and
  environmental release belong to
  [`ORGANISMAL_EXPOSURE_EMPIRICAL.md`](ORGANISMAL_EXPOSURE_EMPIRICAL.md).
  Exposure or persistence is not a host immune response. Plants remain in that
  exposure/environmental-release module and are excluded here.
- Ocular/skin pigmentation, visible color, melanocyte/melanin state, ocular or
  skin tissue function, and cosmetic post-withdrawal durability belong to
  [`PIGMENTATION_EMPIRICAL.md`](PIGMENTATION_EMPIRICAL.md) and the
  [iris application boundary](../applications/iris-color-change.md). D5
  `ocular_skin_immune_injury` is immune-pathology accounting, not pigmentation
  or cosmetic efficacy; D6 resolution/rechallenge is not pigmentation D7
  durability, normalized pigment-pool persistence, or iris durability.
- Cosmetic iris and hair applications establish **no efficacy, safety,
  tolerability, immunological inertness, or graft acceptance** from this native
  accounting or its ledger adapter. Hair/follicle graft research likewise cannot
  infer allograft acceptance from ex-vivo cytolysis, pigmentation, exposure, or
  review eligibility.

## Cross-model safety ledger adapter

`compose-safety-evidence-ledger` accepts only the exact native output schema and
analysis kind. It requires exact source raw bytes, byte count, lowercase SHA-256,
and matching report/request scope labels. At ledger ingress, single-pass
`SourcePlan` (`verify_emitted_report_v1`) structurally verifies each immune
source and checks native conservation invariants once without live
`_build_report` re-execution, the public immune assessor, another public
assessor, a simulator, or a calibrator. Execution flags retain
`public_assessment_entrypoints_invoked: false`,
`simulation_models_rerun: false`, `calibration_rerun: false`, and the frozen
compatibility flag `empirical_assessments_recomputed_for_native_validation: true`
(no live `_build_report` re-execution occurs).

```sh
# Print the separate composed JSON without creating a file.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_immune_pathology.json

# Also create a new output; an existing path is never overwritten.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_immune_pathology.json \
  --out artifacts/immune-pathology-safety-ledger.json
```

The adapter preserves native observations and observation assessments, exact
QC records/assessments, independent-unit/registry and administration records,
strata/cohorts, common-completer maps, D6 mirrors/schedules/summaries,
nonclaims, readiness and inference boundaries, and native `resource_usage`.
Research coverage is at most measured-complete declared evidence for scoped
review. Biological/clinical claims always remain
`blocked_biological_or_clinical_nonclaim`, and all biological/clinical/readiness
flags remain false. Conflicting or identical/ambiguous sources never select a
winner, average, or majority-vote.

### Exact selector conjunction and occurrence union

Immune requirements accept exact unique selector kinds **`antigen_ids`,
`matrix_ids`, `cell_type_ids`, `endpoint_ids`, `outcome_ids`, `organ_ids`,
`unit_ids`, and `assay_ids`**. Empty or omitted arrays add no ID restriction.
Each selector occurrence is identified by source and native JSON Pointer.

For a request with any nonempty selector, **each qualifying occurrence must
satisfy the conjunction of every nonempty selector kind**, containing at least
one requested ID from every such kind. The composer then **unions the qualifying
occurrences** for requested-ID coverage. Multiple qualifying occurrences can
collectively cover multiple requested IDs; one occurrence need not contain every
requested ID, but no requested ID may be absent from the union. Independent
registry hits and unrelated occurrence tuples cannot be stitched into an
apparently complete antigen/matrix/cell/endpoint/outcome/organ/unit/assay
combination.

An empty or inadequate union emits **`immune_joint_occurrence_gap`** and lists
missing tuple IDs in **`joint_occurrence_gap_ids`** using exact `kind:id`
entries, with `blocked_missing`/missing coverage. QC-only assays, unobserved
identifiers, unselected occurrences, and synthetic, inferred, proxy,
QC-failing, not-assessed, or otherwise unmeasured occurrences remain visible
with native pointers/status/reasons and cannot satisfy measured coverage.

Immune conditional compatibility codes and all ten native nonclaims are added
only when an immune source participates. Immune-schema source JSON uses the
native exact-Decimal/bounded-integer parser, and exact-Decimal output encoding
is selected only for a composition containing an immune source. **When no immune
source participates, legacy source parsing, nonclaim inventory, and output bytes
remain unchanged.** No scope pooling, parameter transfer, biological-state
coupling, conflict averaging, incidence comparison, composite score, or
safety/harm inference is added.

### Composer-specific work limits and existing ceilings

The immune adapter retains native resource usage and adds composer-specific
precharged limits:

- aggregate immune **candidate scopes: 1,000,000**, summed from exact native
  mirrors before claim coverage;
- immune **selector occurrences: 1,000,000**, charged before occurrence
  filtering; and
- immune **selector/gap work: 8,000,000**, also charged before occurrence
  filtering.

The existing composer ceilings remain separate: request **4,000,000 bytes**;
each source **64,000,000 bytes**; aggregate declared source bytes
**128,000,000**; **16 reports**, **32 claims**, **64 requirements per claim**,
**256 total requirements**; **256 unique IDs per requested-ID array**; JSON
nesting **128**; at most **120 pairwise compatibility records** with the report
cap; and serialized composed output **32,000,000 bytes** including the trailing
newline. Request/source validation completes before output creation; composed
stdout/file bytes are identical and exclusive no-clobber/race handling preserves
existing outputs.

### Verified Wave 22 pins

The completed pre-publication gate verified these **Wave 22 pins**:

- native artifact
  `examples/cross_model_safety_ledger/immune_pathology_empirical.json`:
  **44,441 bytes**, SHA-256
  `40dc8fc0ce96bbba1363ea1408e9e0ee8b5b3cf357dd89694ef85725a95e38e2`;
- request
  `examples/cross_model_safety_ledger/request_immune_pathology.json`:
  **2,383 bytes**, SHA-256
  `f3468a9a17931143a3204f7913f3becae2edbe84008436f5bbfaf839aa0601da`; and
- deterministic composed replay: **119,949 bytes**, SHA-256
  `2b70e8526d9b15d5d813d41d9b905ba2f958c50194e2ae79ff09898b26fb3072`.

No digest is assigned here to the synthetic input demo. All **15 prior
artifact/request pins** and all **five prior composed replay hashes** were
preserved unchanged.

## Full verification green; Wave 22 checkpoint configuration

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

The focused checks also cover native and adapter contracts, strict parsing and
exact Decimal behavior, private native revalidation, occurrence-selector gaps,
conditional nonclaims, and legacy-byte preservation. The Wave 22 checkpoint
configuration is branch `wave/immune-pathology-empirical-2026-12-18` with
annotated tag `checkpoint/wave22-immune-pathology-empirical-2026-12-18`. No
commit hash or push/publication assertion is embedded here; the external
checkpoint manifest is the publication and remote-state record.

Inspect the machine-generated contract (`required_root_keys`, enums, `NONCLAIMS`,
selectors, and limits) via `basehub schema --contract immune_pathology_empirical`.
The 24 required root keys are: `administration_records`,
`administration_route`, `antigens`, `arms`, `assays`, `dataset_id`,
`evidence_ledger`, `independent_units`, `intervention`, `limitations`,
`matrices`, `model_class`, `observations`, `provenance`, `qc_records`, `regimen`,
`requirements`, `research_scope`, `schema_id`, `scope_id`, `species_id`,
`strata`, `target_site`, and `time_unit`. Python API callers of
`assess_immune_pathology_empirical_input` may pass exact `Decimal` or finite
numeric inputs, receive normalized `Decimal` values inside returned
dictionaries, and should serialize via `encode_immune_pathology_empirical`
rather than `json.dumps`.

This record adds
no real measured dataset, provenance-authenticated source, biological
experiment, safety conclusion, or clinical result.
