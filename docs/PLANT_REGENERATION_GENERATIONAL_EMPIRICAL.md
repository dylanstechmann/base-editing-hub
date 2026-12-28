# Plant regeneration and generational empirical evidence accounting

## Research-only boundary

`basehub assess-plant-regeneration-generational-evidence` is a pure-Python-
standard-library, offline, deterministic CLI for declared-record plant
regeneration, clonal-cycle, reproductive, and generational evidence accounting.
It validates native identities, typed lifecycle and lineage registries, conserved
transitions, independent process components, requirements, observations, assay
QC, dispositions, and exact schedules; inventories gaps; and recomputes seven
research-completeness gates. It does **not** create plant or other biological
evidence, authenticate provenance, simulate regeneration or segregation, generate
a protocol, predict phenotype, convert across species/generations/cycles/units,
pool efficacy, or compute an agronomic, ecological, safety, or readiness score.

- Input schema: `baseevidence-plant-regeneration-generational-empirical-input/1`
- Output schema: `baseevidence-plant-regeneration-generational-empirical/1`
- Analysis kind:
  `offline_deterministic_plant_regeneration_generational_independent_unit_evidence_accounting`
- Implementation: `src/baseevidence/plant_regeneration_generational_empirical.py`
- Visibly synthetic failing input, **10,873 bytes**:
  [`../examples/plant_regeneration_generational_empirical_demo.json`](../examples/plant_regeneration_generational_empirical_demo.json)
- Separate native ledger artifact:
  [`../examples/cross_model_safety_ledger/plant_regeneration_generational_empirical.json`](../examples/cross_model_safety_ledger/plant_regeneration_generational_empirical.json)
- Separate ledger request:
  [`../examples/cross_model_safety_ledger/request_plant_regeneration_generational.json`](../examples/cross_model_safety_ledger/request_plant_regeneration_generational.json)

The committed demo is visibly **SYNTHETIC TEST-ONLY**, unverified, empty, and
nonbiological. Its registries and observations are empty, all seven gates are
`not_assessed`, research completeness fails, and its maximum positive claim is
`none`. It supplies no donor, explant, callus, plant, ramet, cross, seed,
progeny, assay, QC, denominator, or outcome. TEST-ONLY measured-looking native
and ledger fixtures are wholly invented gate tests; a `measured` label does not
authenticate a source or supply a biological result. This is agent-run research
accounting for the owner's personal hobby and learning project, not wet-lab work
or independent owner source review.

No hash of the visibly synthetic **input demo** is used as a replay pin. The
separate native output artifact, request, and composed output have the exact pins
recorded below.

## Exact commands and output behavior

The native public contract is exactly:

```sh
basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json [--out <PATH>]
```

For example, print canonical JSON without creating a file, or create a new
append-only output:

```sh
basehub assess-plant-regeneration-generational-evidence \
  --dataset examples/plant_regeneration_generational_empirical_demo.json

basehub assess-plant-regeneration-generational-evidence \
  --dataset examples/plant_regeneration_generational_empirical_demo.json \
  --out artifacts/plant-regeneration-generational-empirical.json
```

The separate composed-ledger contract is exactly:

```sh
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json [--out <PATH>]
```

For example:

```sh
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json

basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json \
  --out artifacts/plant-regeneration-generational-safety-ledger.json
```

Native stdout and `--out` bytes are identical compact, sorted-key, strict-finite
UTF-8 JSON with exact Decimal values, canonical number formatting, and one
trailing newline. Integral values use integer form; nonintegral values use fixed
decimal form with insignificant trailing zeroes removed. Input parsing, native
validation, accounting, emitted-report revalidation, and bounded streaming
encoding all finish before output creation. Native output uses exclusive
creation; an existing path, dangling symlink, or racing creator is never
clobbered. Validation or encoding failure creates no partial report. CLI errors
use exit 2 without a traceback or stdout report.

The composer likewise validates the request and exact source pins and finishes
bounded encoding before creating output. Its writer uses a same-directory
temporary file, flush/fsync, and an exclusive hard link. Existing and racing
outputs are preserved. Both commands are offline and perform no network,
credential, browser, simulation, calibration, or public-assessor invocation.
Deterministic replay requires byte-identical output across repeated runs,
recursive input reordering, and different `PYTHONHASHSEED` values. Any `--out`
replay must use a fresh path; reusing a path must fail closed and preserve its
original bytes.

## Root input and output contracts

The native root object has exactly the following fields; missing or unknown
fields fail closed:

| Field group | Exact fields | Native meaning |
| --- | --- | --- |
| Identity | `schema_id`, `dataset_id`, `scope_id`, `species_id`, `genotype_id`, `environment_id`, `protocol_id` | Exact `/1` input schema and declared native scope labels. A report retains one species/genotype/environment/protocol identity per exact scope; these labels are not authenticated. |
| Intervention and research scope | `intervention`, `research_scope`, `provenance` | Explicit editor/vector/guide/delivery/route and direct-exposure anchors, applicability and generation/cycle scopes, establishment horizon, and declared source provenance. |
| Arms and process identity | `arms`, `assignment_clusters`, `process_batches` | Treated/comparator roles, independent assignment clusters, and culture/media/hormone/vessel/delivery/library/sequencing batch identities. |
| Typed lifecycle | `donors`, `explants`, `cultures`, `vessel_runs`, `regeneration_events`, `mosaic_sectors`, `t0_plants`, `founding_lines`, `ramets`, `propagation_cycles`, `crosses`, `seed_lots`, `progeny_lines`, `lineage_links`, `transitions` | Native subjects, exact scope and disposition, typed acyclic lineage, parent/child allocation, and conserved denominators. |
| Evidence | `requirements`, `assays`, `qc_records`, `observations`, `evidence_ledger` | Prespecified per-arm/per-scope role/time/native-unit requirements, direct assays and QC, native observations, and all seven domain declarations. |
| Boundary | `limitations` | Required caller limitations; fixed method limitations and nonclaims are also emitted. |

