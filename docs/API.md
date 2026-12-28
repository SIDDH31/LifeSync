# LifeSync backend guide

Phase 7 implements one FastAPI application under `/api/v1`. [Routes](../apps/api/routes.py)
and [Pydantic schemas](../apps/api/schemas.py) define the public contract.
A running instance serves Swagger UI at `/docs` and OpenAPI JSON at
`/openapi.json`. The [Phase 8 web client](FRONTEND.md) runs under the same
origin as the API when configured. No hosted instance is included.
Phase 14.2 uses API version `1.7.0`. Apply migration 010 and upgrade the service
before deploying the web export that requests goals.

### Reviewed goals

Authenticated `POST /coach` accepts `{"message":"Study calculus in 4 days"}`
with the usual origin and CSRF checks. Planify sends a `message` of up
to 2,000 characters and optional `context` of up to 1,000 characters
summarizing the latest draft and previous reply in local mode. All are untrusted inputs.

With explicit consent, the hosted client can send
`{"cloud_consent":true,"mode":"ask","message":"How do I rehearse a talk?"}`.
Only this message and fixed instructions are forwarded. The server excludes
context, identity and Study attachments. A successful answer or outline uses
`source=cloud_ai`. Missing configuration, exhausted daily allowances (10
per user and 100 shared), timeouts and unusable provider responses yield
`source=unavailable`. Auth and validation errors remain explicit. The client
can still answer locally or ask for more detail. The quota counts attempted
provider calls, even when they fail. The local path works as follows.

- `mode=plan` (default) returns `source=local_ai` with an `outline` containing
  a validated title and 1–6 editable steps.
- `mode=ask` returns a text `answer` (up to 2,400 characters) with no
  outline. Example body: `{"mode":"ask","message":"How do I check my work?"}`.
- One local inference runs at a time per API process. A busy, missing or
  invalid model response gives `source=unavailable`. The browser offers
  a labelled rule draft in Plan mode and an availability message in Ask.
The request writes no tasks, chat history or calendar entries.

#### Optional study comparisons

`GET /me` exposes the read-only capability `study_models`. The daily
stack enables it when the local study export passes its digest check.
To request a comparison for a single turn include `study_history` on
the authenticated `POST /coach`. For example, these are fictional inputs.

```json
{"mode":"plan","message":"Learn SQL joins","study_history":{"kind":"ratings","ratings":[1,2,2]}}
```

```json
{"mode":"ask","message":"How should I review my essay?","study_history":{"kind":"coursework","days_until_due":7,"submitted":4,"on_time":3}}
```

Ratings are 1–7 whole numbers from 0 through 4, oldest first, ending
yesterday. Coursework requires a seven-day horizon and 1–10,000 earlier
attempts, with 0 through that count on time. Unknown fields and invalid
values return 422. The API relies on the sender for actual chronology.
A missing history gives a null `comparison`. A match includes `status`
(`matched`), `models`, `version`, `tip` and `explanation`. Unsupported
histories and missing exports give `unsupported` and `unavailable`
respectively, with no tip. These statuses are independent of the language
model's `source`. The attachment never enters the model prompt. Only
a fixed strategy derived from it is added. Text typed into the main chat
is still included as ordinary conversation.

Authenticated `GET /goals` uses normal cursor pagination. `GET /goals/{id}`
returns one roadmap with an edit token. `POST /goals` takes the usual CSRF
and idempotency headers. Example request body with an illustrative date

```json
{
  "title": "Review calculus",
  "deadline": "2027-02-02",
  "weekly_minutes": 120,
  "starting_point": "Read chapter one",
  "source": "custom",
  "steps": [{"title": "Review derivatives", "criterion": "Solve five questions from memory.", "minutes": 15}]
}
```

Choose today through 3650 days ahead in the account zone. Accept 1–12
steps of 5–240 minutes each and 5–10080 minutes per week. The 201 response
includes `id`, `created_at` and ordered `{task_id, criterion}` references.
Read task state and duration from `/tasks`. Client-declared `source` is
`rules`, `local_ai` or `custom` and conveys no authorization. Deleting
`/goals/{id}` with `If-Match` removes the roadmap and keeps the tasks.

The [daily stack](LOCAL_TESTING.md) exposes only the application API under
`https://localhost:8443/api/v1/`. Interactive docs and health probes remain
internal. The API verifies local codes through Supabase Auth.

## Internal health probes

