# LifeSync

[Open LifeSync](https://lifesync-web-kheg.onrender.com/) · [Try the demo](https://lifesync-web-kheg.onrender.com/demo/recommendations/)

**Phase 15** · [Signed-in Planify](https://lifesync-planner.onrender.com/recommendations/)
offers **Use Cloud AI once** when [configured](docs/DEPLOYMENT.md#phase-15).
Only the next message is shared with Cloudflare. Include the goal, time
budget and constraints in that message. Keep sensitive details out.
The [Today demo](https://lifesync-web-kheg.onrender.com/demo/) stays on your device and resets on refresh.

**Hosted pilot** · [Sign in with Google or GitHub](https://lifesync-planner.onrender.com/login/)
or explore the sample demo without an account. The first sign-in creates a
LifeSync profile. The app may take a minute to wake. Saved entries persist online.
Use fictional data. [Ask Planify](https://lifesync-web-kheg.onrender.com/demo/recommendations/?mode=ask)
about deadlines or getting started. In Plan, try “Prepare for a design interview
in five days, 20 minutes daily”. For a custom workflow, add “Steps:” and a
comma-separated list. The public demo uses sample records. Only signed-in
accounts can save work online. See the
[hosted setup and limits](docs/DEPLOYMENT.md#free-hosted-pilot).

[All rights reserved](LICENSE)
[Report a problem](CONTRIBUTING.md) · [Security](SECURITY.md) · [Third-party notices](NOTICE.md)

**A personal planner that measures follow-through, protects time for focused work and explains its suggestions.**

LifeSync helps students and working professionals answer a practical question.
Given a deadline, a meeting and two hours of free time, what can I realistically
finish today?

[Run locally with saved data](docs/LOCAL_TESTING.md) · [Run the demo](#run-the-demo) · [Architecture](docs/ARCHITECTURE.md) ·
[Experiments](docs/ML_EXPERIMENTS.md) · [Deploy to staging](#deploy-to-staging) · [Operations guide](docs/DEPLOYMENT.md) ·
[Project report](docs/PROJECT_REPORT.md) · [Portfolio](docs/PORTFOLIO.md) · [Planify delivery study](docs/PLANIFY_DELIVERY.md)

![First Light landing page with a sample day](docs/screenshots/first-light.png)

[Planify in dark mode](docs/screenshots/planify.png) · [Mobile chat](docs/screenshots/planify-mobile.png) · [Today](docs/screenshots/dashboard.png) · [Interface and checks](docs/FIRST_LIGHT.md)

*Captured from the local demo. All names, activities and dashboard values in the screenshots are fictional.*

## The problem and approach

A full task list rarely accounts for meetings, energy or the difference between
a plan and a promise. LifeSync asks for a task, a time estimate and an available
window. Its constraint solver proposes a schedule, explains what could fit and
leaves approval to the user. A timer and a brief review record what happened.

The dashboard separates **confirmed focus minutes**, **commitments kept on
time** and **outcome coverage**. A pending review remains unknown. A quick
completion can be a success even when recorded focus time is low.
See the [measurement contract](docs/MEASUREMENT.md).

**Status** · The full application runs locally. The [First Light interface](docs/FRONTEND.md)
uses the existing account, planning and learning APIs. See the [current
verification record](PROGRESS.md) and [original release review](docs/PROJECT_REPORT.md).
The public-facing demo uses
in-memory sample data and a simplified planner. Hosted authentication and
production personal forecasts await validation. Use fictional data during the hosted pilot.

## What you can do

- Sign in to **Planify**. Choose **Plan** to turn a goal into editable
  steps and tentative times. Choose **Ask** for guidance on a step without
  changing the draft. The [local model](docs/LOCAL_TESTING.md) runs on your
  PC. Both hosted views can use an already available browser model. Rules
  handle common questions and draft plans when AI is unavailable. Check the
  source beside each response. Save reviewed work before leaving chat.
- Choose **Study** in the signed-in local chat for an optional tip on
  studying any subject. Use up to
  seven recent study ratings or earlier coursework counts for a tutor-marked
  assignment due in seven days. Planify offers a tip and explains the
  study comparison. It applies to one message only.

- Open **Goals**, set your deadline and review editable steps. Save to
  create tasks, start a focus session or preview a week around your existing
  plans. Your goals stay in your own workspace.
  Rules work immediately. Optional AI drafting needs a ready browser model.
- Try the interactive schedule, add a meeting conflict and replay the story.
- Open quick actions with **Ctrl+K** or **Cmd+K**. On a phone use the bottom tabs and **More**.
- See your next action on the dashboard, optional routine insights in
  Habits and the latest personal forecast status in Weekly reports.
  Personal models depend on consent and validation.
- Pause and resume the focus countdown. Pausing preserves the original session end.

- Sign in with Google or GitHub in the pilot or an email code locally, set a time zone and working hours, and opt into personal learning.
- Manage tasks, deadlines, habits, sleep, mood, energy and focus sessions.
- Preview a day or week around busy periods and fixed work. Edit, accept,
  reject or release a plan. Compare the result with priority-first scheduling.
- Explore activity patterns, streaks, weekly reports and monthly comparisons.
- Rate suggestions, disable adaptation or reset behavioural history.
  Forecasts can abstain when consent, evidence or a valid model is missing.

| Daily planning | Analytics |
| --- | --- |
| ![Fictional daily plan and availability](docs/screenshots/planner.png) | ![Analytics for a fictional month](docs/screenshots/analytics.png) |

## How it works

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| W[Caddy and Next.js export]
    W -->|Same origin API| A[FastAPI]
    A -->|Google or GitHub via PKCE or local email codes| I[Supabase Auth]
    A -->|Transaction scoped to one account| P[(PostgreSQL)]
    A --> S[OR-Tools scheduler]
    A --> F[Personal inference and rules]
    P -->|Consented snapshots and outcomes| T[Private weekly training command]
    T -->|Inactive candidates| P
```

| Layer | Technology and purpose |
| --- | --- |
| Web | Next.js App Router, TypeScript, Tailwind CSS, Radix and shadcn-style components, Recharts |
| Service | Python, FastAPI, Pydantic, Psycopg and OR-Tools CP-SAT |
| Persistence | PostgreSQL 17, ten migrations, owner-scoped transactions and row-level security |
| Research | pandas, NumPy, SciPy, scikit-learn, XGBoost, LightGBM, Matplotlib and Jupyter |
| Delivery | Docker Compose, Caddy, GitHub Actions and Playwright |

## Use LifeSync daily on Windows

Open this folder in Antigravity IDE with Docker Desktop in Linux mode
and Python 3.11+ installed. In the terminal run `python local.py start`.
On first setup, review the [certificate and local sign-in guide](docs/LOCAL_TESTING.md)
and run `python local.py trust` to trust the localhost certificate for your
Windows account. [Register](https://localhost:8443/register/), select
**Send code**, then run `python local.py code` to retrieve it privately.
Later, [sign in](https://localhost:8443/login/) with the same address.
Codes stay on this computer. This mode is for a single trusted user.

`python local.py stop` preserves PostgreSQL records. Back up with
`python local.py backup` while running. Rebuild after updating the code
with `python local.py rebuild`. Git contains no daily data or credentials.

## Run the demo

With Git, Node.js 24 and npm 11 installed, run these commands.

```sh
git clone https://github.com/SIDDH31/LifeSync.git
cd LifeSync/apps/web
npm ci
npm run dev
```

Open [the dashboard](http://localhost:3000/demo/dashboard/). Try adding a
task and starting a timer. Reloading resets this sample workspace.
The demo requires no database, credentials or downloaded studies.

## Run the full application checks

Use Python 3.13 in a fresh virtual environment outside synced storage.
From the repository root, install PostgreSQL 17 locally and set `PG_BIN`
to its binary directory as described in the [database guide](docs/DATABASE.md).
Run the checks as a regular OS user with Chrome installed.

```sh
python -m pip install -r requirements-personal.txt
python db/check.py
python -m unittest deploy.test_release
python -m unittest discover -s apps/api/tests
python -m apps.api.tests.review
cd apps/web
npm ci
npm run lint
npm run typecheck
npm run build
npm test
cd ../..
python -m apps.web.tests.integration
```

The HTTPS tests use disposable databases and simulated email delivery.
For a Docker rehearsal including TLS, migrations and a restore, follow the
[deployment guide](docs/DEPLOYMENT.md). For a configured local sign-in,
use the [API setup](docs/API.md) and [same-origin web instructions](docs/FRONTEND.md).

### Optional research tests

The app and its regular checks do not need research archives. The separate
research suite verifies the original source checksums and compares feature
matrices against the processed files. A fresh clone has neither.

Use a separate Python 3.13 environment. First review the
[dataset register](docs/DATASETS.md) and confirm you can use **all** the
listed inputs for your purpose. The first acquisition command downloads the
configured archives, including noncommercial sources. Run it only after
review. The second command validates the cache offline.

```sh
python -m pip install -r requirements-advanced.txt
python scripts/acquire.py
python scripts/acquire.py --offline
python scripts/preprocess.py
python -m unittest discover -s scripts -p "test_*.py" -v
```

See [exploratory analysis](docs/EDA.md) to reproduce the notebook figures.
Keep local outputs under the ignored data directory and clear notebook
outputs before committing changes.

## Deploy to staging

**Release status** · The two release images have passed a local HTTPS rehearsal
with disposable PostgreSQL, synthetic accounts and a restore. Keep signed-in testing limited to testers with
fictional data until the [launch checklist](#launch-checklist) is complete.

| Mode | Entry point | Data and identity |
| --- | --- | --- |
| Portfolio demo | `/demo/dashboard/` | Sample data in memory, reset on refresh |
| Private daily use | [Windows launcher](docs/LOCAL_TESTING.md) | Persistent local records and terminal codes |
| Staging candidate | [Release Compose](compose.yaml) | Private FastAPI, external PostgreSQL 17 and Supabase email codes |

The release stack serves the static web app and API under one HTTPS origin.
Only Caddy publishes ports. Keep the daily mailbox, local certificates, local
chat weights, research archives and personal exports off the host. Planify can
draft with rules. The daily study comparison, local inference service and
automatic model activation are disabled in this stack.

### 1. Rehearse before publishing

From the repository root, use a local Docker Engine in Linux container mode,
Compose v2 and Python 3.11 or newer. Reserve the network `172.29.133.0/24`.
For the browser check install Chrome and run `npm ci` in `apps/web` first.
The shell examples below use Bash.

```bash
docker build -f deploy/api.Dockerfile -t lifesync-api:phase13 .
docker build -f deploy/web.Dockerfile -t lifesync-web:phase13 .
LIFESYNC_BROWSER_CHECK=1 python deploy/rehearse.py
```

The script uses loopback, a temporary database and its own certificates.
It tests migration replay, browser navigation, cookie protections, API
access, logging and a restore. Use these local tags only for rehearsal.

After budget and registry approval, run [Verify and package LifeSync](.github/workflows/release.yml)
on `main` with **publish** selected. Confirm both packages are private,
record the two full image references ending in `@sha256:<64 hex digits>`
alongside the commit, and give the host read-only registry access. Keep
`LIFESYNC_CI` unset to avoid automatic runner usage. Publishing images
does not update the host.

### 2. Prepare the host and private configuration

Use a patched Linux host with Docker Compose v2, Python 3.13 and a dedicated
DNS name. Allow application traffic only on TCP 80 and 443. Restrict SSH
and staging access. Keep PostgreSQL, API port 8000, metrics and administrative
tools private. Preserve Caddy's certificate volume across upgrades.

Use a separate database and identity project per environment. Configure
[Supabase email OTP](https://supabase.com/docs/guides/auth/auth-email-passwordless)
with a numeric code in the email template and a working SMTP sender. Keep
the application schemas out of provider-exposed APIs.

Create an owner-only configuration file outside Git and synced folders.
Run the copy command only for initial setup. Use a secret manager or private
editor to fill it. Never paste the completed file into logs or a ticket.

```bash
umask 077
mkdir -p "$HOME/.config/lifesync"
RUNTIME_ENV="$HOME/.config/lifesync/staging.env"
test -e "$RUNTIME_ENV" || install -m 600 .env.example "$RUNTIME_ENV"
python3 -m venv "$HOME/.config/lifesync/tools"
source "$HOME/.config/lifesync/tools/bin/activate"
python -m pip install -r db/requirements.txt
```

| Variable | Required value |
| --- | --- |
| `LIFESYNC_ORIGIN` | Public HTTPS origin with a DNS hostname, no path, custom port or trailing slash |
| `LIFESYNC_SUPABASE_URL` | HTTPS project origin without `/auth/v1` |
| `LIFESYNC_PUBLISHABLE_KEY` | Project publishable key beginning with `sb_publishable_`. Never use a service-role key |
| `LIFESYNC_SESSION_KEY` | Fresh secret per environment, shared by API replicas. Generate 32 random bytes encoded as URL-safe base64 and store privately |
| `LIFESYNC_DB_CA` | Absolute host path to the provider CA file, readable by container UID 10001 |
| `LIFESYNC_DATABASE_URL` | PostgreSQL URL for `lifesync_runtime`, including database and escaped password. Append `?sslmode=verify-full&sslrootcert=/run/db-ca.crt` |
| `LIFESYNC_API_IMAGE`, `LIFESYNC_WEB_IMAGE` | Approved immutable image references from the same build |

Use a DNS name matching the [database certificate](https://www.postgresql.org/docs/17/libpq-ssl.html).
Keep the migration credential separate. Use a clean shell because
[Compose shell variables can override the file](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/).
Avoid shell tracing, sourcing the runtime file or displaying expanded configuration.

### 3. Migrate and start

1. Confirm a recoverable backup. Follow the [one-off migration procedure](docs/DEPLOYMENT.md#candidate-release-after-explicit-approval)
   with the approved API image and a short-lived administrator login.
   Verify checksums for migrations 001–010. Never edit an applied migration.
2. On first installation run [runtime-role.sql](deploy/runtime-role.sql)
   in a private administrative session and set the password with
   `\password lifesync_runtime`. Verify membership in `ls_api` only.
   Remove administrative credentials from the shell.
3. Run the release checks below from the approved checkout. Stop on any
   error. The [preflight](deploy/preflight.py) checks local settings and CA
   loading. It cannot verify live DNS, role grants or provider credentials.

```bash
set -e
python -m deploy.preflight --env-file "$RUNTIME_ENV"
release() { docker compose --env-file "$RUNTIME_ENV" -f compose.yaml "$@"; }
release pull
release up -d --no-build --wait --wait-timeout 150
release ps
release logs --since 5m --no-log-prefix api | python deploy/monitor.py
```

### Launch checklist

- Verify TLS and navigation at `/`, `/login/`, `/terms/` and `/demo/dashboard/`.
  Anonymous `GET /api/v1/tasks` should return 401. External `/docs`,
  `/openapi.json`, `/health/live` and `/health/ready` should return 404.
- Confirm the API container is healthy. In two clean browser profiles,
  test email delivery, login, session recovery, task isolation, schedule
  approval, timer review and logout. Recheck after a restart.
- Set alerts for unavailable HTTPS, unsuccessful readiness checks, server
  errors, latency, mail failures and stale backups. The monitor exits 1
  for a server error and 2 for an empty window. Docker log rotation limits
  disk use. Review retention and access separately.
- Practice [backup, restoration and rollback](docs/DEPLOYMENT.md#backups-recovery-and-rollback).
  Keep the previous image digests. For a compatible schema, restore both
  previous references and rerun the preflight and startup commands. For an incompatible schema, stop
  writes and use a reviewed repair or isolated restore. Reconcile deletions
  and consent, clear restored sessions, then verify access before reopening.
- **Before accepting personal records**, confirm operator and privacy notices,
  user export and deletion, support, recovery targets, capacity and accessibility.
  Track outstanding work in [known issues](docs/KNOWN_ISSUES.md).

## API at a glance

All user endpoints share `/api/v1`. Bootstrap the browser cookie with
`GET /auth/csrf`. Send the returned token and exact origin on writes.
Creation and edit operations also enforce retry keys or version checks.

| Endpoint | Purpose |
| --- | --- |
| `GET /dashboard` | Today's recorded activity and commitments |
| `POST /tasks` | Create a task with an idempotency key |
| `GET /habit-activity/{day}` | Read a page of logs, streaks and edit tokens |
| `GET /sessions/{item}/forecast` | Retrieve the forecast made at session start or its availability status |
| `GET /insights/learning` | Review eligible historical associations and feedback |

The [API reference](docs/API.md) includes request examples and error codes.
OpenAPI JSON and Swagger UI are available privately at `/openapi.json` and
`/docs`. The deployment proxy exposes only the application API and static site.

## Machine learning and evidence

Six public studies support separate research questions. UCI Student Performance
covers school results, UCI Garment Productivity covers team output and OULAD
records course assessments. The Flueckiger diary tracks learning goals, Wang's
StudentLife extract covers activity and stress, and Beck records procrastination.
They cannot establish how a LifeSync user will perform. The [dataset ledger](docs/DATASETS.md)
explains access, reuse restrictions and checksums. Raw data stays outside Git.

The [notebooks](notebooks) explore missingness and build training-only
transformations. Experiments compare simple baselines, linear models,
trees, boosting, smoothing and clustering. Time splits simulate later
decisions. Disjoint participant groups test transfer to unseen people.

The table uses the original LS-06-v1 and LS-11 studies. A later
[artifact audit](docs/ML_EXPERIMENTS.md) replayed all three saved advanced
runs locally. Source data and joblib files stay outside Git and the
serving image. The daily stack mounts a small [study export](apps/api/study_weights.json)
for explicit learning-goal and coursework comparisons. See the
[adapted replay](docs/ML_EXPERIMENTS.md) for its separate evaluation.

| Offline question | Baseline or comparator | Observed later result |
| --- | --- | --- |
| On-time submission among recorded OULAD attempts | Majority Brier 0.21485 | LightGBM Brier 0.12076 and ROC-AUC 0.82289 |
| Next reported learning-goal rating | XGBoost MAE 0.73543 | Exponential smoothing MAE 0.70175 |
| Is four reports enough for personalization? | Validation improvement lower bound +0.01565 | Later lower bound −0.03119. The threshold failed confirmation. |

Lower Brier loss and mean absolute error are better. LightGBM missed 4,998
of 9,955 late cases. A model can improve average probability error while
still missing many cases that matter. [Experiment details](docs/ML_EXPERIMENTS.md)
and [model cards](docs/MODEL_CARDS.md) document splits and limitations.

The application has separate logistic and ridge candidates for commitment
completion and confirmed focus time. Only synthetic histories have exercised
their numerical predictions. See the [ML lifecycle](docs/ML_LIFECYCLE.md)
and [research reproduction guide](docs/EDA.md).

## Source availability

LifeSync is publicly viewable. New work is [all rights reserved](LICENSE).
The initial MIT release retains its original permissions. The setup and
deployment instructions are for maintainers and authorized operators. See the
[notices](NOTICE.md) for data sources, third-party dependencies, model
comparisons and artwork. Research notebooks are distributed without saved
outputs. No account records, original datasets or language model downloads
are bundled. Use fictional data for examples and reports.

Start with the [feedback guide](CONTRIBUTING.md). Report privacy or
security problems [privately](SECURITY.md).

## Privacy and release limits

Keep deployment credentials and registry write access restricted. Use a
[GitHub no-reply address](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address)
for commits on each machine. Keep real records, environment files, signing
keys, database dumps and model downloads outside the working tree.
For a portfolio walkthrough use the fictional demo and screenshots.

Personal modeling is opt-in. The server freezes decision-time inputs, separates
feedback from outcomes and keeps private parameters in PostgreSQL. Session
cookies are HTTP-only. The API derives account ownership from verified identity.
[Security design](docs/SECURITY_AND_OPERATIONS.md) and [audit evidence](docs/PHASE_12_AUDIT.md)
describe the local checks and their limits.

Before general access, verify live mail, hosted database permissions, recovery,
cross-browser accessibility, realistic load and user-facing data export and
deletion. Calendar synchronization, recurring tasks and validated personal
models remain future work. See the [requirements comparison](docs/PROJECT_REPORT.md),
[known issues](docs/KNOWN_ISSUES.md), [roadmap](ROADMAP.md), [progress](PROGRESS.md)
and [changelog](CHANGELOG.md).
