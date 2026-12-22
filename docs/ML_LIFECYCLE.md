# From a planning question to a monitored prediction

The following lifecycle covers personal forecasts. Planify’s opt-in
[study comparisons](MODEL_CARDS.md) use a separate frozen research export,
read no account history and never produce training outcomes here.

## 1. Define the decision

At the start of a focus timer, estimate how many minutes the user will
confirm before the original cutoff. At a task commitment, estimate the
probability of finishing by the end of that local day. The application can
show a rule or leave the estimate empty. The [label contract](MEASUREMENT.md)
defines withdrawals, pending sessions and unknown outcomes.

```mermaid
flowchart TD
    A[Consent and an explicit action] --> B[Freeze decision inputs]
    B --> C{Eligible personal version?}
    C -->|Yes| D[Scale and score]
    D --> E{Enough support?}
    C -->|No| F[Record reason and use rules]
    E -->|No| F
    E -->|Yes| G[Record estimate and version]
    G --> H[Observe later outcome]
    F --> H
    H --> I[Separate time folds and purge delayed labels]
    I --> J[Fit candidate on earlier data]
    J --> K[Validation and later comparison]
    K --> L{Eligible for private review?}
    L -->|Yes| M[Stage inactive record]
    L -->|No| N[Keep current version or rules]
    M --> O[Independent release decision required]
```

## 2. Establish what the data can answer

The [public inputs](DATASETS.md) test modelling techniques without using
personal accounts. OULAD contains recorded attempts. It leaves out a person
who never submitted, so a late-submission classifier is a poor substitute for
a completion predictor. Garment productivity describes teams. A diary
learning-goal rating is self-reported on a different scale. Keep each study
separate. Synthetic histories test software behaviour and cannot estimate
real predictive accuracy.

Verify source hashes, inspect missingness, duplicates and class balance, and
review distributions by time and participant. [The EDA](EDA.md) illustrates
why pooling people can reverse an association. Use strictly previous events
for histories, keep IDs outside the feature vector and fit imputers, scales
and category encoders on training rows only.

## 3. Capture evidence when it becomes available

The API saves an immutable decision snapshot with an owner, consent epoch,
feature version, decision time and horizon. A later review supplies the
focus label. A live task completion can still be reversed before the day
closes. Omit unresolved outcomes from supervised fitting. Measure the
fraction observed so selective reviews remain visible.

For example, a committed task may be marked done at noon and reopened at
four. Using its noon state as a final label would reward a prediction that
was never verified. Using either edit to predict the morning decision
would leak future information.

## 4. Reproduce training at inference

[The shared feature contract](../apps/api/personal.py) computes cyclic local
time features for focus, priority indicators, prior behaviour and budget.
Completion adds remaining elapsed minutes, task age, open workload,
deadline slack and missingness flags. UTC subtraction handles clock changes.
The [private trainer](../scripts/personal_fit.py) learns means and scales
from the fit period. For each feature `z = (x − mean) / scale`.

- **Completion.** Logistic regression converts `b + Σ wᵢzᵢ` to a number
  between zero and one using the sigmoid. Brier loss averages `(p − y)²`.
  It penalizes confident errors. Both outcomes must appear in the fit
  and validation folds.
- **Focus.** Ridge regression fits the confirmed fraction of the original
  budget with a penalty on large weights. Clamp the estimate to [0, 1],
  multiply by the budget and evaluate absolute error in minutes.
- **Explanations.** Group signed contributions from standardized features.
  These are associations learned from observations. The explanation
  cannot establish that changing an input will cause a better result.

## 5. Validate before review

Use chronological fit, validation and later test windows. A decision in
the fit period whose outcome arrives after the boundary is excluded.
Equal cutoff decisions abstain at serving and remain in the coverage
denominator. Test transfer with disjoint people where the research design
permits it. Compare errors against history and a fixed midpoint on the same
eligible decisions. Check calibration and missing predictions. The weekly
recalibration estimate is diagnostic only.

**Observed evidence.** The public diary's incremental mean achieved later
MAE 0.70606 against 0.86740 for a pooled mean. The four-report minimum
failed the later uncertainty check. The observations come from frequent
reporters. There is no established minimum for a LifeSync account. See
[full results](ML_EXPERIMENTS.md) and [model cards](MODEL_CARDS.md).

## 6. Package and operate cautiously

The trainer exports `personal-v1` with ordered feature names, means, scales,
weights, intercept, time boundary, revision, evidence bands and policy.
It checks prediction parity with scikit-learn. The private database holds
parameters and an owner-bound checksum. This detects accidental changes.
It cannot defend against a malicious administrator who can replace both.

[The operator job](../scripts/learning_job.py) reads a trainer-only
`LIFESYNC_DATABASE_URL`, one `LIFESYNC_JOB_SUBJECT` and a reviewed
`LIFESYNC_REVIEW_POLICY`. Its `weekly` action stages eligible candidates
inactive. A scheduler is not installed. Do not copy synthetic thresholds
into production. Promotion requires independent criteria, later outcomes
and an approved operator procedure. No production revision is active.

The API loads only an eligible account version during the original
transaction. Wrong owners, invalid checksums, expired versions, weak bands
and incompatible inputs yield an abstention. The UI distinguishes an
estimate from a rule. Subsequent reads return the saved decision, keeping
later events out of the original estimate.

## 7. Detect change and recover

Track paired loss against history, calibration, coverage, missing outcomes,
changes in timing and budget, abstention reasons and revision age. Distinguish
a shift in inputs from a shift in outcome relationships. Consent withdrawal
or reset invalidates affected history. Keep ratings separate from outcome
labels. Exclude influenced suggestions from timing feedback to reduce loops.

If a version degrades, stop promotion and review the relevant revisions.
Use a separate authorized review login with access to `ls_owner` for
recovery. The training and API logins cannot perform activation.
Use the version-checked `rollback` action with the expected current version
and an eligible predecessor, or withdraw the active revision to use rules.
Never restore a revoked generation. The [operations guide](SECURITY_AND_OPERATIONS.md)
covers operator boundaries. Evaluate any improvement in routines separately
with a prospective comparison and appropriate consent.
