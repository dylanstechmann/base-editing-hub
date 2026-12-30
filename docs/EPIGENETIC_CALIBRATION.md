# Donor-aware epigenetic relaxation calibration and evidence readiness

## Scope and non-claims

`calibrate-epigenetic-dynamics` is a **pure-standard-library, deterministic,
offline, research-only CLI**. It fits explicit longitudinal records for
independent normalized axes and separately audits a required biological
evidence ledger. It complements, but does not replace or generalize,
[`simulate-epigenetic-dynamics`](EPIGENETIC_DYNAMICS.md).

A fitted `effective_target` and `effective_rate` describe only one declared
constant-condition segment. They are **not** separate intervention and drift
parameters, a post-withdrawal rate, a durability estimate, a population rate,
or a clinical effect. The tool does not fit coupled axes, estimate a youth or
rejuvenation score, infer tissue function, or convert a surrogate into a
functional benefit. DNA sequence, permanent clone fitness, chromatin state,
lineage identity, oncogenic outcomes, and physiological function remain
separate evidence domains.

The committed demo and all software-test records are explicitly **synthetic**.
Their donor labels organize software fixtures; they are not people, animals,
cell lines, or biological replicates. Exact recovery from equation-generated
fixtures tests the optimizer only. It is not biological calibration,
biological validation, or evidence of an intervention effect.

## Input schema and bounded records

Input schema: `baseevidence-epigenetic-calibration-input/1`.
Output schema: `baseevidence-epigenetic-calibration/1`.

The root contains only `schema_id`, `dataset_id`, `provenance`,
`parameter_bounds`, `axes`, `series`, and `evidence_ledger`. The JSON loader
rejects duplicate object keys, non-UTF-8 input, NaN/Infinity, excessive nesting,
and files over 10,000,000 bytes. Numeric validators reject booleans, non-finite
values, and integers too large to convert to finite floats. Serialized reports
are strict-finite JSON and are capped at 20,000,000 bytes.

Dataset and every axis provenance require:

- `record_kind`: `synthetic` or `measured`;
- `source_description` and `assay`;
- `value_unit`: `normalized_fraction` for calibrated axes; and
- `time_unit`, which must agree across the dataset, axis, and series window.

No record is fetched or created by the command. A `measured` label is only an
input declaration echoed and gated by the software; it is not independently
authenticated. The committed example is visibly synthetic throughout.

### Axis and series identity

Each axis has a unique `axis_id`, one of the six epigenetic-state kinds used by
the simulator, and its own provenance. Every declared axis must have at least
one series and exactly one chromatin-longitudinal ledger entry.

Each series requires:

- globally unique `series_id`, explicit `donor_id`, and a declared `axis_id`;
- `initial_conditions.reference_value` in `[0,1]` plus a description;
- one intervention/exposure `window` with an ID, bounded start/end in the
  declared time unit, a description, and
  `constant_single_axis_conditions: true`; and
- ordered observations with finite times and values in `[0,1]`.

The first observation must occur at `window.start_time` and exactly equal the
reference value. All observations must remain inside the single window. Times
must be strictly increasing, distinct, and deduplicated. Irregular sampling is
supported; a nonzero window origin is subtracted before fitting. Observations
outside the interval, coupled interventions, changing targets, and piecewise
windows are not silently pooled into another model.

Limits are 16 axes, 256 series, 512 observations per series, 4,096 total
observations, and 32 method-limitation entries. Reports retain per-series
records, per-donor summaries, used/limit budget metadata, and bounded optimizer
work rather than echoing unbounded observation arrays.

## Exact equation and deterministic bounded objective

Within one series, let `t = observation_time - window.start_time` and let `x0`
be the validated initial/reference value. The only fitted equation is:

\[
  x(t) = T + (x_0 - T)e^{-rt}.
\]

`T` and `r` are reported as **effective single-segment** parameters. Rates have
unit `1/<axis time_unit>`; targets remain normalized fractions. Input bounds
require `0 <= target_min < target_max <= 1` and
`1e-12 <= min_rate_per_time_unit < max_rate_per_time_unit <= 1e6`.

The objective is the uniform, unweighted sum of squared residuals between
observations and this exact prediction. There is no measurement-error model,
weight-derived significance claim, p-value, confidence interval, posterior, or
causal estimand. RMSE, maximum absolute residual, SSE, observed range, and
`r * final_elapsed_time` are descriptive diagnostics. If relative RMSE or that
final product overflows a finite float, the corresponding report value is
`null` with `overflow` status and adequacy is conservatively false rather than
emitting JSON Infinity.

