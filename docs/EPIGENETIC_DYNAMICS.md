# Epigenetic-state sensitivity simulator

## Scope and non-claims

`simulate-epigenetic-dynamics` is a **pure-standard-library, offline, CLI-only**
scenario calculator for abstract, independent normalized scalars. It complements
[`simulate-clonal-dynamics`](CLONAL_DYNAMICS.md): DNA clone-frequency dynamics
and epigenetic-state dynamics are separate models that can be composed only as
explicit scenario inputs, never treated as the same state or as evidence for one
another.

For explicit longitudinal observations, the separate research-only
[`calibrate-epigenetic-dynamics`](EPIGENETIC_CALIBRATION.md) command fits
per-series effective single-segment parameters with donor-aware spread and an
independent biological evidence/readiness ledger. It never turns a curve fit
into chromatin fidelity, functional rejuvenation, physiological durability,
oncogenic safety, or clinical readiness.

This is **normalized scenario arithmetic**, not a methylation clock, cell-state
simulator, rejuvenation predictor, cancer model, delivery model, or clinical
tool. The six state labels are `chromatin_accessibility`, `lineage_identity`,
`heterochromatin_homeostasis`, `repeat_derepression`, `surrogate_marker`, and
`other_epigenetic`. They organize inputs; they do not create biological
measurements or validate the direction of a change. States are never pooled into
a youth, rejuvenation, efficacy, or safety score. A `surrogate_marker` remains a
surrogate scalar and must never be relabeled functional benefit.

The hub record `crisproff-nunez-2021` (Nuñez et al., *Cell* 2021, PMID
`33838111`) motivates asking persistence and reversibility questions about
programmable epigenetic silencing. It supplies **no rate, target, exposure,
maintenance, withdrawal, or durability calibration** to this module. The demo's
numbers are visibly synthetic and are not compound-specific defaults.

## Input schema and controlled scenarios

The input object uses `baseevidence-epigenetic-dynamics-input/1` and contains
only:

- `horizon_years` and `step_years`;
- a nonempty `scenarios` array.

Every scenario has a unique `id`, a `description`, and the same ordered `states`
array as the first scenario. State IDs, kinds, initial values, drift setpoints,
baseline drift rates, and notes must match exactly; only scenario metadata and
windows may differ. The first scenario is the arithmetic baseline for every
comparison. This signature check prevents an initial-state or baseline-drift
change from being mislabeled as an intervention effect.

Each state requires:

- a scenario-unique `id` and one of the six `kind` values above;
- `initial_value` and `drift_setpoint` in `[0,1]`;
- nonnegative finite `baseline_drift_rate_per_year`; and
- `notes`, which may be empty but cannot turn the scalar into an empirical claim.

The loader enforces bounded UTF-8 JSON, duplicate-object-key rejection, strict
fields, finite numbers (including huge-integer conversion checks), and rejection
of booleans as numbers. Excessively nested JSON raises a bounded `ValueError`
rather than leaking `RecursionError`. Limits cover scenarios, states, each window
type, steps, total output state samples, and post-withdrawal records. Non-finite
grid quotients and effective rate/multiplier products are errors.

### Output budgets

Preflight runs after validation and before simulation across **all** scenarios.
It caps state samples at `250,000` and post-withdrawal records at `100,000`.
Repeated active IDs have two additional independent budgets:

- at most `250,000` sampled active-ID references; and
- at most `20,000,000` approximate JSON bytes for those IDs.

For each intervention or exposure, the reference count is its duration
`end_step - start_step`, because its ID appears on the initial sample for each
active interval and on no terminal boundary sample. The approximate byte count
is that duration multiplied by
`len(json.dumps(id, ensure_ascii=True)) + 4`; the four-byte allowance covers
small delimiters, while escaped Unicode is charged at its actual ASCII-JSON
length. Both budgets include overlapping windows and both window types. Exceeding
either one is a pre-simulation `ValueError`, so long IDs or many full-horizon
windows cannot bypass the state-sample cap.

Every accepted report's `output_budget` records used and limiting values for all
four collections, including the delimiter allowance. These are output-size
budgets, not biological or scenario-quality limits.

## Windows, alignment, and overlap

### Intervention windows

`intervention_windows` is optional. Each window has a unique ID, aligned
`start_year` and `end_year`, and `state_targets` covering **every** state. Every
per-state entry explicitly contains:

- `target_value` in `[0,1]`; and
- nonnegative `rate_per_year`.

A zero rate has no effect and its target is inert. Multiple active interventions
add their rates and form a rate-weighted target equilibrium. A target therefore
matters only in proportion to its own positive rate. Interventions remain active
during environmental exposures.

### Environmental exposure windows

`environmental_exposure_windows` is optional. Each window has a unique ID,
aligned boundaries, and `state_effects` covering **every** state. Every entry
must explicitly provide both:

- nonnegative `drift_rate_multiplier`; and
- `drift_setpoint` in `[0,1]`.

There is no omitted-state default and no silently invented zero effect. Active
multipliers compose multiplicatively. A zero multiplier sets baseline drift to
zero; it does not set the state to zero and does not disable interventions.

If active exposures overlap, their setpoint overrides for a state must be
identical. The validator rejects overlapping different setpoints rather than
hiding an order-dependent or opaque aggregation rule. Identical overlapping
setpoints are accepted while their multipliers still compose. Disjoint exposures
may use different setpoints.

### Half-open intervals and samples

The horizon and every window boundary must align with `step_years`. Windows are
half-open `[start_year, end_year)`, so rates and setpoints are piecewise constant
on each integration interval. Samples occur at `t=0` and every aligned step.
Each sample contains each state's value and cumulative exact area, plus active
intervention and environmental-exposure IDs. IDs at a sample describe the
interval beginning there; the horizon sample has no active next interval.

Refining an aligned grid does not change the mathematical trajectory or AUC for
these piecewise-constant parameters. Tests compare coarse and fine aligned grids
at shared times within floating-point tolerance.

## Exact state equation and exact AUC

For one state, let `x` be its normalized scalar, `D` its baseline drift rate
multiplied by all active environmental multipliers, and `S` the active drift
setpoint. For each active intervention `k`, let `R_k` and `T_k` be its rate and
target. On one interval:

\[
  \frac{dx}{dt}=D(S-x)+\sum_k R_k(T_k-x).
\]

Define:

\[
  \lambda=D+\sum_k R_k,\qquad
  E=\frac{D S+\sum_k R_k T_k}{\lambda}.
\]

For interval duration \(\Delta t\), when \(\lambda>0\):

\[
  x(t+\Delta t)=E+(x(t)-E)\exp(-\lambda\Delta t).
\]

When \(\lambda=0\), the value is unchanged. The implementation computes `E`
from rates normalized by the largest active rate, avoiding overflow in the sum
and in rate-times-target products. It uses `expm1` for the relaxation factor so
small positive rates retain precision. Extreme finite rates can make the decay
factor underflow to zero; that is the numerical limiting relaxation, not an
output `Infinity`. Non-finite effective environmental products and drift rates
are rejected instead of being serialized.

The matching exact integral over the same interval is:

\[
  A=E\Delta t+(x(t)-E)\frac{1-\exp(-\lambda\Delta t)}{\lambda},
\]

and \(A=x(t)\Delta t\) when \(\lambda=0\). Equivalently, with
\(z=\lambda\Delta t\) and \(\phi(z)=(1-e^{-z})/z\), the implementation uses the
bounded form \(A=\Delta t\,[E+(x-E)\phi(z)]\), with the limiting values
\(\phi(0)=1\) and \(\phi(+\infty)=0\). **No trapezoidal AUC approximation is
used.** Cumulative `integrated_state_value_years` appears at every sample;
scenario summaries also report `time_averaged_state_value`, which is total area
divided by the horizon.

Interval areas remain the exact expressions above. Their running totals use
Neumaier compensated accumulation with separate internal raw totals and
compensation terms. Each emitted cumulative value is the compensated sum,
clamped only for last-bit excursions to `[0, elapsed_time]`; final time averages
are bounded to `[0,1]`. Thus long grids do not accumulate naive-`+=` drift such
as a constant-one trajectory exceeding its elapsed-time AUC.

Values and interval areas are convex-relaxation results bounded by their inputs
and endpoints. The implementation guards against last-bit excursions outside
`[0,1]` or `[0,step_years]` and checks that emitted equation results are finite.

## Summaries, raw withdrawal retention, and baseline-adjusted AUC

