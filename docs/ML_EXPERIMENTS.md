# ML experiment log

## Phase 14.2 · Planify study-v1 · 20 December 2026

The local [export verifier](../scripts/export_study.py) reads the trusted
LS-05 diary linear and OULAD tree pipelines and LS-06-v3 diary smoother.
It verifies pinned artifact hashes before loading, uses checksum-verified
public sources and rechecks the original chronological and group splits.
Run from the repository root in the research environment with
`python scripts/export_study.py`. The optional `--write` regenerates the
[small export](../apps/api/study_weights.json). Review its digest in
[the loader](../apps/api/study.py) before accepting any changed version.
Two builds matched at 3,314 bytes with SHA-256
`80668ad4a58bc55d0e7f7f1caf66802be635586d37856cff33cad560b13bb9b0`.

### Diary comparison

Replay days 24–31 from the Flueckiger diary. Use up to seven consecutive
ratings immediately before each target. Stop at a gap. This leaves 522
of 536 observed targets. Days 1–23 supply the model and reference values.
Repeated participants make this a later-report check, without evidence of
transfer to a new person. MAE is in points on the 0–4 rating scale.

| Input and method | MAE |
| --- | ---: |
| Constant development mean | 0.86392 |
| Recent arithmetic mean | 0.72135 |
| Linear pipeline with all wellness columns marked missing | 1.05291 |
| Linear model averaged over development wellness inputs | 0.73367 |
| Smoothing with the stored alpha of 0.2 | 0.71765 |

Systematic missingness changed the linear model's intercept. The revised
export averages the complete pipeline over the public development wellness
distribution for each fixed history, without using personal wellness data.
It reproduces the averaged predictions at 12 replay points and the history
contribution on all 522 rows within 1e-10. The smoother matches the saved
model with a restarted history on all rows. Its small observed advantage
over a recent mean has no established significance. The linear model can
only flag disagreement with smoothing about the side of the reference mean.

### Coursework comparison

Restrict the existing seven-day OULAD sample to tutor-marked assessments
with at least one earlier recorded submission. Exclude banked credit and
history on or after the decision date. Group the LS-05 tree's development
predictions by exact earlier hits and attempts. Retain groups with at
least 30 submissions, reusing the fitted tree's minimum leaf count as a
support guard. It is no guarantee of reliability. No test records enter
the lookup table. Of 22,492 eligible 2014J cases, 22,384 had support.

| Method on matched records | Brier loss |
| --- | ---: |
| Constant development reference | 0.14563 |
| Earlier on-time fraction | 0.20303 |
| Matched tree averages | 0.14397 |

The gain over the constant is small. This comparison cannot infer
non-submission or the effect of reminders. The historical holdouts have
already been examined, including during this adaptation. These are
exploratory replays. Neither study evaluated Planify tips, the agreement
rule or effectiveness for LifeSync users. No personal model was released.


### Integration verification

On 20 December 2026, the daily Docker test with `LS_TEST_CHAT=1` sent
fictional study ratings through an authenticated browser. The API returned
a matched study-v1 tip and a local AI outline. Ask returned text without
another comparison. The outline remained editable. The separate HTTPS
check covered both study inputs with Qwen disabled. These checks cover the
software path only. No user outcomes or accuracy claims follow from them.

## Phase 14.1 · Planify on battery · 19 December 2026

Used the running daily API container and [local weights](LOCAL_TESTING.md).
Called `coach.draft` directly with a fictional request for three steps to
practice binary trees in five days, one hour daily. The validated Plan
response took 51.9 seconds. Titles were generic (Day 1 through Day 3).
Asked how to practice the first step using the draft as context. In 40.1
seconds Ask returned text suggesting a root with left and right children,
without replacing the plan. Measured with Python's monotonic performance
counter around each call. Both reported `local_ai`. Windows reported low
processor performance on battery. These two observations cannot establish
typical latency, effectiveness or predictive accuracy.

## Phase 14 · Local language model smoke test · 18 December 2026

Loaded the [pinned Qwen model](LOCAL_TESTING.md) on CPU. A fictional
binary-tree exam prompt returned four actions in 7.7 seconds on one warm
request. This measures a single request and gives no estimate of real
recommendation quality. The model is pretrained and independent of
LS-05, LS-06 and the consented personal forecasting candidates.

## Phase 14 · Research model replay and recommendation audit · 18 December 2026

Verified eight source files offline and replayed all 48 local joblib files
in the isolated research environment. All 31 research tests passed,
including chronology, feature isolation and held-out user checks. Reproduce
from the repository root with trusted local artifacts only

```powershell
python scripts/acquire.py --offline
python scripts/baselines.py verify
foreach ($run in 'LS-06-v1','LS-06-v2','LS-06-v3') {
    python scripts/advanced.py verify $run
}
python -m unittest discover -s scripts -p 'test_*.py'
```

| Run | Files verified | OULAD XGBoost accuracy | LightGBM accuracy | Diary smoothing MAE |
| --- | ---: | ---: | ---: | ---: |
| Current Phase 5 | 18 | — | — | — |
| LS-06-v1 | 10 | 85.05% | 84.82% | 0.70175 |
| LS-06-v2 | 10 | 85.05% | 84.82% | 0.70175 |
| LS-06-v3 | 10 | 85.05% | 84.90% | 0.70175 |

