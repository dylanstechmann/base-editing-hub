# Regenerative-repair empirical evidence accounting

## Native cutaneous research-only contract

`basehub assess-regenerative-repair-evidence` is an offline, deterministic,
Python-standard-library assessor of declared native **CUTANEOUS in-vivo wound
repair/regeneration** records in animals and humans. Periodontal, limb, organ,
and other noncutaneous targets are outside this v1 contract. Target regions,
strata, and wound/sites must also use the explicit conservative cutaneous-site
vocabulary; `cutaneous` alone cannot make periodontal or other noncutaneous
anatomy eligible. Ex-vivo constructs, organoids, and ex-vivo architecture cannot
satisfy native in-vivo gates.

The tool inventories independent organisms and nested wound/site records. It does
not fit a treatment effect, composite regeneration score, cross-species ranking,
benefit model, safety model, or clinical recommendation.

- Input schema: `baseevidence-regenerative-repair-empirical-input/1`
- Output schema: `baseevidence-regenerative-repair-empirical/1`
- Analysis kind:
  `offline_deterministic_regenerative_repair_independent_unit_evidence_accounting`
- Scope key: `regenerative_repair_empirical`
- Module: `src/baseevidence/regenerative_repair_empirical.py`
- Native tests: `tests/test_regenerative_repair_empirical.py`
- Synthetic failing demo: `examples/regenerative_repair_empirical_demo.json`

The committed demo is visibly **SYNTHETIC TEST-ONLY**, empty, and failing. Core
scopes are `not_assessed`; conditional scopes have prospective N/A rationales;
all evidence registries are empty; the maximum claim is `none`. Complete animal,
human, paired, terminal, and observational fixtures exist only in native tests
and are wholly invented TEST-ONLY gate fixtures. Their `measured` labels are
unverified declarations, not biological evidence or owner-performed experiments.
This agent-run accounting belongs to the owner's personal hobby and learning
project.

The maximum positive claim is exactly `eligible_for_scoped_human_review`. This
means **eligible for scoped assessment by a human reviewer**, never clinical
eligibility, efficacy, safety, readiness, cosmetic benefit, rejuvenation, or
authorization. Every biological/clinical readiness flag remains false. Complete
animal, observational-human, and interventional-human fixtures are invented
TEST-ONLY tests, not committed datasets or results; no biological validation or
ARRIVE 2.0, SYRCLE, or WRAHPS reporting-guideline certification is claimed.

Wave 26 adds the separate cross-model ledger integration, exact artifact/request/
composed pins, package version `0.9.8`, and release records described below. These
add no clinical or biological claims and do not broaden the native evidence scope.

## Command and byte-output behavior

```sh
basehub assess-regenerative-repair-evidence --dataset <JSON> [--out <PATH>]
```

For the empty failing demo:

```sh
basehub assess-regenerative-repair-evidence \
  --dataset examples/regenerative_repair_empirical_demo.json

basehub assess-regenerative-repair-evidence \
  --dataset examples/regenerative_repair_empirical_demo.json \
  --out artifacts/regenerative-repair-empirical.json [--quiet | --summary]

# Inspect the machine-generated schema contract, enums, nonclaims, and limits:
basehub schema --contract regenerative_repair_empirical
```

All Wave 11–29 CLI commands route stdout through `atomic_io.write_stdout_bytes`
(writing canonical bytes directly to `sys.stdout.buffer` when present, or UTF-8
text streams when `.buffer` is absent) without locale re-encoding under
`PYTHONIOENCODING=latin-1` or `ascii`. Passing `--quiet` suppresses stdout
(requires `--out`); passing `--summary` prints a compact status JSON summary
while `--out` receives the full canonical report.

Loading, bounded preflight, normalization, accounting, structural verification,
and bounded iterative encoding finish before exclusive output creation via
`atomic_io.write_exclusive_atomic`. Canonical bytes are staged in a private
`0o700` temporary directory (respecting process `umask` with mode `0o666` so
final permissions honor `umask` rather than forcing `0o644`), `fsync`ed, and
atomically hard-linked via `dir_fd` into the target path (falling back cleanly
to `O_WRONLY | O_CREAT | O_EXCL` on non-hardlink or non-`dir_fd` filesystems).
Existing files, dangling symlinks, and race winners are never overwritten.

After hard-linking, `parent_fd` is `fsync`ed and two full content passes verify
regular-file inode (`st_dev`, `st_ino`), size, `mtime`/`ctime`, and canonical
bytes before returning. If post-link `fsync` or revalidation detects a mismatch
or raises an exception, `write_exclusive_atomic` performs an **inode-checked
unlink** of only the newly linked path (`_unlink_if_same_identity`, never
touching any pre-existing or racing file with a different inode) alongside
private temporary directory cleanup. After `write_exclusive_atomic` returns
cleanly, subsequent stdout writing leaves the published file untouched.

