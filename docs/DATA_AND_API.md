# Database and API design

**Phase 1 proposal.** The [Phase 4 physical schema](DATABASE.md) takes precedence
for implemented database objects. It splits profiles into users and preferences,
stores intervals as multiranges, derives outcomes and daily measures, and separates
prediction inputs from estimates. The [Phase 7 API reference](API.md)
supersedes the proposed routes below for implemented operations. HTTP
export and erasure remain proposed. The current API uses UUID pagination.
Phase 10 adds signed plan previews and explicit acceptance, editing,
rejection and release through `/plans`. The API supports monthly
reports and both forecast lookups independently of release scope.
Phase 9 adds original-transaction inference, optional forecast ratings and
`GET /insights/patterns`. Phase 11 adds prospective adaptive consent,
history reset, timing ratings and `GET /insights/learning`. Phase 12
adds paginated `GET /habit-activity/{day}`. See the
[current API](API.md) for route contracts.

## Relational model

```mermaid
erDiagram
    AUTH_USER ||--o| PROFILE : owns
    PROFILE ||--o{ TASK : creates
    TASK ||--o{ TASK_EVENT : records
    TASK ||--o{ COMMITMENT : promises
    PROFILE ||--o{ HABIT : defines
    HABIT ||--o{ HABIT_LOG : tracks
    PROFILE ||--o{ CHECK_IN : records
    PROFILE ||--o{ FOCUS_SESSION : starts
    TASK o|--o{ FOCUS_SESSION : contextualizes
    FOCUS_SESSION ||--o{ FOCUS_INTERVAL : contains
    PROFILE ||--o{ TIME_WINDOW : specifies
    PROFILE ||--o{ PLAN : reviews
    PLAN ||--o{ PLAN_BLOCK : places
    TASK ||--o{ PLAN_BLOCK : schedules
    PROFILE ||--o{ CONSENT_EVENT : controls
    PROFILE ||--o{ MODEL_VERSION : trains
    MODEL_VERSION o|--o{ PREDICTION : supplies
    FOCUS_SESSION o|--o{ PREDICTION : anchors
    COMMITMENT o|--o{ PREDICTION : anchors
```

The diagram shows business relationships. All personal tables also carry
`user_id`, including children. Use UUIDs for IDs, `timestamptz` for instants,
`date` for local days, integer seconds for stored durations, and a zone name
such as `Asia/Kolkata` for civil time. Write server receipt times separately
from effective times. Mutable records have creation and update timestamps
and an increasing integer `version`. Enforce primary keys, owner-scoped
foreign keys and checks in PostgreSQL as well as input validation in the API.

## Data dictionary

