# Phase 3 · Exploratory data analysis and preprocessing

14 December 2026 · Six public studies, seven task-specific tables, one isolated
synthetic schema check. See the [source ledger](DATASETS.md) for checksum pins,
attribution and license terms. The StudentLife and Beck extracts inherit
noncommercial restrictions. Keep raw and derived records out of Git.

The source notebooks omit execution outputs and local execution metadata.
The findings below describe the original experiments.

## What the data says

The most consequential difference appears in the learning diaries. Across
1,441 training observations with history from 72 students, the Pearson
correlation between earlier and current goal ratings is **0.419**. After
subtracting each person's paired averages it is **−0.094**. A student with
consistently higher ratings can drive the pooled association even if their
own day-to-day fluctuations carry little signal. Short histories and
overlapping windows can also bias the centered estimate. Treat this as a
reason to test personal baselines on later days. Neither statistic estimates
forecast accuracy.

| Requested relationship | What the available observations support |
| --- | --- |
| Sleep duration and productivity | Direct pairing unavailable. Prior sleep **quality** and next-day learning-goal rating have pooled Pearson 0.191 and within-student centered Pearson 0.021 over 1,374 pairs. In StudentLife, prior sensor sleep duration and stress have pooled Pearson −0.104 over 704 pairs. Stress and attainment describe different outcomes. |
| Screen time and completion | Phone unlock summaries and submission dates come from distinct studies. Click counts measure interactions without screen duration. No valid shared outcome. |
| Hour and focus | Beck prompts allow time-of-day descriptions of self-reported procrastination. In the training period, 10.0% of 762 answered prompts at 08–11 and 18.2% of 901 at 16–19 report it. Response timing, repeated participants and varying sample sizes limit interpretation. Focus minutes are unavailable. |
| Difficulty and completion | Beck measures difficulty getting started. OULAD assessment weight describes grade contribution. Neither provides an explicit task difficulty rating paired with completion. |
| Break frequency and focus duration | Missing reviewed focus intervals and pause counts. Fictional fixtures are reserved for software checks. |
| Workload and completion | In the selected OULAD training attempts, 72.0% were on time with one scheduled assessment in the window (35,544 attempts), versus 39.6% with two (23,575). The seven- and eight-assessment groups reach 73.1% and 71.2%. Module composition differs strongly. Only BBB and DDD contribute to the two-assessment group. Avoid causal claims and extrapolation to tasks never submitted. |
| Historical behaviour and future productivity | Prior five team observations correlate with current factory output at Spearman 0.535 over 961 pairs. The diary result above concerns self-reported attainment. Individual confirmed focus duration still needs prospective observation. |

These comparisons use training rows and pairwise observed values. Centered
means use the entire descriptive training period and never enter prediction
features. Repeated observations violate independent-row assumptions. The
notebooks show counts and effect sizes without independent-row significance
claims. For uncertainty in a later experiment, resample whole participants
or blocks of days appropriate to the prediction question.

## Read and reproduce

1. [Source quality](../notebooks/01_source_quality.ipynb) profiles 13 tables,
   including all 10,655,280 OULAD click rows. It writes per-table counts and
   per-field types, missingness, cardinality, quartiles and outlier flags to
   `data/interim/table_inventory.csv` and `data/interim/field_profile.csv`.
2. [Behaviour and deadlines](../notebooks/02_behaviour_and_deadlines.ipynb)
   examines distributions, time patterns, binary balance, repeated observations,
   workload and rank correlations. The figures use Matplotlib.
3. [Preprocessing and leakage](../notebooks/03_preprocessing_and_leakage.ipynb)
   replays the seven transformations, verifies the saved numbers and changes
   future values in memory to test history isolation.

For the full test suite install [requirements-advanced.txt](../requirements-advanced.txt)
instead of the smaller notebook environment. For notebooks alone,
use Python 3.13.9 and the analysis environment in [requirements-eda.txt](../requirements-eda.txt).
Use a fresh virtual environment outside synced storage. Install with
`python -m pip install -r requirements-eda.txt` to apply the
[dependency constraints](../constraints-eda.txt). NumPy and pandas
handle arrays and tables, SciPy supports rank statistics and scikit-learn
fits the transforms. From the repository root in PowerShell, run the following
after restoring [approved data](DATASETS.md). Generate the default synthetic
fixture only if absent. The first notebook uses it for an isolated schema check.

```powershell
python scripts/acquire.py --offline
if (-not (Test-Path -LiteralPath data/synthetic/SYNTHETIC_v1_seed42_users4_days28.jsonl)) {
    python scripts/generate_synthetic.py
}
python scripts/preprocess.py
python -m unittest discover -s scripts -p "test_*.py" -v
jupyter nbconvert --execute --to notebook --inplace --ExecutePreprocessor.timeout=300 notebooks/*.ipynb
```

The [reader](../scripts/study_data.py) verifies local source hashes and reads
the larger click table only during full EDA. The [preprocessor](../scripts/preprocess.py)
regenerates `data/processed/*.csv` and `research.json` from public data.
Phase 12 sorts OULAD attempts by forecast day, assessment ID and student ID.
The third notebook aligns older CSVs by those keys before comparing
partitions, features and targets. Duplicate attempt keys stop preprocessing.
Use each manifest entry's `features` as the **only predictor columns**.
The outcome, participant/group identifiers, time marker and partition support
evaluation and auditing. Rebuild from raw using `transform(study)` to obtain
the fitted scikit-learn transformer. The manifest lists columns and split
rules, while fitted state lives in memory. Every study has its own fit.

