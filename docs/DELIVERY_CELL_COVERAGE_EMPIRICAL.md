# Delivery-cell coverage empirical evidence accounting

## Research-only contract and identity

`basehub assess-delivery-coverage-evidence --dataset JSON [--out PATH]` is an
offline, deterministic, Python-standard-library assessor for declared native
animal-in-vivo, human-observational, human-interventional, and ex-vivo
modified-cell-product delivery and target-cell coverage records. It performs
declared-record completeness, independent-unit, exact-denominator, and
state-visibility accounting only. It fits no delivery, editing-efficiency,
exposure-response, mosaicism, durability, safety, efficacy, or translation
model and recommends no treatment.

- Input schema: `baseevidence-delivery-coverage-empirical-input/1`
- Output schema: `baseevidence-delivery-coverage-empirical/1`
- Analysis kind:
  `offline_deterministic_delivery_cell_coverage_independent_unit_evidence_accounting`
- Scope key / ledger domain prefix: `delivery_cell_coverage_empirical`
- Module: `src/baseevidence/delivery_cell_coverage_empirical.py`
- Tests: `tests/test_delivery_cell_coverage_empirical.py`
- Synthetic failing demo: `examples/delivery_cell_coverage_empirical_demo.json`
- Native artifact: `examples/cross_model_safety_ledger/delivery_cell_coverage_empirical.json`
- Ledger request: `examples/delivery_cell_coverage_empirical_ledger_demo.json`
- Ledger guide: [`CROSS_MODEL_SAFETY_LEDGER.md`](CROSS_MODEL_SAFETY_LEDGER.md)

Related surfaces: the [native test suite](../tests/test_delivery_cell_coverage_empirical.py),
the [Wave 29 ledger tests](../tests/test_wave29_delivery_cell_coverage_ledger.py),
and the [Wave 29 ledger request](../examples/delivery_cell_coverage_empirical_ledger_demo.json).

The maximum positive claim is exactly `eligible_for_scoped_human_review`.
It means research evidence completeness eligible for scoped human review only,
not clinical eligibility or any biological conclusion. A blocked or incomplete
report records `maximum_positive_claim: "none"`; a fully complete applicable
report records exactly `eligible_for_scoped_human_review`. The assessor never
establishes efficacy, safety, biological validation, clinical readiness,
anti-aging benefit, cosmetic benefit, human translation, or commercialization;
all claim flags remain false even when every domain gate passes. Reports declare
`research_only: true`, `scope_provenance: "declared_unverified"`, and
`scope_authenticated: false`: all provenance and identities are inventoried,
not authenticated.

The committed demo and ledger request are visibly **SYNTHETIC TEST-ONLY**,
empty, failing, nonbiological controls. Complete measured-looking animal,
human, and ex-vivo fixtures exist only as **invented TEST-ONLY** inputs inside
tests; their `measured` labels are unverified synthetic declarations, not
owner-performed experiments, biological validation, or clinical results.

## Command, exact bytes, and replay

```sh
basehub assess-delivery-coverage-evidence \
  --dataset examples/delivery_cell_coverage_empirical_demo.json [--out <PATH>] [--quiet | --summary]

basehub compose-safety-evidence-ledger \
  --request examples/delivery_cell_coverage_empirical_ledger_demo.json [--out <PATH>] [--quiet | --summary]

# Inspect exact required root keys, enums, nonclaims, ledger selectors, and limits:
basehub schema --contract delivery_cell_coverage_empirical
```

The loader accepts a bounded regular-file UTF-8 strict-JSON object only.
Duplicate keys, non-finite numbers, invalid escapes, unpaired surrogates,
unescaped control characters, trailing content, excess nesting/nodes/string
lengths/digits, directories, and unreadable inputs fail closed. Numbers are
never rounded through binary floating point: loading preserves exact integers
and decimals, and comparisons, sums, products, ratios, and cross-domain
conservation checks use exact Decimal/Fraction arithmetic independent of the
process Decimal context. Canonical output is recursively sorted, strict-finite
UTF-8 JSON with exact numeric lexemes and one trailing newline.

Before destination creation, the CLI performs loading, conservative output
preflight, normalization, bounded graph/candidate/required-work accounting,
assessment, structural verification, and bounded canonical encoding. With
`--out`, bytes are published via `atomic_io.write_exclusive_atomic` (staged in
a private `0o700` temporary directory respecting process `umask` with mode
`0o666`, `fsync`ed, atomically hard-linked via `dir_fd` with `O_CREAT | O_EXCL`
fallback on non-hardlink/non-`dir_fd` filesystems, `fsync`ed on parent, and
revalidated across two full content passes with inode-checked unlink only if
post-link `fsync`/revalidation fails). Existing files, dangling symlinks, and
race winners are never overwritten. Failures exit 2 without a traceback or
partial stdout. Passing `--quiet` suppresses stdout when `--out` is provided;
`--summary` prints a compact status JSON summary while `--out` receives the
full canonical report. The emitted report is deterministic across
`PYTHONHASHSEED`, recursive object-key order, and decimal-context independence;
`--out` bytes equal stdout bytes.