| Logical table | Important fields | Integrity and use |
| --- | --- | --- |
| `profiles` | `user_id` referencing Supabase Auth identity, `zone`, `preferred_start/end`, `state`, `planning_revision`, `data_epoch` | One per verified identity. Preferences optional. `state` gates access during deletion. |
| `consent_events` | `purpose`, `granted`, `policy_version`, `recorded_at` | Append a decision per change. Latest explicit choice for personal ML wins, default off. |
| `tasks` | `title`, `priority` (low, normal, high), optional `block_minutes` and `due_at`, `state` | Positive integer minutes when supplied. A block describes the next work period. Task can exist without an estimate. |
| `task_events` | `task_id`, `kind`, `effective_at`, `recorded_at`, `sequence`, optional commitment ID and superseded event | Ordered creation, completion, reopening, deferral, cancellation and correction evidence. Break ties by sequence. Rebuild current state on correction. |
| `commitments` | `task_id`, `local_date`, `zone`, `committed_at`, `cutoff_at`, `outcome`, `resolved_at` | Unique owner, task and date. Pending until resolved as yes, no or withdrawn. Unknown is pending after cutoff. Record reconciliation and corrections as dated events tied to the commitment. |
| `habits` / `habit_logs` | Daily habit name, active dates / `habit_id`, `local_date`, `zone`, `status` | One log per habit and date. Done, missed or skipped. No log means unreported. Archive ends scheduling. |
| `check_ins` | `local_date`, `zone`, optional `sleep_minutes`, `mood`, `energy` | One per date. Sleep 0–1440 on wake date. Each rating is 1–5 with explicit lowest to highest labels. Require at least one value. |
| `focus_sessions` | Optional `task_id`, `start_at`, `zone`, `budget_minutes`, `cutoff_at`, optional `stop_at`, `state`, `confirmed_at` | Running, paused, awaiting review, confirmed or discarded. Budget fixed at start. A confirmed session can have zero intervals. |
| `focus_intervals` | `session_id`, `kind` (timer or confirmed), `start_at`, `end_at` | End nullable only for an active timer interval. Validate containment, ordering and non-overlap within each kind. |
| `time_windows` | `kind` (available or busy), `start_at`, `end_at`, `zone` | Positive intervals, clipped to the planning day. Available windows may overlap before union. |
| `plans` / `plan_blocks` | Date, zone, input revision, state, reasons / `plan_id`, `task_id`, start, end, pinned flag and original proposed times | One current accepted plan per owner and date. Unique task per plan. A revised plan preserves actual history. Reject overlapping accepted blocks. |
| `model_versions` | Target, schema version, data epoch, cutoff, training revision, metrics, parameters, lifecycle state and expiry | At most one active version per user and target. Restricted structured parameters for simple models. |
| `predictions` | One of `session_id` or `commitment_id`, decision time, target, schema, consent reference, data epoch, allowed inputs, optional model version and estimate, reason | Opt-in only. Exactly one matching anchor. Unique target per anchor. Capture inputs even if abstaining for lack of history. Never overwrite the decision with its outcome. |

**Supporting data.** Keep encrypted session material and retry keys in
restricted operational tables, outside the reporting schema. A job table
holds work type, owner, epoch, retry count, lease expiry and state. A deletion
receipt must survive removal of the profile until the purge is verified.
Use a restricted, expiring deletion ledger for restore reconciliation.
See [security and operations](SECURITY_AND_OPERATIONS.md).

## Transaction and query rules

- Put application tables in a private schema. Use `(user_id, id)` as a
  unique key on parent records and use both columns for child references.
  This prevents a child belonging to one user referencing another user's task.
  Apply owner policies on reads and writes, even when filtering by ID.
- Index the owner and relevant date or instant together for sessions,
  events, check-ins and commitments. Index open tasks by owner and due time.
  Add partial unique indexes for a single running or paused session per
  owner, a single open timer interval per session and one active model per
  target. Profile real queries before adding caches or more indexes.
- Lock the account's relevant state for competing timer or plan commands.
  Materialize an expired timer at its fixed cutoff before the next command,
  even if the client disappeared. Derive the same effective state on reads.
  Reject illegal transitions. A confirmed correction replaces the reviewed
  set atomically and increments its version.
- Increment `planning_revision` when feasibility inputs change, including
  a new busy window or changed task. On acceptance lock, compare revisions,
  recalculate against current time, check all overlaps, then commit together.
  A newly added conflict flags an accepted plan for review. Never move
  pinned work silently.
- Validate local wall times with the named zone. Reject nonexistent times
  and require an explicit offset for repeated hours. Use the next local
  midnight, not a fixed 24-hour offset, for the commitment cutoff.
- Delete task events, commitments and related plan blocks with their task.
  Removing a commitment alone also deletes its reconciliation events and
  detaches independent task events. Keep the task's own history intact.
  Detach independent focus sessions while offering to delete associated
  sessions too. Delete session intervals with their session and dependent
  logs with a habit. Remove invalid prediction inputs and model versions as
  described in the [ML lifecycle](ML_EXPERIMENTS.md).
- Use ordered, reviewed SQL migrations, with one schema owner. Exercise both
  an empty database and an upgrade from the previous version in isolation.
  Match the managed PostgreSQL major version and test policies with actual
  runtime roles.

## HTTP contract

Same-origin JSON over HTTPS under `/api/v1`. Use FastAPI request and response
schemas to produce OpenAPI and validate the web client against it in CI.
Dates use ISO local dates. Instants carry an explicit offset and responses
normalize to UTC. A zone name accompanies local-day decisions. All routes
except session bootstrap, registration and sign-in require authentication.

