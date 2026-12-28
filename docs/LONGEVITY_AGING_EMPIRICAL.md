# Longevity and aging empirical evidence accounting

## Native research-only contract

`basehub assess-longevity-aging-evidence` is an offline, deterministic,
Python-standard-library record assessor. It inventories declared independent
human/animal organism records and recomputes research-record completeness. It does
**not** fit Kaplan–Meier, hazard, frailty, recovery, incidence, or composite-score
models; authenticate provenance; convert ages; transfer results across species or
models; or establish efficacy, safety, human relevance, or readiness.

- Input schema: `baseevidence-longevity-aging-empirical-input/1`
- Output schema: `baseevidence-longevity-aging-empirical/1`
- Analysis kind:
  `offline_deterministic_longevity_aging_independent_unit_evidence_accounting`
- Module: `src/baseevidence/longevity_aging_empirical.py`
- Native tests: `tests/test_longevity_aging_empirical.py`
- Synthetic failing input: `examples/longevity_aging_empirical_demo.json`

The committed example is visibly **SYNTHETIC TEST-ONLY**. Its registries and
observations are empty, core domains are `not_assessed`, conditional domains have
structured prospective `not_applicable` rationales, and its maximum claim is
`none`. It contains no measured-looking biological result. Complete human and
animal fixtures exist only in native tests and are wholly invented TEST-ONLY gate
fixtures; their `measured` labels do not authenticate a source or create a
biological experiment. This agent-run accounting belongs to the owner's personal
hobby and learning project and implies no owner-performed wet-lab, animal, human,
or clinical work.

Wave 25 adds the separate cross-model ledger integration, exact artifact/request/
composed pins, package version `0.9.7`, and release records described below. These
add no clinical or biological claims and do not broaden the native evidence scope.

## Command and output behavior

```sh
basehub assess-longevity-aging-evidence --dataset <JSON> [--out <PATH>]
```

For the failing synthetic demo:

```sh
basehub assess-longevity-aging-evidence \
  --dataset examples/longevity_aging_empirical_demo.json

basehub assess-longevity-aging-evidence \
  --dataset examples/longevity_aging_empirical_demo.json \
  --out artifacts/longevity-aging-empirical.json
```

Stdout and `--out` contain identical compact, recursively sorted, strict-finite
UTF-8 JSON with exact decimal values and one trailing newline. Loading,
validation, accounting, private report reconstruction, exact comparison, and
bounded iterative encoding finish before output creation. The destination uses
exclusive creation: an existing file, dangling symlink, or racing creator is
never overwritten. Errors use exit 2 without a traceback or partial stdout.

## Exact input envelope

Unknown or missing fields fail closed (`REQUIRED_INPUT_KEYS` = 29; `OPTIONAL_INPUT_KEYS` = `[]`). Inspect the machine-generated contract via `basehub schema --contract longevity_aging_empirical`. The root has exactly:

| Field group | Exact fields |
| --- | --- |
| Identity | `schema_id`, `dataset_id`, `scope_id`, `species_id`, `taxonomic_class`, `model_class` |
| Native intervention/time | `intervention`, `time_origin`, `time_unit`, `maximum_primary_followup` |
| Scope/provenance | `research_scope`, `provenance` |
| Allocation and independence | `strata`, `arms`, `assignment_components`, `independent_units` |
| Terminal and survival accounting | `terminal_dispositions`, `risk_intervals`, `source_aggregates` |
| Native challenge/pathology/durability | `challenges`, `pathology_protocol`, `pathology_records`, `withdrawal_design` |
| Evidence records | `requirements`, `assays`, `qc_records`, `observations`, `evidence_ledger` |
| Caller boundary | `limitations` |

`model_class` is exactly `human` or `animal`. One report binds one species,
taxonomic class, model/intervention/formulation, native time unit, and exact time
origin. Progeroid, xenograft, ordinary-aging, animal, and human scopes remain
separate; the assessor performs no conversion or pooled lifespan claim.

`intervention` has exactly `intervention_id`, `formulation_id`, `editor_used`,
`vector_used`, `payload_used`, and `description`. Editor, vector, and payload use
require corresponding `editor_null`, `vector_only`, and `vehicle` control scopes;
controls cannot be invented for absent components.

