# First release — 2026-10-09

The AI assistant created this independent research repository at the user's
request. It contains five scoped source cards, a classical conversion classifier,
a nested cell-count audit, exact-byte provenance, a command-line interface and
GitHub CI for Python 3.11/3.12.

The constructed 1,000-cell example demonstrates the difference between a 60%
conditional intended-edit rate and 25% whole-population intended-only coverage.
Those numbers are synthetic. Eight tests cover strand complements, unsupported
coordinate conventions, denominator distinctions, unknown-versus-zero handling,
count validity, source scopes, duplicate JSON keys and preserved existing outputs.

No biological editing experiment, new editor, patient-specific design, tissue
repair or age reversal is produced. No private patient data are used. The
research desk, organoid solver and this repo retain independent Git histories.

# Outcome inventory follow-up — 2026-10-09

Added a source-linked outcome audit with three scoped observations, explicit
comparison design, endpoint hierarchy, independent units and follow-up. The
ten-domain inventory reports catalog gaps without inferring missing source
assays, clinical rescue or an efficacy score. The original single-patient case
cannot gain independent patients from repeated visits.

All 14 unit tests passed in Docker `dev`. The CLI generated
[the example report](examples/outcome-audit/report.json) from the committed
source cards and outcome records, retaining both input hashes. New module,
CLI and tests passed Ruff. This is software/source-scope validation; no
editing experiment or new clinical follow-up was performed.

## Progeria-model and signal-role follow-up — 2026-10-09

The catalog now has six source cards. Three new observations retain molecular,
vascular and survival scope in the 2021 mouse genetic-disease model. Signal-role
indexing separates benefit, harm and measurement context; unknown roles stay
unclear. Survival is separate from clinical function and durable molecular
correction. None of those animal outcomes is promoted to ordinary-aging repair.

All 17 unit tests passed in Docker `dev`; the changed outcome module and tests
passed Ruff. The [new CLI snapshot](examples/outcome-audit-progeria/report.json)
retains exact hashes of both current inputs. The earlier example report remains
the historical snapshot from the five-card catalog. No new biological experiment,
clinical follow-up or source-review signoff by the owner is implied.

## Full-text cohort and adverse-outcome follow-up — 2026-10-09

The focused progeria review now includes ten catalog observations in total.
Separate longevity rows retain 11/12 and 10/12 treated/control mouse counts;
selected necropsies, vector integration and the negative relative-mutation-
composition assay keep their own denominators and interpretation limits.
The paper's unresolved tumor causation and analysis-specific mouse counts
remain visible. Source survival statistics were recorded, not recalculated.

Optional disjoint `cohort_counts` declarations must sum to a known independent-
unit count. They do not authorize pooling assays, repeated visits or overlapping
groups. All 19 tests passed in Docker `dev`; the changed module and tests passed
Ruff. The [current CLI report](examples/outcome-audit-fulltext/report.json)
retains the updated input hashes. Earlier reports remain historical snapshots.

## Editor precision and function comparison — 2026-10-09

Four primary-source cards now cover engineered CBE off-target reduction,
COL7A1 correction in RDEB patient cells and a skin-equivalent construct,
KCNJ13 correction with retinal function measurements in an engineered disease
model, and the ABE8e-Y149V precision and HTI mouse study. Seven outcome records
keep sequence products, protein restoration, retinal function, embryo SNVs and
mouse disease-model response separate. Exact independent-unit counts remain
unknown where the reviewed source details did not support a clean count.

The review emphasizes that allele/read fractions do not establish edited-cell
coverage, engineered tissue protein deposition is not patient-level healing,
and a short-term disease-model rescue is not ordinary-aging repair. The HTI
mouse experiment disrupted Hpd to bypass the Fah defect; it did not repair the
causal mutation. The selected primary articles and access limits are documented
in [METHODS.md](METHODS.md) and the
[comparison](EDITOR_PRECISION_FUNCTION_COMPARISON.md).

All 19 unit tests passed locally after updating the source-count assertion for
the expanded catalog. The [precision outcome snapshot](examples/outcome-audit-precision/report.json)
retains exact SHA-256 hashes of the outcome and study inputs. This tranche adds
no guide design or clinical protocol.

## Correction-direction classifier and human-use scope — 2026-10-24

Added `correction-class`, a direction-only classification of a declared
pathogenic-to-corrected single-base change against the classical ABE/CBE
conversion classes, with seven unit tests covering both classical
directions, every transversion, identical bases, ambiguous input, CLI
output and unstated coordinate conventions. A new
[correction-direction scope note](CORRECTION_SCOPE.md) maps the three most
requested goals — cancer-driver lesions, aging and appearance traits in
healthy adults — onto the evidence stages this catalog documents, citing
two pigmentation reviews verified through Europe PMC indexed metadata
only. No guide design, editor ranking, delivery protocol, dose or clinical
recommendation is produced, and the note records that healthy-adult
enhancement use is not established by any catalog card.

## Plant-stage source cards — 2026-10-24

Added a `plant` evidence stage and two abstract-level crop-plant cards: the
2017 Cas9-cytidine-deaminase fusion study reporting targeted C-to-T
conversion in rice, wheat and maize protoplasts and regenerated plants, and
the 2019 rice whole-genome study reporting genome-wide C-to-T-enriched
off-target variants for BE3 and HF1-BE3, but not ABE, including without
single-guide RNA. Metadata was retrieved through exact-EXT_ID Europe PMC
queries and is bound by a records-hash
[receipt](data/plant_metadata_receipt.json); full texts were not accessed.
Two outcome rows keep on-target conversion (context) and genome-wide
off-target findings (harm) in separate domains, and independent-unit
counts stay unknown where the accessed abstracts do not state them. The
current outcome snapshot is `examples/outcome-audit-plants/report.json`;
the precision snapshot remains the historical record of the earlier
catalog. All 29 unit tests and Ruff pass. No guide design, agronomic,
ecological or deployment claim is added.

## Vocabulary export — 2026-10-24

Added `baseevidence schema`, which prints the controlled vocabularies
(`study_stages`, outcome `domains`, `signal_roles`, observation `statuses`,
`comparison_designs` and `endpoint_hierarchies`) plus a schema version and
a `vocabulary_export_not_validation` status marker, so external intake
tooling can pre-validate declared fields before submission. The export
declares accepted values; it validates no document and interprets nothing.
One new unit test asserts the export matches the module constants. All 30
unit tests and Ruff pass.

## Cancer-model source cards — 2026-10-24

Added two abstract-level cancer-model cards: the 2026 Nature Biotechnology
inducible split base-editor study (small-molecule-controllable split
engineered base editors enabling in vivo cancer functional-genomics
screens, with reduced cellular toxicity and an Adar1 tiling screen) and
the 2026 Nature Cancer CAR-adapted PIK3CD study (E81K enhancing 4-1BBz CAR
T-cell persistence and in vivo efficacy; L32P improving 28z CAR T-cell
memory). Metadata was retrieved through exact-EXT_ID Europe PMC queries
and is bound by a records-hash [receipt](data/cancer_metadata_receipt.json);
full texts were not accessed. Two outcome rows keep screen-level mutagenesis
findings (context) and preclinical engineered-cell potency (benefit) in
separate domains, with unknown denominators where the accessed abstracts
do not state them. The current outcome snapshot is
`examples/outcome-audit-cancer/report.json`; earlier snapshots remain
historical. All 30 unit tests and Ruff pass. No tumor-lesion-correction,
dosing or clinical claim is added.

## Declared-variant batch intake — 2026-10-24

Added `audit-variant-batch`, an in-silico batch classifier for declared
pathogenic-to-corrected single-base directions, with a synthetic example
input (`examples/variant_batch.json`). Rows must declare `published_source`
or `synthetic_example` origin plus a source reference; personal-genome rows
and targetability, guide, delivery, dose or scope fields are rejected with
explicit errors. Reports tally classical chemistry directions,
transversions and no-change rows without pathogenicity, efficiency,
off-target or protocol inference. Four new unit tests cover counts, origin
and field rejection, duplicate/malformed rows and CLI directory behavior.
All 34 unit tests and Ruff pass.

## Aging-damage context cards — 2026-10-24

Added a `human_cohort` evidence stage and two abstract-level observational
aging cards: the 2014 age-related clonal hematopoiesis study (17,182-person
cohort; detectable blood mutations rising from 9.5% at 70-79 to 18.4% at
90-108 years; mostly DNMT3A/TET2/ASXL1; source-reported hazard ratios for
hematologic cancer, all-cause mortality, coronary heart disease and ischemic
stroke) and the 2016 tissue-specific adult-stem-cell mutation accumulation
study (approximately 40 novel mutations per year across donors aged 3 to 87;
tissue-specific spectra; low inter-individual variation). Metadata was
retrieved through exact-EXT_ID Europe PMC queries and is bound by a
records-hash [receipt](data/aging_metadata_receipt.json); full texts were
not accessed. Four outcome rows keep clone prevalence (context), adverse
associations (harm), mortality association (harm) and stem-cell mutation
rates (context) in separate domains, with person denominators stated only
where the accessed abstract states them. These cards quantify distributed
age-acquired damage; they are not editing precedents, targetable lesion
lists or rejuvenation results. The current outcome snapshot is
`examples/outcome-audit-aging/report.json`; earlier snapshots remain
historical. All 34 unit tests and Ruff pass.

## Appearance-trait editing precedents — 2026-10-24

Added two abstract-level appearance-trait editing cards plus a receipt that
also binds the two pigmentation-genetics review citations of the
correction-direction scope note: the 2025 Stem Cell Research study
correcting the low-penetrance albinism-associated TYR c.1205G>A variant
with CRISPR-Cas9 in a patient-derived iPSC line (human cells; the declared
correction direction, variant A to reference G on the forward strand, falls
in this catalog's classical ABE conversion class, though the source used
CRISPR-Cas9) and the 2021 Methods in Molecular Biology rice
cytidine-deaminase base-editing methods chapter for grain-size and
seed-coat-color trait loci (plant). Metadata was retrieved through
exact-EXT_ID Europe PMC queries and is bound by a records-hash
[receipt](data/pigmentation_metadata_receipt.json); full texts were not
accessed. Three outcome rows keep the TYR correction (dna_product),
multi-lineage differentiation capacity (molecular_function) and the rice
protocol presentation (dna_product) in separate domains, all as context,
with unknown denominators where the accessed abstracts do not state them.
Neither card supports appearance modification in a healthy adult; the
catalog is now eighteen source cards. The current outcome snapshot is
`examples/outcome-audit-pigmentation/report.json`; earlier snapshots
remain historical. All 34 unit tests and Ruff pass.

## Receipt-integrity CLI and published-reference validation — 2026-10-24

Moved the structural provenance-receipt checks into
`src/baseevidence/receipts.py`, shared by the CLI and the tests, and added
`baseevidence verify-receipts`, which validates given receipt files
(default `data/*receipt*.json`) and reports per-file pass or fail with a
nonzero exit on failures, without re-retrieving anything. Declared
`published_source` variant-batch rows now require an HTTPS URL, DOI or
PMID `source_reference`; free text is rejected as not a locatable citation.
Tests cover malformed-receipt rejection, failure reporting and the CLI exit
behavior. All unit tests and Ruff pass.

## Nonhuman-primate delivery and durability cards — 2026-10-24

Added two abstract-level nonhuman-primate cards covering the last
undocumented outcome domains (delivery and durability): the 2021 Nature
single-dose lipid-nanoparticle PCSK9 base-editing study in cynomolgus
monkeys (near-complete liver PCSK9 knockdown after one infusion; blood
PCSK9 about 90% and LDL about 60% reductions stable for at least eight
months) and the 2021 Nature Biotechnology ABE study in mouse and macaque
livers (up to 67% and 34% liver editing; plasma PCSK9/LDL reduced 95%/58%
in mice and 32%/14% in macaques; rapid mRNA clearance; no off-target
mutations found in the source's genomic-DNA testing; re-dosing did not
increase editing, possibly owing to a detected humoral immune response).
Metadata was retrieved through exact-EXT_ID Europe PMC queries and is
bound by a records-hash [receipt](data/delivery_metadata_receipt.json);
full texts were not accessed. Five outcome rows keep single-dose
delivery, eight-month biomarker stability, editing magnitude, the
no-detected-off-target statement and the re-dosing observation in
separate domains. These are one-organ, one-route nonhuman results, not
whole-body adult delivery, human safety or a dosing protocol. The current
outcome snapshot is `examples/outcome-audit-delivery/report.json`; earlier
snapshots remain historical. All unit tests and Ruff pass.