`intervention` has exactly `editor_used`, `vector_used`, `guide_used`,
`delivery_used`, `delivery_route`, `direct_exposure_sexual_generation_index`,
`direct_exposure_clonal_cycle_index`, and `description`. The route is exactly
`in_planta`, `in_vitro`, `ex_vitro`, or `not_applicable`; `delivery_used` must
agree with that declaration. Both direct-exposure indices must be zero: source
labels cannot relocate direct edited exposure away from native T0/clonal cycle
zero. An in-planta delivery declaration remains explicit and cannot be inferred
from, or confused with, a tissue-culture regeneration pathway.

`research_scope` has exactly `description`, `multigenerational_scope`,
`establishment_horizon`, `domain_applicability`, and `rationale`. Every D1–D7
applicability entry has exactly `applicable`, `rationale`, `arm_ids`,
`species_ids`, `genotype_ids`, `environment_ids`, `protocol_ids`, `scopes`,
`required_control_kinds`, and `required_roles_by_arm`. Applicable domains require
nonempty exact lists and generation/cycle scopes; not-applicable domains require
empty native scope and role lists. The exact scope product is arm × species ×
genotype × environment × protocol × sexual-generation index × clonal-cycle index
× apomictic-cycle index × reproductive mode. Requirements and observations must
match that product rather than borrowing another arm, control, source, cycle, or
generation.

If a domain is marked `applicable: false` while requirements or observations
remain populated, its gate is `insufficient` with
`populated_domain_marked_not_applicable`, and overall completeness is blocked.
N/A cannot erase native evidence. A genuinely empty not-applicable domain is not
measured evidence and cannot supply a positive claim.

### Native output inventory

The `/1` output retains the normalized input mirrors and adds:

- `research_only: true`, `scope_provenance: declared_unverified`,
  `scope_authenticated: false`, and
  `biological_validation_status: not_established_by_this_tool`;
- `observation_assessments`, `qc_assessments`,
  `native_transition_accounting`, `domain_summaries`, and `evidence_gates`;
- `research_completeness`, including applicable/blocking domains, genuine
  treated-evidence presence, blockers, and `maximum_positive_claim`;
- permanently false `biological_and_clinical_claim_gates` and `readiness`,
  explicit `inference_boundaries`, `input_summary`, and machine-readable
  `nonclaims`;
- exact `resource_usage`, caller `limitations`, and fixed
  `method_limitations`.

Emitted-report validation (`verify_emitted_report_v1`) checks structural
integrity, declared-registry cross-links, transitions, conservation, gates,
claims, readiness, and resource mirrors without live `_build_report`
re-execution. Exact JSON verification rejects forged reports before canonical
encoding or ledger adaptation.

## Seven independent native domains

The accepted domain identifiers and their direct native boundaries are exactly:

| Gate | Exact domain | Required native accounting and non-substitution boundary |
| --- | --- | --- |
| D1 | `plant_regeneration_generational_empirical.explant_callus_and_regeneration` | Initiated explants, actual callus/embryogenic culture and vessel runs where present, regeneration events, independently founded edited events, nonresponse/necrosis/contamination/abortion/selection failure, and the exact declared pathway. Four pathways are `direct_organogenesis`, `direct_somatic_embryogenesis`, `callus_mediated_organogenesis`, and `callus_mediated_embryogenesis`. |
| D2 | `plant_regeneration_generational_empirical.plantlet_rooting_acclimatization_and_establishment` | Rooting, viable plantlets, acclimatization transfer, established survival, physiological establishment, and viable off-type retention. Roots or a rooted shoot alone are not a viable plantlet, acclimatization, establishment, or field performance. |
| D3 | `plant_regeneration_generational_empirical.somaclonal_genomic_and_epigenomic_instability` | Donor/culture/delivery/editor separability; intended, bystander, indel, off-target, de-novo SNV, CNV, aneuploidy and ploidy measurements; vector integration and ongoing integration/expression; mosaicism/chimerism; direct epigenomic measurement; and ongoing editor expression. WGS non-detection is not genomic or epigenomic stability and cannot replace direct epigenomics. |
| D4 | `plant_regeneration_generational_empirical.regenerated_plant_phenotype_and_function` | Longitudinal T0 survival, morphology, development, growth, physiology, off-types, and declared stress outcomes. Genotype, transcriptome, editor expression, or one visible trait is proxy-only and cannot complete whole-plant phenotype/function. This is not field efficacy. |
| D5 | `plant_regeneration_generational_empirical.reproductive_development_and_fertility` | Flowering, reproductive organs, male/female gametes, pollination, fertilization, fruit/seed set, seed viability, germination, native plant/cross/flower/fruit/seed denominators, independent line clusters, and self/reciprocal/fertile-reference controls. Sexual T0 does not fabricate T1 seed-viability/germination requirements; later native seed scopes retain them. |
| D6 | `plant_regeneration_generational_empirical.clonal_propagation_and_cycle_stability` | Propagule initiation, multiplication, rooting/acclimatization and survival by cycle, off-types, genomic/epigenomic/phenotypic fidelity, ongoing editor/vector integration/expression as applicable, ramet/founding nesting, conventional clonal reference, and multi-cycle stability. At least exact post-founding cycles 1 and 2 are required; one cycle is not multi-cycle stability. |
| D7 | `plant_regeneration_generational_empirical.sexual_transmission_and_generational_outcomes` | Allele transmission, zygosity, segregation, mosaic resolution, descendant establishment/phenotype/fertility/instability, descendants' own reproduction, ongoing editor/vector integration/expression as applicable, and reproductive controls. T1 detection/transmission alone is insufficient: exact T1 and T2+ sexual scopes and actual descendants' own reproduction are required. |

