# Clonal-dynamics sensitivity simulator

## Scope

`simulate-clonal-dynamics` is a **pure-standard-library, offline, CLI-only**
scenario calculator. It compares long-horizon changes in a fixed, normalized
cell population under explicitly supplied growth and exposure assumptions. It
does **not** predict clinical cancer, assign a cancer probability, estimate
absolute cell counts, or rank scenarios as safe or unsafe.

The simulator keeps these quantities separate:

- the fraction of cells belonging to each tracked clone;
- that clone's altered-allele fraction at its own tracked locus;
- baseline selection and time-windowed exposure multipliers;
- intended-clean, pre-existing somatic, bystander, off-target, and other
  engineered cell-fraction classes;
- assay detection and assay-observable values; and
- arithmetic differences from the first (baseline) scenario.

Permanent DNA clone dynamics are not interchangeable with reversible
epigenetic or transcriptional editing, epigenetic reprogramming, or cosmetic
pigmentation models. Reprogramming requires a separate state model.

## Equations and time alignment

For clone \(i\), let \(f_i(t)\) be its cell fraction, \(r_i\) its baseline net
growth per year, and \(m_i(t)\) the product of all exposure multipliers active
on an integration interval. With no active exposure, \(m_i(t)=1\). For a step
of duration \(\Delta t\), the exact homeostatic replicator update is:

\[
  w_i = f_i(t)\exp(r_i\,\Delta t\,m_i(t)), \qquad
  f_i(t+\Delta t) = \frac{w_i}{\sum_j w_j}.
\]

The implementation subtracts the largest exponent before exponentiation, so
large positive exponents do not overflow merely because of the shared scale.
Fractions are not rounded for display. Initially zero clones remain exactly
zero; there is no spontaneous mutation or clone generation.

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
numbers, non-finite values, duplicate IDs, unknown fields, incomplete exposure
multipliers, invalid zygosity, and misaligned time grids are errors. Limits on
scenarios, clones, windows, steps, and total clone samples prevent accidental
huge output.

An optional exposure window has a unique `id`, aligned `start_year` and
`end_year`, and `clone_net_growth_multipliers` covering **every** clone in that
scenario. Labels are generic. There are no built-in numerical claims for
testosterone, estrogen, BPC-157, growth-hormone secretagogues, or other
compounds.

## Commands and example

The committed example is visibly synthetic. It contains a no-edit baseline and
a permanent-edit scenario with shared clone IDs, a tiny pre-existing somatic
clone, an intended-clean fraction, a separate rare off-target clone, and a
clearly labelled uncalibrated systemic-exposure sensitivity window.

```sh
# Print the JSON report without writing a file.
basehub simulate-clonal-dynamics --scenario examples/clonal_dynamics_demo.json

# Write a new report; --out refuses to overwrite an existing path.
basehub simulate-clonal-dynamics \
  --scenario examples/clonal_dynamics_demo.json \
  --out artifacts/clonal-dynamics-report.json
```

The command performs no network access and has no browser control or web-parity
requirement. Output schema is
`baseevidence-clonal-dynamics-simulation/1`.

## Interpretation and detection limits

At time zero and every subsequent step, each clone reports:

- `cell_fraction`: the underlying normalized clone fraction;
- `locus_variant_allele_fraction`:
  `cell_fraction * altered_alleles_per_cell / ploidy`;
- `assay_detected`: true only when a nonzero cell fraction meets or exceeds
  that locus's cell-fraction threshold;
- `assay_observable_cell_fraction` and
  `assay_observable_locus_variant_allele_fraction`: the corresponding values
  when detected, otherwise `null`.

Detection never erases or replaces the underlying state. A below-threshold or
null assay-observable value is not evidence of absence. Detection is based on
clone cell fraction, not on locus VAF. A zero threshold means every positive
clone fraction is detectable; an exactly zero clone is still not detected.

Every sample includes all six role-fraction totals. It separately exposes
`intended_clean_cell_fraction` and `unintended_edit_cell_fraction`, the latter
being the sum of bystander and off-target roles. `other_engineered` remains a
separate role total. Locus VAF is reported per clone and is not pooled across
different loci.

Per-clone and per-role summaries include initial, final, maximum, and
fold-change fields. Fold change is `null` when its initial denominator is zero.
`first_assay_detection_year` is `null` if detection never occurs. Scenario
comparisons are arithmetic initial/final/maximum deltas against the first
scenario. Unmatched clone IDs have `null` deltas. These comparisons are not
clinical rankings.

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
implements only normalized genotype/allele and clone-fraction arithmetic plus
assay visibility. It does not infer spatial extent, tissue function, malignant
conversion, neoplasia, or clinical outcomes, and it imports no unverified
numerical drug parameters.

Every report repeats its limitations: fixed total population; no mutation
acquisition, spatial structure, immune surveillance,
differentiation/lineage transitions, epigenetic state, malignant conversion,
or clinical risk inference; and hypothetical growth/exposure values unless
externally calibrated. Experimental follow-up, calibrated tissue-specific
models, and clinical evidence require separate sources and models.