## First-in-human PCSK9 base-editing trial cards — 2026-10-24

Added the first two `human_trial` stage cards: the 2026 New England
Journal of Medicine phase 1 report of VERVE-102 (single ascending-dose
lipid-nanoparticle adenine base editing of PCSK9 in 35 adults with
heterozygous familial hypercholesterolemia or premature coronary artery
disease; no dose-limiting toxic effects; mild-to-moderate
infusion-related reactions, transient alanine-aminotransferase
elevations and one aspiration-pneumonitis event; dose-dependent mean
PCSK9 reductions from 51% to 88% and LDL cholesterol reductions from 9%
to 62%, with an absolute 78 mg per deciliter LDL reduction in the
highest-dose cohort; sustained through follow-up reaching at least one
year in 15 participants) and the 2026 Nature Medicine interim phase 1
report of YOLT-101 (6 adults; no grade 3 or higher adverse events;
transient self-limited infusion reactions and liver-enzyme elevations
most common; sustained PCSK9 and LDL cholesterol reductions of 74.4%
and 52.3% at 24 weeks in the highest-dose cohort of 3). Five outcome
rows separate biomarker reductions, one-year durability and each trial's
adverse-event reporting into distinct domains, with explicit participant
denominators where the abstracts state them. Dose-level values are
omitted to avoid reproducing a dosing protocol. Open-label phase 1
biomarker and interim safety data in patients do not establish
cardiovascular outcomes, multi-year safety, healthy-adult use or
whole-body delivery. Metadata and abstract text were retrieved through
exact-EXT_ID Europe PMC queries and bound by a records-hash
[receipt](data/human_trials_metadata_receipt.json); full texts were
not accessed. The current outcome snapshot is
`examples/outcome-audit-trials/report.json`; earlier snapshots remain
historical. All 37 unit tests and Ruff pass.

## Ex vivo HBG1/HBG2 sickle-cell trial card — 2026-10-24

Added the first ex vivo `human_trial` card: the 2026 New England Journal
of Medicine phase 1-2 BEACON report of ristoglogene autogetemcel
(autologous CD34+ hematopoietic stem and progenitor cells base-edited at
the HBG1/HBG2 promoters to inhibit BCL11A binding) in 31 patients 12 to
35 years of age with sickle cell disease and at least four severe
vaso-occlusive crises in the previous two years. Five outcome rows keep
on-target edited alleles (67.4% mean at 6 months among 13 patients), the
hemoglobin switch (fetal hemoglobin above 60%, sickle hemoglobin below
40% of total hemoglobin), engraftment kinetics (neutrophils median 17.5
days, platelets 19 days), the absence of investigator-reported severe
crises after 60 days post-transfusion, and adverse-event reporting (all
31 with events, 87% grade 3 or higher, 39% serious, one death from
idiopathic pneumonia syndrome) in separate domains with explicit
denominators. Cell-dose values are omitted to avoid a dosing protocol.
Metadata and abstract text were retrieved through an exact-EXT_ID Europe
PMC query and bound by a records-hash
[receipt](data/beacon_metadata_receipt.json); the subscription full text
was not accessed. An unplanned open-label interim analysis with mean
6.6-month follow-up is not a 12-month primary-end-point, curative or
long-term-safety demonstration. The current outcome snapshot is
`examples/outcome-audit-beacon/report.json`; earlier snapshots remain
historical. All 37 unit tests and Ruff pass.

## Receipt tooling release — 2026-10-24 (v0.3.0)

Added the `baseevidence fetch-receipt` subcommand: a live exact-EXT_ID Europe
PMC core-metadata retrieval that retains the raw response bytes under
`data/raw/`, binds them with `response_sha256`, transcribes the indexed record
fields into `records`, and binds that block with `records_sha256`.
`verify-receipts` now also re-checks retained response bytes by local hash; it
still never re-retrieves or authenticates, and the ten pre-existing
records-hash receipts pass unchanged. Receipts and retained responses are
append-only — the tool refuses to overwrite an existing receipt or response.
Validated by a live re-retrieval of PMID 41931046 on 2026-10-24, committed as
[data/beacon_response_receipt.json](data/beacon_response_receipt.json) with
the response retained at `data/raw/41931046.json`. Tests are mocked and never
touch the network; the suite is now 41 unit tests, Ruff clean, 11 receipts
verified with no failures.

## Macaque delivery/durability full-text review — 2026-10-24

Upgraded the pcsk9-macaques-2021 card from abstract-level access to a
reviewed primary open-access full text (CC BY), retrieved live via the
Europe PMC fullTextXML endpoint with the raw JATS bytes retained under
`data/raw/` and bound by `response_sha256` in a new full-text receipt that
`verify-receipts` re-checks locally (12 receipts now, all passing). The
[review](case-studies/MACAQUE_REVIEW.md) retains the source's per-animal denominators
(12 macaques in four groups of three; six liver biopsies per animal), the
absent editing increase after repeat dosing, the detected SpCas9/TadA IgG
in repeat-dose groups, spleen editing of 6.1-12.4% with below-1% editing
in eight other examined organs, the mouse clonal whole-genome and
tumor-sensitized observations, and the abstract-versus-Results biomarker
aggregation difference — all as source statistics, without reconciliation
and without dose values. The macaque outcome rows gained explicit
`n_independent_units` and disjoint `cohort_counts`, plus a new
organ-distribution observation row. A read-only accessibility probe of all
23 cards also closed the NEJM re-review tranche: both NEJM records are
present in Europe PMC but non-open, and live fullTextXML requests return
HTTP 500, so those full texts are not accessible to this catalog's
tooling. This tranche rotates the current outcome snapshot to
`examples/outcome-audit-macaque-review/report.json`; earlier snapshots
stay historical. All 41 unit tests and Ruff pass.

## RDEB and retina full-text reviews — 2026-10-24

Upgraded two more cards from article-page or abstract access to reviewed
open-access full texts: col7a1-rdeb-2022 and kcnj13-retina-2023, each
retrieved live via the Europe PMC fullTextXML endpoint with raw JATS bytes
retained under `data/raw/` and bound by `response_sha256` in new receipts
that `verify-receipts` re-checks locally (14 receipts, all passing). The
[RDEB review](case-studies/COL7A1_REVIEW.md) retains the Sanger-versus-NGS method
difference around the 94.6% allele correction, the source's n = 1 western
blot statement, the nine-of-ten predicted off-target loci actually tested,
the 0.5%-versus-36% transcript numbers and the Discussion-versus-Results
ABE7.10 percentage difference. The [retina review](case-studies/KCNJ13_REVIEW.md)
retains the 13-cell patch-clamp denominator with its 5/4/4 split, the four
eyes per delivery amount, the 5-of-6 founder and homozygous-lethality
model facts, the week-2-versus-week-10 ERG values with their source P
values, the detected intergenic off-target change and the
abstract-versus-Results 47%/52.3% fibroblast difference — all unreconciled
source statistics. Two new outcome rows were added (COL7A1 RNA outcomes
and the 13-cell iPSC-RPE channel rescue) and four rows gained stated
denominators or full-text locators; dose amounts and guide sequences are
omitted per charter. This tranche rotates the current outcome snapshot
to `examples/outcome-audit-rdeb-retina/report.json`; earlier snapshots
stay historical. All 41 unit tests and Ruff pass.

## CBE fidelity and ABE8e-Y149V full-text reviews — 2026-10-24

Upgraded two more cards to reviewed open-access full texts:
cbe-fidelity-2020 (10.1038/s41587-020-0414-6) and abe8e-y149v-2026
(10.1093/procel/pwag006), each retrieved live via the Europe PMC fullTextXML
endpoint with raw JATS bytes retained under `data/raw/` and bound by
`response_sha256` in new receipts (16 receipts, all passing). The [CBE
fidelity review](case-studies/CBE_FIDELITY_REVIEW.md) retains the multi-assay structure
(rifampin and HSV-TK bacterial screens, in-vitro kinetics with a 69-fold
ssDNA kcat/Km difference, the 1.7- to 4.4-fold ssDNA-assay comparisons and
the clonal WGS design with its 8.0×10⁻⁶-per-bp BE4 rate and
clone counts not stated), the on-target tradeoff across six sites and the
computed 65%-of-ClinVar scope estimate. The [ABE8e-Y149V
review](case-studies/ABE8E_Y149V_REVIEW.md) retains the GOTI denominators (n ≥ 3
embryos per group, 371-versus-13 SNVs with the abstract's ~30-fold rounding
preserved unreconciled), the 152-variant screen, the Y149V 24-SNV GOTI and
8,795-versus-1,463 RNA-SNV comparisons, the disease-locus perfect-read
fractions, and the HTI cohorts including the 20%-weight-loss saline control
endpoint with unstated animal counts. Three new outcome rows were added
(clonal WGS validation, Y149V GOTI background, ABE8e RNA off-target signal)
and three rows gained full-text locators; no editor is ranked or selected.
This tranche rotates the current outcome snapshot to
`examples/outcome-audit-fidelity-abe8e/report.json`; earlier snapshots stay
historical. All 41 unit tests and Ruff pass.

## CAR-adapted PIK3CD full-text review — 2026-10-24

Upgraded the car-t-pik3cd-2026 card from abstract-only access to a
reviewed open-access full text (10.1038/s43018-025-01099-7), retrieved
live via the Europe PMC fullTextXML endpoint with raw JATS bytes
retained under `data/raw/` and bound by `response_sha256` in a new
receipt (17 receipts, all passing). The [review](case-studies/CART_PIK3CD_REVIEW.md)
retains the 34-sgRNA screen design on T cells of two donors per CAR
design, the explicit xenograft group sizes (Nalm6 18/19/3 from four
donors; Sh-Sy5y 11/11/4; B7H3-28z 9/9/4), the TRBC co-knockout, the
safety panels (150-day weight n = 19 per group, 66-day necropsies n = 4,
liver enzymes n = 4, cytokines n = 5) with no-detected-signal framing,
and the opposite-direction L32P result — all as unreconciled source
statistics without guide sequences, effector-to-target ratios or cell
doses. Two new outcome rows were added (Nalm6 survival with disjoint
cohort counts summing to 40 mice, and the safety panels as a
no-detected-signal row) and the aggregate row gained explicit
denominators. This tranche rotates the current outcome snapshot to
`examples/outcome-audit-cart-pik3cd/report.json`; earlier snapshots stay
historical. All 41 unit tests and Ruff pass.

## Foundational methods papers full-text review — 2026-10-24

Completed the open-access review tranche by upgrading the three
foundational methods cards (cbe-2016, abe-2017, prime-2019) to reviewed
open-access full texts, retrieved live via the Europe PMC fullTextXML
endpoint with raw JATS bytes retained under `data/raw/` and bound by
`response_sha256` in three new receipts (20 receipts, all passing; the
cbe-2016 record is the PMC author manuscript and its receipt says so).
The [combined review](case-studies/FOUNDATIONAL_METHODS_REVIEW.md) retains the 2016
paper's 15-75% correction range across four transformed cell lines with
its indel tradeoffs and its 2,500-cytosine/guanine off-target readout
(14.7 million reads, 40 loci), the 2017 paper's evolution ladder with
mean±SD of three biological replicates, its YAC context preference
and its assumption-dependent GUIDE-seq-anchored off-target comparison
(9 of 12 loci modified by Cas9 versus 4 of 12 by ABE variants at lower
levels), and the 2019 paper's more-than-175-edit survey, 1.6- to
5.1-fold PE2 improvements and known-site off-target comparisons. Each
card gained its first outcome row (dna_product) with explicit
honest limits; prime editing stays recorded separately from base
editing. This tranche rotates the current outcome snapshot to
`examples/outcome-audit-methods-papers/report.json`; earlier snapshots
stay historical. All 41 unit tests and Ruff pass.

## Strict receipt JSON integration — 2026-11-16

Reused the existing strict audit parser without changing it. Receipt verification
now rejects malformed and recursively duplicate JSON by filename while processing
all other valid receipts. Receipt writing parses raw response bytes immediately
after retrieval and append-only existence checks, before directory creation or
writes; original response bytes and their SHA-256 remain authoritative.