`research_scope` has exactly `description`, `required_control_kinds`,
`domain_applicability`, and `rationale`. Every D1–D5 applicability entry has
exactly `applicable`, `rationale`, `arm_ids`, `stratum_ids`, `challenge_ids`, and
`durable_domain_codes`. D1/D2/D4 are the overall core scope. D3 is conditional on
a named challenge design. D5 is conditional on an actual withdrawal/final-
administration durability design and must declare at least D1 and D4 mirrors;
D2/D3 appear exactly when durable benefit is claimed for those domains. An N/A
entry requires empty scope lists and a prospective rationale. Populated records
under N/A block rather than being laundered away. This includes domain assays,
QC and mirror records, challenge/sham-bearing organism or pathology identities,
and withdrawal designs. Every challenge/sham/run reference must resolve to the
declared registry regardless of applicability; humans cannot acquire fabricated
challenge or sham identities while D3 is N/A.

Every provenance object has exactly `record_kind`, `source_description`, and
`source_locator`. Kinds are `measured`, `synthetic`, `derived`, `model`, or
`qc_only`. Direct empirical/measurement flags are independently required on
assays, observations, pathology, and QC. A measured root cannot launder a
synthetic, derived, model, proxy, indirect, or QC-only contributing record.

## Independence, strata, allocation, and controls

Strata preserve exact `stratum_id`, `species_id`, `taxonomic_class`, `site_id`,
`sex`, `strain_or_model_id`, `disease_or_progeroid_class`, `start_age`,
`time_origin`, `provenance`, and `description`. Arms preserve role, control kind,
formulation, and exact enrolled/allocated organism IDs. Assignment components
and organisms retain actual assignment, housing, husbandry, site, litter, cage,
and challenge-run identities.

Only independent people/animals contribute organism n. Visits, sections, assays,
cages, litters, runs, sites, and technical repeats never add n. At least two
independent organisms **and** two independent assignment/husbandry components are
required per exact arm/stratum. This is only a record-completeness floor, never
power. Actual shared aliases form exact-stratum, cross-arm connected components.
Parallel arms sharing cage, litter, husbandry, or challenge-run components fail
closed rather than inflating n. Assay and necropsy batches are also graphed:
disjoint arm-specific multi-organism components are blockers whether they occur
in every arm or asymmetrically in only one arm, and regardless of component count.
Singleton-per-organism assays are not treated as shared components.

For each arm, `allocated_unit_ids` must exactly equal the unit-registry members
whose `arm_id` matches and `allocated=true`; the global allocation owner map must
cover exactly those organisms. Cross-arm assignments and omissions are rejected.
A unit cannot be enrolled or allocated twice to manufacture a paired-design
denominator.

Treated and matched negative controls must occur within every exact stratum.
Global pooling, young references, and positive-hazard references do not satisfy
this requirement. Animal cage/litter/husbandry/site/challenge-run and assay or
necropsy-batch arm aliasing fails closed. Human records cannot acquire fabricated
animal housing, sham, biopsy, or necropsy requirements; missing native human
ascertainment still blocks.

## One authoritative terminal disposition and survival conservation

Every organism has exactly one terminal disposition with an authoritative
`death`, `censor`, `destructive_sampling`, `valid_exclusion`, `loss`, or `unknown`
category, exact event/censor age and time where known, death/censor subtype,
last-known-alive reconciliation, scheduling, reason, provenance, and description.
Early death is death, not censoring or exclusion. Destructive sampling is separate.
Unknown remains unknown/null, never zero, negative, survival, or absence. An
unknown censor subtype remains a completeness blocker.

Exact native chronology requires both
`event_age-entry_age == event_time-entry_time` and the equivalent
last-known-alive equality. D4 measured organ/disease detection cannot exceed the
organism's attained/terminal age. These comparisons use exact coefficient and
exponent integer arithmetic, so caller decimal precision and Rounded/Inexact traps
cannot change a verdict.

D1 and its D5 mirror require complete interval records. For every interval:

```text
prior risk + new entrants
  = next risk + deaths + censors + destructive samples
    + valid exclusions + losses + unknowns
```

Entrant and exit categories remain disjoint where required; risk sets chain
without gaps, deletion, double counting, or survivor replacement. The first and
last boundaries exactly match the native primary or withdrawal scope. The final
risk set closes through explicit outcomes/right censoring. Death, scheduled
sacrifice, destructive sampling, loss, administrative censoring, valid exclusion,
and unknown are not interchangeable. Source medians, means, maxima, and p-values
may be inventoried in `source_aggregates`, but never substitute for unit-complete
all-cause events, censoring, full distribution, and risk-set conservation.
Post-entry survival cannot be relabeled as birth-to-death lifespan.