Python API callers of `assess_delivery_cell_coverage_empirical_input` may pass
exact `Decimal` or finite numeric inputs for exact-scale fields, receive
normalized `Decimal` values inside returned dictionaries (without active
`decimal.Context` precision rounding), and should serialize via
`encode_delivery_cell_coverage_empirical` (calling `json.dumps(report)` directly
raises `TypeError` on `Decimal`; passing Python `float` such as `0.1` expands
via `Decimal.from_float`). Callers should also distinguish
`evidence_ledger[domain].status` (the caller's input declaration echoed
verbatim, e.g. `"sufficient_for_research_evidence"` or `"not_assessed"`) from
`evidence_gates[domain].evidence_status` (the computed gate status, e.g.
`"measured_complete_for_research_evidence"` or `"insufficient"`, after verifying
provenance, requirements, observations, QC, and cross-domain rules).

`encode_delivery_cell_coverage_empirical` uses `verify_emitted_report_v1`
(`validate=True` default, with `validate=False` fast path after `assess_*`) to
structurally verify headers, registry mirrors, conservation, budgets, and
domain summaries without re-running `_build_report`. The separate ledger adapter
uses single-pass `SourcePlan` ingress to validate each byte-pinned source once
structurally without invoking `_build_report` or public assessors/encoders.
Preflight allocation estimates are exposed via
`estimate_delivery_cell_coverage_preflight(document)` and recorded on `/2`
ledger `sources[*].preflight_allocation_estimate` (keeping frozen `/1` demo
bytes unchanged).

## Native branches and scope boundaries

Every input declares exactly one `index_exposure` with an `exposure_id`,
`exposure_version`, `product_mode`, `editing_modality`, `multiplex` flag,
`target_locus_ids`, nonempty `component_set`, `route`, `dose_description`, and
nonempty `administration_times`. Supported product modes are
`in_vivo_somatic_editing`, `ex_vivo_modified_cell_recipient`,
`vector_gene_therapy`, and `other_somatic_exposure`; modalities are `base_editor`,
`prime_editor`, `nuclease`, `vector_gene_therapy`, `cell_product`, and
`other_somatic_editing`. A non-multiplex exposure requires exactly one target
locus; `multiplex: true` requires at least two distinct target loci. Component
types are `editor`, `vector`, `guide_rna`, `cell_product`, `formulation`,
`donor_template`, `target_construct`, and `other_component`. Component/route
signatures are derived from the declared exposure and must match across
observations; editor/vector/guide/product/formulation signatures cannot be
invented per record.

Native branches are strictly separate:

- Animal scope requires `unit_kind: "organism"` and `design_class:
  "animal_in_vivo"`.
- Human scope requires `unit_kind: "participant"` with `design_class`
  `human_observational` or `human_interventional`. Human observational scope
  requires an explicit `observational_design` whose `design_type` is one of
  `incident_new_user_cohort`, `prevalent_user_cohort`,
  `target_trial_emulation`, `nested_case_control`,
  `self_controlled_case_series`, or `other_declared_native_observational`,
  with aligned time zero/follow-up, confounding control, observed exposure,
  comparator/index/calendar-time definitions, and no invented randomization.
  Human interventional scope requires researcher-assigned arms and no
  observational design.
- Ex-vivo modified-cell-product scope requires
  `design_class: "ex_vivo_modified_cell_product"` and `unit_kind: "construct"`;
  a declared `cell_product` component is required when `product_mode` is
  `ex_vivo_modified_cell_recipient`. D1–D4 require `ex_vivo_product` assay
  context with matrix `cell_product` or `other_ex_vivo` and
  `post_administration_in_vivo: false`; D5–D6 require `in_vivo`
  post-administration recipient context with in-vivo matrix. Both product and
  recipient chains must contain eligible measured evidence, and neither chain
  substitutes for the other.
- Organoid, cell-line, in-silico, model-only, and other non-native model/design
  records are inventoried but cannot satisfy native gates. No plant/crop scope
  is added in this wave, and there is no cross-species, cross-model,
  cross-branch, or cross-scaffold transfer. Species, model, branch, and target
  tissue/cell/compartment/region/construct/body-site identities must match
  across strata and observations; off-scope values are retained as blocking
  mismatches rather than pooled.

Each stratum must declare contemporaneous treated and control arms; every
declared required control kind must be present in each stratum, and control
kinds are restricted by model/design (sham is animal-only, observational humans
allow only unexposed reference or active comparator, and ex-vivo scopes exclude
both sham and unexposed reference). Every arm,
stratum, and observation carries exact cohort, component, route, schedule, and
time-origin bindings. All six core domains must be declared applicable; marking
any core domain not applicable blocks, and an all-N/A, empty, or inventory-only
input cannot pass. Missing, `not_assessed`, `unevaluable`, `conflicting`,
`unknown`, and `not_applicable` records remain blocking or non-measured, never
zero or measured.

Multiplex currently fails closed: `multiplex: true` with multiple target loci
blocks every domain with `multiplex_requires_per_locus_joint_observations` until
per-locus same-cell joint observations and D2–D4 conservation are declared. One
aggregate count or per-locus marginal counts cannot satisfy multiplex coverage
in this wave.

## Six ordered noncompensating domains