Fresh offline Python 3.12.16 checks passed all 23 focused audit/receipt/fetch
tests (12, 6 and 5 respectively), with no skips. Full discovery ran 48 tests:
47 passed and one pre-existing error remained because the designated
`examples/outcome-audit-domain-gaps/report.json` snapshot is absent; the
standalone snapshot test reproduced that error. Ruff passed for `src` and `tests`
and for the scoped files. Repository-wide Ruff separately reported the untouched
pre-existing unused `sys` import in
`.claude/skills/regen-guardrails/scripts/claims_scan.py`. Actual
`verify-receipts` processed all 20 committed receipts with no failures, and
`--version` printed `baseevidence 0.3.0`. Retrieval tests were mocked; this
increment performed no live fetch or other network validation.

# Phase 9 / `v0.7.0` release — 2026-12-07 (bench oligo designer, AYBEv3, duplex Tm)

Executed the full five-component Phase 9 scope in
[`docs/phase9_full_scope_plan.md`](docs/phase9_full_scope_plan.md) on branch
`phase9/v0.7.0`; no component was dropped or relabeled, and the byte-pinned
core catalog, 20 receipts, `CORRECTION_SCOPE.md`,
`EDITOR_PRECISION_FUNCTION_COMPARISON.md`, settlement contracts
`settlement_003.py`–`settlement_007.py` and `origin/main` were left untouched
until the release fast-forward.

## What shipped

1. **Bench-ready oligo / synthetic-RNA / amplicon-primer designer**
   (`src/baseevidence/oligo_design.py`, `basehub design-oligos`, Tab 1 bench
   panel): sgRNA (BsaI/BbsI/BsmBI), pegRNA, epegRNA with 3′ motifs, twinPE A/B
   pairs with optional PE3 nicks, full-length synthetic guide RNA and ranked
   genotyping primer pairs. Each guide design carries a deterministic in-silico
   ligation reconstruction of the transcribed insert, vector/enzyme route,
   internal-site and Pol III validation, and a canonical nine-column RFC-4180
   CRLF order CSV shared by the IDT and Twist exports, plus TSV/JSON/CLI output.
2. **AYBEv3 transversion modeling and analytical thermodynamics**
   (`src/baseevidence/thermo.py`, `site_analysis.py`, `strategy.py`, mirrored in
   `docs/engine.js`): `spcas9_aybe_v3` / `spg_aybe_v3` with forward `A>C`/`A>T`
   and reverse `T>G`/`T>A` classification, per-A product profiles, context tiers
   and priors; SantaLucia (1998) DNA:DNA overlap Tm and Sugimoto (1995) RNA:DNA
   PBS Tm with explicit `Na_eq_mM`, ΔG37 and GC, separate guard bands, and a
   10-mer benchmark (DNA ≈46.4 °C, RNA:DNA ≈41.5 °C at `Na_eq` 197 mM).
3. **twinPE loci and literature**: `aavs1-ppp1r12c-intron1` (38-bp Bxb1 `attB`)
   and `ccr5-exon3-twinpe` (exact 32-bp Δ32) bring the panel to **26 loci (24
   human GRCh38 + 2 rice IRGSP-1.0)**; `eepassige-pandey-2024`,
   `abe8e-richter-2020` and `aybe-tong-2023` bring the supplement to **13
   studies (23 core + 13 = 36 catalog rows)**, full-text provenance to 8
   records, and reviews to **16 files behind 18 catalog review links**. AYBE
   stays abstract/metadata-only.
4. **Python↔JS parity and Web Explorer**: bench order panel, AYBE chips and
   product profile, PBS/overlap Tm badges, IDT/Twist CRLF exports with legacy
   exports left LF, 26-locus panel, twinPE locus branch, and 18-link review
   registry on a zero-dependency Pages build.
5. **Docs, version and release**: `pyproject.toml` and
   `baseevidence/__init__.py` at `0.7.0`; README, METHODS, reference guides,
   application/case-study indexes, this report and NEXT updated with the Tm
   basis, AYBE secondary-evidence limits, Addgene login gate and locus/review
   counts.

## Verification

- **264 unit tests** pass (`PYTHONPATH=src python3 -B -m unittest discover -s
  tests`), including thermodynamics, AYBE forward/reverse and byproduct cases,
  ligation round-trips for every vector/part junction, 26-locus and 18-link/16-
  path registry assertions, and exact Python↔JS parity cases.
- `scripts/verify_hub.py` OK (`tests_run: 264`, `modalities_verified: 13`,
  `receipts_verified: 20`, `web_bundle_status: ok`).
- Ruff `E4,E7,E9,F,I` (line length 200) clean; `node --check docs/engine.js
  docs/app.js` clean; `build-web-bundle --check` byte-exact;
  `audit-modalities --json` verified 13; `verify-receipts --json` 20/20.
- CLI smoke for sgRNA (BsaI/BbsI/BsmBI), pegRNA, epegRNA (+PE3), twinPE, primer
  (standard and compact-window) and `--mode all`: nine columns, CRLF and RFC-4180
  quoting verified, append-only refusal on existing `--out`/`--csv-out`.
- Playwright at 1280×900 and 390×844 across all tabs and guide types: bench
  panel, candidate refresh, compact primer warning, AYBE chips/product profile,
  both Tm bases, IDT/Twist CRLF, TSV/JSON/CLI actions, zero console errors, no
  `null`/`undefined`, no horizontal overflow; legacy exports remain LF. Live-site
  smoke exposed one UI defect — the twinPE summary read flat ligation fields and
  printed `Round-trip: failed` for a verified paired-flap assembly — fixed in
  `docs/app.js` by normalizing `ligation.inserts[].ligation`; CCR5 now reports 10
  junctions with `Round-trip: verified` at both viewports, and pegRNA/sgRNA
  summaries are unchanged.

## Honest limits

- All outputs are **in-silico**: no wet-lab guide validation, genome-wide
  off-target assay, animal experiment or clinical claim.
- Addgene `#132777` / `#174038` full-sequence downloads are **login-gated**;
  vector geometry is cross-checked against public maps, published protocols and
  NEB enzyme cut geometry with access dates recorded.
- AYBEv3 window, purity and indel figures are **abstract/secondary plus Addgene
  `#193967` architecture**, and the SpG variant is an architecture
  extrapolation; `A>T` is a secondary product and Prime Editing stays rank 1
  for `HBB` `A>T`.
- The browser `Copy CLI` string reproduces the CLI's default editor set
  (`spcas9_ngg`/`spg_ngn`); a browser candidate selected from another editor chip
  (for example SpRY) is not encoded in that string, so re-running it can select a
  different candidate. With the same editor selection, CLI and browser order rows
  match exactly (HBB epegRNA: 25 rows, identical names and all sequence/scale/
  purification/role/length/Tm/GC columns; only vendor notes differ).
- **AAVS1 carries an internal BsaI site**, so one twinPE cloning route fails
  validation rather than emitting an incompatible order; CCR5 twinPE is the
  working paired-flap benchmark. DNA:DNA Tm for PBS would overestimate it by
  ≈5 °C, which is why the two fields are never merged.

## Release outcome

Published **2026-12-07T02:54:18Z**: release commit
`570af27c2ecaca5f0bcafa7bf7d535291b15b196`, annotated tag `v0.7.0`, release
<https://github.com/dylanstechmann/base-editing-hub/releases/tag/v0.7.0>
(`gh release view v0.7.0` resolves, non-draft).
CI runs `47735032828` (release-ready `c37bbce`) and `47738267030` (release
commit) passed Python 3.11/3.12/3.13 with **zero annotations** on every job.
`origin/main` was fast-forwarded `420b507` → `c37bbce` → `570af27` without force;
Pages runs `47735381218` and `47738458998` succeeded on those SHAs. Live
verification on 2026-12-07: 26 loci, 23+13 studies, 36 catalog rows, 18 review
links to 16 distinct review files, bundle SHA-256 identical to the local build,
a live 24-row nine-column CRLF twinPE IDT export, and zero browser console
errors. The post-release commit only condenses refusal history and adds this
bookkeeping; the `v0.7.0` tag remains on the pre-scrub release commit.

# Release `v0.8.0` — 2026-12-08 (dataset receipts, measured window benchmark, real chr21 scan)

1. **Dataset-pinning provenance** (`src/baseevidence/datasets.py`, new
   `kind: dataset` receipt): `fetch-dataset`, `fetch-be-datahive`,
   `fetch-dataset-url` and `verify-datasets` retrieve, append-only pin and
   structurally verify dataset samples under `data/datasets/`. Validation
   re-hashes retained raw pages and canonical rows offline and fails closed;
   it never re-fetches.
2. **Pinned BE-dataHIVE stride sample and window-prior benchmark**
   (`src/baseevidence/behive_benchmark.py`, `benchmark-behive`,
   `results/behive-window-benchmark/`, `docs/DATASET_BENCHMARK.md`): a
   deterministic fixed-offset stride subset of the API-only BE-dataHIVE
   database (**4,034 rows; not the full database**) is pinned. Against measured
   per-position fractions the existing CBE 4–7 / ABE 4–8 window prior gives
   overall AUC **0.592** (ABE 0.607, CBE 0.581), in-window mean 0.362 vs 0.087
   out (1,491 usable rows; 6,518 in-window / 23,043 out-of-window
   observations). Directionally consistent but **modest; not efficiency
   prediction**.
3. **Pinned GRCh38 chr21 and real indexed scan**
   (`data/datasets/grch38_chr21/`, `results/genome-wide-scan/`,
   `docs/GENOME_WIDE_SCAN.md`): one streamed UCSC hg38 chr21 download
   (12,709,705 bytes, receipted). The seed-indexed scanner ran end-to-end over
   the first 8,000,000 bases (2,190,000 non-N bases; 249,166 indexed PAM sites,
   22,623 candidates examined) and found **1 exact hit, 0 off-targets ≤4
   mismatches**. The full chr21 index was attempted but exceeded the 1,200 s
   guard.
4. **Burst compute dispatch** (`.mcp.json`, `scripts/colab_dispatch.py`,
   `docs/COMPUTE_DISPATCH.md`, `.env.example`): `colab-mcp` pinned to commit
   `b9ab3899e0f1fa493390b1fd6d54aa2e464ecdf1`; dispatch receipts hash the
   notebook, assets and result files into append-only JSON lines and record an
   explicitly null `runtime_observed` unless one was supplied.
5. **Docs and version**: `pyproject.toml` and `baseevidence/__init__.py` at
   `0.8.0`; README gained the measured-data section, new CLI commands and the
   316-test count; NEXT and this report record the same evidence and limits;
   `docs/FRONTIER_VS_ESTABLISHED.md` notes the new indexed/measured status.

## Verification

- **316 unit tests** pass (`PYTHONPATH=src python3 -B -m unittest discover -s
  tests`), including dataset-receipt and benchmark fixtures, the indexed-scan
  oracle, CLI dispatch and gzip/multi-record/block-boundary cases.
- `scripts/verify_hub.py` OK (`tests_run: 316`, `modalities_verified: 13`,
  `receipts_verified: 20`, `web_bundle_status: ok`).
- `verify-datasets` reports both pinned dataset receipts (`be_datahive`,
  `grch38_chr21`) verified, with no failures.
- The recorded chr21 scan report is deterministic for the pinned bytes: 1 exact
  on-target hit (MIT 1.0, CFD 1.0) and no off-target alignment at or below four
  substitutions.

## Honest limits

- All measured-data checks are **in-silico** analyses, not wet-lab validation,
  CHANGE-seq, GUIDE-seq or CIRCLE-seq, and not clinical guidance.
- The BE-dataHIVE sample is a **deterministic fixed-offset stride subset**, not
  a uniform random sample or the full 463,217-row-per-endpoint database;
  study/editor groups are descriptive, not population estimates. The benchmark
  covers window membership only, not abundance, sequence context, chromatin,
  cell state, PAM strength or guide ranking, and positions are not filtered to
  each editor's editable base.
- The genome run is **one pinned chromosome and an 8 Mb slice, not
  whole-genome parity**; the rest of chr21, N-masked bases and other
  chromosomes are unscanned, and the index excludes bulges, indels,
  PAM-relaxed binding, RNA off-targets and Cas-independent deamination.
- A zero-off-target count in 2.19 Mb non-N says nothing by itself about
  editing outcomes; the guide was chosen by a simple determinism rule, not by
  transcript context or editing-window suitability.
- Dispatch receipts record what was requested; consumer Colab grants no
  machine type, and remote output stays untrusted until retrieved and hashed.

# Addendum — full chr21 off-target scan completed on Colab (2026-12-10, agent-run)