Each applicable arm/scope has its own mandatory roles, exact requirements,
controls, observations, and independent components. Declared requirements must
all be selected; a domain-global union cannot hide a missing role in one exact
arm or scope. Proxy roles remain visible but cannot fill native roles.
Comparator-only evidence cannot create treated completeness. Populated-domain
N/A relabeling, role deletion, proxy substitution, and control substitution all
fail closed.

## Direct pathways, typed lifecycle, and lineage conservation

### Native pathways are not delivery-route shortcuts

Direct organogenesis and direct somatic embryogenesis originate at the explant
through `direct_regeneration`; they cannot acquire actual or fictitious callus,
embryogenic-culture, or vessel ancestry. Callus-mediated organogenesis requires a
callus culture, while callus-mediated embryogenesis requires an embryogenic
culture. Vessel ancestry is accepted only when explicitly present and consistent
with the event's `vessel_run_id`. These four native regeneration pathways are
separate from the intervention's `in_planta`, `in_vitro`, or `ex_vitro` delivery
route. Direct somatic embryogenesis in tissue culture is not evidence of direct
in-planta editing.

### Typed subjects and edges

Subject IDs are globally unique across `donors`, `explants`, `cultures`,
`vessel_runs`, `regeneration_events`, `mosaic_sectors`, `t0_plants`,
`founding_lines`, `ramets`, `propagation_cycles`, `crosses`, `seed_lots`, and
`progeny_lines`. Their native ID fields are respectively `donor_id`,
`explant_id`, `culture_id`, `vessel_run_id`, `regeneration_event_id`,
`mosaic_sector_id`, `t0_plant_id`, `founding_line_id`, `ramet_id`,
`propagation_cycle_id`, `cross_id`, `seed_lot_id`, and `progeny_line_id`.
Regeneration, sector, founding, ramet/cycle, self/outcross/reciprocal/
fertile-tester cross, seed, and progeny relationships use endpoint-checked typed
`lineage_links`. Orphan, duplicate, reversed, cyclic, cross-scope, generation-
skipping, cycle-skipping, and identity-laundering links fail closed.

Source `T0`/`T1` and clonal-cycle labels are annotations only. Machine
`sexual_generation_index`, `clonal_cycle_index`, and `apomictic_cycle_index`
retain native meaning. Founding identity, seed family, and ramet nesting cannot
be changed to manufacture independent lineages.

### Conserved native transitions

`transition_id` identifies a **process definition**, not a selectable biological
unit. Transition records use the same exact native scope and assignment cluster
as their allocated subjects and require native stage topology, exact typed
parent/child edges, and exactly one allocation per subject on a given native
unit/stage/scope basis. Split or pooled child IDs must reconcile to exact typed
edges and `advanced_child_ids`.

Every transition must satisfy exactly:

```text
allocated = advanced + resolved_loss + validly_excluded + unknown
```

The four category lists are disjoint and exhaustive. Every resolved loss has
exactly one native reason. Nonresponse, contamination, necrosis, rooting or
acclimatization failure, infertility, non-germination, death, destructive
sampling, abortion, selection failure, follow-up loss, valid exclusion, and
unknown disposition remain visible. Post-allocation subjects cannot be silently
omitted to improve outcomes.

Output retains native counts, never invents a rate. Empty allocation is **0/0,
undefined**, not 0%; `advanced_over_allocated` and
`resolved_loss_over_allocated` remain `null`, with
`rate_status: undefined_zero_denominator`. Nonempty conserved allocations remain
`not_computed_native_counts_only`. Unknown disposition is not zero loss.
`observed_zero_resolved_loss` requires a nonempty conserved allocation, no
unknown subjects, and an empty resolved-loss list.

## Independent process components, schedules, and completers

Molecularly distinct regeneration-event IDs do not automatically represent
independent biological processes. Connected components preserve shared donors,
cultures, process batches, assignment clusters, founding lines, seed families,
and typed lineage. Culture, media, hormone, vessel, delivery, library, and
sequencing batch sharing can collapse components; a batch unique to one arm can
instead expose arm/process or arm/assay confounding. Ramets remain nested in
their founding component, sibling progeny retain their seed-family component,
and technical explants, shoots, calli, ramets, crosses, seeds, siblings, plates,
images, libraries, assays, and replicates never inflate independent `n`.

For every exact requirement/subject/scheduled-time combination, exactly one
eligible direct measured observation is required. Duplicates and technical
repeats block rather than increasing `n`. Every expected independent component
must be eligible, with at least **two** eligible components per requirement and
at least **two common completer components** in the intersection of all
mandatory non-proxy requirements within each exact arm/species/genotype/
environment/protocol/generation/cycle/reproductive-mode scope. Different
subjects, ancestors, controls, sources, cycles, generations, or survivor subsets
cannot be stitched into those intersections.