The files include repeated runs and clustering fits. Each run reproduced
its saved metrics. This verifies inference on the saved evaluation rows,
without claiming identical retraining. The current Phase 5 results hash
matches v2 and v3. Its forest accuracy is 84.94%. The original LS-05 and
LS-06-v1 tables below describe their historical runs. The v1 Phase 5 hash
differs. All three manifests record a different `advanced_models.py`
hash from the current file. Preserve the manifests and use a new ID for
any future training run.

On 34,896 recorded OULAD attempts XGBoost flagged 5,131 late submissions,
missed 4,824 and incorrectly flagged 394 on-time submissions. Its on-time
F1 was 0.90393 and late recall was 51.54%. These figures do not measure
the benefit of a reminder. No observation in this test tells us what
would have happened had a particular person followed a suggested step.

The local service contains no research joblib files. A read-only aggregate
check found no eligible real outcomes, active personal versions or issued
estimates. The existing personal model contracts and consent gates remain
unchanged. No private records were copied into research data.

## Phase 14 · Goal drafting · 18 December 2026

The initial roadmap uses a rule template with editable estimates. The
optional browser model drafts text from the brief. No available device
model was observed in the test browser. Simulated outputs test validation,
cleanup and fallback, without measuring model quality. Goal progress
counts linked tasks. This work introduced no new training data, trained
model, production activation or measured predictive accuracy.

## Phase 14 · Personal training readiness · 16 December 2026

No eligible personal outcomes were available for a chronological fit
and independent evaluation. No accuracy is reportable. The requested
90% target concerns classification. It cannot be evaluated on unlabeled
examples, substituted with F1 or inferred from academic submission data.
The seven-day habit prompt is a descriptive rule. No model was released.

## Phase 13 · Release verification · 16 December 2026

Eight source checksums matched. All 31 research checks passed. The local
replay verified 18 saved baseline pipelines and 10 advanced models without
changing the recorded metrics. No new experiment or model promotion took
place. The [release lifecycle](ML_LIFECYCLE.md) keeps these artifacts
outside the serving image. The numerical integration path continues to
use disposable synthetic histories.

## Phase 12 · Reproducibility review · 15 December 2026

In a clean research environment, eight source files passed checksum
verification. Comparisons by student and assessment confirmed the same
100,675 OULAD attempts despite a different order on tied dates. The
preprocessor now orders those ties by assessment ID and student ID.
The [archived fingerprints](../scripts/ls06_oulad_order.json) pair each
original LS-06-v1 OULAD split hash with the hash of those same rows sorted
by forecast day and both IDs, indexed from zero. Both environments produced
the same ordered hashes. Verification checks the archived digest, row count
and ordered fingerprint on that compatibility path. Other runs retain exact
split hashes. Altered outcomes failed the comparison as intended.

The 18 saved baseline pipelines and 10 advanced models reproduced their
verification scores. This rerun used existing trusted artifacts. Training
again after reordering may change samples drawn by a seeded estimator.
Keep new runs separate. The LS-11 diary replay again selected four reports
and failed to confirm that threshold on later days. The
[audit](PHASE_12_AUDIT.md) records synthetic inference timing, the
strict issue-time rule and elapsed-time correction. No model was promoted.

## LS-11 · Personal history versus a pooled baseline · 15 December 2026

**Status.** Offline research comparison on the existing checksum-verified
[Flueckiger diary](DATASETS.md). The target is the ordinal 0–4 reported
learning-goal rating. This is a proxy study and answers no question about
the causal effect of scheduling, personal focus minutes or task probabilities.

Run `python scripts/personalization_study.py` in the research environment.
The [script](../scripts/personalization_study.py) reads only local approved
inputs. The population baseline predicts the pooled earlier mean with no
identity feature. Compare the personal mean over the first N observations,
all previous training observations frozen at the boundary, and the expanding
mean that incorporates each new observation only after predicting it.
Each participant contributes their mean absolute error once. The earlier
LS-05 and LS-06 analyses have already examined these study days.

Use days 1–16 for history and 17–23 for validation. Freeze the prefix choice,
then use days 1–23 for history and day 24 onward for testing. Require 12
prior observations to compare all five prefixes on identical rows within
each period. This selects frequent reporters and is a poor simulation of a
new user. The cohorts can differ between periods. Daily availability of a
completed report is assumed. Missing outcomes do not count as failures.

| Method | Validation MAE, 423 reports from 62 people | Later MAE, 522 reports from 69 people |
| --- | ---: | ---: |
| Pooled mean | 0.93350 | 0.86740 |
| First 1 | 0.91452 | 0.90890 |
| First 2 | 0.80438 | 0.84127 |
| First 4 | 0.80157 | 0.80711 |
| First 8 | 0.79222 | 0.75871 |
| First 12 | 0.77648 | 0.73272 |
| All earlier, frozen | 0.76720 | 0.70943 |
| Incremental mean | 0.74106 | 0.70606 |

Resample paired participant-level MAE differences 20,000 times with seed
1101. Use the one-sided lower percentile at 0.05 / 5 for the five prefixes.
Select the smallest prefix with positive lower bounds at it and every
larger tested prefix on validation. Four reports qualified on validation
(lower bound +0.01565), but its later lower bound was −0.03119. **The
threshold did not replicate.** Selecting eight after seeing the test
results would reuse that evidence. The observed 0.00338 improvement of the
incremental over the frozen mean on later days is small. No significance
claim or production threshold follows from it.