This addendum supersedes the 8 Mb-slice scan result in item 3 above; the rest of
the `v0.8.0` report stands. All local validation checks below still pass
unchanged.

- **Run.** The full 46,709,983 bp GRCh38 chr21 index and scan that exceeded the
  local 20-minute guard was completed on a Google Colab T4 runtime (session
  `behive-chr21-full`, 2 vCPU, 12 GB RAM) from the checkpoint clone at HEAD
  `c826c8d`, then the session was stopped. Index build 326.92 s, scan 7.29 s,
  ~0.14 CU.
- **Pinned bytes.** The FASTA SHA-256 `c979ca1e5065c2521a50773473e0d0cc018fd6f3e9bb3aa90493fe7b45d57d1b`
  and the normalized source digest
  `ada41316efeceba192072555146e1e7155f3d07f58a310a98be2018a6727dc40` match the
  receipt and report; post-fix seed-inclusive index digest (format
  `baseevidence-offtarget-index/2`)
  `643950ab28b94704868be9737c27d6c3785305f2258c33c4c7268a5345f1dd8c`.
- **Result.** 4,106,080 indexed PAM sites, 386,269 raw seed rows fetched
  (372,544 unique candidates after 13,725 duplicates), **6 hits**: 2 `exact_match`
  — chr21:5,010,154-5,010,176 (+, on-target) and chr21:44,253,324-44,253,343
  (−, an exact duplicate beyond the old 8 Mb slice) — plus 4
  `low_risk_seed_disrupted` at 4 mismatches; local / CFD specificity 99.22 /
  79.01.
- **Determinism.** An independent local rerun from the same pinned source was
  hit-identical; the wave 6B post-fix regeneration rebuilt both caches, re-scanned
  both with `--verify-index` and rewrote both reports with identical hits. The
  full-chromosome report SHA-256 is `60155742f47735fbafbfb968de36df2769a23633321be6535b6ea513f0006b3c` (8 Mb report
  `4bdc8250d37f99f905d2644eebd1feee2ae431d28bb0eba4e97144a8fb40d75d`; `scan-source.json` updated to match).
- **Artifacts.** `results/genome-wide-scan/report-full-chr21.json`,
  `colab-build.log`, `colab-scan.log`, `colab-runtime.json`; dispatch receipt in
  `data/colab_dispatch_receipts.jsonl`; write-up `docs/GENOME_WIDE_SCAN.md`.
  The 1.1 GB index cache at `data/cache/` stays gitignored.
- **Limits.** One chromosome of 24, not whole-genome parity; in-silico and
  substitution-only (no chromatin, bulges, indels, Cas-independent
  deamination); no CHANGE-seq or wet-lab validation; the guide is
  determinism-rule chosen; consumer Colab is ephemeral and grants no machine
  type.

## 2026-12-10 review-fix pass (agent-run)

Review fixes landed; scope, sources and pinned data are unchanged.

- **CI:** sorted test imports so `ruff check` rule `I001` passes in CI.
- **Dataset provenance:** `fetch-dataset-url` streams into an exclusively
  created raw file while hashing, enforces declared `Content-Length` and a byte
  ceiling, rejects non-200 and non-HTTPS final URLs, records `final_url` for a
  cross-origin HTTPS redirect, writes the receipt atomically, and unlinks a
  partial raw file on failure. Truncation, redirect and partial-cleanup cases
  are tested.
- **Receipt naming:** receipts are `receipt-<slug>.json`
  (for example `receipt-be-datahive.json`) so multiple receipts can share a
  directory; the two committed receipts were renamed and docs use the new
  paths.
- **`--force`:** the dataset fetchers remove only their own receipt, rows and
  raw artifacts before re-fetching, leaving unrelated files intact.
- **Benchmark:** values are unit-normalized per record (study-3 percent divided
  by 100; the detected scale is recorded per study). CBE 4-8 is primary, with a
  clearly labelled CBE 4-7 narrowed-window secondary, and a clean
  one-substitution placement at the expected offset is accepted as
  `expected_offset_one_mismatch` before the fallbacks. Usable rows rise from
  1,491 to 1,967 (476 accepted, 50 still dropped). Overall AUC moves from 0.592
  to 0.583 (ABE 0.607 unchanged; primary CBE 4-8 0.567; secondary CBE 4-7
  0.578); means are now comparable in fraction units (0.0746 vs 0.0387 instead
  of the inflated mixed-scale 0.362 vs 0.087). The report records
  `receipt_verified`; `--allow-unverified` is explicit.
- **Dispatch:** statuses are `planned` / `observed` / `tool_*`; run evidence
  (`--runtime-observed` and/or `--result`) records `observed`, and a bare
  record-only call stays `planned`. The committed receipt is a legacy `observed`
  record that predates the status change and was not rewritten; its
  `result_sha256` pins the pre-regeneration report bytes and `verify-receipts`
  does not re-check it.
- **Template:** `docs/template.ipynb` is committed and byte-identical to
  `--print-template`; a test enforces it.
- **Wave 6B (same day):** the index format is `/2` with seed rows covered by
  the index digest and row-count cross-checks, benchmark units are decided once
  per study instead of per record, raw seed rows and duplicates are reported
  separately, and both chr21 caches/reports were regenerated locally with
  `--verify-index` (identical hits). The numbers quoted in the paragraph above
  are the earlier per-record run; the regenerated report supersedes them.

## 2026-12-13 multi-wave remediation (Waves A–D, agent-run)

Following the completed 25-chromosome GRCh38 off-target scan (`v0.9.4`, 290 hits across 3.09 Gb with 6/6 chr21 parity), a four-wave audit and remediation pass landed on branch `wave/genome-parallel-a100-2026-12-11` while keeping all byte-pinned literature catalogs (`data/studies.json`, `data/outcomes.json`, `data/plant_addendum.json`, `data/*receipt*.json`) untouched:

- **Wave A (scientific & reliability fixes):**
  - `thermo.py` & `docs/engine.js`: added the missing 16th Sugimoto (1995) RNA:DNA step (`TT`), removed asymmetric reverse-complement strand inversion on `rna_dna`, rejected `bool`/non-finite numeric arguments, fixed 3′-terminal self- and cross-dimer detection behind longer internal runs, and replaced bimolecular hairpin scoring with unimolecular SantaLucia & Hicks (2004) Table 4 / Eqs. 7–8 DNA loop thermodynamics (including triloop closing A·T penalty).
  - `oligo_design.py`, `data/oligo_vector_profiles.json` & `docs/engine.js`: fixed `#174038` `tevopreq1_junction` typo, preserved the 8-nt pegLIT linker in `#174038` cloned inserts (matching `synthetic_rna`), subtracted the verified 825-bp excised BsaI stuffer on `#132777`/`#174038`, scanned ligation junctions for unintended Type IIS sites and verified interior Watson-Crick complementarity, routed PE3 nicking guides away from `#174038` into `#132777`, fixed `left_clear` and explicit `compact_window_mode=False` in `design_amplicon_primers`, and fixed `design-oligos --locus` / `--vector` / `--epeg-motif mpknot` CLI & browser `benchCliCommand` wiring.
  - `site_analysis.py` & `offtarget_scanner.py` (Python + JS): prevented relaxed-PAM AYBE checks from clobbering `NGG` `pam_class_weakness`, restricted wild-type SpCas9 CFD PAM weights to `NGG`/`NRG` (marking non-NGG scans `cfd_pam_model: spcas9_wt_ngg_inapplicable`), and separated seed-intact 4-mm sites into `low_risk_distal_mismatches`.
  - Concurrency & CI: reaped terminated workers and shut down broken pools before respawning in `scripts/genome_scan_all.py`, eliminated thread-across-`fork` test deadlocks, added CI timeout/concurrency guards, and wired pinned Addgene vector verification into `scripts/verify_hub.py` and CI.
- **Wave B (scanner throughput & multi-guide / GPU options):**
  - Single-pass FASTA ingestion, C-speed `str.maketrans` reverse complement & PAM literal search, PK-order streaming index digest (`pk_v2`, avoiding billion-row SQLite temp B-tree sorts), configurable `chunk_count`, and single-pass archive hashing in `datasets.py`.
  - Extended `scripts/genome_scan_all.py` with `--pam`, `--max-mismatches`, `--score-model`, `--seed-length`, `--chunk-count`, multi-guide `--protospacers` / `--locus-panel`, and whole-genome MIT/CFD specificity scores.
  - Added optional standalone 2-bit bit-parallel scanner `scripts/genome_scan_gpu.py` (PyTorch CUDA GPU + pure-stdlib CPU backend verified for field-for-field hit parity against `offtarget_scanner.py`).
- **Wave C (web explorer & doc sync):**
  - Compiled `empirical_benchmarks` (stratified BE-dataHIVE, 25-chromosome hg38 scan, GUIDE-seq MIT vs. CFD calibration, and Addgene vector verification status) into `docs/data/hub-bundle.json`, surfaced AYBEv3 controls in Tab 1 and empirical benchmark / vector verification cards in Tab 4, and reconciled stale documentation across `README.md`, `REPORT.md`, and `docs/*.md`.
- **Wave D (empirical calibration):**
  - Added subfamily/editable-base/5′-context stratified calibration to `behive_benchmark.py` (`ABE_canonical` A AUC `0.656`, `CBE_canonical` C AUC `0.609`, 5′-`TC` lift `0.2550` vs `0.1935`).
  - Commit-pinned Tsai et al. (2015) and Kleinstiver et al. (2015) GUIDE-seq datasets with SHA-256 receipts (`verify-datasets`: 31/31 verified), added `offtarget_benchmark.py` and `benchmark-offtarget`, and published `results/offtarget-calibration/report.{json,md}` and `docs/OFFTARGET_CALIBRATION.md`.

## 2026-12-19 Wave 24 addendum — plant regeneration/generational empirical accounting (agent-run)