All six domains are core and required. `research_scope.domain_applicability`
must declare all six applicable for every declared arm and stratum, and each
domain's evidence-ledger entry must be measured, prespecified, and declared
`sufficient_for_research_evidence` with exactly matching requirement, arm, and
stratum IDs. Every mandatory role must be present for every arm × stratum.
Requirements bind an exact arm, stratum, cohort, role, assay, and schedule;
every analyzed unit must have exactly one measured record at every scheduled
time (or for every declared region in D5). Missing, duplicate/best-of-n,
non-measured, or time-mismatched records block, and unmatched observations are
retained as unselected gaps.

| Code | Domain suffix | Accounted roles |
| --- | --- | --- |
| D1 | `target_population_sampling_frame_and_scope_binding` | species/model/branch scope; target-cell identity/ploidy/cell cycle; editor/vector/guide/product/formulation/route; target tissue/cell/compartment/region/construct/body site; schedule/time origin/nested sampling |
| D2 | `direct_target_cell_reach_primary_time` | direct target-cell reach at primary time; qualified cell-resolved assay and LOD/LOQ; treated/comparator reach denominator |
| D3 | `cell_resolved_intended_edit` | cell-resolved intended edit; diploid both-allele-state separation; bulk-proxy exclusion and validated-equivalent |
| D4 | `intended_only_target_partition` | mutually exclusive target partition; allele-state partition conservation; detection-state visibility; no best-of-N repair |
| D5 | `spatial_regional_uniformity_mosaicism` | per-region compartment/niche/construct coverage; declared minimum and quantiles; sectoral-skip/heterogeneity visibility; region-scope binding and no mean rescue |
| D6 | `longitudinal_coverage_redosing_durability` | primary and follow-up coverage; withdrawal/turnover/redose transitions; common completers/attrition/loss; persistence versus cell-coverage durability |

### D1: target population, sampling frame, and scope binding

D1 requires exactly one baseline assessment at exact time `0` for each role.
Scope roles bind species/model/branch, target population, direct target-cell
identity (direct marker/genotype basis, never inferred), declared ploidy and
cell-cycle context, exposure component signatures/route/administration mirror,
root target tissue/cell/compartment/region/construct/body-site fields,
time-origin identity, and explicit nested-sampling declaration. Target-cell
identity must be orthogonal to treatment/edit/reporter identity: it cannot
equal the target population, exposure ID/version, product mode, modality,
route, dose description, exposure text, target locus, or any component
key/ID/type/identity/version/description under case/whitespace normalization.
Design-reporting declarations (sample-size rationale, allocation, blinding, and
independent-unit floor rationale) must be complete; observational scope also
requires the observational-design declarations above.

Baseline denominators are intention-to-treat (ITT)-style integer-unit
inventories, not modeled rates: enrolled units must equal allocated units, and
allocated units must exactly partition into analyzed, excluded, and
unknown-analysis sets with disjointness, declared exclusion reasons, and
baseline denominator preservation. Enrollment, allocation, exclusion, unknown,
and analyzed counts are mirrored per arm; exclusions remain in the baseline
denominator and unknown-analysis units remain blocking rather than disappearing.
Follow-up exit time/reason pairs are required for exited dispositions, and
measured observations after a unit's declared exit are blocked except the D6
attrition record documenting that exit. Viability or cell-yield losses have no
standalone pass-through: assay qualification, positive callable fractions, and
direct cell-resolved resolution are required; exclusions remain in the baseline
denominator, unknown-analysis units remain blocking, and attrition remains
visible rather than silently zeroed.

Independent n is the organism, participant, or declared construct/donor, not a
cell, nucleus, field, section, ROI, library, visit, technical run, assay, or
timepoint. Assignment components cluster units by connected components across
cages, litters, housing, sites, runs, batches, manufacturing lots, households,
cohorts, husbandry runs, and declared `other` clustering; clinics, operators,
and assay batches are non-clustering aliases. Union-find counts connected
components per arm, and cross-arm sharing of a clustering component within a
stratum blocks pseudoreplication. Separate donors/lots remain distinct units;
sharing one donor or manufacturing lot collapses units into one component. Each
arm/stratum and each requirement's common-completer set needs at least **two
independent units and two independent connected components**. This is a
completeness floor, never statistical power.

### D2: direct target-cell reach at primary time

D2 requires exactly one primary-time record per scheduled role. The reach roles
bind a positive baseline integer `target_count` denominator, integer
`reached_count`, and detection state. `reached_count` cannot exceed
`target_count`. Measured zero reach must declare `observed_zero` exactly;
positive reach requires `assessed` or `positive`; negative and categorical
qualification states remain distinct. `below_lod`/`below_loq` leave reached
counts null and require the corresponding explicit LOD/LOQ bound, never zero or
inferred counts. The treated comparator-denominator role requires a same-stratum,
same-cohort contemporaneous matched control arm for treated records, and control
records may only pair to themselves or null. D2's reach-denominator role and
primary-reach role must agree on bound/null/positive state and exact counts when
both are known. The qualification role requires measured native text, direct
cell-resolved assay resolution, declared sensitivity, and numeric LOD/LOQ bound
to the assay; any LOD/LOQ mismatch, missing bound, or failed/off-scope QC
blocks. D2 `target_count` and `reached_count` must agree exactly with the same
arm/stratum/unit/time D3 and D4 denominators, and below-LOD/null D2 reach
contradicts positive D3 or D4 reached counts, including comparator-only
records.

