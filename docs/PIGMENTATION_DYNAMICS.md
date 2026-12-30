# Regional skin-pigmentation state dynamics

## Scope, units, and non-claims

`simulate-pigmentation-dynamics` is a **pure-standard-library, deterministic,
offline, CLI-only, research-only** scenario calculator. It preserves separate
named-region trajectories for normalized signaling, old pigment, and new pigment
under time-windowed synthetic UV input and independent hypothetical signaling
interventions.

The output is **not** shade, color, a physical melanin concentration, an
appearance score, SPF, photoprotection, DNA damage, mutation, melanoma, cancer
probability, cosmetic efficacy, or clinical readiness. No eumelanin or
pheomelanin subtype is modeled or biologically validated. The only pool labels
are `old` and `new` normalized indices; they are not chemical subtype labels.
All committed demo values are visibly synthetic and uncalibrated.

Input schema: `baseevidence-pigmentation-dynamics-input/1`.
Output schema: `baseevidence-pigmentation-dynamics-simulation/1`.

The root declares `time_unit` and `uv_input_unit`; the example uses
`synthetic_time_unit` and `synthetic_uv_input_unit`. Rates are inverse declared
time units unless the UV conversion rate is explicitly per declared UV input
unit. There is no network path, external-record creation, or browser/web-parity
path.

The separate
[epigenetic-state simulator](EPIGENETIC_DYNAMICS.md) and
[donor-aware calibration command](EPIGENETIC_CALIBRATION.md) do not supply
parameters or evidence to this model. Pigment pools, reversible signaling,
permanent DNA fractions, chromatin state, clonal fitness, tissue function, and
oncogenic outcomes remain distinct evidence domains.

Direct measured pigmentation evidence is separate from this skin-region pool
arithmetic: `basehub assess-pigmentation-evidence --dataset
examples/pigmentation_empirical_demo.json` audits seven independent native gates
(visible color, melanocyte/melanin state, clonal/spatial distribution,
genomic/chromatin safety, target-tissue function, oncogenic outcomes, and
post-withdrawal durability). Simulator output, pigment pools, static fractions,
UV input, and proxies cannot satisfy those empirical gates; tissue and species
scopes never transfer, and proxy/unselected/QC-only/non-selected IDs are
inventoried but do not satisfy measured coverage. Cross-domain reports must
declare identical `treated_arm_ids` across D1-D7 and identical D1-D5/D7 core
comparator arm sets; D6 must retain those core comparators and may add only
declared `positive_hazard_reference` extras. D4 required-batch balance
uses distinct required observation cells and flags conflicting same-cell
batches; clone provenance must be direct measured, and is enforced even when
clones are declared or clonal evidence is present with
`clonal_applicability: false`; D6 hazard confirmation is
direct-pathology-only, with dosed `hazard_control` distinct from declared
`positive_reference`; D7 washout completion is strictly after both primary
horizon and withdrawal start. Mixed arithmetic is exact via stdlib `Decimal`,
4000-digit integer parsing is interpreter-independent, and 500,000 observation
lookups are charged before every bucket match
(`used == match_calls == sum(by_domain)`) alongside the 200,000
required-combination budget. Complete-looking declarations reach at most
`eligible_for_scoped_human_review`, with readiness always false. See
[`PIGMENTATION_EMPIRICAL.md`](PIGMENTATION_EMPIRICAL.md).

## Input schema and bounded validation

The root contains only:

- `schema_id`, `time_unit`, `horizon_time_units`, `step_time_units`, and
  `uv_input_unit`;
- root `provenance` (`record_kind: synthetic|measured` plus a source
  description);
- a nonempty `scenarios` array; and
- the mandatory three-part `evidence_ledger` described below.

The loader rejects non-UTF-8 input, duplicate object keys, NaN/Infinity,
excessive nesting, non-object roots, and files over 10,000,000 bytes. Numeric
validators reject booleans, non-finite values, and integers too large to convert
to finite floats. Unknown and missing fields are errors at every schema level.
Reports use `allow_nan=False` and are limited to 20,000,000 serialized bytes.