Version `0.9.6` adds offline deterministic plant regeneration, clonal-cycle,
reproductive, and generational declared-record accounting on branch
`wave/plant-regeneration-generational-empirical-2026-12-19`. The complete
contract and source-rationale map are in
[`docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md);
the adapter and exact resource tables are also in
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
This is agent-run research accounting only, with no wet-lab work, real measured
plant dataset, or owner independent source review.

### Public and scientific contract

- `basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json [--out <PATH>]`
  accepts `baseevidence-plant-regeneration-generational-empirical-input/1` and
  emits `baseevidence-plant-regeneration-generational-empirical/1` with analysis
  kind `offline_deterministic_plant_regeneration_generational_independent_unit_evidence_accounting`.
- `basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json [--out <PATH>]`
  privately revalidates one exact byte-pinned native source without invoking a
  public assessor, simulator, or calibrator.
- Seven exact domains are
  `plant_regeneration_generational_empirical.explant_callus_and_regeneration`;
  `plant_regeneration_generational_empirical.plantlet_rooting_acclimatization_and_establishment`;
  `plant_regeneration_generational_empirical.somaclonal_genomic_and_epigenomic_instability`;
  `plant_regeneration_generational_empirical.regenerated_plant_phenotype_and_function`;
  `plant_regeneration_generational_empirical.reproductive_development_and_fertility`;
  `plant_regeneration_generational_empirical.clonal_propagation_and_cycle_stability`;
  and `plant_regeneration_generational_empirical.sexual_transmission_and_generational_outcomes`.

Direct organogenesis and direct somatic embryogenesis have no fictitious callus
or vessel ancestry; callus-mediated organogenesis and embryogenesis retain
actual distinct cultures. Delivery is explicitly in-planta, in-vitro, ex-vitro,
or not applicable and direct exposure remains T0/clonal-zero. Typed lifecycle
registries and acyclic lineage preserve donors through progeny, native scope,
founding lines, ramets, seed families, and exact sexual/clonal/apomictic indices.
Transitions conserve `allocated = advanced + resolved_loss + validly_excluded +
unknown`, with typed parent/child links and native loss reasons. Empty allocation
is undefined 0/0, not 0%; unknown is not zero loss. Transition IDs are process
definitions, not selectable units.

Independent process components preserve shared donor/culture/process/assay batch,
assignment, founding, seed-family, cycle, and generation dependence. Molecular
event IDs do not create independent `n`. Each exact requirement/subject/time needs
one direct eligible observation, with two eligible components per requirement
and two common completers per exact scope. **Two components is a completeness
floor, never power.** Per-scope controls, direct provenance, role-specific
assays, general/quantitative/domain QC, native units, exact Decimal schedules and
values, and positive fully ascertained denominators for observed zero all fail
closed when absent or contradictory.

Destructive sampling, viable off-types, null segregants, nonresponse, infertility,
valid exclusions, and unknown dispositions remain visible rather than improving
the denominator. Polyploid homeolog/haplotype/dosage and sector resolution are
required for whole-line D3 and resolved D7 transmission/segregation. Ongoing
editor/vector integration/expression requires repeated direct measurements.
Self, reciprocal, and fertile-reference controls require exact native parents
and functional fertility. Autonomous apomixis advances its own cycle index and
cannot complete sexual D7. D6 requires post-founding cycles 1 and 2; D7 requires
T1 and T2+ sexual scopes with descendants' own reproduction. Populated domains
marked N/A block rather than erase evidence.

The 10,873-byte demo is visibly synthetic and empty/failing, with all seven
gates `not_assessed` and maximum claim `none`. Composed research is
`blocked_missing`; biological/clinical is
`blocked_biological_or_clinical_nonclaim`. Even complete measured-looking custom
records permit at most `eligible_for_scoped_human_review`. Biological validation,
agronomic/field efficacy, ecological/heritable safety, food/feed safety,
cultivar/commercial/environmental-release readiness, human clinical safety/
efficacy/readiness, lifespan/rejuvenation, and authorization remain false or
unsupported. Wave 21 retains exposure/persistence/release; Wave 23 remains human/
animal reproductive accounting. Plant phenotype is not field efficacy, and no
composite agronomic/ecological score or human aging transfer is computed. Field/
multi-season performance, environmental release, and food/feed assessment remain
separate.

Existing plant catalog records remain abstract-only and supply no denominators.
The guide's source map retains all requested source boundaries: secondary-review
status for PMC7401131/DOI `10.1104/pp.19.01194`; shared-founder T1 and four
confirmed off-targets for PMC6587709/DOI `10.1111/pbi.13020`; tissue-culture
direct somatic embryogenesis and selection escapes/`MR` infertility for DOI
`10.3389/fpls.2022.883847`; wheat DOI `10.1186/s13007-019-0503-z` together with
correction DOI `10.1186/s13007-019-0540-7` and no superseded values; cautious
online-first citation of DOI `10.1007/s00299-026-04057-4` with 2026/2027 metadata
conflict; Arabidopsis organ/factor-specific persistence for DOI
`10.1371/journal.pgen.1010479`; diploid-potato mosaic/ongoing editing for
PMC11628256/DOI `10.3389/fpls.2024.1496861`; rice sexual-generational persistence
without universal phenotype/rate for DOI `10.7554/eLife.00354`; apomixis gates
using DOI `10.3389/fpls.2023.1225775`, `10.1007/s00497-024-00499-6`, and
`10.3390/plants11131639`; in-planta germline boundaries PMC6954279/PMC6158239;
and functional-fertilization boundary PMC5853877. These sources justify gates
only, never biological validation.

### Selector, output, and resource accounting

Plant ledger requirements accept exactly `donor_ids`, `founder_ids`,
`culture_ids`, `assignment_cluster_ids`, `lineage_ids`, `generation_ids`,
`clonal_cycle_ids`, `explant_ids`, `propagule_ids`, `cross_ids`, `seed_ids`,
`endpoint_ids`, `assay_ids`, `unit_ids`, and `qc_ids`. Every nonempty selector
kind must match within one native observation-assessment occurrence before the
composer deduplicates and unions qualifying occurrences for requested-ID
coverage. Inadequate unions emit `plant_regeneration_joint_occurrence_gap` with
exact `kind:id` gaps. QC-only, comparator-only, shared-ID, ancestor/cross-source/
cross-seed/cycle/generation stitching fails closed; unobserved and QC-only IDs
remain not assessed rather than becoming measured coverage.

The strict regular-file UTF-8 loader and bounded canonical encoder preserve exact
Decimals and reject malformed, duplicated, nonfinite, over-limit, and forged
records. Exact native ceilings are **32,000,000 input bytes**, **64,000,000
output bytes**, JSON nesting **128**, **1,000,000 nodes**, **4,000** integer/
decimal digits and absolute decimal exponent, magnitude **`1e300`**, **128 arms**,
**16 species IDs** and **128 each** genotype/environment/protocol IDs per domain,
**128 generation/cycle/mode scopes**, **4,096 assignment clusters** and records
per biological registry, **4,096 process batches and transitions**, **65,536
lineage links**, **4,096 requirements and assays**, **65,536 QC records and
observations total**, **4,096 observations per subject**, **128 schedule
assessments**, **1,000,000 required combinations**, **1,000,000 candidate
scopes**, **1,000,000 typed graph-work units**, **20,000 blocking reasons**, and
**512 retained gaps per domain** with total counts/truncation retained.

Composer plant candidate scopes and selector occurrences are each capped at
**1,000,000**; selector/gap work is capped at **8,000,000** and precharged before
filtering. Existing composer request/source/aggregate/output ceilings remain
**4,000,000/64,000,000/128,000,000/32,000,000 bytes**, with **16 reports**,
**32 claims**, **64 requirements per claim**, **256 total requirements and IDs
per selector array**, JSON nesting **128**, and **120 source pairs**. Output-size
ceilings include the trailing newline.

Native validation, accounting, revalidation, and bounded encoding finish before
exclusive no-clobber output creation. Composition finishes validation/encoding
before its same-directory temporary file, flush/fsync, and exclusive hard link.
Replay requires fresh paths and byte-identical output; reusing an output path
must fail closed while preserving original bytes.

### Observed focused verification, exact pins, and release boundary

Native independent semantic/security/release signoff is **GO with 116/116
tests**. Plant ledger independent functional audit is **GO with 17/17 tests**.
The complete focused cross-model ledger suite passed **134/134 tests**, and Ruff
checks on the changed implementation/test files passed. Different-hash-seed native/composed
double replays were byte-identical, stdout/file bytes matched, and no-clobber was
preserved. The adversarial record reports **874/874 transition deletions
blocked** and **789/789 scope-role deletions blocked**. All **19 prior artifact/
request pins** and all **7 prior composed output pins** are preserved.

Exact Wave 24 pins are:

- native artifact `examples/cross_model_safety_ledger/plant_regeneration_generational_empirical.json`:
  **93,721 bytes**, SHA-256
  `4e32df7f1961486cd31f10645dfded6489cf8cb4c30cae8cec65ce6c64495f02`;
- request `examples/cross_model_safety_ledger/request_plant_regeneration_generational.json`:
  **2,928 bytes**, SHA-256
  `e4fda03e5a002f94a218e65831c76410d1798b161a7338f43c05f58cf2f88927`; and
- deterministic composed output: **205,019 bytes**, SHA-256
  `56dfa42fb950f968b7dc4fb8069b941c867088620b7fe1752918e75eeb15c0ea`.

No hash of the synthetic input demo is used as a replay pin. Focused commands
are `PYTHONPATH=src python3 -B -m unittest
tests.test_plant_regeneration_generational_empirical -v` and
`PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v`.
After final remediation, `uvx ruff check src tests scripts` passed. Full
discovery reported **1,209 tests OK in 1167.041s**, including native **116/116**,
plant ledger **17/17**, and full ledger **134/134**. `verify_hub.py` reported
**1,209 tests OK in 1152.387s**, with **20 receipts**, **13 modalities**,
**2 vectors**, and **web bundle OK**. Independent `PYTHONHASHSEED=0/1` native and
composed replay was exact: stdout equaled file bytes, and no-clobber returned
exit 2 with empty stdout and unchanged destinations. All **19 prior artifact/
request hashes** and **7 prior composed hashes** remained unchanged under both
seeds, and no-plant outputs lacked plant vocabulary. `git diff --check` was
clean; the 21-path secrets review found only the descriptive `ANALYSIS_KIND`
false positive and no credentials. Evidence logs are
`/tmp/kilo/wave24-readonly-9YitH1sI/replay-summary.json`,
`unittest-full.stderr`, `verify-hub.stdout`, and `verify-hub.stderr` in that
directory.

The proposed checkpoint configuration is branch
`wave/plant-regeneration-generational-empirical-2026-12-19` (the current working
branch) with annotated tag
`checkpoint/wave24-plant-regeneration-generational-empirical-2026-12-19`.
**No checkpoint commit, annotated tag, or push has been created or performed;
the tag has not been created or pushed.** The external checkpoint manifest is
the publication and remote-state record. No biological validation, field or
environmental release, food/feed safety, human clinical claim, lifespan/
rejuvenation result, or intervention authorization is added.

## 2026-12-21 Wave 25 addendum — longevity/aging empirical accounting (agent-run)

Version `0.9.7` adds offline deterministic longevity/aging declared-record
accounting and its separate read-only safety-ledger adapter on branch
`wave/longevity-aging-empirical-2026-12-21`. The native guide is
[`docs/LONGEVITY_AGING_EMPIRICAL.md`](docs/LONGEVITY_AGING_EMPIRICAL.md), and the
adapter's selector/resource contract is in
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md). This is
agent-run research accounting only: no real measured dataset, wet-lab work,
owner independent source review, biological validation, or clinical result is
added.

### Implementation and scientific boundary

- `basehub assess-longevity-aging-evidence --dataset examples/longevity_aging_empirical_demo.json [--out <PATH>]`
  accepts `baseevidence-longevity-aging-empirical-input/1` and emits
  `baseevidence-longevity-aging-empirical/1` with analysis kind
  `offline_deterministic_longevity_aging_independent_unit_evidence_accounting`.
- `basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_longevity_aging.json [--out <PATH>]`
  consumes the exact-byte native artifact and privately revalidates it exactly
  once per source. It invokes no public assessor, simulator, or calibrator.
- The five native domains are
  `longevity_aging_empirical.full_survival_and_lifespan`,
  `longevity_aging_empirical.longitudinal_healthspan_and_frailty`,
  `longevity_aging_empirical.challenge_specific_resilience_and_recovery`,
  `longevity_aging_empirical.late_life_pathology_and_cause_of_death`, and
  `longevity_aging_empirical.post_withdrawal_durability_with_survival_and_pathology`.
  Independent people/animals, exact allocation and terminal/risk conservation,
  direct native function/frailty, challenge-specific recovery, late-life
  pathology/cause, and post-withdrawal survival/pathology mirrors remain
  separate. No pooled survival/frailty model, age conversion, progeroid-to-
  ordinary-aging transfer, non-mammalian/mammalian transfer, animal-to-human
  transfer, composite longevity score, or evidence import occurs.

The ledger has exactly 30 selector families: independent organism/allocation;
survival/risk/terminal; requirement/assay/QC/observation/challenge; pathology/
organ/disease/cause/frailty; assay/necropsy batch; and six withdrawal mirror
families. Every nonempty selector kind must co-occur in one native occurrence
before qualifying occurrences are unioned and deduplicated for requested-ID
coverage. Shared IDs, QC-only records, unobserved backfills, comparator/survivor
substitution, and cross-record/source/phase joins cannot satisfy coverage.

The committed native example and composed request are visibly **SYNTHETIC
TEST-ONLY**, empty/failing research controls. Native core domains are
`not_assessed`; composed research is `blocked_missing/false`, and biological/
clinical is `blocked_biological_or_clinical_nonclaim/false`. Maximum positive
research status is only `eligible_for_scoped_human_review`. No survival benefit,
lifespan/healthspan extension, rejuvenation, ordinary-aging reversal, resilience
or recovery benefit, safety, efficacy, clinical readiness, or intervention
authorization follows.

### Independent audit, replay, and resource review record

Native independent semantic/security review is **GO after remediation**, with
**49/49 native tests**. Ledger independent semantic/security review is **GO
after two-phase preflight and deterministic replay remediation**, with **19/19
longevity ledger tests** and **153/153 tests** in the complete focused
`tests.test_cross_model_safety_ledger` suite. The ledger remediation separately
preflights aggregate candidate scopes and nested adapter status/work/serialized
lower bounds before occurrence, context, status, or domain materialization.
Exact deduplicated nested identifier/backfill plans are reused for charging and
rechecked during materialization; oversized valid sources and multi-source
aggregates fail before output construction.

Deterministic valid and invalid nonempty shared-challenge reports replay
byte-exactly under `PYTHONHASHSEED=0`, `PYTHONHASHSEED=1`, and `PYTHONHASHSEED=42`. Committed-request stdout
and file bytes match; existing, racing, and dangling-symlink destinations remain
unclobbered. All **21 legacy artifact/request pins plus 8 legacy composed pins**
remain unchanged. The inventory is now **23 artifact/request pins plus 9
composed pins**. No-longevity composition preserves exact bytes and vocabulary.

Exact Wave 25 pins are:

- native artifact `examples/cross_model_safety_ledger/longevity_aging_empirical.json`:
  **33,160 bytes**, SHA-256
  `c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2`;
- request `examples/cross_model_safety_ledger/request_longevity_aging.json`:
  **2,169 bytes**, SHA-256
  `e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde`; and
- deterministic composed request stdout, with no composed output file committed:
  **129,002 bytes**, SHA-256
  `81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d`.

The focused commands are `PYTHONPATH=src python3 -B -m unittest
tests.test_longevity_aging_empirical -v` and `PYTHONPATH=src python3 -B -m
unittest tests.test_cross_model_safety_ledger -v`. These counts and replay
results are focused evidence, not repository-wide verification.

### Final Wave 25 post-remediation verification — GO

**FINAL TREE VERIFIED AFTER THE LATE-LIFE LOWER-BOUND REMEDIATION.**

- `uvx ruff check src tests scripts`: **PASS** (wall **1.441s**).
- `PYTHONPATH=src python3 -B -m unittest discover -s tests -v`: **1,277 tests OK** (test **931.370s**; wall **933.637s**).
- `python3 -B scripts/verify_hub.py`: **1,277 tests OK**, `tests_ok:true` (test **893.074s**; wall **895.612s**); **13 modalities**, **20 receipts**, **2 vectors**, and **web bundle OK**.
- Focused results: **49/49 native tests**, **19/19 longevity ledger tests**, and **153/153 full ledger tests**.
- Independent CLI replay under `PYTHONHASHSEED=0`, `1`, and `42`: stdout equaled file bytes and outputs were cross-seed exact. Native artifact `examples/cross_model_safety_ledger/longevity_aging_empirical.json` is **33,160 bytes**, SHA-256 `c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2`; request `examples/cross_model_safety_ledger/request_longevity_aging.json` is **2,169 bytes**, SHA-256 `e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde`; deterministic composed output is **129,002 bytes**, SHA-256 `81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d`. No-clobber returned **exit 2** with **zero stdout** and an unchanged destination.
- All **21 legacy artifact/request pins plus 8 legacy composed pins** are unchanged; current inventory is **23 artifact/request pins plus 9 composed pins**. No-longevity exact bytes and vocabulary are preserved.
- `git diff --check` is clean, with **160 local link targets and 0 missing** and **0 whitespace issues**. The secrets scan had only descriptive `ANALYSIS_KIND` and `PREFIX` false positives; **no credentials** were found.
- Logs: `/tmp/kilo/wave25-final-readonly-XUiygx` and `/tmp/kilo/wave25-final-readonly-XUiygx/replay-p49hhwp2`.
- Final release-candidate re-audit is **GO after the inclusive D4/D5 late-life lower-bound fix**, with **49 native tests** and **5/5 targeted closure probes**.

The proposed checkpoint remains **not created or pushed** until the publication step; it is **not complete**.

## 2026-12-22 Wave 26 addendum — cutaneous regenerative-repair empirical accounting (agent-run)

Version `0.9.8` adds offline deterministic cutaneous regenerative-repair
declared-record accounting and its separate read-only safety-ledger adapter on
branch `wave/regenerative-repair-empirical-2026-12-21`. The native guide is
[`docs/REGENERATIVE_REPAIR_EMPIRICAL.md`](docs/REGENERATIVE_REPAIR_EMPIRICAL.md),
and the adapter's selector/resource contract is in
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md). This is
agent-run research accounting only: no real measured dataset, wet-lab work, owner
independent source review, biological validation, or clinical result is added.
No commit, tag, push, `main` update, or sibling-repository edit is performed.

### Implementation and scientific boundary

- `basehub assess-regenerative-repair-evidence --dataset examples/regenerative_repair_empirical_demo.json [--out <PATH>]`
  accepts `baseevidence-regenerative-repair-empirical-input/1` and emits
  `baseevidence-regenerative-repair-empirical/1` with analysis kind
  `offline_deterministic_regenerative_repair_independent_unit_evidence_accounting`
  and scope key `regenerative_repair_empirical`.
- `basehub compose-safety-evidence-ledger --request examples/regenerative_repair_empirical_ledger_demo.json [--out <PATH>]`
  consumes the exact-byte native artifact and privately revalidates it through
  native `_validate_emitted_report` exactly once per source. It invokes no public
  assessor, simulator, or calibrator.
- The seven native domains are D1
  `regenerative_repair_empirical.macroscopic_wound_closure_and_epithelial_coverage`,
  D2 `regenerative_repair_empirical.reepithelialization_and_tissue_architecture`,
  D3 `regenerative_repair_empirical.appendage_neogenesis_and_patterning`, D4
  `regenerative_repair_empirical.vascular_and_neural_integration`, D5
  `regenerative_repair_empirical.tissue_specific_function_and_mechanical_competence`,
  D6 `regenerative_repair_empirical.scar_fibrosis_contracture_and_adverse_remodeling`,
  and D7
  `regenerative_repair_empirical.post_withdrawal_repair_durability_and_reinjury_response`.
  Independent organisms/components, allocation, nested sites, missing/null vs
  measured zero, analysis-set statuses, observational/interventional design
  separation, support/withdrawal/implant lifecycle, direct function/mechanical
  competence, adverse full denominators, same-context mirrors, and post-withdrawal/
  reinjury durability remain separate. Ex-vivo constructs/organoids and
  noncutaneous periodontal/limb/organ targets are ineligible for native in-vivo
  gates. No pooled effect, composite regeneration score, safety/benefit model, or
  cross-species/animal-to-human transfer occurs.

The ledger has exactly 73 selectors: 11 source-level population/design/tissue/
intervention selectors bound uniformly to every occurrence of the domain, plus 62
occurrence-level selectors. Every nonempty selector must co-occur in one native
observation, adverse-record, or terminal-disposition occurrence before qualifying
occurrences are unioned and deduplicated for requested-ID coverage. Same-context
mirrors bind arm/stratum/cohort or organism/wound-site scope and time horizon;
terminal mirrors never import a domain-global union. Raw lifecycle registries are
preflighted before native validation/planning, per-source category caps fail before
status materialization, and exact source/full-report serialization projection is
checked against the 32,000,000-byte composed-output ceiling before coverage
expansion and again during encoding.

The committed native example and composed request are visibly **SYNTHETIC
TEST-ONLY**, empty/failing research controls. Native core domains are
`not_assessed`; composed research is `blocked_missing/false`, and biological/
clinical is `blocked_biological_or_clinical_nonclaim/false`. Complete animal,
observational-human, and interventional-human fixtures exist only as invented
TEST-ONLY tests, not committed datasets or results. Maximum positive research
status is only `eligible_for_scoped_human_review` (research evidence completeness,
never biological/clinical readiness, efficacy, safety, cosmetic benefit,
regeneration proof, human translation, or intervention authorization). No ARRIVE
2.0, SYRCLE, or WRAHPS certification or biological validation follows.

### Independent audit, replay, and resource review record

All five independent closures are **GO**: native scientific
`ses_d666b06d9ffeNF59jo4VoCD1rD`, native semantic
`ses_d666b4d8dffetRbt6NELPUUzd7`, native security
`ses_d666b2de1ffe0YrWvOWoSCgjD0`, ledger semantic
`ses_d63ccfa24ffeEUZDWXjzPfgLOY` (final after remediation), and ledger security
`ses_d63cd3f80ffepROJuXt9XXk3Pi` (final after remediation). Native tests pass
**83/83**, Wave 26 ledger tests **26/26**, and the existing complete focused ledger
suite **153/153**. Canonical strict-finite output, stdout/file equality, recursive
reordering/hash-seed replay, exclusive no-clobber/race/dangling-symlink handling,
and malformed-input clean exit-2 no-partial-stdout behavior are covered.

All **23 pre-Wave26 artifact/request pins plus 9 pre-Wave26 composed pins** remain
unchanged. The current inventory is **25 artifact/request pins plus 10 composed
pins**. No-regenerative composition preserves exact legacy bytes and contains no
regenerative-repair vocabulary.

Exact Wave 26 demo pins are:

- native artifact `examples/cross_model_safety_ledger/regenerative_repair_empirical.json`:
  **59,541 bytes**, SHA-256
  `b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4`;
- request `examples/regenerative_repair_empirical_ledger_demo.json`: **2,795
  bytes**, SHA-256
  `d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a`; and
- deterministic composed request stdout, with no composed output file committed:
  **277,957 bytes**, SHA-256
  `d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e`.

Complete TEST-ONLY fixture replay references (invented tests, not committed
biological examples; composed outputs are generated in tests):

- animal: artifact **3,416,870 bytes** SHA-256
  `556115510e3f88f4f5a4711995a3011d6c603cdf5ebf756c50ee5997e346acd2`;
  composed **29,724,204 bytes** SHA-256
  `ecda573def01da98c4776d3fdb0c5f5ab199dee11fd8a88c097efd67243713b4`;
- observational human: artifact **3,156,612 bytes** SHA-256
  `2412799e928a866a2b1bb603cdb7248eef7296d0cfef5d959ef352c4424e3ad8`;
  composed **25,158,548 bytes** SHA-256
  `70e6879df46a852948d0d3b4dbf6d5b6bd868150d1f6bdcce1c29b718374075b`;
- interventional human: artifact **3,156,617 bytes** SHA-256
  `07bec86e2d7f90a1d94d2cf8011de7c71484447323bfee7714e0a2f319a86120`;
  composed **25,162,253 bytes** SHA-256
  `eef349e786665d30cf01acb57c296ff439ed62aa62f28989f3bb907276209656`.

No large generated complete report is committed. The focused commands are
`PYTHONPATH=src python3 -B -m unittest tests.test_regenerative_repair_empirical -v`,
`PYTHONPATH=src python3 -B -m unittest tests.test_wave26_regenerative_repair_ledger -v`,
and `PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v`.

### Final Wave 26 post-remediation verification — GO

**FINAL TREE VERIFIED AFTER ALL WAVE26 REMEDIATION ROUNDS.**

- `uvx ruff check src tests scripts`: **PASS**.
- Focused suites: **83/83 native tests** (38.670s), **26/26 Wave 26 ledger tests** (83.228s), and **153/153 existing full ledger tests** (289.314s).
- `python3 -B scripts/verify_hub.py`: **1,386 tests OK**, `tests_ok:true` (test **1636.709s**; wall **1641.392s**); **13 modalities**, **20 receipts**, **2 vectors**, and **web bundle OK**.
- `PYTHONPATH=src python3 -B -m baseevidence.cli --version`: `baseevidence 0.9.8`; `baseevidence.__version__` is `0.9.8`.
- Demo replay verified independently: native artifact **59,541 bytes**, SHA-256 `b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4`; request **2,795 bytes**, SHA-256 `d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a`; composed stdout **277,957 bytes**, SHA-256 `d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e`.
- Focused suites verify exclusive no-clobber, stdout/file equality, cross-seed/reorder replay, exact projection/caps, and clean exit-2 malformed-input no-partial-stdout behavior. All **23 pre-Wave26 artifact/request pins plus 9 pre-Wave26 composed pins** remain byte-exact; current inventory is **25 plus 10**.
- `git diff --check`: clean; changed-documentation local links: **0 missing**.
- Logs: `/tmp/kilo/wave26-docs-rc/` (`test_regenerative_repair_empirical.log`, `test_wave26_regenerative_repair_ledger.log`, `test_cross_model_safety_ledger.log`, `verify-hub.stdout`, `verify-hub.stderr`, `verify-hub.time`).

The proposed Wave 26 checkpoint remains **not created or pushed** until the
publication step; proposed branch
`wave/regenerative-repair-empirical-2026-12-21`, annotated tag
`checkpoint/wave26-regenerative-repair-empirical-2026-12-21`, and external manifest
`/workspace/checkpoint-manifest-base-editing-hub-wave26-regenerative-repair-empirical-2026-12-21.json`.
Publication, remote-state evidence, and any checkpoint decision remain with the
verification and checkpoint agents. This Wave 26 work adds agent-run research
accounting only: no real measured dataset, wet-lab work, owner independent source
review, biological validation, clinical/translational result, or reporting-guideline
certification.

## 2026-12-23 Wave 27 addendum — combination-interaction empirical accounting (agent-run)

Version `0.9.9` adds offline deterministic two-component combination-interaction
declared-record accounting and its separate read-only safety-ledger adapter on
the existing branch `wave/combination-interaction-empirical-2026-12-22`. The
native guide is
[`docs/COMBINATION_INTERACTION_EMPIRICAL.md`](docs/COMBINATION_INTERACTION_EMPIRICAL.md),
and the adapter's selector/resource contract is in
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md). This is
agent-run research accounting only: no real measured dataset, wet-lab work, owner
independent source review, biological validation, or clinical result is added.

### Implementation and scientific boundary

- `basehub assess-combination-interaction-evidence --dataset JSON [--out PATH]`
  accepts `baseevidence-combination-interaction-empirical-input/1` and emits
  `baseevidence-combination-interaction-empirical/1` with analysis kind
  `offline_deterministic_combination_interaction_independent_unit_evidence_accounting`
  and scope key `combination_interaction_empirical`.
- `basehub compose-safety-evidence-ledger --request examples/combination_interaction_empirical_ledger_demo.json [--out PATH]`
  consumes the exact-byte native artifact and privately revalidates it through
  native `_validate_emitted_report` exactly once per source. It invokes no public
  assessor, simulator, or calibrator.
- The five ordered noncompensating native domains are D1
  `combination_interaction_empirical.component_resolved_design_allocation_and_exposure_attribution`,
  D2 `combination_interaction_empirical.component_specific_pharmacology_and_overlap_exposure`,
  D3 `combination_interaction_empirical.genomic_instability_clonal_expansion_and_neoplasia`,
  D4 `combination_interaction_empirical.multi_system_adverse_outcomes_and_functional_harm`,
  and D5
  `combination_interaction_empirical.post_cessation_resolution_rechallenge_and_late_onset_surveillance`.
  Exactly two components keep component-member contexts distinct from exact
  A/B/AB/control regimen contexts. Animal, human observational, and human
  interventional designs remain separate; independent units, allocation and
  terminal conservation, typed claim targets and contrast support,
  first-coexposure/initiation-order clocks, persistent editor/vector/edit/
  downstream states, and unexpected/competing-terminal records retained without
  scheduled-coverage substitution remain distinct. Unknown/null, below-LOD/LOQ
  bounds, observed zero, negative values, and adverse outcomes retain separate
  semantics; no pooling, effect estimation, PK fit, DDI score, interaction/
  synergy model, composite score, or cross-species/animal-to-human transfer
  occurs.
- The maximum positive claim is exactly `eligible_for_scoped_human_review`:
  research evidence completeness eligible for scoped human review only. No
  biological, clinical, safety, efficacy, interaction, synergy/additivity/
  antagonism, DDI, PK, readiness, or treatment-recommendation claim is made; all
  such flags stay false. The current in-tree examples are visibly **SYNTHETIC
  TEST-ONLY**, empty, failing, and nonbiological; complete measured-looking
  fixtures exist only as invented tests, not datasets or results.
- Exa-assisted source discovery reviewed **135 sources across three focused
  research passes**. The contract grounds claims in the primary FDA/EMA/ICH and
  peer-reviewed methodology sources listed in the native guide, not search-result
  authority or owner review.

### Ledger, replay, and resource review record

The ledger has exactly 61 selectors (7 source-level) with whole-occurrence
conjunction before deduplicated union, exact source-digest namespacing, one
private native validation per source, strict symbolic size/Unicode/Decimal
parity, constructor-free exact/minus-one cap checks, distinct complete aggregate
caps, and exact projection counts. Mixed legacy plus combination replay is
byte-exact under reorder. A native-valid `rechallenge=None` input is blocked at
D5 with `rechallenge_not_declared` without crashing. All readiness flags remain
false; biological/clinical claims remain `blocked_biological_or_clinical_nonclaim`.

Focused observed results are **41/41 native tests**, **21/21 Wave 27 ledger
tests**, **153/153 existing `tests.test_cross_model_safety_ledger` tests**, and
focused Ruff clean. Independent native semantic/security/documentation audits
are **GO**; the independent ledger semantic/resource audit is **GO**. All **25
pre-Wave27 artifact/request pins plus 10 pre-Wave27 composed pins** remain
unchanged; the current inventory is **27 artifact/request pins plus 11 composed
pins**.

Exact Wave 27 pins are:

- native demo input `examples/combination_interaction_empirical_demo.json`:
  **10,697 bytes**, SHA-256
  `af2aeb57c78d624a1522663dff53fa39f6993f24825d541d693d79bb6db36b91`;
- native artifact `examples/cross_model_safety_ledger/combination_interaction_empirical.json`:
  **41,063 bytes**, SHA-256
  `12556494ef0eb42fb1c12c9ea1a6538913aa9ccba58c24a1f022dddd7d9c553f`;
- ledger request `examples/combination_interaction_empirical_ledger_demo.json`:
  **2,503 bytes**, SHA-256
  `1be424167c6d04b8392611ee229c772c1bb87b159d3309a420d6ea0004af7652`;
  and
- deterministic composed request stdout, with no composed output file committed:
  **202,334 bytes**, SHA-256
  `804a8cb14541f27081dddf96384ebd677d64723bbbdba45e4b208d32c3b4d344`.

The focused commands are `PYTHONPATH=src python3 -B -m unittest
tests.test_combination_interaction_empirical -v`, `PYTHONPATH=src python3 -B -m
unittest tests.test_wave27_combination_interaction_ledger -v`, and
`PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v`.
These counts and replay results are focused evidence, not repository-wide
verification.

### Final verification status and checkpoint configuration

**Final verification — GO.** Evidence is under
`/tmp/kilo/wave27-final-verification/`: full discovery **1,448 tests OK** in
**1393.389s** (`02-unittest-full.log`); `scripts/verify_hub.py` **1,448 tests
OK** in **1397.779s** with **13 modalities**, **20 receipts**, **2 vectors**,
`tests_ok=true`, and `web_bundle_status=ok` (`03-verify-hub-full.log`);
stable-copy Ruff reports `All checks passed`. Focused suites remain native
**41/41**, Wave 27 ledger **21/21**, and existing ledger **153/153**.
Independent replay **PASS run_count=8** with different `PYTHONHASHSEED` and
recursive reorder byte-identical and stdout matching `--out`; CLI edge probe
**PASS 10/10 checks across 12 records** (existing, race, dangling, malformed
refusal exit 2 + empty stdout, no clobber, nested stdout==file); resource probes
passed at exact/minus-one boundaries (composed **202,334/202,333**, strict
adapter **15,310,341/15,310,340**), and `rechallenge=None` is deterministically
blocked across seeds 0/1/42. All **25/25 artifact/request** and **10/10
composed** legacy pins are unchanged with no legacy new-vocabulary leakage.
Package `0.9.9` sdist/wheel built and inspected; install/import/help/native/
composed smoke passed Python 3.12.3 and 3.15.2 (native **41,063** bytes SHA-256
`12556494...`; composed **202,334** bytes SHA-256 `804a8cb1...`; stdout==file);
the setuptools `project.license` deprecation is a nonfatal historical packaging
warning. Scoped `git diff --check` is clean, **187** local links have **0**
missing, secret hits were reviewed as descriptive false positives, **16**
intended paths changed, and `main`/`origin/main` remain
`4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`. Final documentation wording/
claim-surface audits and independent native/ledger semantic/resource/
implementation audits are **GO**.

**Checkpoint configuration for publication:**
`checkpoint/wave27-combination-interaction-empirical-2026-12-23` on existing
branch `wave/combination-interaction-empirical-2026-12-22`. Publication refs are
recorded in the external checkpoint manifests. The `origin/main` baseline remains
`4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`. This Wave 27 work adds agent-run
research accounting only: no real measured dataset, wet-lab work, owner
independent source review, biological validation, or clinical/translational
result.

## 2026-12-24 Wave 28 release — genomic-instability/oncogenic empirical accounting (agent-run; review-remediation verification GO at code HEAD `2fc4300`; planned checkpoint designation `checkpoint/wave28-review-remediation-2026-12-24`)

### Scope, version, and non-claims

Version **`0.10.0`** adds the offline native
`basehub assess-genomic-instability-oncogenic-evidence --dataset JSON [--out PATH]`
assessor and its separate exact-byte safety-ledger integration on branch
`wave/genomic-instability-oncogenic-empirical-2026-12-23`. The native guide is
[`docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md`](docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md),
and the adapter contract is in
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
This review-remediation documentation record edits only the native guide,
ledger guide, `README.md`, `NEXT.md`, `REPORT.md`, and
`applications/regenerative-medicine-and-aging.md`; package version remains
`0.10.0`. The original Wave 28 checkpoint manifest remains historical; a
distinct remediation manifest will be written at publication. Publication refs
are recorded in the external checkpoint manifests.

`assess-genomic-instability-oncogenic-evidence` accepts
`baseevidence-genomic-instability-oncogenic-empirical-input/1`, emits
`baseevidence-genomic-instability-oncogenic-empirical/1`, records analysis kind
`offline_deterministic_genomic_instability_somatic_mutation_oncogenic_independent_unit_evidence_accounting`,
and uses scope key `genomic_instability_oncogenic_empirical`. The six ordered
noncompensating domains are D1 exposure/persistence/baseline and independent-unit
denominator; D2 chromosomal/structural instability; D3 somatic sequence mutation
and off-target editing; D4 clonal selection/expansion; D5 pathology-confirmed
neoplasia and tissue incidence; and D6 post-cessation latency and late
surveillance.

One versioned index exposure is tracked, including multiplex and ex-vivo
modified-cell recipient boundaries. Human observational, human interventional,
and animal branches stay separate. Baseline/incident, lesion class/origin, assay
callability/scope/LOD/reference/genome-build, VAF versus CCF, clone identity,
versioned pathology taxonomy/review, organ/organism incidence, multi-organ mixed
outcomes, persistence/cessation, and late risk-set denominators fail closed.
Independent units/clusters and denominator conservation are enforced; two
independent units/components are a completeness floor, not power. Missing,
unknown, bounded, synthetic, derived, model, proxy, QC-only, and inferred states
remain distinct and visible. All six core domains are required and an all-N/A,
empty, or inventory-only input cannot pass. No universal 15-year, nine-organ,
sham, necropsy, masked-review, hazard-model, or WGS requirement is imposed.

The maximum positive claim is exactly `eligible_for_scoped_human_review`
(research evidence completeness eligible for scoped human review only); a
blocked report records `maximum_positive_claim: "none"`. No mutation rate,
effect estimate, risk score, causal attribution, oncogenic-safety conclusion,
biological/clinical efficacy, safety, readiness, or treatment claim is made; all
such flags remain false. Positive measured mutation, clone, or neoplasia
findings are complete measured evidence, not risk or safety conclusions. The
committed demo and ledger request are visibly **SYNTHETIC TEST-ONLY**, empty,
failing controls; complete animal, observational-human, and interventional-human
fixtures exist only as invented TEST-ONLY tests, not datasets or biological
results. Provenance is inventoried, not authenticated.

Three delegated Exa research passes reviewed **477 returned search results** with
direct primary-source follow-up. The native guide contains a selective
primary-source table whose citations motivate gates only and do not establish a
universal assay/follow-up design, software validation, or biological validation.

### Ledger and focused verification record

The Wave 28 adapter uses 100 exact selectors (16 source-level), whole-occurrence
conjunction including locus/region selectors and the derived arm-level
`late_unit_risk_bucket_status_ids` selector distinct from observation
`late_unit_risk_status_ids`, exact source-digest namespacing,
one private native validation per source with no public assessor invocation, no
cross-unit/arm/stratum/tissue/assay/time/clone/lesion/pathology/terminal/source
stitching, missing/QC-only/context-only backfill, state visibility, source and
aggregate preflight with symbolic sizing, exact output projection, no-clobber
publication, replay, and legacy vocabulary isolation. The native assessor uses a
strict bounded parser, exact Decimal arithmetic, resource caps,
private revalidation, and atomic no-clobber CLI publication.

Current review-remediation closure is at verified code HEAD
`2fc43001891c563dddb6e58b863e4d6be678947c`; closure commits include
`bf3df2332ecb70cc82288bde757e2c46e61fa852`,
`09a4e627da194431d00b704ac5dc18c62b6f0ac2`,
`b4f0e6f37e278195f0d8088dd438a5a04707fde4`, and
`2fc43001891c563dddb6e58b863e4d6be678947c`. All six reviewer perspectives
completed targeted re-review; correctness, security, reliability, architecture,
quality, and simplicity have no remaining material findings at current code
HEAD. Remediation substance: iterative 128-level raw JSON scanner with
first-token provisional node/string budgets and named states; bounded
errors/diagnostics and streaming diagnostic collectors; indexed D1/D6
consistency checks; cached native_report/document/source/scope/full-pin
binding; complete identifier-cache shape validation and streaming expected/actual
digests only at materialization; centralized resource/selector registries; and
shared native publication retained only for regenerative/combination/genomic.
The 100 exact selectors and 16 source-level selectors remain unchanged; empty
canonical selector round trips remain supported and nonempty unsupported values
reject. Final evidence and counts are recorded under
`/tmp/kilo/wave28-review-remediation/final-2fc43001/` in the review-remediation
verification section below.

Legacy preservation: all **27 pre-Wave28 artifact/request pins** and **11
pre-Wave28 composed pins** remain byte-exact. Current inventory is **29
artifact/request pins** (25 pre-Wave27 + 2 Wave27 + 2 Wave28) and **12 composed
pins** (10 pre-Wave27 + 1 Wave27 + 1 Wave28). Exact Wave 28 pins:

- native demo input `examples/genomic_instability_oncogenic_empirical_demo.json`:
  **11,250 bytes**, SHA-256
  `a3b20feebec186a22406e2e2e391611b75386230243a5bce25859455ccaecac0`;
- native artifact `examples/cross_model_safety_ledger/genomic_instability_oncogenic_empirical.json`:
  **43,279 bytes**, SHA-256
  `b680d4366f73bb87e761e518639be8a211049ad67419efeb310c595e6708c5d1`;
- ledger request `examples/genomic_instability_oncogenic_empirical_ledger_demo.json`:
  **2,722 bytes**, SHA-256
  `c2eaabc53ab660038f46d0d1f3737fec38a3a805034b988a07cdcc012f3e04b0`;
- deterministic composed request stdout, no composed file committed: **322,224
  bytes**, SHA-256
  `8bfdc34f183beaab821a6d24613b2f1d51c22b2603c4249d2157ae00092d4109`.

Focused commands are:

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_genomic_instability_oncogenic_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_wave28_genomic_instability_oncogenic_ledger -v
PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v
PYTHONPATH=src python3 -B -m unittest tests.test_wave27_combination_interaction_ledger -v
PYTHONPATH=src python3 -B -m unittest tests.test_regenerative_repair_empirical -v
PYTHONPATH=src python3 -B -m unittest tests.test_combination_interaction_empirical -v
uvx ruff check --no-cache src tests scripts
```

Scoped checks after documentation/version edits are recorded in the handoff:
`git diff --check` clean, changed-documentation local links resolve with **0
missing**, and version surfaces (`pyproject.toml`, `baseevidence.__version__`,
`baseevidence --version`) agree on `0.10.0`.

### Review-remediation final verification — GO; checkpoint designation

Final code evidence is under `/tmp/kilo/wave28-review-remediation/final-2fc43001/`.
`full/11-summary.json` and logs record full `unittest discover` at **1,583 tests
OK** (1,425.701s) and `scripts/verify_hub.py` at **1,583 tests OK** (1,426.620s),
with **20 receipts**, **13 modalities**, **2 vectors**, and
`web_bundle_status=ok`. Static AST counts **1,573 test methods across 65 files**;
loader/execution is 1,583 because the 5-method publication mixin is inherited by
three concrete classes (+10). Ruff `0.17.2` (CI-pinned) and `0.17.8` are clean
on `src tests`; `git diff --check` and the worktree are clean.
`release/verification-summary.json` and source/replay/package/runtime summaries
record seeds 0/1 native and composed `stdout == file` and cross-seed exact;
no-clobber exit 2 preserves sentinel/temp state, and nonregular or
missing-parent-blocked destinations fail closed. All **29 artifact/request pins**
and **12 composed pins** pass; canonical pins remain unchanged (listed below).
The final focused gate is **325 tests**: native **84/84**, Wave 28 ledger
**35/35**, shared ledger **159/159**, Wave 27 ledger **21/21**, and Wave 26
ledger **26/26**.

Offline wheel (**1,028,667 bytes**, SHA-256
`84e5dcd623c05bb6dc592f2abe01f40937044442024954fedd2fb942fd390cd5`) and sdist
(**1,653,482 bytes**, SHA-256
`a01a72596b0abc07e27989f4945f1360eb1425560f79a415ca6bab3c314742a0`) at version
`0.10.0` passed isolated runtime on wheel Python **3.12.3** and **3.15.2** and
sdist Python **3.12.3**, with all imports installed-only and native/composed pins
exact. These package hashes were built from code commit
`2fc43001891c563dddb6e58b863e4d6be678947c` and do not cover the later
documentation commit. Secrets scans found no credentials: 32 high-entropy
assignments were manually classified as public scientific/descriptive constants;
provider-pattern and large-file scans were clean, with deliberate dummy fixtures
documented. Maximum claim remains exactly `eligible_for_scoped_human_review`
(research completeness only), with no wet-lab validation,
mutation-rate/effect/risk scoring, causal attribution,
oncogenic/biological/clinical safety/efficacy/readiness, or human-translation
claim.

**Checkpoint designation for the documentation commit:**
`checkpoint/wave28-review-remediation-2026-12-24` on existing branch
`wave/genomic-instability-oncogenic-empirical-2026-12-23`. This is the planned
checkpoint designation/release record for publication, not evidence the tag has
already been pushed. The original Wave 28 checkpoint manifest remains
historical; a distinct remediation manifest will be written at publication. The
`origin/main` baseline remains
`4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`. Full native/ledger contract details
are in
[`docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md`](docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md)
and [`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
This Wave 28 work adds agent-run research accounting only: no real measured
dataset, wet-lab work, owner independent source review, biological validation, or
clinical result.

## 2026-12-26 Wave 29 release — delivery-cell coverage empirical accounting and ledger integration (agent-run; verified code HEAD `48d8994`)

### Scope, version, and non-claims

Version **`0.11.0`** adds the offline native
`basehub assess-delivery-coverage-evidence --dataset JSON [--out PATH]` contract
and its separate exact-byte safety-ledger integration on existing branch
`wave/delivery-cell-coverage-empirical-2026-12-25`. The native guide is
[`docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md`](docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md),
and the adapter contract is documented in
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
This documentation-only commit edits the new native guide, the ledger guide,
`README.md`, `NEXT.md`, `REPORT.md`, and four application guides
(`applications/regenerative-medicine-and-aging.md`,
`applications/iris-color-change.md`,
`applications/balding-and-hair-follicles.md`, and
`applications/artificial-wombs-and-ivf.md`); source, tests, examples, and the
web bundle are unchanged. Verified code HEAD before the documentation commit is
`48d8994e38073f6bc5d954c55a47a2c5909dec47`.

`assess-delivery-coverage-evidence` accepts
`baseevidence-delivery-coverage-empirical-input/1`, emits
`baseevidence-delivery-coverage-empirical/1`, records analysis kind
`offline_deterministic_delivery_cell_coverage_independent_unit_evidence_accounting`,
and uses scope key `delivery_cell_coverage_empirical`. The six ordered
noncompensating domains are D1 target population/sampling-frame/scope binding;
D2 direct target-cell reach at primary time; D3 cell-resolved intended edit
among diploid reached cells; D4 exclusive intended-only target partition; D5
regional/spatial uniformity and mosaicism; and D6 longitudinal/redosing/
withdrawal/turnover coverage durability.

Animal in-vivo, human observational/interventional, and ex-vivo modified-cell
product branches stay separate; no plant/crop scope or cross-species transfer
is added in this wave; ex-vivo product and recipient chains are not
substitutable. Coverage and sampling rules fail closed: baseline ITT
denominators conserve enrolled/allocated/analyzed/excluded/unknown units; the
independent-unit/donor/lot clustering floor of two units and two connected
components is completeness, not power; below-LOD/LOQ bounds remain distinct
from observed zero; direct cell/nucleus genotype and validated-equivalent
methods are required while bulk NGS/VAF proxies cannot satisfy direct gates;
per-arm×stratum matched controls, exact regions/times, identity orthogonality,
unresolved-region blocking, constant longitudinal target denominators, ordered
clocks, common-completer attrition, and direct cell-coverage durability (not
editor/vector/allele persistence) are enforced. Multiplex currently fails
closed pending per-locus same-cell joint observations. Missing, unknown,
not_assessed, unevaluable, conflicting, not_applicable, synthetic, derived,
model, proxy, QC-only, and inferred states remain distinct; all-N/A, empty, and
inventory-only inputs cannot pass. No universal edit threshold, assay, region
count, cell count, or follow-up duration is imposed.

The maximum positive claim is exactly `eligible_for_scoped_human_review`:
research evidence completeness eligible for scoped human review only; a blocked
report records `maximum_positive_claim: "none"`. No efficacy, safety,
biological-validation, clinical-readiness, anti-aging, cosmetic-benefit,
human-translation, or commercialization claim is established; all claim and
readiness flags remain false. The committed demo and ledger request are visibly
**SYNTHETIC TEST-ONLY**, empty/failing controls; complete measured-looking
animal/human/ex-vivo fixtures exist only as invented TEST-ONLY tests. The
source-rationale table in the native guide motivates gates only and is not
software or biological validation.

### Ledger integration and closure

The Wave 29 adapter uses **103 exact selectors (28 source-level)** with
whole-occurrence conjunction before deduplicated union, exact source/scope/pin
binding, exact source-digest namespacing for derived context IDs, once-per-
source normal private native validation plus raw-source-byte-bound cached
revalidation, state/backfill visibility, resource/raw-counter recomputation,
symbolic preflight with a 512,000-byte margin, exact output projection,
no-clobber publication, and deterministic replay. Cached report/pin coherent
forgery, independent forgery, pin/report drift, malformed cached identifiers,
and occurrence-plan drift fail closed; exact raw pins accept whitespace/key-
order/pretty-printed/escaped-key variants when semantic JSON and raw bytes/hash
match. Mixed legacy plus Wave 29 replay is byte-exact and delivery-free
composition carries no delivery vocabulary.

Independent native and ledger adversarial reviews are GO after iterative
remediation. Closure includes D4 direct-genotype/genotype-resolving-assay
enforcement; D3/D4 allele-state, method-resolution-basis, and denominator
binding; D2 bound/null contradictions including comparator-only records; D5
unresolved-region exact-minimum/quantile/uniform rejection; D6 baseline-target
denominator and clock ordering; target-cell identity orthogonality; multiplex
fail-closed; ex-vivo product/recipient chains; and raw-source-byte-bound cached
plans that reject coherent report/pin forgery while recomputing resource/raw
counters.

### Checks, pins, and legacy preservation

Focused native **45/45 tests** (including the 5 inherited publication-
regression tests), Wave 29 ledger **21/21 tests**, and shared ledger **159/159
tests** all pass; Ruff is clean; all **31 artifact/request pins** and **13
composed pins** pass. All **29 pre-Wave29 artifact/request pins** and **12
pre-Wave29 composed pins** remain byte-exact. Exact Wave 29 pins:

- native input `examples/delivery_cell_coverage_empirical_demo.json`:
  **10,927 bytes**, SHA-256
  `a1077a48dbcff6cdfe884e66245b4eadbf537945d37e0949f27b2b89d98bc442`;
- native artifact `examples/cross_model_safety_ledger/delivery_cell_coverage_empirical.json`:
  **44,166 bytes**, SHA-256
  `3b5765c2d119609a03caa3c2ca7e649d5077b9aabf872dc5e898e7f5be1666da`;
- ledger request `examples/delivery_cell_coverage_empirical_ledger_demo.json`:
  **2,484 bytes**, SHA-256
  `cee852c8ac82f093d11841589c9a8de88b375d68f4c7db2c737c80dbbfc08315`;
- deterministic composed request stdout, no composed file committed: **368,454
  bytes**, SHA-256
  `213578128ea12a94bdc1165e3c38fdcbec3de60ef7a68e59aea075e0ba54d4ff`.

Changed-documentation local Markdown links resolve with **0 missing**;
`git diff --check` is clean; changed-document secret/provider-pattern scan is
clean; no push, tag, sibling manifest, or root manifest was created. The
`origin/main` baseline remains
`4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`. This Wave 29 work adds agent-run
research accounting only: no real measured dataset, wet-lab work, owner
independent source review, biological validation, or clinical result.