### D3: direct cell-resolved intended edit among reached cells

D3 requires exactly one primary-time record per role and a diploid
`ploidy_context`, even for the bulk-proxy exclusion/validated-equivalent role.
It binds the shared positive baseline `target_count`, the shared `reached_count`
denominator, and `intended_edited_count` with monoallelic and biallelic intended
counts. Intended edits cannot exceed reached or target counts;
`monoallelic_intended_count + biallelic_intended_count` must equal
`intended_edited_count`; exact zero requires `observed_zero`; positive requires
`assessed`/`positive`; and below-LOD/LOQ leaves all intended counts null with
the bound declared. Allele-state resolution must be explicitly declared with
both homologs resolved. Direct genotype basis is required: direct per-cell,
single-nucleus, cell-resolved, or cell-resolved validated-equivalent evidence
only. Bulk NGS read fractions, bulk reporter, tissue concentration, nominal
dose, and bulk VAF proxies are rejected as direct intended-edit evidence, while
the proxy-exclusion role still requires explicit native-text scope.
Method, cellular resolution, and genotype basis must bind consistently (for
example `single_nucleus_genotyping` requires single-nucleus resolution and
`single_nucleus_genotype`; `single_cell_genotyping` requires single-cell or
cell-resolved resolution and `direct_per_cell_genotype`; validated-equivalent
assays require the validated-equivalent method/resolution/basis and a nonblank
justification). D3 primary and supporting-role records must agree exactly on
target/reached/intended/monoallelic/biallelic counts and allele-state
declarations.

### D4: intended-only target partition and phased cell states

D4 requires `repair_policy: "all_cells_reported"` (best-of-N is rejected) and
diploid context. Its three count roles record the complete mutually exclusive
target partition: `partition_target_count`, `partition_reached_count`,
`partition_edited_count`, `partition_unedited_count`,
`partition_bystander_count`, `partition_indel_count`, and
`partition_ambiguous_count`, plus monoallelic and biallelic clean-intended
subsets. All counts must be visible; missing bystander, indel, ambiguous, or
joint scope is unknown, not intended-only. The exact conservation checks are:

```text
edited + unedited + bystander + indel + ambiguous = partition_target_count
monoallelic_intended + biallelic_intended = partition_edited_count
edited + bystander + indel <= partition_reached_count
unedited >= partition_target_count - partition_reached_count
```

`partition_edited_count` cannot exceed target or reached counts;
`partition_allele_state_declared` must be true with both homologs resolved.
Detection states must match exact zero (`observed_zero`), positive, or bounded
null counts; below-LOD/LOQ partitions keep every concrete category count null
while retaining reachable target/reached denominators. D4 also cross-binds D3:
the intended-only clean subset cannot exceed D3 all-intended counts (or its
monoallelic/biallelic subsets), both domains must agree on compatible true
allele-state declarations and shared target/reached denominators, and
bound/null D3 counts cannot coexist with positive D4 intended-only counts.
D4 count roles require genotype-resolving methods (single-cell,
single-nucleus, or cell-resolved genotyping), not a cell-count-only assay.
Output rows report intended-only over whole target and among reached fractions
as distinct exact numerator/denominator pairs; neither substitutes for the
other.

### D5: regional and spatial mosaicism

D5 requires at least one declared region/compartment/niche/construct in the
spatial scope and records every declared region per analyzed unit at the
primary time. Each regional row binds a positive `region_target_count`,
`region_coverage_count`, exact `region_coverage_fraction = count / target`,
and detection state; count cannot exceed target, zero requires `observed_zero`,
positive requires `assessed`/`positive`, and below-LOD/LOQ leaves both count and
fraction null with an explicit bound. Fraction validation uses exact rational
equality, independent of Decimal context. Every declared region must appear;
a global or high mean cannot rescue a missing or low region. Region coverage
below the declared `minimum_region_fraction` blocks, as does a declared
observed minimum below it. Quantile values must match the declared levels in
count, nondecreasing order, range, and exact level-0/level-1 endpoints, and the
observed minimum must equal the exact regional minimum when all regions are
resolved. Heterogeneity is explicit (`uniform`, `sectoral_skip`, or
`heterogeneous`) with affected region IDs constrained to the declared scope;
`sectoral_skip` must name exactly the below-minimum plus unresolved regions,
and `uniform` cannot coexist with low, below-LOD, null, or unresolved regions.
Below-LOD/null or unresolved regions cannot claim an exact minimum/quantile
summary, must appear in `affected_region_ids` for nonuniform patterns, and
block uniform claims until resolved. Region IDs and spatial scope provenance
must bind exactly; off-scope regions block.

### D6: longitudinal coverage, redosing, withdrawal, turnover, and durability

