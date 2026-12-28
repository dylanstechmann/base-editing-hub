# Reproductive and developmental empirical evidence intake

## Research-only boundary

`basehub assess-reproductive-developmental-evidence` is a pure-Python-standard-
library, offline, deterministic CLI for declared-record, independent-cluster
human/animal reproductive and developmental evidence accounting. It validates
native identities, typed lifecycle and lineage registries, support episodes,
requirements, observations, assay QC, dispositions, and exact schedules;
reconciles stage transitions and common completers; inventories gaps; and
recomputes eight research-completeness gates. It does **not** create biological
evidence or authenticate provenance. It runs no reproductive simulation,
estimates no risk or incidence, performs no cross-species, generation, stage,
support, or arm pooling, converts no developmental ages, and computes no
composite safety, efficacy, gestational-equivalence, or readiness score.

- Input schema: `baseevidence-reproductive-developmental-empirical-input/1`
- Output schema: `baseevidence-reproductive-developmental-empirical/1`
- Analysis kind:
  `offline_deterministic_reproductive_developmental_independent_unit_evidence_accounting`
- Implementation: `src/baseevidence/reproductive_developmental_empirical.py`
- Synthetic failing input: `examples/reproductive_developmental_empirical_demo.json`
- Separate ledger artifact and request:
  `examples/cross_model_safety_ledger/reproductive_developmental_empirical.json`
  and
  `examples/cross_model_safety_ledger/request_reproductive_developmental.json`

The current demo is visibly **SYNTHETIC TEST-ONLY**, unverified, empty, and
**animal** scoped with an explicit artificial-womb support declaration. Its
registries and observations are empty, every native gate is `not_assessed`,
research completeness fails, and its maximum positive claim is `none`. It is
not a human, animal experiment, plant, pregnancy, birth, offspring, clinical,
or biological record. TEST-ONLY measured-looking human and animal fixtures in
native and ledger tests are wholly invented gate tests; `measured` labels do not
authenticate a source or supply a biological result. This agent-run accounting
belongs to the owner's personal hobby and learning project and does not imply
owner-performed wet-lab, animal, human, or clinical work.

## Exact command and output behavior

The command contract is exactly:

```sh
basehub assess-reproductive-developmental-evidence --dataset <JSON> [--out <PATH>]
```

For the committed, visibly synthetic failing demo:

```sh
# Print canonical JSON without creating a file; this demo fails closed.
basehub assess-reproductive-developmental-evidence \
  --dataset examples/reproductive_developmental_empirical_demo.json

# Also create a new output; an existing path is never overwritten.
basehub assess-reproductive-developmental-evidence \
  --dataset examples/reproductive_developmental_empirical_demo.json \
  --out artifacts/reproductive-developmental-empirical.json
```

Stdout and `--out` contain identical compact, sorted-key, strict-finite UTF-8
JSON with exact decimal lexemes and a trailing newline. Input reading,
validation, accounting, and bounded streaming encoding finish before output
creation. The writer uses exclusive creation; an existing, dangling-symlink, or
racing output is preserved. Errors use exit 2 without a traceback or partial
output. A valid report is an audit of the declared records, not evidence that
the records or their provenance are genuine.

## Input schema

The root object has exactly these 32 required fields (`REQUIRED_INPUT_KEYS` = 32; `OPTIONAL_INPUT_KEYS` = `[]`); unknown or missing fields fail closed. Inspect the machine-generated contract via `basehub schema --contract reproductive_developmental_empirical`.

| Field group | Exact root fields | Native meaning |
| --- | --- | --- |
| Identity and scope | `schema_id`, `dataset_id`, `scope_id`, `species_id`, `model_class` | Exact input schema plus one declared dataset, scope, species, and `human` or `animal` model. Plants are unsupported. |
| Intervention and native context | `intervention`, `administration_route`, `target`, `time_unit`, `support_context`, `research_scope`, `provenance` | One intervention/formulation, route, target, native time unit, support context, research applicability, and declared source provenance. |
| Allocation registries | `strata`, `arms`, `formulations`, `assignment_clusters` | Native biological strata, treated/comparator arms, component-explicit formulations, and independent assignment/founding clusters. |
| Typed lifecycle registries | `parents`, `matings`, `pregnancies`, `birth_cohorts`, `conceptuses`, `support_episodes`, `offspring`, `generations`, `lineage_links`, `stage_transitions` | Separate native subjects, roles, origins, lifecycle edges, and conserved transition denominators. |
| Evidence records | `requirements`, `assays`, `qc_records`, `observations`, `evidence_ledger` | Prespecified native requirement/time/role records, direct assays and QC, native observations, and all eight domain declarations. |
| Boundary | `limitations` | Required human-readable limitations; fixed method limitations and nonclaims are also emitted. |

### Scope and applicability objects

`intervention` has exactly `intervention_id`, `formulation_id`, `editor_used`,
`vector_used`, `payload_used`, `direct_exposure_generation_ids`, and
`description`. `administration_route` has exactly `route_id` and `description`;
`target` has exactly `target_id` and `description`.

`support_context` has exactly `support_context_id`, `mode`, `support_kinds`,
`artificial_womb_declared`, `declaration`, and `rationale`. `mode` is `in_utero`
or `ex_utero`. Ex-utero reports require one or more of
`preimplantation_culture`, `postimplantation_embryo_support`, and
`artificial_womb_fetal_support`; in-utero reports cannot declare those support
kinds or artificial-womb equivalence. `artificial_womb_declared` must exactly
match inclusion of `artificial_womb_fetal_support`.

