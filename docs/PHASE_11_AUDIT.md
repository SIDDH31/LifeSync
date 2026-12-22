# Phase 11 completion audit · 15 December 2026

## Corrective pass · 15 December 2026

**All four findings resolved locally.** The final run passed 116 tests
across research (29), PostgreSQL (27), backend (46), frontend (12) and
HTTPS integration (2). Lint, type checks, dependency checks and the
production build passed. Two LS-11 runs agreed. Local verification used
disposable accounts and databases. Real-user benefit, thresholds and
hosted operations remain unverified. Stop at Phase 11.

The owner requested resolution of all findings. The original audit below
records the **pre-fix** behavior, metrics and file inventory. Current
verification is tracked in [progress](../PROGRESS.md).

| Finding | Correction and regression coverage |
| --- | --- |
| P11-1 | [Migration 009](../db/migrations/009_consent_boundaries.sql) retains the cutoff but gates both timestamps. [API tests](../apps/api/tests/test_api.py) compare explanations and objective scores before consent, under competition, in neutral mode and after a new opt-in. |
| P11-2 | Activation and staging share the continuous grant check. The API suite exercises staging, repeated toggles, rollback, rules and withdrawal. A [database upgrade test](../db/test_database.py) preserves an existing 008 account and checks that renewed consent cannot authorize pre-withdrawal training. |
| P11-3 | [Review summaries](../apps/api/repository.py) use retained decisions within the current grant. Regression checks cover deletion, multiple response types, opt-out, re-enabling and reset. Learning rows retain their generation filter. |
| P11-4 | [Replay](../apps/api/learning.py) uses stable sums and numerical tolerance. [Tests](../apps/api/tests/test_learning.py) exercise identical, near-equal and distinct values. |

Further changes address the original technical debt. The [scheduler](../apps/api/scheduling.py)
checks for actual bonuses on feasible slots. The signed proof protects the
result even when placements compete. The [weekly job](../scripts/learning_job.py)
reports coverage and uses [one partition pass](../scripts/personal_fit.py)
with [boundary tests](../apps/api/tests/test_personal.py). Only sparse
history raises a routine eligibility exception. The client uses row
revisions and stable task and habit IDs. [Frontend tests](../apps/web/tests/model.spec.ts)
check that an identical refresh preserves the revision and an edit changes it.
The [private test requirements](../requirements-personal.txt) select Starlette's
supported test client. No hosted service or active user data was changed.

## Original audit · Before corrections

**Two blockers prevented sign-off.** The local suites passed, but a
separate workflow reproduced violations of the prospective planning and
model recovery requirements in [D018](DECISIONS.md). Keep the release
gate closed. No next phase, deployment, commit or push was performed.

## Scope and findings

The review covered all 48 changed and untracked source, test and documentation
files present at the start, plus the earlier database and prediction contracts
they depend on. The review baseline was the end of Phase 9.
Phase 10 scheduling and Phase 11 learning share the same working tree.
The inventory below separates files by Git status. Shared files cannot be
attributed exclusively to Phase 11 from this diff.

### P11-1 · Blocking · Earlier forecasts enter adaptive planning

**Reproduction.** Use the disposable [API fixtures](../apps/api/tests/test_api.py)
with forecast permission, two approved synthetic completion revisions, UTC,
preferred hours, availability and an open 25-minute task commitment. Read
its forecast with adaptation off. Preview the day, enable adaptive planning
through `PUT /me/consent/ml` while keeping `granted=true`, then preview again.

**Observed.** The forecast source was `ml`. The database confirmed
`estimates.issued_at < learning_scope.since`. The second preview added
“Earlier ML completion estimate informed task priority”. The single task
kept the same slot. This proves use of the scoring input. It does not
establish a changed schedule, a hard constraint violation or cross-user access.

**Cause and acceptance check.** [Migration 007](../db/migrations/007_scheduling.sql)
lines 53–69 checks general permission, generation, model status and expiration.
The [planner](../apps/api/plans.py) and [repository](../apps/api/repository.py)
lines 302–316 check current adaptation but apply no adaptive start bound to
that estimate. [Scoring](../apps/api/scheduling.py) adds up to 40 priority
points. Preserve the actual cutoff independently. Require both decision
and issue time within the current adaptive interval for this bonus.
Exercise first opt-in, off/on, neutral preview, a valid later estimate and
two tasks competing for one slot. Assert the score and the explanation.

### P11-2 · Blocking · An adaptive change prevents forecast rollback

**Reproduction and result.** In the same account, restore approved
revision `first` from active `second` after the adaptive change.
PostgreSQL returned `P0001 Invalid training generation, consent or time`.
The transaction left `second` active. Ordinary rollback in the existing
suite passes. This case matters if an operator needs to stop a bad release.