D6 requires an explicit measured longitudinal design with primary time equal
to index-exposure primary time, a unique nonnegative timeline, and exact
phase/time schedules. Follow-up times and turnover/redose/substrate-transition
times must be strictly after primary time; withdrawal, when applicable, must be
strictly after primary time and after every administration time. Applicability,
times, and nonblank rationale must agree for follow-up, withdrawal, turnover,
redose, and substrate transition; declared non-applicable phases cannot carry
times, and at least one applicable withdrawal/turnover/redose/substrate-
transition clock is required. Coverage roles use exact schedules derived from
that clock: primary/follow-up coverage covers primary/follow-up/withdrawal
entries, transition coverage covers withdrawal/turnover/redose/substrate-
transition entries, and common-completer/attrition or persistence records use
the full clock. Actual time must match scheduled time, and repeated measured
coverage is required without last-observation-carried-forward (LOCF) or time
pooling.

D6 coverage target denominators are conserved: `coverage_target_count` cannot
change across a unit's timepoints and must equal the same-unit baseline target
denominator from primary-time D2/D3/D4 records in the same arm/stratum/cohort.
Coverage counts cannot exceed targets, zero requires `observed_zero`, positive
requires `assessed`/`positive`, and below-LOD/LOQ leaves counts null with the
bound declared; duplicated coverage/transition roles must agree on exact target
and cell counts. Attrition records must declare an observed follow-up
disposition matching the unit, and withdrawn/lost/died/unknown units require
exit time and reason; a documented exit may explain a post-exit missing record
without LOCF, but such a unit is not a common completer. Common completers are
the exact intersection of measured-valid units across every scheduled
occurrence; at least two independent units and two independent connected
components are required per requirement, a floor rather than power. Editor,
vector, or allele persistence cannot substitute for cell coverage durability:
the persistence role requires `direct_cell_coverage`, resolved direct allele
persistence plus at least one applicable editor/vector persistence state, and a
durability state consistent with measured coverage (positive `durable`,
zero `lost`, partial `partial`); below-LOD/null coverage requires unresolved
`unknown` durability, and measured concrete coverage rejects unresolved
`unknown`.

## Primary-source grounding (motivation only, not validation)

The primary and consensus sources below motivate specific accounting gates.
They do not establish a universal assay, region count, cell count, follow-up
duration, editing threshold, or clinical design; they do not validate this
software or any demo/test dataset, and no biological, efficacy, safety,
clinical, anti-aging, cosmetic, translation, or commercialization claim is
derived from them.

| Source (motivation) | Stable link | Design implication in this assessor |
| --- | --- | --- |
| Carter et al., allele versus cell fraction (PMID 22544022; DOI 10.1038/nbt.2203) | <https://doi.org/10.1038/nbt.2203> | Motivates separating bulk allele/VAF fractions from direct cell fractions and preserving exact cell denominators. |
| Komor et al., programmable base editing (PMID 27096365; DOI 10.1038/nature17946) | <https://doi.org/10.1038/nature17946> | Motivates modality-specific editing outcomes, bystander/indel states, and direct intended-edit accounting rather than nuclease-only assumptions. |
| Gaudelli et al., adenine base editing (PMID 29160308; DOI 10.1038/nature24644) | <https://doi.org/10.1038/nature24644> | Motivates keeping editor identity/version and product outcome classes explicit across modalities. |
| Rees & Liu, base-editing review (PMID 30323312; DOI 10.1038/s41576-018-0059-1) | <https://doi.org/10.1038/s41576-018-0059-1> | Motivates separating intended, bystander, and indel products and not conflating editing efficiency with whole-target coverage. |
| Gilleron et al., delivery (PMID 23792630; DOI 10.1038/nbt.2612) | <https://doi.org/10.1038/nbt.2612> | Motivates direct reached/target cell accounting and tracking formulation/route/component delivery context. |
| Cossarizza et al., flow cytometry and cell identity (PMID 34910301; DOI 10.1002/eji.202170126) | <https://doi.org/10.1002/eji.202170126> | Motivates direct target-cell identity, cell-resolved resolution, callable-fraction/QC declarations, and non-orthogonal identity rejection. |
| Hurlbert, pseudoreplication (DOI 10.2307/1942661) | <https://doi.org/10.2307/1942661> | Motivates independent-unit/component clustering and counting cells, fields, sections, and technical repeats within units rather than as n. |
| ARRIVE 2.0 (PMID 32663219; DOI 10.1371/journal.pbio.3000410) | <https://doi.org/10.1371/journal.pbio.3000410> | Motivates declared sample-size rationale, allocation, blinding, exclusions, and baseline denominators in animal reporting. |
| Fiumara et al., viability/exclusion (PMID 37679541; DOI 10.1038/s41587-023-01915-4) | <https://doi.org/10.1038/s41587-023-01915-4> | Motivates retaining exclusions, viability/callability limitations, and baseline denominators instead of silently dropping units. |
| Armbruster & Pry, LOD (PMID 18852857) | <https://pubmed.ncbi.nlm.nih.gov/18852857/> | Motivates explicit LOD/LOQ bounds and keeping below-LOD results distinct from observed zero. |
| Halpern et al., spatial (PMID 28166538; DOI 10.1038/nature21065) | <https://doi.org/10.1038/nature21065> | Motivates per-region spatial accounting, regional heterogeneity/mosaicism, and no rescue by a global mean. |
| Sender & Milo, turnover (PMID 33432173; DOI 10.1038/s41591-020-01182-9) | <https://doi.org/10.1038/s41591-020-01182-9> | Motivates longitudinal coverage, withdrawal/turnover accounting, and distinguishing persistence from cell-coverage durability. |
| Frangoul et al., ex-vivo therapy (PMID 33283989; DOI 10.1056/NEJMoa2031054) | <https://doi.org/10.1056/NEJMoa2031054> | Motivates separate ex-vivo modified-product and post-administration recipient chains with distinct matrices/contexts. |
| CONSORT 2010 (PMID 20332509; DOI 10.1136/bmj.c332) | <https://doi.org/10.1136/bmj.c332> | Motivates enrolled/allocated/analyzed/excluded/unknown conservation and per-arm×stratum baseline accounting in trials. |
| STROBE (PMID 17941714; DOI 10.1371/journal.pmed.0040296) | <https://doi.org/10.1371/journal.pmed.0040296> | Motivates explicit observational design, comparator/index/time-zero alignment, confounding, and retained exclusions/unknowns. |