`research_scope` has exactly `description`, `required_control_kinds`,
`domain_applicability`, `clinical_mating_records_applicable`,
`clinical_mating_records_rationale`, `multigenerational_scope_rationale`, and
`rationale`. Every D1–D8 applicability entry has exactly `applicable`,
`rationale`, `arm_ids`, `stratum_ids`, `generation_ids`, and
`support_context_ids`. Applicable domains need nonempty exact lists;
not-applicable domains need empty lists and a structured rationale. An
applicable scope is the exact product of its arm, stratum, generation, and
single support context, never a pooled substitute.

Every provenance object has exactly `record_kind`, `source_description`, and
`source_locator`, with `record_kind` one of `measured`, `synthetic`, `derived`,
or `model`. Disposition objects carry exact nullable booleans for
`early_death`, `withdrawn_or_lost`, `validly_excluded`,
`unknown_disposition`, `destructive_sampling`, and `loss_to_followup`, plus
`terminal_time`, `terminal_prescheduled`, and `reason`. Null is unknown, never
false, absence, survival, or a measured negative.

### Typed registry fields

Each record in the lifecycle registries `parents`, `matings`, `pregnancies`,
`birth_cohorts`, `conceptuses`, `support_episodes`, `offspring`, and
`stage_transitions` includes its own ID, exact
`arm_id`/`stratum_id`/`generation_id`/`support_context_id`,
`assignment_cluster_id`, and `founding_lineage_id`, with the additional native
fields below. IDs cannot be reused across subject kinds.

| Registry | Native fields in addition to the typed scope/cluster fields |
| --- | --- |
| `parents` | `parent_id`, `source_offspring_id`, `sex`, `roles`, `provenance`, `disposition`, `description`; roles are `genetic_sire`, `genetic_dam`, `gestational_carrier`, and/or `rearing_parent`. |
| `matings` | `mating_id`, `sire_parent_id`, `dam_parent_id`, `attempt_number`, `conception_status`, `provenance`, `disposition`, `description`. |
| `pregnancies` | `pregnancy_id`, `source_mating_id`, `genetic_sire_parent_id`, `genetic_dam_parent_id`, `gestational_carrier_parent_id`, `outcome_status`, `provenance`, `disposition`, `description`. |
| `conceptuses` | `conceptus_id`, `source_pregnancy_id`, `source_mating_id`, `genetic_sire_parent_id`, `genetic_dam_parent_id`, `gestational_carrier_parent_id`, `support_kind`, `entry_stage`, `lineage_stage`, `current_outcome`, `provenance`, `disposition`, `description`. |
| `support_episodes` | `support_episode_id`, `conceptus_id`, `support_kind`, `entry_stage`, `exit_stage`, exact `native_duration`, `device_run_id`, `culture_run_id`, `outcome_status`, `provenance`, `disposition`, `description`. |
| `birth_cohorts` | `birth_cohort_id`, `pregnancy_id`, `cohort_kind`, `conceptus_ids`, `litter_cluster_id`, `outcome_status`, `provenance`, `disposition`, `description`. |
| `offspring` | `offspring_id`, `conceptus_id`, `birth_cohort_id`, `birth_cluster_id`, `rearing_cluster_id`, `outcome_status`, `provenance`, `disposition`, `description`. |
| `stage_transitions` | `transition_id`, `from_stage`, `to_stage`, `allocated_subject_ids`, nullable `advanced_subject_ids`, `lost_subject_ids`, `validly_excluded_subject_ids`, and `unknown_subject_ids`, plus `provenance` and `description`. |

`generations` is an explicit schema exception to that common scope/cluster
preamble. It accepts exactly `generation_id`, nonnegative `generation_index`,
`parent_generation_id`, `support_context_id`, and `description`; it does not add
`arm_id`, `stratum_id`, `assignment_cluster_id`, or `founding_lineage_id`.
Generation records form a contiguous F0–Fn chain.

`lineage_links` is also an explicit schema exception. It accepts exactly
`link_id`, `link_kind`, `from_id`, `to_id`, `provenance`, and `description`;
it does not carry the common scope or assignment/founding cluster fields.

`strata` preserve `stratum_id`, `species_id`, `sex`, `strain_id`, `age_cohort`,
`disease_model_class`, and `description`. Arms preserve `arm_id`, `role`,
`control_kind`, `formulation_id`, `route_id`, `target_id`, and `description`.
Formulations preserve `formulation_id`, `formulation_kind`,
`contains_editor`, `contains_vector`, `contains_payload`, `provenance`, and
`description`; active and control component semantics are checked, not inferred
from names. Assignment clusters preserve `cluster_id`, exact scope,
`cluster_kind`, `provenance`, and `description`.

### Requirements, assays, QC, observations, and evidence declarations

Each requirement has exactly `requirement_id`, `domain`, `role`, `subject_kind`,
the four scope IDs, `stage`, `native_unit`, `collection_mode`, `schedule`,
`prespecified`, and `description`. Collection modes are `clinical`,
`in_utero_research`, `ex_utero_research`, `longitudinal`, and `terminal`.
Schedules contain unique, sorted, exact native times.

