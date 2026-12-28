# Genomic-instability and oncogenic empirical evidence accounting

## Research-only contract and identity

`basehub assess-genomic-instability-oncogenic-evidence` is an offline,
deterministic, Python-standard-library assessor for declared native
animal-in-vivo, human-observational, and human-interventional somatic
editing/vector/cell-product records. It performs declared-record completeness,
independent-unit, denominator, and state-visibility accounting only. It fits
no mutation-rate, mutation-burden, clonal-selection, neoplasia, incidence,
survival, hazard, risk, efficacy, or safety model and recommends no treatment.

- Input schema: `baseevidence-genomic-instability-oncogenic-empirical-input/1`
- Output schema: `baseevidence-genomic-instability-oncogenic-empirical/1`
- Analysis kind:
  `offline_deterministic_genomic_instability_somatic_mutation_oncogenic_independent_unit_evidence_accounting`
- Scope key: `genomic_instability_oncogenic_empirical`
- Module: `src/baseevidence/genomic_instability_oncogenic_empirical.py`
- Tests: `tests/test_genomic_instability_oncogenic_empirical.py`
- Synthetic failing demo: `examples/genomic_instability_oncogenic_empirical_demo.json`
- Ledger artifact: `examples/cross_model_safety_ledger/genomic_instability_oncogenic_empirical.json`
- Ledger request: `examples/genomic_instability_oncogenic_empirical_ledger_demo.json`

Related surfaces: the [native test suite](../tests/test_genomic_instability_oncogenic_empirical.py),
the [demand-side ledger guide](CROSS_MODEL_SAFETY_LEDGER.md), the
[Wave 28 ledger request](../examples/genomic_instability_oncogenic_empirical_ledger_demo.json),
and the [Wave 28 ledger tests](../tests/test_wave28_genomic_instability_oncogenic_ledger.py).

The maximum positive claim is exactly `eligible_for_scoped_human_review`.
It means research evidence completeness eligible for scoped human review, not
clinical eligibility or any biological conclusion. A blocked report records
`maximum_positive_claim: "none"`; a fully complete report records exactly
`eligible_for_scoped_human_review`. Every biological, clinical, mutation-excess,
off-target-attribution, clonal-selection, neoplasia-causality, neoplasia-risk,
neoplasia-safety, human-relevance, clinical-safety, clinical-efficacy, readiness,
and treatment-authorization flag remains false even when all six research gates
pass. Reports declare `research_only: true` and `scope_authenticated: false`:
all provenance and identities are inventoried, not authenticated.

The assessor never emits a mutation rate, effect estimate, incidence estimate,
risk score, causal attribution, or oncogenic-safety conclusion. It does not
claim biological/clinical efficacy, safety, or readiness, and does not authorize
or recommend treatment. Measured positive mutation, clone, or neoplasia findings
are **complete measured evidence**, not gate failures and not risk or safety
conclusions; measured negative, absent, and observed-zero results never establish
zero risk, absence of instability, or safety.

The committed demo is visibly **SYNTHETIC TEST-ONLY**, a declared animal-in-vivo
shell that is empty, failing, and `not_assessed`; it is not biological data.
Complete animal, observational-human, and interventional-human fixtures exist
only as **invented TEST-ONLY** inputs inside tests. Their `measured` labels are
unverified synthetic declarations, not owner-performed experiments, biological
validation, or clinical results.

## Command, exact bytes, and replay

```sh
basehub assess-genomic-instability-oncogenic-evidence --dataset <JSON> [--out <PATH>] [--quiet | --summary]

# Inspect exact required root keys, enums, nonclaims, ledger selectors, and limits:
basehub schema --contract genomic_instability_oncogenic_empirical
```

The loader accepts a bounded regular-file UTF-8 strict-JSON object only.
Duplicate keys, non-finite numbers, invalid escapes, unpaired surrogates,
unescaped control characters, trailing content, excess nesting/nodes/string
lengths/digits, directories, and unreadable inputs fail closed. Numbers are
never rounded through binary floating point: loading preserves exact integers
and decimals, and comparisons and sums use exact Decimal arithmetic independent
of the process Decimal context. Canonical output is recursively sorted,
strict-finite UTF-8 JSON with exact numeric lexemes and one trailing newline.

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

Python API callers of `assess_genomic_instability_oncogenic_empirical_input`
may pass exact `Decimal` or finite numeric inputs, receive normalized `Decimal`
values inside returned dictionaries, and should serialize via
`encode_genomic_instability_oncogenic_empirical` rather than `json.dumps`.
Callers should also distinguish `evidence_ledger[domain].status` (the caller's
input declaration echoed verbatim) from `evidence_gates[domain].evidence_status`
(the computed gate outcome after verifying provenance, requirements,
observations, QC, and cross-domain rules).

