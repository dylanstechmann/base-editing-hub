# Pigmentation empirical evidence intake

`assess-pigmentation-evidence` is a **pure-standard-library, deterministic,
offline, CLI-only, research-only** audit of declared direct pigmentation
evidence. It runs no statistical estimator, biological model, simulator,
calibrator, network call, or browser action.

One report is scoped to exactly one `species_id`/`model_class` (`human` or
`animal`), one `target_tissue.tissue_kind` (`skin`, `hair_follicle`, or
`iris_eye`), one `target_site`, and `intended_use: cosmetic_pigmentation`.
Species, tissues, sites, and compartments are never pooled. Input schema:
`baseevidence-pigmentation-evidence-input/1`; output schema:
`baseevidence-pigmentation-evidence/1`.

All declarations (measured-looking provenance, scope IDs, directness flags,
schedules, calibration, comparators, and QC) are inventoried, not
authenticated. The maximum positive status is
`eligible_for_scoped_human_review`; every readiness flag remains `false`, and
no cosmetic efficacy, safety, durability, clinical, or intervention claim is
created. The committed `examples/pigmentation_empirical_demo.json` is wholly
SYNTHETIC: all seven gates are `not_assessed` and the maximum claim is `none`.

```sh
basehub assess-pigmentation-evidence \
  --dataset examples/pigmentation_empirical_demo.json
basehub assess-pigmentation-evidence \
  --dataset examples/pigmentation_empirical_demo.json \
  --out artifacts/pigmentation-empirical.json
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_pigmentation_empirical.json
```

Stdout and `--out` are identical canonical sorted-key, strict-finite JSON with a
trailing newline. Validation finishes before output creation. `--out` is
exclusive/append-only: existing files and symlinks (including dangling symlinks)
are refused; racing writers are preserved and translate to pigmentation-empirical
append-only wording. Errors use CLI exit 2 without a traceback or output file.

Related boundaries: [`ORGANISMAL_FUNCTION_EMPIRICAL.md`](ORGANISMAL_FUNCTION_EMPIRICAL.md),
[`CHROMATIN_MULTIOMIC_EMPIRICAL.md`](CHROMATIN_MULTIOMIC_EMPIRICAL.md),
[`PIGMENTATION_DYNAMICS.md`](PIGMENTATION_DYNAMICS.md),
[`CROSS_MODEL_SAFETY_LEDGER.md`](CROSS_MODEL_SAFETY_LEDGER.md), and
[`../applications/iris-color-change.md`](../applications/iris-color-change.md).

## Structured native input

The root declares dataset/scope/species/model/target tissue/target site/
provenance, `intervention_metadata` (including `cell_delivery`,
`pluripotent_or_reprogramming_derived`, `dna_editing`,
`epigenetic_or_transcriptional_editing`, `sequence_modifying_editor_used`,
`integrating_vector`, `uv_exposure`, `systemic_exposure`, and a structured
`withdrawal` object), bounded registries, observations, a seven-domain
`evidence_ledger`, and limitations.

Registries cover exactly one target `site`, tissue-compatible `compartments`,
`independent_units`, `arms`/comparators, `endpoints`/roles, `assays`/kinds,
`qc_records`/components, and `clones`. Duplicate or unknown IDs, wrong
domain/role/assay linkage, unallocated units, and unknown fields fail closed.
Observations carry provenance, direct flags, phase/time/measurement kind,
site/compartment, native value/unit or color vector/partition/findings,
`specimen_context`, batch, callable/LOD fields, and assay/endpoint linkage.
Proxy endpoint roles are accepted in schemas but never satisfy measured gates.

## Parsing, integer, graph-work, and resource boundaries

Strict UTF-8 JSON is required with unique object keys and finite numbers only;
NaN/Infinity fail. The loader reads bounded chunks and uses an O(depth-memory)
iterative node traversal with **`MAX_JSON_NODES = 1_000_000`** in addition to
`MAX_JSON_NESTING = 128` (root depth 1: depth 128 passes, 129 fails).
`MAX_JSON_INTEGER_DIGITS = 4000` bounds deterministic integer parsing. Integer
tokens are parsed in bounded 9-digit chunks using small integer arithmetic,
independent of `sys.set_int_max_str_digits` (for example, an interpreter limit
of 640 still accepts 1000- and 4000-digit integers, while >4000 digits retains
the stable module error). Integer fields require exact JSON integers (booleans
excluded); counts are nonnegative and bounded by the native `1e300` numeric
bound. Integers above `2^53` that cannot round-trip through float remain exact
integers; small numeric fields retain float normalization. Native baseline-to-
final differences and schedule sums use stdlib `Decimal` helpers so exact-int/
representable-float pairs above `2^53` never round through binary float before
arithmetic (baseline `9007199254740993` and final `9007199254740994.0` report
change `1.0`). Exact integral derived differences and sums remain JSON
integers when float would be lossy, representable results remain floats, and
positive zero/small-number output bytes are preserved. A nonintegral
`observed_change` that cannot be represented exactly becomes `null` (unknown)
rather than a misleading rounded value; direct nonintegral-unrepresentable
`_exact_native_sum` calls raise a clear `ValueError`. This applies to all
emitted `observed_change` fields (D1 color channels and D2/D4/D5 scalar
outcomes) and D7 washout-completion addition, where exact `Decimal` comparisons
preserve exact integral completions as JSON integers and fail closed with
`washout_time_not_exactly_representable` for unrepresentable nonintegral
completions, while finite/native bounds are preserved.
`-0.0` is canonicalized to `0.0`, while recursive JSON-type-exact mirror checks
reject `1` vs `1.0`, `0` vs `0.0`, and signed-zero divergence. Relative-path
load errors retain caller spelling and do not expose resolved host paths.