These checks detect concurrent uncooperative changes through the final
pre-return verification. Errors return exit 2 without a traceback or partial
stdout. Python API callers of `assess_regenerative_repair_empirical_input` may
pass exact `Decimal` or finite numeric inputs and receive normalized `Decimal`
values inside returned dictionaries; use `encode_regenerative_repair_empirical`
for canonical JSON serialization rather than `json.dumps`.

## Exact input envelope

Unknown and missing fields fail closed (`REQUIRED_INPUT_KEYS` = 30; `OPTIONAL_INPUT_KEYS` = `[]`). Inspect the machine-generated contract via `basehub schema --contract regenerative_repair_empirical`. The root has exactly:

| Field group | Exact fields |
| --- | --- |
| Identity/design | `schema_id`, `dataset_id`, `scope_id`, `model_class`, `design_class`, `species_id`, `taxonomic_class` |
| Native target | `target_scope` |
| Intervention/time | `intervention`, `time_unit`, `maximum_primary_followup` |
| Scope/provenance/reporting | `research_scope`, `provenance`, `design_reporting` |
| Exact strata/allocation | `strata`, `arms`, `assignment_components`, `organisms` |
| Nested injury/disposition | `wound_sites`, `organism_dispositions`, `wound_dispositions` |
| Durability/challenge | `withdrawal_design`, `reinjury_design` |
| Direct evidence | `requirements`, `assays`, `qc_records`, `observations`, `adverse_records` |
| Ledger/boundary | `evidence_ledger`, `limitations` |

`target_scope` has exactly `target_tissue`, `target_region`, `in_vivo`, and
`description`. Only `target_tissue=cutaneous` with `in_vivo=true` is accepted.

`model_class` is `animal` or `human`. `design_class` is `animal_in_vivo`,
`human_observational`, `human_interventional`, or explicitly ineligible
`ex_vivo_construct`. Observational and interventional human designs are separate:
every organism has a unique `design_record_id` and an exact
`exposure_allocation_class`. Animals require `animal_research_allocation`;
human interventional records require `researcher_assigned_intervention` or
`researcher_assigned_injured_control`; human observational records require
`observed_clinical_exposure`, `observed_injured_clinical_comparator`, or
`native_uninjured_reference`. A researcher-assigned registry cannot be relabeled
observational by setting `randomized=false`, and observed exposure cannot
masquerade as assigned intervention. Randomization is not universally required.
Human observational records cannot invent randomization, sham procedures, cages,
litters, housing, injury runs, research biopsies, or necropsies; animal housing,
cage, litter, and operator identities are mandatory.

`intervention` has exactly `intervention_id`, `formulation_id`,
`graft_or_flap_present`, `implant_present`, `implant_state`, `implant_id`, and
`description`. Graft/flap/implant states must agree with prospective
graft-loss/revision applicability. `implant_state` is `absent`, `present`,
`removed`, or `persistent`; `absent` with `implant_present=true` is a
contradiction and is never silently coerced to `present`.

Present/persistent implants require a measured nonempty implant support registry
with the exact `implant_id` and a matching persistent phase. They cannot declare
a removal event. `removed` is the only state allowed to declare an
implant-removal event, and that event must be measured and carry the exact same
`implant_id`; its removal time contributes to the unassisted origin. Persistent
observations or adverse records at or after removal emit a lifecycle blocker
rather than remaining `measured_eligible`.
Every provenance object has exactly `record_kind`, `source_description`, and
`source_locator`. Requirements, assays, observations, QC, and pathology/clinical
adverse records each carry their own provenance. `direct_empirical` and
`direct_measurement` are necessary but never sufficient to establish the claimed
endpoint. Synthetic, model, derived, QC-only, proxy, and ex-vivo records cannot
promote native gates under a measured root.

## Research scope and prospective subscopes

`research_scope` has exactly `description`, `domain_applicability`, `schedules`,
`vascular_neural_subscopes`, `mechanical_endpoint_scope`,
`barrier_function_scope`, `adverse_outcome_scope`, and `rationale`.

D1, D2, D5, and D6 are mandatory core scopes. D3 applies when appendage
regeneration is targeted or claimed. D4 applies when vascular or neural
integration is targeted or claimed. D7 applies to durability/reinjury claims and
must exactly mirror every applicable primary domain, including at least D1, D2,
D5, and D6. D7 arm/stratum scope is exactly the union of those primary scopes.