Survival and disposition accounting is phase-aware. A primary administrative
censor at the exact primary boundary may precede any supported later authoritative
disposition, including death or prescheduled sacrifice. The final disposition
remains singular, and the later outcome must appear in matching D5 ITT risk and
pathology/cause mirrors. `primary_boundary_censor_before_later_outcome_unit_ids`
keeps that phase boundary explicit.

A pre-cessation outcome is carried into the D5 origin as an ITT entrant with an
already observed outcome, not as post-cessation exposure. It remains visible in
`phase_origin_outcome_unit_ids` and in the final authoritative disposition; it is
never deleted to make the D5 interval conserve. Post-death health assessments
require `competing_death`; post-sacrifice assessments require
`competing_destructive_sampling`. Event-time pathology at its attained age is
valid, while later scheduled pathology horizons use explicit competing pathology
with null ascertainment denominator. Other genuinely independent survivors must
still satisfy the two-completer floor without masking these competing outcomes.

## Five native domains

| Gate | Exact domain key | Required accounting |
| --- | --- | --- |
| D1 | `longevity_aging_empirical.full_survival_and_lifespan` | Unit-complete all-cause event/censor and last-known-alive records, exact time origin and ages/times, full survival distribution, risk-set conservation, and preserved right censoring. |
| D2 | `longevity_aging_empirical.longitudinal_healthspan_and_frailty` | The same D1 cohort identities/dispositions; direct within-unit function, disability/ADL-IADL or animal equivalents, and component-resolved native frailty at baseline plus at least two post-baseline assessments including the exact final horizon. |
| D3 | `longevity_aging_empirical.challenge_specific_resilience_and_recovery` | Each named challenge separately, with exact dose/intensity/route/duration/runs and required factorial cells; baseline, acute/during response, and at least two recovery assessments including exact final recovery. |
| D4 | `longevity_aging_empirical.late_life_pathology_and_cause_of_death` | Prespecified diseases/organs, onset/detection ages, collection modes, native denominator=1 within-unit joint morbidity, matched late windows, complete ascertainment, and cause context for every death. |
| D5 | `longevity_aging_empirical.post_withdrawal_durability_with_survival_and_pathology` | Actual final administration/cessation and positive washout after the primary boundary; at least two post-withdrawal times including the exact final horizon; mandatory D1 survival and D4 pathology/cause mirrors plus every claimed D2/D3 durable-benefit mirror. |

D2 deaths, destructive samples, and losses before assessments are explicit
competing outcomes, not healthy missingness. Clocks, expression, body weight or
mass, cytokines, histology, and editing remain proxies and cannot satisfy direct
function. Native frailty requires version, item IDs, direction, exact evaluable
denominator, per-item results, and per-item missingness. A missing deficit cannot
become zero, and a black-box score cannot replace components.

D3 requires comparator+sham, comparator+challenge, treated+sham, and
treated+challenge cells for experimental designs, with intervention-derived
controls as applicable. Acute nadir is not recovery; rechallenge is not initial
recovery; young/positive-hazard references are supplemental; no general-
resilience transfer is inferred. Human observational records receive no invented
sham but cannot claim native challenge recovery without a native design.

D4 requires complete nonexcluded ITT animal necropsy coverage, including early
deaths and terminal cohorts, with blinded, qualified, site-specific review and
attained age. Protocol target organs are mandatory. A claimed multi-organ safety
scope additionally requires liver, kidney, pancreas, gut, lung, skin, brain, and
hematopoietic targets. Human clinical, registry, clinical-tissue, and independent
death-specialty ascertainment is used as applicable; research necropsy is not
fabricated. Unknown cause, autolysis, missing tissue, selective necropsy, or
unavailable adjudication remains unknown, not absence. Cross-subset multimorbidity
is not within-unit joint morbidity, and terminal lesions are not incidence or
cause-specific mortality.

Every D4/D5 pathology record requires
`late_life_window_start <= attained_age <= late_life_window_end` (inclusive).
An attained-age collection below or above that interval emits
`outside_declared_late_life_window`. Earlier disease or organ onset remains valid
when the actual attained-age collection is inside the declared window. Explicit
competing death/destructive-sampling pathology retains its event-time attained
age and must satisfy the same interval rather than acquiring a hypothetical
post-terminal age.