**First-party protocol.** See the [learning gates](LEARNING_NOTES.md) and
[weekly job](../scripts/learning_job.py). An independent later fold compares
raw issued-model math with the history-only prediction and a fixed midpoint.
The midpoint is a transparent no-history reference, not a population estimate.
The completion diagnostic fits a logistic recalibration on the validation
logits only and reports later Brier loss. It is never served. The job stages
inactive candidates only. The [integration tests](../apps/api/tests/test_api.py)
use fabricated fixtures solely in a temporary test database. They exercise
selected privacy and recovery paths. The [audit follow-up](PHASE_11_AUDIT.md)
adds consent-transition tests and one-pass training, validation and test
partitioning. Weekly coverage is the fraction of eligible later observations
that pass the model's display rules. No real account performance,
minimum forecast sample size or real scheduling benefit is established.

For a future authorized pilot, define acceptable errors and coverage before
collecting test results. Compare the same users over prospectively assigned
periods of rules-only and adaptive suggestions, holding limits fixed.
Report adherence, corrections, rejections, missing reviews and paired
outcome differences with uncertainty by person. Voluntary use of a switch
alone cannot identify a treatment effect.

## Phase 9 · LS-09 integration check · 14 December 2026

**Question.** Can the API reproduce offline estimates at decision time,
decline unsupported cases and preserve subsequent observations separately?
This is a software test. There are no results on real LifeSync outcomes.
All 18 LS-05 and 10 LS-06 artifact files matched their recorded SHA-256
digests locally. Their [research targets](MODEL_CARDS.md) remain ineligible.

**Protocol.** The [fixture](../apps/api/tests/personal_fixture.py) creates
60 past days for a fictional owner in disposable PostgreSQL. Each day has
a 25-minute window and one commitment. The priority alternates, as do
5 and 20 confirmed minutes and missed or kept commitments. This artificial
signal makes it possible to test the success path deterministically.
The first five decisions lack the fixture's minimum history. One fixed
chronological fold compares Ridge and logistic regression to as-of personal
baselines. The exclusive split is midnight UTC 65 days before the run date.
The exclusive end is midnight UTC one day before the run date. A training
label arriving exactly at the split is excluded. The fold includes 34 fit
and 21 validation windows for focus, 33 fit and 21 validation decisions
for completion. The latter loses one midnight label at the boundary.

The test policy requires 30 fit examples, four validation examples in
the relevant band, a loss improvement of 0.01 and a band error at most
0.4 in the corresponding units. These deliberately exercise control flow.
They are unsuitable for release criteria. The exporter checks every validation
prediction against scikit-learn within relative and absolute tolerance
`1e-10`. A subsequent 60-minute request falls outside supported budget
bands and receives no numeric forecast. There is no real test cohort here.

**Local latency and repeatability.** Windows, Python 3.13, PostgreSQL 17,
scikit-learn 1.7.2 for fitting. The [benchmark](../apps/api/tests/benchmark.py)
replays one synthetic decision per target 200 times, single connection.
It checks identical results after each repeat, rolling back each trial write.
Numbers below are elapsed milliseconds from one run, measured with
`perf_counter_ns` and inclusive percentiles.

| Target | Validated inference p50 / p95 | With SQL p50 / p95 | Identical outputs and successful writes |
| --- | --- | --- | --- |
| Focus | 0.2087 / 0.6127 | 3.7108 / 9.3007 | 200 of 200 |
| Completion | 0.1856 / 0.2681 | 3.1352 / 4.3587 | 200 of 200 |

Inference includes parameter decoding from a Python mapping, validation,
checksum, transformation, scoring and gating. SQL includes the savepoint,
model and snapshot lookup and guarded insert. Neither measure includes
login, connection setup, initial snapshot creation, commit, network to
a hosted database or browser rendering. These trials check consistent
execution only. Production reliability, load behavior and forecast quality
are unknown.

**Reproduce.** Use an isolated environment, [PostgreSQL binaries](DATABASE.md)
and a built [web export](FRONTEND.md). No personal account is required.

```powershell
python -m pip install -r requirements-personal.txt
python -m unittest discover -s apps/api/tests -v
python -m apps.api.tests.benchmark
python -m apps.web.tests.integration
```

**Future review.** [read_history and candidate](../scripts/personal_fit.py)
are private library functions. Choose cutoffs at recorded local day boundaries,
check time zone changes and run multiple folds before any release decision.
Each fold drops overlapping horizons and labels not yet available. The
adapter returns pending metadata with a digest. No background fit, tuning,
test-period approval or automatic promotion occurs. A separate, later
untouched period and the review policy below remain necessary.

## Phase 6 protocol · LS-06 · 14 December 2026

The owner authorized offline advanced evaluation. This protocol was fixed
before fitting the challengers. No fresh application outcomes are available.

- Reproduce all LS-05 pipelines. Keep the exact train, validation and test
  rows and LS-05 objectives. These test periods have been seen. Treat their
  scores as retrospective comparisons. Refit on both development splits only
  after choosing each family's minimum validation Brier or MAE. Report all
  families and retain the original validation winners as paired references.
- Compare XGBoost depths 2 and 4 with 40 and 120 trees at learning rate
  0.05, original versus expanded inputs. On OULAD also compare LightGBM
  with 7 or 15 leaves at the same round counts. Use both unweighted and
  inverse-frequency training weights. Use the 0.5 classification threshold.
  On the shorter series compare exponential smoothing with weights 0.2,
  0.5 and 0.8 on the last observation.
- Separately freeze a 40-tree, depth-2 extended XGBoost fit on training
  only. Use validation only for sigmoid probability calibration or a 90%
  absolute-residual interval. Test the frozen versions without refitting.
  Never estimate a calibration curve or interval radius on the test set.
