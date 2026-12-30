# Clonal-dynamics sensitivity simulator

## Scope

`simulate-clonal-dynamics` is a **pure-standard-library, offline, CLI-only**
scenario calculator. It compares long-horizon changes in a fixed, normalized
cell population under explicitly supplied growth and exposure assumptions. It
does **not** predict clinical cancer, assign a cancer probability, estimate
absolute cell counts, or rank scenarios as safe or unsafe.

The simulator keeps these quantities separate:

- the fraction of cells belonging to each tracked clone and its finite log;
- that clone's altered-allele fraction at its own tracked locus and its log;
- baseline selection and time-windowed exposure multipliers;
- intended-clean, pre-existing somatic, bystander, off-target, and other
  engineered cell-fraction classes;
- clone-cell threshold status and threshold-observable values; and
- arithmetic differences from the first (baseline) scenario only for compatible
  clone identities.

The additive [`simulate-spatial-clonal-dynamics`](SPATIAL_CLONAL_DYNAMICS.md)
model keeps normalized **global** regional masses, applies exact global
selection followed by synchronous conservative directed movement, and reports
regional/global VAF plus surveillance lower/unresolved-upper bounds. It is a
separate first-order operator-split schema, not a coupled spatial ODE or a
change to this simulator's fixed-population behavior. Coverage is not assay
sensitivity, non-detection is not absence, and directed movement is not true
spatial extent or metastasis.

For declared measured records rather than scenario arithmetic,
[`assess-clonal-evidence`](CLONAL_SPATIAL_EMPIRICAL.md) is a separate empirical
intake schema. It never invokes this simulator or promotes its surveillance or
threshold output to measured sensitivity. It requires independent-unit direct
clone-cell measurements, exact regional/unit cell partitions, sample-specific
integer LODs, and separate oncogenic, tissue-function, and durability cohort
accounting. Its sample non-detection bounds are not population prevalence,
probabilities, confidence intervals, absence, or spatial extent. Synthetic,
derived, and model-inference records cannot pass measured direct gates, and
research completeness never enables biological or clinical claims.

Permanent DNA clone dynamics are not interchangeable with reversible
epigenetic or transcriptional editing, epigenetic reprogramming, or cosmetic
pigmentation models. Reprogramming requires a separate state model. The
independent-axis [`simulate-epigenetic-dynamics`](EPIGENETIC_DYNAMICS.md)
calculator provides that separate, composable scenario layer for hypothetical
state drift, exposures, pulses, maintenance, and withdrawal. It does not alter
clone fractions or supply mutation, clonal, functional, or clinical outcomes;
DNA clone dynamics and epigenetic state dynamics remain distinct models with
distinct inputs and interpretations.

## Equations, log state, and time alignment

For clone \(i\), let \(f_i(t)\) be its cell fraction, \(r_i\) its baseline net
growth per year, and \(m_i(t)\) the product of all exposure multipliers active
on an integration interval. With no active exposure, \(m_i(t)=1\). For a step
of duration \(\Delta t\), the exact homeostatic replicator update is:

\[
  w_i = f_i(t)\exp(r_i\,\Delta t\,m_i(t)), \qquad
  f_i(t+\Delta t) = \frac{w_i}{\sum_j w_j}.
\]

The implementation performs this update entirely in the log domain. For a
positive initial clone, \(\ell_i=\log f_i\), and:

\[
  \ell_i(t+\Delta t) = \ell_i(t) + r_i\Delta t m_i(t)
  - \operatorname{logsumexp}_j\left(\ell_j(t)+r_j\Delta t m_j(t)\right).
\]

Log-sum-exp normalization avoids shared-scale overflow and preserves positive
clones even when their linear fractions are far below the smallest JSON float.
**Only an initially zero clone is a structural zero.** Its log is `null` and it
remains zero; there is no spontaneous mutation or clone generation. A positive
clone with finite `log_cell_fraction` has not become biologically extinct when
its linear `cell_fraction` displays `0.0`.

Linear fields remain available for usability. The accompanying
`cell_fraction_float_underflow` is true when a positive log state converts to
linear zero. `log_locus_variant_allele_fraction` and
`locus_variant_allele_fraction_float_underflow` provide the analogous
per-locus VAF state when `altered_alleles_per_cell > 0`. VAF logs are `null`
for structural-zero clones or clones with zero altered alleles. Role totals,
intended-clean totals, and unintended-edit totals also have log-domain sums and
underflow flags, so a role composed only of extremely rare clones does not lose
its state.

