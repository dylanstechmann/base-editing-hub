# Methods and evidence scope

The five cases were selected as contrasting primary precedents: CBE chemistry,
ABE chemistry, an RNA adverse-outcome assay, prime editing and an original
single-patient base-editing report. This is a focused selection, not a systematic
review or a claim of the latest complete clinical evidence.

A subsequent sixth card adds the 2021 primary progeria-model study. The assistant
accessed its official indexed abstract and retrieved exact-DOI Europe PMC core
metadata through Regen Workbench. [The new receipt](data/progeria_metadata_receipt.json)
identifies that real retrieval. Its molecular, vascular and survival rows retain
animal scope. A subsequent [full-text review](case-studies/PROGERIA_REVIEW.md) qualifies
the separate longevity and selected-necropsy cohort counts and adds structural
integration and adverse findings. Assay-specific genomic denominators and
endpoint hierarchy remain unresolved where stated. No delivery regimen or
editing design is supplied.

On 2026-10-09, the AI assistant accessed the primary publisher/PMC/PubMed
pages stated in each case and a bounded Europe PMC core metadata response
through Regen Workbench. The [metadata receipt](data/metadata_receipt.json)
identifies the actual retrieval and response SHA-256. Full source responses
and abstracts remain in ignored workbench literature/provenance storage; this
repository does not redistribute the source full texts. A metadata hash proves
which response was retrieved, not whether the case interpretation is correct.
The original NEJM page retrieval failed; its case is abstract-limited.

`change-class` applies a four-base lookup on the declared reference forward
strand. It labels complementary transitions with the same classical chemistry
class. It does not implement editor targeting or sequence optimization, and
does not evaluate mitochondrial or RNA editing platforms.

`correction-class` maps a declared pathogenic-to-corrected single-base
direction onto the same classical ABE/CBE conversion classes. Complementary
corrections share a direction; transversions are reported outside both
classes without selecting or designing alternative machinery; identical
bases declare no correction. Direction membership establishes no PAM,
window, bystander, efficiency, delivery or safety property.

On 2026-10-24 the [correction-direction scope note](CORRECTION_SCOPE.md)
cited two pigmentation-genetics reviews verified through Europe PMC indexed
metadata only (Manga & Loftus 2025, Ann Hum Genet; Bose et al. 2026,
Front Genet). The full texts were not reviewed, and no claims from their
contents are transcribed here.

`audit-count-coverage` demonstrates a declared nested count chain in the same target
cell population. Whole-population fractions share `target_cells`; conditional
fractions use the immediately preceding known stage. Counts are integers,
not read percentages or independently sampled marginal estimates. This formal
chain cannot be used where the source assays do not bind the same population.
Functional rescue remains an independent question. Only synthetic inputs are
accepted by this first CLI demonstration; the pure count audit is available
for future source-qualified intake work.

The tools validate schema and arithmetic, not source acquisition, causal variant
classification, cell-level assay truth or clinical benefit. No genomic coordinate
normalizer, ClinVar pathogenicity inference, lineage tracker or allele-to-cell
deconvolution is implemented. Off-target prediction here is sequence-level only:
local MIT/CFD scoring over supplied references and, since 2026-12-08, a
seed-indexed genome-scale candidate scan (below). Neither is a whole-genome
Cas-OFFinder parity claim, a chromatin-aware predictor, or a CHANGE-seq/wet-lab
substitute.

`audit-outcomes` binds declared observations to the validated study catalog,
retaining hashes of both inputs. Stage, model, source URL and access level come
from that catalog; observation records cannot override them. The original CPS1
abstract supports separate clinical-response and serious-adverse-event rows.
The RNA study supplies an assay-domain precedent, with independent replication
counts left unknown here. This tranche reuses those reviewed source scopes;
it makes no new claim of source acquisition or current clinical follow-up.

Endpoint hierarchy and comparisons are explicit declarations requiring human
source review. Unknown replication counts remain null. Missing or explicitly
not-assessed domains are catalog gaps, not zero effects, unperformed assays,
or failed biology. No benefit or safety score combines these different domains.