`encode_genomic_instability_oncogenic_empirical` (`validate=True` default;
`validate=False` fast path after `assess_*`) verifies emitted headers,
registry mirrors, conservation, budgets, and domain summaries structurally via
`verify_emitted_report_v1` without re-running `_build_report`. Forged reports
or tampered mirrors therefore fail even when the JSON is syntactically valid.

## Single versioned index exposure and native branches

Every input declares exactly one `index_exposure` with an `exposure_id`,
`exposure_version`, `product_mode`, `editing_modality`, `multiplex` flag,
`target_loci`, nonempty `component_set`, `route`, `dose_description`, and
nonempty `administration_times`. Supported product modes are
`in_vivo_somatic_editing`, `ex_vivo_modified_cell_recipient`,
`vector_gene_therapy`, and `other_somatic_exposure`; modalities are `base_editor`,
`prime_editor`, `nuclease`, `vector_gene_therapy`, `cell_product`, and
`other_somatic_editing`. A non-multiplex exposure requires exactly one target
locus; `multiplex: true` requires at least two distinct target loci. Component
types are `editor`, `vector`, `guide_rna`, `cell_product`, `donor_template`, and
`other_component`. `ex_vivo_modified_cell_recipient` requires a declared
`cell_product` component, `vector_gene_therapy` requires a `vector`, and
`in_vivo_somatic_editing` requires an editor, vector, or guide RNA. Arms carrying
the index exposure must declare exactly the declared component set; control arms
carry none.

All assays require `system_context: "in_vivo"`. The ex-vivo modified-cell
recipient boundary additionally requires every assay to declare
`post_administration_in_vivo: true`, so ex-vivo culture or construct
measurements alone cannot satisfy recipient outcome gates. Ex-vivo, organoid, cell-line, in-silico, model-only, and
other non-native model/design records are inventoried but cannot satisfy native
gates. Animal scope requires `unit_kind: "organism"` and `design_class:
"animal_in_vivo"`; human scope requires `unit_kind: "participant"` with
`design_class` either `human_observational` or `human_interventional`. Human
records cannot declare cages, litters, husbandry runs, sham controls, necropsy,
or animal-only terminal dispositions; human observational records cannot invent
randomization, procedural controls, or research procedures. Randomization is not
universally required.

Human observational scope requires an explicit `observational_design` with
actual new-user/incident declaration, aligned time zero and follow-up,
confounding control, immortal-time handling, and nonblank comparator, index,
calendar-time, confounding, and immortal-time method descriptions. Human
interventional scope requires researcher-assigned arms and no observational
design. Species, model, branch, tissue/organ, and time-origin identities cannot
be transferred across strata; assignments cannot be invented across branches.

## Six ordered noncompensating domains

All six domains are core and required. `research_scope.domain_applicability`
must declare all six applicable; marking any core domain not applicable blocks,
and an all-N/A, empty, or inventory-only input cannot pass. Each domain's
evidence-ledger entry must be measured, prespecified, and declared
`sufficient_for_research_evidence`, and its required requirement IDs, arms, and
strata must exactly match the report scope. Every required role must be present
for every declared arm and stratum. Requirements bind an exact arm, stratum,
cohort, role, assay, and schedule; every analyzed unit in the arm must have
exactly one measured record at every scheduled time (or for every required organ
in D5 organ incidence). Missing, duplicate/best-of-n, non-measured, or
time-mismatched records block.

| Code | Domain suffix | Accounted roles |
| --- | --- | --- |
| D1 | `exposure_persistence_baseline_and_independent_unit_denominator` | administration/index exposure; editor and vector biological activity; vector genome presence; integration presence; edit persistence; downstream clone/lesion persistence; baseline somatic mutation; baseline clonal mosaicism/CHIP; baseline pre-existing lesions |
| D2 | `chromosomal_structural_instability` | large deletion, CNV gain/loss, aneuploidy, ploidy, duplication, inversion, intrachromosomal translocation, interchromosomal translocation, complex rearrangement, vector-integration host deletion/vector rearrangement; plus damage-marker support only |
| D3 | `somatic_sequence_mutation_and_off_target_editing` | intended on-target edit, on-target bystander edit, unintended on-target indel, off-target SNV/indel, spontaneous/de-novo mutation, pre-existing germline/somatic variant, technical artifact, unknown origin; plus baseline germline exclusion, variant nomination scope, direct relevant-cell confirmation |
| D4 | `clonal_selection_and_expansion` | clone identity/edited state, VAF, CCF/purity, driver/selection scope, longitudinal clone expansion, tissue-region clone distribution, edited/unmodified population separation |
| D5 | `pathology_confirmed_neoplasia_and_tissue_incidence` | pathology taxonomy/review, baseline prevalent neoplasia, incident neoplasia incidence, organ-examined incidence, multiplicity/latency, metastasis/cause, terminal disposition ascertainment |
| D6 | `post_cessation_latency_and_late_surveillance_denominator` | administration cessation, editor/vector activity clearance, vector-genome persistence, edit persistence, lesion/clone persistence, late surveillance ascertainment |