Limits include 8 scenarios, 8 regions per scenario, 16 loci per region, 32
windows of each kind per region, 10,000 steps, 50,000 regional samples, 20,000
withdrawal records, 100,000 sampled active-ID references, and 10,000,000
approximate sampled active-ID JSON bytes. Active-window ID byte accounting uses
escaped JSON length plus a four-byte delimiter allowance for every active
interval. These are software output/work budgets, not biological plausibility
limits.

The horizon and all window boundaries must align with the step grid. Windows
are half-open `[start_time, end_time)`, with `0 <= start < end <= horizon`.
Overlaps are explicitly resolved by additive UV input, additive signaling rates,
and rate-weighted targets as defined below. Active IDs at a sample describe the
interval beginning there; no ID is active on the terminal next interval.

## Static genotype/edit and spatial coverage

Every region requires its own initial pools, rates, `spatial_coverage`, and
`static_edit_coverage`. Each locus carries nullable direct cell fractions for:

- `intended_clean_cell_fraction`;
- `bystander_cell_fraction`;
- `off_target_cell_fraction`; and
- `pre_existing_clone_cell_fraction`.

Separate nullable `bulk_intended_allele_fraction` and
`bulk_off_target_allele_fraction` fields prevent bulk allele measurements from
being silently relabeled as direct cell fractions. Direct categories are
**independent marginal fractions**, not declared mutually exclusive categories;
the simulator never sums them into a clean-cell or unsafe-cell total. Numeric
values must lie in `[0,1]`. `not_assessed` and `unevaluable` values remain JSON
`null`, never zero. A numeric fraction requires a declared synthetic/measured
evaluation status.

Spatial area has an explicit value/unit/provenance when supplied. Evaluable cell
coverage is separately nullable with `not_assessed`, `unevaluable`,
`synthetic_declared`, or `measured_declared` status. Reports preserve these
values per region and list missing/unevaluable region IDs. There is no
area-weighted or cell-weighted mean and no inference of spatial uniformity from
mosaic arithmetic.

**Static genotype/edit metadata has no model edge to signaling or pigment.**
Changing only a static intended-clean fraction does not change any trajectory.
A signaling response requires a separate explicit UV or hypothetical
intervention window. The report always states that
`sequence edit -> expression -> melanogenesis -> appearance` coupling is
unassessed without separate measured evidence.

## Signaling: exact bounded relaxation and exact AUC

For region \(r\), let \(S_r\in[0,1]\) be normalized signaling and \(k_{0,r}\)
its nonnegative baseline return rate toward zero. A UV window \(u\) declares:

- input rate \(I_u\), in declared UV input units per time unit;
- conversion \(c_u\), giving effective signaling rate \(k_u=I_u c_u\); and
- target \(U_u\in[0,1]\).

An independent hypothetical intervention \(j\) declares rate \(k_j\) and target
\(T_j\in[0,1]\). On one constant interval:

\[
  \frac{dS_r}{dt}
  = k_{0,r}(0-S_r)
  + \sum_u k_u(U_u-S_r)
  + \sum_j k_j(T_j-S_r).
\]

Define total rate and rate-weighted equilibrium:

\[
  \lambda_S = k_{0,r}+\sum_u k_u+\sum_j k_j,
  \qquad
  E_S = \frac{\sum_u k_u U_u+\sum_j k_j T_j}{\lambda_S}.
\]

The baseline target zero is included through \(k_{0,r}\). If \(\lambda_S=0\),
signaling and its AUC are respectively \(S_r\) and \(S_r\Delta t\). Otherwise,
for interval duration \(\Delta t\):

\[
  S_r^+ = E_S + (S_r-E_S)e^{-\lambda_S\Delta t},
\]

\[
  A_S = E_S\Delta t + (S_r-E_S)
        \frac{1-e^{-\lambda_S\Delta t}}{\lambda_S}.
\]

The implementation uses normalized rate weights to avoid overflow in total
rate/equilibrium calculations, `expm1` for small-exponent accuracy, and bounded
limiting forms when an extreme exponent overflows to numerical infinity. The
decay exponent is formed directly as
`(maximum_rate * interval_duration) * scaled_rate`, so a potentially infinite
total rate is never materialized before the duration product. Zero and infinite
exponent limits are explicit; finite exponents retain their exact transition
and exponent-based AUC, including positive finite subnormal AUCs. This is exact
relaxation on every piecewise-constant interval, **not Euler integration**.