Each assay has exactly `assay_id`, `domain`, `kind`, `quantitative`,
`species_id`, `reagent_id`, `reagent_species_id`, `matrix_appropriate`,
`stage_appropriate`, `provenance`, `direct_empirical`, `direct_measurement`,
and `description`. QC records bind a unique `(assay_id, component)` pair with
`qc_id`, `status`, `provenance`, both direct flags, and `description`.

Each observation has exactly `observation_id`, `domain`, `requirement_id`,
`assay_id`, `subject_id`, `subject_kind`, the four scope IDs, `scheduled_time`,
`actual_time`, `status`, `status_reason`, `detection_status`, `provenance`, both
direct flags, `native_value`, `native_unit`, `lod`, `loq`, `source_context`,
`technical_artifact_kind`, `technical_artifact_count`, and `description`.
Domain, typed subject, scope, requirement, assay, collection context, native
unit, and scheduled time must all agree exactly.

Each of the eight `evidence_ledger` entries has exactly `status`, `provenance`,
`treated_arm_ids`, `comparator_arm_ids`, `required_requirement_ids`,
`requirements_prespecified`, `declared_common_completer_cluster_ids`, and
`limitations`. Every declared requirement and every treated/negative-control
arm must remain selected; declarations cannot erase inconvenient records.

## Output schema and native mirrors

The output schema is exactly
`baseevidence-reproductive-developmental-empirical/1`, with the exact analysis
kind above. Its top-level inventory contains:

- identity and declared scope mirrors: `schema_id`, `analysis_kind`,
  `research_only: true`, `dataset_id`, `scope_id`,
  `scope_provenance: declared_unverified`, `scope_authenticated: false`,
  `species_id`, `model_class`, `intervention`, `administration_route`, `target`,
  `time_unit`, `support_context`, `research_scope`, `dataset_provenance`,
  `scope`, and `biological_validation_status: not_established_by_this_tool`;
- every normalized registry and evidence declaration listed in the input
  contract, plus `observation_assessments`, `qc_assessments`,
  `stage_transition_accounting`, `domain_summaries`, and `evidence_gates`;
- `research_completeness`, including applicable and blocking domains, genuine
  treated-evidence presence, blocking reasons, and `maximum_positive_claim`;
- `biological_and_clinical_claim_gates`, permanently false `readiness`, explicit
  `inference_boundaries`, `input_summary`, and machine-readable `nonclaims`;
- exact `resource_usage`, caller `limitations`, and fixed
  `method_limitations`.

Emitted-report validation (`verify_emitted_report_v1`) checks structural
integrity, conservation, schedules, transitions, counts, observations, QC,
gates, claims, readiness, and resource usage without live `_build_report`
re-execution. Forged reports fail closed rather than becoming coverage.

## Eight independent native domains

The accepted domain identifiers and direct-measurement boundaries are exactly:

| Gate | Native domain | Required native evidence and non-substitution rule |
| --- | --- | --- |
| D1 | `reproductive_developmental_empirical.parental_fertility_and_reproductive_function` | Per-parent `gamete_function`, `endocrine_function`, `reproductive_organ_function`, and `functional_fertility`. Gonadal exposure, hormones, gamete measures, organ biomarkers, or transcriptomic profiles do not by themselves establish fertility or reproductive function. |
| D2 | `reproductive_developmental_empirical.germline_editing_and_reproductive_lineage` | Per-conceptus `intended_edit`, `bystander_edit`, `off_target_edit`, `mosaicism`, and `germline_transmission`. `genotype_or_pgt_proxy` is retained separately. Genotype, PGT, editing, sequence persistence, or transmission is not development, safe heritability, or multigenerational safety. |
| D3 | `reproductive_developmental_empirical.mating_conception_and_in_utero_pregnancy` | `implantation`, `pregnancy_maintenance`, `placental_function`, and `maternal_fetal_dyad`, plus per-mating `mating_attempt_outcome` for animals. Mating, conception, pregnancy, placental, and maternal–fetal records remain typed and cannot be replaced by ex-utero support. |
| D4 | `reproductive_developmental_empirical.ex_utero_embryo_and_fetal_support` | Support-kind-specific `preimplantation_support_survival`, `postimplantation_support_survival`, and/or `artificial_womb_support_survival`. `device_run_status_proxy` is not a substitute. Support survival is not birth, offspring health, complete ectogenesis, or equivalent gestation. |
| D5 | `reproductive_developmental_empirical.pregnancy_loss_and_developmental_attrition` | Per-transition `stage_resolved_loss`, `complete_ascertainment`, and `loss_timing_and_cause`, with conserved allocated denominators and native stage topology. Unknown loss, timing, cause, or disposition is not observed zero or absence. |
| D6 | `reproductive_developmental_empirical.birth_and_litter_outcomes` | `human_birth_outcome` or `animal_litter_outcome` by model class, plus per-conceptus `live_birth`, `stillbirth`, `congenital_defect`, and `neonatal_disposition`. `genotype_not_birth_proxy` is separate. Support survival and genotype are not birth or litter outcomes. |
| D7 | `reproductive_developmental_empirical.offspring_growth_and_development` | Longitudinal per-offspring `survival`, `growth`, `organ_development`, `neurodevelopment`, `function`, and `reproductive_maturation`. `molecular_profile_proxy`, `weight_only_proxy`, and `genotype_persistence_proxy` cannot substitute for development or function. |
| D8 | `reproductive_developmental_empirical.offspring_fertility_and_multigenerational_reproduction` | Descendants' own `own_mating`, `own_pregnancy`, `own_birth`, and `own_offspring` records across independently founded lineages. `genotype_persistence_proxy` is separate: F1 transmission is not F2 reproduction or multigenerational safety. |