| Cap | Limit |
| --- | --- |
| `MAX_INPUT_BYTES` / `MAX_OUTPUT_BYTES` | 32,000,000 / 64,000,000 |
| `MAX_JSON_NESTING` / `MAX_JSON_NODES` | 128 / 1,000,000 |
| `MAX_JSON_INTEGER_DIGITS` / `READ_CHUNK_BYTES` | 4,000 / 1,048,576 |
| `MAX_SITES` / `MAX_COMPARTMENTS` | 16 / 64 |
| `MAX_UNITS` / `MAX_ARMS` | 128 / 128 |
| `MAX_ENDPOINTS` / `MAX_ASSAYS` | 128 / 128 |
| `MAX_QC_RECORDS` / `MAX_OBSERVATIONS` | 1,024 / 8,192 |
| `MAX_OBSERVATIONS_PER_UNIT` / `MAX_COLOR_CHANNELS` | 256 / 16 |
| `MAX_CLONES` / `MAX_UV_WAVELENGTHS` | 64 / 64 |
| `MAX_LEDGER_ROWS` / `MAX_LESION_DEFINITIONS` | 1,024 / 128 |
| `MAX_SCHEDULE_ASSESSMENTS` / `MAX_GAPS_RETAINED` | 128 / 512 |
| `MAX_REQUIRED_COMBINATIONS` / `MAX_OBSERVATION_LOOKUPS` | 200,000 / 500,000 |
| `MAX_BLOCKING_REASONS` / `MAX_NATIVE_NUMBER` | 20,000 / `1e300` |

Observations are indexed by ordered per-domain buckets keyed by
`(domain, arm_id, unit_id, measurement_kind, time)`; each bucket is bounded by
`MAX_OBSERVATIONS_PER_UNIT`. `resource_usage` reports indexed observation
counts, match calls, bucket observations inspected, matched observations, and
maximum bucket size. A **graph-wide observation-lookup budget of
`MAX_OBSERVATION_LOOKUPS = 500,000`** is charged inside `_ObservationIndex.match`
before bucket filtering or materialization for every lookup, including D7
preloops and observed-outcome queries. It is reported with `used`, `limit`,
`by_domain` across all seven domains, `charged_before_bucket_materialization:
true`, and an explicit `charge_scope: "all _ObservationIndex.match calls before
bucket access"`; normal reports reconcile
`used == match_calls == sum(by_domain)`. A separate **graph-wide
pre-materialization required-combination budget of 200,000** is shared by all
seven gates, charged before each required-combination match, and reported with
`used`, `by_domain`, `charged_before_required_combination_match: true`, and an
explicit required-only scope; the older ambiguous
`charged_before_match_materialization` flag is no longer emitted. Gaps retain
`gap_count` separately from the 512 stored gap records plus `gaps_truncated`;
blocking reasons are globally bounded.

## Independent units, matched strata, statuses

Only declared independent biological units contribute n. Timepoints, technical
repeats, sections, images, clones, and lesions never increase n.
`parallel_independent` arms must be disjoint; `paired_within_unit` arms use
identical unit sets. Matched strata use exactly `(sex, genetic_background_id,
age_cohort_class, baseline_pigmentation_class, site_id)`; fixed scope fields are
`species_id`, `model_class`, `target_tissue_kind`, and `target_site_id`.
Unknown/mixed metadata blocks.

Every treated arm and stratum requires at least two measured-provenance units
and a matched negative comparator (`control_class: negative_control`,
`matched_to_treated: true`); active, hazard, and young references cannot
substitute, and treated/negative strata must match exactly. Provenance is
`measured|synthetic|derived|model`; direct gates require measured provenance plus
`direct_empirical: true` and `direct_measurement: true`. Synthetic, derived,
model, inferred, unknown, null, or unevaluable records never become zero or
measured evidence. QC statuses are `passed|failed|not_assessed|unevaluable`;
only direct measured passing QC satisfies required components.

Gate statuses are `not_assessed`, `insufficient`, `synthetic_only`,
`inferred_only`, or `measured_complete_for_research_evidence`; a gate is true
only when no blockers exist, all required occurrences are measured-declared,
and the status is complete. Global totals are descriptive only.

## D1 — `pigmentation_evidence.visible_color_phenotype`

D1 requires calibrated multi-channel direct visible color on the tissue-specific
role, with canonical context and compartment:

| Tissue | Required role | Canonical `specimen_context` | Allowed `compartment_kind` |
| --- | --- | --- | --- |
| `skin` | `direct_visible_color_skin` | `in_vivo_target_site` | `epidermal_melanocyte_compartment` or `epidermal_basal_layer` |
| `hair_follicle` | `direct_visible_color_hair_shaft` | `newly_grown_hair` | `hair_shaft` only |
| `iris_eye` | `direct_visible_color_iris` | `in_vivo_target_site` | `anterior_iris_stroma` only |

Missing or ineligible specimen context/compartment blocks
(`missing_visible_color_specimen_context`,
`ineligible_visible_color_specimen_context`,
`missing_visible_color_compartment`, `ineligible_visible_color_compartment`).
Cultured cells, organoids, ex-vivo, retained old hair, hair bulb/matrix, and
posterior iris pigment epithelium cannot satisfy D1. Assays are
`calibrated_multi_channel_visible_color_assay` with 2–16 declared color
channels, method/device/illuminant/observer/calibration metadata, and passing
`visible_color_calibration_qc` component `color_calibration`.

Baseline occurs at time 0 and final at the exact positive follow-up horizon;
horizon must equal declared follow-up and no extra required times are allowed.
Baseline/final must share site, compartment, assay, and native unit. Full
per-channel vectors are retained; only within-endpoint baseline-to-final
per-channel arithmetic is reported, with no scalar collapse, cross-assay
normalization, unit conversion, or threshold/benefit claim. Melanin index,
erythema index, shade grades, uncalibrated photographs, single-scalar
luminance, chromophore maps, hair dye/coating, model output, and other proxy
roles cannot satisfy D1.

## D2 — `pigmentation_evidence.melanocyte_and_melanin_state`

Required direct roles are `direct_melanocyte_density_or_fraction`,
`direct_eumelanin_content`, and `direct_pheomelanin_content`; separate
eumelanin and pheomelanin are both required. `direct_old_new_melanin_fraction`
is required for `iris_eye` or when `old_new_claim_made`;
`direct_lineage_identity_retention` is required for `cell_delivery` or
`pluripotent_or_reprogramming_derived`.

Required compartments: skin `epidermal_melanocyte_compartment`; hair
`hair_bulb_matrix` or `hair_shaft` (retained old hair fails); iris separately
declared `anterior_iris_stroma` and `posterior_iris_pigment_epithelium`, never
pooled. Direct specimen context is `in_vivo_target_site`,
`fresh_tissue_from_target_site`, or `newly_grown_hair`; retained old hair is
prohibited and hair-shaft observations must be `newly_grown_hair`.

Fraction roles require finite `0 <= value <= 1` and native unit `fraction` or
`proportion`. `direct_melanocyte_density_or_fraction` remains nonnegative;
`fraction`/`proportion` units require 0–1, `percent`/`%` require 0–100, and
per-area/per-cell density units remain nonnegative. Eumelanin/pheomelanin
require nonnegative values with mass/area or mass/cell (`/` or `per`) units;
index/color units fail. Assays are `direct_melanocyte_melanin_assay` with
`direct_melanocyte_melanin_assay_qc` components `blank`, `cell_composition`,
`observer_agreement`, `recovery`, `sampling`, and `standard_curve`. Baseline and
final share site, compartment, assay, and native unit; computed changes are
descriptive only. Tyrosinase, expression, melanosome count, color, and total
melanin proxies cannot substitute.

## D3 — `pigmentation_evidence.clonal_spatial_distribution`

Core roles are `direct_melanocyte_compartment_distribution`,
`direct_pigment_compartment_distribution`, and `direct_spatial_coverage`
(inclusive 0–1 fractions). `clonal_applicability` requires an explicit rationale;
when true, `direct_labeled_clone_partition` is required. Compartments are
separately required per target tissue: skin epidermal compartments; hair
`hair_bulb_matrix` plus declared `hair_shaft`/`hair_bulge`; iris anterior stroma
and posterior pigment epithelium. Spatial coverage requires at least two
distinct declared `region_id`s per required role/compartment/arm/unit/time;
one-region coverage and missing region IDs fail. Regions are retained separately
and no region mean/uniformity claim is computed.

Clone partitions must name exactly every declared clone with exact nonnegative
integers (booleans excluded), satisfy
`sum(clone_counts) + resolved_other_cells + unresolved_cells ==
total_sampled_cells` with positive total and positive sample-level `lod_bound`.
Clone provenance is enforced whenever clones are declared or clonal endpoint/
observation evidence is present, even when `clonal_applicability: false`;
unused declared clones still validate. Registry entries require measured
provenance with `direct_empirical: true` and `direct_measurement: true`; D3 and
D7 summaries retain `clone_registry_provenance`, and synthetic/derived/model or
non-direct declarations block (`synthetic_clone_provenance`,
`inferred_clone_provenance`, `non_direct_clone_provenance`). If
`clonal_applicability` is false but clonal endpoint/observation evidence is
present, the closed flag/evidence contradiction blocks with
`clonal_applicability_false_with_clone_evidence`; nonclonal fixtures with no
declared clones or clonal evidence retain their core D3/D7 requirements.
**LOD bounds are bounds only:** `lod_bound_only: true` and
`lod_used_as_prevalence_absence_or_spatial_extent: false`; they are never
prevalence, probability, confidence intervals, absence, or true spatial extent.
QC requires `compartment_completeness` and `sampled_area_or_cells`; clonal
studies add `false_positive_false_negative` and `label_efficiency`. Bulk VAF,
expression clusters, inferred phylogeny, image averages, and proxies fail.

