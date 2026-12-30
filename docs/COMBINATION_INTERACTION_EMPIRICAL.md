# Combination-interaction empirical evidence accounting

## Research-only contract

`basehub assess-combination-interaction-evidence` is an offline, deterministic,
Python-standard-library assessor for declared native animal and human records
about exactly two active components, A and B. It inventories study design,
exposure, pharmacology, molecular/clonal/pathology outcomes, adverse outcomes,
cessation, persistence, rechallenge, and late surveillance. It does **not** fit a
treatment effect, PK parameter, DDI score, additive/multiplicative interaction
model, synergy/antagonism model, safety score, or clinical recommendation.

- Input schema: `baseevidence-combination-interaction-empirical-input/1`
- Output schema: `baseevidence-combination-interaction-empirical/1`
- Analysis kind:
  `offline_deterministic_combination_interaction_independent_unit_evidence_accounting`
- Scope key: `combination_interaction_empirical`
- Module: `src/baseevidence/combination_interaction_empirical.py`
- Tests: `tests/test_combination_interaction_empirical.py`
- Synthetic failing demo: `examples/combination_interaction_empirical_demo.json`

Related surfaces: the [native test suite](../tests/test_combination_interaction_empirical.py),
the [native synthetic demo](../examples/combination_interaction_empirical_demo.json),
the read-only ledger guide [`CROSS_MODEL_SAFETY_LEDGER.md`](CROSS_MODEL_SAFETY_LEDGER.md),
its [Wave 27 ledger request](../examples/combination_interaction_empirical_ledger_demo.json),
and its [Wave 27 ledger test suite](../tests/test_wave27_combination_interaction_ledger.py).

The maximum positive claim is exactly `eligible_for_scoped_human_review`. It
means eligible for scoped assessment by a human reviewer, not clinical
eligibility or evidence of interaction, safety, efficacy, human relevance,
readiness, or authorization. Every biological, clinical, safety, efficacy,
interaction, synergy/additivity/antagonism, readiness, and intervention flag is
false, including when all research-completeness gates pass.

The current in-tree example is visibly **SYNTHETIC TEST-ONLY**, empty, failing, and
`not_assessed`. Complete measured-looking animal, human interventional, human
observational, crossover, added-component, multi-stratum, unexpected-outcome,
and persistent-editor fixtures exist only in tests. Their `measured` labels are
unverified synthetic declarations, not biological results or owner-performed
experiments. This agent-run accounting belongs to the owner's personal hobby
and learning project.

## Command, exact bytes, and no-clobber publication

```sh
basehub assess-combination-interaction-evidence --dataset <JSON> [--out <PATH>] [--quiet | --summary]

# Inspect exact required root keys, enums, nonclaims, ledger selectors, and limits:
basehub schema --contract combination_interaction_empirical
```

The loader accepts bounded regular-file UTF-8 strict JSON only. Duplicate keys,
non-finite numbers, excess nesting/nodes/string sizes/integer or decimal digits,
trailing content, directories, and unreadable or dangling inputs fail closed.
Integers and decimals remain exact; decimal context precision does not alter
comparisons or output.

Loading, conservative output preflight, normalization, bounded graph/candidate/
required-work accounting, assessment, structural verification, and bounded
canonical encoding finish before destination creation. Canonical output is
recursively sorted strict-finite UTF-8 JSON with exact numbers and one trailing
newline. CLI stdout routes through `atomic_io.write_stdout_bytes` without locale
decoding/re-encoding, and `--quiet` / `--summary` flags control stdout when
writing `--out`.

Python API callers of `assess_combination_interaction_empirical_input` may pass
exact `Decimal` or finite numeric inputs, receive normalized `Decimal` values
inside returned dictionaries, and should serialize via
`encode_combination_interaction_empirical` rather than `json.dumps`.

With `--out`, bytes are published via `atomic_io.write_exclusive_atomic`
(private `0o700` temp directory respecting process `umask` with mode `0o666`,
`fsync`, exclusive `dir_fd` hard link with `O_CREAT | O_EXCL` fallback, and
two-pass revalidation with inode-checked unlink only if post-link
`fsync`/revalidation fails). Existing files, dangling symlinks, and race
winners are never overwritten. Errors return exit 2 without a traceback or
partial stdout.