## State visibility, denominators, and fail-closed rules

Missing, unknown, bounded, synthetic, derived, model, proxy, QC-only, inferred,
unmeasured, unevaluable, conflicting, and not-applicable states remain separate
and visible. Observation statuses are `measured`, `missing`, `unknown`,
`not_assessed`, `unevaluable`, and `conflicting`; detection states are
`positive`, `negative`, `observed_zero`, `below_lod`, `below_loq`, `assessed`,
`not_applicable`, and `unknown`. Non-measured records require a status reason,
null native measurements, and `detection_status: "unknown"`. Below-LOD and
below-LOQ records retain explicit bounds and null counts, are included in
`unknown_or_nonmeasured_record_ids`, and never become observed zero. Positive
and observed-zero counts are eligible measured evidence only when every
requirement, unit, time, region, assay, QC, and provenance binding is complete.
All domain outputs retain positive, negative, observed-zero, assessed,
below-LOD, below-LOQ, not-applicable, and unknown/non-measured ID inventories.

One record cannot stand in for another: per-arm × stratum × unit × time ×
region × assay boundaries are exact. Missing required records, duplicate
records at one location, unselected extra observations, off-scope cells/arms/
strata/units/times/regions/assays, QC failures, incomplete QC profiles, missing
sensitivity/callability/LOD/LOQ declarations, non-direct/non-measured flags, or
nonqualifying assay methods fail closed. Synthetic/derived/model/proxy/QC-only/
inferred records are inventoried but cannot satisfy measured gates. No
cross-scope, cross-species, cross-arm, cross-region, or cross-time pooling or
substitution occurs; persistence is not coverage durability, and intensity/
concentration/nominal dose/bulk VAF are not direct cell coverage or edit counts.

## Resource bounds, strict parsing, and private validation

Input and output are bounded: 32 MB input, 64 MB output, 256,000,000 preflight
allocation estimate, JSON nesting 128, one million nodes, 4,000 decimal/integer
digits, 256-character keys, and 4,000-character decoded strings. Registry caps
include 128 strata, 128 arms, 4,096 assignment components/units/requirements/
assays, 65,536 QC and inventory records, 262,144 observations, 4,096
observations per unit, 128 schedule assessments, 64 region IDs, 32 quantile
levels, 256 components per exposure set, 256 target loci, and one million units
of required-combination, candidate-scope, index, graph, analyzed-unit,
common-completer, schedule, spatial, and longitudinal work. Gap retention is
bounded at 512 entries with a full count; blocking reasons are capped at 20,000
and 4,000,000 bytes with 1,024-byte message truncation and bounded diagnostic
samples. Caps are charged before materialization and validated at exact and
minus-one boundaries. Duplicate exact schedule times are rejected with bounded
Decimal diagnostics that do not expand huge lexemes.

The ledger adapter adds bounded raw-source accounting (raw JSON nodes, nesting,
string bytes, registry items, and structural work), early status/work charging,
exact symbolic serialized-lower-bound computation with a 512,000-byte margin,
aggregate source caps, and output projection checks before materialization.
Single-pass `SourcePlan` ingress parses and structurally verifies each
byte-pinned source once without invoking `_build_report`, public assessors, or
encoders, and enforces `MAX_DELIVERY_INVENTORY_RECORDS` alongside all resource
ceilings. Whitespace, key-order, pretty-printed, or escaped-key variants are
supported when the semantic JSON matches and the exact raw-byte pin matches;
the raw bytes, not a reserialization, determine bytes/SHA-256 and digest
namespacing. Both `/1` (`baseevidence-cross-model-safety-ledger/1`, 16-report
cap) and `/2` (`baseevidence-cross-model-safety-ledger/2`, 32-report cap with
`selectors` envelope, `context_id` pointers, `request_sha256`, `native_scope`,
and `preflight_allocation_estimate`) contracts are supported.

## Exact input schema, `DOMAIN_ROLES`, `QC_COMPONENTS`, and `NONCLAIMS`

Inspect live contract metadata via `basehub schema --contract delivery_cell_coverage_empirical`.

### Root and record schemas