For a candidate rate, define:

\[
  q_i = 1-e^{-rt_i},\qquad b_i=x_0e^{-rt_i},\qquad
  x_i=b_i+Tq_i.
\]

The implementation profiles the bounded target with the analytic linear solve
`clip(sum(q_i * (observed_i-b_i)) / sum(q_i^2), target_min, target_max)`.
It evaluates 40 log-spaced rate-grid points, then applies at most four
deterministic bracketed golden-section refinements with at most 72 iterations
per refined interval and a `1e-11` log-rate tolerance. All work and emitted
iteration/evaluation counts are bounded. This is a bounded grid-and-local
search heuristic, **not a proof of a global optimum**. Active target/rate
bounds, local-refinement termination, and iteration limits are reported.

## Insufficient data and identifiability fail closed

A series returns `insufficient_data` with null parameters and residuals when it
has fewer than four observations. Pre-fit degenerate constant, two-level, and
single-informative-point records return `not_identifiable` with null parameters
rather than inventing `T` and `r`. In particular, repeated reference values
plus one informative endpoint can have an exact zero-residual alias but still
cannot identify both parameters. Post-fit plateau-like records may retain
`exploratory_fit` parameters, but they are explicitly inadequate and
`limited_identifiability_or_fit_quality`, never biological validation. Zero RMSE
is therefore never treated as proof of identifiability.

Other series may yield an `exploratory_fit` with explicit limitations. The
`adequate_for_research_parameterization` flag is true only when all of these
software heuristics pass:

- no active target/rate bound;
- no nonmonotone model-mismatch warning or final plateau-like warning;
- observed range at least `0.05` normalized-state units;
- RMSE at most `0.02` and at most 10% of observed range;
- maximum absolute residual at most `max(0.02, 10% of observed range)`;
- no consecutive same-sign residual run above `max(1e-10, 0.1% of observed range)`, a conservative structured-wrong-model guard;
- `r * final_elapsed_time >= 0.25`; and
- the bounded refinement reaches its log-rate tolerance.

These thresholds are descriptive software guards, not statistical confidence,
biological validation, or an acceptable-error standard for any experiment.
Early-slope-only, plateau-dominated, nonmonotone, wrong-model, boundary-limited,
and high-iteration records remain explicitly limited even when a numerical
curve is returned.

## Donor structure, residuals, and prohibited pooling

Every series fit echoes donor, series, axis, initial conditions, window,
provenance-linked units, observed `n`, informative/distinct-value counts,
residual diagnostics, bounds, optimizer status, and fit-quality limitations.
One series has `independent_donor_count: 1`; its timepoints never increment
that count.

Per-donor summaries retain contributing series IDs, fitted/adequate series
counts, means/medians/min/max/ranges of effective series rates and targets, and
between-series spread. Axis summaries report medians and ranges across **donor
means**. These are descriptive summaries only. No donor-pooled fit is performed
and no pooled rate or target is labeled a population estimate. Reports also
state `timepoints_are_independent_donors: false` and
`pooled_population_rate_estimated: false`.

A declared axis has adequate multi-donor support and quality only when at least
two independent fitted donors contribute and every series on that axis passes
the adequacy guards above. Sparse or failed series therefore block that axis's
support gate rather than disappearing from the denominator.

## Required independent biological evidence ledger

`evidence_ledger` is mandatory even when every entry is unassessed. Missing
direct measurements use `status: not_assessed`. Present but weak, short,
single-donor, or uncontrolled evidence uses `insufficient`.
`sufficient_for_research_parameterization` does not override missing fields,
weak denominators, or synthetic provenance. Unknown counts and denominators
remain JSON `null`, never zero.

The schema and independent gates cover:

1. **Measured longitudinal chromatin for every calibrated axis.** Each entry
   declares measured provenance, at least two independent donors, at least two
   longitudinal measurements per donor, and positive initial/final
   denominators. Locus/cell-specific chromatin, heterochromatin, repeat, QC,
   comparators, and persistence limitations remain explicit.
2. **Lineage identity fidelity.** Initial and retained identity cell counts
   and positive denominators, at least two donors, and a declared matched
   comparator are required for the research evidence-completeness gate. Counts
   cannot exceed denominators.