The [release image](../deploy/api.Dockerfile) checks `GET /health/ready`
on the private listener. A successful role, table and migration compatibility
check returns 200 and `{"status":"ready"}`. Database or role failures
return 503 and `{"status":"unavailable"}`. `GET /health/live` returns
200 and `{"status":"alive"}` without opening a database connection.
Both endpoints are excluded from OpenAPI and the public proxy. They do
not issue cookies or report account, provider or model details.

## Exercise it locally without an account

Run from the repository root with Python 3.11+ and PostgreSQL 17 installed.
Set `PG_BIN` as described in the [database guide](DATABASE.md). Keep the
virtual environment outside synced folders. In PowerShell the following
commands use the active interpreter.

```powershell
python -m pip install -r requirements-personal.txt
python -m pip check
python -m unittest discover -s apps/api/tests -v
```

The tests create and destroy a loopback database. They run migrations twice,
create a restricted API login and make requests in process. The identity
provider is simulated. Personal inference tests train on a temporary synthetic
history. The [integration tests](../apps/api/tests/test_api.py)
are executable examples with fictional users. They require no Supabase keys,
research data, live mail, service account or configured application database.

## Running a configured development instance

1. Install `apps/api/requirements.txt` for the server alone. Apply
   [migrations 001–010](DATABASE.md) with the migration login. Create
   a separate login for the server in that database, with membership in
   `ls_api` only. For example, as an authorized administrator in psql,
   use `CREATE ROLE lifesync_runtime LOGIN IN ROLE ls_api;` then
   `\password lifesync_runtime` to provision a password privately. Switch
   away from the migration login. Use a direct connection or session mode.
