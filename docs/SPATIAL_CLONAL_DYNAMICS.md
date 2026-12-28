# Spatial clonal-dynamics sensitivity simulator

## Scope and evidence boundary

`simulate-spatial-clonal-dynamics` is a **pure-standard-library, offline,
CLI-only** deterministic scenario calculator. It extends the separate
[`simulate-clonal-dynamics`](CLONAL_DYNAMICS.md) fixed-population model with
normalized regional masses, region-and-clone exposure multipliers, synchronous
directed movement, and explicit surveillance partitions. The older simulator,
its schema, examples, and numerical behavior are unchanged.

This is hypothetical scenario arithmetic, **not calibrated biology**. Regions
are labels on a directed rate network, not geometric tissues. The model does
not estimate absolute cell counts, delivery efficiency, true spatial extent,
migration observations, tissue function, malignant conversion, neoplasia,
metastasis, clinical risk, or clinical readiness. Surveillance coverage is not
assay sensitivity or a probability, and non-detection is not absence.

The separate [`assess-clonal-evidence`](CLONAL_SPATIAL_EMPIRICAL.md) command
accepts declared independent-unit direct empirical measurements rather than
this model's normalized global masses. It does not invoke this simulator,
reuse its bound functions, or treat simulator surveillance as measured
sensitivity. Regional empirical bookkeeping uses `min(N,U+L-1)` only for direct
measured zero counts with known positive N, known U, and integer L; a complete
all-required regional zero set has a separate unit sample formula. These are
not this simulator's surveillance bounds and are not population prevalence,
confidence intervals, absence, or true spatial extent. Synthetic and model-
inference records remain unable to satisfy measured empirical gates, and no
biological or clinical readiness is emitted.

## Normalized state and exact operator split

For region \(r\) and clone \(i\), \(m_{r,i}\) is **global cell mass**: the
fraction of the entire modeled cell population in that region-and-clone state.
At initialization and after every update,

\[
  \sum_r\sum_i m_{r,i}=1.
\]

Initial `initial_global_cell_fraction` values across **all regions and clones**
must sum to one within `1e-12` and are normalized once. Every region in a
scenario has the same clone IDs and exactly matching role, locus,
`altered_alleles_per_cell`, and baseline growth. Initial regional masses may be
zero. There is no mutation or clone generator. A globally zero clone remains
zero, but directed movement can introduce an existing clone into a region where
that clone initially has zero mass.

Each aligned integration step uses documented **first-order operator
splitting**: exact global replicator selection first, then synchronous
conservative directed movement per clone. This is not a coupled spatial ODE.
The split and sampled detection times are grid dependent.

### 1. Exact global selection with regional exposures

Let \(g_i\) be clone baseline net growth per year and \(u_{r,i}(t)\) the product
of all active region-\(r\) exposure multipliers for clone \(i\). Full-coverage
neutral windows supply multiplier one; overlapping windows multiply. For step
length \(\Delta t\),

\[
  w_{r,i}=m_{r,i}(t)\exp(g_i\Delta t\,u_{r,i}(t)), \qquad
  a_{r,i}=\frac{w_{r,i}}{\sum_s\sum_j w_{s,j}}.
\]

The normalizer is global across every region-and-clone state. A zero exposure
multiplier makes effective growth zero; it does not zero cell mass. The
implementation composes overlapping multipliers by compensated summation of
their natural logs rather than forming a potentially overflowing float
product. Zero baseline growth or any zero multiplier short-circuits to a zero
exponent, while tiny nonzero growth retains its log magnitude. A clear
`ValueError` is raised if the true effective exponent exceeds the finite float
range.

### 2. Synchronous conservative directed movement

Movement acts independently on each clone's post-selection vector \(a_i\).
For source region \(r\), overlapping active edges are first added. Let
\(q_{r\to s,i}\ge0\) be the summed directed edge rate and
\(R_{r,i}=\sum_{s\ne r}q_{r\to s,i}\). The source retains

\[
  \operatorname{retain}_{r,i}=\exp(-R_{r,i}\Delta t),
\]

and its total outgoing fraction is
\(1-\exp(-R_{r,i}\Delta t)\). Edge \(r\to s\) receives the outgoing fraction
split by \(q_{r\to s,i}/R_{r,i}\):