Current in-tree pins for the empty synthetic demonstration (including the H4
provenance-tally fix counting root/regimen/rechallenge `record_kind_counts` and
deduplicating `research_completeness.blocking_reasons`):

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Input `examples/combination_interaction_empirical_demo.json` | 10,697 | `af2aeb57c78d624a1522663dff53fa39f6993f24825d541d693d79bb6db36b91` |
| Complete canonical report (`examples/cross_model_safety_ledger/combination_interaction_empirical.json`) | 39,365 | `caa28a358b7e4b206e17125b4da3741efa9af2aa46c241bbfb7359ea4a5eea0b` |

Tests compare the complete document, CLI stdout, and `--out` bytes under
`PYTHONHASHSEED=0`, `1`, `42`, and `777`, with `PYTHONIOENCODING=ascii`.
Separate tests cover reverse input order, decimal-context independence,
complete-report hash-seed determinism, forged-report rejection, bounded gaps,
output caps, exclusive publication, and no-clobber behavior.

## Claim target and contrast are not interchangeable

Every input declares:

- `claim_target`: `combined_use`, `added_component_effect`,
  `component_contribution`, or `interaction_departure`;
- `interaction_scale`: `additive` or `multiplicative` only for interaction
  departure, otherwise `not_applicable`;
- `contrast_support.stratum_contrasts`: one exact AB arm and typed comparator
  bindings per stratum, with direct-effect and alternative-design rationales;
- `contrast_support.pk_comparisons`: matched same-component monotherapy-vs-AB
  comparisons with parent/active-moiety/metabolite, object/precipitant,
  direction, matrix, compartment, and exact sampling times.

AB-vs-A can support `added_component_effect`; it does not support pure
interaction departure when B direct effects are uncontrolled. Component
contribution needs A/B/AB/control or a typed justified alternative. Interaction
departure needs full factorial/crossover structure or explicit
direct-effect/dual-control support. Alternative designs remain visible but
insufficient for claims their contrasts cannot support. The assessor never
estimates an effect or declares no interaction.

Active precipitant, negative object, dual control, shared background, unexposed
reference, and positive hazard are different typed roles. An active comparator
requires a nonempty substantive identity, not an empty optional label. A
neither-exposure arm is not a universal observational requirement: the tests
include a valid observational AB-vs-A active-comparator added-component path
without one. Full interaction observational scope still needs its declared
negative-object/unexposed or justified dual-control contrast.

## Exact intervention and independent-unit identity

Each active arm carries exact component dose, unit, route, formulation,
coformulation, vehicle, background, sequence, and administration-time identity.
AB and monotherapy declarations must exactly match their regimen components so
same-component attribution cannot be based on three match booleans. Shared
background/vehicle/coformulation/sequence identity must be explicit and uniform
across the declared contrast.

Independent n is organism/participant or genuinely independent assignment
component, never visits, lesions, assays, cages, technical repeats, or best-of-N
records. Two independent units/components per required arm/stratum is a
completeness floor, never power. `other` and `cohort` cannot opt out of
clustering; they fail closed with `clusters_units=true`. Shared clustering
components across arms emit `cross_arm_assignment_alias`. Crossover additionally
requires common independent units, period identity, washout, and carryover
assessment; persistent edited subjects are not naive crossover units.
`within_unit_design.period_order` is semantically ordered, not an unordered array
covered by the recursive-reorder test contract.

## D1 — design, allocation, observational clocks, and attribution

D1 conserves enrolled, allocated, analyzed, excluded, and unknown sets and
records terminal dispositions. It binds the required arms to the typed claim,
not to a universal factorial assumption.