Prospective N/A requires a rationale and cannot hide populated requirements,
assays, QC, observations, adverse records, withdrawal designs, or mirrors. This
applies independently to vascular/neural subscopes, each mechanical or barrier
endpoint, and each adverse outcome. Vascular-only and neural-only scopes are
supported independently. Non-graft/non-implant scopes declare graft-loss and
graft-revision N/A instead of inventing measured-absence observations.

Schedules use exact `{time, phase}` arrays and one native time unit. Requirements
must exactly reproduce their declared role schedules. D1 requires baseline,
confirmed-open post-injury confirmation, prespecified longitudinal assessments,
and the final horizon. D2/D5 function retain baseline/final expectations unless a
typed terminal assay is declared. Typed terminal histology, appendage,
vascular/neural, mechanics, and other destructive cohorts use prespecified
`terminal_primary` schedules. D7 withdrawal and reinjury schedules remain exact
and distinct.

## Connected independence, allocation, and nested sites

Exact strata preserve species, taxonomic class, strain/model, sex, developmental
stage/age, comorbidity, injury type/depth/size, anatomical site, regenerative
stage, and follow-up context. Treated, matched injured-control, and native
references remain within the exact stratum as appropriate. Native/uninjured
references are not injured controls or measured preinjury baselines.

Independent n is participant/animal. Wounds, sites, limbs, digits, sections,
fields, images, constructs, assays, technical replicates, and repeated visits are
nested and never bonus organism n. Parallel arms require disjoint organisms.
Explicit reciprocal contralateral/paired controls remain paired and count the
organism once.

Assignment and injury IDs are not counted independently. The assessor constructs
a union-find graph across assignment, injury/native process, cage, litter,
housing, operator, injury-run, and assay/imaging/pathology/mechanics batch aliases.
Completeness and completer floors use the resulting connected component roots.
Mixed A-shared-assignment-B-shared-injury-C chains therefore yield one component,
not two independent components. Cross-arm and asymmetric batch aliases fail
closed. Alias-owner and union work, plus every raw batch/reference/map expansion,
is charged before traversal or indexing.

Every allocated organism must have at least one exact site, authoritative organism
and site dispositions, and required observation/adverse accounting. Zero-site
organisms cannot become common completers or disappear from D6 or other
denominators. The allocation ledger exports enrolled, allocated, treated,
assessed, selected/nonselected terminal, and disposition-specific organism and
wound/site IDs.

At least two independent organisms and two connected independence components per
exact arm/stratum are a completeness floor, never power.

## Typed terminal/destructive cohorts

Cohort types are `longitudinal`, `terminal_mechanics`, `terminal_histology`,
`terminal_appendage`, `terminal_vascular_neural`, `terminal_other`, and
`all_allocated` for adverse surveillance. Each terminal organism records selection
time, selection rule, parent allocation, selected status, and nonselected reason
as applicable. Destructive collection must match the typed cohort or declared
clinical tissue mode. Selection time must be strictly earlier than the
terminal/destructive event; equality at the event is invalid.

Terminal organisms cannot become later longitudinal survivors, and replacements
receive new organism/site IDs. Post-terminal times require matching explicit
competing outcomes. Distinct prescheduled terminal cohorts may complete their own
destructive roles and later terminal mirrors without imaginary survivor records.

The report exports `common_completer_organism_ids_by_cohort`, keyed by exact arm,
stratum, and cohort. Any union is labeled only `record_complete_organism_ids_union`
for ledger reconciliation; it is not a global common-completer set.

## Analysis inclusion is not allocation

`design_reporting.allocation_independent_counts` inventories allocated independent
organisms/components and nested sites; it is not an analysis denominator. Separate
`analysis_denominators` rows are derived for every prespecified endpoint, exact
time, arm/control, stratum, and cohort from actual valid measured records.

Each row retains allocation IDs/count, included independent-unit IDs/count,
connected-component count, explicit exclusions/attrition, missing or unknown
values, and support incompatibility. Independent components are computed before
status decisions. Statuses are `complete`, `complete_with_declared_exclusions`,
`insufficient`, or `unknown_no_analysis_set`; the latter two block domain and
overall completion. An empty allocation set yields `unknown_no_analysis_set`;
fewer than two included organisms or fewer than two independent components, or
any missing/unknown/support-incompatible unit, yields `insufficient`.
Complete-with-exclusions still requires two independent organisms and two
connected components.