**Two components is a research-record completeness floor, never statistical
power, an incidence denominator, or evidence of safety.** D4 requires
longitudinal whole-plant schedules; D7 descendant phenotype/fertility requires
longitudinal observations; and ongoing editor/vector persistence roles require
at least two direct times. Establishment and descendant horizons remain
prespecified. Destructive, terminal, excluded, lost, or unknown-disposition
subjects stay visible but cannot become longitudinal completers for D2, D4, D5,
D6, D7, or D3 persistence. Viable off-types and null segregants remain in native
denominators and lineage rather than being silently deleted.

## Controls, provenance, assays, QC, and native observations

### Exact per-scope controls and provenance

Supported comparator control kinds are exactly `uncultured_donor_baseline`,
`tissue_culture_only_regeneration`, `mock`, `delivery`, `route`, `vector`,
`editor_null`, `non_targeting_guide`, `fertile_tester`, `reciprocal_cross`,
`conventional_clonal_reference`, and `null_segregant`. Applicability derives the
required subset per domain and intervention. D3/D4 require uncultured donor
baseline; D6 requires conventional clonal reference; D5/D7 require fertile and
reciprocal controls; editor/vector/guide/delivery declarations trigger their
corresponding controls. Null segregants are supplemental only and cannot replace
a required baseline or control. An uncultured donor baseline cannot be derived
from cultured material.

Self-cross controls require the same male/female parent and no fertile tester.
Reciprocal crosses must exactly reverse male/female parents through paired native
records. Fertile-tester crosses require an actual declared fertile-reference
parent with direct positive flowering, reproductive-organ, relevant gamete, and
successful functional self-cross evidence. Renaming a cross kind cannot satisfy
these roles.

Provenance `record_kind` is `measured`, `synthetic`, `derived`, `model`, or
`qc_only`. Measured provenance and direct empirical/measurement flags are checked
independently for dataset/domain, assignment cluster, process batch, lineage,
typed subject, assay, observation, and QC. A measured root cannot launder
synthetic, derived, model, QC-only, proxy, or non-direct records. All identity,
lineage, provenance, schedule, denominator, and QC declarations remain
unauthenticated.

### Assays and QC

Assay kind is exactly `<role>_native_assay`, with quantitation fixed by the native
role. Species and reagent species must match the requirement; matrix/stage
appropriateness and both direct flags are mandatory. Sequencing-backed assays
require exact library and sequencing batch identities. Every required assay QC
component must be unique, direct measured-provenance, and `passed`.

All assays require `specificity`, `sensitivity`, `assay_positive_controls`,
`assay_negative_controls`, `stage_matrix_qc`, and `provenance_chain`.
Quantitative assays additionally require `precision`, `lod`, `loq`, `matrix`,
and `stability`. Domain QC is also mandatory:

| Domain | Additional required QC components |
| --- | --- |
| D1 | `native_unit_accounting`, `pathway_identity` |
| D2 | `establishment_horizon`, `plantlet_identity` |
| D3 | `genomic_epigenomic_separability`, `ploidy_calibration`, `mosaic_detection` |
| D4 | `whole_plant_longitudinal_identity`, `off_type_retention` |
| D5 | `flower_fruit_seed_identity`, `gamete_control_validity` |
| D6 | `cycle_fidelity`, `founding_nesting` |
| D7 | `allele_specificity`, `segregation_accounting`, `generation_accuracy` |

QC-only assays, QC-only observations, failed/missing QC, non-direct assays, and
unselected occurrences do not become measured coverage.

### Native values, denominators, bounds, and artifacts

Requirements bind exact domain/role/subject kind/scope/stage/native unit/
resolution/collection mode/schedule. Observations bind the same requirement,
assay, typed subject, scope, native unit, source context, and scheduled time;
actual time must equal the prescheduled exact Decimal time. Quantitative values
are finite nonnegative exact Decimals; qualitative findings retain bounded
native text. No unit conversion or pooling occurs.

Measured observations require explicit detection:

- `positive` requires a positive numeric value or nonnull qualitative finding;
  a numeric positive below its exact LOD or LOQ blocks;
- `negative` requires a native result, not null, and numeric zero cannot be
  smuggled into this category;
- `observed_zero` requires exact numeric zero, a positive native denominator in
  the same unit, `fully_ascertained: true`, and no LOD/LOQ bound;
- `below_lod` and `below_loq` require null value and the corresponding positive
  native bound, with LOD never above LOQ; and
- nonmeasured `not_assessed`, `unevaluable`, `conflicting`, or `unknown` records
  require null value/bounds/denominator/ascertainment and `not_applicable`
  detection.

Below-LOD/LOQ results are measured bounds, not zero, absence, survival, or
stability. Missing/null/unknown remains unknown, never observed zero. Valid
measured negative and observed-zero records remain visible research accounting
and do not establish safety or harm. Technical artifact kind/count must agree;
artifacts remain annotations, not independent units.

## Polyploid, sector, persistence, and reproductive-mode boundaries

D3 `resolution_scope` is `whole_line_resolved`, `sector_specific`, or
`not_applicable`; native whole-line completion requires `whole_line_resolved`.
The expected resolved subject is T0 at generation/cycle zero, a ramet for later
clonal cycles, or a progeny line for later sexual generations. Sector-specific
measurements remain visible but cannot complete a whole-line role or common
completer.

Mosaic sectors, T0 plants, ramets, and progeny lines carry explicit mosaicism,
chimerism, allele-dosage, homeolog-resolution, and haplotype-resolution states;
sectors/progeny also carry mosaic-resolution state. Non-mosaic subjects cannot
carry mixed dosage, and `mosaic_resolved` must agree with mosaic-resolution
state. Positive whole-line D3 evidence requires resolved homeolog and haplotype
states, nonchimeric and non-mosaic/resolved material, and nonmixed/known dosage.
Positive D7 transmission, zygosity, and segregation observations likewise reject
unresolved homeolog/haplotype or mixed/unknown allele, zygosity, and dosage
states. Polyploid accounting therefore cannot be replaced by an unresolved bulk
genotype or one sector.