The optional `signal_role` is benefit, harm, context or unclear; omission remains
unclear. Reports index observation IDs by role and reported status without
combining them into a score. “No signal” on an adverse-event row cannot become
zero risk or a positive efficacy result. Survival is a separate eleventh domain,
and an animal survival row does not inherit human clinical validation.

Optional `cohort_counts` are declared disjoint groups of the same independent
unit, with positive integer counts summing to the known `n_independent_units`.
They are not numerator/denominator pairs, overlapping assays or repeated visits.
Validation checks declared arithmetic; it cannot authenticate independence.

On 2026-10-09, this catalog added four focused primary-source comparisons:
engineered CBE off-target assays, ABE8e correction in COL7A1/RDEB patient cells
and a 3D skin-equivalent model, KCNJ13 editing in patient-derived retinal cells
and a targeted mouse model, and the ABE8e-Y149V study spanning cell, embryo and
hereditary-tyrosinemia mouse assays. The assistant accessed the primary PMC or
JCI article pages online. Supplementary material was not independently
reviewed or retained in this repository, and source percentages/statistics were
transcribed rather than recalculated. The new
[comparison](EDITOR_PRECISION_FUNCTION_COMPARISON.md) and
[precision audit snapshot](examples/outcome-audit-precision/report.json)
preserve model and endpoint boundaries. Counts remain null where the
source-specific independent-unit denominator was not audited here; a read or
allele fraction is not converted into edited-cell coverage.

This is a small, question-driven sample, not a systematic review. The 2026
ABE8e-Y149V paper's mouse result edits Hpd to bypass the Fah-associated disease
pathway; it does not correct the causal Fah mutation. RDEB and KCNJ13 findings
remain disease-specific cell, engineered-tissue and animal-model evidence.
The progeria mouse model and the original one-patient CPS1 report remain
separate from ordinary-aging or rejuvenation evidence. No editor is ranked and
no clinical or molecular intervention is proposed.

On 2026-10-24, the catalog added a `plant` evidence stage with two
crop-plant cards: the 2017 rice/wheat/maize cytosine-base-editor study and
the 2019 rice whole-genome off-target study. The assistant accessed exact
EXT_ID Europe PMC REST responses online and transcribed indexed metadata;
raw response bytes were not retained by the retrieval tooling, so the
[receipt](data/plant_metadata_receipt.json) binds the committed record
block with a records SHA-256 rather than an unretained response. Full texts
and supplementary materials were not accessed, and abstract-level statements
are not extended beyond the accessed text. Plant on-target conversion and
genome-wide off-target findings remain separate outcome domains, and no
agronomic, ecological or human claim is derived.

On 2026-10-24, the catalog added two abstract-level cancer-model cards:
the 2026 inducible split base-editor functional-genomics study and the
2026 CAR-adapted PIK3CD allelic-reprogramming study. The assistant accessed
exact EXT_ID Europe PMC REST responses online and transcribed indexed
metadata; raw response bytes were not retained, so the
[receipt](data/cancer_metadata_receipt.json) binds the committed record
block with a records SHA-256. Full texts were not accessed, and
abstract-level statements are not extended. Both cards record base editors
used as research tools on tumor models or engineered immune cells; neither
supports a tumor-lesion-correction, dosing or clinical claim.

`audit-variant-batch` classifies declared single-base correction
directions for in-silico intake only. Each row must declare its origin as
`published_source` or `synthetic_example` with a source reference;
personal-genome rows and any targetability, guide, delivery, dose or
scope-override fields are rejected. Reports tally directions and change
types; no pathogenicity inference, efficiency or off-target estimate, and
no guide design is performed.

`verify-receipts` runs the structural provenance-receipt checks shared with
the test suite against given receipt files, defaulting to
`data/*receipt*.json`. It verifies declared HTTPS Europe PMC REST retrieval
URLs, 64-hex digests, ISO timestamps, record identifiers and records-hash
binding, and reports per-file pass or fail without re-retrieving anything.
A declared `records_sha256` requires the committed record block, including on
receipts that also declare a response digest. Each digest must contain exactly
64 lowercase hexadecimal characters. Record-to-card binding and source truth
require independent review. Declared
`published_source` batch rows now require an HTTPS, DOI or PMID
`source_reference`; free-text citations are rejected as not locatable.