Cumulative UV input is independent of the signaling AUC:

\[
  A_{\mathrm{UV}} = \sum_u I_u\Delta t.
\]

It is summed exactly for every interval and reported per region. UV input AUC
is not a wavelength-resolved dose, CPD/mutation burden, or cancer metric.
Non-finite effective UV signaling rates or non-finite cumulative UV AUC are
validation/runtime errors rather than emitted `Infinity`.

## Separate old and new pigment pools

For each region, old \(O_r\) and new \(N_r\) pool indices each remain in
`[0,1]`. They are not concentrations or appearance scores.

### Old pigment

Old pigment represents pre-existing pool index at scenario start and clears
independently of signaling and new production:

\[
  \frac{dO_r}{dt}=-c_{\mathrm{old},r}O_r.
\]

Thus, with \(z=c_{\mathrm{old},r}\Delta t\):

\[
  O_r^+=O_r e^{-z},\qquad
  A_O=O_r\Delta t\,\phi(z),
\]

where \(\phi(z)=(1-e^{-z})/z\), with limiting values \(\phi(0)=1\) and
\(\phi(+\infty)=0\). When clearance is zero, \(O_r^+=O_r\) and
\(A_O=O_r\Delta t\). New production cannot instantly erase this pool.

### New pigment and the declared interval-mean driver

Signaling generally varies exponentially within an interval. To keep the
new-pool calculation an **exactly solvable bounded constant-segment model**,
the implementation first computes exact signaling AUC \(A_S\), then defines
the constant production driver for that same interval:

\[
  \bar S_r = \frac{A_S}{\Delta t}.
\]

The new-pool equation on that interval is:

\[
  \frac{dN_r}{dt}
  = p_r\bar S_r(1-N_r)-c_{\mathrm{new},r}N_r,
\]

with nonnegative production \(p_r\) and clearance \(c_{\mathrm{new},r}\).
Define:

\[
  \lambda_N=p_r\bar S_r+c_{\mathrm{new},r},
  \qquad
  E_N=\frac{p_r\bar S_r}{\lambda_N}\quad(\lambda_N>0).
\]

Then:

\[
  N_r^+=E_N+(N_r-E_N)e^{-\lambda_N\Delta t},
\]

\[
  A_N=E_N\Delta t+(N_r-E_N)
       \frac{1-e^{-\lambda_N\Delta t}}{\lambda_N}.
\]

When \(\lambda_N=0\), new pigment is unchanged and \(A_N=N_r\Delta t\).
`E_N` lies in `[0,1]`; normalized rate calculations and `expm1` preserve bounded
strict-finite results even for extreme finite rates. As for signaling, the
implementation forms `(maximum_rate * interval_duration) * scaled_rate`
directly and uses the exponent-based AUC form, avoiding a premature infinite
`lambda` and preserving finite subnormal transitions and AUCs.

**Coupling limitation:** this is the exact solution of the declared
constant-interval equation driven by \(\bar S_r\), not a closed-form solution
of a continuously coupled ODE with instantaneous time-varying \(S_r(t)\).
Interval boundaries therefore define the production discretization; signaling
and old-pool transitions remain exact relaxations, while new-pool production
uses the exact interval-mean signaling driver. No numerical Euler step or
trapezoidal AUC is used for any pool.

### Pool summaries are not shade

Every sample reports old and new separately, plus:

- `pool_index_sum = O + N`, an arithmetic index in `[0,2]`, never a fraction,
  shade, or visible-color estimate;
- `old_fraction = O/(O+N)`, or `null` when `O+N == 0`;
- separate cumulative signaling, old-pool, new-pool, pool-sum, and UV-input
  AUCs; and
- active UV/intervention IDs for the next interval.

Each interval is monotone for the corresponding state, so sampled endpoints
retain state extrema. Regional summaries include initial/final/min/max states,
exact integrated AUC, time averages, and raw final-minus-initial differences.
No pool sum or old fraction is converted into visible color.

## Withdrawal, comparisons, and regional spread