The horizon, every exposure start, and every exposure end must lie on the
`step_years` grid. Windows are half-open `[start_year, end_year)`. Multipliers
compose multiplicatively where windows overlap, and rates are therefore
piecewise constant over every integration step. Multipliers and rates are
finite numbers; multipliers must be nonnegative. A zero multiplier sets the
corresponding effective growth rate to zero, **not** the cell fraction to zero.

## Input

The input object uses schema `baseevidence-clonal-dynamics-input/1`:

- `horizon_years`, `step_years`, and `ploidy` (`1` or `2`);
- `detection_threshold_cell_fraction`, with exactly one threshold for every
  tracked locus label; and
- a nonempty `scenarios` array.

Despite the retained schema field name, each threshold is a **per-clone cell
fraction threshold associated with that clone's locus label**. It is not bulk
sequencing sensitivity, variant-assay sensitivity, or a locus-aggregate VAF
threshold.

Each scenario requires a unique `id`, a `description`, and a nonempty `clones`
array. Each clone requires:

- a scenario-unique `id`;
- a `role` of `resident`, `preexisting_somatic`, `intended_clean`,
  `unintended_bystander`, `unintended_off_target`, or `other_engineered`;
- its tracked `locus` label;
- `initial_cell_fraction` and `altered_alleles_per_cell`; and
- `baseline_net_growth_per_year`.

Initial fractions within a scenario must sum to one within a tight tolerance.
They are normalized once after validation. Missing values, booleans used as
numbers, non-finite values, huge integers that do not convert to finite floats,
duplicate IDs, unknown fields, incomplete exposure multipliers, invalid
zygosity, and misaligned or non-finite time-grid quotients are errors. Limits
on scenarios, clones, windows, steps, and total clone samples prevent
accidental huge output.

An optional exposure window has a unique `id`, aligned `start_year` and
`end_year`, and `clone_net_growth_multipliers` covering **every** clone in that
scenario. Labels are generic. There are no built-in numerical claims for
testosterone, estrogen, BPC-157, growth-hormone secretagogues, or other
compounds.

## Commands and examples

The committed example is visibly synthetic. It contains:

1. a no-edit baseline and permanent-edit scenario with shared clone IDs, a tiny
   pre-existing somatic clone, an intended-clean fraction, a separate rare
   off-target clone, and an uncalibrated systemic-exposure window; and
2. a `log-state-recovery-sensitivity` stress scenario with equal initial
   clones, extreme selection against one clone followed by a later advantage.
   Its linear minor-clone fraction underflows at year 1 and recovers from the
   preserved log state at year 2. This is numerical stress arithmetic, not a
   biological extinction/revival mechanism.

```sh
# Print the JSON report without writing a file.
basehub simulate-clonal-dynamics --scenario examples/clonal_dynamics_demo.json

# Write a new report; --out refuses to overwrite an existing path.
basehub simulate-clonal-dynamics \
  --scenario examples/clonal_dynamics_demo.json \
  --out artifacts/clonal-dynamics-report.json
```

The command performs no network access and has no browser control or web-parity
requirement. Output schema remains
`baseevidence-clonal-dynamics-simulation/1`.

## Clone thresholds and interpretation

At time zero and every subsequent step, each clone reports:

- `cell_fraction` and finite-or-null `log_cell_fraction`;
- `locus_variant_allele_fraction` and its log, with linear underflow flags;
- `clone_threshold_met`: true only when a positive clone's log cell fraction
  meets or exceeds the threshold associated with its locus label;
- `clone_threshold_observable_cell_fraction` and
  `clone_threshold_observable_locus_variant_allele_fraction`: the corresponding
  linear values when the clone threshold is met, otherwise `null`.

Threshold comparisons use log state, so linear underflow does not change the
result. A wild-type clone above its clone-cell threshold reports
`clone_threshold_met: true` while its locus VAF remains zero. Multiple clones
at one locus are evaluated independently; the threshold is not applied to
their aggregate VAF. A zero threshold means every positive clone meets the
threshold; an exactly zero structural clone does not.