Ongoing `ongoing_editor_expression` is mandatory in D3, D6, and D7. When a
vector is used, `ongoing_vector_integration` and `ongoing_vector_expression`
are also mandatory in those domains, alongside native vector-integration
accounting. These persistence roles require repeated direct measurements and
cannot acquire longitudinal completers from destructively sampled or otherwise
terminal subjects. Mosaic or ongoing editing is not stability.

Sexual and autonomous apomictic records use separate machine scopes. Sexual
scope has `reproductive_mode: sexual` and apomictic cycle zero; `cross_seed`
advances the sexual-generation index by exactly one. Autonomous apomictic seed
lots instead use `apomictic_t0_seed` or `apomictic_progeny_seed`, advance the
apomictic-cycle index by exactly one, retain sexual generation zero, and have no
sexual cross parent. Apomictic D5 scopes do not fabricate sexual pollination,
fertilization, or self/reciprocal/fertile-tester controls. D7 remains sexual:
clonal cycles and apomictic cycles cannot satisfy sexual transmission or T2+
descendant reproduction. In every mode, a descendant's own reproduction requires
actual typed crosses or apomictic seed lots, not a fertility flag.

## Maximum claim and permanent nonclaims

The maximum native positive claim is exactly
**`eligible_for_scoped_human_review`**, and only when at least one domain is
applicable, every applicable domain is measured complete with no blockers, and
genuine treated direct measured evidence is present. Otherwise it is exactly
`none`. This is an upper bound on declared research-record completeness, not
biological validation or a plant, agronomic, ecological, clinical, or readiness
conclusion.

Every emitted readiness flag is permanently false:

- `biological_validation_established`;
- `agronomic_efficacy_established` and `field_efficacy_established`;
- `ecological_safety_established` and `heritable_safety_established`;
- `environmental_release_ready`;
- `clinical_efficacy_established`, `clinical_safety_established`, and
  `clinical_ready`;
- `human_relevance_established`;
- `lifespan_extension_established` and `rejuvenation_established`; and
- `intervention_authorized`.

The same boundary separately denies food/feed safety, cultivar or commercial
readiness, environmental-release authorization, and any human aging transfer.
No composite agronomic/ecological score is computed. Plant phenotype is not
field efficacy, and neither plant regeneration nor sexual/apomictic persistence
establishes heritable safety.

All thirteen native nonclaims have `claim_supported: false`:
`direct_path_not_callus`, `roots_not_establishment`, `off_types_retained`,
`wgs_nondetection_not_stability`, `whole_plant_not_proxy`,
`vegetative_cycle_not_generation`, `t1_not_multigenerational`,
`independence_floor_not_power`, `technical_replicates_not_n`,
`unknown_null_not_zero`, `declared_provenance_unverified`, `scoped_review_only`,
and `no_pooling_or_conversion`.

## Strict loader, exact Decimal, canonical output, and resource limits

Input is bounded, chunked, regular-file UTF-8 JSON read in **1,048,576-byte**
chunks. The loader rejects duplicate object keys, NaN/Infinity, invalid UTF-8,
non-object roots, excessive nesting/nodes, oversized numbers, unknown fields,
and duplicate registry IDs. JSON integers are parsed in bounded nine-digit
chunks independently of interpreter integer-string limits. JSON decimals retain
exact `Decimal` values; booleans are not numbers. In-memory floats accepted by
the Python API must be finite and are converted explicitly, never rounded for
comparison. Exact Decimal arithmetic governs schedules, actual times, native
values, LOD/LOQ, and horizon comparisons without dependence on the active decimal
context.

Canonical output uses bounded iterative traversal and a counting streaming sink
rather than recursive subtree materialization. Exact emitted-report comparison
precedes encoding. The following native limits are hard ceilings; exceeding one
fails rather than silently dropping records:

| Resource | Exact native ceiling |
| --- | --- |
| Input / serialized native output | **32,000,000 bytes** / **64,000,000 bytes**, including the output newline |
| JSON structure | nesting **128**; **1,000,000 nodes** |
| Numeric bounds | **4,000 JSON-integer digits**; **4,000 native-decimal digits**; absolute native-decimal exponent **4,000**; absolute native numeric magnitude at most **`1e300`** |
| Arms / applicability lists | **128 arms**; **16 species IDs**, and **128 each** genotype/environment/protocol IDs per domain; **128 generation/cycle/reproductive-mode scopes per domain** |
| Assignment and biological registries | **4,096 assignment clusters** and **4,096 records in each biological registry** |
| Process and lineage | **4,096 process batches**; **4,096 transitions**; **65,536 lineage links** |
| Evidence collections | **4,096 requirements**; **4,096 assays**; **65,536 QC records**; **65,536 observations total**; **4,096 observations per typed subject** |
| Schedules | **128 exact assessments per requirement** |
| Precharged work | **1,000,000 required combinations** before materialization; **1,000,000 candidate scopes** before per-subject schedule probes; **1,000,000 typed graph-work units** before traversal |
| Diagnostics | **20,000 blocking reasons graph-wide**; **512 retained gaps per domain**, with total gap counts and truncation retained |