- Reserved OULAD 2014B transfer check. Fit only on LS-05's capped 2013B
  training rows, exclude earlier 2013 participants and compare the above
  fixed uncalibrated XGBoost with the fixed LS-05 logistic and forest
  configurations. No 2013J fit because the calendar periods overlap.
  For diaries cross-fit five participant groups using only development days
  of other participants, comparing fixed XGBoost with LS-05 linear regression.
- Examine period and history slices, late-case detection, overfit gaps,
  paired group bootstrap intervals, warm single-row latency and saved size.
  Explain boosted models via gain, permutation and native TreeSHAP. Review
  sequence coverage and LS-05 cluster stability. No production promotion
  based on proxy outcomes or reused holdouts.

## LS-06-v1 results · 14 December 2026

**Release decision.** No production forecast. The [model cards](MODEL_CARDS.md)
record the offline references, known failure modes and evidence required to
reconsider release. No model used synthetic examples or first-party records.
All 18 Phase 5 artifacts were checked. The ten supervised pipelines were
rescored. The eight unsupervised fits remain descriptive. Their best eligible
partition, two-group K-Means, had silhouette .285 and half-period ARI .497.
Clustering does not supply labels for supervised learning.

### Reproduce and track a run

Use Python 3.13.9, the [pinned environment](../requirements-advanced.txt)
and the [approved files](DATASETS.md). In a clean checkout restore raw files
as documented there and generate LS-05 once. Reuse verified existing LS-05
artifacts where available. Never load untrusted joblib files.

```powershell
python -m pip install -r requirements-advanced.txt
python scripts/acquire.py --offline
if (-not (Test-Path artifacts/phase5/results.json)) { python scripts/baselines.py train }
python scripts/baselines.py verify
python scripts/advanced.py train LS-06-replay
python scripts/advanced.py verify LS-06-replay
```

Use a fresh isolated environment for research dependencies.
Use a different ID for each new run. [The runner](../scripts/advanced.py)
verifies and publishes the completed folder under `artifacts/phase6/<run_id>/`.
The original is `LS-06-v1`. No existing run is overwritten. The JSON
manifest records UTC time, source, code, baseline and output hashes, package
versions, CPU and seed. `results.json` records row fingerprints, every
trial and its parameters, feature lists, confusion counts, reliability bins,
error slices, uncertainty and timing. Versioned outputs stay outside Git.
SHA-256 detects drift and cannot authenticate the party supplying a file.

### Controlled comparison

LS-05 rows, targets, chronology and group exclusion are unchanged. Training,
validation and reused test sizes are 22,624 / 35,333 / 34,896 for OULAD,
542 / 443 / 212 for garment and 1,048 / 465 / 536 for diaries. The original
models and challengers see the same eligible decisions. Lag features assume
timely reporting. A prior test report can inform a later forecast once
observed. This is sequential one-step evaluation.

The [features](../scripts/advanced_data.py) add previous submission recency,
Laplace-smoothed on-time rate, prior late count and log attempt count, or
the last reported outcome, gap, seven-row variability, previous change and
exponential history for the two series. [Search](../scripts/advanced_models.py)
fits a fresh transformer per trial. Fixed seed 42, CPU histogram XGBoost,
deterministic column-wise LightGBM, single numerical thread. Across 54
trials the selected specifications within each family were as follows.

| Study and loss | Family | Validation choice | Train | Validation | Test after refit |
| --- | --- | --- | ---: | ---: | ---: |
| OULAD Brier | XGBoost | Original, depth 4, 40 trees | .09228 | .17360 | .12331 |
| OULAD Brier | LightGBM | Expanded, 15 leaves, 40 trees | .08988 | .17429 | .12076 |
| Garment MAE | XGBoost | Expanded, depth 2, 120 trees | .07621 | .11316 | .09327 |
| Garment MAE | Exponential smoothing | α .5 | .09750 | .11490 | .09626 |
| Diary MAE | XGBoost | Expanded, depth 2, 120 trees | .71792 | .79065 | .73543 |
| Diary MAE | Exponential smoothing | α .2 | .81437 | .73394 | .70175 |

Both boosted classifiers preferred unweighted fits. Training prevalence was
51.2% on time, rising to 71.5% in test. Best balanced validation Brier
was .17451 for XGBoost and .17566 for LightGBM. Weighting raised validation
late recall by less than .004 in both comparisons. Expanded inputs improved
best regression validation MAE from .11564 and .80927 respectively. The
boosted classifiers' large training gaps warrant caution about overfitting
and cohort shift. The LS-05 forest's validation Brier was .14961. A better
reused test score cannot retroactively change the validation choice.

### On-time submission among recorded attempts

Positive means on time. Late recall is the fraction of actual late submissions
flagged as late at the fixed threshold. ECE uses ten equal-width bins.

| Model | Accuracy | F1 | ROC AUC | PR AUC | Brier ↓ | ECE ↓ | Late recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Majority | .71472 | .83363 | .50000 | .85736 | .21485 | .10467 | .00000 |
| Logistic | .82783 | .88612 | .80607 | .87434 | .12541 | .04734 | .55379 |
| Tree | .82671 | .88476 | .80793 | .88019 | .12229 | .03289 | .56615 |
| Forest | .82746 | .88589 | .81850 | .88813 | .12659 | .06358 | .55279 |
| XGBoost | .85047 | .90393 | .81686 | .88935 | .12331 | .06007 | .51542 |
| LightGBM | .84823 | .90297 | .82289 | .89121 | .12076 | .05461 | .49794 |