D2 requires at least one declared mechanism/vector/multiplex/tissue-triggered
fixed structural class; the core domain cannot be globally erased. D2 and D3
use one deterministic size convention: sequence changes at or below 50 bp
without a resolved breakpoint belong to D3; events larger than 50 bp or
breakpoint-resolved events belong to D2; one `event_id` is never double-counted
across D2 and D3. D2 damage markers
(gamma-H2AX, comet, p53, and similar) are supporting only and never fixed
structural lesions. D3 distinguishes intended edits, on-target bystanders,
unintended indels, off-target SNVs/indels, spontaneous/de-novo events,
pre-existing variants, technical artifacts, and unknown origins; editing
efficiency is a surrogate, not mutation burden, and on-target bystanders are not
off-target attribution.

D2 event identities may recur only longitudinally within the same unit and may
not change structural class/role or be reused across units or arms. D3 likewise
requires same-unit semantics, stable lesion class/role, somatic origin for
incident classes, and germline exclusion; baseline-positive somatic mutation,
mosaicism/CHIP, and lesions are prevalent, never incident. Human D3 requires
human-variant-aware nomination with a versioned database, and assay genome
build, reference accession, and coordinate scope must match the declared
variant-nomination scope. Assays must be qualified, direct, targeted or
genome-wide as declared, with method/scope/callability/depth/LOD/reference
constraints; structural and sequence assays require baseline/post declarations
and cannot use short amplicons for D2.

### Independent units, clusters, and denominator conservation

Independent n is the participant or animal, not a visit, organ, lesion, clone,
cell, section, library, assay, or technical replicate. Repeated records carry
`technical_artifact_kind`/`technical_artifact_count` and are nested, never bonus
n. Assignment components link units; cages, litters, housing, sites, runs,
households, husbandry runs, cohorts, and `other` cluster units, while clinics,
operators, and assay batches are non-clustering aliases. Union-find computes
independent connected components. A unit may be allocated to at most one arm
(multiple-arm allocation blocks); cross-arm sharing of a clustering assignment
component within the same stratum blocks.

Allocation is conserved: enrolled, allocated, dosed, examined, necropsied,
analyzed, excluded, and unknown-analysis IDs must reconcile, with terminal
dispositions and times validated (human terminal dispositions exclude animal
necropsy dispositions). Allocated units cannot disappear; exclusions are
declared; analyzed sets must be complete. Every required arm/stratum allocation
and analysis and every requirement's common-completer set needs at least **two
independent units and two independent connected components**. This is a
completeness floor, never statistical power.

### D1: baseline, exposure, persistence, and denominator

D1 baseline roles require exactly one baseline assessment at time `0`; the
administration/exposure, activity, vector-genome, integration, and edit
persistence roles require one on-exposure assessment at or after the first
administration; downstream clone/lesion persistence requires exactly one
post-cessation assessment strictly after the last administration. Integration
presence requires an integration-junction target; vector genome presence requires
vector-genome or copy-number targets; genomic roles require substantive genomic
assay classes and QC. Persistent vector/editor activity, permanent edits, single
administration, and persistent lesions never make cessation or late surveillance
not applicable. Baseline prevalence is not incident evidence.

### D2/D3/D4: structural, sequence, and clone semantics

D2 requires at least one required fixed structural class, with trigger
consistency against `multiplex` and declared vector components. Genome-wide
methods are required for aneuploidy/ploidy; other structural methods are
validated against the class; D2 assays must bind both baseline and post
measurement. D3 supports targeted capture, whole-genome, long-read, and short
amplicon sequence methods with declared callable scope, callable quantity, depth,
LOD, genome build, reference accession, and coordinate scope; LOD is required
for quantitative and bound-capable endpoints, while non-LOD endpoints must not
carry LOD/LOQ bounds. Measured quantitative `positive` requires a positive
`native_value` (and at least the assay LOD when one is declared); `observed_zero`
requires exact numeric zero plus declared sensitivity and a numeric LOD;
`negative` requires null `native_value` plus nonblank `native_text`; `below_lod`
and `below_loq` require null `native_value` plus their declared LOD/LOQ bound
(and sensitivity for `below_lod`). Non-quantitative measured states use null
`native_value` and nonblank `native_text`.