Each applicable domain has its own gate, blockers, gaps, observation and QC
assessments, cohort/common-completer maps, and native summary. Missing evidence
remains `not_assessed`; attempted weak evidence remains `insufficient`;
synthetic records remain `synthetic_only`; derived/model records remain
`inferred_only`. A complete measured declaration is
`measured_complete_for_research_evidence`, not a biological or clinical
conclusion. Measured positive, negative, observed-zero, and bounded findings
remain visible in separate inventories and imply neither automatic harm nor
safety.

## Lifecycle topology, F0 founding exposure, and F1+ origins

Generations form an explicit contiguous F0–Fn chain. Only F0 has a null parent
generation; each later generation points to the immediately preceding
generation. F0 records found their own assignment and founding lineage. Later
records cannot switch arm, stratum, support context, assignment, or founder to
manufacture independence.

Typed links are acyclic and endpoint checked. Native topology includes:

- `genetic_sire` and `genetic_dam`: parent → mating or pregnancy within a
  generation, and parent → conceptus into the next generation;
- `gestational`: parent → pregnancy and pregnancy → conceptus;
- `conception`: mating → pregnancy or conceptus;
- `embryo_transfer`: a non-genetic gestational parent → conceptus;
- `support`: conceptus → support episode;
- `birth_allocation`: pregnancy/conceptus → birth cohort;
- `birth`: conceptus → offspring;
- `rearing`: rearing parent → offspring without erasing genetic lineage; and
- `reproductive_maturation`: offspring → parent with one-to-one
  `source_offspring_id` identity.

A mating and a pregnancy require distinct genetic-sire and genetic-dam parent
records. Parent links must carry the corresponding declared role; orphan,
cyclic, duplicate, extra, reversed, generation-skipping, or ID-relabeled edges
fail. Animal pregnancies and conceptuses require their source mating. In-utero
conceptuses require a pregnancy. Live-born conceptuses require exactly one
offspring and one typed birth edge.

Whenever D8 is applicable **or any applicable treated experimental evidence is
present**, `direct_exposure_generation_ids` must name exactly the sole declared
F0 founding exposure generation. D8 applicability relabeling cannot remove that
anchor. F1+ genetic parents require `source_offspring_id` and a
`reproductive_maturation` origin; one offspring cannot map to multiple parent
records. D8 requires independent F1 and F2 own-reproduction scope, not just F1
transmission or genotype persistence.

## Support stages and research-model boundaries

Native conceptus stages are `progenitor`, `gamete`, `zygote`,
`preimplantation_embryo`, `postimplantation_embryo`, and `fetus`. Support
entry/exit stages are exact:

| Support kind | Allowed entry stages | Allowed exit stages |
| --- | --- | --- |
| `preimplantation_culture` | `progenitor`, `gamete`, `zygote`, `preimplantation_embryo` | `zygote`, `preimplantation_embryo` |
| `postimplantation_embryo_support` | `preimplantation_embryo`, `postimplantation_embryo` | `postimplantation_embryo`, `fetus` |
| `artificial_womb_fetal_support` | `fetus` | `fetus` |

A support episode must match its conceptus support kind, entry stage, exit
stage, and declared support context. Support survival requires positive exact
native duration. One conceptus cannot be multiplied into independent units by
serial/repeated support episodes. Missing relevant device/culture run identity
leaves independence unknown and blocks rather than being silently treated as
nonapplicable.

Embryo culture, post-implantation support, and artificial-womb/fetal support
are **research models**, not protocols or evidence of equivalent gestation.
They never imply complete ectogenesis, human pregnancy readiness, clinical use,
or intervention authorization. In-utero reports cannot make ex-utero support
applicable; ex-utero support cannot satisfy D3 pregnancy or D6 birth without
native pregnancy/birth records.

## Direct provenance, role-specific assays, and QC

Measured provenance and directness are checked independently at the dataset,
domain, assignment cluster, formulation, lineage link, typed subject, assay,
observation, and QC levels. A measured root or assay cannot launder synthetic,
derived, model, proxy, or nonmeasured records. Scope IDs, measured labels,
source locators, lineage, allocation, schedules, dispositions, adjudication, and
QC remain declared and unauthenticated.

Assay kind is exactly `<role>_native_assay`, with quantitation determined by the
native role. Every assay requires passed, direct measured-provenance QC for
`specificity`, `sensitivity`, `positive_controls`, `negative_controls`, and
`provenance_chain`; quantitative assays additionally require `precision`,
`lod`, `matrix`, and `stability`. Domain QC is also mandatory:

| Domain | Additional native QC components |
| --- | --- |
| D1 | `functional_endpoint_validity`, `sex_and_role_coverage` |
| D2 | `lineage_identity`, `stage_identity`, `allele_specificity`, `mosaicism_detection` |
| D3 | `gestational_stage_accuracy`, `maternal_fetal_identity`, `implantation_site_accounting` |
| D4 | `device_run_separation`, `stage_accuracy`, `environmental_calibration`, `culture_or_support_integrity` |
| D5 | `complete_ascertainment`, `timing_accuracy`, `cause_adjudication` |
| D6 | `birth_identity`, `litter_identity`, `neonatal_disposition` |
| D7 | `longitudinal_identity`, `litter_clustering`, `developmental_stage_validity` |
| D8 | `founder_lineage_identity`, `generation_accuracy`, `independent_lineage_separation` |