Each pathology record has explicit `status`/`status_reason` and structured
`disease_findings`. Every protocol disease appears exactly once per organism with
`disease_id`, measured presence/absence or unknown/not-assessed status, native
finding text where measured, collection mode, exact onset/detection age for
positive disease, and binding to `prespecified_disease_onset_native_assay` with
its QC. Positive disease without onset, missing disease coverage, post-terminal
onset, and cross-subset multimorbidity all fail closed. D5 disease mirrors retain
the disease identities, collection roles, and assay/QC mirrors; competing
pathology keeps diseases and organs not_assessed with null onset rather than
fabricating post-terminal findings.

D5 mirrors preserve unit/arm/stratum/site/challenge/endpoint/assay/QC/outcome/
organ/native-unit/collection roles and the same primary organisms. Ongoing
exposure/expression is declared separately from administration cessation.
Nonresponse, rebound, and loss states are explicit and mutually exclusive.
Single-dose administration is not an exemption. Late harms retain explicit
`finding_class: worse_or_increased_pathology` and remain visible without becoming
a safety or efficacy conclusion.

## Requirements, native values, QC, and output validation

Requirements bind exact domain, role, arm/stratum/challenge/organ scope, native
unit, collection mode, schedule, prespecification, provenance, and optional mirror
identity. Every selected requirement must individually have `prespecified=true`;
a ledger-level declaration cannot override a false requirement, and D5 mirrors
preserve the exact flag. Assays use `<role>_native_assay`; D5 assays and QC mirror their primary
identities and add withdrawal-specific QC. Quantitative values are finite,
nonnegative exact decimals. Qualitative findings retain bounded native text.
`positive`, `negative`, `observed_zero`, `below_lod`, and `below_loq` have strict
value/bound semantics. Nonmeasured, unknown, conflicting, unevaluable, and
competing records require null value/bounds and `not_applicable` detection.
Observed zero is an exact measurement, never a replacement for unknown or 0/0.

Every assay requires direct measured passing QC for specificity, sensitivity,
positive controls, negative controls, and provenance chain; quantitative assays
also require precision, LOD, matrix, and stability. Domain QC covers survival/
risk/disposition, longitudinal/frailty/competing-outcome, challenge/run/recovery,
organ/review/cause/necropsy, and withdrawal/mirror/durability validity as
applicable.

The output retains normalized input mirrors, allocation conservation,
observation/QC assessments, per-domain requirement/time and cohort accounting,
bounded gaps with total counts and truncation, research completeness, fixed
nonclaims, permanently false readiness flags, and resource usage. The public
encoder privately reconstructs input from the emitted report, invokes the private
builder, and requires exact recursive JSON equality before canonical emission.
Forged counts, mirrors, gates, claims, readiness, or resource usage are rejected.

The maximum positive claim is exactly `eligible_for_scoped_human_review` only
when all applicable domains are measured complete and genuine treated direct
measured native evidence exists. Otherwise it is exactly `none`.

## Resource limits and deterministic work

Finite limits are enforced before materialization or traversal as applicable:

- input **32,000,000 bytes**, output **64,000,000 bytes**;
- JSON depth **128**, nodes **1,000,000**, integer/decimal digits **4,000**,
  native magnitude at most **`1e300`**;
- arms/strata/challenges **128 each**;
- assignment components, organisms, terminal dispositions, requirements, assays,
  and source aggregates **4,096 each**;
- risk intervals, pathology records, QC records, and observations **65,536 each**;
- observations per organism **4,096**, schedule assessments **128**, frailty items
  **512**;
- required combinations, candidate scopes, registry index work, and independence
  graph work each **1,000,000**, precharged before indexing, scope expansion, or
  component traversal;
- blocking reasons **20,000 graph-wide**;
- retained gaps **512 per domain**, with total count and truncation retained.

Canonicalization, exact comparison, node/depth checks, and encoding use iterative
work. Observation, pathology, risk, requirement, assay/QC, unit, disposition, and
mirror lookups are indexed once after registry-length precharge; required and
candidate products are charged before keyed iteration. Recursive input reorderings
and hash seeds do not change output. Decimal precision and Rounded/Inexact traps
do not alter native values, chronology, attained-age comparisons, schedules, or
canonical bytes.