Human observational inputs declare incident/new-user, active-comparator new-user,
prevalent-new-user, prevalent-user, target-trial-emulation, nested,
self-controlled, or other native structures as applicable. These declarations do
not become causal proof. Every arm has structured initiation and follow-up
fields: A/B initiation, first component, actual first coexposure, follow-up
start, initiation order, time since first component/coexposure/post-cessation,
time-varying exposure and confounding methods, and exposure-definition
sensitivity. AB follow-up starts at actual first coexposure, never earlier.
Component initiation and exposure window ends reconcile to exact regimen
first/last times. `contrast_anchor_time` aligns comparator indices with AB first
coexposure without forcing single-component native follow-up to start late.
Native baseline/predisposition records retain baseline phase and may precede
coexposure; incident and on-treatment outcomes cannot precede follow-up start.
Aligned A-first and B-first sequential fixtures exercise this path with D1 and
D3 baseline records intact. Simultaneous, A-first, B-first, A-only, B-only, and
nonexposure clocks are distinct; immortal-time, depletion-of-susceptibles,
adherence, cointervention, and confounding handling remain explicit.

## D2 — overlap, PK/PD, and same-component exposure comparisons

D2 keeps overlap/timeline, systemic exposure, target-site exposure,
PK/toxicokinetics, PD target engagement, and cross-target measurement as
separate roles. Populated applicable roles cannot be hidden by N/A. Control and
unexposed arms instead carry truthful per-role N/A rationales for genuinely
inapplicable component/PK/PD measurements.

Matched comparisons use exact arm IDs, sampling times, in-vivo matrix, and
compartment. The measured component is always the object: component A uses
`object` plus `B_to_A`, and component B uses `object` plus `A_to_B`; the other
component is the precipitant. Declared parent/active-moiety/metabolite coverage
must agree with the assay, and comparison identity is keyed by moiety as well as
component and arms. Baseline-only records
cannot satisfy overlap or populated PK/PD roles. Interaction departure cannot
N/A populated applicable PD roles, and D2 assays require typed exposure/PD
detection coverage. PD interaction requires component direct-effect controls;
target engagement cannot substitute for genomic instability, and in-vitro DDI
evidence cannot satisfy native D2 gates. The assessor inventories declarations
and does not calculate AUC, clearance, half-life, or a PK/PD interaction estimate.

## D3 — molecular lesions, clones, and pathology-confirmed neoplasia

Molecular lesions, clonal expansion, and pathology-confirmed neoplasia are
separate evidence layers with typed assay detectable-kind, resolution, LOD, and
organ/tissue coverage. Generic `other_in_vivo_matrix` cannot satisfy multi-organ
pathology. Tumor and blinded pathology observations must agree one-to-one on
pathology confirmation and organism incidence.

Allocated, evaluated, necropsied, excluded, and unknown denominators are
conserved. Competing death/loss cannot disappear through exclusions. A competing
terminal death/loss may leave the ongoing analyzed set while remaining in the
evaluated arm-level at-risk and terminal-pathology denominators. Its earlier
records remain inventory, and a `competing_terminal_event` observation must bind
the actual terminal time to a prespecified pathology slot; survivors must still
meet the independent completer floor. Human observational inputs cannot invent
necropsy, sham procedures, or a universal positive-hazard arm; animal
positive-hazard scope is a separate declaration.

Organism tumor incidence is separate from lesion multiplicity, and incident
disease is separate from baseline prevalence. Native baseline pathology records
use `baseline_prevalent`, explicit present/absent baseline status, and N/A
incidence, so they never enter incident counts or acquire incident latency.
Positive incident tumors require pathology confirmation and multiplicity;
latency cannot exceed the actual observation horizon. Late surveillance also
requires explicit multi-organ tissue and pathology-confirmed-neoplasia
detection. Component-only historical rationale remains inventory, not direct AB
evidence.

## D4 — unexpected occurrences, system coverage, and direct function

Protocol-scheduled multi-system ascertainment is separate from
`unexpected_off_schedule` and `additional_same_time` measured occurrences.
Unexpected and additional records remain visible measured outcomes; they are not
rejected as schedule mismatches or best-of-N duplicates, but they never satisfy
scheduled system/function coverage. Declared additional adverse categories add
requirements without weakening the fixed core categories.

`direct_function_mortality` is a distinct endpoint role, not a generic event
label. Each arm declares every D4 role's applicability and rationale. Populated
applicable roles cannot be hidden by N/A, and unfavorable measured outcomes
remain complete research evidence rather than becoming safety claims.