Species and reagent species, matrix and stage appropriateness, direct assay
flags, exact actual/scheduled time, and outcome consistency are independently
checked. QC-only assays and unselected observations are inventory, not measured
coverage.

## Native values, observed zero, unknowns, bounds, and technical artifacts

Quantitative values are finite, nonnegative exact decimals in the declared
native unit; qualitative findings retain bounded native text. No unit conversion,
normalization, developmental-age conversion, or cross-assay substitution occurs.
Measured records require an explicit detection status:

- `positive` requires a positive quantitative value or nonnull qualitative
  finding; a quantitative positive below its exact LOD or LOQ blocks;
- `negative` requires a native result, not null;
- `observed_zero` requires exact numeric zero and cannot carry LOD/LOQ bounds;
- `below_lod` and `below_loq` require null `native_value` and the corresponding
  positive native bound; LOD cannot exceed LOQ; and
- nonmeasured `not_assessed`, `unknown`, `unevaluable`, or `conflicting` records
  require null value/bounds and `not_applicable` detection.

Below-LOD/LOQ results are measured bounds, **not zero, absence, loss freedom, or
survival**. Valid measured negative, observed-zero, and bounded outcomes remain
visible research accounting and can contribute to record completeness without
establishing safety or harm. Missing, null, unknown, conflicting, unevaluable,
synthetic, derived, model, proxy, QC-failing, duplicate, and technical-repeat
records never become negative, zero, survived, or measured independent evidence.

Wells, sections, assays, technical replicates, timepoints, device runs, culture
runs, litter samples, siblings, and cousins are technical/cluster artifacts,
not automatic independent units. Outcome enums and observations are cross-
checked: unknown/not-assessed support or birth records cannot carry positive
outcomes; live birth and stillbirth observations must agree with conceptus
outcomes; surviving offspring cannot simultaneously carry death, loss,
destructive, unknown, or follow-up-ending dispositions.

## Independent clusters, connected components, schedules, and completers

Only native typed subjects and their genuinely independent assignment or
lifecycle components contribute to completeness. For every required scope,
requirement, and exact scheduled time, exactly one eligible observation is
required per expected typed subject. Every declared requirement must be
selected, every required native role must be present, and treated and matched
negative controls cannot be pooled across scopes. Comparator-only records cannot
complete a report without genuine treated subjects and direct measured treated
evidence.

Normally at least **two independent clusters** are required per requirement and
per exact arm/stratum/generation/support scope, and at least two common
completer clusters must survive the intersection of all mandatory requirements
within that scope. Declared common completers must equal derived intersections.
Disjoint subjects cannot be stitched across requirements, times, generations,
support contexts, or survivor subsets. D7 additionally requires at least two
longitudinal times per requirement; final common completers must be surviving
longitudinal subjects, not terminal/destructive cases or survivor-only
cross-sections.

**Two independent clusters is a record-completeness floor, not statistical
power, an incidence denominator, or evidence of safety.** Connected components
prevent pseudoreplication:

- D1, D2, and D5 use exact independent assignment/founding clusters.
- D3 checks independence of gestational-carrier assignment clusters; shared
  recipients do not create independent pregnancies.
- D4 joins conceptuses transitively through shared device and culture runs;
  separate episodes on one run or linked runs remain one component.
- D6 joins birth cohorts and conceptuses through assignment, litter, shared
  gestational recipient, founding lineage, source pregnancy, and birth
  allocation components.
- D7 joins offspring by actual shared rearing and uses birth-plus-rearing
  components for independence; declared rearing IDs cannot split one actual
  component or merge distinct components.
- D8 uses the independently founded lineage, not siblings, cousins, repeated
  matings, or genotype persistence, as the reproductive independence unit.

Litter, recipient, rearing, device, and culture components are not selector
`unit_ids` in the ledger. They remain native clustering evidence rather than
being relabeled as additional biological subjects.

## Stage-transition conservation, destructive sampling, and negative outcomes

D5 uses exact native topology: mating attempt → conception, pregnancy → birth
allocation, conceptus → birth or support exit, and birth → developmental
follow-up. Reversed or aliased topology cannot bypass the subject's semantic
stage. A subject cannot be allocated twice at the same native stage, and every
allocated mating, pregnancy, conceptus, and offspring must remain covered.

For each transition, the required conservation is exactly:

```text
allocated = advanced + lost + validly_excluded + unknown
```

The four category lists must be nonnull, disjoint, within the allocated set, and
exhaust that set. Null categories remain unknown. Empty allocation is **0/0,
undefined**, not 0%; native counts are emitted without inventing a rate.
Observed-zero loss requires an explicitly empty `lost_subject_ids` list under a
fully conserved allocation. Unknown loss, cause, disposition, or missing
ascertainment is never observed zero or absence. Omitted post-allocation
subjects, overlap, cross-founder pooling, and denominator erasure block.