D4 keeps VAF distinct from CCF. VAF quantification and clone expansion use VAF;
CCF requires purity/composition, allele-specific copy number/ploidy, and
multiplicity (otherwise CCF stays null). Clone identity must be direct, not
inferred, and clone IDs may not be reused across units. Clone expansion requires
the same clone/region/unit to be positive at least twice with comparable
assay/tissue/resolution/LOD and strictly increasing VAF. Edited and unmodified
populations must be separated and, when both are declared, sum exactly to one.

### D5: pathology-confirmed neoplasia and incidence

D5 pathology requires qualified `pathology_review` assays with matrix
`organ_tissue`, `multi_tissue`, or `pathology_record`, exact taxonomy system and
version matching the declared pathology scope (`WHO_ICD-O` for human, `INHAND`
for animal), and a qualified review mode. Masked review requires truthful
`blinded: true`; informed independent multi-level peer review requires
`blinded: false` and a prespecified review protocol. Neither mode is universally
mandatory; masked review is not hard-coded.

Pathology-capable sources are branch-validated: human records use clinical,
registry, biopsy, resection, or autopsy sources; animal records use clinical,
biopsy, scheduled/morbid necropsy, autopsy, or other animal pathology. Scheduled
necropsy requires the terminal time; autopsy/morbid necropsy require a death
disposition and matched terminal timing. Organ/tissue scope is declared, including
optional versioned exclusions with rationale; every required organ must be
covered exactly. An unexamined or missing organ is not a negative organ:
`organ_examined: false` or an absent organ record remains a gap/unknown and
cannot carry positive, negative, observed-zero, or confirmed-negative pathology.
Organ incidence, organism incidence, multi-organ mixed
outcomes, multiplicity, latency, metastasis, and cause-of-death statements are
kept separate and reconciled across global and organ-level records. Benign,
borderline, and malignant lesions are neoplastic; hyperplasia and unclassified
findings are not counted as neoplastic positives, and baseline prevalent disease
is separated from incident disease.

### D6: cessation, persistence, and late surveillance

D6 requires an explicit `cessation_design` regardless of single administration or
permanent editing. It separately declares administration cessation status/time;
editor and vector activity clearance states/times; vector-genome persistence;
edit persistence; lesion/clone persistence; and late surveillance. Persistence
and activity states are validated for chronology and consistency, and
vector-genome, edit, and lesion/clone persistence remain distinct. A closed
administration cessation time must be after the last administration and within
maximum follow-up; cessation is distinct from clearance and from persistent
edits/lesions.

Late surveillance declares a late start, final horizon, and ascertainment times.
The late horizon is strictly after cessation, the late window starts at or after
cessation and before the final time, and at least two post-cessation
ascertainments must include the final horizon or continuous actual
registry/vital-status coverage through the final horizon. Late risk sets exactly
partition each arm's allocated units across seven disjoint buckets
(`at_risk_through_final_unit_ids`, `death_before_late_unit_ids`,
`death_during_late_unit_ids`, `lost_to_followup_unit_ids`,
`withdrawn_unit_ids`, `competing_event_unit_ids`,
`unknown_late_status_unit_ids`) and conserve per-organ coverage; bucket states
must agree with terminal dispositions/times and each late observation's declared
risk status. Late neoplastic events declare type, index linkage, D5 relation,
and timing; recurrence/metastasis/persistence/progression require
`index_linkage_status` of `linked` or `indeterminate`; any `linked` record
requires a nonblank `index_linkage_id`. D5/D6 neoplasia records must agree on
unit/time relation. Late events and terminal dispositions remain separate.

D5 and D6 terminal/post-discontinuation mirrors are occurrence-local context
only. They are never eligible measured coverage and cannot substitute for an
eligible D5/D6 measurement.

### What is deliberately not universal

There is no universal 15-year follow-up, nine-organ list, sham control, necropsy
requirement, masked-review requirement, hazard model, or whole-genome-sequencing
requirement. Follow-up horizon and late window are declared and risk-based;
pathology organ lists and exclusions are declared; sham is one optional animal
control kind (never available to humans); necropsy is an animal terminal
procedure; masked and informed independent peer pathology review are both
accepted; no Kaplan-Meier, cumulative-incidence, competing-risk hazard,
latency-effect, or neoplasia-risk estimate is fitted; targeted, short-amplicon,
capture, long-read, WGS, qPCR, FISH, karyotype, microarray, optical mapping,
pathology review, and other declared method classes are supported where their
scope matches the endpoint.

### Missing, unknown, bounded, synthetic, and model states