LightGBM missed 4,998 of 9,955 late cases. Its overall Brier advantage
coexists with differences in late recall from 0.8% in BBB to 90.8% in CCC.
The courses differ in assessment design and prevalence. With no previous
submission, Brier was .0817 (7,074 cases), versus .1307 with history
(27,822). Across thirds of observed decision days it rose from .0915 to
.1399 to .1446. These conditional errors cannot establish demographic
fairness. Reporting and module mix may dominate the behavioural signal.

**Calibration experiment.** A separate, fixed depth-2 XGBoost trained only
on 2013B used a sigmoid fitted to 2013J probabilities. Test Brier fell from
.24540 to .21968 and ECE from .17399 to .12408. ROC AUC stayed .58609.
Despite improved calibration the constant reference scored .21485.
The map cannot repair a ranking that transfers poorly. This arm used less
training history than the refitted comparison. `reliability.png` plots the
frozen comparison and course-period losses.

**Additional cohort.** The reserved 2014B assessment sample yielded 27,390
attempts from 5,110 students absent from the eligible 2013 data. Use only
2013B training through the original day-200 label cutoff. Omit 2013J from
fitting because its later labels overlap 2014B decisions. Fixed forest,
logistic and fixed XGBoost Brier scores were .14939, .15561 and .20390.
ROC AUCs were .84922, .84613 and .73339. This checks the three fixed
configurations, excluding LightGBM and the tuned pooled fits. The intake
was previously omitted from modeling but shares the same public release.

### Regression and one-step forecasts

| Study | Model | Test MAE | RMSE | R² |
| --- | --- | ---: | ---: | ---: |
| Team | Mean | .11530 | .15518 | −.01623 |
| Team | Linear | .09338 | .13529 | .22766 |
| Team | Forest | .09405 | .13701 | .20782 |
| Team | XGBoost | .09327 | .13264 | .25753 |
| Team | Smoothing | .09626 | .14745 | .08253 |
| Goals | Mean | .86570 | 1.07088 | −.00254 |
| Goals | Linear | .71622 | .90593 | .28251 |
| Goals | Forest | .72653 | .91751 | .26406 |
| Goals | XGBoost | .73543 | .91538 | .26748 |
| Goals | Smoothing | .70175 | .89609 | .29803 |

Team XGBoost MAE varied from .0982 to .1221 to .0622 across March windows,
and was .1398 in finishing versus .0540 in sewing. For goals, smoothing MAE
was .7470, .6853 and .6572 across three day groups. It reached .7363 after a
missing day versus .7008 with a preceding report. Only 14 examples followed
a gap. Sparse logs and the entirely missing final day limit generalization.

**Unseen diary participants.** Five group folds used training and validation
days from other people only. Across 536 later ratings from 71 held-out people,
linear MAE was .71952 and fixed XGBoost MAE .76209. Prior reports of a held-out
person were available to construct their features. This evaluates transfer to
an unseen identity with history. A first-ever prediction remains untested.

### Uncertainty, interpretability and operational costs

Use 1,000 paired bootstrap draws of whole students, team IDs or diary
participants. Negative loss differences favor the challenger. Against the
LS-05 forest, 95% intervals were [−.00400, −.00254] for submission XGBoost,
[−.00675, −.00490] for LightGBM and [−.00891, +.00700] for garment XGBoost.
Against linear goal prediction, smoothing gave [−.03867, +.00836] and
XGBoost [+.00103, +.03895]. These are conditional on fitted models and
observed cohorts. Only 12 team IDs were available. Shared calendar shocks
and test reuse limit inference. See `comparison.png`.

The fixed training-only regressors used validation residuals for nominal
90% prediction intervals. Test coverage was 95.28% for teams (width .6460)
and 92.35% for goals (width 3.4189 on a 0–4 scale). Intervals are untrimmed.
Repeated observations and changing distributions preclude a coverage
guarantee. For classification, 11.76% of LightGBM probabilities fell between
.4 and .6. Bin reliability describes groups, not individual certainty.

[Diagnostics](../scripts/advanced_eval.py) use the selected training-only
fits on up to 1,500 validation rows, five permutations per field. Native
TreeSHAP contributions were summed across dummy columns before taking
absolute values. Adding the intercept reproduced raw margins within .000002.
See `explanations.png`. For submission XGBoost, assessment weight accounted
for 95.3% of training gain, mean absolute SHAP 1.575 log odds and +.1513
shuffled Brier. LightGBM also relied on weight (94.0% gain). Factory XGBoost
relied on smoothed output and the shift target. Diary XGBoost relied on past
mean ratings (+.1105 shuffled MAE). None of these associations is causal.
The refitted models can assign different importance after seeing more data.

See [model cards](MODEL_CARDS.md) for measured inference times, serialized
sizes, the sequence-data audit, and selection rationale. No endpoint,
scheduled job, hosted tracker or live user prediction was added.

## Phase 5 protocol · LS-05 · 14 December 2026

Offline educational benchmarks only. The following comparisons, selection
rules and final periods were fixed before fitting. No model will be served.

- OULAD classification predicts on-time submission conditional on an observed
  attempt at or after the seven-day decision. Train on 2013B decisions through
  day 160 with labels by day 200. Validate on 2013J and test on 2014J.
  Exclude previously represented students at each boundary. Select by Brier
  loss, report classification at a fixed 0.5 probability threshold.
- Garment team productivity uses January 2015 for training, February for
  validation and March for testing. Diary self-rated goal achievement uses
  days 1–16, 17–23 and 24 onward. Select by MAE. These simulate sequential
  updates with earlier observed history. No unseen-person claim for these tasks.