Nonconception, zero litter, resorption, stillbirth, neonatal death, early death,
withdrawal/loss, and follow-up loss remain allocated outcomes, not deleted
denominators. Destructive sampling and valid exclusion retain their own
categories and reasons. Terminal observations require exact prescheduled
terminal identity/time and cannot occur after terminal disposition. Terminal
metadata alone does not create a terminal category or a D7 final completer;
destructive/terminal subjects remain visible but do not become surviving
longitudinal common completers.

## Human clinical records are not animal procedures

Human D1, D3, D6, D7, and D8 requirements must use `clinical` collection mode.
Human pregnancy observations must remain clinical; the schema does not fabricate
animal mating, research biopsy, necropsy, housing, or intervention requirements
to make a human record complete. Human `clinical_mating_records_applicable` and
its structured rationale must appear together. Animal reports cannot use this
human clinical-records exemption, and animal pregnancies/conceptuses require
source mating records.

Human birth cohorts use `human_birth_cohort`; animal birth cohorts use
`animal_litter`. Human clinical records cannot be forced into animal procedures,
but missing native applicability, observations, lineage, schedules, QC, or
completers still blocks: the exemption **cannot fabricate completeness**.
Animal reproductive or developmental evidence never establishes human safety,
human pregnancy readiness, clinical efficacy, or authorization.

## Maximum claim and permanent nonclaims

The maximum native positive claim is exactly
**`eligible_for_scoped_human_review`**, and only when at least one domain is
applicable, every applicable domain is measured complete with no blockers, and
genuine treated direct measured evidence is present. Otherwise it is exactly
`none`. Research-record completeness is not biological validation or clinical
support.

Every readiness flag is permanently false:

`reproductive_safety_established`, `fertility_safety_established`,
`pregnancy_safety_established`, `embryo_safety_established`,
`fetal_safety_established`, `birth_safety_established`,
`litter_safety_established`, `offspring_safety_established`,
`developmental_safety_established`, `heritable_safety_established`,
`multigenerational_safety_established`, `complete_ectogenesis_established`,
`equivalent_gestation_established`, `clinical_efficacy_established`,
`clinical_safety_established`, `clinical_ready`, `human_pregnancy_ready`, and
`intervention_authorized`.

All thirteen machine-readable nonclaims have `claim_supported: false`:

| Code | Boundary retained |
| --- | --- |
| `parent_exposure_not_transmission` | Parent exposure or editing is not germline transmission to a conceptus or offspring. |
| `edited_embryo_not_safe_heritability` | An edited progenitor, gamete, zygote, or embryo is not evidence of safe heritability. |
| `genotype_or_pgt_not_developmental_safety` | Genotype, PGT, sequence, or molecular persistence is not growth, development, function, or developmental safety. |
| `biomarkers_not_function` | Gamete, endocrine, organ, transcriptomic, weight, and other biomarkers do not substitute for fertility, birth, development, or reproductive function. |
| `ex_utero_in_utero_noninterchangeable` | Preimplantation culture, postimplantation support, artificial-womb support, and in-utero gestation are separate native scopes. |
| `support_survival_not_birth_or_development` | Support-episode survival is not birth, complete ectogenesis, offspring health, development, or equivalent gestation. |
| `litter_offspring_pseudoreplication` | Fetuses/offspring from one litter, siblings, cousins, shared sires/dams/recipients, and culture/device runs do not create independent litter, lineage, or assignment-cluster n. |
| `unknown_loss_not_absence` | Unknown timing, cause, disposition, loss, or missing ascertainment remains null/unknown and is never observed zero or absence. |
| `genotype_persistence_not_multigenerational_safety` | F1 transmission or genotype persistence is not F2 reproduction or multigenerational reproductive safety. |
| `animal_not_human_safety` | Animal records do not establish human safety, pregnancy readiness, efficacy, or authorization. |
| `declared_provenance_unverified` | Measured, identity, lineage, allocation, assay, observation, disposition, adjudication, schedule, and QC declarations are inventoried, not authenticated. |
| `scoped_review_only` | Applicable-domain research-record completeness permits at most scoped human review, never biological safety, efficacy, readiness, or authorization. |
| `no_cross_scope_pooling_or_developmental_conversion` | Species, arms, strata, generations, stages, support contexts, litters, and lineages remain separate; no incidence, risk, composite score, or developmental-age conversion is computed. |

## Strict parser, exact Decimal, output, and resource limits

Input is bounded, chunked, regular-file UTF-8 JSON with unique object keys and
finite numbers. Duplicate keys, NaN/Infinity, invalid UTF-8, excessive nesting or
nodes, oversized integers/decimals, unknown fields, duplicate registry IDs,
invalid links, and collection-limit violations fail closed. JSON integers are
parsed in bounded nine-digit chunks independently of interpreter integer-string
limits. Exact `Decimal` parsing and arithmetic govern schedules, actual times,
support durations, native values, and LOD/LOQ comparisons without binary-float
rounding or dependence on the active decimal context. Deep mappings, sequences,
comparisons, encoding, and FIFO/nonblocking loader behavior use bounded iterative
work rather than uncontrolled recursion.

Finite graph-wide limits are:

- **32,000,000 input bytes** and **64,000,000 native serialized output bytes**;
- JSON nesting **128** and **1,000,000 JSON nodes**;
- **4,000 JSON-integer digits**, **4,000 native-decimal digits**, absolute
  native-decimal exponent **4,000**, and absolute native numeric magnitude at
  most **`1e300`**;