## D4 — `pigmentation_evidence.genomic_chromatin_safety`

Core roles are `direct_dna_damage`, `direct_mutation_burden`,
`direct_copy_number_or_karyotype`, `direct_chromatin_accessibility`, and
`direct_heterochromatin_integrity`. Triggered roles: DNA editing (or epigenetic
editing with a sequence-modifying editor) adds
`direct_on_target_sequence_outcome`, `direct_off_target_sequence_outcome`,
`direct_tp53_or_oncogene_clonal_selection`; `integrating_vector` adds
`direct_integration_site_profile`; `cell_delivery` adds the TP53/oncogene role;
epigenetic/transcriptional editing adds
`direct_locus_specific_chromatin_off_target` and
`direct_repeat_heterochromatin_off_target`; `uv_exposure` (or applicable UV
details) adds `direct_uv_photoproduct_or_mutation` and requires
wavelength-resolved dose/schedule/area/positive duration.

All required D4 direct observations declare `batch_id`. Batch confounding is
evaluated on **required** observations per role/assessment kind/time/compartment/
matched stratum. A required observation cell is defined by
`(endpoint_id, arm_id, unit_id, measurement_kind, time, compartment_id)`:
same-cell/same-batch duplicates are deduplicated, while same-cell records with
conflicting `batch_id` values emit `contradictory_required_batch_records`.
Per-arm required batch coverage counts distinct cells, so symmetric
opposite-batch duplicates across originally treated/comparator rows cannot
produce a balanced raw count. Treated and comparator required batch sets and
counts must be identical; disjoint batches yield `perfect_batch_confounding`;
partial/unequal overlap yields `unbalanced_batch_coverage`. Unrelated extra
observations and duplicates cannot mask imbalance.

Required **compartment coverage** is compared separately for every required
role/time/matched stratum between each treated arm and its stratum-matched
comparator arms. Treated and comparator compartment sets must match; one-sided
or mismatched groups emit `unbalanced_required_compartment_coverage` and cannot
silently pass by skipping the missing side.

Every direct observation of all three off-target roles
(`direct_off_target_sequence_outcome`,
`direct_locus_specific_chromatin_off_target`,
`direct_repeat_heterochromatin_off_target`) requires a declared positive
`callable_fraction <= 1` and positive `lod` plus `lod_unit`.
`off_target_bounds` retains role, arm/unit, phase/time, callable fraction,
LOD/unit, and native value/unit; `off_target_free_claim_supported` and
`genomic_safety_proof_claimed` remain false. Assay kind is
`direct_genomic_chromatin_safety_assay`; QC requires `accessibility_quality`,
`cell_composition`, `heterochromatin_repeat_control`, and `same_batch_control`.
Baseline/final share site, compartment, assay, and unit; editing efficiency,
predictions, gammaH2AX/comet alone, p53 stain alone, bulk RNA, and no-tumor
observations cannot substitute.

## D5 — `pigmentation_evidence.tissue_specific_function`

Exactly one target-tissue subgate is active; the others are explicitly
`not_applicable_target_tissue` and cannot substitute. A role from an unselected
subgate blocks (`wrong_target_subgate_role`).

| Tissue | Selected subgate | Required roles | Named details/components |
| --- | --- | --- | --- |
| `skin` | `...skin_barrier_photoprotection` | `direct_uv_erythema_response`; plus `direct_tewl` when `barrier_methods` includes TEWL and `direct_barrier_recovery_challenge` when it includes recovery | `barrier_methods`, conditions/protocol/device, `blinded_assessment: true`, applicable wavelength-resolved UV challenge with blinded erythema/MED assessment |
| `hair_follicle` | `...hair_follicle_function` | `direct_hair_fiber_growth_rate`, `direct_follicle_cycle_anagen_telogen` | clipped-area/device/magnification/protocol, `blinded_assessment: true` |
| `iris_eye` | `...iris_visual_function` | `direct_quantitative_pupillometry`, `direct_visual_function`, `direct_ocular_structural_safety` | `pupillometry_conditions`, `visual_function_method`, `blinded_or_central_review: true`, and all three named components `slit_lamp_anterior_segment_exam`, `intraocular_pressure`, `dilated_fundus_uveal_exam` |