Missing/null remains unknown rather than measured zero, and `0/0` remains
undefined rather than zero percent or completion. A measured `observed_zero` is
an explicit quantitative zero only when unbounded by LOD/LOQ; below-LOD/LOQ
bounds retain a null value with the exact bound, and measured negative results
retain a non-null value. Unknown, unevaluable, conflicting, competing,
not-assessed, and all-N/A records never promote gates. All-N/A or non-measured
analysis sets never become complete coverage, empty applicable scopes remain
`not_assessed`/`unknown_no_analysis_set`, populated records under prospective N/A
block, and zero adverse denominators never establish absence or safety. Measured
zero and adverse-present findings remain visible without benefit or safety
inference.

Primary terminal allocation is endpoint/time-specific: only units whose
authoritative terminal event equals that analysis time enter its denominator.
Later terminal cohorts are separate analyses, not earlier exclusions or invented
earlier records. Only disposition-linked exclusions/attrition enter exclusion
lists. `not_assessed`, unknown, unevaluable, conflicting, and absent records are
missing/unknown; support incompatibility remains separate. Grouping occurs during
row materialization for linear denominator derivation and explicit work charging.

## Structured cutaneous geography and endpoint identity

Every wound/site declares `spatial_targets` and original, current, and final wound
boundary IDs. Supported regions are `original_wound_center`,
`contracted_wound_edge`, `hairless_scar_band`, `native_margin`, and
`uninjured_reference`. Injured sites cannot declare themselves uninjured
references. Assay spatial targets must exist in the site's structured geography.

Every assay declares:

- `measurement_target` and `assay_principle`;
- `spatial_target` and `host_target_connection`;
- `response_or_challenge`;
- `mechanical_endpoint_kind`;
- `signal_to_claimed_endpoint_relation`;
- `origin_evidence_modality`;
- `qc_profile`.

These fields must be compatible with the native role, site geography, organism
model, and mirrored primary/D7 identity. QC-passing measured CD31 or axon markers,
photographs, stiffness scalars, and contracted-edge/pre-existing follicles remain
visible but fail with endpoint-identity or geography codes rather than satisfying
host connection, neural continuity, toughness, closure, or neogenesis targets.

## Seven native domains

Exact domain keys retain the `regenerative_repair_empirical.` prefix.

| Gate | Domain suffix | Required direct native accounting |
| --- | --- | --- |
| D1 | `macroscopic_wound_closure_and_epithelial_coverage` | Calibrated longitudinal area/volume/depth and epithelial coverage/closure observations with phase-specific baseline, confirmed-open post-injury, longitudinal, and final semantics. |
| D2 | `reepithelialization_and_tissue_architecture` | Separate wound-center and native-margin epithelial continuity, stratification/differentiation, dermal-epidermal junction, organized dermal matrix, and host/repair interface with blinded spatial site-specific review. |
| D3 | `appendage_neogenesis_and_patterning` | Wound-center origin, developmental morphology, whole-mount geography, original/final boundaries, pre-existing/displaced follicle exclusion, maturation, and spatial patterning. |
| D4 | `vascular_and_neural_integration` | Prospectively separated host vascular continuity, direct perfusion, oxygen delivery, neural continuity/target reinnervation, and declared sensory/autonomic/motor responses. |
| D5 | `tissue_specific_function_and_mechanical_competence` | Individually declared mechanical endpoints and native references plus typed cutaneous epithelial barrier and other physiological functions. |
| D6 | `scar_fibrosis_contracture_and_adverse_remodeling` | Independently ascertainable adverse outcomes, prospective N/A, scheduled full-denominator surveillance, and event-driven early-death/infection records at actual event times. |
| D7 | `post_withdrawal_repair_durability_and_reinjury_response` | Separate administration cessation, each support removal, persistent-support and unassisted durability inventories, exact origins/completers, and later reinjury. |

D1 baseline cannot assert closure. Confirmed-open post-injury observations must
record `confirmed_open_post_injury` and cannot be forced to assert closure.
Longitudinal/final observations may truthfully remain open. When the human chronic
ulcer/burn closure definition is declared, actual closure additionally requires
`closure_confirmation`, `no_drainage`, and `no_dressing`; these are not universally
imposed on animals.

D3 animal origin evidence may use declared lineage tracing. Human-appropriate
origin evidence uses `human_clinical_origin_evidence`; universal human lineage
tracing is not required. Hair, pigment, markers, or contracted-edge existing
follicles do not establish neogenesis, and appendage structure is not function.

### D5 mechanical and barrier endpoints

Mechanical endpoints are independently declared and recorded:

- force-deformation/recovery;
- stiffness/elasticity;
- maximum load/deformation;
- failure energy/toughness;
- hysteresis/dissipation;
- creep/fatigue;
- interface failure.