\[
  m'_{r,i}=a_{r,i}e^{-R_{r,i}\Delta t}
           +\sum_{s\ne r}a_{s,i}
             (1-e^{-R_{s,i}\Delta t})\frac{q_{s\to r,i}}{R_{s,i}}.
\]

All destinations are computed synchronously from the same post-selection
state, not updated in place. Thus movement conserves each clone's global mass
while regional totals can change. An empty edge list is immobile coverage.
Self edges, unknown endpoints, and duplicate directed edges within one window
are errors; the same directed edge in overlapping windows adds.

## Finite logs, underflow, and structural zero

Positive states are represented internally by finite natural logs. Selection
uses max-shifted log-sum-exp over the full global state. Movement uses
log-domain retention, outgoing fractions, and rate splits, including a
high-precision standard-library fallback when a tiny outgoing product cannot
be represented as an ordinary float. Positive movement into a zero destination
therefore remains a positive log state even if its displayed linear float is
zero.

A `null` log means structural zero or an undefined zero-regional-total ratio,
as identified by the accompanying linear field. A finite log with a
`*_float_underflow: true` flag means a **positive** state whose linear display
underflowed to `0.0`; it is not extinction. Positive initial states are never
silently flushed. Strict output encoding rejects NaN and Infinity.

## Strict input schema

The root object is exactly:

- `schema_id`: `baseevidence-spatial-clonal-input/1`;
- `horizon_years` and `step_years`, with an aligned horizon and at most 10,000
  steps;
- `ploidy`: integer `1` or `2`; and
- a nonempty, bounded `scenarios` array.

Each scenario requires a unique `id`, `description`, `regions`, and
`movement_windows`. Each region requires:

- a scenario-unique `id`;
- `surveillance_cell_fraction` in `[0,1]`;
- `detection_threshold_cell_fraction`, an exact map for every tracked locus in
  that region, with values in `[0,1]`;
- a nonempty `clones` array; and
- `exposure_windows` whose union covers every integration interval.

Each clone requires `id`, one of the six existing roles (`resident`,
`preexisting_somatic`, `intended_clean`, `unintended_bystander`,
`unintended_off_target`, `other_engineered`), `locus`,
`initial_global_cell_fraction`, integer `altered_alleles_per_cell` from zero to
ploidy, `baseline_net_growth_per_year`, and `notes` (which may be empty).
Growth absolute values, nonnegative exposure multipliers, and nonnegative edge
rates are bounded by `1e6`.

An exposure window has `id`, aligned `start_year`/`end_year`, and
`clone_net_growth_multipliers` covering every clone in that region exactly.
`notes` is optional. Windows are half-open `[start_year, end_year)` and may
overlap; overlap multiplies multipliers. Exposure IDs are unique within their
region.

`movement_windows` is a scenario-level array. Every window has a
scenario-wide unique `id`, one `clone_id`, aligned half-open bounds, and an
`edges` array. Each edge is exactly `{from, to, rate}`. Every clone's window
union must cover every integration interval; use a full-grid empty edge list
for an immobile clone. Overlapping windows and edges add rates.

The loader reads at most `MAX_INPUT_BYTES + 1` bytes (10,000,001 bytes) rather
than materializing an unbounded file, rejects oversized input, and enforces
UTF-8 JSON, duplicate-object-key rejection, finite-number checks,
boolean-versus-number checks, required and unknown fields, ID uniqueness,
exact locus maps, initial sums, aligned windows, and full interval coverage.
Excessive JSON nesting becomes the controlled error `JSON nesting is too
deep`. Separate caps bound scenarios, regions, clones, windows, edges, steps,
and total regional-clone samples.

### Active-ID and serialized-output resource bounds

Before simulation, the validator analytically counts every sampled active-ID
reference for every region exposure and clone movement across all scenarios.
A window spanning \(N\) integration intervals contributes \(N\) references;
the horizon sample contributes none. Budgets are 250,000 references and
4,000,000 raw ID characters, so long overlapping IDs fail before sample-list
or giant-string allocation. Actual counts and limits appear in
`resource_usage`.

`encode_spatial_clonal_dynamics` uses incremental `JSONEncoder.iterencode`
into a bounded bytearray and enforces `MAX_REPORT_BYTES = 64,000,000`,
including the trailing newline. It aborts with a clear `ValueError` when the
next serialized chunk would exceed the cap instead of constructing an
unbounded report string. The raw active-ID character budget does not attempt
to predict JSON escaping; the serialized byte cap is the final output guard.