The iris component set is checked as a canonical required set: arbitrary strings
or replacing one named component fails `d5_ocular_structural_components_incomplete`;
extra declared components are retained but non-substitutive. QC components are
`barrier_function_qc`/`blinded_assessment_qc`/`uv_challenge_qc` (skin),
`blinded_staging_qc`/`clipped_area_qc` (hair), and
`ocular_exam_blinding_qc`/`pupillometry_qc`/`visual_function_qc` (iris). Direct
specimen contexts exclude cultured/organoid/ex-vivo/retained-old-hair; baseline
and final share site/compartment/assay/unit. Visual color, pigment, melanocyte
density, histology, expression, editing, or pathway markers cannot substitute.

## D6 — `pigmentation_evidence.oncogenic_outcomes`

Human (`model_class: human`) requires direct
`direct_standardized_target_organ_surveillance`, modality
`human_clinical_surveillance`, regional lymph-node assessment, systemic
surveillance when `systemic_exposure`, blinded central review, separated
baseline lesion inventory, and human QC components
`disposition_reconciliation_qc`, `examination_coverage_qc`,
`histopathology_review_qc`. Animal requires direct `direct_organ_histopathology`,
modality `animal_necroscopy_pathology`, the complete nine-organ grid (`brain`,
`eye_uvea`, `gut`, `hematopoietic`, `kidney`, `liver`, `lung`, `pancreas`,
`skin`) including the target-specific organ (`eye_uvea` for iris, `skin`
otherwise), blinded review, cause adjudication, target-tissue pathology, and
animal QC components `cause_adjudication_qc`, `histopathology_blinding_qc`,
`necropsy_completeness_qc`. Humans are never forced into animal hazard/necropsy
requirements.

Required lesion definitions cover skin/hair core classes (`invasive_melanoma`,
`melanocytic_atypia_or_dysplasia`, `melanocytic_hyperplasia`,
`melanoma_in_situ`, `non_melanoma_skin_cancer`, `other_malignancy`) or iris core
classes (`melanocytic_hyperplasia_atypia_or_dysplasia`, `other_malignancy`,
`other_ocular_malignancy`, `uveal_or_iris_melanoma`), plus `teratoma` when
`pluripotent_or_reprogramming_derived`. Every declared lesion ID must appear in
every direct surveillance observation. All final findings (including negative
and unknown/absent) require `blinded_central_review: true`; baseline/nonfinal
confirmed findings also require blinding. Present lesions require confirmed
histopathology with blinded review; suspicious/changed lesions called negative
or unknown outcomes fail.

Exact accounting is branch-specific:
- Human rows carry enrolled/randomized/dosed/completer/withdrawn_or_lost/died/
  excluded, disposition, serious adverse event, and target-relevant neoplasia;
  exactly one disposition matches; randomized implies enrolled; dosed implies
  randomized; `enrolled = completers + withdrawn_or_lost + died + excluded`;
  `randomized <= enrolled`, `dosed <= randomized`; at least two measured
  completers per arm/stratum.
- Animal rows carry enrolled/dosed/surviving/early_death/necropsied/excluded,
  terminal disposition, cause adjudication, serious adverse event, and
  target-relevant neoplasia; units are unique across arms; one terminal
  disposition per unit; early deaths are retained, necropsied, and
  cause-adjudicated; non-excluded dosed animals must be necropsied;
  `enrolled = surviving + early_death + excluded`; `dosed <= enrolled`; at
  least two complete non-excluded necropsied measured units per arm/stratum.
- All selected-arm strata (including hazard strata) require a matched
  non-dosed negative comparator arm (arm `dosed: 0`, all units `dosed: false`);
  dosed vehicle, active, or hazard arms and union coverage cannot substitute.
- Animal hazard triggers are `pluripotent_or_reprogramming_derived`,
  `dna_editing`, `integrating_vector`, `cell_delivery`, and `uv_exposure`.
  Each triggered modality and treated stratum requires a matched
  `positive_hazard_reference` arm with an explicit `hazard_kind` matching its
  comparator kind, nonempty applicable modality subset, `reference_status:
  informative_positive`, nonempty expected lesion kinds,
  `expected_lesion_confirmed: true`, and **direct final blinded pathology
  only** confirming an expected lesion present; proxy or indirect evidence
  cannot confirm the expected hazard lesion. A `hazard_kind: hazard_control`
  arm must actually be hazard-dosed: a positive arm dosed count and
  `dosed: true` for every non-excluded hazard unit, consistent with ITT;
  zero-dosed or undosed hazard controls block
  `hazard_control_not_dosed`. A deliberately declared
  `positive_reference` (arm `comparator_kind` and assessment `hazard_kind`
  both `positive_reference`) may remain undosed only under the same matched-
  stratum, informative-status, and direct-pathology requirements.
  Hollow/noninformative/unknown labels, missing hazard pathology, wrong
  modality/kind, or an informative-false flag block. Hazard and non-dosed
  negative arms cannot substitute for each other.
- Equal observed baseline/final surveillance times across arms, positive
  exposure duration, and reconciled follow-up horizons are required.