- Refit each fixed specification on training plus validation, reporting every
  test result once. Never use test results to retune. Compare chronological
  training prefixes against the same validation window.
- Explore diary profiles from days 1–23 with at least ten reports. Compare
  K-Means and Ward linkage for 2–5 clusters. Prefer highest silhouette among
  partitions with at least five participants per group. Examine group means
  and split-period agreement before interpreting a partition.

## LS-05 results · 14 December 2026

**Decision:** Keep all models offline. The targets below measure submission
timing, team output and self-rated goals. No real LifeSync commitments or
reviewed focus windows were available. No synthetic events entered fitting,
assessment or clustering. No production threshold has been established.

### Reproduce

Use Python 3.13.9 with [the pinned environment](../requirements-eda.txt)
and the [approved sources](DATASETS.md). The benchmark rebuilds inputs
from verified raw files. Phase 3 matrices already contain fitted transforms,
so using those for a smaller training window could leak validation statistics.

```powershell
python -m pip install -r requirements-eda.txt
python scripts/acquire.py --offline
python scripts/baselines.py train
python scripts/baselines.py verify
```

The [source and split code](../scripts/baseline_data.py), [runner](../scripts/baselines.py)
and [plots](../scripts/baseline_plots.py) operate on the same splits. Use
`--output` with a fresh directory to preserve another run. Default output
`artifacts/phase5/` is ignored by Git. `results.json` stores source and code
hashes, environment, feature order, split sizes, scores, confusion counts,
calibration bins, training curves, permutation results and model checksums.
The ten supervised and eight clustering `.joblib` files include fitted
preprocessing. Raw-to-feature transformations remain in the source code.
Only load locally trusted artifacts. A checksum alongside a file can detect
accidental corruption but cannot establish who produced it.

Use scikit-learn 1.7.2, one numerical thread, seed 42. Numeric fields use
training medians with missing indicators and robust scaling. Categorical
fields use a missing category and one-hot encoding with unknowns ignored.
Each learning-curve point fits its own transformations. Logistic regression
uses default L2 regularization and at most 1,500 iterations. The decision
tree allows five levels and requires 30 rows per leaf. Both forests use 100
trees and a minimum of ten rows per leaf. Linear regression uses ordinary
least squares. No post-test hyperparameter search or recalibration occurred.

| Study and unit | Training | Validation | Test |
| --- | ---: | ---: | ---: |
| OULAD submissions | 22,624 / 3,779 students | 35,333 / 6,862 | 34,896 / 7,708 |
| Garment team-days | 542 | 443 | 212 |
| Diary ratings | 1,048 / 72 people | 465 / 70 | 536 / 71 |

### Classification · OULAD

Use scheduled weight, assessments due in the window, decision day, assessment
type, module, prior on-time fraction and prior submission count. History is
restricted to earlier days within the enrolment. Exclude banked work, missing
deadlines, attempts already submitted before the decision, and 2014B.
The training label cutoff precedes the October intake. The Phase 3 cap of day
300 applies to validation. Exclude students in earlier eligible 2013 cohorts
from later cohorts. Test students may contribute earlier events to their
own history. No student ID enters the feature matrix.

On time is positive. Majority predicts the most frequent class and uses the
fitted base rate as its probability. Validation Brier losses were 0.24600
(majority), 0.15006 (logistic), 0.15047 (tree) and **0.14961 (forest)**.
The following test values come from refitting on both development periods.

| Model | Accuracy | Precision | Recall | F1 | ROC AUC | PR AUC | AP | Brier | ECE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Majority | .71472 | .71472 | 1.00000 | .83363 | .50000 | .85736 | .71472 | .21485 | .10467 |
| Logistic | .82783 | .84031 | .93721 | .88612 | .80607 | .87434 | .87349 | .12541 | .04734 |
| Tree | .82671 | .84313 | .93072 | .88476 | .80793 | .88019 | .87285 | .12229 | .03289 |
| Forest | .82746 | .83999 | .93709 | .88589 | .81850 | .88813 | .88759 | .12659 | .06358 |

PR AUC uses trapezoids. For constant scores the line between endpoints
inflates that number. Average precision (AP) correctly equals prevalence
for the constant baseline. ECE weights absolute calibration gaps across ten
equal-width probability bins by their counts. No calibration fit used test data.
See `confusion.png` and `calibration.png`.

The validation-selected forest labeled 4,452 of 9,955 late attempts as on time
and 1,569 of 24,941 on-time attempts as late. The tree had lower test Brier
loss and ECE. Keep the original selection, since changing it after inspecting
the test set would turn that set into another validation set. On-time prevalence
rose from 51.2% to 67.3% to 71.5%. Course mix and schedule effects constrain
transfer. The sample excludes never-submitted tasks and cannot estimate their
probability of completion.

### Regression · team output and personal goal ratings

Garment inputs use the assumed pre-shift target, weekday, cleaned department
and previous five observed outputs per team and department. Preserve source
values above one. Diary inputs use prior-day sleep quality, activity, positive
and negative affect and goal rating, plus the prior seven reported rows'
goal mean and count. Previous-day features require adjacent days. Missing
outcomes are excluded. The 0–4 diary response is ordinal. Regression assumes
equal distances between levels and can predict outside the scale.