## Permanent nonclaims and limitations

All biological, clinical, efficacy, safety, human-relevance, and readiness flags
are false. In particular, the assessor never establishes lifespan extension,
healthspan extension, frailty improvement, resilience/recovery, durable benefit,
rejuvenation, pathology safety, clinical efficacy/safety/readiness, or intervention
authorization.

The machine-readable nonclaims also state: independent-organism floors are not
power; right censoring and time origins are retained; direct function is not a
proxy; acute nadir is not recovery; terminal lesions are not incidence/cause;
single dose is not a withdrawal exemption; measured negative outcomes remain
visible; unknown/null is not zero; provenance is declared and unverified; no
cross-scope conversion or composite offset occurs; and scoped review eligibility
is not a biological or clinical claim.

Declared measured positive and negative records remain unauthenticated research
inventory. Missing, conflicting, selective, or unevaluable records fail closed.
No statistical power, treatment effect, safety margin, clinical recommendation,
or human intervention is produced.

## Focused verification commands

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_longevity_aging_empirical -v
ruff check \
  src/baseevidence/longevity_aging_empirical.py \
  src/baseevidence/cli.py \
  tests/test_longevity_aging_empirical.py
```

Native tests include wholly invented complete animal and human branches and
adversarial coverage for mandatory roles/scopes, confounding, risk/disposition
conservation, survivor stitching, proxies, frailty items, factorial recovery,
structured disease onset, pathology/cause ascertainment, phase-aware withdrawal
death and competing pathology, prescheduled sacrifice, multi-batch and cross-arm
independence, N/A assay/QC mirrors, measured negative outcomes, provenance/QC,
unknown/zero/bounds semantics, duplicate/orphan identities, decimal precision and
trap independence, multiprocess hash seeds, keyed-work instrumentation, recursive
ordering, forged reports, exact resource boundaries, deep/large parser inputs,
offline execution, canonical bytes, and CLI no-clobber/race/symlink/error behavior.

## Wave 25 ledger composition and exact replay pins

The separate read-only adapter is invoked with:

```sh
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_longevity_aging.json [--out <PATH>]
```

It accepts only the exact native output schema and analysis kind, privately
revalidates each native source exactly once, and invokes no public assessor,
simulator, or calibrator. Its 30 selector families apply whole-occurrence
conjunction before deduplicated union; observation, pathology, risk-interval,
terminal-disposition, and source-aggregate records are never stitched together.
The full selector and two-phase preflight contract is in
[`CROSS_MODEL_SAFETY_LEDGER.md`](CROSS_MODEL_SAFETY_LEDGER.md).

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/cross_model_safety_ledger/longevity_aging_empirical.json` | 33,160 | `c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2` |
| `examples/cross_model_safety_ledger/request_longevity_aging.json` | 2,169 | `e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde` |
| Deterministic composed request stdout; no composed output file is committed | 129,002 | `81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d` |

No digest of the synthetic input demo is used as a replay pin. All **21 legacy
artifact/request pins plus 8 legacy composed pins** remain unchanged. The new
inventory is **23 artifact/request pins plus 9 composed pins**. No-longevity
composition preserves exact legacy bytes and contains no longevity vocabulary.

## Final independent audits and deterministic/resource review

Native independent semantic/security review is **GO after remediation**, with
**49/49 native tests**. Ledger independent semantic/security review is **GO
after two-phase preflight and deterministic replay remediation**, with **19/19
longevity ledger tests** and **153/153 tests** in the complete focused
`tests.test_cross_model_safety_ledger` suite. Valid and invalid nonempty shared-
challenge reports replay byte-exactly under `PYTHONHASHSEED=0`, `PYTHONHASHSEED=1`, and `PYTHONHASHSEED=42`.
Committed-request stdout/file bytes match and exclusive no-clobber behavior is
retained.

The two-phase review covers aggregate candidate/selector/gap budgets before
coverage and separate nested adapter status-record, status-work, and serialized-
lower-bound budgets before occurrence/context/status/domain materialization.
Exact nested identifier/backfill plans are cached once per source, used for
preflight charges, and verified again during materialization. Oversized valid
sources and multi-source aggregates fail before output construction; bare scans
charge no selector work.