| Object / Array | Exact required keys |
| --- | --- |
| Root input (`36` keys) | `schema_id`, `dataset_id`, `scope_id`, `model_class`, `design_class`, `species_id`, `model_id`, `branch_id`, `target_tissue_id`, `target_cell_type_id`, `target_compartment_id`, `target_region_id`, `target_construct_id`, `target_body_site_id`, `target_population_id`, `target_population_description`, `unit_kind`, `time_origin_id`, `time_unit`, `index_exposure`, `research_scope`, `design_reporting`, `observational_design`, `longitudinal_design`, `provenance`, `strata`, `arms`, `assignment_components`, `units`, `requirements`, `assays`, `qc_records`, `observations`, `inventory_records`, `evidence_ledger`, `limitations` |
| `arms[]` (`17` keys) | `arm_id`, `stratum_id`, `cohort_id`, `exposure_group`, `control_kind`, `component_keys`, `allocation_basis`, `randomization_declared`, `allocation_blinding_declared`, `rationale`, `enrolled_unit_ids`, `allocated_unit_ids`, `excluded`, `unknown_analysis_unit_ids`, `analyzed_unit_ids`, `provenance`, `description` |
| `units[]` (`10` keys) | `unit_id`, `stratum_id`, `cohort_id`, `time_origin_id`, `assignment_component_ids`, `followup_disposition`, `followup_exit_time`, `followup_exit_reason`, `provenance`, `description` |
| `requirements[]` (`11` keys) | `requirement_id`, `domain`, `role`, `arm_id`, `stratum_id`, `cohort_id`, `assay_id`, `native_unit`, `schedule`, `provenance`, `description` (`schedule[]` items: `time`, `phase`) |
| `assays[]` (`25` keys) | `assay_id`, `endpoint_kind`, `measurement_class`, `system_context`, `post_administration_in_vivo`, `matrix`, `cellular_resolution`, `method_class`, `measurement_target`, `callability_declared`, `callable_fraction`, `batch_id`, `lod`, `loq`, `sensitivity_declared`, `qualified`, `validated_equivalent_declared`, `validated_equivalent_justification`, `unit`, `quantitative`, `qc_profile`, `provenance`, `direct_empirical`, `direct_measurement`, `description` |
| `qc_records[]` (`12` keys) | `qc_id`, `requirement_id`, `assay_id`, `arm_id`, `stratum_id`, `cohort_id`, `component`, `status`, `provenance`, `direct_empirical`, `direct_measurement`, `description` |
| `inventory_records[]` (`4` keys) | `inventory_id`, `context`, `description`, `provenance` |
| `observations[]` (`83` keys) | `observation_id`, `domain`, `requirement_id`, `assay_id`, `arm_id`, `stratum_id`, `cohort_id`, `unit_id`, `time_origin_id`, `scheduled_time`, `actual_time`, `phase`, `status`, `status_reason`, `detection_status`, `native_value`, `native_text`, `native_unit`, `lod`, `loq`, `role`, `species_model_branch_identity`, `target_cell_identity`, `target_cell_identity_basis`, `ploidy_context`, `cell_cycle_context`, `editor_component_signature`, `vector_component_signature`, `guide_component_signature`, `product_component_signature`, `formulation_component_signature`, `route`, `administration_times_mirror`, `target_tissue_id`, `target_cell_type_id`, `target_compartment_id`, `target_region_id`, `target_construct_id`, `target_body_site_id`, `target_population_id`, `nested_sampling_declared`, `target_count`, `reached_count`, `paired_comparator_arm_id`, `intended_edited_count`, `monoallelic_intended_count`, `biallelic_intended_count`, `allele_state_declared`, `intended_genotype_basis`, `repair_policy`, `partition_target_count`, `partition_reached_count`, `partition_edited_count`, `partition_unedited_count`, `partition_bystander_count`, `partition_indel_count`, `partition_ambiguous_count`, `partition_monoallelic_intended_count`, `partition_biallelic_intended_count`, `partition_allele_state_declared`, `region_id`, `scope_region_ids`, `region_target_count`, `region_coverage_count`, `region_coverage_fraction`, `observed_minimum_fraction`, `quantile_values`, `regional_pattern`, `affected_region_ids`, `coverage_target_count`, `coverage_cell_count`, `followup_disposition_observed`, `editor_persistence_state`, `vector_persistence_state`, `allele_persistence_state`, `coverage_durability_state`, `persistence_evidence_basis`, `technical_artifact_kind`, `technical_artifact_count`, `provenance`, `direct_empirical`, `direct_measurement`, `description` |

### Exact `DOMAIN_ROLES`

- **D1 (`target_population_sampling_frame_and_scope_binding`):** `species_model_branch_scope`, `target_cell_identity_ploidy_cell_cycle`, `editor_vector_guide_product_formulation_route`, `target_tissue_cell_compartment_region_body_site`, `schedule_time_origin_and_nested_sampling`.
- **D2 (`direct_target_cell_reach_primary_time`):** `target_cell_reach_primary_time`, `qualified_cell_resolved_assay_and_lod_loq`, `treated_comparator_reach_denominator`.
- **D3 (`cell_resolved_intended_edit`):** `cell_resolved_intended_edit`, `diploid_both_allele_state_separation`, `bulk_proxy_exclusion_and_validated_equivalent`.
- **D4 (`intended_only_target_partition`):** `mutually_exclusive_target_partition`, `allele_state_partition_conservation`, `detection_state_visibility`, `no_best_of_n_repair`.
- **D5 (`spatial_regional_uniformity_mosaicism`):** `per_region_compartment_niche_construct_coverage`, `declared_minimum_and_quantiles`, `sectoral_skip_heterogeneity_visibility`, `region_scope_binding_and_no_mean_rescue`.
- **D6 (`longitudinal_coverage_redosing_durability`):** `primary_and_followup_coverage`, `withdrawal_turnover_redose_transitions`, `common_completers_attrition_loss`, `persistence_not_cell_coverage_durability`.