Every declared endpoint has its own direct record and native reference. One scalar
cannot satisfy another endpoint. Poor measured toughness remains measured and
visible, never a success claim. When every mechanical endpoint is prospectively
N/A, typed scar/barrier metrics may complete the nonmechanical D5 scope without
native mechanical references. Applicable mechanical measurements still require
their own references and closure timing remains a separate scope. Applicable D5
cannot complete when every mechanical, barrier, and other native function scope
is N/A: at least one applicable function scope and corresponding records are
required.

Typed barrier roles separately cover water transport, tracer transport,
electrical resistance where declared, microbial exclusion where claimed, and other
cutaneous physiological function. Architecture, thickness, TEER, or another
domain cannot satisfy a declared water/tracer transport endpoint. Measured
abnormal barrier results remain complete and visible without benefit inference.

### D6 independent adverse outcomes and event records

D6 separately ascertains scar, fibrosis, collagen architecture, contracture,
dehiscence, re-ulceration, necrosis, infection, chronic inflammation, ectopic
growth, dysplastic growth, uncontrolled growth, graft loss, graft revision, and
local pain. Each has a prospective applicability/rationale. Only applicable
outcomes enter the full-denominator record. Applicable D6 requires a nonempty
applicable outcome set and nonempty per-record ascertainment. Graft/flap/implant
design states must agree with graft-loss/revision scope.

Scheduled final denominator surveillance remains required. Supplementary
`unscheduled_event` records preserve actual event time and reason for infection,
early death, or other adverse events; they never replace scheduled surveillance.
Unknown or mixed states cannot collapse into absence. Animal pathology requires
blinded, qualified, site-specific review with early-death retention. Human records
require standardized clinical surveillance and clinically obtained tissue only.
Measured adverse outcomes remain visible and are never offset by favorable
domains.

## D7 origins, support states, and reinjury

`withdrawal_design` separately records actual final administration,
`withdrawal_event_id`, `administration_cessation_status`, every temporary support
ID/kind/removal-or-completion time, persistent support status, and each durability
phase. D7 requirements, observations, and adverse records bind the explicit
withdrawal event; persistent requirements and records also bind
`persistent_phase_id`.

`post_administration_durability_under_persistent_support` originates at declared
administration cessation and records persistent support IDs at every observation.
The phase and persistent registry must each contain a nonempty exactly matching
support set; empty/empty, empty/nonempty, and nonempty/empty definitions block.
Observational humans never acquire invented support. Omitting
`persistent_phase_id` leaves the observation and its support IDs
unresolved/unknown and blocks completion; it is not proof of withdrawal.
Mismatched IDs, non-closed support, and phase-definition mismatches also block.

Unassisted durability requires independently closed administration cessation, a
bound withdrawal event, and no persistent or unresolved support carryover. Its
origin is `max(administration_cessation, every closed temporary-support removal,
measured implant-removal event)`, never support time alone. Concurrent administration or support carryover makes
elapsed-unassisted unknown and the derived origin null; it cannot be calculated
from concurrent administration. Absolute minus origin equals elapsed time using
coefficient/exponent integer arithmetic under hostile decimal contexts. Every
support record contributing to identity, cessation/removal, or durability origins
must have measured provenance. No universal follow-up duration or biological
durability threshold is imposed.

Observations and adverse records carry `durability_status`, withdrawal/phase IDs,
`persistent_support_present`, and `persistent_support_ids`. Populated durability
states must also be prospectively applicable: for example, `graft_loss=true` in a
non-graft scope emits `populated_subscope_marked_not_applicable`, while graft/flap
scopes retain the measured state visibly. D7 summaries separate these statuses
and unresolved episodes. Reinjury is a separate later challenge after primary
completion and declared durability, with its own exact mirrors and later records;
it never substitutes for durability.

D7 mirrors are typed, same-context primary references rather than free copies:
requirements preserve primary domain/role/arm/stratum/cohort/schedule semantics;
assays preserve endpoint, geography, species, and QC-profile identity; QC records
preserve component and primary-assay identity; observations and adverse records
preserve exact organism, wound/site, requirement, assay, phase/time, unit,
technical-artifact, review, batch, and primary-source identity. Orphan, nonprimary,
cross-domain, cross-unit, cross-site, or out-of-horizon mirrors fail closed. A D7
mirror never supplies a primary gate and a primary record never substitutes for a
D7 mirror.

## Modality-specific QC and reporting inventory

Universal analytical QC is not imposed. Assays declare a QC profile:

- clinical closure: operational definition, clinical ascertainment, and geometry
  calibration;
- spatial/pathology/origin: spatial, pathology, origin, and blinding-knowledge
  review;
- mechanical: force/displacement calibration, fixture compliance,
  synchronization, and drift;
- transport, electrical, and microbial: modality-specific validity, calibration,
  recovery/blank correction, and controls as applicable;