Observation statuses remain distinct: `measured`, `missing`, `unknown`,
`not_assessed`, `unevaluable`, and `conflicting`. Measured detection states are
`positive`, `negative`, `observed_zero`, `below_lod`, `below_loq`, `assessed`,
`not_applicable`, and `unknown`. Non-measured statuses require a status reason,
`detection_status: "unknown"`, and null `native_value`/`native_text`. Measured
quantitative `positive` requires a positive numeric value (at least LOD when
declared); `observed_zero` requires exact zero plus declared sensitivity and a
numeric LOD; `negative` requires null `native_value` plus nonblank `native_text`;
`below_lod`/`below_loq` require null `native_value` plus the declared bound (and
sensitivity for `below_lod`). Synthetic, derived, model, proxy, inferred, and
QC-only record kinds are
inventoried but fail native measured gates. Instrument/QC/context mirrors and
non-native model records are visible rather than silently dropped; missing
denominators stay null, never zero.

## Primary-source grounding (motivation only, not validation)

Three delegated Exa research passes reviewed **477 returned search results**
with direct primary-source follow-up. The sources below motivate specific gates;
they do not establish a universal assay/follow-up design, do not validate this
software, and are not biological validation. Search-result counts are discovery
provenance, not evidence authority.

| Primary source | Stable link / DOI | Design implication in this assessor |
| --- | --- | --- |
| FDA, *Human Gene Therapy Products Incorporating Human Genome Editing* (2024) | <https://www.fda.gov/regulatory-information/search-fda-guidance-documents/human-gene-therapy-products-incorporating-human-genome-editing> | Motivates keeping on-target/off-target editing, structural genomic consequences, and long-term follow-up visible; no fixed assay or duration is inferred. |
| FDA, *Safety Assessment of Genome Editing in Human Gene Therapy Products Using Next-Generation Sequencing* (**draft**, April 2026) | <https://www.fda.gov/regulatory-information/search-fda-guidance-documents/safety-assessment-genome-editing-human-gene-therapy-products-using-next-generation-sequencing> | Motivates declared assay scope, callable territory/depth, short versus structural event separation, and reference/genome-build matching; draft status is retained, and WGS is not made mandatory. |
| FDA, *Long Term Follow-up After Administration of Human Gene Therapy Products* (2020) | <https://www.fda.gov/regulatory-information/search-fda-guidance-documents/long-term-follow-after-administration-human-gene-therapy-products> | Motivates separate post-administration late surveillance and persistence records; not a universal 15-year duration. |
| EMA/CAT/22473/2025, *Guideline on quality, non-clinical and clinical requirements for investigational advanced therapy medicinal products in clinical trials* | <https://www.ema.europa.eu/en/scientific-guidelines/guideline-quality-non-clinical-clinical-requirements-investigational-advanced-therapy-medicinal-products-clinical-trials> | Motivates the ex-vivo modified-cell recipient boundary, product characterization distinct from mutation measurement, and separate persistence/insertion/long-term follow-up records; no single assay battery is imposed. |
| ICH S12, *Nonclinical Biodistribution Considerations for Gene Therapy Products* | <https://ich.org/guidelines/s12/> | Motivates vector biodistribution/persistence being tracked separately from editor activity and permanent edits. |
| ICH S2(R1), *Guidance on Genotoxicity Testing and Data Interpretation for Pharmaceuticals Intended for Human Use* | <https://ich.org/guidelines/s2> | Motivates separating gene-mutation from chromosomal-damage endpoints and avoiding a single-assay completeness assumption. |
| OECD Test Guideline 451, *Carcinogenicity Studies* | <https://www.oecd.org/en/publications/test-no-451-carcinogenicity-studies_9789264071186-en.html> (DOI: 10.1787/9789264071186-en) | Motivates long-term animal observation, pathology-based neoplastic endpoints, latency, and denominator accounting; not a literal 24-month/15-year transfer. |
| NTP, *Anatomic Pathology* test specification | <https://ntp.niehs.nih.gov/sites/default/files/ntp/test_info/toxspecs/chapter8_anatomic_pathology_508.pdf> | Motivates standardized organ/tissue pathology nomenclature, examination scope, and review; motivates versioned taxonomy rather than a fixed organ list. |
| ARRIVE 2.0 and explanation/elaboration (2020) | <https://doi.org/10.1371/journal.pbio.3000410> and <https://doi.org/10.1371/journal.pbio.3000411> | Motivates declared sample size, allocation, blinding, exclusions, outcomes, and reporting; no certification is claimed. |
| Komor et al. (2016), programmable base editing without double-strand cleavage | <https://doi.org/10.1038/nature17946> | Motivates modality-specific editing outcomes and bystander classes distinct from nuclease DSB outcomes. |
| Kosicki et al. (2018), DSB repair large deletions/complex rearrangements | <https://doi.org/10.1038/nbt.4192> | Motivates D2 large-deletion/complex-rearrangement classes and the D2/D3 split beyond small indels. |
| Cancellieri et al. (2022), human genetic diversity alters off-target outcomes | <https://doi.org/10.1038/s41588-022-01257-y> | Motivates human-variant-aware, versioned variant nomination and explicit assay reference/coordinate scope; no population inference is made. |
| Tarabichi et al. (2021), subclonal reconstruction guide | <https://doi.org/10.1038/s41592-020-01013-2> | Motivates separating VAF from CCF and requiring purity, allele-specific copy number/ploidy, and multiplicity for CCF. |
| Spencer Chapman et al. (2023), clonal selection after gene therapy for sickle cell disease | <https://doi.org/10.1038/s41591-023-02636-6> | Motivates direct clone identity, longitudinal expansion, and late clone/lesion persistence tracking; expansion alone is not neoplasia. |
| Sills et al. (2019), NTP position statement on informed nonblinded pathology analysis | <https://doi.org/10.1177/0192623319873974> | Motivates accepting informed independent multi-level peer review as an alternative to masked review; informed review is never labeled blinded. |
| Mann et al. (2012), international harmonization of toxicologic pathology nomenclature | <https://doi.org/10.1177/0192623312438738> | Motivates animal INHAND taxonomy versioning alongside human WHO/ICD-O taxonomy. |
| Austin et al. (2016), survival analysis with competing risks | <https://doi.org/10.1161/CIRCULATIONAHA.115.017719> | Motivates explicit late risk-set buckets for deaths, loss, withdrawal, and competing events rather than treating all units as at risk; no hazard model is fitted. |
| Hernán et al. (2016), target-trial specification and immortal-time bias | <https://doi.org/10.1016/j.jclinepi.2016.04.014> | Motivates human observational new-user/incident status, aligned time zero/follow-up, confounding control, and immortal-time handling declarations. |