### Exact `QC_COMPONENTS` (11)

`callability_batch`, `cell_resolution_qc`, `longitudinal_completeness`,
`negative_control`, `partition_conservation_qc`, `persistence_distinction_qc`,
`positive_control`, `provenance_chain`, `scope_identity_qc`, `sensitivity_lod`,
`spatial_sampling_qc`.

### Exact `NONCLAIMS` (13)

`bulk_proxy_not_direct`, `declared_provenance_unverified`,
`independent_unit_floor_not_power`, `mean_not_region_rescue`,
`negative_zero_not_safety`, `no_cross_scope_pooling`, `no_model_or_threshold`,
`no_wetlab_or_translation_claim`, `not_recommendation_or_authority`,
`persistence_not_coverage`, `positive_outcomes_are_complete`,
`scoped_review_only`, `unknown_null_not_zero`.

## Adversarial closure and exact pins

Independent native and ledger adversarial reviews are GO after iterative
remediation. Adversarial closure includes:

- D4 direct genotype enforcement: bulk VAF/NGS, inferred, and not-applicable
  bases are rejected; D4 count roles require genotype-resolving assays, not
  flow/cell-count-only methods.
- D3/D4 allele-state and method-resolution-basis binding: shared target/reached
  denominators, D4 clean subsets bounded by D3 intended and mono/biallelic
  states, compatible true allele-state declarations, method/resolution/basis
  compatibility, and bound/null versus positive contradictions across D2–D4.
- D2 null contradictions including comparator-only reach: primary and
  comparator-denominator states/counts must agree, and comparator-only
  below-LOD/null reach contradictions with positive D3/D4 reach are surfaced on
  all affected observations/domains.
- D5 unresolved regions: below-LOD/null or missing regions cannot claim exact
  minimum/quantile summaries or uniform patterns; affected-region sets must
  expose low and unresolved regions; no global mean rescues a region.
- D6 denominators and clocks: coverage targets stay constant per unit and match
  same-unit primary baseline targets; withdrawal/follow-up/turnover/redose/
  substrate-transition ordering, applicability, rationale, uniqueness, and
  transition presence fail closed; durability states bind to concrete/bounded
  coverage; persistence cannot replace cell coverage.
- Identity orthogonality: target-cell identity must be distinct from exposure,
  component, route, dose, locus, and target-population identities under
  case/whitespace normalization.
- Multiplex fail-closed: `multiplex: true` requires at least two target loci and
  blocks all domains pending per-locus joint same-cell observations.
- Ex-vivo product versus recipient chains: D1–D4 require ex-vivo product
  evidence and D5–D6 require post-administration in-vivo recipient evidence;
  each chain cannot satisfy the other.
- Cached report/pin coherent forgery and resource/raw counter tamper fail
  closed; exact raw pins support whitespace/key-order variants through raw-byte
  parsing and digest binding.

Verified Wave 29 contract details: package version **`0.11.0`**;
focused native suite **45 tests**
(including the 5 inherited publication-regression tests), Wave 29 ledger **21
tests**, and shared ledger **159 tests** all pass; Ruff is clean; independent
native and ledger adversarial reviews are GO after iterative remediation; all
**31 artifact/request pins** and **13 composed pins** pass. All **29
pre-Wave29 artifact/request pins** and **12 pre-Wave29 composed pins** remain
byte-exact.

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| Synthetic empty/failing native input `examples/delivery_cell_coverage_empirical_demo.json` | 10,927 | `a1077a48dbcff6cdfe884e66245b4eadbf537945d37e0949f27b2b89d98bc442` |
| Native artifact `examples/cross_model_safety_ledger/delivery_cell_coverage_empirical.json` | 44,166 | `3b5765c2d119609a03caa3c2ca7e649d5077b9aabf872dc5e898e7f5be1666da` |
| Ledger request `examples/delivery_cell_coverage_empirical_ledger_demo.json` | 2,484 | `cee852c8ac82f093d11841589c9a8de88b375d68f4c7db2c737c80dbbfc08315` |
| Deterministic composed request stdout; no composed output file is committed | 368,454 | `213578128ea12a94bdc1165e3c38fdcbec3de60ef7a68e59aea075e0ba54d4ff` |

The committed native input/artifact and ledger request are SYNTHETIC TEST-ONLY
empty/failing controls; complete measured-looking fixtures are invented
TEST-ONLY tests, not committed biological datasets or results. Maximum claim
remains exactly `eligible_for_scoped_human_review` when complete, otherwise
`none`; no efficacy, safety, biological validation, clinical readiness,
anti-aging, cosmetic benefit, human translation, or commercialization claim is
established.
