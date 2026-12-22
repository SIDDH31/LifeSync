# LifeSync model cards

## Phase 14.2 · study-v1 · User-selected comparisons

**Scope.** User-selected study context for one authenticated Planify turn.
The original model cards below describe full research pipelines. The
[adapted replay](ML_EXPERIMENTS.md) reports results for the smaller input
sets. The daily stack and hosted pilot enable the [comparison service](../apps/api/study.py).

| Source | Input and target | Use and failure modes |
| --- | --- | --- |
| Flueckiger LS-05 linear regression and LS-06-v3 EWMA | One to seven prior consecutive daily learning ratings. Next self-report on the same scale. | Suggest a practice approach when both estimates are on the same side of the reference. Mixed results prompt a self-check. Ratings and activity mix may differ across people. |
| OULAD LS-05 decision tree | Exact earlier on-time and submitted counts in one course. On-time status of a recorded tutor-marked submission seven days out. | Return an aggregate comparison and an optional review checkpoint. Sparse groups abstain. Module differences and non-submissions remain unknown. |

The model does not observe whether advice works. There is no individual
probability, job performance estimate, scheduling override, automatic
profile inference or new training. Keep the benchmark outputs out of
personal forecast storage. Disable by removing the daily study flag.


## Phase 11 · Continuous learning status · 15 December 2026

The same personal-v1 Ridge and logistic contracts remain candidates.
The [weekly job](../scripts/learning_job.py) measures later error against
both a fixed midpoint and the as-of historical estimate. It evaluates
logistic recalibration for completion only as a diagnostic. A staged
record remains inactive. No real model was trained or promoted. A
rollback must preserve target, consent, generation and reviewed integrity.

Adaptive timing is a separate [statistical rule](LEARNING_NOTES.md).
It does not serve user clusters, score alternative start times with the
timer model or forecast a causal benefit. The optional commitment-risk
bonus is identical across time slots. No public model or diary threshold
is eligible for deployment.

## Phase 9 personal candidates · 14 December 2026

**Status — integrated locally, no approved personal revision.** Only
[synthetic integration histories](DATASETS.md) have gone through the
[private fitter](../scripts/personal_fit.py). No personal accuracy, benefit,
confidence interval or calibration has been established. An account with
no eligible revision receives rule-based guidance without a number.

| Property | Focus · Ridge | Completion · logistic regression |
| --- | --- | --- |
| Decision | Start a focus session with a fixed budget | Commit to an open task for the day |
| Target | Confirmed minutes divided by original minutes, conditional on review | Probability of finishing by the frozen local midnight among resolved commitments |
| Features | Budget, priority indicators, cyclic hour and weekday, median previous confirmed fraction | Priority indicators, optional duration, minutes remaining, log task age, signed log deadline slack, open commitments and prior resolved fraction |
| Transformer | StandardScaler on earlier rows, all priority flags off when unlinked | StandardScaler on earlier rows, zero with missing flags for absent duration and deadline |
| Estimator | Ridge with alpha 1. Clip the fraction to 0–1, then multiply by the original minutes | L2 logistic regression with C 1. Apply sigmoid to the linear result |
| Compare | MAE in minutes versus budget times historical median fraction | Brier loss versus historical resolved success fraction |
| Evidence for display | Count and MAE by planned minutes, up to 15, 16–30, 31–60 or longer | Count and absolute difference between average estimate and observed rate by probability quarter |
| Important bias | People may review successful sessions more often. Time spent cannot measure work quality | Missing outcomes, changing workloads and repeated tasks can bias estimates. An open day is unresolved |

Each target uses one account, one data epoch and snapshot version 1. The
[loader](../apps/api/personal.py) checks the `personal-v1` format, ordered
fields, finite parameter bounds, algorithm, account-bound checksum, training
cutoff, epoch and revision. Stored scales must be positive. Numeric display
requires sufficient history, training rows, improvement over the baseline
and acceptable error with enough observations in the corresponding band.
The reviewer supplies these criteria. Fixture thresholds have no release
authority. Coarse bands cannot detect every distribution shift or quantify
uncertainty for one individual prediction.

Use the estimates only for reflection on the original decision. Do not
score people, rank alternative schedules or infer causal effects. Behavioral
patterns use counts and observed minutes by local start hour. Neither
research clusters nor external study models participate in personal inference.
See [timings and run instructions](ML_EXPERIMENTS.md).

## Phase 6 research models

