# LifeSync system architecture

## Phase 15 · Optional cloud path, disabled by default

Signed-in hosted chat can opt in to a single Cloudflare request through
FastAPI. Only the current message and fixed instructions go to the model.
PostgreSQL reserves both user and shared daily quota in a short transaction.
No quota transaction spans inference. Planify validates generated steps and
checks time budgets in the browser. Study comparisons remain separate. See [setup](DEPLOYMENT.md#phase-15).

**Hosted pilot.** A separate Render Static Site serves the landing page,
sample demo and terms from a CDN. Its account links navigate to the web
service. No credentialed cross-origin requests are needed. The web service
handles Google and GitHub sign-in via Supabase PKCE, sets a host-only session cookie
and serves the signed-in workspace under the API origin.
Render (Singapore) terminates TLS. Caddy serves the static
site and proxies API traffic to a loopback-only FastAPI process in the same
container. FastAPI verifies identities with Supabase Auth and connects to
PostgreSQL in Mumbai over verified TLS. The [pilot runbook](DEPLOYMENT.md#free-hosted-pilot)
describes how this differs from the local deployment.

**Hosted Planify.** The demo and account site run Ask and Plan in the
browser. Current task dates, priorities and habits come from loaded records.
For custom goals, explicit steps take priority. Otherwise Plan can use an
available device model, then a relevant guide or a clarification. Only the
optional Study attachment sends a fixed comparison request and selected
ratings to the hosted coach. Review and save remain separate from scheduling.
The desktop coach diagram below describes the local installation.

**Phase 14.4 · First Light.** The [frontend](FRONTEND.md) remains a static export. The new shell, composer, accessibility controls and visualizations reuse existing resources. No account data was added to browser storage. The coach checks the session in a FastAPI dependency before validating message fields. Authentication still runs outside the owner transaction during inference.

**Phase 14.3 · Proposal only.** The [delivery study](PLANIFY_DELIVERY.md)
compares local, browser and hosted AI. The active architecture is unchanged.

**20 December 2026 · Phase 14.2.** The existing authenticated coach can
use a [public study comparison](MODEL_CARDS.md) for a single user-selected
message. Only the daily Compose stack mounts the compact export read-only.
The API checks its digest. It runs no research deserializer and reads no
account history for this calculation. PostgreSQL, personal consent, model
promotion, task writes and scheduling are unchanged.

```mermaid
flowchart LR
  A[Local research artifacts] --> B[Offline export and replay]
  B --> C[Checked coefficients and group estimates]
  U[Optional study attachment] --> D[FastAPI comparison]
  C --> D
  D -->|Matched strategy only| Q[Local Qwen]
  D -->|Source and tip or abstention| R[Chat response]
  Q -->|Validated reply| R
```


**19 December 2026 · Planify on desktop.** Login and onboarding open a single chat
at `/recommendations/`. The [API](API.md) validates Plan and Ask requests.
The local model gets the user’s typed thread and bounded context from this
chat. It cannot query the account. The browser checks a provisional schedule
against loaded calendar data. Leaving clears the conversation. Habits and
Weekly reports carry the separate guidance and forecast views.

```mermaid
flowchart LR
  UI[Planify] -->|Messages and short context| API[Authenticated POST /coach]
  API --> Local[Local Qwen]
  Local --> V[Validate reply]
  V -->|Ask| Text[Text in chat]
  V -->|Plan| Draft[Draft with tentative times]
  API -->|Plan unavailable| Rules[Browser rules]
  Rules --> Draft
  Draft -->|Review and save| Tasks[Goal and tasks]
  Tasks -->|Separate planner approval| Calendar[Calendar blocks]
```

**18 December 2026 · Private chat.** The approved local Docker setup adds
an optional llama.cpp server behind the authenticated API. A separate
internal network connects it only to the API. It has no published port,
database access or cloud fallback. It reads a single model file. The
browser derives provisional dates from the brief and loaded calendar.
The existing planner validates actual bookings. This local service is
separate from the browser-only option on the Goals form.

**Phase 14 · 18 December 2026.** The browser drafts a goal using rules
or, on request, a ready on-device language model. Only saving sends the
reviewed roadmap to [API 1.5.0](API.md). [Migration 010](DATABASE.md)
links each step to a normal task. Progress reads task events, calendar
changes go through the existing preview and decision endpoints, and
personal forecasting keeps the existing consent and evidence checks.
No cloud AI provider or new service is required.

**Phase 14 · 16 December 2026.** The [web client](FRONTEND.md) handles
the scroll story and local next-action rules. The focus clock is derived
from stored intervals and the running timestamp. At that point the recommendations
page read the most recent commitment and session forecasts using existing
authenticated routes. That initial change used the existing data model.

**Phase 13 · 16 December 2026.** The [release topology](DEPLOYMENT.md)
packages the existing static web and API boundary. Caddy serves Next.js
output and proxies only `/api/v1/*` to the private API. The API image
contains the scorer and a separate migration command. PostgreSQL remains
external to the release stack. The rehearsal uses a disposable database.
Personal parameters remain in PostgreSQL. The
[completion report](PROJECT_REPORT.md) distinguishes implementation from
the historical design proposals below.

**Phase 13.1 · Persistent local installation.** [Daily Compose](../compose.daily.yaml)
is separate from release and test projects. The one-off provisioner
applies migrations and prepares restricted logins. Only the local HTTPS
site publishes a host port. The [launcher](LOCAL_TESTING.md) retrieves the
most recent message through the private network for one trusted operator.

```mermaid
flowchart LR
    Browser -->|localhost HTTPS 8443| Caddy
    Caddy -->|/api/v1| FastAPI
    FastAPI -->|TLS| AppDB[(PostgreSQL lifesync)]
    FastAPI -->|internal Caddy TLS route| Auth[Supabase Auth]
    Auth -->|TLS| Identity[(PostgreSQL identity)]
    Auth -->|SMTP| Mailpit
    Terminal -->|Docker exec in API| Mailpit
```

**Phase 1 design · Phase 2 dataset research reference · 11 December 2026**

**Phase 4 implementation · 14 December 2026.** The [PostgreSQL database](DATABASE.md)
under `db/` implements the storage and collection boundary of this design.
Migration 004 hardens that boundary.

**Phase 7 implementation · 14 December 2026.** The [backend](API.md) runs
locally under `apps/api`. Hosted identity verification, scheduled jobs,
and production model approval remain pending.

**Phase 8 implementation · 14 December 2026.** The [web client](FRONTEND.md)
exports static pages from Next.js App Router. Account data is fetched only
in the browser. The client uses relative `/api/v1` requests, the secure
session cookie and server-issued CSRF and edit tokens. The workspace layout
keeps a single client across route changes. The separate `/demo/` paths
load an in-memory fixture instead. A failed API request never selects demo
mode. The UI loads Recharts on demand and exposes tabular equivalents.

**Phase 12 review · 15 December 2026.** The [API](API.md) checks the
request scheme and limits write bodies before JSON parsing. The trusted
HTTPS proxy remains responsible for forwarding the verified scheme and
limiting connections. The workspace reads habit activity in pages. The
repository selects the owner's active habits before joining dated logs.
The service derives streaks and individual edit tokens without storing
duplicate totals. See the [audit measurements and boundaries](PHASE_12_AUDIT.md).

**Phase 9 implementation · 14 December 2026.** [Migration 006](../db/migrations/006_inference.sql)
adds restricted artifact lookup, version switching and prediction feedback.
The [offline fitter](../scripts/personal_fit.py) and [serving code](../apps/api/personal.py)
share a feature contract. Only isolated tests have exercised activation.

```mermaid
flowchart TD
    A[Commit task or start timer] --> B[Owner transaction and retry check]
    B --> C{Opted in at decision?}
    C -->|No| D[Track only and offer a rule]
    C -->|Yes| E[Freeze feature snapshot in PostgreSQL]
    E --> F{Valid personal revision and sufficient evidence?}
    F -->|No| G[Record abstention and offer a rule]
    F -->|Yes| H[Record value, version and factors once]
    H --> I[Read forecast and collect optional rating]
    E --> J[Join later review or closed commitment]
    J --> K[Report observed errors and baseline]
    H --> K
    J --> L[Private candidate fit on earlier labels]
    L --> M[Independent evaluation and manual review required]
    M -->|Approved for later decisions only| F
```

The request never waits for a training job. An idempotent retry returns the
original resource. An inference savepoint contains failed estimate writes.
GET reads the original decision and separately joins later evidence. The
planner still applies explicit availability and deadline rules. It cannot
use a start-time forecast to compare unchosen slots.

## Implemented request path

1. [FastAPI](../apps/api/main.py) generates OpenAPI from
   [route adapters](../apps/api/routes.py) and [schemas](../apps/api/schemas.py).
   Middleware correlates sanitized errors and logs with a generated request ID.
2. [Dependencies](../apps/api/dependencies.py) enforce Origin and request
   tokens on mutations. [Sessions](../apps/api/sessions.py) coordinate
   encrypted credentials and the [Supabase adapter](../apps/api/provider.py).
   Each request opens a restricted connection, with concurrency bounded
   at the dependency. Private requests bind the verified owner locally.
3. [Services](../apps/api/services.py) check versions and retry digests
   inside the transaction. Mutations take the same owner lock as collection
   commands. The [repository](../apps/api/repository.py) uses parameterized
   SQL under forced row security. The [domain rules](../apps/api/domain.py)
   calculate ratios and plan against available time after busy windows and
   any active session have been subtracted.
4. Reporting reads local calendar days and separates live from closed
   commitments. Forecasts can only read an eligible result issued in the
   original transaction. No public training operation or proxy model is
   used to predict a personal commitment or focus outcome. Recommendations preview the selected tasks only.

## Target system

LifeSync would be a responsive single-user-per-account web app. Start with a
static Next.js client, one modular Python API and one managed PostgreSQL
database. Use Supabase for identity and database hosting. Run training as a
separate scheduled process from the same Python codebase once real observations
justify it. Tracking and scheduling must work without a model.

The database and [dataset tools](DATASETS.md) run locally. No application
services are deployed. See [decisions](DECISIONS.md) for the remaining
[MVP scope](PRODUCT.md) and deployment choices.

| Design question | Detailed specification |
| --- | --- |
| What should ship, for whom and when? | [Scope, journeys and acceptance cases](PRODUCT.md) |
| What counts as productivity? | [Measurement contract and edge cases](MEASUREMENT.md) |
| Where is data stored and how does the client use it? | [Relational model and API contracts](DATA_AND_API.md) |
| What can a model learn and when can we serve it? | [Data requirements](DATASETS.md) and [ML design](ML_EXPERIMENTS.md) |
| How are people and deployments protected? | [Security, privacy and operations](SECURITY_AND_OPERATIONS.md) |
| What might invalidate the proposal? | [Risks and dependencies](KNOWN_ISSUES.md) |

## Current research workflow

The [Phase 3 notebooks and preprocessing](EDA.md) run locally on the pinned
public sources. The research CSVs and feature manifest feed offline analysis.
The [Phase 5 benchmarks](ML_EXPERIMENTS.md) rebuild features per training
window and save research-only pipelines under `artifacts/phase5/`. No
application component reads them. [Phase 6](MODEL_CARDS.md) adds an offline
experiment runner, isolated optional dependencies and versioned run directories
under `artifacts/phase6/`. No service or database change is needed.
The proposed application has a separate data model for user decisions and
confirmed outcomes.

## System boundaries

```mermaid
flowchart TB
    U[Student or professional] --> W[Next.js web client]
    W -->|Same origin HTTPS| A[FastAPI session and routing layer]
    A <-->|Email codes and identity| S[Supabase Auth]
    subgraph Backend [One Python application]
        A --> T[Tasks and commitments]
        A --> F[Focus and check-ins]
        A --> D[Dashboard and insights]
        A --> P[Planning and recommendations]
        A --> M[Optional prediction]
        T --> R[Owner-scoped data access]
        F --> R
        D --> R
        P --> R
        M --> R
    end
    R <-->|SQL transaction| DB[(Supabase PostgreSQL)]
    J[Offline trainer] <-->|Opted-in features and model versions| DB
```

- **Web** owns pages, forms, countdown display and accessible charts. The
  server owns timestamps, permissions, validation, calculations and accepted
  plan state. The UI never sends an authoritative user ID or elapsed total.
- **FastAPI** exposes one versioned interface. Domain modules call each
  other through Python functions inside an application transaction. Keep
  transport schemas, domain rules and parameterized database queries separate.
  Code for a timer should be testable without starting a web server.
- **PostgreSQL** stores the authoritative records. Derive weekly views on
  read while volumes are small. Keep original input, corrected outcomes,
  proposed blocks, accepted decisions and predictions distinguishable.
- **Training** runs outside web requests. Initial serving reads a small,
  validated parameter record in the API. A trainer outage only delays new
  models. No message broker, separate inference service, feature store or
  distributed task framework is needed for the proposed pilot.

## Stack assessment

The [server requirements](../apps/api/requirements.txt) and
[web manifest](../apps/web/package.json) pin direct dependencies.
Hosting and production ML choices below remain recommendations.

| Candidate | Recommendation and trade-off |
| --- | --- |
| [Next.js](https://nextjs.org/docs/app/guides/static-exports) + TypeScript | Use App Router with static export and browser fetching for private screens. Typed forms and API responses help keep two languages aligned. A simpler React SPA could suffice. Static export avoids a second application server but excludes request-time Next.js features. Use fixed routes such as Today and History with client-side selection of records. |
| [Tailwind CSS](https://tailwindcss.com/docs/styling-with-utility-classes) + [shadcn/ui](https://ui.shadcn.com/docs) | Use a shared token palette and add only needed components such as dialogs and forms. Owning component source gives control and makes upgrades and accessibility testing our responsibility. |
| Python + [FastAPI](https://fastapi.tiangolo.com/features/) | Use validated request and response schemas, OpenAPI contracts and shared Python feature logic. A Next.js-only backend saves a runtime initially but splits Python model logic from the request path later. Keep CPU-heavy training out of the API. |
| [PostgreSQL on Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres) | One relational database with transactions, constraints and time-range queries. Supabase supplies hosting and Auth. SQL migrations keep core data portable. Auth and backup procedures depend on the provider. Use a small connection pool and a PostgreSQL driver such as Psycopg. |
| [Recharts](https://recharts.github.io/en-US/) vs [Plotly](https://plotly.com/javascript/) | Prefer Recharts for React line and bar charts with text and table equivalents. Consider Plotly for future exploratory heatmaps or scientific interaction only if those requirements arise. Avoid shipping both. |
| [scikit-learn](https://scikit-learn.org/stable/common_pitfalls.html) | First choice for reproducible preprocessing, regularized regression and classifiers on tabular history. Limited personal data may still favour a simple baseline. |
| [XGBoost](https://xgboost.readthedocs.io/en/stable/) | Later challenger for nonlinear relationships such as time of day interacting with duration. Add only if validation justifies tuning, calibration and serving costs. |
| [PyTorch](https://docs.pytorch.org/tutorials/beginner/basics/intro.html) | Defer. Revisit only if enough longitudinal sequences exist for independent evaluation, simpler methods show a specific shortcoming and a learning-curve study supports the extra complexity. |

## Application data flow

```mermaid
sequenceDiagram
    actor Person
    participant UI as Web client
    participant API as FastAPI
    participant DB as PostgreSQL
    Person->>UI: Start a selected task with a duration
    UI->>API: Start request with retry key
    API->>DB: Verify owner and lock active session state
    API->>DB: Save start, cutoff and eligible prediction context
    DB-->>API: Committed window and server clock
    API-->>UI: Session state and optional estimate or reason
    Person->>UI: Pause, resume or finish
    UI->>API: Timestamped command with expected version
    API->>DB: Validate transition and persist intervals
    Person->>UI: Confirm focused intervals
    UI->>API: Submit review
    API->>DB: Store confirmed outcome and invalidate stale summaries
    UI->>API: Request today and weekly review
    API->>DB: Aggregate confirmed observations and coverage
    API-->>UI: Totals, gaps and pending decisions
```

Authentication is checked on every private request. A failed forecast cannot
roll back a valid start. Snapshot only eligible inputs at the decision time.
Use that snapshot for any optional inference after commit. Recheck consent
and version before displaying an estimate. If inference fails, return the
session without a forecast. Never backfill a historical prediction as live.

A task completion is a separate command. A check-in changes its own history
and related views. It cannot silently change a task state, a timer or a past
prediction. Deletions and corrections invalidate affected derived data.

## Planning and recommendations

**Phase 10 · 15 December 2026.** [The planner](../apps/web/src/components/planner.tsx)
requests one day or seven consecutive local days. [FastAPI](API.md) uses
the existing owner transaction and [PostgreSQL storage](DATABASE.md).
[OR-Tools CP-SAT](../apps/api/scheduling.py) runs locally in the API process.
Only the user's explicit decision creates records.

```mermaid
flowchart TD
    A[Select tasks and dates] --> B[Read tasks, availability and fixed blocks]
    B --> C[Build legal minute ranges]
    H[Eligible past patterns and issued estimates] --> C
    C --> D[Priority first]
    C --> E[Bounded CP-SAT search]
    D --> F[Compare, validate and sign preview]
    E --> F
    F --> G[Review times, reject or edit]
    G --> I{Owner, inputs and placements still valid?}
    I -->|No| J[Explain conflict and keep saved blocks]
    I -->|Yes| K[Record offers and feedback atomically]
    K --> L[Accepted and edited blocks become fixed]
    L --> B
```

Both algorithms use identical hard constraints. Windows marked busy represent
fixed external commitments entered by the user. The scheduler never writes to
a calendar provider. An active timer, existing booking or earlier commitment
cutoff restricts feasibility. Preferred hours can be flexible or mandatory.
A user may add an unexpected task, then replan around existing work. An open
task becomes eligible again after its block ends. Only an explicit release
frees a future booking. A changed calendar can generate a conflict warning.

Historical focus share and completion frequency can softly favor hours
and weekdays. An eligible completion estimate changes priority across all
slots equally. No counterfactual timer forecast is inferred. See the
[objective and worked comparison](LEARNING_NOTES.md).

## Personalization over time

Following the [completion audit](PHASE_11_AUDIT.md), [migration 009](DATABASE.md)
separates the continuous forecast grant used for staging and recovery from
the latest adaptive opt-in used for ranking. The planner signs whether a
personal bonus applied to any feasible option. The review summary is separate
from the generation-filtered training sample.

**Phase 11 · 15 December 2026.** The [learning module](../apps/api/learning.py)
replays prior observations in the owner-scoped repository. The
[database](DATABASE.md) checks consent and epoch before releasing evidence.
The [private weekly job](../scripts/learning_job.py) uses the existing trainer
role, UTC cutoffs and versioned parameters. There is no shared feature store,
online weight update, served population model or new service.

```mermaid
flowchart TD
    A[Preferences and rules] --> B{Adaptive consent and preferred hours?}
    B -->|No| C[Ordinary planner]
    B -->|Yes| D[Read eligible closed days]
    D --> E[Compare with prior average and check drift]
    E --> F{Supported timing signals?}
    F -->|No| C
    F -->|Yes| G[Soft preferences within existing limits]
    G --> H[Explicit review with optional rating]
    C --> H
    H --> I[Separate original choice and later release]
    I -->|Unadjusted offers only| D
    J[Consented snapshots and resolved labels] --> K[Private weekly job]
    K --> L[Chronological fit, validation and later comparison]
    L --> M[Withhold or stage inactive candidate]
    M --> N[Independent review required]
    N --> O[Approved version with monitored outcomes]
    O --> P[Operator rollback or rules]
```

See the [operator guide](SECURITY_AND_OPERATIONS.md) for job boundaries.

```mermaid
flowchart LR
    A[New account] --> B[Preferences and constraints]
    B --> C[Personal history and counts]
    C --> D{Consent and usable outcomes?}
    D -->|No| B
    D -->|Yes| E[Compare model against baseline]
    E --> F{Evidence supports use?}
    F -->|No| C
    F -->|Yes| G[Versioned personal estimate]
    G --> H[Observe confirmed outcomes]
    H --> C
    G -->|Withdrawal or invalidation| B
```

Preferences are explicit and immediately editable. Observed patterns are
descriptive. Models are per account, opt-in and independently gated per target.
Keep tracking and rule-based planning available in all states. A user's
rejection of a suggestion is feedback about a plan, never a negative training
label for effort or completion.

## Proposed repository layout

Create directories only as their phase needs them. This is a design sketch.

```text
LifeSync/
  AGENTS.md  README.md  ROADMAP.md  PROGRESS.md  CHANGELOG.md  .gitignore
  docs/                         decisions, contracts and learning notes
  apps/
    web/
      src/app/                  routes and page layouts
      src/components/           features, shared UI primitives and charts
      src/lib/                  typed API client, demo, dates and workspace state
      public/                   local branding and landscape assets
      tools/                    reproducible illustration source
      tests/                    browser and HTTPS integration checks
    api/
      requirements.txt          server dependencies
      main.py  common.py        application, settings and errors
      routes.py  schemas.py     HTTP and Pydantic contracts
      dependencies.py           request and transaction scope
      provider.py  sessions.py  identity and session lifecycle
      services.py  domain.py    use cases and reporting
      plans.py  scheduling.py   plan review, constraints, solver and baseline
      learning.py               eligibility, drift and descriptive insights
      repository.py             owner-scoped persistence
      tests/                    unit and HTTP integration checks
  db/migrations/                ordered SQL, roles, policies and indexes
  tests/e2e/                    browser journeys across components
  ops/                          deployment and recovery instructions
```

Keep the web client dependent on the API contract alone. Domain code must
not import FastAPI or the UI. Training and serving import the same feature
definitions. Keep real data, credentials and model files out of the tree.
