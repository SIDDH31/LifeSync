# Public dataset catalog

Reviewed 11 December 2026 for [LifeSync's two forecast targets](MEASUREMENT.md).
Phase 2 acquired entries 01 and 02. On 14 December, Phase 2.1 added
03, 05, 08 and 10. See the [local file audit](DATASETS.md) for exact
release versions, licenses and measured coverage. The remaining entries
are metadata and literature reviews. Their counts belong to the stated study
or table. A response, participant, team, sensor window and day are different
units. Unknown counts are explicitly identified. No participant records
from the research-only sources were downloaded.

**Rights shorthand.** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
requires attribution, a license link and disclosure of changes. [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)
also limits reuse to noncommercial purposes. CC0 is a public domain dedication.
Keep provenance even for CC0. Follow the exact release's terms, avoid
re-identification and check permissions again before redistribution or
production use. Access to a repository entry alone does not authorize a
download for this project.

## 01 · Student Performance — UCI

[Paulo Cortez, 2008, UCI 320](https://archive.ics.uci.edu/dataset/320/student+performance)
· [DOI](https://doi.org/10.24432/C5TG7T) · CC BY 4.0 · **Downloaded**

- **Unit and files.** Nested ZIP, two semicolon CSVs with 33 columns each,
  text notes and an R merge example. Counted 395 maths and 649 Portuguese
  course records. The included notes report 382 students in both. This
  implies 662 people if the overlap is exact, but the suggested match uses
  shared attributes, with no stable student ID. Unique users unverified.
- **Inputs and outcome.** Time spent studying in bands, failures, absences,
  family support, activities, prior grades G1/G2 and final grade G3.
- **Quality and use.** No blanks or question marks in either CSV. Two
  Portuguese schools, self-report and school records. Use for an
  academic-performance regression exercise. Drop late grades and full-period
  absence totals for early predictions. Do not join pupils by demographics
  or infer daily work quality from grades.

## 02 · Productivity Prediction of Garment Employees — UCI

[UCI 597, 2020](https://archive.ics.uci.edu/dataset/597/productivity+prediction+of+garment+employees)
· [DOI](https://doi.org/10.24432/C51S6D) · CC BY 4.0 · **Downloaded**

- **Unit and files.** ZIP with one CSV. Counted 1,197 production observations,
  15 columns, 59 distinct dates and 12 team codes. No worker IDs or
  count of unique employees. Staffing counts can repeat across observations.
- **Inputs and outcome.** Department, team, date, target, standard minute
  value, work in progress, overtime, incentives, idle time, style changes and
  staffing. Target `actual_productivity` is a factory output measure.
- **Quality and use.** All 506 blank `wip` cells occur in finishing. Raw
  department spellings include `sweing` and a trailing space in one variant
  of finishing. There are 37 target values above 1 despite the catalog's
  stated range. Investigate before clipping or imputing. Useful for later
  time-ordered team regression, missingness and leakage exercises. End-of-shift
  variables may be unavailable in advance. No inference about personal focus.

## 03 · Open University Learning Analytics Dataset (OULAD)

[UCI 349](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset)
· [Original descriptor](https://pmc.ncbi.nlm.nih.gov/articles/PMC5704676/)
· [Published table audit](https://www.frontiersin.org/journals/education/articles/10.3389/feduc.2026.1917092/full)
· CC BY 4.0

- **Unit and files.** Seven CSV tables. The audit counts 28,785 distinct
  students, 32,593 enrolments, 173,912 assessment records and 10,655,280
  interaction rows across 22 presentations. Interaction rows aggregate clicks.
- **Inputs and outcome.** Registration, prior attempts, material, date,
  click totals, assessment type, due day, submission day, score and final
  module result. Derive on-time submission among eligible observed attempts
  by comparing submission and due days.
- **Quality and use.** Missing examination dates, transferred credit,
  withdrawals and unobserved submissions complicate the denominator.
  Build the eligible assessment roster first. Exclude banked credit and
  unclear deadlines. For a submission-risk study, use only activity already
  observed at the forecast cutoff. Submission timing is a useful proxy for
  task deadlines. It does not establish intent, effort or procrastination.

## 04 · Human Activity Recognition Using Smartphones — UCI

[Reyes-Ortiz et al., UCI 240](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones)
· CC BY 4.0

- **Unit and files.** 10,299 overlapping windows from 30 volunteers, ZIP
  with whitespace-delimited TXT features, signals, subjects and labels.
- **Inputs and outcome.** Waist-mounted phone acceleration and angular
  velocity, 561 derived features, six labeled activities covering walking,
  stairs and postures.
- **Quality and use.** UCI reports no missing values. Scripted movement,
  a specific device and 50% window overlap limit generalization. Preserve
  subject-disjoint splits for activity classification. Movement sensing
  cannot identify screen distraction or focused work.

## 05 · StudentLife — Dartmouth

[Study author's account, section 2.5](https://www.cs.dartmouth.edu/~campbell/dr_rui_wang_thesis-2018.pdf#page=63)
· [Zenodo RData conversion](https://zenodo.org/records/3529253)
· [Conversion metadata](https://zenodo.org/api/records/3529253)

- **Unit and files.** The study reports 48 students over ten weeks and
  35,295 combined ecological momentary assessment and photographic affect
  responses. This is not a row count for every sensor stream. The verified
  conversion provides ZIP-compressed R tables. The original Dartmouth
  endpoint was unreachable during review.
- **Inputs and outcome.** Smartphone activity and mobility, sleep reports,
  stress, mood, exercise, daily activities and academic context. Possible
  targets include next reported stress or changes in routines.
- **Quality and use.** Irregular phone sampling, skipped prompts, sensitive
  location traces and one campus. No verified complete-case count. Study
  within-person routine changes and align asynchronous streams by person
  and time. Phone activity alone cannot prove distraction.
- **Rights.** The Zenodo conversion lists CC BY 4.0. Original data terms
  could not be independently confirmed. Resolve upstream rights and
  sensitive-field handling before use. Do not apply a software license to data.

## 06 · FitBit Fitness Tracker Data — Kaggle

[Kaggle, arashnic](https://www.kaggle.com/datasets/arashnic/fitbit)
· [Original Zenodo study](https://zenodo.org/records/53894)
· [Table-level audit](https://joeypetosa.github.io/bellabeat_cs/)

- **Unit and files.** CSV exports at daily and finer resolutions. The
  repository describes 30 consenting users. A published notebook counts
  940 daily activity rows for 33 IDs and 413 sleep rows for 24 IDs. These
  ID counts are table-specific. The discrepancy remains unresolved.
- **Inputs and outcome.** Steps, intensity minutes, sedentary time,
  calories, sleep duration, time in bed and heart rate. No designated
  productivity target. Study next-day movement or routine clusters.
- **Quality and use.** Uneven tracker support and incomplete sleep coverage.
  Audit duplicate ID-date pairs before linking. Non-wear can resemble
  inactivity. Useful for sleep/activity pipelines, without task outcomes.
- **Rights.** [Kaggle metadata](https://www.kaggle.com/api/v1/datasets/view/arashnic/fitbit)
  lists CC0. [Original DOI metadata](https://api.datacite.org/dois/10.5281/zenodo.53894)
  lists CC BY 4.0. Prefer the original with attribution after version review.
  Do not assume the mirror removes those obligations.

## 07 · A Wearable Exam Stress Dataset for Predicting Cognitive Performance in Real-World Settings

[PhysioNet v1.0.0, Amin et al.](https://physionet.org/content/wearable-exam-stress/1.0.0/)
· [ODC Attribution 1.0](https://opendatacommons.org/licenses/by/1-0/)
· credit the database and retain required notices.

- **Unit and files.** Ten students with three exams each, yielding 30
  student-exam sessions by design. Per-signal CSV, TXT metadata and grades.
  Sensor sample counts vary with duration and frequency.
- **Inputs and outcome.** Electrodermal activity, pulse, temperature,
  heart rate, beat intervals and acceleration paired with exam grades.
- **Quality and use.** Motion artefacts and very few independent people.
  Missingness per channel unverified. Useful for signal-quality work or
  grade regression with participant grouping. The exam setting is a
  stressor, with no direct label for daily perceived stress or energy.

## 08 · How health behaviors relate to academic performance via affect

[Flueckiger et al., Harvard Dataverse](https://doi.org/10.7910/DVN/27388)
· [Metadata](https://api.datacite.org/dois/10.7910/dvn/27388)
· [Study](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0111080)
· [openESM dictionary](https://openesmdata.org/datasets/0015_flueckiger/)
· [Harmonized release](https://zenodo.org/records/17347647)
· CC0 1.0 for both listed releases. Credit the study and harmonizers.

- **Unit and files.** The paper reports 2,111 daily responses from 72
  analyzed students across 32 days, with 8–32 responses per person.
  Harvard lists tabular and text files. The harmonized release is TSV
  with an RTF codebook. Treat these as alternative versions of one cohort.
- **Inputs and outcome.** Sleep quality, weighted physical activity,
  positive and negative affect, day and self-rated learning-goal attainment
  from 0 to 4.
- **Quality and use.** Incomplete diaries, one psychology cohort during exams,
  no exact raw timestamp in the harmonized dictionary. Best same-person
  sleep and learning proxy here. Explore within-person associations or
  lagged ordinal prediction. Same-survey responses do not establish what
  was known in the morning. Goal attainment differs from confirmed minutes.

## 09 · Data for Digital Addiction — Harvard Dataverse

[Allcott, Gentzkow and Song, v2](https://doi.org/10.7910/DVN/GN636M)
· [DataCite record](https://api.datacite.org/dois/10.7910/dvn/gn636m)
· [Study design and sample](https://www.ftc.gov/system/files/documents/public_events/1588356/songallcotgentzkow_updated.pdf#page=9)

- **Unit and files.** 4,038 first-survey completions, 2,126 randomized
  participants. Total rows in released tables unverified. DataCite lists
  TSV, XLSX and Markdown.
- **Inputs and outcome.** Phone usage, surveys, incentives and app limits.
  Investigate subsequent screen minutes and intervention response. Confirm
  the available fields against the release before analysis.
- **Quality and use.** Eligibility screening, device constraints and
  attrition. Evaluate digital distraction interventions using randomized
  assignment and appropriate follow-up. Screen minutes can include useful
  work. The results cannot validate LifeSync schedule recommendations.
- **Rights.** Metadata specifies custom terms. The Dataverse page required
  browser verification. No reuse clearance inferred from open metadata.

## 10 · Beck (2022) — openESM

[Study dictionary](https://openesmdata.org/datasets/0060_beck/)
· [Zenodo release](https://zenodo.org/records/17361673)
· CC BY-NC 4.0, cite the original researchers and openESM. Exclude from
commercial use without separate permission.

- **Unit and files.** 199 students. Up to 109 observations and 43 days
  reported as maxima. Total response rows unverified. TSV with XLSX codebook.
- **Inputs and outcome.** Local timing, difficulty starting, persistence,
  energy, personality and affect. Predict a later self-reported difficulty
  rating or study changes in energy within an individual.
- **Quality and use.** Unknown missed prompts, no reliable prompt number,
  duplicate responses removed in harmonization and an intervention context.
  A persistence rating gives no task ID or externally verified completion.

## 11 · Procrastination Status Classification — Bangladeshi survey

[Zenodo v1.0](https://zenodo.org/records/17065716)
· [Version metadata](https://api.datacite.org/dois/10.5281/zenodo.17065716)
· CC BY 4.0

- **Unit and files.** 674 survey records in CSV. Unique people unverified.
  Twenty Likert items cover starting, postponing and scheduling. The
  release describes a binary procrastination class.
- **Quality and use.** Missingness unverified. The v1 description gives
  values from −2 to +2, so the maximum sum is 40. Its stated threshold
  of 50 is inconsistent with that encoding. Even a corrected class computed
  from input items creates a circular classification exercise. Reject this
  label for prediction. Inspect later revisions and scoring before considering
  exploratory item clustering. This finding concerns the specified version.

## 12 · American Time Use Survey 2023 — US Bureau of Labor Statistics

[BLS microdata](https://www.bls.gov/tus/data/datafiles-2023.htm)
· [ATUS-X sample size](https://www.atusdata.org/atus/sample_summary.shtml)
· [BLS copyright policy](https://www.bls.gov/bls/linksite.htm)
· BLS data are public domain. Cite BLS and use the original release.

- **Unit and files.** 8,548 respondents with one diary day each. Activity
  episode count not verified. ZIPs containing comma-delimited data.
- **Inputs and outcome.** Activity codes, start and end times, location,
  work status and survey weights. Derive study, paid work, leisure or sleep
  minutes and compare time-allocation patterns.
- **Quality and use.** Recall error, survey nonresponse and one day per
  person. Review documented special codes and apply survey weights for
  population summaries. Useful for clustering diary types and checking
  time budgets. One day cannot reveal an individual's recurring routine.