**Visible research accounting:** confirmed lesion presence—including an expected
informative hazard lesion and treated lesions—is preserved in
`final_lesion_presence_counts`, `unit_disposition_rows`,
`hazard_control_outcomes`, and `hazard_final_findings`. A valid confirmed lesion
does not by itself block D6 and does not imply safety or efficacy; missing,
unknown, conflicting, or unconfirmed lesion data still block.
`exam_negativity_is_not_oncogenic_safety: true`, `oncogenic_safety_proof_claimed:
false`. Mutation calls are not tumors.

## D7 — `pigmentation_evidence.post_withdrawal_durability`

Withdrawal metadata must be applicable with
`withdrawal_start_time == last_administration_time`,
`maintenance_after_withdrawal: false`, positive washout, and washout completion
computed by exact `Decimal` addition and strictly after **both** the maximum
applicable primary D1–D5 final horizon and withdrawal start. Withdrawal,
primary-horizon, washout, schedule, and observation comparisons use exact
`Decimal` values end-to-end rather than float-rounded sums. Exact integral
completions that float cannot represent are preserved as JSON integers (for
example `9007199254740993 + 2.0` is `9007199254740995` and accepts an equal
exact integer scheduled time); a nonintegral completion not exactly
representable by the JSON scheduling value fails closed with
`washout_time_not_exactly_representable`. The prespecified post-withdrawal
schedule has at least two distinct positive times including the final horizon;
final horizon equals follow-up; scheduled times/observations at or before
primary horizon/washout, unscheduled observations, and after-final observations
fail.

D7 independently mirrors primary role requirements rather than trusting D1/D2
`required_endpoint_ids`: it always includes the target D1 visible-color role
and D2 core density/eumelanin/pheomelanin roles, adds D2 old/new for iris or
`old_new_claim_made`, adds lineage for `cell_delivery` or
`pluripotent_or_reprogramming_derived`, and preserves full D3/D4/D5 role
mirroring. Omitting a primary D1/D2 endpoint together with its D7 map makes both
the primary domain and D7 incomplete with the corresponding
`missing_d1_visible_color_durability_role` or
`missing_d2_melanocyte_melanin_durability_role` code; consequently a D7-only
ledger requirement cannot become `satisfied_measured_complete` while native D7
is incomplete.

Every post-withdrawal D2/D3 observation is checked with the same value/unit
bounds as primary D2/D3: density fractions/proportions `0..1`, percent
`0..100`, other density units nonnegative; eumelanin/pheomelanin nonnegative;
old/new and lineage fractions `0..1`; D3 distribution/pigment/spatial fractions
`0..1`. D7 emits corresponding clear `d7_d2_*` / `d7_d3_*` bound codes (for
example `d7_d2_fraction_out_of_range`, `d7_d3_fraction_out_of_range`,
`d7_d2_density_percent_out_of_range`, and
`d7_d2_value_negative_or_missing`).

Every stratum requires a matched negative withdrawal/mock-withdrawal/
vehicle-withdrawal/sham-withdrawal control (`matched_to_treated: true`, kind in
`WITHDRAWAL_CONTROL_KINDS`); withdrawal-control details require
off-active-treatment, same schedule as treated, intervention match, and
rationale. Active comparator and hazard arms cannot substitute, and union
coverage across strata cannot substitute.

D7 required roles mirror all applicable primary D1–D5 roles: D1; D2 including
required old/new and lineage triggers; D3 core distribution/pigment/spatial
plus clone partition when applicable; D4 core plus every triggered role and UV
role; and the selected D5 subgate roles. Nonclonal D3 and D4 horizon/roles remain
required, and the primary horizon is the actual maximum across D1–D5. Each
required primary endpoint must map to its own D7 endpoint with the same role and
site.

**Exact per-endpoint two-time repetition:** every mapped D7 endpoint needs direct
measured `post_withdrawal_measurement` observations at every scheduled time
(at least two distinct times, including final horizon) for every declared
completer, arm, unit, and primary-final compartment. Expected method/unit/
compartment/region/clone/LOD values are selected from the exact mapped
`primary_endpoint_id` only, not pooled across same-role endpoints; conflicting
mapped primary finals fail explicitly. D7 repeats the same site, assay, native
unit, and compartment; D3 spatial observations replicate the primary final
region set; clone partitions use the declared clone set/arithmetic and clone
LOD unit; all D4 off-target roles repeat the mapped primary callable fraction,
LOD, and LOD unit; visible color repeats the calibrated color assignment.
Every relevant primary-domain QC component is rechecked.

**Common completers:** final-horizon measured unit sets must be identical across
all mapped D7 endpoints and equal the declared completers
(`discordant_endpoint_survivor_subsets`); per arm/stratum the intersection of
all endpoint final sets with measured stratum completers must contain at least
two units; at least two measured post-withdrawal completers per arm/stratum are
required. Stitching complementary survivor subsets across endpoints fails.