UV and intervention windows can end before the horizon. Every window receives a
raw post-withdrawal record containing start/end/horizon states, follow-up
duration, and horizon-minus-window-end differences for signaling, old, new, and
pool sum. Persistence of a pool index is **not** measured compound washout,
old-polymer fate, fading time, cosmetic durability, or a return-to-baseline
cycle.

**D7 durability is direct repeated measurement, not pool persistence.**
Normalized old/new pool retention is not post-withdrawal cosmetic or functional
durability. The empirical D7 gate requires at least two prespecified
post-withdrawal measurement times including the final horizon, exact
per-endpoint repetition of every required primary role with matched
site/assay/unit/compartment, and one common measured completer set (at least
two per arm/stratum). Washout completion is computed with exact mixed Decimal
addition and must be strictly after both the maximum applicable primary horizon
and withdrawal start. Valid nonresponse/rebound/loss outcomes remain visible
accounting and do not imply efficacy, safety, or durability; contradictory
outcomes and missing definitions still block.

The first scenario is the arithmetic baseline. Numeric comparisons are emitted
only when region IDs and all static region definitions match:
initial states, regional parameters, static loci/fractions, and spatial
coverage. UV and intervention windows may differ by design. Compatible
comparisons use **baseline minus scenario** for final/min/max/integrated/
time-averaged signaling, old, new, and pool sum, plus final old-fraction and UV
AUC fields. Any changed or unmatched region yields
`incompatible_region_definitions`, identifies the affected IDs, and leaves
numeric deltas `null`; an altered initial state cannot masquerade as an
intervention effect.

Per-scenario regional spread reports initial/final minima, maxima, and ranges,
the maximum sampled range, and its first sample index for signaling, old, new,
and pool sum. Full per-region trajectories are retained. No average hides
regional mosaicism and no mean establishes spatial uniformity.

## Fail-closed evidence ledger

The mandatory ledger independently covers:

1. **Editing and spatial coverage.** Exact declared region/locus coverage,
   direct cell-fraction measurement, spatial area/cell coverage, validated
   bulk-to-cell conversion, and a matched comparator.
2. **Exposure and phenotype measurement.** Exact regional coverage;
   wavelength-resolved UV dose, schedule, area, and duration; signaling;
   separate old/new pigment; independent appearance measurement; matched
   comparator; positive follow-up; and positive initial/final denominators.
3. **Oncogenic outcomes.** At least two independent biological units, positive
   UV exposure and outcome follow-up durations, wavelength-resolved UV dose/
   schedule/area/duration, blinded site-specific pathology, initial/final
   positive counts with positive denominators, matched controls, and complete
   enrolled/dosed/surviving/early-death/necropsied/excluded animal accounting.
   Enrolled must reconcile with surviving plus early deaths plus excluded;
   necropsied cannot exceed surviving plus early-death animals; initial and
   final denominators must equal dosed and necropsied animals respectively.

Missing evidence is `not_assessed`; weak evidence is `insufficient`; unknown
counts and denominators stay `null`. Synthetic root provenance or synthetic
entry provenance forces the corresponding empirical gate false. An otherwise
complete synthetic entry is `synthetic_only`, while missing/weak entries retain
`not_assessed`/`insufficient` precedence. **Model output can never itself pass
an empirical gate.** A complete independently measured gate is only
`measured_complete_for_research_evidence`; it is not proof that the underlying
intervention is safe, effective, independent, or clinically persuasive.

The oncogenic gate evaluates evidence completeness, not a safety score. Low or
high pigment, low signaling, zero detected off-targets, withdrawal, and pool
persistence cannot substitute for complete outcome evidence. There is no
computed cancer-risk multiplier, and `oncogenic_safety_established` remains
false even when an independent measured evidence-completeness gate passes.

Separate claim gates always remain `not_established_by_this_simulator` for:

- shade, tan-onset, and fading-time calibration;
- SPF and photoprotection;
- UV to CPD/mutation coupling;
- malignant conversion, melanoma, clinical risk, and oncogenic safety;
- human cosmetic efficacy and clinical readiness;
- genotype-to-signaling coupling and the full edit-to-appearance chain;
- spatial uniformity; and
- post-withdrawal cosmetic durability.