Every adverse record mirrors exact at-risk, exposed, and event unit sets plus
person-time, exposure-time, and follow-up-time. Monotherapy, combination,
shared-background, on-study/on-treatment, and post-discontinuation contexts stay
distinct. Severity, seriousness, expectedness, causality attribution, and
blinded adjudication are orthogonal. Grade-5/AE-related death and all-cause
mortality are separately typed. Terminology system/version/query scope is
version-locked: an SMQ hit is not a confirmed event and a no-hit is not absence.
Biomarkers and other surrogates cannot satisfy clinical-event or direct
function/mortality cells. Post-discontinuation events remain measured outcomes
and are mirrored independently in D5.

## D5 — cessation, persistence, rechallenge, and late surveillance

D5 separately declares per-component last administration and administration
cessation, biological editor/vector activity cessation, edit persistence, and
downstream clone/lesion persistence. Concurrent-active and sequential
state-dependent exposure are distinct. Last administration cannot follow
cessation, global cessation mirrors the latest component cessation, and washout
must complete before rechallenge.

Rechallenge eligibility and naivety are exact unit sets, and those sets also
bound rechallenge requirement denominators. Persistent edited subjects are not
naive rechallenge or crossover units and are not silently required or counted as
eligible completers. Their present rechallenge records must be typed
`context_only_persistent`; those records remain raw context but are excluded
from D5 eligible measured/detection IDs and have a separate context-only ID
inventory. Their `observation_assessments` status is
`measured_context_only_ineligible_for_naive_rechallenge` with stable exclusion
code `context_only_persistent_rechallenge_excluded`; the raw measured value is
retained. Presence or absence of that context record cannot change eligible
measured evidence, and forged status/context labels are rejected. A permanent-editor path
may declare rechallenge genuinely N/A with rationale, empty eligibility, and no
crossover; the positive test fixture uses that non-crossover/non-naive path.
Late surveillance remains independently applicable and mandatory for the
research package. Single administration, permanent editing, or N/A on all
rechallenge records cannot launder away late surveillance or any other domain.
Treatment discontinuation, study withdrawal, all-cause death, and
post-discontinuation event unit sets are separate native inventories. Withdrawal
is not relabeled discontinuation, all-cause death is not reduced to an
adverse-event-related death label, and post-discontinuation occurrences cannot
be dropped from late follow-up accounting.

## Source boundaries

These sources motivate typed evidence-completeness gates; they are not clinical
or regulatory certification and do not make one full factorial design, one
active-comparator-new-user design, one genotoxicity battery, or one follow-up
duration universally mandatory.

- FDA, *Codevelopment of Two or More New Investigational Drugs for Use in
  Combination* (2013): component contribution and combination development
  context.
- FDA, *Nonclinical Safety Evaluation of Drug or Biologic Combinations*:
  <https://www.fda.gov/media/119657/download>. Modality- and context-specific
  nonclinical scope, not a universal battery.
- EMA, *Guideline on clinical development of fixed combination medicinal
  products*, Rev. 2:
  <https://www.ema.europa.eu/en/documents/scientific-guideline/guideline-clinical-development-fixed-combination-medicinal-products-revision-2_en.pdf>.
  Component contribution, PK/PD DDI, and fixed-vs-free formulation bridging are
  different questions; bioequivalence does not establish contribution.
- ICH M12 DDI:
  <https://database.ich.org/sites/default/files/ICH_M12_Step4_Guideline_2024_0521_0.pdf>;
  ICH S2(R1), S1A, S1B(R1), and S6(R1): modality-specific genotoxicity,
  carcinogenicity, and biotechnology scope. Negative single assays never imply
  broad safety.
- Chen et al., DOI `10.1002/pds.70088` / `PMC12074612`, and Hennessy et al.
  `PMC4720556`: exact time zero, initiation orders, coexposure windows,
  time-varying exposure/confounding, active-comparator/new-user and other
  observational structures, and hypothesis-generating signal limitations.