`verify-receipts --json` emits the stable machine-readable summary schema
`baseevidence-receipt-verification/1` with sorted keys and an LF terminator.
It reports top-level `schema`, `status`, `totals` (`receipts`, `verified`,
`failed`), `limits` and per-file `receipts` entries sorted by filename. Each
entry carries `file`, the receipt file's own `sha256`, `format_ok`,
`records_block_ok` and `status`. `records_block_ok` is `true` when a declared
`records_sha256` binds the committed record block, `false` when a declaration
is unmet, and `null` when the receipt declares no records digest. The default
report is unchanged, and neither form re-retrieves sources or authenticates
record-to-card binding.

Both receipt paths reuse `baseevidence.audit.parse_json` on exact input bytes.
The parser accepts bytes and bytearray UTF-8 JSON with an optional BOM, rejects
non-bytes input and rejects duplicate keys at every object depth.
`verify_receipts` rejects duplicate input basenames before validation so one
file cannot overwrite another result. With unique basenames, it collects JSON
and structural failures by filename and continues through the remaining paths.

Compatibility note (2026-11-28): duplicate receipt basenames now fail closed
before per-receipt validation. This intentional behavior change prevents a
later receipt from overwriting an earlier result keyed by basename; the
`--json` summary inherits the same rule.
`write_receipt` parses immediately after retrieval
and append-only existence checks, before creating destination directories or
writing either artifact. Parsing never canonicalizes retained bytes;
`response_sha256` covers the original response bytes, including any BOM.

On 2026-10-24, the catalog added two nonhuman-primate delivery and
durability cards: the 2021 Nature single-dose lipid-nanoparticle PCSK9
base-editing study in cynomolgus monkeys and the 2021 Nature Biotechnology
ABE study in mouse and macaque livers reporting editing magnitudes, rapid
mRNA clearance, no detected genomic-DNA off-target mutations in its
testing, and a re-dosing humoral immune observation. The assistant accessed
exact EXT_ID Europe PMC REST responses online and transcribed indexed
metadata; raw response bytes were not retained, so the
[receipt](data/delivery_metadata_receipt.json) binds the committed record
block with a records SHA-256. Full texts were not accessed. Editing
percentages and biomarker reductions are source statistics, not
recalculated here; nonhuman-primate liver delivery for one route and
disease context is not human validation or a dosing protocol.

On 2026-10-24, the catalog added a `human_cohort` evidence stage with two
abstract-level observational aging cards: the 2014 age-related clonal
hematopoiesis cohort study and the 2016 tissue-specific adult-stem-cell
mutation accumulation study. The assistant accessed exact EXT_ID Europe
PMC REST responses online and transcribed indexed metadata; raw response
bytes were not retained, so the [receipt](data/aging_metadata_receipt.json)
binds the committed record block with a records SHA-256. Full texts were
not accessed, and abstract-level statements are not extended. Hazard ratios
and prevalence percentages are source statistics, not recalculated here.
These cards describe distributed age-acquired damage; they provide no
editing intervention, targetable lesion list or rejuvenation claim.

On 2026-10-24, the catalog added two appearance-trait editing cards bound
by the same [pigmentation metadata receipt](data/pigmentation_metadata_receipt.json)
that now also binds the two pigmentation-genetics review citations of the
correction-direction scope note: the 2025 patient-derived TYR iPSC
correction study and the 2021 rice seed-coat-color cytidine base-editing
methods chapter. The assistant accessed exact EXT_ID Europe PMC REST
responses online and transcribed indexed metadata; raw response bytes were
not retained, so the receipt binds the committed record block with a
records SHA-256. Full texts were not accessed. The TYR source used
CRISPR-Cas9 rather than a base editor, and its abstract reports no editing
efficiency or pigment-phenotype outcome in a person. Neither card supports
appearance modification in a healthy adult.