Applicability ID lists and required-role lists are unique and bounded; ordinary
native IDs/descriptions/units are also length-bounded. Registry category lists,
parent/child lists, and observation work are validated before gate evaluation.
`resource_usage` records limits, use, per-domain required/candidate work, graph
work, blocker use, gap truncation, and encoding checks.

## Cross-model safety ledger adapter

`compose-safety-evidence-ledger` accepts only the exact native output schema and
analysis kind. It requires exact source raw bytes, byte count, lowercase SHA-256,
and matching report/request scope labels. Relative sources must remain beneath
the request directory after symlink resolution; absolute paths, `..` escapes,
special files, and escaping symlinks are refused. At ledger ingress, single-pass
`SourcePlan` (`verify_emitted_report_v1`) structurally verifies each plant
source and checks native conservation invariants once without live
`_build_report` re-execution, the public plant assessor, another public
assessor, a simulator, or a calibrator. Composition retains
`public_assessment_entrypoints_invoked: false`,
`simulation_models_rerun: false`, `calibration_rerun: false`, and the frozen
compatibility flag `empirical_assessments_recomputed_for_native_validation: true`
(no live `_build_report` re-execution occurs).

Only plant-schema source JSON selects the native exact-Decimal/bounded-integer
parser. Only a composition containing a plant source selects plant-aware
exact-Decimal output encoding and conditional native nonclaims, limitations, and
resource fields. Mixed compositions retain legacy source lexemes; when no plant
source participates, legacy parsing, encoding, nonclaims, resources, and composed
bytes remain unchanged.

The adapter retains exact native scope/intervention/route, every biological and
process registry, lineage and transitions, requirements/schedules, assays/QC,
observations and assessments, independent-component/common-completer maps,
domain summaries, nonclaims, readiness/inference boundaries, input summary, and
native `resource_usage`.

### Fifteen exact selector kinds

Plant requirements accept exactly these fifteen unique selector kinds:

1. `donor_ids`;
2. `founder_ids`;
3. `culture_ids`;
4. `assignment_cluster_ids`;
5. `lineage_ids`;
6. `generation_ids`;
7. `clonal_cycle_ids`;
8. `explant_ids`;
9. `propagule_ids`;
10. `cross_ids`;
11. `seed_ids`;
12. `endpoint_ids`;
13. `assay_ids`;
14. `unit_ids`; and
15. `qc_ids`.

Empty or omitted arrays impose no additional ID restriction. These selectors are
accepted only for the seven plant domains; unrelated selector families are
rejected rather than overloaded, and plant-only lifecycle/QC selectors are
rejected for unrelated schemas. Each requested-ID array retains the composer cap
of 256 unique IDs.

Typed unit mapping is deliberate: donors map to `donor_ids`, founding lines to
`founder_ids`, cultures to `culture_ids`, progeny lines to `lineage_ids`,
explants to `explant_ids`, ramets to `propagule_ids`, crosses to `cross_ids`, and
seed lots to `seed_ids`. Native non-transition subject IDs can also be
`unit_ids`. Vessel runs, regeneration events, mosaic sectors, T0 plants, and
propagation cycles have no additional dedicated selector family, although their
native IDs can be unit IDs where a requirement uses that subject kind.

**Transition IDs are intentionally process definitions, not `unit_ids`.** A
transition-scoped observation retains its process and assignment context but
does not fabricate a selectable transition unit. Independent component IDs are
also not selector `unit_ids`.

### Whole-occurrence conjunction before deduplicated union

For any nonempty selector, each qualifying native observation-assessment
occurrence, identified by source and `native_observation_id`, must satisfy the
**conjunction of every nonempty selector kind**: it must contain at least one
requested ID from every such kind. Registry backfills cannot participate in this
occurrence conjunction. The composer then takes the **deduplicated union of
qualifying occurrences** for requested-ID coverage. Several qualifying
occurrences can collectively cover several requested IDs, so one occurrence need
not contain every requested ID; every requested ID must nevertheless appear in
that union.

A donor in one occurrence and founder in another, or a treated unit in one and a
comparator unit in another, cannot be stitched. Ancestor/descendant, shared-ID,
cross-source, cross-arm, cross/cross-seed, cycle, and generation substitutions
fail closed. An empty or inadequate union emits
**`plant_regeneration_joint_occurrence_gap`**, status `blocked_missing`/coverage
`missing`, and exact missing tuple members in `joint_occurrence_gap_ids` as
`kind:id`. Independent registry hits cannot repair that gap.

QC-only assays and unobserved typed subjects, endpoints, assays, units, and QC
are backfilled once as ineligible/`not_assessed` with unique native pointers;
they never become measured evidence. Unselected requirement/time occurrences
emit `plant_requirement_time_not_gate_selected`. QC failure, synthetic/inferred/
proxy records, not-assessed occurrences, and otherwise ineligible measurements
retain native status, reasons, and JSON Pointers. Measured negative,
observed-zero, and bounded occurrences remain separately visible research
accounting, not automatic safety, harm, absence, or stability. Identical
same-scope sources are ambiguous; contradictory declarations conflict. No winner,
average, or majority vote is selected.

### Composer work and output limits

The adapter retains exact native resource usage and adds three separate
precharged plant budgets:

- aggregate plant **candidate scopes: 1,000,000**, summed from native mirrors
  before claim coverage;
- plant **selector occurrences: 1,000,000**, charged before occurrence
  filtering; and
- plant **selector/gap work: 8,000,000**, also charged before occurrence
  filtering.