3. **Oncogenic safety evidence.** The ledger requires exposure and follow-up
   duration; initial/final neoplasia, teratoma, dysplasia, and tumor counts
   with denominators; at least two independent biological units; a comparator;
   and complete enrolled, dosed, surviving, early-death, necropsied, and
   excluded animal accounting. The accounting must reconcile enrolled animals
   with surviving plus early deaths plus excluded, and necropsied animals
   cannot exceed surviving plus early-death animals. For animal evidence, the
   initial denominator must equal dosed animals and the final denominator must
   equal necropsied animals. Cell-only or unassessed evidence cannot satisfy
   this research-readiness gate.
4. **Tissue function.** A prespecified independent-unit functional endpoint,
   exposure duration, initial/final functional counts and positive
   denominators, at least two biological units, and a matched comparator are
   required. A normalized axis is not a functional endpoint.
5. **Post-withdrawal functional durability.** Separate from the tissue-function
   gate, this requires a prespecified endpoint, exposure and post-withdrawal
   duration, at least two post-withdrawal measurements per independent unit,
   initial/final denominators, attrition and rebound counts, at least two
   biological units, and a matched comparator. Attrition cannot exceed the
   initial denominator, rebound cannot exceed the final denominator, and final
   denominator plus attrition cannot exceed the initial declared cohort.
6. **Provenance and method limitations.** Nonempty limitations are mandatory;
   each evidence entry also carries its own limitations and provenance.

Evidence gates output `not_assessed`, `insufficient`, `synthetic_only`, or
`measured_complete_for_research_parameterization`, plus a boolean and blocking
reasons. Missing and weak evidence preserve `not_assessed` and `insufficient`
first; `synthetic_only` applies only to otherwise-sufficient evidence blocked
by synthetic provenance. A synthetic dataset root **or any synthetic calibrated
axis** forces every empirical research-parameterization gate false with an
explicit reason, even when the ledger itself is complete and measured. The demo
therefore remains `not_assessed` for all five empirical gates. A complete gate
means only that declared research evidence fields and denominators are present
and internally consistent; it does not mean that the underlying result is
safe, beneficial, independent, or clinically persuasive.

The stable evidentiary boundary is the regen-workbench
[Epigenetic/chromatin safety denominators report](https://github.com/dylanstechmann/regen-workbench/blob/main/studies/epigenetic-chromatin-safety-denominators-2026-12-02/REPORT.md).
Its four non-clock pillars remain necessary. Clock changes, surrogate shifts,
and exact equation fits do not satisfy them.

## Overall parameterization and readiness gates

`parameterization_status` is:

- `synthetic_only` whenever the dataset or any calibrated axis is synthetic;
- otherwise `insufficient_data` when no series produces a fit; or
- otherwise `exploratory_fit` for measured-provenance inputs.

`biologically_calibrated` can be true only when dataset and axis provenance are
measured, every declared axis has adequate multi-donor longitudinal support and
fit quality, and **all five** biological evidence-completeness gates pass.
Even then, the output says this is research parameterization, not biological
validation or readiness for human use. The demo remains `synthetic_only` with
`biologically_calibrated: false`.

Separate biological claim gates always remain
`not_established_by_this_tool` for chromatin fidelity, functional
rejuvenation, physiological durability, oncogenic safety, clinical safety, and
clinical efficacy. Corresponding readiness booleans, including
`clinical_ready`, remain false. Curve-fit RMSE never promotes these gates.

## Command

```sh
# Print deterministic strict-finite JSON without writing a file.
basehub calibrate-epigenetic-dynamics \
  --dataset examples/epigenetic_calibration_demo.json

# Write a new report; --out refuses to overwrite an existing path.
basehub calibrate-epigenetic-dynamics \
  --dataset examples/epigenetic_calibration_demo.json \
  --out artifacts/epigenetic-calibration-report.json
```

The command performs no network access and has no browser or web-parity path.
Output is also printed to stdout (unless `--quiet` is given alongside `--out`;
`--summary` emits a compact status JSON summary). `--out` uses
`atomic_io.write_exclusive_atomic` (respecting process `umask`, with exclusive
hard-link and `O_CREAT | O_EXCL` fallback), so an existing report is never
clobbered, including a racing writer. Validation and output errors use the
normal bounded CLI error path rather than a traceback. Inspect the
machine-generated contract via `basehub schema --contract epigenetic_calibration`.