## Sampled output

Output schema is `baseevidence-spatial-clonal-simulation/1`. Samples occur at
time zero and every grid point. `active_exposure_window_ids` is region-scoped;
`active_movement_window_ids` is clone-scoped. They list windows governing the
next half-open integration interval, so both are empty at the final horizon.

### Regional and global quantities

For regional total \(T_r=\sum_i m_{r,i}\), within-region fraction and VAF are

\[
  f_{r,i}=\begin{cases}m_{r,i}/T_r,&T_r>0,\\\text{null},&T_r=0,
  \end{cases}
  \qquad v^{\mathrm{region}}_{r,i}=f_{r,i}\,a_i/p,
\]

where \(a_i\) is altered alleles per cell and \(p\) is ploidy. Regional VAF is
also `null` when regional total is zero. Global clone mass and VAF are

\[
  M_i=\sum_r m_{r,i}, \qquad v^{\mathrm{global}}_i=M_i a_i/p.
\]

Each `regions[region_id].clones[clone_id]` sample reports global mass,
within-region fraction, and regional VAF with logs and underflow flags.
`global_clones[clone_id]` reports global mass and VAF with logs and underflow
flags. Regional total masses are explicit; no regional average is calculated.

Every region and the global sample includes all six role mass totals and
separate intended-clean and unintended-edit totals. Unintended edit is the
log-domain sum of bystander and off-target roles; `other_engineered` remains a
separate role. Regional role/aggregate values are global masses located in
that region, not within-region fractions.

### Surveillance partition and detection bounds

For region surveillance coverage \(c_r\), each region reports

\[
  E_r=c_rT_r, \qquad U_r=(1-c_r)T_r,
\]

as `evaluated_global_cell_fraction` and
`unevaluated_global_cell_fraction`, with logs and underflow flags. Coverage is
a deterministic partition only, not sensitivity or probability.

Detection for region \(r\), clone \(i\) requires positive surveillance
coverage and a positive within-region clone state at or above its locus
threshold. Positive thresholds use a documented absolute log equality
tolerance of `1e-12`, so representable rounding at an ordinary ratio equal to
the threshold does not spuriously suppress detection. A zero threshold detects
every positive clone with positive coverage, matching the original clonal
contract; a structural zero is not detected.

Below-threshold and not-evaluated threshold-observable fields are `null`.
Wild-type altered-allele VAF stays zero even when its clone-cell threshold is
met.

Let \(d_{r,i}\in\{0,1\}\) indicate that all detection conditions hold. The
global detected lower bound is

\[
  L_i=\sum_r d_{r,i}m_{r,i}c_r.
\]

Only threshold-met covered regional mass contributes. The unresolved upper
bound is

\[
  B_i=\sum_r\left[d_{r,i}m_{r,i}c_r
      +m_{r,i}(1-c_r)+(1-d_{r,i})m_{r,i}c_r\right].
\]

Thus the upper bound includes detected mass, **all** unevaluated clone mass,
and evaluated clone mass below threshold or otherwise not detected. It is
conservative and generally equals true global clone mass; it is not a spatial
extent estimate. Both bounds have linear values, logs, and underflow flags.
After computing those documented components, a **roundoff-only conservative
guard** clamps the lower log to no more than the global-mass log and the upper
log to no less than the global-mass log. Linear values and underflow flags are
then recomputed from the clamped logs. Thus emitted linear/log representations
always satisfy `lower <= true <= upper`; the guard does not otherwise change
the observability model. Initial/final/max summaries retain both bounds.

`sampled_threshold_positive_region_ids` and its count list regions meeting the
full detection rule at that sample. `unevaluated_region_ids` lists every
region with coverage less than one, including partially evaluated regions,
regardless of whether that clone currently has positive mass there. These are
observability labels, not biological extent or risk.

## Summaries and baseline comparisons

`region_clone_summary` retains initial, final, and maximum global mass,
within-region fraction, and regional VAF for each region-and-clone, with logs
and underflow flags. `global_clone_summary` retains the corresponding global
mass, global VAF, detected lower bound, and unresolved upper bound. Maxima use
logs rather than underflowed linear displays.

