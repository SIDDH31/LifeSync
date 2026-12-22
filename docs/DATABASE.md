# LifeSync database and personal data collection

**Phase 4 · 14 December 2026** · Tested locally on PostgreSQL 17.12.
The database can collect observations and return labeled rows. The test
accounts are fictional. No hosted service or real pilot has been set up.

Phase 14 adds migration 010. The [release guide](DEPLOYMENT.md)
documents a separate one-off migration identity, restricted runtime
login, verified database TLS and a disposable dump and restore exercise.

For [daily use](LOCAL_TESTING.md), the provisioner creates the identity
database beside the app database on a persistent volume. Use the launcher
for migrations, read-only-by-default inspection and paired backups.

## Run from the repository root

Use Python 3.11+ in a virtual environment and a PostgreSQL 17 installation.
[Psycopg](../db/requirements.txt) provides parameterized queries, transactions
and streaming COPY. It is the only direct dependency for this layer.

On the original Windows development machine the isolated test tools are
already under local app data, outside the synced project. From the repository
root, run the following in PowerShell.

```powershell
$pgHome = Join-Path $env:LOCALAPPDATA 'LifeSync\pg17-dev'
$env:PG_BIN = Join-Path $pgHome 'node_modules\@embedded-postgres\windows-x64\native\bin'
& (Join-Path $pgHome 'python\Scripts\python.exe') db/check.py
```

On another machine with PostgreSQL installed, activate a virtual environment
and adjust the binary directory as needed.

```powershell
python -m pip install -r db/requirements.txt
$env:PG_BIN = 'C:\Program Files\PostgreSQL\17\bin'
python db/check.py
```

Point `PG_BIN` at the directory containing `initdb`, `pg_ctl` and `postgres`.
The [test runner](../db/check.py) starts a fresh local cluster on loopback
with a random password and port, runs the [integration suite](../db/test_database.py)
and shuts it down. It ignores configured application URLs. Run under an ordinary
OS account with a private temporary directory. No existing database is needed.

For a persistent **development** database, use an empty dedicated cluster
or review the cluster roles first. Provide `LIFESYNC_DATABASE_URL` through
a private environment or secret store. Keep credentials and personal data
out of source files, shell history, logs and synced folders.

```powershell
python db/database.py migrate
python db/database.py seed
```

- Use a migration login with permission to create schemas in the database,
  role administration and the ability to assume `ls_owner`. The migration
  command expects an existing database. The seed requires a database
  ending in `_dev` or `_test` and the migration login.
- The [runner](../db/database.py) holds a transaction advisory lock, applies
  numbered SQL files in lexical order and stores a SHA-256 digest per file
  in `lifesync_admin.migrations`. Replays skip applied scripts. Changed,
  missing or reordered history fails. Add a new migration for a change.
  A failed batch rolls back. Back up before a deployed change and test a
  forward fix or restore in isolation.
- [001](../db/migrations/001_core.sql) installs roles, keys, constraints,
  indexes and policies. [002](../db/migrations/002_collection.sql) collects
  evidence. [003](../db/migrations/003_privacy.sql) defines daily totals,
  training, privacy functions and runtime grants.
  [004](../db/migrations/004_integrity.sql) adds retry, forecast and archive
  safeguards. Invalid legacy deadlines, feature slack or suggestion links
  stop the migration for review. The migration never silently drops old records.
- [005](../db/migrations/005_api.sql) adds the optional profile display name
  and private `lifesync_web` schema. Browser sessions use a digest policy
  before a user is known. Their nullable owner and owner-scoped retry rows
  reference users with cascading deletion. Throttle buckets contain keyed
  hashes and counts. Operational tables are separate from the 18 personal
  tables below and excluded from exports. New browser bootstrap sweeps
  expired rows. Schedule `lifesync_web.sweep()` before a pilot for idle periods.
  The forecast function exposes eligible values and revisions without granting
  model parameter access. See the [API guide](API.md) for the restricted login.
- [006](../db/migrations/006_inference.sql) adds an abstention code to
  `predictions` and explanation factors, validation support, error, rating
  and rating time to `estimates`. Existing owner policies, account export
  and deletion cascades include these fields. Only `lifesync_web.personal_input`
  exposes a bounded active parameter record to the API inside the originating
  transaction. It cannot list versions or read labels. Separate owner-scoped
  functions return outcomes, record feedback and summarize observed errors.