- **128 each** arms, formulations, strata, and generations;
- **4,096 assignment clusters** and **4,096 records per typed registry**;
- **65,536 lineage links** and **65,536 transition subjects per category**;
- **4,096 requirements** and **4,096 assays**;
- **65,536 QC records**, **65,536 observations total**, and **4,096 observations
  per typed subject**;
- **128 schedule assessments** per requirement;
- **1,000,000 required combinations**, precharged graph-wide before required
  combination materialization, **1,000,000 candidate scopes**, precharged before
  per-subject schedule probes, and **1,000,000 typed graph-work units**,
  precharged before traversal;
- **20,000 blocking reasons graph-wide**, including unselected/not-applicable
  observation assessment work; and
- **512 retained gaps per domain**, with total gap counts and truncation
  retained.

`resource_usage` records limits, use, per-domain required-combination and
candidate-scope charging, typed graph work, reason use, gap truncation, and
encoding checks. The canonical encoder streams sorted-key JSON to a counting
sink and aborts at the output ceiling rather than recursively materializing
subtree bytes. Encoding finishes before exclusive no-clobber creation, so
validation or encoding failure creates no partial report.

## Nonduplication with other native evidence guides

These modules are complementary, not interchangeable:

- Somatic aging, chromatin, lineage, functional, and post-withdrawal durability
  evidence remains in
  [`CHROMATIN_MULTIOMIC_EMPIRICAL.md`](CHROMATIN_MULTIOMIC_EMPIRICAL.md),
  [`ORGANISMAL_FUNCTION_EMPIRICAL.md`](ORGANISMAL_FUNCTION_EMPIRICAL.md), and
  [`CLONAL_SPATIAL_EMPIRICAL.md`](CLONAL_SPATIAL_EMPIRICAL.md). Those modules do
  not establish reproductive, pregnancy, birth, descendant, or heritable
  outcomes.
- Dose, gonadal exposure, biodistribution, persistence/clearance, and plant
  environmental release remain in
  [`ORGANISMAL_EXPOSURE_EMPIRICAL.md`](ORGANISMAL_EXPOSURE_EMPIRICAL.md).
  Exposure is not fertility, and this human/animal module makes no plant claim.
- Immune competence and immune pathology remain in
  [`ORGANISMAL_FUNCTION_EMPIRICAL.md`](ORGANISMAL_FUNCTION_EMPIRICAL.md) and
  [`IMMUNE_PATHOLOGY_EMPIRICAL.md`](IMMUNE_PATHOLOGY_EMPIRICAL.md); neither
  supplies reproductive or descendant outcomes.
- Visible pigmentation, cosmetic iris/hair claims, ocular/skin function, and
  cosmetic durability remain in
  [`PIGMENTATION_EMPIRICAL.md`](PIGMENTATION_EMPIRICAL.md) and their application
  guides. This module changes no cosmetic or bioprinting claim.
- Artificial-womb and embryo-culture records remain research evidence intake,
  not protocol recommendations or human intervention guidance. See the
  [artificial-womb and IVF application boundary](../applications/artificial-wombs-and-ivf.md).

## Cross-model safety ledger adapter

`compose-safety-evidence-ledger` accepts only the exact native output schema and
analysis kind. It requires exact source raw bytes, byte count, lowercase SHA-256,
and matching report/request scope labels. At ledger ingress, single-pass `SourcePlan`
(`verify_emitted_report_v1`) structurally verifies each
reproductive/developmental source and checks native conservation invariants once
without live `_build_report` re-execution, the public reproductive assessor,
another public assessor, a simulator, or a calibrator. Execution flags retain
`public_assessment_entrypoints_invoked: false`, `simulation_models_rerun: false`,
`calibration_rerun: false`, and the frozen compatibility flag
`empirical_assessments_recomputed_for_native_validation: true` (no live
`_build_report` re-execution occurs).

The separate committed request composes the visibly synthetic failing native
artifact:

```sh
# Print deterministic JSON without creating a file.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_reproductive_developmental.json

# Also create a new append-only output; an existing path is never overwritten.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_reproductive_developmental.json \
  --out artifacts/reproductive-developmental-safety-ledger.json
```

The adapter retains exact native scope, intervention/formulation, route, target,
time unit, support and research scope, every typed registry and lineage link,
requirements, schedules, assays, QC, observations and assessments, stage
transitions, cohort/requirement-time/common-completer maps, domain summaries,
nonclaims, readiness/inference boundaries, input summary, and native
`resource_usage`. Exact source pins and composed output behavior are recorded in
[`CROSS_MODEL_SAFETY_LEDGER.md`](CROSS_MODEL_SAFETY_LEDGER.md).

### Typed selectors: whole-occurrence conjunction before union

Reproductive/developmental requirements accept exactly eleven unique selector
kinds:

- `parent_ids`, `mating_ids`, `pregnancy_ids`, `birth_cohort_ids`,
  `conceptus_ids`, `offspring_ids`, `generation_ids`, and
  `support_episode_ids`;
- `endpoint_ids`, `unit_ids`, and `assay_ids`.

Empty or omitted arrays impose no additional ID restriction. Other selector
families are rejected for these domains, and the eight typed subject/generation
selector families are rejected for unrelated schemas rather than silently
reinterpreted. Assignment, litter, recipient, rearing, device, and culture
clusters are not `unit_ids`; D5 stage-transition IDs are native transition
units.