- vascular/neural, appendage, clinical adverse, or genuinely declared other
  profiles.

Every required component must have direct measured passing QC. D7 mirrors preserve
primary QC and add withdrawal chronology, mirror identity, durability outcome
validity, and reinjury separation.

`design_reporting` separately inventories sample-size rationale,
allocation/selection reporting, stage-specific blinding knowledge, and
`allocation_independent_counts`. Allocation counts are recomputed from connected
components and exact scopes and are never presented as analysis inclusion.
Reporting incompleteness is distinct from endpoint-record completeness and blocks
the overall positive claim. The tool **does not certify ARRIVE 2.0, SYRCLE, or
WRAHPS compliance** and does not require randomization universally.

## Parsing, deterministic work, and output bounds

The loader is a bounded iterative JSON parser, not an unbounded `json.loads`
followed by a frontier walk. During parsing it enforces input bytes, container
nesting, node count, array/object expansion, integer/Decimal digits, duplicate
keys, and finite numbers before further materialization. String keys/values are
lexically scanned with decoded-length bounds before `scanstring` allocation.
Deep nesting does not consume Python recursion and wide arrays fail at the
configured node cap. Alias work is charged before alias-map construction and
read-only batch sets are reused.

Finite limits:

- input **32,000,000 bytes**, output **64,000,000 bytes**;
- JSON depth **128**, nodes **1,000,000**, integer/decimal digits **4,000**,
  decoded value strings **4,000 characters**, decoded object keys **256 characters**,
  native magnitude at most **`1e300`**;
- arms/strata **128 each**;
- components/organisms **4,096 each**;
- sites and each disposition registry **16,384**;
- requirements/assays **4,096 each**;
- QC and adverse records **65,536 each**, observations **262,144**;
- observations per organism **4,096**, schedule assessments **128**;
- required combinations, candidate scopes, index work, and graph work each
  **1,000,000**, charged before materialization/traversal;
- blocking reasons **20,000 graph-wide**;
- retained gaps **512 per domain**, with total count and truncation retained.

Report preflight computes a conservative upper bound before normalization or
report reconstruction. It includes requirement×site×schedule×cohort products,
requirement-time and analysis-denominator rows, every allocation/inclusion/
exclusion/missing/support list cardinality, syntax/key overhead, and maximum
encoded field lengths. It may conservatively reject a large valid input. Encoding
uses the same bound before rebuilding for validation, then enforces the exact byte
ceiling during iterative canonical serialization. The report's `resource_usage`
records each exact used count/limit, graph/gap work, and checked output bytes. Denominator derivation uses per-time/organism grouping
during materialization for linear work rather than quadratic row scans.

ID collections check raw lengths and set-backed uniqueness before text validation.
Issue budgets charge before reason mutation. Recursive input reorderings and hash
seeds do not change output. Decimal precision and Rounded/Inexact traps do not
alter chronology, values, or bytes. No wall clock, network, environment-derived
science, or external package is used.

## Permanent nonclaims and limitations

Missing/null remains unknown, 0/0 remains undefined, and below LOD/LOQ is not zero.
Measured negative/zero findings and measured harms remain visible without benefit
or safety inference. No animal-to-human, species, developmental-stage, strain,
comorbidity, site, or injury transfer is made.

Closure is not regeneration; coverage is not function; appendage presence is not
appendage function; ex-vivo architecture is not in-vivo repair; native structure
is not mechanics; pigmentation/existing hair is not neogenesis; graft persistence
is not immune acceptance or durable function. No clinical safety, efficacy,
readiness, cosmetic efficacy, rejuvenation, intervention authorization, ARRIVE
2.0 compliance, SYRCLE compliance, or WRAHPS compliance is established.

Declared measured, positive, negative, abnormal, nonresponse, rebound, recurrence,
graft-loss, and adverse findings remain unauthenticated research inventory.
Completeness is not benefit. No pooled effect, composite score, statistical power,
safety margin, or clinical recommendation is produced.

## Focused verification commands

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_regenerative_repair_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_wave26_regenerative_repair_ledger -v
PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v
uvx ruff check \
  src/baseevidence/regenerative_repair_empirical.py \
  src/baseevidence/cli.py \
  src/baseevidence/cross_model_safety_ledger.py \
  tests/test_regenerative_repair_empirical.py \
  tests/test_wave26_regenerative_repair_ledger.py
