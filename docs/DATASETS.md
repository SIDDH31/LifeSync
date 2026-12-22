# Dataset register

## Phase 14.2 · Study model export

The [Planify comparison](ML_EXPERIMENTS.md) uses the existing
[Open University Learning Analytics Dataset](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset)
by Kuzilek, Hlosta and Zdrahal under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
and the [Flueckiger openESM release](https://zenodo.org/records/22809512)
under CC0. Adaptations include averaging predictions by earlier coursework
history and averaging the linear model over observed development wellness
inputs. The exported JSON contains aggregate values, coefficients and
artifact hashes. It excludes observations, identifiers and private data.
No new download, merged population or noncommercial study input.


See the [Phase 3 report](EDA.md) for exploratory findings, derived tables,
training boundaries and analysis dependencies.

**Phase 11 · Existing data only.** [LS-11](ML_EXPERIMENTS.md) reads the
verified Flueckiger diary through the offline loader. It uses participant
ID only for grouping, relative day and observed learning-goal ratings.
There are no new downloads, merged identities or exported histories.
Other Phase 11 checks use constructed examples or the existing isolated
integration fixture. Adaptive planning reads only eligible account rows.
No consented LifeSync evaluation cohort was available.

**Phase 9 · Synthetic integration only.** The [test builder](../apps/api/tests/personal_fixture.py)
generates 60 fictional task commitments and 60 reviewed focus windows for
one disposable identity per run. Alternating task priorities determine
artificial outcomes. This deliberately exercises both classes and minute
values. It provides no evidence about human behavior. A normal test login
uses the same account path as the browser, exclusively in an isolated
loopback `lifesync_test` database. Test revisions carry a synthetic flag.
No rows are saved to disk as a dataset, pooled, or added to research results.

**Phase 6 · Advanced evaluation.** Reused the same three public releases and
the exact LS-05 partitions. A separate transfer check uses the 2014B intake
omitted from baseline modeling, restricted to eligible submissions from
students absent from eligible 2013 cohorts. The [model cards](MODEL_CARDS.md)
give purposes and restrictions. No new downloads or personal data collection.

**Phase 5 · Offline use.** The [baseline experiments](ML_EXPERIMENTS.md)
use the pinned OULAD, Garment Productivity and Flueckiger releases in
separate studies. School grades, stress and procrastination labels from
the other sources do not answer the chosen prediction questions. The
research models and aggregate reports are local, excluded from Git and
ineligible for personal prediction. No new files were downloaded.

**Phase 2.1 · 14 December 2026.** Six public datasets are available locally.
The initial two UCI archives are accompanied by OULAD and three harmonized
openESM studies. All are kept in their original downloaded form in
`data/raw/`. Personal LifeSync labels still require the first-party pilot.

### New data available for future experiments

The counts below were measured on the acquired bytes. A missing diary
response reduces the number of labeled examples. Different studies have
different respondents, instruments, sampling intervals and licenses.

| Dataset and terms | Observation and coverage | Candidate experiment and validation boundary |
| --- | --- | --- |
| [OULAD, Kuzilek, Hlosta and Zdrahal](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset), CC BY 4.0 | 32,593 enrolments from 28,785 student IDs. Of 173,912 submission records, 1,909 carried banked credit. Among the rest, 2,865 lacked a usable date, 119,820 arrived by the listed deadline and 49,318 arrived later. | Predict timeliness conditional on a recorded submission. Freeze engagement features before the due day. Keep submission date, score and final course result out of inputs. Estimate non-submission risk only after constructing an eligible roster that accounts for withdrawals and missing records. Evaluate on later presentations. |
| [Flueckiger et al., openESM release](https://zenodo.org/records/22809512), CC0 | 2,111 daily responses from 72 people. 2,049 have a learning-goal rating and 2,101 have a sleep-quality rating. | Predict next-day self-rated learning-goal attainment on its 0–4 scale from a person's earlier diaries. Require consecutive calendar days for a one-day lag. Compare against that person's historical median on a later time period. |
| [Wang et al., harmonized StudentLife release](https://zenodo.org/records/17347426), CC BY-NC 4.0 | 1,912 aggregated rows, 49 IDs, 1,108 observed stress ratings and 1,090 sleep-quality ratings. The original study reports 48 participants. The harmonized ID count describes this specific release. | Explore routine changes and forecast later reported stress using earlier sleep and activity. Same-day aggregates can include observations made after a prompt. Missing phone data may reflect non-wear or nonresponse. |
| [Beck, harmonized openESM release](https://zenodo.org/records/22764751), CC BY-NC 4.0 | 8,672 responses from 199 IDs. Of 8,665 observed procrastination flags, 1,522 are positive. Energy appears in 1,368 records and difficulty starting in 1,440. | Forecast a subsequent observed procrastination report from earlier responses and elapsed time. Avoid random row splits, current-prompt predictors and silently replacing unanswered energy items with zero. |

For either noncommercial release, keep research outputs within the license
scope. Review permissions before commercial reuse. Credit the original
authors and openESM when using harmonized data. The StudentLife files used
here contain daily summaries. The upstream raw sensor archive and the
separate RData mirror were outside this acquisition. Consult the
[study dictionaries](DATASET_CATALOG.md) before interpreting scale direction,
missing codes or timestamps.

The [Phase 2.1 manifest](../scripts/research_sources.json) records exact
file URLs, sizes and SHA-256 hashes. The UCI ZIP contains seven CSV tables
and documentation. The three TSVs are accompanied by the Flueckiger RTF
and Beck XLSX codebooks. The Zenodo downloads matched the file sizes and
MD5 checksums published by their respective records. Research files and
codebooks can be restored with the same acquisition command below.

See the [12 dataset profiles](DATASET_CATALOG.md) for verified links, counts,
units, formats, features, targets, rights, missingness and limitations.
See the [forecast contract](MEASUREMENT.md) before choosing a label.

## Best source by question

| Question | Recommended evidence | Limit |
| --- | --- | --- |
| Productivity prediction | LifeSync session starts and reviewed minutes. For a separate external proxy, use [Flueckiger](https://openesmdata.org/datasets/0015_flueckiger/). The downloaded garment file can test regression data handling. | Learning-goal ratings and team output cannot calibrate individual focus minutes. |
| Task completion prediction | LifeSync commitments and explicit outcomes. [OULAD](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset) is the best external study of deadline behaviour here. | Only compare eligible, non-transferred submissions with known due dates. Missing submissions need roster and withdrawal context. |
| Behavioural pattern recognition | [StudentLife](https://zenodo.org/records/3529253) for longitudinal routines after rights review. [UCI HAR](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones) for movement classification. | Controlled sensor windows cannot measure phone distraction. |
| Sleep and productivity | [Flueckiger study](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0111080) measures sleep quality and learning goals in the same diaries. | Estimate within-person associations. Avoid causal or clinical claims. |
| Personalized recommendations | Explicit LifeSync availability and preferences from day one, then observed plan choices, edits and outcomes. [Digital Addiction](https://doi.org/10.7910/DVN/GN636M) informs intervention design only. | Unchosen slots have no outcome. Observed acceptance alone is not evidence of benefit. |

For a first educational experiment, the Flueckiger diary offers a compact
repeated-measures problem. OULAD offers a larger deadline prediction problem
with explicit dates and a more involved eligibility definition.

## Acquisition ledger and reproduction

Source URLs are the exact UCI payloads used. Pins are SHA-256 fingerprints
of the first successful retrieval, not publisher signatures. A second HTTPS
fetch matched each pin. No edits, extraction to disk or format conversion
were applied to the archives.

| ID and publisher | File and UTC acquisition | Size in bytes | SHA-256 |
| --- | --- | --- | --- |
| [UCI 320, Cortez](https://archive.ics.uci.edu/static/public/320/student+performance.zip) | `data/raw/student.zip`, 2026-12-11 13:42:50 | 40,735 | `82ae9d66437b9808df42e8c89d2bb179c46e9cfbcf06f38abc1d20b3b747e177` |
| [UCI 597](https://archive.ics.uci.edu/static/public/597/productivity+prediction+of+garment+employees.zip) | `data/raw/garment.zip`, 2026-12-11 13:42:52 | 95,095 | `446026846b37d73800d1fd01b852ceaf95f086f15a626802d784154f63885bc2` |

Both are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Retain the [catalog citations](DATASET_CATALOG.md) with derivatives.
Check each source’s terms before use. Never place private pilot data here.

Run from the project root using Python 3.11+ standard library only. Tested
with Python 3.13.9. The default command creates all four data directories.

```powershell
python scripts/acquire.py
python scripts/acquire.py --offline
python scripts/audit_sources.py
python -m unittest discover -s scripts -p "test_data.py" -v
```

Use a filename stem such as `student`, `oulad` or `0015_flueckiger_ts` as
the optional source argument. Use `--recheck` to compare with the upstream
source again. A changed or corrupt file stops verification.
Investigate version, terms and provenance before replacing any pin.
The audit reads the named CSVs in memory, counts blank and question-mark
cells and reports aggregates. It does not execute the bundled R script.

| Git-ignored location | Current purpose |
| --- | --- |
| `data/raw/` | Six studies in eight checksum-pinned files, including two codebooks |
| `data/interim/` | Table inventory, per-field profile and exported EDA figures. |
| `data/processed/` | Seven research CSVs and research.json with feature lists, labels and splits. |
| `data/synthetic/` | Explicitly fictional software fixtures, separate from all empirical data |

## Combination policy

- **No person-level links across sources.** A repeated integer ID, matching
  age, weekday or identical timestamp proves no relationship. No permission
  to link people can be inferred from a public license. Keep each study separate.
- **Within source only when relational keys support it.** For OULAD join
  assessment definitions by assessment ID and verify enrolment by student,
  module and presentation. Aggregate clicks by those keys and cutoff before
  joining to assessment decisions. For Fitbit reconcile duplicate device-days
  and align sleep by wake date with a known zone before any daily join.
  For StudentLife use a participant key and documented observation windows.
- **Protect denominators.** Declare the grain first. Assert key uniqueness,
  expected one-to-one or many-to-one cardinality, row counts, unmatched
  keys and exclusion counts. Keep gaps explicit. Never multiply submissions
  by joining every raw click directly to every deadline.
- **Prevent duplication.** Never append an original release and its mirror.
  Treat the two UCI subjects as separate exercises because of overlapping
  students. Never derive identity links from the bundled attribute match.
  Compare compatible aggregate summaries across studies only after checking
  construct, population, time scale, units and permission. No pooled training
  set is recommended.

## Synthetic development fixtures

The [generator](../scripts/generate_synthetic.py) creates fictional JSON
Lines with a fixed seed, per-person preferences, weekday differences,
changing routines, correlated sleep and energy, missed days, optional
check-ins, variable budgets, pending reviews and delayed outcomes. All
distributions are hand-chosen software scenarios. They have no empirical
authority. The task outcome is sampled independently to test the outcome
states. Synthetic relationships must never become production assumptions.

```powershell
python scripts/generate_synthetic.py --seed 42 --users 4 --days 28
```

The above fixture already exists locally. The generator refuses overwrites.
Choose another seed for another fixture or reproduce the same parameters
in a clean checkout. Each row has `is_synthetic=true`, source
`SYNTHETIC_LIFESYNC_V1` and a fictional ID. The current file has 374
**synthetic** events across four fictional accounts, including 172 focus
windows, 125 commitments and 77 check-ins. Read by event type and timestamp,
not file order. Intervals are summarized as reviewed seconds. The fixture
uses Asia/Kolkata only and does not simulate daylight saving or raw sensors.

Future empirical ingestion must require an approved source ID and schema,
reject synthetic or unknown provenance, and never glob the whole data tree.
Do not use fixtures for model fitting, estimates, evaluation or user defaults.

## First-party data plan

Phase 4 implemented the [collection and training projection](DATABASE.md)
for focus and completion. Its development seed creates two fictional accounts
inside an isolated database. It is independent of the Phase 2 synthetic files
and all public studies. Personal exports must stay out of the source tree and synced folders. No real LifeSync observations have been collected.

The first direct source would be a voluntary pilot using LifeSync itself. Public
time-use surveys cannot directly provide a user's timer confirmations and
commitment decisions. Any external source needs a separate fit and permission
review. Never seed personal predictions with invented records.

| Observation | Known at the decision | Observed later | Main risk |
| --- | --- | --- | --- |
| One started focus window | Local hour, weekday, original budget, optional task priority, earlier confirmed history | Confirmed intervals, stop, review time and discard state | People may confirm only good sessions |
| One committed task on one date | Time to next midnight, priority, optional requested minutes, deadline slack, open workload and earlier resolved commitments | Outcome by the fixed cutoff, corrections, resolution time or withdrawal | Unresolved outcomes and repeated tasks can distort the sample |
| One proposed block, future planning study | Feasible alternatives, constraints, policy version and decision time | Chosen, edited or rejected, followed by a linked session if started | Outcomes for unchosen alternatives are unknowable |
| One scheduled habit date or voluntary check-in | Local date and zone, receipt time and any reported fields | Corrections or removal | Missing dates and self-report bias. Excluded from initial ML. |

Use the [data dictionary](DATA_AND_API.md) for field types and the
[measurement contract](MEASUREMENT.md) for label construction.

### Pilot journey and cold start

1. **Onboarding.** Explain purpose, revocation and deletion. Ask for a
   time zone, optional work preferences, availability, busy periods and a
   next task. Offer manual planning without ML consent. Keep wellness
   fields optional and separate. No passive phone logging.
2. **First day.** Use deadline, priority, block length and preferred slots
   to propose a feasible plan with explanations. If no slot fits, offer
   adjustment. Return unavailable with a reason instead of an invented
   personal forecast or a prediction copied from public data.
3. **During work.** On an opted-in start freeze the original budget and
   inputs. At stop or expiry ask the user to confirm, trim or discard.
   Record zero only on explicit confirmation. Ask separately whether the
   task was completed. Accept optional morning sleep on the wake date and
   voluntary energy and mood reports. Exclude all three from initial ML.
4. **Day close.** Reconcile promised tasks against frozen local midnight.
   Keep unknown, withdrawn and confirmed misses distinct. Record late
   evidence when received. Never backdate its availability. Keep the
   prompt dismissible. Unreported days remain missing.
5. **Weekly review.** Show observed effort, resolved commitments, sample
   sizes and coverage. Check whether incomplete days systematically differ.
   Review burden with volunteers before expanding collection.
6. **Later personalization.** Assess sufficiency separately per user and
   target. Only offer a forecast after a time-ordered comparison with that
   user's prior-history baseline, useful error bounds and adequate coverage.
   Probabilities also need both classes and calibration checks. Stay with
   preferences if evidence is insufficient. Revert when the model becomes
   unreliable or consent changes. No fixed number of days guarantees readiness.

This is a future plan. Use the [private storage and erasure controls](SECURITY_AND_OPERATIONS.md)
before any pilot, including consent epochs and invalidation on corrections.
No real pilot or public-to-personal transfer has occurred.

### Collection and quality checks

1. Let tracking work without training consent. After opt-in, record a
   minimal structured snapshot for each eligible decision, even when the
   system abstains. Compute ML history from eligible observations within
   the current consent period only. Never reconstruct an old feature vector from a task's
   current mutable state. Do not include names, free text, email, demographics,
   raw identity, sleep, mood or energy in the first model.
2. Keep the decision instant, event time, server receipt time, final label
   availability time, feature schema and consent epoch. Join by owner and
   anchor ID. Retain unresolved counts separately. Require a one-to-one
   join and reject duplicates, negative durations, inconsistent time zones,
   impossible intervals and inputs recorded after the decision.
3. Inventory confirmed versus pending, discarded, withdrawn and missing
   records by week, hour, duration and task type where available. Report
   distinct days, repeated tasks and outcome balance. Check routine changes,
   weekends and sparse hours before drawing conclusions.
4. Assess sufficiency per account and target. Require distinct earlier
   training, later validation and untouched test periods, usable coverage
   across intended contexts and both outcomes where needed for classification.
   Use learning curves and uncertainty across days to plan additional
   collection. A fixed number of calendar days alone cannot establish
   adequacy. If evidence is too weak, keep the model unavailable.
5. Process data in the protected environment. Record only permitted aggregate
   audit information here. Use isolated, clearly labeled software fixtures
   for correctness checks. Never publish individual observations or include
   them in repository tests.

## Before using a source

Establish permission to use the data for the intended purpose. Check whether
the records describe the relevant users, the planned prediction target, and
the time at which each input would be known. A source that measures only
time spent may say little about the quality of a work session.

Keep identifying details and raw records out of this document. The repository
ignores local `data/` and `exports/` directories. Git ignore rules do not
encrypt files, limit access, or prevent cloud synchronization. Decide on
appropriate storage before collecting personal data.

## Record for each approved dataset

| Field | What to document |
| --- | --- |
| Identity | Stable ID, version, owner or publisher, source, and acquisition date |
| Permission | License or consent scope, permitted purposes, and restrictions |
| Coverage | Meaning of one row, observed counts, date range, time zone, and population |
| Schema | Column names, types, units, valid values, missing values, and availability times |
| Target | How the outcome is measured and when it becomes observable |
| Quality | Missingness, duplicates, selection bias, exclusions, and known limitations |
| Handling | Access controls, retention, deletion, and any de-identification steps |
| Reproduction | Versioned preparation steps, source fingerprint if appropriate, and split boundaries |

Link experiments to the specific dataset version in
[ML_EXPERIMENTS.md](ML_EXPERIMENTS.md). Keep software test fixtures separate
from observations used to support model claims.