The committed request's research claim remains `blocked_missing` with
`claim_supported=false`; its biological/clinical claim remains
`blocked_biological_or_clinical_nonclaim` with `claim_supported=false`.
`eligible_for_scoped_human_review` is the maximum positive research status only.
No survival benefit, lifespan/healthspan extension, rejuvenation, ordinary-aging
reversal, resilience/recovery benefit, safety, efficacy, clinical readiness, or
intervention authorization is established, and no progeroid, non-mammalian,
ordinary-aging mammalian, animal, or human evidence is transferred across scopes.

## Contract discovery, `QC_COMPONENTS`, `NONCLAIMS`, and `Decimal` API

Inspect exact required root keys, enums, nonclaims, selectors, and limits via:

```sh
basehub schema --contract longevity_aging_empirical
```

- **Python `Decimal` API contract:** `assess_longevity_aging_empirical_input`
  accepts exact `Decimal` or finite numeric inputs, preserves arbitrary-precision
  finite `Decimal` arithmetic throughout, and returns normalized `Decimal`
  values inside returned dictionaries; use `encode_longevity_aging_empirical`
  for JSON serialization rather than `json.dumps`.
- **Controlled `QC_COMPONENTS` (25):** `blinded_qualified_review`,
  `cause_adjudication`, `challenge_dose_run_validity`,
  `challenge_mortality_ascertainment`, `competing_outcome_ascertainment`,
  `durability_outcome_validity`, `frailty_item_validity`, `lod`,
  `longitudinal_identity`, `matrix`, `mirror_identity`, `necropsy_coverage`,
  `negative_controls`, `organ_identity`, `positive_controls`, `precision`,
  `provenance_chain`, `recovery_horizon_validity`, `risk_set_conservation`,
  `sensitivity`, `specificity`, `stability`, `survival_identity`,
  `terminal_disposition_validity`, `withdrawal_time_validity`.
- **Exact `NONCLAIMS` (13, each `claim_supported: false`):**
  `accounting_not_survival_or_frailty_model`, `acute_nadir_not_recovery`,
  `declared_provenance_unverified`, `direct_function_not_proxy`,
  `independence_floor_not_power`, `independent_organisms_only`,
  `negative_outcomes_retained`, `no_cross_scope_conversion_or_pooling`,
  `right_censoring_and_time_origin_retained`, `scoped_review_only`,
  `terminal_lesions_not_incidence_or_cause`, `unknown_null_not_zero`,
  `withdrawal_not_single_dose_exemption`.

## Historical Wave 25 checkpoint record

- Branch: `wave/longevity-aging-empirical-2026-12-21`.
- Annotated tag: `checkpoint/wave25-longevity-aging-empirical-2026-12-21`.
- Version: `0.9.7` (`main` unchanged).

## Final Wave 25 post-remediation verification — GO

- `uvx ruff check src tests scripts`: **PASS** (wall **1.441s**).
- `PYTHONPATH=src python3 -B -m unittest discover -s tests -v`: **1,277 tests OK** (test **931.370s**; wall **933.637s**).
- `python3 -B scripts/verify_hub.py`: **1,277 tests OK**, `tests_ok:true` (test **893.074s**; wall **895.612s**); **13 modalities**, **20 receipts**, **2 vectors**, and **web bundle OK**.
- Focused results: **49/49 native tests**, **19/19 longevity ledger tests**, and **153/153 full ledger tests**.
- Independent CLI replay under `PYTHONHASHSEED=0`, `1`, and `42`: stdout equaled file bytes and outputs were cross-seed exact. Native artifact `examples/cross_model_safety_ledger/longevity_aging_empirical.json` is **33,160 bytes**, SHA-256 `c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2`; request `examples/cross_model_safety_ledger/request_longevity_aging.json` is **2,169 bytes**, SHA-256 `e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde`; deterministic composed output is **129,002 bytes**, SHA-256 `81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d`. No-clobber returned **exit 2** with **zero stdout** and an unchanged destination.
- All **21 legacy artifact/request pins plus 8 legacy composed pins** are unchanged; current inventory is **23 artifact/request pins plus 9 composed pins**. No-longevity exact bytes and vocabulary are preserved.
- `git diff --check` is clean, with **160 local link targets and 0 missing** and **0 whitespace issues**. The secrets scan had only descriptive `ANALYSIS_KIND` and `PREFIX` false positives; **no credentials** were found.
- Final release-candidate re-audit is **GO after the inclusive D4/D5 late-life lower-bound fix**, with **49 native tests** and **5/5 targeted closure probes**.