On 2026-10-24, the catalog added two `human_trial` cards: the 2026 New
England Journal of Medicine phase 1 report of VERVE-102 (35 adults with
heterozygous familial hypercholesterolemia or premature coronary artery
disease; dose-dependent PCSK9 and LDL cholesterol reductions across
ascending-dose cohorts; reductions sustained through follow-up reaching
at least one year in 15 participants) and the 2026 Nature Medicine
interim phase 1 report of YOLT-101 (6 adults; sustained PCSK9 and LDL
cholesterol reductions of 74.4% and 52.3% at 24 weeks in the
highest-dose cohort of 3 participants). The assistant accessed exact
EXT_ID Europe PMC REST responses online and transcribed indexed metadata
and abstract text; raw response bytes were not retained, so the
[receipt](data/human_trials_metadata_receipt.json) binds the committed
record block with a records SHA-256. Subscription full texts were not
accessed. Dose-level values are deliberately omitted from cards and rows
to avoid reproducing a dosing protocol; cohort descriptors stay
qualitative. Open-label phase 1 biomarker and interim safety results in
patients are not cardiovascular-outcome evidence, multi-year safety or
healthy-adult validation.

On 2026-10-24, the catalog added one ex vivo `human_trial` card: the 2026
New England Journal of Medicine phase 1-2 BEACON report of
ristoglogene autogetemcel (autologous CD34+ cells base-edited at the
HBG1/HBG2 promoters) in 31 patients 12 to 35 years of age with sickle cell
disease (mean on-target edited alleles 67.4% and fetal hemoglobin above
60% of total hemoglobin at 6 months among 13 patients; no
investigator-reported severe vaso-occlusive crises later than 60 days
after the last transfusion; one death from idiopathic pneumonia syndrome
among adverse events in all patients). The assistant accessed an exact
EXT_ID Europe PMC REST response online and transcribed indexed metadata
and abstract text; raw response bytes were not retained, so the
[receipt](data/beacon_metadata_receipt.json) binds the committed record
block with a records SHA-256. The subscription full text was not accessed.
Cell-dose values are omitted to avoid reproducing a dosing protocol, and
myeloablative conditioning is described qualitatively only. An unplanned
interim analysis with mean 6.6-month follow-up is not a 12-month
primary-end-point, curative or long-term-safety demonstration.

On 2026-10-24 (v0.3.0), retrieval tooling joined the catalog: the
`fetch-receipt` CLI subcommand issues the exact-EXT_ID Europe PMC core query
live, retains the raw response bytes under `data/raw/`, binds those bytes
with `response_sha256`, transcribes the indexed record fields, and binds that
block with `records_sha256`. `verify-receipts` now re-checks retained response
bytes by local hash — still no re-retrieval and no authentication. The tool
was validated by a live re-retrieval of PMID 41931046 on 2026-10-24, written
as [data/beacon_response_receipt.json](data/beacon_response_receipt.json)
with the response retained at `data/raw/41931046.json`; the earlier
hand-written receipt stays as the record of the first retrieval. Receipts
and retained responses are append-only: the tool refuses to overwrite either.
The tool adds no interpretation; transcribed fields come mechanically from
the indexed response, and the subscription full text remains unaccessed.

## Macaque full-text retrieval and review — 2026-10-24 (post-v0.3.0 tranche)

A read-only accessibility probe (exact identifier queries against the
Europe PMC core API, title-verified against each card) mapped all 23
cards' full-text availability on 2026-10-24: ten cards have open-access
PMC full texts; four records present in Europe PMC but non-open (including
both NEJM cards) were tested live and are not servable (HTTP 500 from the
fullTextXML endpoint); the remaining cards have no PMC full text. The
pcsk9-macaques-2021 card was upgraded from abstract-level access by
retrieving its primary open-access (CC BY) full text via the Europe PMC
fullTextXML endpoint; the raw JATS XML bytes are retained at
[data/raw/PMC8352781.xml](data/raw/PMC8352781.xml) and bound by
response_sha256 in
[data/macaque_fulltext_receipt.json](data/macaque_fulltext_receipt.json),
which `verify-receipts` re-checks locally. The focused review lives in
[MACAQUE_REVIEW.md](case-studies/MACAQUE_REVIEW.md). Dose-level values are omitted per
charter; supplementary files were not independently acquired.

## RDEB and retina full-text retrieval — 2026-10-24