Empty selectors impose no additional selector-occurrence or selector/gap scan.
Budget excess fails rather than skipping a source, registry, or occurrence.
Existing composer ceilings remain separate and exact: request **4,000,000
bytes**; each source **64,000,000 bytes**; aggregate declared source bytes
**128,000,000**; **16 reports**; **32 claims**; **64 requirements per claim**;
**256 total requirements**; **256 unique IDs per requested-ID array**; JSON
nesting **128**; at most **120 pairwise compatibility records**; and serialized
composed output **32,000,000 bytes including the trailing newline**.

The committed example research claim remains **`blocked_missing`** with every
domain `not_assessed`, and its biological/clinical claim remains
**`blocked_biological_or_clinical_nonclaim`**; both have
`claim_supported: false`. Even a custom complete measured-looking native report
can reach at most `eligible_for_scoped_human_review`; biological/clinical claims
remain blocked and every readiness flag false.

## Nonduplication with Waves 21 and 23 and separate release assessments

These native scopes are complementary, not interchangeable:

- **Wave 21 retains exposure, persistence/clearance, excretion/shedding, and
  environmental release** in
  [`ORGANISMAL_EXPOSURE_EMPIRICAL.md`](ORGANISMAL_EXPOSURE_EMPIRICAL.md). Plant
  whole-organism burden, non-target tissue, pollen/soil/water release, recovery,
  and mass balance are not regenerated-plant establishment, phenotype,
  reproductive, or generational outcomes. This Wave 24 guide does not duplicate
  or replace those exposure records.