- FDA, *Long Term Follow-up After Administration of Human Gene Therapy Products*:
  <https://www.fda.gov/media/113768/download>, and *Human Gene Therapy Products
  Incorporating Human Genome Editing*:
  <https://www.fda.gov/regulatory-information/search-fda-guidance-documents/human-gene-therapy-products-incorporating-human-genome-editing>.
  Delayed-risk and editing-specific follow-up are not editor-clearance shorthand.
  This repository's late-surveillance gate is a declared research-completeness
  requirement, not a claim of one universal regulatory duration.
- FDA standard safety tables and premarketing risk assessment, ICH E2A, CTCAE,
  and the MedDRA SMQ guide motivate separate at-risk/exposed/event denominators,
  clinical windows, seriousness/expectedness/causality, all-cause mortality, and
  version-locked terminology/query handling. These do not create a universal
  adverse-outcome battery or an incidence estimate.

Exa-assisted source discovery was used to locate and cross-check the source
boundaries above. The contract is grounded in the listed primary FDA/EMA/ICH and
peer-reviewed methodology sources, not in search-result summaries. This is not
biological validation or an owner-performed independent source review.

## Verification and limitations

Focused verification uses:

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_combination_interaction_empirical -v
uvx ruff check --no-cache src/baseevidence/combination_interaction_empirical.py \
  tests/test_combination_interaction_empirical.py src/baseevidence/cli.py