Two further open-access full texts were retrieved live via the Europe PMC
fullTextXML endpoint with retained raw bytes: PMC9666996 (COL7A1/RDEB,
10.1038/s41598-022-24184-8) at
[data/raw/PMC9666996.xml](data/raw/PMC9666996.xml) and PMC10541187
(KCNJ13/LCA16, 10.1172/JCI171356) at
[data/raw/PMC10541187.xml](data/raw/PMC10541187.xml), bound by
`response_sha256` in
[data/col7a1_fulltext_receipt.json](data/col7a1_fulltext_receipt.json) and
[data/kcnj13_fulltext_receipt.json](data/kcnj13_fulltext_receipt.json).
The focused reviews live in [COL7A1_REVIEW.md](case-studies/COL7A1_REVIEW.md) and
[KCNJ13_REVIEW.md](case-studies/KCNJ13_REVIEW.md). Editor and guide dose amounts and
guide sequences are omitted per charter; supplementary data were not
independently acquired. The prime-2019 PMCID in NEXT.md was corrected
to PMC6907074 against a live record check.

## CBE fidelity and ABE8e-Y149V full-text retrieval — 2026-10-24

Two further open-access full texts were retrieved live via the Europe PMC
fullTextXML endpoint with retained raw bytes: PMC7335424 (10.1038/
s41587-020-0414-6) at [data/raw/PMC7335424.xml](data/raw/PMC7335424.xml)
and PMC13225742 (10.1093/procel/pwag006) at
[data/raw/PMC13225742.xml](data/raw/PMC13225742.xml), bound by
`response_sha256` in [data/cbe_fidelity_fulltext_receipt.json](data/cbe_fidelity_fulltext_receipt.json)
and [data/abe8e_fulltext_receipt.json](data/abe8e_fulltext_receipt.json).
The focused reviews live in [CBE_FIDELITY_REVIEW.md](case-studies/CBE_FIDELITY_REVIEW.md)
and [ABE8E_Y149V_REVIEW.md](case-studies/ABE8E_Y149V_REVIEW.md). Guide sequences and
dose values are omitted per charter; supplementary data were not
independently acquired.

## CAR-adapted PIK3CD full-text retrieval — 2026-10-24

One further open-access full text was retrieved live via the Europe PMC
fullTextXML endpoint with retained raw bytes: PMC12948676
(10.1038/s43018-025-01099-7) at
[data/raw/PMC12948676.xml](data/raw/PMC12948676.xml), bound by
`response_sha256` in
[data/cart_pik3cd_fulltext_receipt.json](data/cart_pik3cd_fulltext_receipt.json).
The focused review lives in [CART_PIK3CD_REVIEW.md](case-studies/CART_PIK3CD_REVIEW.md).
Guide sequences, effector-to-target ratios and cell-dose values are
omitted per charter; supplementary data were not independently acquired.

## Foundational methods papers full-text retrieval — 2026-10-24

Three further open-access full texts were retrieved live via the Europe
PMC fullTextXML endpoint with retained raw bytes: PMC4873371
(10.1038/nature17946, PMC author manuscript) at
[data/raw/PMC4873371.xml](data/raw/PMC4873371.xml), PMC5726555
(10.1038/nature24644) at [data/raw/PMC5726555.xml](data/raw/PMC5726555.xml)
and PMC6907074 (10.1038/s41586-019-1711-4) at
[data/raw/PMC6907074.xml](data/raw/PMC6907074.xml), each bound by
`response_sha256` in [data/cbe2016_fulltext_receipt.json](data/cbe2016_fulltext_receipt.json),
[data/abe2017_fulltext_receipt.json](data/abe2017_fulltext_receipt.json)
and [data/prime2019_fulltext_receipt.json](data/prime2019_fulltext_receipt.json).
The focused review lives in
[FOUNDATIONAL_METHODS_REVIEW.md](case-studies/FOUNDATIONAL_METHODS_REVIEW.md). Guide
sequences and transfection/dose values are omitted per charter;
supplementary files were not independently acquired.

## Phase 9 bench-design thermodynamics, AYBE priors, and vector provenance — 2026-12-07 (v0.7.0)

This section records the exact models behind `basehub design-oligos`, the
AYBEv3 product annotations, and the vector-profile intake boundary. All outputs
are in-silico design text; no wet-lab, genome-wide off-target, or clinical
validation is implied by a generated order file.