[Consent changes](../apps/api/services.py) append a grant even when only
adaptation changes. [Migration 002](../db/migrations/002_collection.sql)
keeps the forecast generation on continued permission. The activation
trigger in [migration 003](../db/migrations/003_privacy.sql) lines 58–72
requires training through the latest consent timestamp. The older revision
therefore fails reactivation through the [private job](../scripts/learning_job.py).
[Candidate staging](../db/migrations/008_learning.sql) has a similar time
guard. Its behavior on this transition is a code-review risk, not a
separately reproduced failure.

**Acceptance check.** Distinguish the uninterrupted forecast grant from the
current adaptive interval. Test both toggle directions, eligible staging,
restoration, fallback to rules and atomic failure. Continue rejecting stale,
expired, tampered, wrong-owner or withdrawn versions. Confirm that reset
and withdrawal still invalidate learned state.

### P11-3 · Medium · A retained dismissal disappears from the summary

Dismiss the preview with an empty selection. The learning endpoint returned
one dismissal. Create and delete an unrelated task. The endpoint now returned
zero while the database still held one initial dismissal. Removing the task
advances the model data generation. The [review query](../apps/api/repository.py)
lines 286–294 also requires that generation for every displayed total.

Keep learning eligibility separate from the visible review history, or
explicitly define and label a narrower summary. Verify accepted, edited,
dismissed, released and rated counts after unrelated deletion. Preserve
reset and permission boundaries. No loss of the stored dismissal was observed.

### P11-4 · Low · Equal observations produce spurious comparisons

Pass 112 days of identical `0.7` focus shares at hours 8 and 10 to
[evaluate](../apps/api/learning.py), with labels known on the same day.
Each hour showed 29 comparisons instead of zero. Neither bonus was enabled.
The baseline uses `fmean` while the smoothed estimate uses ordinary `sum`
and a strict comparison. Use consistent stable summation and a deliberate
numerical tie tolerance. Test constant, near-equal and clearly different
values without relaxing the evidence gate.

## Requirements and evidence before corrections

| Phase 11 requirement | Audit result |
| --- | --- |
| Cold start and preferences | Rules, declared hours and hard workload limits work without history. Public targets are incompatible with these personal forecasts. No population model is served. |
| Personal features, ranking and feedback | Closed-day history, shrunk hour and weekday estimates, first response, release and timing ratings implemented. P11-1, P11-3 and P11-4 limit sign-off. |
| Outcomes and monitoring | Frozen prediction snapshots, later resolved outcomes, reliability summaries and input drift checks are present. Input monitoring can miss changes in the relationship between features and outcomes. |
| Periodic retraining and versioning | Weekly command with chronological windows, history and midpoint comparisons, inactive versions, review and rules fallback. P11-2 blocks recovery sign-off. No hosted job or real revision was activated. |
| Calibration, clustering and incremental learning | Logistic recalibration is diagnostic. Incremental means were evaluated offline. Existing cluster instability and limited personal labels do not support serving clusters or continuously updating complex user models. |
| Feedback loops and workload | Adjusted suggestions are excluded from timing feedback and related outcomes are filtered. Bonuses cannot expand hard limits. Selection bias remains. There is no measured health or productivity benefit. |
| Controls and insights | Disable, reset and neutral preview exist. Focus share by hour, repeated deferrals, task-linked focus and habit comparisons show associations with counts. Confirmed focus share measures time, not quality. |
| Minimum evidence and improvement | Rules need zero personal outcomes. Descriptive minimums and statistical screens are documented in [learning notes](LEARNING_NOTES.md). Real-user benefit and usable minimum histories remain unvalidated. |

## Verification before corrections

| Local check | Result |
| --- | --- |
| `python scripts/check_all.py --db-python <database-python>` | 8 source checks matched, 29 research tests and 26 PostgreSQL 17 tests passed |
| `python -m unittest discover -s apps/api/tests -v` | 42 passed, including authentication, ownership, scheduling, consent, reset, outcomes and recovery |
| `npm test` in `apps/web` | 11 Playwright tests passed |
| `python -m apps.web.tests.integration` | 2 HTTPS browser workflows passed with FastAPI, isolated PostgreSQL and simulated email |
| API and three learning scripts | Ruff lint and format checks passed on 24 files. API environment passed `pip check` |
| `npm run lint`, `npm run typecheck` and `npm run build` | ESLint, TypeScript, production build and static export passed, 27/27 pages generated |
| `python scripts/personalization_study.py` twice | Matching outputs on existing approved data |
| Documentation, inventory and Git whitespace checks | 23 Markdown files, 408 local links, zero missing targets, matching phase lists, 48 pre-audit files accounted for, no whitespace errors |

**110 automated tests passed.** The separate diagnostic observations above
are outside that count. Their reproduction steps still need permanent
regression tests. Existing workflows passed within this coverage. Live
authentication, hosted scheduling, load, production recovery and pilot
outcomes were outside the local checks. The API test client emitted a
Starlette deprecation warning about its HTTPX integration.