- [007](../db/migrations/007_scheduling.sql) adds task difficulty, mandatory
  hours, daily work limits and minimum spacing. `recommendations.proposed_start`
  marks a scheduling decision. Its original duration equals `ends_at − starts_at`.
  The existing `feedback` row records accepted, edited or dismissed. The
  invoker-rights `scheduled` view exposes accepted and edited choices. Release
  changes the response to dismissed. The original and chosen times remain
  until deletion or pruning. This is current feedback, not an event history.
  The API validates availability, caps, task state and deadlines under a
  per-owner lock. A feedback trigger independently checks future starts,
  duplicate live tasks, overlap and gaps. Existing owner policies, export,
  retention and task-deletion cascades apply. Schedule rows have no model
  foreign key, so revoking ML consent cannot erase a reservation.
  `lifesync_web.plan_history()` exposes only qualifying hour and weekday
  groups, and `commitment_risks()` returns open cutoffs with any eligible
  earlier estimates. Neither function trains a model or accepts an owner ID.
- [008](../db/migrations/008_learning.sql) supersedes `plan_history()` with
  `learning_scope` and `lifesync_web.learning_rows()`. The applicable
  consent policy is `adaptive-v2`. The original response, learning epoch,
  decision zone, adaptive flag and optional timing rating live on the
  owner-scoped feedback row. Older releases have no inferred original
  choice. Existing export, retention and account cascades apply.
  `ls_trainer` can check the last staged cutoff and insert a pending
  candidate through restricted functions. It cannot activate a revision.
- [009](../db/migrations/009_consent_boundaries.sql) separates two permission
  intervals without rewriting consent history. The private `forecast_since()`
  returns the first grant after the last withdrawal, or null if absent.
  Both pending candidates and activated versions must fall inside that
  interval and match the account generation. `commitment_risks()` preserves
  open cutoffs with a left join. A score also requires a decision and issue
  time in the current adaptive interval. Review summaries count retained
  choices from that interval. The training query still enforces generation.
- [010](../db/migrations/010_goals.sql) adds owner-scoped goals and ordered
  goal steps, linked by composite keys to goals and tasks. Both tables have
  forced row-level security and appear in account exports. Deleting a goal
  removes its links. Deleting a task clears only the reference, so a missing
  step cannot appear complete. A goal is planning content retained until
  removed or the account is deleted. Resetting learning leaves it in place.
- [Seed](../db/seed.sql) creates two synthetic accounts with opposite
  commitment outcomes and a reviewed timer each. Replaying skips the
  existing fictional identities. Dates are relative to the UTC run date.

## Entity relationships

Each personal record carries `user_id`. Arrows show the main foreign keys.
The owner is also checked on child links, even when omitted from the diagram.
A prediction has exactly one anchor. Daily productivity is computed from
evidence, so it needs no table to synchronize.

```mermaid
erDiagram
    users ||--|| preferences : configures
    users ||--o{ consent_events : decides
    users ||--o{ tasks : creates
    tasks ||--o{ commitments : promises
    tasks ||--o{ task_events : changes
    commitments o|--o{ task_events : reconciles
    users ||--o{ habits : defines
    habits ||--o{ habit_logs : records
    users ||--o{ sleep_records : reports
    users ||--o{ check_ins : rates
    users ||--o{ daily_logs : summarizes
    users ||--o{ time_windows : reserves
    users ||--o{ focus_sessions : starts
    tasks o|--o{ focus_sessions : contextualizes
    users ||--o{ predictions : owns
    consent_events ||--o{ predictions : permits
    commitments o|--o| predictions : anchors
    focus_sessions o|--o| predictions : anchors
    users ||--o{ model_versions : owns
    predictions ||--o| estimates : receives
    model_versions ||--o{ estimates : produces
    users ||--o{ recommendations : receives
    tasks ||--o{ recommendations : schedules
    predictions o|--o{ recommendations : informs
    estimates o|--o{ recommendations : supports
    recommendations ||--o| feedback : receives
```

| Record group | Keys and rules |
| --- | --- |
| Account | `users.user_id` is the verified external UUID by contract. `provision(zone)` inserts the user and one preferences row atomically. No local email or password. Named zone required. Preferred hours are optional. |
| History | Parent objects use `(user_id,id)`. Consent and task events use owner and generated sequence. Effective time then sequence orders task events. A commitment is unique per owner, task and local day. |
| Daily context | One sleep duration per wake date, one rating pair and one activity total per local day. One status per habit and day. Dates retain their original zone. Mutable rows expose `version` and `updated_at`. |
| Timers | One unfinished timer per owner, including pauses. Fixed budget 1–1440 minutes. A confirmed interval must lie within recorded running time. Task deletion detaches independent sessions. |
| Planning | Busy and available windows and recommendations require increasing instants. Reasons are enumerated. Feedback is accepted, edited or dismissed once per recommendation and can be revised. |
| ML | Unique snapshot per session or commitment. One estimate per snapshot. Composite references enforce equal owner, target and epoch. One active model per owner and target. No runtime role may publish a trained model yet. |