**LS-06-v1 · 14 December 2026 · Offline education and research only**

**Production selection:** No model qualifies to predict an individual
LifeSync user's task completion or focus duration. Keep tracking available
with forecasts withheld. Neither the source labels nor the evaluation
populations match the [LifeSync measurement contract](MEASUREMENT.md).

The [experiment log](ML_EXPERIMENTS.md) records all split definitions,
protocol, metrics, model choices and reproduction steps. The [dataset
register](DATASETS.md) contains original sources, licenses and attribution.
There are no joined identities across studies, synthetic training records,
or first-party personal histories in these experiments.

## Reading the tables

Each row identifies a fitted artifact. Prefix the stem with the card's
dataset key and an underscore, then append `.joblib`. LS-06 files are in
`artifacts/phase6/LS-06-v1/`. LS-05 references remain in `artifacts/phase5/`.
Each run's JSON results contain the serving column order and evaluation
details. Use the corresponding Python scripts for feature computation.
Treat serialized objects as executable and load only trusted local copies.

Sizes are compressed file KiB. Timings are warm single-row median and 95th
percentile in milliseconds, measured on the local Intel x64 Windows machine
with Python 3.13.9 and single-thread settings. Five warmups precede 50 calls
using evenly spaced rows. Timing includes pipeline transforms and prediction
on a prepared frame. It excludes startup, network, database and computation
of lag features. EWMA receives a precomputed smoothed history. Its size and
speed exclude the cost of retaining and updating that state. Differences
within a few milliseconds can reflect machine load. These are local checks,
not a service-level objective.

## Card A · On-time OULAD submission · `oulad`

**Use.** Compare probability estimators seven days before a scheduled
deadline. Positive means on time among non-banked submissions recorded
on or after that decision. Missing submissions are outside the sample.

**Training.** Open University Learning Analytics Dataset, Kuzilek, Hlosta
and Zdrahal, CC BY 4.0. The pooled fit uses 22,624 capped 2013B and 35,333
2013J records with disjoint student IDs. Test uses 34,896 records from
7,708 other students in 2014J. Inputs are assessment schedule and module
features with strictly earlier enrolment history. No identifiers or scores.
Frozen and Sigmoid keep the same 2013B base fit. Only the latter learns
a probability mapping from 2013J. Decision threshold 0.50.

| Run | Stem | Brier ↓ | ROC AUC | Late recall | KiB | p50 / p95 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LS-05 | Majority | .21485 | .50000 | .000 | 1.78 | 4.05 / 5.45 |
| LS-05 | Logistic | .12541 | .80607 | .554 | 2.06 | 4.91 / 6.57 |
| LS-05 | Tree | .12229 | .80793 | .566 | 3.96 | 4.38 / 5.92 |
| LS-05 | Forest | .12659 | .81850 | .553 | 1339.91 | 8.68 / 11.06 |
| LS-06 | XGB | .12331 | .81686 | .515 | 15.91 | 9.19 / 11.86 |
| LS-06 | LightGBM | .12076 | .82289 | .498 | 30.84 | 8.12 / 11.33 |
| LS-06 | Frozen | .24540 | .58609 | .261 | 6.79 | 9.55 / 15.86 |
| LS-06 | Sigmoid | .21968 | .58609 | .261 | 7.22 | 10.00 / 13.72 |

**Decision.** Retain the original validation-selected forest for external
transfer comparisons. It also outperformed the two other fixed alternatives
on the reserved 2014B check. Use the five-level tree as a compact, inspectable
comparator. Its validation Brier was within .001 of the forest and its test
calibration error was lower. LightGBM had the lowest retrospective Brier,
but missed about half of late cases and had worse validation Brier. Do not
issue student warnings, rank learners or estimate non-submission with these
models. The module mix, dependence on assessment weight and extreme
differences in late-case recall require a new population and error review.

## Card B · Team-day output · `garment`

**Use.** Estimate the next observed output in the garment study's original
productivity units, given a pre-shift target, department, calendar features
and team history. A shift target recorded after work would leak information.

**Training.** UCI Productivity Prediction of Garment Employees, CC BY 4.0.
January 2015 training (542 rows), February validation (443), March 1–11 test
(212). Final fits use January and February. Frozen uses January, reserving
February for the interval radius. EWMA uses the preceding team and department
observations with α .5 and falls back to the development mean.