[LS-11](ML_EXPERIMENTS.md) evaluated 522 later diary reports from 69
frequent reporters. Participant-weighted mean absolute error was **0.86740**
for the pooled prediction, **0.70943** for frozen personal history and
**0.70606** for an expanding mean. This is a 0–4 learning-goal rating.
The four-report minimum selected on validation failed the later uncertainty
check. Neither task completion nor the effect of recommended schedules was
measured by that study.

## Technical debt and risks at the original review

- The planner flags an entire batch as adjusted when any signal is present.
  This is conservative but can discard feedback for unchanged placements.
  Measure excluded coverage before weakening feedback-loop protection.
- The weekly job matches exception text to detect sparse data and repeats
  split work. Prefer typed eligibility results. Check the eligible fraction
  alongside the minimum count. Overlapping weekly windows are poor evidence
  of independent replication.
- The client serializes whole collections to invalidate previews. Profile
  long histories before scaling. Repeated task titles and habit names can
  also collide as React keys in the learning panel. Prefer stable IDs.
- The earliest possible 11 winning days and nine directional drift pairs
  follow from screening math under assumptions. They are not empirically
  validated product minimums. Require fresh consented data and approved
  error, coverage and benefit criteria before enabling production learning.

## File inventory

### Created before the audit (12)

- `apps/api/` — [learning.py](../apps/api/learning.py), [plans.py](../apps/api/plans.py), [scheduling.py](../apps/api/scheduling.py)
- `apps/api/tests/` — [test_learning.py](../apps/api/tests/test_learning.py), [test_scheduling.py](../apps/api/tests/test_scheduling.py)
- `apps/web/src/components/` — [learning.tsx](../apps/web/src/components/learning.tsx), [planner.tsx](../apps/web/src/components/planner.tsx)
- `db/migrations/` — [007_scheduling.sql](../db/migrations/007_scheduling.sql), [008_learning.sql](../db/migrations/008_learning.sql)
- `scripts/` — [learning_job.py](../scripts/learning_job.py), [personalization_study.py](../scripts/personalization_study.py), [test_personalization_study.py](../scripts/test_personalization_study.py)

### Modified since the Phase 9 checkpoint (36)

- Root — [CHANGELOG.md](../CHANGELOG.md), [PROGRESS.md](../PROGRESS.md), [README.md](../README.md), [ROADMAP.md](../ROADMAP.md)
- `apps/api/` — [domain.py](../apps/api/domain.py), [main.py](../apps/api/main.py), [repository.py](../apps/api/repository.py), [requirements.txt](../apps/api/requirements.txt), [routes.py](../apps/api/routes.py), [schemas.py](../apps/api/schemas.py), [services.py](../apps/api/services.py)
- `apps/api/tests/` — [test_api.py](../apps/api/tests/test_api.py), [test_domain.py](../apps/api/tests/test_domain.py)
- `apps/web/src/app/` — [workspace.css](../apps/web/src/app/workspace.css)
- `apps/web/src/components/` — [editor.tsx](../apps/web/src/components/editor.tsx), [profile.tsx](../apps/web/src/components/profile.tsx), [tasks.tsx](../apps/web/src/components/tasks.tsx), [view.tsx](../apps/web/src/components/view.tsx)
- `apps/web/src/lib/` — [api.ts](../apps/web/src/lib/api.ts), [context.tsx](../apps/web/src/lib/context.tsx), [demo.ts](../apps/web/src/lib/demo.ts), [model.ts](../apps/web/src/lib/model.ts)
- `apps/web/tests/` — [web.spec.ts](../apps/web/tests/web.spec.ts)
- `docs/` — [API.md](../docs/API.md), [ARCHITECTURE.md](../docs/ARCHITECTURE.md), [DATABASE.md](../docs/DATABASE.md), [DATASETS.md](../docs/DATASETS.md), [DATA_AND_API.md](../docs/DATA_AND_API.md), [DECISIONS.md](../docs/DECISIONS.md), [FRONTEND.md](../docs/FRONTEND.md), [KNOWN_ISSUES.md](../docs/KNOWN_ISSUES.md), [LEARNING_NOTES.md](../docs/LEARNING_NOTES.md), [ML_EXPERIMENTS.md](../docs/ML_EXPERIMENTS.md), [MODEL_CARDS.md](../docs/MODEL_CARDS.md), [PRODUCT.md](../docs/PRODUCT.md), [SECURITY_AND_OPERATIONS.md](../docs/SECURITY_AND_OPERATIONS.md)

### Changes made by this audit

Created `docs/PHASE_11_AUDIT.md`. Updated `PROGRESS.md`, `CHANGELOG.md`,
`README.md` and the following files in `docs/` — `DECISIONS.md`,
`LEARNING_NOTES.md`, `KNOWN_ISSUES.md`, `API.md`, `FRONTEND.md`,
`ARCHITECTURE.md`, `SECURITY_AND_OPERATIONS.md` and `ML_EXPERIMENTS.md`.
These 11 tracked documents already had changes. No application, migration,
dependency or test file was edited during the audit.

Suggested commit for the isolated audit documentation changes only —
`docs: reopen Phase 11 after personalization and rollback audit`.