## Exact input schema, `DOMAIN_ROLES`, `QC_COMPONENTS`, and `NONCLAIMS`

Inspect live contract metadata via `basehub schema --contract genomic_instability_oncogenic_empirical`.

### Root and record schemas

| Object / Array | Exact required keys |
| --- | --- |
| Root input (`33` keys) | `schema_id`, `dataset_id`, `scope_id`, `model_class`, `design_class`, `species_id`, `taxonomic_class`, `model_id`, `branch_id`, `population_id`, `population_description`, `tissue_or_organ_id`, `unit_kind`, `time_origin_id`, `time_unit`, `maximum_followup`, `index_exposure`, `research_scope`, `design_reporting`, `observational_design`, `cessation_design`, `provenance`, `strata`, `arms`, `assignment_components`, `units`, `requirements`, `assays`, `qc_records`, `observations`, `inventory_records`, `evidence_ledger`, `limitations` |
| `arms[]` (`20` keys) | `arm_id`, `stratum_id`, `cohort_id`, `exposure_group`, `control_kind`, `component_keys`, `allocation_basis`, `randomization_declared`, `allocation_blinding_declared`, `rationale`, `enrolled_unit_ids`, `allocated_unit_ids`, `dosed_unit_ids`, `examined_unit_ids`, `necropsied_unit_ids`, `exclusions`, `analyzed_unit_ids`, `unknown_analysis_unit_ids`, `provenance`, `description` |
| `units[]` (`10` keys) | `unit_id`, `stratum_id`, `cohort_id`, `time_origin_id`, `assignment_component_ids`, `terminal_disposition`, `terminal_time`, `necropsied`, `provenance`, `description` |
| `requirements[]` (`11` keys) | `requirement_id`, `domain`, `role`, `arm_id`, `stratum_id`, `cohort_id`, `assay_id`, `native_unit`, `schedule`, `provenance`, `description` (`schedule[]` items: `time`, `phase`) |
| `assays[]` (`38` keys) | `assay_id`, `endpoint_kind`, `measurement_class`, `system_context`, `post_administration_in_vivo`, `matrix`, `assay_scope`, `cellular_resolution`, `genome_wide_coverage`, `callable_scope`, `callable_quantity`, `depth`, `lod`, `loq`, `sensitivity_declared`, `qualified`, `blinded`, `review_mode`, `review_protocol_prespecified`, `taxonomy_system`, `taxonomy_version`, `mechanism`, `method_class`, `measurement_target`, `tissue_or_cell_type`, `baseline_or_post`, `genome_build`, `reference_accession`, `coordinate_scope`, `covered_organ_tissue_ids`, `amplicon_length_bp`, `unit`, `quantitative`, `qc_profile`, `provenance`, `direct_empirical`, `direct_measurement`, `description` |
| `qc_records[]` (`12` keys) | `qc_id`, `requirement_id`, `assay_id`, `arm_id`, `stratum_id`, `cohort_id`, `component`, `status`, `provenance`, `direct_empirical`, `direct_measurement`, `description` |
| `inventory_records[]` (`4` keys) | `inventory_id`, `context`, `description`, `provenance` |
| `observations[]` (`88` keys) | `observation_id`, `domain`, `requirement_id`, `assay_id`, `arm_id`, `stratum_id`, `cohort_id`, `unit_id`, `time_origin_id`, `scheduled_time`, `actual_time`, `phase`, `status`, `status_reason`, `detection_status`, `native_value`, `native_text`, `native_unit`, `lod`, `loq`, `role`, `structural_event_class`, `structural_measurement_basis`, `event_id`, `lesion_class`, `lesion_origin`, `measurement_basis`, `nomination_level`, `confirmation_status`, `confirmed_loci`, `baseline_time_before_exposure`, `baseline_prevalence_status`, `baseline_origin_status`, `sequence_size_bp`, `breakpoint_resolved`, `measurement_kind`, `germline_excluded`, `genome_build`, `reference_accession`, `coordinate_scope`, `vaf`, `ccf`, `purity`, `allele_specific_cn_ploidy`, `mutant_allele_multiplicity`, `clone_id`, `clone_identity_basis`, `clone_edited_state`, `clone_role`, `selection_scope`, `selection_evidence`, `single_cell_wga_dropout`, `single_cell_coverage_uniformity`, `tissue_region_id`, `edited_population_fraction`, `unmodified_population_fraction`, `organ_tissue_id`, `organ_examined`, `ascertainment_source`, `lesion_behaviour`, `lesion_relation`, `pathology_confirmation_status`, `organism_incidence_status`, `disease_temporality`, `lesion_multiplicity`, `latency_time`, `metastasis_present`, `cause_attribution`, `terminal_disposition_observed`, `terminal_disposition_confirmed`, `cessation_status_observed`, `editor_activity_state`, `vector_activity_state`, `persistence_state`, `clone_persistence_state`, `lesion_persistence_state`, `persistence_evidence_basis`, `late_event_type`, `late_unit_risk_status`, `index_linkage_status`, `index_linkage_id`, `bulk_limitation`, `technical_artifact_kind`, `technical_artifact_count`, `provenance`, `direct_empirical`, `direct_measurement`, `description` |