`first_sampled_regional_threshold_year` and
`first_sampled_detected_threshold_year` are the first sampled grid points
meeting the respective detection conditions. They are grid-censored, not exact
crossing times; refinement can change the timestamp.

Every non-baseline scenario is compared only with the first scenario.
Comparability requires matching clone ID, role, locus, altered alleles per
cell, baseline growth, region IDs, **exact** surveillance coverage, and exact
regional detection threshold maps in every region. Missing clones return
`unmatched`; identity differences return `incompatible_identity`; region
differences return `incompatible_region_definitions`; coverage differences
return `incompatible_surveillance_coverage`; and threshold-map differences
return `incompatible_detection_thresholds` with mismatched region IDs.
Incompatible or missing records have `deltas: null` rather than silently
comparing different biology or observation conditions.

Compatible comparisons contain final global mass/VAF and lower/upper-bound
deltas, plus final regional global-mass, within-region-fraction, and
regional-VAF deltas for every region. Ordinary deltas are scenario minus
baseline. If either linear operand underflowed, `linear_delta` is `null`,
status is `underflowed_operand`, and `log2_ratio` is retained from finite logs.
A zero-total within-region operand gives null linear values and
`undefined_zero_regional_total`. Structural-zero logs give a null log2 ratio.
No region averaging, safe/unsafe ordering, or clinical ranking is performed.

## Commands and synthetic demonstration

The committed demo contains three visibly synthetic scenarios with arbitrary
values and no compound parameters:

1. `synthetic-no-edit-baseline`;
2. `synthetic-region-edit-off-target-immobile`, with region-A intended and
   off-target masses, unequal surveillance, and empty movement edges; and
3. `synthetic-region-edit-off-target-directed-movement`, with the same initial
   state and surveillance but directed movement for intended and off-target
   clones.

```sh
# Print deterministic strict JSON; no network or file write.
basehub simulate-spatial-clonal-dynamics \
  --scenario examples/spatial_clonal_dynamics_demo.json

# Also write a new report. Existing paths are never overwritten.
basehub simulate-spatial-clonal-dynamics \
  --scenario examples/spatial_clonal_dynamics_demo.json \
  --out artifacts/spatial-clonal-report.json
```

The command prints the same JSON to stdout with or without `--out`. Output is
UTF-8, sorted-key, finite strict JSON with a trailing newline, incrementally
bounded to 64,000,000 serialized bytes. `--out` creates parent directories as
needed and uses exclusive no-clobber creation.

Focused verification:

```sh
PYTHONPATH=src python3 -B -m unittest tests.test_spatial_clonal_dynamics -v
ruff check src tests
```

Tests independently calculate two-clone replicator selection, directed-edge
transfer, and the discrete two-state bidirectional solution; refine that
solution toward the continuous symmetric limit; and exercise neutral
conservation, zero clones, exposure/edge overlap, tiny-growth log-domain
exposure composition, multi-clone three-region fan-in/fan-out conservation,
tiny-rate log preservation, extreme finite JSON, VAF/roles, randomized and
targeted surveillance-bound invariants, threshold equality/zero semantics,
threshold/coverage comparison failures, active-ID and final-byte caps,
bounded/deep JSON input, deterministic replay, and CLI stdout/no-clobber
behavior.

## Static claims and limitations

Every report has machine-readable `claim_assessment` entries for
`spatial_delivery_editing`, `clone_movement`, `tissue_function`,
`oncogenic_outcomes`, and `clinical_readiness`. Every entry is always
`status: not_assessed`, `claim_supported: false`, with blocking reasons.
Scenario arithmetic cannot satisfy these empirical gates.

The report repeats its limitations: normalized mass only; no absolute counts,
geometry, distance, mutation, immunity, lineage/epigenetic/pigmentation
coupling, tissue function, malignant conversion, neoplasia, metastasis, or
clinical risk; first-order movement approximation and grid dependence;
hypothetical values; thresholds distinct from assay sensitivity; coverage
distinct from sensitivity/probability; non-detection distinct from absence;
and observability distinct from true extent, metastasis, or risk.

Inspect the machine-generated schema contract (`required_root_keys`, enums,
selectors, and limits) via `basehub schema --contract spatial_clonal_dynamics`.
CLI runs support `--out` (via `atomic_io.write_exclusive_atomic`), `--quiet`,
and `--summary`.