| Operation | Proposed paths relative to the prefix | Semantics |
| --- | --- | --- |
| Identity | `GET /auth/csrf`, `POST /auth/register`, `POST /auth/login`, `POST /auth/verify`, `POST /auth/logout` | Issue request token, request email code, verify it, establish or revoke session. Reuse verification for sensitive actions. |
| Account | `GET/PATCH /me`, `PUT /me/consent/ml`, `GET /me/export`, `DELETE /me` | Preferences, opt-in, streamed JSON export, asynchronous erasure with receipt |
| Tasks | `GET/POST /tasks`, `GET/PATCH/DELETE /tasks/{id}`, `POST /tasks/{id}/events` | Filter by state or day. Apply transitions and corrections as events. |
| Commitments | `GET/POST /commitments`, `PATCH/DELETE /commitments/{id}` | Commit to today, withdraw, reconcile, correct or remove. Target dates are immutable. |
| Habits | `GET/POST /habits`, `PATCH/DELETE /habits/{id}`, `GET/PUT/DELETE /habits/{id}/logs/{date}` | Define, archive and maintain daily status |
| Wellbeing | `GET/PUT/DELETE /check-ins/{date}` | Replace optional fields or remove a check-in. Omitted fields on replacement become null. |
| Focus | `GET/POST /sessions`, `GET/DELETE /sessions/{id}`, `POST /sessions/{id}/actions`, `PUT /sessions/{id}/review` | Start, recover, pause, resume, stop, discard, confirm and correct. Start may include a focus estimate. |
| Planning | `GET/POST /windows`, `PATCH/DELETE /windows/{id}`, `GET /plans/{date}`, `POST /plans/preview`, `PUT /plans/{date}` | Define availability, read, propose or manually edit and accept. Preview includes unscheduled reasons and input revision. |
| Insights | `GET /dashboard?date=…`, `GET /insights?period=week&start=…` | Counts, units, missingness, measured period and next suggested action. Month becomes available in V2. |
| Forecasts | `GET /sessions/{id}/forecast`, later `GET /commitments/{id}/forecast` | Read the original result or abstention reason. No public training endpoint or arbitrary feature payload. |

## Failure and concurrency contract

- Use `201` for creation, `200` for returned state, `204` for successful
  deletion without content and `202` for queued account erasure. Use opaque
  cursor pagination with deterministic time and ID ordering and bounded ranges.
- Require an `Idempotency-Key` for retryable create and action requests.
  Scope it to the user and route and store a request digest and result
  reference in the same transaction. Identical retries return the original
  resource without a second event. Disallow mismatched reuse. Never replay
  data that is now forbidden or deleted.
- Return a strong version tag with mutable records. Apply `If-Match` on
  edits and deletes. Use `If-None-Match: *` for first creation at a known
  resource URL. Missing preconditions return `428`, stale versions `412`.
  A conflicting action or stale planning input returns `409`.
- Use `401` for no valid session, `403` for failed request protections,
  `404` for absent or unowned objects, `422` for invalid input, `429` with
  retry guidance for throttling and `503` for a required service outage.
  Return a stable code, safe message, field names and request ID. Never echo
  submitted health values, tokens or SQL errors.
- A missing model is a normal response. Return `status=unavailable`,
  `reason=insufficient_history` or another explicit reason and a null value.
  An available estimate includes target, units, horizon, prediction time,
  version and whether it is experimental. Distinguish disabled consent
  from a real zero-minute estimate.

## State transition example

```mermaid
stateDiagram-v2
    [*] --> Running
    Running --> Paused: pause
    Paused --> Running: resume before cutoff
    Running --> Review: stop or cutoff
    Paused --> Review: stop or cutoff
    Review --> Confirmed: confirm intervals or zero
    Review --> Discarded: discard
    Confirmed --> Confirmed: correct
```

Example for review only. A second start with the same key returns the first
session. A different key while it runs returns `409`. A pause racing with a
stop cannot reopen a stopped session. If the cutoff passed while the client
was offline, recover a reviewable window and require confirmation.