- **Wave 23 remains human/animal reproductive and developmental accounting** in
  [`REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md).
  Its parental, pregnancy, birth, offspring, and multigenerational scopes do not
  transfer to plant regeneration or plant sexual/apomictic generations.
- Plant phenotype/function is **not agronomic or field efficacy**. Field and
  multi-season performance, environmental release, ecological/heritable safety,
  food/feed safety, and cultivar/commercial readiness remain separate assessments.
  No composite agronomic/ecological score or human aging, lifespan, rejuvenation,
  or clinical transfer is computed.

The committed catalogs are not denominators for this contract. The three
existing plant records `plant-cbe-2017`, `plant-cbe-offtargets-2019`, and
`rice-seedcoat-cbe-2021` remain **abstract-only indexed metadata** in
`data/plant_addendum.json`; their null or not-stated regeneration, progeny,
field-line, tissue-culture, and off-target gaps cannot be converted into native
counts or outcomes.

## Source-rationale map, never biological validation

The following sources motivate why the gates distinguish native processes and
controls. They are **not imported as measured Wave 24 datasets**, do not
authenticate the synthetic demo, and do not establish biological validation,
field performance, food/feed safety, ecological/heritable safety, commercial or
environmental-release readiness, human clinical claims, or authorization. These
are bounded agent-run source mappings, not owner independent review.

| Source | Limited rationale used here | Boundary that must not be inferred |
| --- | --- | --- |
| [PMC7401131](https://pmc.ncbi.nlm.nih.gov/articles/PMC7401131/) / [DOI 10.1104/pp.19.01194](https://doi.org/10.1104/pp.19.01194) | Secondary review rationale for keeping regeneration, establishment, downstream phenotype, and reproductive scope separate. | A review is not a native measured denominator, universal regeneration rate, stability result, or field/clinical claim. |
| [PMC6587709](https://pmc.ncbi.nlm.nih.gov/articles/PMC6587709/) / [DOI 10.1111/pbi.13020](https://doi.org/10.1111/pbi.13020) | Motivates shared-founder independence and explicit off-target accounting: the source reports shared-founder T1 material and **four confirmed off-targets**. | It must not be cited as zero off-targets, independent-event inflation, multigenerational safety, or proof that T1 detection is sufficient. |
| [DOI 10.3389/fpls.2022.883847](https://doi.org/10.3389/fpls.2022.883847) | Tissue-culture **direct somatic embryogenesis** motivates a direct regeneration pathway without fictitious callus; selection escapes and `MR` infertility motivate retention of selection and fertility outcomes. | It is not direct in-planta editing, and direct embryogenesis does not establish viable establishment, fertility, or stability. |
| [DOI 10.1186/s13007-019-0503-z](https://doi.org/10.1186/s13007-019-0503-z), with [correction DOI 10.1186/s13007-019-0540-7](https://doi.org/10.1186/s13007-019-0540-7) | Wheat protocol context is cited only together with its correction when motivating native pathway and record boundaries. | Superseded protocol values are not reproduced here; no corrected protocol, denominator, or outcome is inferred from the original alone. |
| [DOI 10.1007/s00299-026-04057-4](https://doi.org/10.1007/s00299-026-04057-4) | Online-first review used cautiously by DOI for broad regeneration/generational scope mapping; metadata conflict is explicitly retained. | Conflicting 2026/2027 metadata is not normalized into a confident publication-year claim, and the review supplies no native validation. |
| [DOI 10.1371/journal.pgen.1010479](https://doi.org/10.1371/journal.pgen.1010479) | Arabidopsis organ- and factor-specific epigenetic persistence motivates direct, separately scoped epigenomic measurements. | It is not CRISPR evidence, crop-wide proof, a universal persistence rule, or a substitute for whole-line resolution. |
| [PMC11628256](https://pmc.ncbi.nlm.nih.gov/articles/PMC11628256/) / [DOI 10.3389/fpls.2024.1496861](https://doi.org/10.3389/fpls.2024.1496861) | Diploid potato mosaic and ongoing-editing context motivates sector, dosage, ongoing editor/vector, and longitudinal persistence gates. | It is not commercial tetraploid evidence, and mosaic/ongoing editing is not genomic, phenotypic, clonal, or generational stability. |
| [DOI 10.7554/eLife.00354](https://doi.org/10.7554/eLife.00354) | Rice sexual-generational epigenetic persistence motivates separating sexual transmission and descendant outcomes from T0 or clonal cycles. | It does not establish a universal phenotype, persistence rate, crop-wide rule, or heritable safety conclusion. |
| [DOI 10.3389/fpls.2023.1225775](https://doi.org/10.3389/fpls.2023.1225775), [DOI 10.1007/s00497-024-00499-6](https://doi.org/10.1007/s00497-024-00499-6), and [DOI 10.3390/plants11131639](https://doi.org/10.3390/plants11131639) | Apomixis and reproductive-mode literature motivates autonomous apomictic seed-lineage scopes distinct from sexual generations. | Apomictic cycles cannot be relabeled as sexual T1/T2 outcomes or used to fabricate sexual crosses and controls. |
| [PMC6954279](https://pmc.ncbi.nlm.nih.gov/articles/PMC6954279/) and [PMC6158239](https://pmc.ncbi.nlm.nih.gov/articles/PMC6158239/) | In-planta germline-boundary context motivates keeping delivery route, direct exposure, regeneration, and actual descendant lineage separate. | An in-planta route or germline-targeting claim is not functional transmission, descendant reproduction, or heritable safety. |
| [PMC5853877](https://pmc.ncbi.nlm.nih.gov/articles/PMC5853877/) | Functional-fertilization context motivates direct reproductive-stage observations and fertile/self/reciprocal controls rather than proxy fertility labels. | Gamete or molecular proxies, pollination labels, or fertility declarations alone do not establish functional fertilization or seed outcomes. |

No source row supplies an input observation, a rate, an independent component,
or a passing gate. Literature-derived rationale never upgrades `not_assessed`,
unknown, synthetic, or incomplete records.

## Focused verification, observed signoffs, and exact pins

Focused native and ledger verification commands are:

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

Observed final results are:

- `uvx ruff check src tests scripts`: **PASS**.
- Full discovery: **1,209 tests OK in 1167.041s**, including native **116/116**
  and plant ledger **17/17**; the full cross-model ledger remains **134/134**.
- `python3 -B scripts/verify_hub.py`: **1,209 tests OK in 1152.387s**, with
  **20 receipts**, **13 modalities**, **2 vectors**, and **web bundle OK**.
- Independent `PYTHONHASHSEED=0/1` native and composed replay was exact:
  stdout equaled file bytes, and every no-clobber retry returned **exit 2 with
  empty stdout and an unchanged destination**. Exact native, request, and
  composed pins are retained below.
- All **19 prior artifact/request hashes** and all **7 prior composed hashes**
  remained unchanged under both seeds; no-plant outputs lacked plant vocabulary.
- `git diff --check` was clean. The 21-path secrets-guard review found only the
  descriptive `ANALYSIS_KIND` constant as a false positive, with no credentials.

For contract inspection (`required_root_keys`, enums, `NONCLAIMS`, selectors,
and limits), run `basehub schema --contract plant_regeneration_generational_empirical`.
Python API callers of `assess_plant_regeneration_generational_empirical_input`
may pass exact `Decimal` or finite numeric inputs, receive normalized `Decimal`
values inside returned dictionaries, and should serialize via
`encode_plant_regeneration_generational_empirical` rather than `json.dumps`.

For deterministic native/composed replay, write two fresh outputs and require
byte equality with stdout, expected SHA-256, and append-only behavior. A compact
local check is:

```sh
work="$(mktemp -d)"
basehub assess-plant-regeneration-generational-evidence \
  --dataset examples/plant_regeneration_generational_empirical_demo.json \
  --out "$work/native.json" > "$work/native.stdout"
cmp "$work/native.json" "$work/native.stdout"
sha256sum "$work/native.json"
# Reusing native.json must exit 2 and leave its bytes unchanged.
basehub assess-plant-regeneration-generational-evidence \
  --dataset examples/plant_regeneration_generational_empirical_demo.json \
  --out "$work/native.json"

basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json \
  --out "$work/composed.json" > "$work/composed.stdout"
cmp "$work/composed.json" "$work/composed.stdout"
sha256sum "$work/composed.json"
# Reusing composed.json must exit 2 and leave its bytes unchanged.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json \
  --out "$work/composed.json"
```

Current observed native evidence is an **independent semantic/security/release
GO with 116/116 native tests**. The plant ledger has an **independent functional
audit GO with 17/17 tests**. The complete focused ledger suite also passed
**134/134 tests**, and Ruff checks on the changed implementation/test files passed.
Different-`PYTHONHASHSEED` native and composed double replays were byte-identical,
stdout matched file bytes, and exclusive no-clobber behavior was preserved. The
focused adversarial record also reports **874/874 individual transition deletions
blocked** and **789/789 exact scope-role deletions blocked**. All **19 prior
artifact/request pins** and all **7 prior composed output pins** are preserved.
The full-repository results and independent final replay evidence are recorded
above.

Exact Wave 24 pins are:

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

The visibly synthetic demo input is **10,873 bytes** and has no replay-pin hash
here. Historical Wave 24 checkpoint configuration: branch
`wave/plant-regeneration-generational-empirical-2026-12-19` with annotated tag
`checkpoint/wave24-plant-regeneration-generational-empirical-2026-12-19`.
No real measured dataset,
wet-lab result, owner independent review, biological validation, field/release
readiness, food/feed safety, clinical claim, lifespan/rejuvenation claim, or
intervention authorization is added.