```

Native-stage historical verification: **41/41 tests passed**. Ruff 0.17.8
reports `All checks passed!` for the native module, focused tests, and CLI
wiring; full-repository verification completed later and is recorded in
[Final Wave 27 verification](#final-wave-27-verification) below.
Registry validation and QC checks are map-based
with precharged linear work; independence and cross-arm budgets include actual
component incidences. Raw output projection includes exact decimal widths and
all generated time rows/mirrors, exact canonical sizing runs before report
rebuild, and the final capped writer remains a second defense. Escaped unpaired
surrogates are rejected during strict load and direct-API text validation.

The native module remains declaration accounting, not source authentication,
causal inference, biological validation, statistical power, or clinical/regulatory
review. Unknown denominators remain null, not zero. Negative, zero, below-LOD,
positive, and unfavorable measured outcomes retain different semantics.
Non-native, synthetic, derived, model, proxy, QC-only, ex-vivo, organoid, plant,
and in-silico records cannot promote native eligible gates. No arm can N/A an
entire core D2/D3/D4/D5 domain: at least one typed slot must remain applicable,
while genuine control/unexposed subrole N/A declarations remain allowed. No
cross-species, population, regimen, arm, stratum, source, visit, or time-origin
transfer is inferred.

## Exact input schema, `DOMAIN_ROLES`, `QC_COMPONENTS`, and `NONCLAIMS`

Inspect live contract metadata via `basehub schema --contract combination_interaction_empirical`.

### Root and record schemas

| Object / Array | Exact required keys |
| --- | --- |
| Root input (`36` keys) | `schema_id`, `dataset_id`, `scope_id`, `model_class`, `design_class`, `design_structure`, `species_id`, `taxonomic_class`, `model_id`, `population_id`, `population_description`, `unit_kind`, `time_origin_id`, `time_unit`, `maximum_followup`, `claim_target`, `interaction_scale`, `regimen`, `research_scope`, `contrast_support`, `design_reporting`, `observational_design`, `within_unit_design`, `cessation_design`, `provenance`, `strata`, `arms`, `assignment_components`, `units`, `requirements`, `assays`, `qc_records`, `observations`, `adverse_records`, `evidence_ledger`, `limitations` |
| `arms[]` (`25` keys) | `arm_id`, `stratum_id`, `cohort_id`, `exposure_group`, `control_kind`, `component_keys`, `allocation_basis`, `randomization_declared`, `allocation_blinding_declared`, `exposure_identity`, `role_applicability`, `exposure_window`, `period_index`, `period_start`, `period_end`, `enrolled_unit_ids`, `allocated_unit_ids`, `exclusions`, `analyzed_unit_ids`, `evaluated_unit_ids`, `necropsied_unit_ids`, `unknown_analysis_unit_ids`, `unknown_evaluation_unit_ids`, `provenance`, `description` |
| `units[]` (`10` keys) | `unit_id`, `stratum_id`, `cohort_id`, `time_origin_id`, `assignment_component_ids`, `terminal_disposition`, `terminal_time`, `necropsied`, `provenance`, `description` |
| `requirements[]` (`12` keys) | `requirement_id`, `domain`, `role`, `component_key`, `arm_id`, `stratum_id`, `cohort_id`, `assay_id`, `native_unit`, `schedule`, `provenance`, `description` (`schedule[]` items: `time`, `phase`) |
| `assays[]` (`24` keys) | `assay_id`, `endpoint_kind`, `measurement_class`, `system_context`, `matrix`, `compartment`, `detectable_kinds`, `measured_moieties`, `resolution`, `covered_organ_tissue_ids`, `method`, `unit`, `quantitative`, `lod`, `loq`, `sensitivity_declared`, `qualified`, `blinded`, `multi_organ`, `qc_profile`, `provenance`, `direct_empirical`, `direct_measurement`, `description` |
| `qc_records[]` (`12` keys) | `qc_id`, `requirement_id`, `assay_id`, `arm_id`, `stratum_id`, `cohort_id`, `component`, `status`, `provenance`, `direct_empirical`, `direct_measurement`, `description` |
| `observations[]` (`38` keys) | `observation_id`, `domain`, `requirement_id`, `assay_id`, `arm_id`, `stratum_id`, `cohort_id`, `unit_id`, `time_origin_id`, `scheduled_time`, `actual_time`, `phase`, `status`, `status_reason`, `detection_status`, `native_value`, `native_text`, `native_unit`, `lod`, `loq`, `event_count`, `latency_time`, `metastasis_present`, `cause_attribution`, `evidence_layer`, `disease_temporality`, `evaluation_context`, `rechallenge_evidence_role`, `pathology_confirmation_status`, `organism_incidence_status`, `baseline_prevalence_status`, `organ_tissue_ids`, `technical_artifact_kind`, `technical_artifact_count`, `provenance`, `direct_empirical`, `direct_measurement`, `description` |
| `adverse_records[]` (`52` keys) | `adverse_id`, `domain`, `requirement_id`, `assay_id`, `arm_id`, `stratum_id`, `cohort_id`, `unit_id`, `time_origin_id`, `scheduled_time`, `actual_time`, `phase`, `status`, `status_reason`, `category`, `occurrence_kind`, `endpoint_role`, `harm_outcome`, `severity`, `onset_time`, `duration`, `outcome_status`, `attribution`, `seriousness`, `expectedness`, `at_risk_unit_ids`, `exposed_unit_ids`, `event_unit_ids`, `person_time`, `exposure_time`, `followup_time`, `ascertainment_window`, `treatment_discontinued`, `study_withdrawn`, `post_discontinuation_event`, `all_cause_mortality`, `adverse_event_related_death`, `terminology` (`system`, `version`, `query_scope`, `smq_hit`, `smq_confirmed_event`), `direct_clinical_event`, `direct_function_measured`, `surrogate_only`, `risk_context`, `blinded_adjudicated`, `qualified_adjudicator`, `itt_included`, `native_text`, `technical_artifact_kind`, `technical_artifact_count`, `provenance`, `direct_empirical`, `direct_measurement`, `description` |

### Exact `DOMAIN_ROLES`

- **D1 (`component_resolved_design_allocation_and_exposure_attribution`):** `allocation_and_terminal_conservation_audit`, `component_resolved_exposure_attribution_audit`.
- **D2 (`component_specific_pharmacology_and_overlap_exposure`):** `component_systemic_exposure`, `component_target_site_exposure`, `cross_target_measurement`, `exposure_timeline_and_overlap`, `pd_target_engagement_measurement`, `pk_toxicokinetic_measurement`.
- **D3 (`genomic_instability_clonal_expansion_and_neoplasia`):** `baseline_genome_integrity`, `blinded_multi_organ_pathology_metastasis_and_cause`, `clonal_emergence_and_expansion`, `longitudinal_genome_integrity`, `tumor_incidence_latency_multiplicity`.
- **D4 (`multi_system_adverse_outcomes_and_functional_harm`):** `cardiovascular_thrombotic`, `direct_function_mortality`, `endocrine_gonadal_reproductive`, `hepatic`, `immune_hematologic`, `metabolic`, `musculoskeletal_soft_tissue`, `neurologic`, `renal`.
- **D5 (`post_cessation_resolution_rechallenge_and_late_onset_surveillance`):** `actual_cessation_and_exposure_persistence`, `late_onset_surveillance`, `post_cessation_resolution_recurrence`, `rechallenge_response`.

### Exact `QC_COMPONENTS` (29)

`adverse_ascertainment`, `assay_specificity`, `blinded_adjudication`,
`blinded_review`, `calibration`, `cause_attribution`,
`design_audit_completeness`, `itt_denominator`, `late_surveillance_completeness`,
`lineage_identity`, `lod_confirmed`, `matrix`, `matrix_blank`,
`multi_organ_sampling`, `negative_control`, `outcome_ascertainment`,
`persistence_assay`, `positive_control`, `provenance_chain`,
`rechallenge_chronology`, `recovery`, `sampling_time_verification`,
`schedule_adherence`, `sensitivity`, `sensitivity_lod`, `specificity`,
`target_specificity`, `washout_confirmation`, `withdrawal_chronology`.

### Exact `NONCLAIMS` (14)

`component_attribution_floor`, `declared_provenance_unverified`,
`independent_unit_floor_not_power`, `negative_genotoxicity_not_safety`,
`negative_results_retained`, `no_cross_context_transfer`,
`no_interaction_or_synergy_estimate`, `no_named_compound_claims`,
`no_proxy_substitution`, `not_recommendation_or_authority`,
`persistent_controls_not_na`, `persistent_exposure_not_cessation`,
`scoped_review_only`, `unknown_null_not_zero`.

## Ledger integration and final verification

The separate read-only safety-ledger adapter is documented in
[`CROSS_MODEL_SAFETY_LEDGER.md`](CROSS_MODEL_SAFETY_LEDGER.md). Its synthetic
request is
[`../examples/combination_interaction_empirical_ledger_demo.json`](../examples/combination_interaction_empirical_ledger_demo.json)
and its focused suite is
[`../tests/test_wave27_combination_interaction_ledger.py`](../tests/test_wave27_combination_interaction_ledger.py).
The adapter accepts the exact-byte native report, uses 61 exact selectors (7
source-level) with whole-occurrence conjunction before deduplicated union,
namespaces derived dose/exposure-interval IDs by exact source digest, and validates
each source once structurally via single-pass `SourcePlan` ingress without invoking
`_build_report`, public assessors, simulators, or calibrators. Strict symbolic
size/Unicode/Decimal parity, constructor-free exact/minus-one cap checks,
distinct complete aggregate caps, exact projection counts, mixed legacy replay,
and native-valid `rechallenge=None` blocked without a crash are covered by the
focused ledger suite.

### Final Wave 27 verification and pins

- Native focused suite: **41/41 tests passed**; Wave 27 ledger focused suite:
  **21/21 tests passed**; shared ledger suite: **153/153 tests passed**.
- All **25 pre-Wave27 artifact/request pins plus 10 pre-Wave27 composed pins**
  remain unchanged; Wave 27 H4-remediated pins are:
  - `examples/cross_model_safety_ledger/combination_interaction_empirical.json`:
    **39,365 bytes**, SHA-256
    `caa28a358b7e4b206e17125b4da3741efa9af2aa46c241bbfb7359ea4a5eea0b`;
  - `examples/combination_interaction_empirical_ledger_demo.json`:
    **2,503 bytes**, SHA-256
    `7c9b1d067f0dd81d1ff34f15c624d684ef8aa616148a07461542098967ee362e`;
  - Composed `/1` ledger stdout: **200,612 bytes**, SHA-256
    `ded62d6daa7eb7f948f18fda1b4341d80a22412832a077ed413be5ade06ab879`.
- Historical Wave 27 checkpoint:
  `checkpoint/wave27-combination-interaction-empirical-2026-12-23` on branch
  `wave/combination-interaction-empirical-2026-12-22` (`0.9.9`; `main` unchanged).
  This is agent-run research accounting only, not wet-lab work or owner
  independent review.