| Task | Model | Validation MAE | Test MAE | Test RMSE | Test R² |
| --- | --- | ---: | ---: | ---: | ---: |
| Team output | Mean | .14851 | .11530 | .15518 | −.01623 |
| Team output | Linear | .11650 | .09338 | .13529 | .22766 |
| Team output | Forest | **.11551** | .09405 | .13701 | .20782 |
| Goal rating | Mean | .92967 | .86570 | 1.07088 | −.00254 |
| Goal rating | Linear | **.79426** | .71622 | .90593 | .28251 |
| Goal rating | Forest | .81355 | .72653 | .91751 | .26406 |

March covers only 11 calendar days. Linear regression narrowly outperformed
the selected factory forest on that slice. The diary model improved over a
global mean for recurring participants. Day counts are relative to study
start. Availability at the recorded date is assumed. Neither result measures
personal focus minutes. Repeated students, teams and dates make row-level
independence implausible. Small differences have no established significance.

### Behavioural profiles · Flueckiger diaries

Use complete reports through day 23. For each of 70 people with at least ten,
standardize mean and sample SD of learning-goal ratings, mean sleep quality,
and log(1 + median weighted activity). K-Means uses 30 initializations.
Ward agglomeration is feasible at this sample size. For a stability check
fit each method independently on days 1–11 and 12–23 for the same 69 people
with at least five complete responses in both halves. ARI compares those
assignments. The full partition has no supervised test accuracy.

| Method | k | Sizes | Silhouette ↑ | Davies–Bouldin ↓ | Calinski–Harabasz ↑ | Half-period ARI ↑ |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| K-Means | 2 | 35/35 | .285 | 1.325 | 31.37 | .497 |
| Ward | 2 | 52/18 | .231 | 1.252 | 21.77 | .344 |
| K-Means | 3 | 29/37/4 | .322 | 1.037 | 31.79 | .454 |
| Ward | 3 | 48/18/4 | .281 | 1.036 | 24.90 | .328 |
| K-Means | 4 | 15/28/4/23 | .300 | 1.012 | 31.79 | .324 |
| Ward | 4 | 16/32/4/18 | .271 | 1.137 | 27.82 | .223 |
| K-Means | 5 | 13/8/4/24/21 | .286 | 1.055 | 32.20 | .261 |
| Ward | 5 | 32/18/4/6/10 | .264 | 1.055 | 28.46 | .199 |

Every k above two produced a four-person cluster. The five-person minimum
was an exploratory guard against overinterpreting tiny groups. The selected
K-Means groups averaged 2.65 versus 1.69 on goal attainment, 3.30 versus 2.74
on sleep quality, and 5.58 versus 4.63 on log activity. These are differences
on the very features used to form the groups. Modest separation and changing
assignments argue against permanent user labels or automatic recommendations.
See `clusters.png`.

### Diagnostics

`learning_curves.png` compares four chronological prefixes of distinct
training days. Shorter OULAD windows include only labels already observed by
the last included day. The forest's validation Brier loss flattened near
0.15 while training loss stayed below 0.09. More rows alone may not fix
changes between cohorts. `importance.png` shows validation loss increases
after shuffling one input five times on up to 3,000 validation rows.
The largest changes were assessment type (+.0810 Brier), prior team output
(+.0367 MAE) and earlier mean goals (+.1293 MAE). Shuffling can produce
unusual combinations of correlated features. These are model dependencies,
with no causal interpretation. Any further selection needs fresh test data.

## Research history

Phase 2 acquired two [external datasets](DATASETS.md) for inspection.
Neither supplies the LifeSync labels. Synthetic fixtures are limited to
software checks. No source was promoted to a training dataset.

Phase 2.1 added four longitudinal research datasets. The register defines
candidate proxy tasks and their eligible outcomes. Acquisition and coverage
checks provide no estimate of predictive performance.

## Phase 3 preparation

The [EDA report](EDA.md) describes seven research matrices and their limits.
Only preprocessing was fitted. Correlations and label counts describe the
source observations. A future validation study must refit the transformations
inside every fold and specify an evaluation target before fitting predictors.

## Phase 4 training data contract

The [training projection](DATABASE.md) emits one row per eligible decision,
grouped by verified account, target and consent generation. Tests exercised
the SQL joins and CSV stream with synthetic inputs. The example model record
only tests referential integrity. Phase 4 involved no model fitting or evaluation.
Before a personal experiment, record permission, data epoch, feature version,
as-of cutoff, label coverage, split dates and a baseline for each target.

## Phase 1 proposal for training and inference

Both models are opt-in and personal. See the [label definitions](MEASUREMENT.md)
and [collection plan](DATASETS.md). No cross-account pooling, external LLM
or deep learning is proposed for the MVP.

```mermaid
flowchart TB
    A[Eligible decision snapshot] --> B[Versioned feature function]
    B --> C{Current approved model?}
    C -->|No| D[Abstain and keep normal workflow]
    C -->|Yes| E[Validate inputs and serve estimate]
    D --> F[Later confirmed outcome]
    E --> F
    A --> G[Join by owner and decision ID]
    F --> G
    G --> H[Time-ordered training and validation]
    H --> I[Compare candidate and baseline]
    I --> J{Pass independent review?}
    J -->|Yes| K[Publish version atomically]
    J -->|No| L[Retain eligible version or abstain]
    K --> C
```

### A · Focus duration at session start

- **Unit and target.** One reviewed start with fixed budget `B`. Learn
  `confirmed minutes / B`, then bound the estimate to `[0, 1]` and multiply
  by the original budget. Evaluate the resulting **minutes**. Learning a
  fraction helps separate long planned windows from better use of time.