| Run | Stem | MAE ↓ | RMSE | R² | KiB | p50 / p95 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LS-05 | Mean | .11530 | .15518 | −.016 | 1.65 | 4.11 / 5.38 |
| LS-05 | Linear | .09338 | .13529 | .228 | 1.94 | 4.84 / 6.92 |
| LS-05 | Forest | .09405 | .13701 | .208 | 238.16 | 8.27 / 10.87 |
| LS-06 | XGB | .09327 | .13264 | .258 | 13.45 | 9.58 / 15.28 |
| LS-06 | EWMA | .09626 | .14745 | .083 | .12 | .04 / .10 |
| LS-06 | Frozen | .09023 | .13741 | .203 | 7.00 | 9.97 / 20.40 |

**Decision.** Retain linear regression as the low-cost research reference.
The validation-selected boosted fit improved MAE over linear by only .00011
on the reused test period. Its paired comparison against the original forest
includes zero. The separate frozen fit's observed MAE cannot justify switching
after inspecting the test. Errors in finishing were more than twice those in
sewing. Only 12 team IDs appear in test. Avoid worker evaluation, scheduling
decisions and any conversion to personal productivity or attention minutes.

## Card C · Learning-goal rating · `diary`

**Use.** Predict the next reported self-rating on a 0–4 ordinal scale.
Regressors use earlier activities, affect, sleep quality and goal history.
The smoothing model needs only a sequence of goal reports.

**Training.** Flueckiger et al., harmonized openESM release, CC0. Study
days 1–16 provide 1,048 examples, days 17–23 provide 465 for validation
and days 24–31 provide 536 for testing. Later reports can update the next
decision's history. Frozen uses the first window only. Final learned fits
use both development windows. EWMA uses α .2 with a development-mean
fallback. The application would need separate permission for any wellness
feature use. No such use is enabled.

| Run | Stem | MAE ↓ | RMSE | R² | KiB | p50 / p95 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LS-05 | Mean | .86570 | 1.07088 | −.003 | 1.51 | 2.19 / 3.12 |
| LS-05 | Linear | .71622 | .90593 | .283 | 1.83 | 2.43 / 3.44 |
| LS-05 | Forest | .72653 | .91751 | .264 | 292.49 | 7.91 / 9.92 |
| LS-06 | XGB | .73543 | .91538 | .267 | 13.25 | 6.80 / 9.71 |
| LS-06 | EWMA | .70175 | .89609 | .298 | .12 | .08 / .11 |
| LS-06 | Frozen | .76132 | .94015 | .227 | 6.85 | 6.24 / 8.70 |

**Decision.** Prefer smoothing for a future diary benchmark. Its validation
MAE was .73394 versus .79426 for linear regression and .79065 for XGBoost.
The paired test interval against linear crosses zero. Linear remains the
reference for the unseen-person check. Ratings can be selectively missing
and ordinal spacing is an assumption. The nominal 90% frozen interval
spans 3.42 points on a four-point range. Do not infer attention, effort
quality, medical status or individual ability.

## Sequence and clustering decision

- OULAD has 10,647 eligible development enrolments with a median of five
  distinct decision days and a maximum of ten. Only 690 have eight or more.
  A submission history is irregular and conditional on observed attempts.
- The 24 department/team series span at most six consecutive calendar days
  in development. Off days interrupt a daily sequence. Working-day models
  would require a defensible calendar and more independent team histories.
- The 72 diary histories span at most 23 development days. A seven-day input
  plus the next day's label yields 874 overlapping examples and just 120
  disjoint eight-day blocks. Fourteen-day histories yield 450 overlapping
  examples. Even disjoint blocks belonging to a person can be dependent.
- The eight earlier K-Means and Ward partitions remain exploratory. The
  selected two-group K-Means achieved .285 silhouette and .497 temporal
  adjusted Rand agreement. These groups cannot justify permanent user types.

Defer LSTM and GRU fitting. More complex sequence models would need repeated
consented histories covering routine changes and held-out later periods,
learning curves showing a stable gain over smoothing, and enough participants
to evaluate transfer. No fixed sequence count alone qualifies a dataset.

## Conditions for reconsidering production

Collect the exact forecast anchors and outcomes under explicit consent.
Predeclare useful error, late-case costs, calibration, interval width and
latency limits with the owner. Check chronological and unseen-user transfer,
missing outcomes and abstention on new data. Require independent review of
privacy, feature parity, rollback and model deletion before release.