2. Configure a development Supabase project for [email codes](https://supabase.com/docs/guides/auth/auth-email-passwordless)
   and test delivery. Configure a short expiry. Use a publishable key.
   Keep both private database schemas outside Data API exposure.
3. Supply these variables through the process environment. No file is loaded
   automatically. The app fails at startup on missing settings. Keep provider,
   mail, database and encryption credentials out of Git and logs.

| Environment variable | Value |
| --- | --- |
| `LIFESYNC_DATABASE_URL` | Psycopg DSN for the restricted login. Verify remote TLS and hostname. |
| `LIFESYNC_ORIGIN` | Exact HTTPS browser origin with optional port, no trailing slash |
| `LIFESYNC_SUPABASE_URL` | HTTPS project origin without `/auth/v1` or a trailing slash |
| `LIFESYNC_PUBLISHABLE_KEY` | Project key with `sb_publishable_` prefix |
| `LIFESYNC_SESSION_KEY` | Private Fernet key shared by API workers for this environment |

For a fresh disposable development session, the first command below creates
a key in memory. Keep the same key across restarts for persistent environments.
Rotation makes existing sessions and retry digests unusable. Invalidate sessions
and avoid rotation inside the retry window unless responding to compromise.

```powershell
$env:LIFESYNC_SESSION_KEY = python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
python -m uvicorn apps.api.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Terminate HTTPS at a trusted local reverse proxy pointing to that loopback
listener. Preserve the original Origin, trust forwarding headers only from
the proxy and strip externally supplied forwarding headers. Disable raw
URL logs there too. Forward the verified original scheme as HTTPS. The API
rejects an HTTP scheme with 400 before session creation. Configure request
size, time and traffic limits at the proxy as well. Keep interactive
docs private. A hosted pilot requires the [operational checks](SECURITY_AND_OPERATIONS.md).

FastAPI handles routing and schema generation, Pydantic and email-validator
check payloads, Uvicorn runs ASGI, Psycopg reuses the database layer, HTTPX
calls Supabase and cryptography protects server-held tokens. No ML packages
are imported by the application.

## Request conventions

- The maximum body size for POST, PUT, PATCH and DELETE is 128 KiB
  (131,072 bytes), including streamed content. A larger body returns 413
  with code `too_large` before JSON parsing. Send only one Origin and one
  CSRF header per write. Duplicate values fail with 403. A missing or
  duplicate JSON media type on POST, PUT or PATCH fails with 415.
- Read `GET /auth/csrf` first. Keep the `__Host-lifesync` cookie in the
  browser and use the returned `csrf_token` as `X-CSRF-Token`. On every
  mutation send that header and the exact `Origin`. Use `application/json`
  for POST, PATCH and PUT, including `{}` on logout. Refresh the token from
  the verification response. Never send an owner ID. The web workspace
  also sends its token on authenticated reads. The API checks a supplied
  token on those reads so an old tab cannot switch to a new session.
  Reload after a session change before making any edits. Both the initial
  response and successful verification include an `authenticated` boolean.
  It describes the browser session at that instant. Protected requests
  still validate the session on the server. Login and registration accept
  anonymous sessions only.
- Use a fresh `Idempotency-Key` per collection POST or task/timer action.
  Retry with the same key and body within 24 hours. The API rereads the
  current owner-visible record. A changed payload returns 409 and a deleted
  record returns 404. Email challenges have their own attempt and resend limits.
- Fetch individual records for their `ETag`. Send that quoted value in
  `If-Match` on updates, deletes, actions and reviews. Consent uses the
  profile tag. Start a check-in or habit log with `If-None-Match: *`.
  Missing preconditions return 428 and stale ones return 412. Reload
  before editing again. Retrying the same form must preserve its original
  tag. An expired timer may have changed on its own.
- Lists accept `limit` from 1 to 100, default 50. Pass the last returned
  UUID as `after` for the next page. Ordering is by UUID, independent of
  creation time. Refetch from the beginning after insertions.
- Send dates as `YYYY-MM-DD`, instants with a UTC offset and time zones
  as IANA names. The server sets action times. Responses use UTC for instants.
- Errors contain `code`, `message`, `fields` and `request_id`. Logs use
  the route template, status, elapsed milliseconds and the same ID. A 401
  requires sign-in, 403 indicates a failed request guard, and 404 also
  covers records belonging to another user. A 422 indicates validation
  failure. Wait for `Retry-After` on 429. A 503 signals service failure.

## Operations

Paths below are relative to `/api/v1`. Consult OpenAPI for exact field types.

| Purpose | Routes and behaviour |
| --- | --- |
| Sign-in | GET `/auth/csrf`, POST `/auth/register` with email and zone or `/auth/login` with email, POST `/auth/verify` with code, POST `/auth/logout` |
| Account | GET or PATCH `/me` for the optional display name, GET or PUT `/me/preferences` for zone, preferred hours and retention, PUT `/me/consent/ml` with `granted` |
| Tasks | GET or POST `/tasks`, GET, PATCH or DELETE `/tasks/{item}`, POST `/tasks/{item}/events` with action complete, defer, cancel or reopen. Priority 3 is highest. |
| Day commitments | GET or POST `/commitments` with a task ID on creation. GET, PATCH or DELETE `/commitments/{item}`. Reconcile after cutoff with outcome yes, no or withdrawn. |
| Habits | GET or POST `/habits`, GET, PATCH or DELETE `/habits/{item}`. GET, PUT or DELETE `/habits/{item}/logs/{day}` for done, missed or skipped. |
| Habit summary | GET `/habit-activity/{day}?limit=100`. Continue with `after` set to the last habit UUID. Returns `id`, nullable `log` and `etag` for that day, and `streak` capped at 30. Includes unarchived habits started by that date. Future local dates return 422. Use the row’s edit token on the individual log route. |
| Daily log | GET, PUT, PATCH or DELETE `/check-ins/{day}`. PATCH adds individual answers, preserving omitted or null values. PUT replaces all four answers and clears omitted ones. Sleep uses the wake date. |
| Focus | GET or POST `/sessions`, GET or DELETE `/sessions/{item}`, POST `/sessions/{item}/actions` for pause, resume or stop. PUT `/sessions/{item}/review` with `{}` for the full timer, `intervals` for trims or an empty array for zero, or `discard: true`. |
| Forecasts | GET `/sessions/{item}/forecast` for focus minutes or `/commitments/{item}/forecast` for probability by local midnight. Only original, eligible estimates can appear. |
| Feedback | PUT `/sessions/{item}/forecast/feedback` or `/commitments/{item}/forecast/feedback` with the forecast ETag and `rating` of `helpful`, `unhelpful` or null to clear. |
| Behavior and monitoring | GET `/insights/patterns?period=week&start=2026-12-14` for local start-hour summaries and observed errors per revision. Also accepts `month`. |
| Time constraints | GET or POST `/windows` and GET, PUT or DELETE `/windows/{item}`. Use kind available or busy, starts_at and ends_at. |
| Recommendations | GET `/recommendations?task_id=…`. Repeat task_id for up to 50 selected tasks. Each placement includes the summary code `reason` and planner explanations in `reasons`, including any applied ML priority bonus. Unplaced tasks keep their reason codes. No automatic booking or changes to task state. |
| Measurements | GET `/dashboard?date=2026-12-14` or `/insights?period=week&start=2026-12-14`. Choose week or month. Dates default to local today. Start selects the containing calendar period. |

## Personalization · API 1.3

With [migration 009](DATABASE.md), an optional completion bonus requires
both the decision and estimate to fall within the current adaptive grant.
Review totals cover retained decisions since that grant began, including
earlier training generations. Habit comparisons and deferred tasks carry
their own `id` so identical names remain distinguishable.

The opaque proof now signs `adjusted` along with the selection and original
offers. Regenerate previews made before this update. Clients must return
the proof unchanged. A missing field fails validation and a modified flag
fails the signature check.

Read `GET /me` for `ml_consent` and `adaptive`, both initially false.
All requests require a signed-in account. Never supply an owner ID.

| Request | Meaning |
| --- | --- |
| PUT `/me/consent/ml`, profile If-Match | `{"granted":true,"adaptive":true}` opts into future pattern and feedback analysis. Omit adaptive or set it false for forecast-only consent. `{"granted":false}` stops both and removes model history. Adaptive without modeling returns 422. |
| GET `/insights/learning` | Returns consent state, start date, evidence, drift, deferrals, associations, review counts and an optional `habit_prompt` with ID, name, done and missed counts. When off the result has `adaptive=false` and no observations. |
| PUT `/plans/{item}/feedback`, booking If-Match | `{"rating":"helpful"}`, `{"rating":"unhelpful"}` or `{"rating":null}`. Rate or clear the chosen time independently of task completion. A release preserves the original choice. |
| POST `/plans/preview` | Optional `personalized:false` suppresses learned timing, feedback and probability bonuses for this proposal. The signature covers the choice and current consent revision. Existing task and calendar rules still apply. |
| POST `/me/history/reset`, profile If-Match | Requires `{"confirmation":"RESET"}`, returns the updated profile. An active timer prevents reset (409). A repeated stale profile token returns 412. See the [reset scope](DATABASE.md) before invoking. |

`evidence.enabled` indicates a passed comparison. A relevant drift alert,
missing preferred hours or a rules-only request still overrides it.
Monitoring of versions and outcomes remains in `GET /insights/patterns`.
The API has no promotion, retraining or rollback route.

## Plan review · API 1.2

Task `difficulty` is 1 (light), 2 (default) or 3 (demanding). A full
preferences PUT accepts `break_minutes` (0–60, default 5), `daily_limit`
(1–1440 minutes, default 480) and `strict_hours` (default false, requires
paired preferred times when enabled). Supply all intended settings on PUT.

| Request | Contract |
| --- | --- |
| POST `/plans/preview` | Read-only computation with the usual POST origin and CSRF checks. Select 1–50 distinct task IDs, a local start date from today through 366 days ahead and `days` of 1 or 7. |
| POST `/plans/decisions` | Send the unmodified `proof` and `selected` array with a fresh idempotency key. Each entry contains an offered `task_id` and aware `starts_at`. Unchanged entries accept, moved ones edit, omitted ones dismiss. An empty array rejects the proposal. Success or identical retry returns 204. |
| GET `/plans` or `/plans/{id}` | List accepted and edited blocks, including history, or read one with its ETag. `conflict` flags a conflicting busy window or withdrawn availability. |
| DELETE `/plans/{id}` | With the current If-Match release a future block only. Returns 204. The task and its commitment remain unchanged. |

Illustrative preview body with a fictional UUID and date

```json
{"start":"2026-12-16","days":7,"task_ids":["00000000-0000-4000-8000-000000000001"]}
```

The [response](../apps/api/plans.py) contains `zone`, `suggestions` with
reasons, `unplaced`, `proof`, `result` and `baseline`. Both summaries report
scheduled count, new minutes, peak daily minutes including prior bookings
and [objective](LEARNING_NOTES.md). Status is `optimal`, `feasible`,
`priority_fallback` or `empty`. To accept every suggestion use
`{"proof": preview.proof, "selected": preview.proof.original}` in client
code. No decision is needed when there are no suggestions.

The signature covers the original starts and owner-scoped inputs. A changed
snapshot or tampered offer returns 412. Invalid placements return 422.
A removed task returns 404. Changes are atomic. Only explicit decisions
create feedback and only approved times reserve space. This does not
commit a task for the day, start a timer, or generate a prediction.

## Forecast lifecycle · API 1.1

Use the normal `POST /sessions` or `POST /commitments` request with an
idempotency key. If consent exists, that transaction freezes versioned
features, checks an eligible artifact and records either an estimate or
a reason. The client reads the resulting resource's `/forecast`. There
is no separate scoring request accepting client-provided features or dates.

- `source=ml` gives an experimental value, version, issuance time and
  up to two factors. A suffix of `+` or `-` indicates the direction of
  the grouped contribution relative to the fitted intercept. The associated
  `support_count` and `validation_error` describe the relevant historical
  band. See the [model cards](MODEL_CARDS.md) for units.
- `source=rules` gives guidance and a null estimate. Reasons cover
  `consent_disabled`, `no_snapshot`, `insufficient_history`,
  `no_validated_model`, `invalid_model`, `low_confidence` and
  `inference_failed`. An unavailable model is a normal HTTP 200.
  An unknown or inaccessible anchor returns 404.
- `outcome` and `observed_at` are separate from the original estimate.
  Unresolved or discarded cases have null outcomes. A reviewed zero is
  valid. Read again after review or day close. Updating a rating requires
  the last `/forecast` ETag in `If-Match`. Missing or stale preconditions
  return 428 or 412. A rating on a fallback returns 409.
- Patterns use the original local hour of each ended session and separate
  pending reviews. The `versions` array reports counts issued and observed,
  loss and historical baseline loss for the same observed cases. Loss is
  MAE in minutes for focus or Brier score for completion. It is null until
  a usable outcome exists. After withdrawal there is no model history.

## Illustrative exchange

These are fictional request and response examples. The client retains cookies
and sends the guard headers described above. Values in angle brackets denote
runtime inputs.

```http
POST /api/v1/auth/register HTTP/1.1
Origin: https://life.example
Content-Type: application/json
X-CSRF-Token: <bootstrap token>

{"email":"student@example.com","zone":"Asia/Kolkata"}

HTTP/1.1 202 Accepted

{"status":"requested"}
```

Verify using `POST /api/v1/auth/verify` with `{"code":"<email code>"}`.
The response includes a fresh `csrf_token` and replaces the cookie.

```http
POST /api/v1/tasks HTTP/1.1
Origin: https://life.example
Content-Type: application/json
X-CSRF-Token: <rotated token>
Idempotency-Key: <new UUID>

{"title":"Review graphs","block_minutes":25,"priority":3}

HTTP/1.1 201 Created
ETag: "<version>"

{"id":"28eb99d8-d8eb-484d-ac25-84bf83670c22","title":"Review graphs","priority":3,"block_minutes":25,"due_at":null,"created_at":"2026-12-14T04:00:00Z","state":"open"}
```

```http
PATCH /api/v1/check-ins/2026-12-14 HTTP/1.1
Origin: https://life.example
Content-Type: application/json
X-CSRF-Token: <rotated token>
If-None-Match: *

{"sleep_minutes":435,"energy":4}

HTTP/1.1 200 OK
ETag: "<version>"

{"local_date":"2026-12-14","zone":"Asia/Kolkata","sleep_minutes":435,"energy":4,"mood":null,"activity_minutes":null}
```

For a session started without consent, `GET /api/v1/sessions/{item}/forecast`
returns 200 with the following shape.

```json
{
  "target":"focus","unit":"minutes","status":"unavailable",
  "reason":"consent_disabled","source":"rules","value":null,
  "guidance":"For this 25-minute window, choose one small, concrete step.",
  "decided_at":null,"horizon_at":"2026-12-14T04:25:00Z",
  "version":null,"experimental":true,"factors":[],
  "support_count":null,"validation_error":null,"rating":null,
  "issued_at":null,"outcome":null,"observed_at":null
}
```

For an available estimate, the feedback request uses the forecast's ETag.

```http
PUT /api/v1/sessions/<session UUID>/forecast/feedback HTTP/1.1
Origin: https://life.example
Content-Type: application/json
X-CSRF-Token: <rotated token>
If-Match: "<forecast ETag>"

{"rating":"helpful"}
```

An invalid energy rating returns 422. The invalid value stays out of the error.

```json
{"code":"validation","message":"Check request fields","fields":["energy"],"request_id":"c84de190-d216-4af2-a0af-ab03b65894f9"}
```