```

Native tests include complete animal, human, paired, and structurally native
observational/interventional fixtures; mixed connected-component chains;
zero-site allocations; cross-arm/asymmetric aliases; recursive reorderings; hash
seeds; decimal traps; deep/wide parser attacks; output preflight; endpoint-identity
counterexamples; cutaneous geography; human/animal origin modalities; independent
vascular/neural subscopes; mechanical/barrier endpoint attacks; non-graft N/A;
unscheduled infection and early-death events; persistent-phase omission/mismatch
and support carryover; nonmechanical reference N/A; allocation-versus-analysis
exclusions and missing endpoints; pre-primary reinjury; reporting failures;
per-cohort exports; locale-independent CLI bytes; implant lifecycle contradictions
and post-removal observations; and existing-file/dangling-symlink/race/stdout-
failure behavior.

## Wave 26 ledger composition and exact replay pins

The separate read-only ledger adapter is invoked with:

```sh
basehub compose-safety-evidence-ledger \
  --request examples/regenerative_repair_empirical_ledger_demo.json [--out <PATH>]
```

It accepts only `baseevidence-regenerative-repair-empirical/1` with analysis kind
`offline_deterministic_regenerative_repair_independent_unit_evidence_accounting`
and native scope key `regenerative_repair_empirical`. It validates
each native source once structurally via `SourcePlan` ingress without calling `_build_report`, and
invokes no public assessor, simulator, or calibrator. Its 73 explicit selectors
(11 source-level population/design/tissue/intervention selectors plus 62
occurrence-level selectors) apply whole-occurrence conjunction before
deduplicated union; source-level selectors bind uniformly to every occurrence of
the source domain. Observations, adverse records, and terminal dispositions are
never joined across occurrences or sources. Requirement, assay, QC, observation,
and adverse mirrors require same arm/stratum/cohort or same organism/wound-site
scope and mirror time horizon; terminal mirrors never import a domain-global
union. Native and ledger resource accounting, exact full-report serialization
projection, two-phase preflight caps, canonical strict-finite JSON, and
exclusive no-clobber CLI behavior are specified in
[`CROSS_MODEL_SAFETY_LEDGER.md`](CROSS_MODEL_SAFETY_LEDGER.md).

The committed demo inputs are visibly **SYNTHETIC TEST-ONLY**, empty/failing
controls. No large generated complete report or biological example is committed.
The native artifact, synthetic request, and deterministic composed stdout pins
are:

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/cross_model_safety_ledger/regenerative_repair_empirical.json` | 59,541 | `b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4` |
| `examples/regenerative_repair_empirical_ledger_demo.json` | 2,795 | `d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a` |
| Deterministic composed request stdout; no composed output file is committed | 277,957 | `d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e` |

Complete **invented TEST-ONLY** ledger replay references from the generated
fixture tests (not committed biological examples or datasets) are:

| TEST-ONLY fixture | Native artifact bytes / SHA-256 | Composed stdout bytes / SHA-256 |
| --- | --- | --- |
| Animal | 3,416,870 / `556115510e3f88f4f5a4711995a3011d6c603cdf5ebf756c50ee5997e346acd2` | 29,724,204 / `ecda573def01da98c4776d3fdb0c5f5ab199dee11fd8a88c097efd67243713b4` |
| Observational human | 3,156,612 / `2412799e928a866a2b1bb603cdb7248eef7296d0cfef5d959ef352c4424e3ad8` | 25,158,548 / `70e6879df46a852948d0d3b4dbf6d5b6bd868150d1f6bdcce1c29b718374075b` |
| Interventional human | 3,156,617 / `07bec86e2d7f90a1d94d2cf8011de7c71484447323bfee7714e0a2f319a86120` | 25,162,253 / `eef349e786665d30cf01acb57c296ff439ed62aa62f28989f3bb907276209656` |

No digest of the synthetic input demo is used as a replay pin. All **23
pre-Wave26 artifact/request pins plus 9 pre-Wave26 composed pins** remain
byte-exact. The current inventory is **25 artifact/request pins plus 10 composed
pins**. No-regenerative composition preserves legacy bytes and contains no
regenerative-repair vocabulary.

## Native `NONCLAIMS`, `QC_COMPONENTS`, and contract discovery

All 19 machine-readable `NONCLAIMS` codes emitted in `nonclaims` and `readiness`
(each permanently `claim_supported: false`) are:

`adverse_outcomes_not_offset`, `appendage_presence_not_function`,
`closure_not_regeneration`, `coverage_not_function`,
`declared_provenance_unverified`, `ex_vivo_not_in_vivo`,
`graft_persistence_not_acceptance_or_durability`,
`independent_organism_floor_not_power`, `native_structure_not_mechanics`,
`no_clinical_or_cosmetic_claim`, `no_cross_organism_transfer`,
`no_effect_or_benefit_inference`, `paired_controls_not_bonus_n`,
`persistent_implant_not_removed`, `pigmentation_or_existing_hair_not_neogenesis`,
`reporting_guidelines_not_certified`, `scoped_review_only`,
`unknown_null_not_zero_or_absence`, and `withdrawal_and_reinjury_are_distinct`.