Direct measured empirical pigmentation evidence (D1–D7), including visible
color, direct melanin state, clonal/spatial, genomic/chromatin, target-tissue
function, oncogenic outcomes, and post-withdrawal durability, is audited
separately in [`PIGMENTATION_EMPIRICAL.md`](PIGMENTATION_EMPIRICAL.md).

These boundaries reflect the
[regen-workbench epigenetic/chromatin safety-denominator report](https://github.com/dylanstechmann/regen-workbench/blob/main/studies/epigenetic-chromatin-safety-denominators-2026-12-02/REPORT.md):
virtual/synthetic state changes cannot supply donor, cohort, necropsy,
pathology, or functional-durability evidence. They also preserve the iris
project's old-pigment/washout identifiability boundary: total inventory or
recovery alone cannot identify synthesis recovery, free-compound washout, or
old-pigment turnover. Skin and iris parameters are not transferable by default.

## Demo and command

`examples/pigmentation_dynamics_demo.json` contains four visibly synthetic
cases over two regions:

1. no-UV baseline;
2. a UV pulse followed by withdrawal;
3. the same UV input plus independent reversible signaling inhibition and
   withdrawal; and
4. deliberately uneven static edit coverage and altered regional parameters,
   which must fail baseline identity comparison rather than disappear into an
   average.

```sh
# Print deterministic strict-finite JSON without writing a file.
basehub simulate-pigmentation-dynamics \
  --scenario examples/pigmentation_dynamics_demo.json

# Write a new report; --out refuses to overwrite an existing path.
basehub simulate-pigmentation-dynamics \
  --scenario examples/pigmentation_dynamics_demo.json \
  --out artifacts/pigmentation-dynamics-report.json
```

Output is printed to stdout. `--out` uses the existing same-directory temporary
file, flush/fsync, and hard-link no-overwrite helper, including protection
against a racing writer. Validation and output errors use the bounded CLI error
path without a traceback. The command performs no network access and creates no
external biological or observational record.

For ocular context, see [the iris application guide](../applications/iris-color-change.md).
Its anterior-stromal appearance target, pigment compartments, delivery barriers,
and old-pigment/washout questions are tissue-specific. This skin-region
calculator supplies no iris rate, shade, fading, washout, efficacy, or clinical
calibration.

See [`CROSS_MODEL_SAFETY_LEDGER.md`](CROSS_MODEL_SAFETY_LEDGER.md) for read-only
byte-pinned composition and [`PIGMENTATION_EMPIRICAL.md`](PIGMENTATION_EMPIRICAL.md)
for the separate direct-entry gate contract; neither turns pool persistence
into durability. The current integration is verified by **51 native
pigmentation tests** and **74 cross-model ledger tests**, full repository
discovery passing **881 tests**, and `verify_hub.py` passing **881 tests / 20
receipts / 13 modalities / 2 vectors / web_bundle_status: ok**, with current
byte pins and prior replay hashes recorded in those two documents. D4 requires
matched treated/comparator compartment coverage per required role/time/matched
stratum; D7 applies primary D2/D3 value/unit bounds to every post-withdrawal
observation and independently mirrors D1/D2 primary role requirements, so a
D7-only ledger requirement cannot reach `satisfied_measured_complete` while
native D7 is incomplete. Ledger region/unit eligibility requires gate-eligible
measured observations (proxy/nonspatial/unselected regions and zero-observation
excluded/noncompleter units remain inventoried but cannot satisfy measured
coverage; endpoint coverage requires eligible role, selected arm/unit,
eligible assay/QC, and measured native status). Washout comparisons use exact
`Decimal` values end-to-end,
preserving exact integral completions as JSON integers and failing closed with
`washout_time_not_exactly_representable` for unrepresentable nonintegral
completions. Independent focused closure is complete (**all current findings
closed, including endpoint coverage, with no material regression**; latest
tag `checkpoint/wave20-pigmentation-empirical-endpoint-coverage-remediation-2026-12-18`).

Inspect the machine-generated schema contract (`required_root_keys`, enums,
selectors, and limits) via `basehub schema --contract pigmentation_dynamics`.
CLI runs support `--out` (via `atomic_io.write_exclusive_atomic`), `--quiet`,
and `--summary`.