### Exact `DOMAIN_ROLES` and `D4_CLONE_ROLES`

- **D1 (`exposure_persistence_baseline_and_independent_unit_denominator`):** `administration_and_index_exposure`, `baseline_clonal_mosaicism_chip`, `baseline_pre_existing_lesions`, `baseline_somatic_mutation`, `downstream_clone_lesion_persistence`, `edit_persistence`, `editor_biological_activity`, `integration_presence`, `vector_biological_activity`, `vector_genome_presence`.
- **D2 (`chromosomal_structural_instability`):** `aneuploidy`, `cnv_gain_loss`, `complex_rearrangement`, `damage_marker_supporting_only`, `duplication`, `interchromosomal_translocation`, `intrachromosomal_translocation`, `inversion`, `large_deletion`, `ploidy`, `vector_integration_host_deletion_vector_rearrangement`.
- **D3 (`somatic_sequence_mutation_and_off_target_editing`):** `baseline_germline_exclusion`, `direct_relevant_cell_confirmation`, `intended_on_target_edit`, `off_target_snv_indel`, `on_target_bystander_edit`, `pre_existing_germline_or_somatic`, `spontaneous_or_de_novo_mutation`, `technical_artifact`, `unintended_on_target_indel`, `unknown_origin`, `variant_nomination_scope`.
- **D4 (`clonal_selection_and_expansion`):** `cancer_cell_fraction_and_purity`, `clone_identity_and_edited_state`, `driver_and_selection_scope`, `edited_unmodified_population_separation`, `longitudinal_clone_expansion`, `tissue_region_clone_distribution`, `variant_allele_fraction` (`D4_CLONE_ROLES`: `driver`, `not_applicable`, `passenger`, `putative_driver`, `unknown`).
- **D5 (`pathology_confirmed_neoplasia_and_tissue_incidence`):** `baseline_prevalent_neoplasia`, `incident_neoplasia_incidence`, `metastasis_and_cause`, `multiplicity_latency`, `organ_examined_incidence`, `pathology_taxonomy_and_review`, `terminal_disposition_ascertainment`.
- **D6 (`post_cessation_latency_and_late_surveillance_denominator`):** `administration_cessation`, `edit_persistence`, `editor_and_vector_activity_clearance`, `late_surveillance_ascertainment`, `lesion_clone_persistence`, `vector_genome_persistence`.

### Exact `QC_COMPONENTS` (23)