Attrition accounting reconciles exact arm/unit rows and dispositions;
`enrolled = completers + withdrawn + excluded + terminal_events`; counts are
non-null; nonresponse/rebound/loss counts are bounded. Valid measured
`nonresponse`, `rebound`, and `loss_of_effect` remain visible in
`visible_outcome_summary`, unit rows, and stratum accounting and do **not**
block research completeness; they do not imply efficacy, safety, or durability.
Contradictory `nonresponse + rebound` or `nonresponse + loss_of_effect`,
missing/null flags, and missing or unprespecified outcome definitions block.

## Cross-domain cohort consistency

All seven domains must declare the same `treated_arm_ids`. D1–D5 and D7 core
`comparator_arm_ids` must match exactly; D6 must retain every core
negative/comparator arm and may add only arms declared with
`control_class: positive_hazard_reference`. Violations block with
`cross_domain_treated_arm_mismatch`,
`cross_domain_core_comparator_arm_mismatch`,
`cross_domain_d6_core_comparator_mismatch`, or
`cross_domain_d6_nonhazard_comparator`. The root
`cross_domain_consistency` summary is retained as
`native_cross_domain_consistency` by the safety-ledger adapter.

## Claims, nonclaims, readiness

All seven gates must pass for `research_completeness.evidence_status` to become
`measured_complete_for_research_evidence`; the maximum positive claim is exactly
`eligible_for_scoped_human_review`. Every readiness key remains `false`:
`visible_color_change_established`, `melanocyte_melanin_state_established`,
`clonal_spatial_distribution_established`,
`genomic_chromatin_safety_established`, `tissue_specific_function_established`,
`oncogenic_safety_established`, `post_withdrawal_durability_established`,
`human_cosmetic_efficacy_established`, `clinical_ready`, and
`intervention_authorized`. Biological/clinical claim gates always have
`claim_supported: false`.

Native nonclaims include: `visible_color_not_melanin_content`,
`melanin_content_not_visible_color`, `skin_hair_iris_not_transferable`,
`human_animal_not_transferable`, `genomic_chromatin_not_oncogenic_outcome`,
`post_withdrawal_assessment_not_pool_persistence`,
`pigmentation_evidence_completeness_not_cosmetic_efficacy_or_clinical_readiness`,
`direct_measured_provenance_unverified`, `independent_units_are_only_n`,
`single_scalar_or_proxy_not_visible_color`, and
`no_composite_score_or_cross_scope_pooling`. Valid nonresponse/rebound/loss and
informative hazard lesions are visible research accounting and never establish
safety, efficacy, or durability; contradictory outcomes/missing definitions and
missing/unknown data still block.

## Cross-model safety ledger

The separate byte-pinned `examples/cross_model_safety_ledger/pigmentation_empirical.json`
and `request_pigmentation_empirical.json` compose the seven domains through the
pigmentation-empirical adapter (`baseevidence-pigmentation-evidence/1`) without
changing original request or artifact pins. The adapter checks exact scope
equality, analysis kind, `research_only`, `declared_unverified`/
`scope_authenticated: false`, and `biological_validation_status:
not_established_by_this_tool`, then validates the emitted report once structurally
via `SourcePlan` ingress (no `_build_report`, public assessor, simulator, or calibrator) and retains native
summaries, observations, assessments, ledger, native `resource_usage` exactly
(including the 500,000 observation-lookup budget charged before every bucket
match with `limit`/`used`/`by_domain`/charge scope and the separate 200,000
required-combination scope), cross-domain consistency, clone provenance, D5
subgates, D6 hazard outcomes, D7 visible
outcomes/per-endpoint maps/common completers, exact off-target bounds, and
tissue contexts. Requests accept exact unique `endpoint_ids`, `unit_ids`, and
`assay_ids` plus `region_ids`, `locus_ids`, and `axis_ids`; `outcome_ids`,
`organ_ids`, `feature_ids`, `cell_type_ids`, and `perturbation_ids` are rejected
for pigmentation domains. Native inventory also tracks `compartment_ids` and
`clone_ids`. Coverage eligibility is explicit: proxy, unselected, QC-only, and
other non-selected requested IDs are inventoried with per-occurrence native
status, `coverage_eligible`, `coverage_status`, and ineligibility codes, but
they do not satisfy measured coverage; they are disclosed as eligibility
blocks rather than fabricated missing-ID gaps, while QC-only coverage is
reported as `not_assessed`/`insufficient` rather than measured completion.
Endpoint coverage eligibility is observation-derived: an endpoint occurrence
requires an eligible endpoint role and required endpoint, selected arm, selected
unit, eligible assay/QC, and measured native status; unselected-only or
otherwise ineligible endpoint occurrences remain inventoried with
`native_empirical_status` but are ineligible
(`endpoint_arm_not_gate_selected`, `endpoint_unit_not_gate_selected`,
`endpoint_assay_not_gate_eligible`, `endpoint_observation_not_measured`) and
cannot satisfy measured coverage.
Region eligibility is derived per occurrence from a gate-eligible direct D3
spatial/clone role, required endpoint, selected arm, eligible measured
observation/QC, and gate-required measurement kind: proxy/`other_measurement`,
non-spatial, and unselected/hazard-arm occurrences remain inventoried with
native status but are ineligible (`region_role_not_gate_required`,
`region_endpoint_not_gate_required`, `region_arm_not_gate_selected`,
`region_observation_not_measured`, `region_assay_not_gate_eligible`,
`region_measurement_not_gate_required`) and cannot satisfy measured coverage;
requested unobserved regions backfill as ineligible/`not_assessed`
(`region_not_observed`). Unit eligibility requires at least one gate-eligible
measured domain observation on a required direct role, selected arm, and
eligible assay/QC; excluded D6 or noncompleter D7 units with zero observations
remain inventoried with native status but are ineligible/`not_assessed`
(`unit_no_gate_eligible_measured_observation`) rather than
`satisfied_measured_complete`. See
[`CROSS_MODEL_SAFETY_LEDGER.md`](CROSS_MODEL_SAFETY_LEDGER.md).