Owner-first indexes support due dates, latest events, day lookups, start
times, prediction history and child cleanup. Partial unique indexes arbitrate
competing starts and active model selection. Profile against representative
volumes before adding caches.

## Trusted service boundary

Use separate restricted database logins, each inheriting **one** runtime role.
The four predefined roles cannot log in directly. Keep `lifesync` private.
Never give a client SQL access, owner membership, superuser or `BYPASSRLS`.

| Role | Allowed work |
| --- | --- |
| `ls_owner` | Own objects and run restricted functions with fixed search paths under forced row policies |
| `ls_api` | Read own tracking data, write permitted columns and invoke validated collection commands |
| `ls_trainer` | Read a structured projection for a bound subject through `training_rows` |
| `ls_privacy` | Export, prune and erase one bound subject |

The API verifies the Supabase identity and passes only its
verified UUID. A standalone cluster has no `auth.users` table or provider
foreign key. `owner_transaction` binds this identity locally and sets UTC.
A missing subject matches no owner. The setting resets after commit or
rollback. A service that can set the subject can impersonate another account.
[Row policies](https://www.postgresql.org/docs/17/ddl-rowsecurity.html)
protect against omitted query filters. They depend on a trusted service.
Verify managed grants, session handling and network boundaries before a pilot.

```python
from db.database import owner_transaction

# conn is an idle API connection. Registration calls provision once.
with owner_transaction(conn, verified_uuid):
    conn.execute("SELECT lifesync.provision(%s)", ("Asia/Kolkata",))

with owner_transaction(conn, verified_uuid):
    task = conn.execute(
        "INSERT INTO lifesync.tasks(title) VALUES (%s) RETURNING id", (title,)
    ).fetchone()[0]
    commitment = conn.execute("SELECT lifesync.promise(%s)", (task,)).fetchone()[0]
```

## Minimal interactions

Use schema-qualified calls inside the owner transaction. The following is
the collection contract for a future UI.

1. Ask for a zone once. Offer optional hours and history retention.
   Let tracking work immediately. Only `consent(true, policy_version)`
   enables ML capture. Keep the permission separate from ordinary tracking.
2. Create a task with a short title. Default priority is 2 on a 1–3 scale.
   One explicit `promise(task)` freezes the local day and next midnight.
   `task_event(task, action)` accepts complete, reopen, defer or cancel.
   Infer outcomes when possible. For an unresolved closed day, ask once
   and allow dismissal. `task_event(task, answer, commitment)` records
   yes, no or withdrawn at receipt. Later explicit corrections take priority.
3. `start_focus(minutes, task)` records the clock and budget automatically.
   Pause, resume or stop with `timer_action`. At expiry a later start or
   timer command closes the prior window at its original cutoff.
   `review_focus(session)` confirms the timer as recorded. A supplied
   multirange can trim it, `'{}'` confirms zero, and a discard leaves no label.
   PostgreSQL [multiranges](https://www.postgresql.org/docs/17/rangetypes.html)
   represent the union of runs without counting overlaps twice.
4. `check_in(day, sleep_minutes, mood, energy, activity_minutes)` saves
   any subset in one transaction. Omitted values preserve earlier answers.
   Durations are 0–1440, ratings 1–5. `log_habit(habit, day, status)`
   upserts done, missed or skipped. No entry means unknown.
   Avoid collecting location, screenshots, biometrics or activity narratives.
5. `productivity(day)` intersects confirmed runs with the preferred local
   day and returns union minutes, reviewed, pending and discarded counts,
   plus completed, missed, unresolved and withdrawn commitments. Count
   reviews by session end. Preserve NULL when no confirmed window touches
   the day. Commitments keep their original zone. Use closed days for
   [follow-through and coverage](MEASUREMENT.md). Keep the measures separate.

## Live progress and corrections

For open days, group `commitment_progress` by state and local date to show
open, completed, deferred and withdrawn counts. Only the closed-day evidence
from `commitment_results` determines the label. Identical reconciliation
answers and equivalent timer reviews leave timestamps and ML history intact.
Changing a confirmed answer still invalidates derived history.
An archive date cannot precede an existing habit log. Deadlines must be
finite when provided.

## Automated dataset pipeline

```mermaid
flowchart LR
    A[Start or promise] --> B{Opted in?}
    B -->|Yes| C[Freeze decision features]
    B -->|No| D[Tracking only]
    A --> E[Review or reconcile outcome]
    C --> F[Join by owner and anchor]
    E --> F
    F --> G{Current permission and label known by cutoff?}
    G -->|Yes| H[Stream one owner and target]
    G -->|No| I[Exclude row]
```

Capture happens inside the original transaction, including when there is
no estimate. `predictions` holds the immutable input. The internal `decision_tx`
requires an estimate in that same transaction, before any timer action or
later task event. Only an issued estimate may support a forecast suggestion.
Withdrawal cascades through that link. Rule-based suggestions have no link.
The `estimates` table holds an eligible model output, bounded by the focus
budget or by 0–1. `lifesync.activate_personal(uuid)` runs under the offline
owner role with a bound subject and an owner lock. It switches one reviewed
target at a time. Reactivation uses the same consent, epoch, cutoff and
expiry checks. No API or training login receives activation privileges.
Deactivation hides the prior individual estimate. Aggregate errors can
include earlier unexpired revisions, identified separately. Expiry pruning
deletes the associated estimate and its rating.
`labeled` joins outcomes without overwriting inputs. `training_rows`
projects eligible records automatically at read time. No scheduled copy
or shared training files are required.

Use a trainer login in `LIFESYNC_DATABASE_URL`. This example prints only
a fictional account's eligible focus records from the development seed.

```powershell
$cutoff = [DateTimeOffset]::UtcNow.ToString("o")
python db/database.py training --target focus --subject 00000000-0000-4000-8000-000000000001 --as-of $cutoff --synthetic
```

For an authorized job, call `training_copy(conn, verified_uuid, target,
cutoff, binary_sink)` with an aware datetime and private in-memory consumer.
Default mode excludes synthetic rows. Synthetic mode excludes real rows.
Do not send personal output to logs, synced files or public research tables.

| Output | Use |
| --- | --- |
| `user_id`, `decision_id`, `synthetic`, `data_epoch`, `target`, `feature_version` | Grouping, provenance and validation only. Never fit on identifiers. |
| `decided_at`, `horizon_at`, `label_at` | Order decisions and check when outcomes became available. The horizon is fixed at the decision. |
| `weekday`, `local_hour`, `budget_minutes`, `priority`, `task_age_minutes`, `deadline_minutes`, `open_count`, `horizon_minutes` | Candidate features. Monday is 1. Negative deadline slack means overdue. Workload counts other open commitments. Missing optional context stays null. |
| `prior_count`, `prior_value` | Count of earlier available outcomes and median confirmed share of budget for focus or mean binary completion for commitments. No history gives zero count and null value. |
| `label` | Reviewed minutes for `focus` or 1/0 for resolved `completion`. Use separate datasets. |

For each training boundary, require both an earlier decision and a label
available by that boundary. History uses strictly earlier available labels.
A focus review may arrive before its original horizon if the user stops early.
A commitment label waits until the later of midnight and receipt. Missing,
discarded and withdrawn outcomes never become negatives. Fit transformations
only after the split. Separate users when validating across accounts.
The result reflects current permission and corrections. It cannot reconstruct
deleted data or a withdrawn historical dataset.

## Retention, export and deletion

**Reset scope.** The authenticated history-reset command locks the owner,
requires the latest profile token and typed confirmation, refuses an active
timer and withdraws both permissions. It deletes learned models, prediction
snapshots and estimates, focus rows, check-ins, sleep, activity and habit logs,
closed commitments, expired windows, old proposals and dismissed offers.
It clears timing ratings and learning metadata on remaining bookings.
Task events are reduced to current state and records needed for open
commitments. Definitions, task status, account settings, consent audit,
ongoing commitments, active and future reservations and unexpired calendar
windows survive. There is no account deletion or external backup purge
in this operation. Re-enabling starts a new learning period.

- Optional `preferences.retention_days` keeps that many local calendar days
  including today. NULL leaves history under manual control. Run
  `python db/database.py prune --subject UUID` as the privacy worker for
  each account on a daily schedule and after shortening the window.
  Scheduling is a deployment task. Pruning clears expired models regardless
  of the setting. It removes old logs, ended sessions, commitments, events,
  past windows and recommendations, archived habits and eligible closed
  tasks. Active definitions and consent history remain until deletion.
- `remove_record(kind, id)` handles tasks, commitments, focus and habits.
  Daily records support owner-scoped deletion. ML withdrawal via
  `consent(false, policy_version)`, a correction to an established label,
  or deletion of relevant history advances the data epoch and clears the
  account's snapshots, models and dependent estimates. This conservative
  reset can remove newer samples too. Re-enabling starts fresh.
- After fresh authentication, call `lifesync.export_account()` through the
  privacy role. It returns JSON history, resolved commitments, inputs,
  estimates, suggestions and feedback. Internal model parameters are excluded.
  Use a consistent transaction snapshot and private delivery.
- `lifesync.erase_account()` deletes the subject and cascades through the
  application tables. Repeating is safe. The future service must first
  freeze access, revoke sessions, then coordinate provider removal, backup
  expiry and restore reconciliation. See [operations](SECURITY_AND_OPERATIONS.md).
  SQL cannot recall previously delivered exports.