For any nonempty selector, each qualifying observation occurrence must satisfy
the **conjunction of every nonempty selector kind**, containing at least one
requested ID from each such kind. The composer then **unions qualifying
occurrences** for requested-ID coverage. Several qualifying occurrences can
collectively cover several requested IDs, but every requested ID must appear in
that union. A parent, mating, pregnancy, birth cohort, conceptus, offspring,
generation, support episode, endpoint, unit, or assay from unrelated records
cannot be stitched into an apparently complete tuple; generations and support
contexts cannot be stitched either.

An empty or inadequate union emits **`reproductive_joint_occurrence_gap`**,
status `blocked_missing`/coverage `missing`, and exact missing tuple members in
`joint_occurrence_gap_ids` as `kind:id`. QC-only assays, unobserved identifiers,
unselected requirement/time occurrences, and synthetic, inferred, proxy,
QC-failing, not-assessed, or otherwise unmeasured occurrences remain visible
with native status, eligibility, reasons, and JSON Pointers. QC-only and
unobserved identifiers are backfilled once as ineligible/`not_assessed`, not
misreported as measured coverage or fabricated missing-registry entries.
Unselected measured-looking occurrences emit
`reproductive_requirement_time_not_gate_selected` and remain insufficient.

Only reproductive/developmental source JSON selects the native exact-Decimal/
bounded-integer parser. Only a composition containing such a source selects the
reproductive-aware exact-Decimal output encoder and its conditional native
nonclaims, compatibility codes, limitations, and resource fields. **When no
reproductive/developmental source participates, legacy source parsing,
nonclaim/resource inventories, and composed bytes remain unchanged.**

Research review eligibility requires every requirement measured complete with
no gaps, conflicts, duplicate ambiguity, or scope mismatch and reaches at most
`eligible_for_scoped_human_review`. Biological/clinical claims remain
`blocked_biological_or_clinical_nonclaim` even for complete measured-looking
records. All native and composed biological/clinical/readiness flags remain
false. No parameter transfer, biological-state coupling, metric pooling,
conflict averaging, majority vote, risk estimate, composite score, or readiness
inference is added.

### Composer-specific work limits and existing ceilings

The adapter retains native resource usage and adds composer-specific precharged
limits:

- aggregate reproductive/developmental **candidate scopes: 1,000,000**, summed
  from exact native mirrors before claim coverage;
- reproductive/developmental **selector occurrences: 1,000,000**, charged before
  occurrence filtering; and
- reproductive/developmental **selector/gap work: 8,000,000**, also charged
  before occurrence filtering.

The existing composer ceilings remain separate: request **4,000,000 bytes**;
each source **64,000,000 bytes**; aggregate declared source bytes
**128,000,000**; **16 reports**, **32 claims**, **64 requirements per claim**,
**256 total requirements**; **256 unique IDs per requested-ID array**; JSON
nesting **128**; at most **120 pairwise compatibility records** with the report
cap; and serialized composed output **32,000,000 bytes** including the trailing
newline. Request/source validation and bounded encoding complete before output
creation; composed stdout/file bytes are identical and exclusive
no-clobber/race/dangling-symlink handling preserves existing outputs. Budget
excess fails rather than silently skipping a source or selector scan.

## Example claims and Wave 23 final release verification

In the committed example request, the research-completeness claim remains
`blocked_missing` with every domain `not_assessed`, and the biological/clinical
claim remains `blocked_biological_or_clinical_nonclaim`; both have
`claim_supported: false`. The synthetic failing demo creates no measured record
or positive biological claim.

The recorded implementation signoffs are clean: **56 native tests**, native
independent signoff **104/104 expectations**, **117 cross-model ledger tests**,
and independent ledger review with **no material findings**. The combined
focused total is **173 tests**. Final Ruff checking of `src`, `tests`, and
`scripts` is clean. Full unittest discovery and `scripts/verify_hub.py` each
passed **1,076 tests**; hub verification verified **20 receipts**, **13
modalities**, and **2 vectors**, and reported **web bundle ok**. Deterministic
native/composed replay, no-clobber, legacy-pin preservation, and changed-file
secrets checks are clean. The final independent release audit is **GO**.

The Wave 23 checkpoint configuration is branch
`wave/reproductive-developmental-empirical-2026-12-19` with annotated tag
`checkpoint/wave23-reproductive-developmental-empirical-2026-12-19`. No commit
hash or push/publication assertion is embedded here; the external checkpoint
manifest is the publication and remote-state record. Exact new pins and legacy
preservation are recorded in
[`CROSS_MODEL_SAFETY_LEDGER.md`](CROSS_MODEL_SAFETY_LEDGER.md) and
[`../NEXT.md`](../NEXT.md). Inspect the machine-generated contract (`required_root_keys`,
enums, `NONCLAIMS`, selectors, and limits) via
`basehub schema --contract reproductive_developmental_empirical`. Python API
callers of `assess_reproductive_developmental_empirical_input` may pass exact
`Decimal` or finite numeric inputs, receive normalized `Decimal` values inside
returned dictionaries, and should serialize via
`encode_reproductive_developmental_empirical` rather than `json.dumps`. This
record adds no real measured dataset, provenance-authenticated source,
biological experiment, safety conclusion, or clinical result.