All 37 controlled `QC_COMPONENTS` are: `adverse_ascertainment`,
`blank_correction`, `blinding_knowledge`, `clinical_ascertainment`,
`closure_operational_definition`, `displacement_calibration`, `drift`,
`durability_outcome_validity`, `electrical_validity`, `electrode_calibration`,
`fixture_compliance`, `force_calibration`, `geometry_calibration`,
`host_connection_validity`, `matrix`, `microbial_validity`, `mirror_identity`,
`morphology_validity`, `negative_controls`, `origin_review`,
`pathology_or_clinical_review`, `pathology_review`,
`physiological_response_validity`, `positive_controls`, `probe_matrix`,
`provenance_chain`, `recovery`, `reinjury_separation`, `sensitivity`,
`spatial_review`, `specificity`, `stability`, `strain_viability`,
`synchronization`, `transport_validity`, and `withdrawal_chronology`.

To inspect the complete machine-generated list of required root keys, enums,
nonclaims, ledger selectors, and resource limits, run
`basehub schema --contract regenerative_repair_empirical`.

## Independent audits, replay, and resource review

All independent closure reviews for Wave 26 passed (**GO** after remediation
across native scientific, native semantic, native security, ledger semantic,
and ledger security reviews).

Focused suites pass **83/83 native tests**, **26/26 Wave 26 ledger tests**, and
**153/153** tests in the existing complete `tests.test_cross_model_safety_ledger`
suite. The exact full-report projection charges every materialized/adapted
source, scaffold, coverage record, context/status per claim × occurrence ×
selected unit, conflict, claim, and resource self-accounting record against the
32,000,000-byte composed-output ceiling before coverage expansion; source
preflight separately bounds raw lifecycle items (512), raw lifecycle replication
work (200,000), per-source JSON/occurrence/registry/mirror/analysis categories,
and the strict non-underestimating serialized source lower bound. The native
command atomically publishes canonical bytes with `--out` through
`atomic_io.write_exclusive_atomic` and verifies them in two full passes; errors
return exit 2 without a traceback or partial stdout. The ledger CLI retains the
same append-only no-clobber behavior. Deterministic replay is byte-exact across
process hash seeds and recursive request/native-input reorderings, and
invalid/malformed inputs produce clean exit-2 failures with no partial stdout.

The committed request's research claim remains `blocked_missing` with
`claim_supported=false`; its biological/clinical claim remains
`blocked_biological_or_clinical_nonclaim` with `claim_supported=false`.
`eligible_for_scoped_human_review` is the maximum positive research status only.
No regeneration proof, function, durability, cosmetic benefit, safety, efficacy,
clinical readiness, human translation, or intervention authorization is
established. No ARRIVE 2.0, SYRCLE, or WRAHPS certification is claimed.

## Historical Wave 26 checkpoint record

- Branch: `wave/regenerative-repair-empirical-2026-12-21`.
- Annotated tag: `checkpoint/wave26-regenerative-repair-empirical-2026-12-21`.
- Version: `0.9.8` (historical Wave 26 release; `main` unchanged unless explicitly updated).

## Final Wave 26 post-remediation verification — GO

- `uvx ruff check src tests scripts`: **PASS**.
- Focused suites: **83/83 native tests** (38.670s), **26/26 Wave 26 ledger tests** (83.228s), and **153/153 existing full ledger tests** (289.314s).
- `python3 -B scripts/verify_hub.py`: **1,386 tests OK**, `tests_ok:true` (test **1636.709s**; wall **1641.392s**); **13 modalities**, **20 receipts**, **2 vectors**, and **web bundle OK**.
- `PYTHONPATH=src python3 -B -m baseevidence.cli --version`: `baseevidence 0.9.8`; `baseevidence.__version__` is `0.9.8`.
- Demo replay verified independently: native artifact **59,541 bytes**, SHA-256 `b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4`; request **2,795 bytes**, SHA-256 `d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a`; composed stdout **277,957 bytes**, SHA-256 `d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e`.
- Focused suites verify exclusive no-clobber, stdout/file equality, cross-seed/reorder replay, exact projection/caps, and clean exit-2 malformed-input no-partial-stdout behavior. All **23 pre-Wave26 artifact/request pins plus 9 pre-Wave26 composed pins** remain byte-exact; current inventory is **25 plus 10**.
- `git diff --check`: clean; changed-documentation local links: **0 missing**.