`allele_cn_qc`, `baseline_assay`, `cessation_chronology_qc`,
`comparability_qc`, `denominator_qc`, `depth_qc`,
`direct_cell_confirmation_qc`, `exposure_timeline`, `germline_control`,
`late_surveillance_completeness`, `lineage_identity`, `negative_control`,
`nomination_qc`, `pathology_review_qc`, `persistence_assay`,
`positive_control`, `provenance_chain`, `purity_qc`, `regional_sampling_qc`,
`sensitivity_lod`, `structural_call_qc`, `taxonomy_version_qc`,
`variant_database_version`.

### Exact `NONCLAIMS` (18)

`baseline_prevalent_not_incident`, `bystander_not_off_target`,
`damage_marker_supporting_only`, `declared_provenance_unverified`,
`expansion_not_neoplasia`, `independent_unit_floor_not_power`,
`negative_zero_not_safety`, `no_mutation_rate_or_burden_model`,
`no_pairwise_interaction_claims`, `no_survival_risk_or_latency_model`,
`not_recommendation_or_authority`, `pathology_review_dual_mode`,
`persistent_not_cessation`, `positive_outcomes_are_complete`,
`scoped_review_only`, `size_convention_no_double_count`,
`unknown_null_not_zero`, `vaf_not_ccf`.

## Resource bounds, strict parsing, and adversarial test summary

Input and output are bounded: 32 MB input, 64 MB output, JSON nesting 128, one
million nodes, 4,000 decimal/integer digits, 256-character object keys, and
4,000-character decoded strings. Registry caps include 128 strata, 128 arms,
4,096 assignment components/units/requirements/assays, 65,536 QC and inventory
records, 262,144 observations, 4,096 observations per unit, 128 schedule
assessments/organs/nominated loci, 256 components per exposure set, and one
million units of required-combination, candidate-scope, index, graph,
analyzed-unit, common-completer, schedule, clone, lesion, pathology, terminal,
and organ/tissue work. Gap retention is bounded at 512 retained entries with a
full count; blocking reasons are capped at 20,000. Caps are charged before
materialization where applicable and are validated at exact and minus-one
boundaries.

Wave 28 demo pins (including the H4 provenance-tally remediation fixing
root/regimen `record_kind_counts` and deduplicating
`research_completeness.blocking_reasons`):

- native input `examples/genomic_instability_oncogenic_empirical_demo.json`:
  **11,250 bytes**, SHA-256
  `a3b20feebec186a22406e2e2e391611b75386230243a5bce25859455ccaecac0`;
- native report `examples/cross_model_safety_ledger/genomic_instability_oncogenic_empirical.json`:
  **41,525 bytes**, SHA-256
  `87d846aedf217ed24807e9b5d620a1879cfb2c99c19e68c6e0c9973278ba084d`;
- ledger request `examples/genomic_instability_oncogenic_empirical_ledger_demo.json`:
  **2,722 bytes**, SHA-256
  `7e24c5a88ef7d735c0d0a767f928edd67f137bcbd641442a94f551c7aebb2fc5`;
- composed `/1` ledger stdout: **320,322 bytes**, SHA-256
  `8b00f8f519b59662e275003b6b79a56f1681bba49bf9438fffb22f9e90dc6579`.

Retained research-only nonclaims remain `eligible_for_scoped_human_review`
only, with no wet-lab validation, mutation-rate/effect/risk scoring, causal
attribution, oncogenic/biological/clinical safety/efficacy/readiness, or
human-translation claim.

**Historical Wave 28 checkpoint record:**
`checkpoint/wave28-review-remediation-2026-12-24` on branch
`wave/genomic-instability-oncogenic-empirical-2026-12-23` (version `0.10.0`;
`main` unchanged).

Adversarial coverage includes strict parser/file rejection (duplicate keys,
non-finite numbers, oversized integers/decimals/strings, surrogate pairs/escapes,
trailing content, directories), exact Decimal/context independence and canonical
replay across hash seeds and reordered keys, complete forged-mirror rejection,
resource exact/minus-one caps and pre-materialization charging, CLI
no-clobber/race/dangling-symlink and post-link cleanup behavior, and
scientific/security boundary cases: fabricated human procedures/cages/necropsies,
D1 baseline/control/n-aliasing, D1–D6 persistence/activity agreement, D2/D3
double counting and event identity, method/scope compatibility, genome-wide
method binding, off-target nomination/confirmation scope, VAF/CCF metric binding
and bounds, clone expansion monotonicity/scope, D5 organ/multi-organ/mixed
outcomes, pathology source/terminal/review/taxonomy binding, D5/D6 neoplasia
consistency, D6 cessation/clearance/late coverage/mirror behavior, missing/
unknown/bounded/synthetic state retention, positive/zero/bounded completeness
without safety claims, all-N/A rejection, and inventory-only rejection.