- **Available inputs.** Original budget, local start hour encoded as a sine
  and cosine pair, weekday, optional priority, count and median fraction
  of earlier reviewed windows. Exclude actual stop time, current interruptions,
  later check-ins and the current review. Use explicit missing indicators.
- **Comparison.** Predict `B` times the user's median earlier confirmed
  fraction as the simple baseline. Start with a scikit-learn Ridge regression
  pipeline. Standardize numeric inputs, encode categories and fit all
  transformations inside each training fold. Tune regularization on
  validation windows. Check whether the extra features improve on duration
  and history alone.
- **Evaluation.** Primary metric is mean absolute error in minutes. Also
  inspect signed errors, budget bands, unusual hours, coverage and how
  often estimates need clipping. A model that simply echoes the planned
  duration can look strong if almost all timers reach their cutoff.

### B · Completion by day end at commitment, Version 2

- **Unit and target.** One explicit commitment with a resolved binary label
  at its frozen local day boundary. Yes is 1 and confirmed no is 0. Preserve
  unresolved and withdrawn counts outside training.
- **Available inputs.** Remaining minutes in the day, task age, priority,
  known deadline slack, optional block estimate, number of open commitments
  and prior resolved fraction with its denominator. Never include final
  task state, later rescheduling, future focus time or post-cutoff feedback.
- **Comparison.** Start with the individual's historical resolved success
  fraction. Compare a regularized logistic regression predicting the
  probability of completion. Do not train a binary classifier on one class.
- **Evaluation.** Primary Brier score is the mean of `(probability − label)²`.
  Lower is better. Inspect reliability plots with bin counts, log loss,
  class balance, repeated-task effects and outcomes by remaining time.
  A good Brier score alone does not prove calibration. If recalibration is
  justified, fit it on separate earlier validation data and retest later.
  See [scikit-learn calibration](https://scikit-learn.org/stable/modules/calibration.html).

### Evaluation and promotion policy

1. Freeze the target, baseline, intended contexts, cutoff dates, reporting
   delay, minimum useful improvement and tolerable subgroup errors in a
   run plan **before** examining test results. Establish tolerances from
   pilot use and scheduling decisions. No numerical acceptance threshold
   has been validated. Until these choices are recorded, serving stays off.
2. Split by decision date in local-day groups, never random rows. Use
   expanding training windows and later validation periods, then a final
   untouched period. Exclude training labels that were unavailable at
   each cutoff. Keep overlapping outcome windows from crossing the split.
   Repeated commitments to one task deserve a sensitivity check holding
   entire tasks out. Use calendar boundaries for irregular logging.
3. Reproduce each feature using only records available at decision time.
   Fit imputers, encoders and scaling on the training fold. Compare on the
   same eligible observations and report abstentions, unresolved outcomes
   and sample counts. See [scikit-learn leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html).
4. Compare paired errors across later days. Estimate uncertainty with
   contiguous day blocks when enough independent history exists. If the
   improvement cannot be distinguished from noise, a required context is
   unsupported, or calibration is unreliable, abstain. Report failures.
   A favourable validation result must survive the untouched test and
   privacy, latency and reproducibility checks before promotion.
5. Record the run and review decision. A failed test consumes that holdout.
   Collect a later untouched period before trying again. Keep candidate
   predictions hidden during initial evaluation so they do not affect labels.

### Operation and continuous personalization

- **Cold start.** Use preferences and descriptive counts. No population
  average presented as personal. With consent, save decision snapshots
  prospectively even for unavailable forecasts.
- **Batch training.** Phase 11 implements a private weekly eligibility check
  and inactive staging for one account and target per invocation.
  Pin data cutoff, code, feature schema, consent epoch and dependencies.
  Keep manual review of candidate promotion. A production schedule
  and formal release policy still require approval.
- **Serving.** Publish allowlisted coefficients, intercept, feature order,
  category mapping, scaling and imputation parameters as versioned, bounded
  data in PostgreSQL. Test exported predictions against the fitted pipeline.
  Avoid loading arbitrary serialized Python objects. Swap the active pointer
  only after rechecking account state, consent, epoch and schema. If a future
  tree model needs a different format, review storage and integrity first.
- **Monitoring.** Compare recent confirmed errors with the historical
  baseline on the same decisions. Watch coverage, changing input distributions,
  out-of-range values, sparsity and shifts in weekday routines. Investigate
  changes before retraining. Disable stale, incompatible or degraded versions.
  Roll back only to a model still permitted for the current epoch.
- **Deletion and withdrawal.** Recheck permissions when reading inputs,
  publishing and serving. Invalidate affected versions and purge derived
  data following the [privacy lifecycle](SECURITY_AND_OPERATIONS.md).
- **Planning research.** A model conditioned on starting a session cannot
  identify outcomes of slots the user never chose. Collect separately
  permitted planning-time snapshots before testing ranking. Measure feasibility,
  edits, adherence and user usefulness separately. Never infer causation
  from a correlation or treat a dismissed plan as a failed task.

## Entry template for a real run

- **Run ID and date** — question, hypothesis, target, and prediction horizon.
- **Inputs** — dataset ID and version, inclusion rules, feature definitions,
  split boundaries, counts, and leakage checks.
- **Reproduction** — code revision, environment, command, random seed where
  applicable, algorithm, hyperparameters, and preprocessing.
- **Evaluation** — metric definition and units, baseline, measured results by
  split, error analysis, and any uncertainty or limitations.
- **Outcome** — conclusion, next decision, and reference to saved artifacts
  without exposing private paths or records. Record failed runs honestly.

See [Learning notes](LEARNING_NOTES.md) for the reasoning behind these checks.