### Duplex thermodynamics (`thermo.py`)

- **DNA:DNA** melting uses the SantaLucia (1998) unified nearest-neighbor table
  with its initiation and symmetry terms:
  `Tm = ΔH / (ΔS + R·ln(CT/4))` for non-self-complementary duplexes, with the
  total-strand-concentration convention stated in the module and a monovalent
  salt correction using `N = L − 1`. Salt inputs are explicit and defaulted
  (`Na = 50 mM`, `Mg = 1.5 mM`, `K = 0`, `Tris = 0`, `dNTP = 0`), converted with
  `Na_eq = Na + K + Tris/2 + 120·sqrt(max(0, Mg − dNTP))`; every result reports
  `Na_eq_mM` alongside `Tm` so the declared salt basis is never implicit.
- **RNA:DNA** melting for pegRNA **PBS annealing to the nicked DNA flap** uses the
  Sugimoto (1995) RNA:DNA nearest-neighbor parameters, not the DNA table.
  Substituting DNA:DNA parameters for a PBS sequence **overestimates Tm by
  roughly 5 °C** on the benchmark sequences used here, so PBS and overlap are
  separate fields (`pbs_tm_c` versus `overlap_tm_c`) with different guards.
- **Guard bands.** PBS Tm warns outside 32–58 °C with a preferred band of
  35–42 °C. twinPE 3′-flap **overlap** annealing is DNA:DNA: normal 20–38 nt
  overlaps melt around 60–80 °C, so overlap warns below 50 °C or above 85 °C,
  not above the PBS ceiling. ΔG37, GC fraction, and the salt basis are emitted
  with each value; the duplex/dimer/hairpin scan only calls a 3′ dimer when the
  terminal 3′ base is paired (≥3 contiguous 3′ pairs treated as extendable).
- **Benchmark.** The worked 10-mer `GCGCAATGCG` test asserts `Na_eq_mM == 197`
  and reproduces DNA:DNA ≈ 46.4 °C and RNA:DNA ≈ 41.5 °C at the declared salts
  within rounding, and the same values are mirrored in `docs/engine.js`.
  These are model outputs for ordering triage, not measured melting curves.

### AYBEv3 transversion modeling

`spcas9_aybe_v3` (`NGG`, 20 nt, window 5–8) and `spg_aybe_v3` (`NGN`, same
geometry) are annotated as TadA-8e–nCas9(D10A)–MPGv3 (Addgene `#193967`);
the SpG entry is an explicit architecture extrapolation onto a relaxed PAM, not
a published AYBE variant. Forward `A>C`/`A>T` and reverse `T>G`/`T>A` are
classified as `AYBE` with the required strand and A-deamination recorded, and
the intended scan-strand product is preserved (forward A>C / reverse T>G ⇒ scan
`C`; forward A>T / reverse T>A ⇒ scan `T`).

Product roles follow a fixed window-position matrix independent of the selected
target: positions 5–6 are `A>G`-dominant with `A>C`/`A>T` minor; positions 7–8
are `A>C`-primary with `A>T` secondary and residual `A>G`; position 9 is a weak
`A>G` tail annotation. Every editable A in the window receives its own product
profile, so an A5/A6 bystander reports `A>G` dominance rather than inheriting
the target's transversion role, and reverse-strand products are complemented.
Context tiers, favored/weak context labels, purity cautions and SpG PAM-class
weakness are **deterministic modeling priors**, not fitted efficiencies.
`aybe-tong-2023` (`PMID 36624150`) has no open full text, so window, purity and
indel numbers stay **abstract/secondary plus Addgene architecture evidence**,
never primary facts. In strategy triage `A>C` maps to `cgbe_aybe` as `moderate`,
`A>T` as `weak`, zero candidates as `not_applicable`, and Prime Editing remains
rank 1 for the `HBB` `A>T` target.

### Vector profiles, fallback, and in-silico boundaries