Each state summary reports initial, final, minimum, and maximum values;
integrated and time-averaged values; and raw final/min/max differences from the
initial value. Scenario comparisons use only the identical state IDs and report
current-minus-first-baseline deltas for:

- final, minimum, and maximum values;
- integrated state-value years; and
- time-averaged state value.

These are arithmetic comparisons, not safe/effective rankings.

Every intervention/state pair also gets its own
`post_withdrawal_state_shift_records` entry, including repeated pulses. With
\(x_s\) at window start, \(x_e\) at window end, and \(x_h\) at the horizon, it
reports:

- start and end values;
- raw shift during the window \(x_e-x_s\);
- `post_withdrawal_years = horizon - end_year`;
- final raw shift relative to window start \(x_h-x_s\); and
- `raw_shift_retention_fraction_at_horizon = (x_h-x_s)/(x_e-x_s)`.

The retention denominator is the **raw shift during that individual window**, so
the fraction is `null` with `undefined_zero_window_shift` when \(x_e=x_s\). A
subnormal nonzero denominator can overflow a float ratio; that case is `null`
with status `overflow`, never JSON `Infinity`. Zero follow-up is reported as zero
years, not confused with a zero denominator.

This is **RAW state-shift retention, not causal efficacy**. It may be negative
or greater than one because baseline drift, environmental exposures, and other
intervention pulses continue to act. It is not baseline-adjusted persistence and
does not measure physiological function. Baseline-adjusted AUC deltas answer a
different arithmetic question: how the integrated trajectory differs from the
first scenario. Neither metric establishes functional durability.

## Command

The committed example contains natural drift, a single pulse followed by
withdrawal, the same pulse plus an adverse environmental exposure, and repeated
maintenance pulses. It includes separate chromatin-accessibility,
lineage-identity, heterochromatin-homeostasis, repeat-derepression, and surrogate
axes. The intervention deliberately lowers the lineage-identity target while
moving other axes differently, preventing an “all axes improved” reading.

```sh
# Print deterministic strict-finite JSON without writing a file.
basehub simulate-epigenetic-dynamics \
  --scenario examples/epigenetic_dynamics_demo.json

# Write a new report; --out refuses to overwrite an existing path.
basehub simulate-epigenetic-dynamics \
  --scenario examples/epigenetic_dynamics_demo.json \
  --out artifacts/epigenetic-dynamics-report.json
```

The command performs no network access and has no browser or web-parity path.
Output schema is `baseevidence-epigenetic-dynamics-simulation/1`.

## Four-pillar regenerative-evidence boundaries

The stable regenerative-medicine desk report is
[Epigenetic/chromatin safety denominators](https://github.com/dylanstechmann/regen-workbench/blob/main/studies/epigenetic-chromatin-safety-denominators-2026-12-02/REPORT.md).
Its empirical pillars remain outside this calculator:

1. **Chromatin and heterochromatin:** actual locus/cell-specific chromatin,
   heterochromatin, repeat-expression, and persistence/reversibility measurements
   require experiments. These axes are hypothetical scalar inputs, not measured
   chromatin states or evidence of a beneficial direction.
2. **Somatic lineage fidelity:** the lineage scalar does not infer somatic
   identity, dedifferentiation, lineage conversion, delivery, or heterogeneity.
   A numerical tradeoff is not a measured lineage-failure denominator.
3. **Teratoma, dysplasia, and tumor denominators:** this model has no donor
   counts, necropsies, spatial lesions, immune context, DNA mutations, clonal
   expansion, teratomas, dysplasia, tumors, or malignant conversion. It supplies
   none of those denominators and no cancer probability.
4. **Post-withdrawal physiological function:** raw scalar retention is not
   durable tissue/organ function. The model supplies no donor, necropsy,
   teratoma/dysplasia/tumor, or functional-durability denominator required by
   the regen desk.

Every output repeats these boundaries. Rates, targets, exposures, maintenance,
and withdrawal responses are hypothetical unless externally calibrated. No
output establishes functional rejuvenation, clinical utility, or safety, and no
model result can substitute for the regenerative desk's empirical donor,
necropsy, pathological, or post-withdrawal functional evidence.

Inspect the machine-generated schema contract (`required_root_keys`, enums,
selectors, and limits) via `basehub schema --contract epigenetic_dynamics`. CLI
runs support `--out` (via `atomic_io.write_exclusive_atomic`), `--quiet`, and
`--summary`.