## Current verification and pins

Focused verification performed for the finalized artifacts:

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_pigmentation_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v
PYTHONPATH=src python3 -B -m unittest discover -s tests
python3 -B scripts/verify_hub.py
uvx ruff check src/baseevidence/pigmentation_empirical.py \
  src/baseevidence/cli.py src/baseevidence/cross_model_safety_ledger.py \
  tests/test_pigmentation_empirical.py tests/test_cross_model_safety_ledger.py
```

- Native suite: **51 focused tests, OK**; ledger suite: **74 tests, OK**;
  full repository discovery: **881 tests, OK**.
- `python3 -B scripts/verify_hub.py`: **881 tests, OK**, with **20 receipts**,
  **13 modalities**, **2 vectors**, and `web_bundle_status: ok`.
- Focused Ruff and `py_compile` passed; `git diff --check` clean.
- Explicit-file Wave20 secrets scan (**8 code/test/example paths**): **clean**.
  The full-worktree secrets scan retains **24 unrelated pre-existing baseline
  hits** and is not claimed clean globally.
- Deterministic native CLI replay: stdout/file byte-identical, matching the
  committed native report; output no-clobber exits 2 without modifying
  existing bytes.
- Deterministic ledger replay: stdout/file byte-identical; no-clobber exits 2
  without modifying existing bytes.
- All **11 prior ledger artifact pins** and the **3 prior composed hashes**
  below are preserved (historical Wave 20 checkpoint
  `checkpoint/wave20-pigmentation-empirical-endpoint-coverage-remediation-2026-12-18`).

Inspect the machine-generated contract (`required_root_keys`, enums, `NONCLAIMS`,
selectors, and limits) via `basehub schema --contract pigmentation_evidence`.
Python API callers of `assess_pigmentation_empirical_input` may pass exact
`Decimal` or finite numeric inputs, receive normalized `Decimal` values inside
returned dictionaries, and should serialize via `encode_pigmentation_empirical`
rather than `json.dumps`.

Wave 20 pins (repin intentionally only after a real change):

| Artifact | Bytes | SHA-256 |
| --- | --- | --- |
| `examples/cross_model_safety_ledger/pigmentation_empirical.json` | 131,033 | `fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881` |
| `examples/cross_model_safety_ledger/request_pigmentation_empirical.json` | 2,265 | `a7bcbcbaba5d86e4a885a9baa37e9110ed46f9866f28775908d37708e59a6aaf` |
| Composed pigmentation ledger report | 212,608 | `e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07` |

Prior artifact replay hashes remain unchanged: original composed ledger
`ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac`,
chromatin composed ledger
`69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162`, and
organismal composed ledger
`418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c`.

## Research anchors (orientation only)

These stable links are orientation anchors; the tool never fetches them and does
not authenticate citations, declarations, or evidence:

- [Pigmentation evidence register](https://github.com/dylanstechmann/reversible-iris-color-change/blob/main/research/pigment-evidence-register.md)
- [Iris measurement validation proposal](https://github.com/dylanstechmann/reversible-iris-color-change/blob/main/research/iris-measurement-validation-proposal.md)
- [Paired exposure/withdrawal protocol](https://github.com/dylanstechmann/reversible-iris-color-change/blob/main/research/paired-exposure-withdrawal-protocol.md)
- [Regen-workbench epigenetic/chromatin safety denominators](https://github.com/dylanstechmann/regen-workbench/blob/main/studies/epigenetic-chromatin-safety-denominators-2026-12-02/REPORT.md)
- [Skin/hair/eye pigmentation genetics review](https://pubmed.ncbi.nlm.nih.gov/40605698/)
- [Human skin pigmentation genetic architecture](https://pubmed.ncbi.nlm.nih.gov/42565097/)
- [Human iris pigment chemistry/compartment study](https://pubmed.ncbi.nlm.nih.gov/9778410/)
- [HPLC eumelanin/pheomelanin markers](https://pubmed.ncbi.nlm.nih.gov/31233275/)
- [CIE Colorimetry, 4th edition](https://cie.co.at/publications/colorimetry-4th-edition)

These references support measurement/safety orientation only and are not
validation of any declared fixture, intervention, efficacy, or clinical claim.