Every sample includes all six role-fraction totals and their log/underflow
counterparts. It separately exposes intended-clean and unintended-edit linear
and log totals, the latter summing bystander and off-target roles in the log
domain. `other_engineered` remains a separate role total. Locus VAF is reported
per clone and is not pooled across different loci.

## Summaries, fold changes, and comparisons

Per-clone and per-role summaries include initial, final, and maximum linear and
log values plus underflow flags. Maxima are selected using logs rather than
possibly underflowed linear displays.

Each cell-fraction and per-locus-VAF fold summary has three fields:

- a linear `*_fold_change`, which is finite when defined and otherwise `null`;
- `*_fold_change_status`: `defined`, `overflow`, `underflow`, or
  `undefined_zero_denominator`; and
- finite `log2_*_fold_change` whenever initial and final states are positive.
  It is `null` for an undefined zero denominator.

Ratios are computed from log differences, not unchecked linear division. This
keeps strict JSON finite even when the linear ratio would overflow or
underflow.

`first_sampled_clone_threshold_year` is the first **sampled grid point** at
which the clone-cell threshold is met, or `null` if no sample meets it. It is
not an exact crossing time. A crossing between samples is censored: the first
sampled time is later than the crossing and, for a monotonically increasing
fraction, is a grid-dependent upper bound on it. Refining the grid can change
this sampled timestamp without changing the underlying trajectory arithmetic.

Scenario clone comparisons check `role`, `locus`, and
`altered_alleles_per_cell` before calculating deltas. Compatible IDs have
`status: comparable` and initial/final/maximum metric objects under `deltas`.
Every clone-cell, clone-VAF, role, intended-clean, and unintended-edit metric
object contains:

- `linear_delta`: current minus reference when neither linear operand has its
  float-underflow flag set; otherwise `null`;
- `status`: `defined` for the ordinary arithmetic delta, or
  `underflowed_operand` when either display operand underflowed; and
- `log2_ratio`: `(current_log - reference_log) / ln(2)` when both log operands
  are non-null, otherwise `null` for a structural-zero operand.

The log2 ratio is a ratio on the log2 scale, **not** an additive log-fraction
delta. It preserves direction and magnitude when both linear displays are zero
for different positive states. A null underflowed linear delta must not be
read as no change; consult the metric's log2 ratio and underlying log fields.
The same semantics apply to `role_cell_fraction_deltas` and the final
intended-clean/unintended-edit aggregate comparison fields.

Same-ID identity mismatches have `status: incompatible_identity`, both identity
records, the mismatched fields, and `deltas: null`. IDs absent from either
scenario have `status: unmatched` and `deltas: null`. No mismatch is silently
interpreted as comparable cell or VAF change, and no comparison is a clinical
ranking.

## Evidence boundaries

Existing hub records `clonal-hematopoiesis-2014`,
`stemcell-mutation-accumulation-2016`, and `cbe-fidelity-2020` motivate tracking
pre-existing clones, mutation accumulation, editing fidelity, intended edits,
and unintended products as different questions. They **do not calibrate** this
simulator's scenario growth rates, exposure multipliers, malignant conversion,
or individual risk. No drug parameters are imported from those records.

The recent regenerative-medicine desk evidence supports separating genotype,
allele state, clone expansion, spatial extent, tissue function, and neoplasia
rather than collapsing them into a single "cancer multiplier." This module
implements normalized genotype/allele and clone-fraction arithmetic plus
clone-cell threshold visibility. It does not infer spatial extent, tissue
function, malignant conversion, neoplasia, or clinical outcomes, and it imports
no unverified numerical drug parameters.

Every report repeats its limitations: fixed total population; no mutation
acquisition, spatial structure, immune surveillance,
differentiation/lineage transitions, epigenetic state, malignant conversion,
or clinical risk inference; and hypothetical growth/exposure values unless
externally calibrated. Experimental follow-up, calibrated tissue-specific
models, and clinical evidence require separate sources and models.

Inspect the machine-generated schema contract (`required_root_keys`, enums,
selectors, and limits) via `basehub schema --contract clonal_dynamics`. CLI runs
support `--out` (via `atomic_io.write_exclusive_atomic`), `--quiet`, and
`--summary`.