## Split and feature contracts

| Matrix | Training / holdout | Decision and inputs |
| --- | ---: | --- |
| `mat.csv` | 349 / 46 | Transfer from GP to MS school, using age, commute, past failures, study-time band, support and intentions. G3 is the outcome. |
| `por.csv` | 423 / 226 | Same school boundary in the other subject. Possible shared pupils prevent combining the two evaluations as independent evidence. |
| `garment.csv` | 985 / 212 | Before March 2015 / March. Assume production target is set at shift start. Use calendar weekday, cleaned department and the previous five recorded outputs for that team and department. |
| `diary.csv` | 1,513 / 536 | Before study day 24 / days 24 onward with observed goal rating. Prior-day quality, activity, affect and goal rating plus earlier goal mean and count. |
| `wang.csv` | 963 / 145 | Before 15 May 2013 / from that date. Prior-day sleep duration, quality and stress, weekday, recent stress history and standard deviation of previous sleep durations. Target is reported stress. |
| `beck.csv` | 3,610 / 5,055 | Before 1 January 2019 / from that date. At prompt response, use recorded weekday, cyclical hour, prior report rate, elapsed hours and last available energy rating. Target is the current procrastination flag. Different cohorts may enter later. |
| `oulad.csv` | 62,864 / 37,811 | 2013 starts with submissions observed by course day 300 / 2014J starts. Leave 2014B as a time gap. Forecast at the start of due day minus seven from scheduled weight, module, type, course day, assessment density, earlier submission count and earlier on-time fraction. |

- **Time assumptions.** The daily tasks simulate sequential updates. Inputs
  use earlier recorded days only. Require a one-day gap for yesterday's
  values. Rolling statistics cover the last seven recorded rows before the
  current row, which may span more than seven days. Earlier holdout reports
  can inform later decisions after observation. A single forecast for an
  entire future period would require frozen history. The public files lack
  reliable receipt times. These simulations assume reports were available
  at the recorded time, while live features must check receipt times.
- **Dates.** Use source-local calendar dates and reported hour and minute.
  Sine and cosine keep midnight adjacent to 23:59. Relative study days carry
  no assumed weekday. Course day can be negative before the start. Static
  school survey timing is uncertain, so interpret the school task as a
  cross-sectional transfer benchmark. Omit period grades, full-course
  absences and other late fields to reduce leakage risk.
- **Deadlines.** Require a known due date, original attempt and a recorded
  submission on or after the forecast day. The horizon is fixed, so a
  constant days-to-deadline column adds no information. Count deadlines
  from forecast day through due day inclusive using the module schedule
  assumed known in advance. Aggregate earlier submissions by day within the
  same enrolment, then join strictly before the forecast day. Zero prior
  attempts gives an unknown rate. The day-300 limit can omit very late
  training attempts. Eligibility is retrospective, so even an excellent
  classifier here could not estimate non-submission risk for a live roster.
- **Unavailable history.** Habit completion, recent verified focus duration,
  break frequency and explicit commitments lack empirical observations.
  Prior on-time submissions measure a narrower behaviour than personal task
  completion. No rows are matched across studies.

## Data treatment and expected impact

- **Missing values.** Drop missing labels from supervised exports. All 62
  missing diary goals occurred on day 32. In Beck, 561 of 3,610 training
  responses are positive (15.54%). In OULAD, 37,593 of 62,864 training
  attempts are on time (59.8%). Keep natural frequencies. A later classifier
  should compare calibration and minority-class recall with simple baselines.
  Preserve unavailable numeric inputs with training medians and indicators
  for fields missing during fitting. This keeps sparse rows but compresses
  variation. Missingness may encode survey design. Previous energy can become
  stale. All 506 missing factory WIP entries occur in finishing, so this
  field is excluded. Unobserved personal records remain unknown.
- **Categories.** Strip department whitespace and map `sweing` to sewing.
  Use a missing category and one-hot columns learned on training data.
  Unseen levels give an all-zero group, avoiding inference failures while
  losing category-specific information. Exclude identity columns to limit
  memorization.
- **Extremes.** Mask 18 negative sensor sleep durations and apply the
  physical range 0–24 hours before constructing sleep history. Keep the
  37 factory outcomes above one pending clarification. Tukey fences are
  diagnostics only. Robust scaling subtracts the training median and divides
  by the training IQR after imputation. This reduces sensitivity of the
  scale to tails and helps regularized models compare features in different
  units. Extreme observations may still have leverage.
- **Duplicates.** The click log has 787,170 repeated full rows beyond first
  occurrences. Other source tables have zero exact repeats. Preserve the
  log pending event semantics and omit click features. Ambiguous person-day,
  response-minute or departmental team-day keys stop history construction.
- **Holdout discipline.** Descriptive file-quality checks cover the full
  release. Fit medians, scales and vocabularies on labeled training rows
  only. Any later cross-validation needs a fresh fit within each training
  fold. Repeated people are appropriate for sequential forecasting. Testing
  new-user generalization needs a separate participant split. These choices
  have yet to be evaluated against predictive performance.