`data/oligo_vector_profiles.json` is the single source of vector constants:
schema ID, accession, access date, enzyme offsets/sites, left/right overhang
pairs, scaffold split, phosphorylation rules and source URLs. The designer
loads and validates this document and **refuses unknown or inconsistent
profiles instead of falling back to scattered constants**. The full sequences
of Addgene `#132777` and `#174038` were downloaded through a logged-in free
Addgene account on 2026-12-10, retained byte-for-byte under
`data/datasets/addgene_<id>/raw/` with `url_file` receipts, and checked against
the pinned SHA-256 digests and BsaI cut sites with `verify-vector-sequence`; the
refresh steps are in [`docs/ADDGENE_ACCESS.md`](docs/ADDGENE_ACCESS.md). The
earlier provenance (public plasmid pages, public SnapGene map/sequence assets,
published spacer/scaffold/extension protocols and NEB BsaI/BbsI/BsmBI cut
geometry) remains the basis of the pinned tables. Anonymous download is still
login-gated, and pX459, lentiCRISPR v2 and pCMV-PE2 stay page/protocol-only.
The verified left vector overhang is `GGTG` (reverse complement of the
spacer `CACC`), and `#174038` reuses `CGCG` at the extension/vector-right
junction instead of `AAAA`.

Each guide design re-checks internal BsaI/BbsI/BsmBI sites, Pol III `TTTT`
runs, non-ACGT content, lengths and overhang pairing, then reconstructs the
transcribed template deterministically (`ligation`) with one phosphate carrier
per junction. A sequence carrying an internal cloning site fails validation
rather than producing an orderable-looking CSV: the **AAVS1 benchmark carries an
internal BsaI site that blocks one twinPE route**, while CCR5 twinPE completes.
Primer output is limited to local amplicon geometry with Primer-BLAST /
in-silico-PCR follow-up advice; no specificity screen, synthesis yield,
editing efficiency or clinical claim is attached to any exported order.

## Genome-scale seed-index off-target candidate scan — 2026-12-08

`src/baseevidence/offtarget_index.py` adds a pure-stdlib streaming FASTA reader
(plain or gzip, IUPAC-aware), deterministic both-strand PAM-adjacent chunk
extraction, and a SQLite build/query cache. For a spacer split into
`max_mismatches + 1` fixed chunks, at most `max_mismatches` mismatches force at
least one chunk to be exact (pigeonhole), so querying the first `m + 1` chunk
seeds can never lose a seed-recoverable hit. Candidate rows are then rescored by
the same `score_site` function used by the local brute-force scanner; the indexed
mode reports `scope: "indexed_reference_genome_scan"` and candidate/seed
instrumentation. Streaming overlaps `spacer + PAM - 1` bases across block bounds
so boundary-spanning sites are kept. Index builds are deterministic
(content/index SHA-256, no timestamps) and verify the source FASTA digest before
reuse.

Scoring provenance: MIT uses the Hsu et al. (*Nat Biotechnol* 2013) position
weights already present in the local mode. CFD adds the Doench et al.
(*Nat Biotechnol* 2016, `doi:10.1038/nbt.3437`) Supplementary Table 19
percent-active matrix, transcribed via the CRISPRseek mirror, multiplied by the
final-two-base PAM activity from the same CFD release; it is rounded to six
decimals and uses the same 5'→3' PAM-distal→PAM-proximal indexing as MIT.

Verification: `tests/test_offtarget_index.py` builds a deterministic multi-Mb
pseudo-genome with implanted exact, 1–4 mismatch, reverse-strand, NGG/NGN, and
seed-disrupted sites plus block-boundary and multi-record/gzip cases. The central
oracle asserts the indexed hit list is **field-identical** to brute-force
`scan_offtargets` over the same bytes, including reverse coordinates, and also
asserts deterministic rebuild/reload digests, gzip parity, and fewer examined
seeds than all positions. `tests/test_offtarget_scanner.py` pins the default local
output (no CFD keys, unchanged scope) and Doench's published rG:dA position-6
example. The Python↔JS parity suite covers `score_model: "both"`.

Honest limits: PAM-adjacent ungapped DNA candidates only; no chromatin,
accessibility, methylation, bulge/indel modeling, or Cas-independent deamination;
MIT/CFD are trained/human-cell-derived sequence priors, not measured cutting in a
given cell type. Genome mode is CLI-only; the browser remains a local-window
check.
