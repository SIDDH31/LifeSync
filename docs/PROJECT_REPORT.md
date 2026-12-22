# LifeSync · Technical project and completion report

**16 December 2026 · Phase 13 review**

**Scope** · Local implementation, deployment rehearsal and portfolio preparation.
No public pilot, paid service or model promotion took place.

**Phase 13.1 addendum.** The [persistent local setup](LOCAL_TESTING.md)
also exercised registration, code verification and fresh sign-in with
local Supabase Auth and a private mailbox. A saved task survived container
replacement. This is additional evidence beyond the Phase 13 snapshot below.

## Problem and contribution

A student with a lab deadline and a part-time job needs to see which work
fits the remaining hours. A task manager knows what is due. A timer records
elapsed time. Neither alone answers whether a proposed plan was feasible
or whether the commitments were kept.

LifeSync links a proposed schedule to decisions and later reviews, while
keeping those events distinct. Users can decline suggestions or record zero
confirmed minutes. That distinction supports a credible data science
question about follow-through even if someone never enables personalization.

## Implementation and design decisions

1. **Interaction.** A static Next.js client supports the daily workflow,
   keyboard-accessible dialogs, narrow layouts and dark mode. It exchanges
   same-origin requests with FastAPI. Demo records remain in memory.
2. **Consistency.** A service layer applies editing and retry policies.
   PostgreSQL enforces owner relationships and constraints. The API checks
   a session, establishes transaction-local ownership and uses a restricted
   database role. Stale versions return 412. Mutations with the same
   creation key can be retried.
3. **Planning.** Map each selected task to an optional, intact time block.
   Feasibility requires availability, deadlines, fixed commitments, work
   gaps and daily limits. Score feasible placements using priority,
   urgency, difficulty and timing preferences. A time-limited CP-SAT
   search competes against a deterministic baseline. Only reviewed
   decisions are saved. See [the formulation](LEARNING_NOTES.md).
4. **Learning.** Preserve decision-time features and later labels.
   Compare against historical averages using time-ordered windows.
   Withhold unsupported estimates and protect a user's ability to opt out.
   [The lifecycle](ML_LIFECYCLE.md) distinguishes offline research,
   synthetic software checks and evidence required for real model use.
5. **Operations.** Caddy serves the static export and proxies application
   requests to the private container. The API uses a restricted login.
   The migration command has separate credentials and an explicit run
   step. A Docker rehearsal tests the same image pair with local TLS and
   an isolated database. See [deployment and recovery](DEPLOYMENT.md).

## Requirements compared with the current product

The [original scope](PRODUCT.md) contains thirteen capability groups.
“Local” means the product path exists in the development environment.
“Partial” identifies substantive limits even within that capability.
“Gated” means the numerical path exists but lacks release evidence.

| Original capability | Status | Delivered | Unfinished or deferred |
| --- | --- | --- | --- |
| Registration and authentication | Partial | Registration, email-code adapter, profile, preferences, session rotation and logout tested with simulated provider | Live delivery, external revocation, self-service export and account deletion |
| Personal dashboard | Local | Commitments, coverage, focus time, habits, wellness, timeline and trends | Custom views and broader comparisons |
| Daily tasks | Local | Create, edit, prioritize, estimate, schedule, commit, defer, complete, reopen and delete | Recurrence, dependencies, integrations |
| Habits | Local | Daily statuses, gaps and paginated streak summaries | Custom frequencies, notifications and streak detail beyond 30+ |
| Sleep, mood and energy | Local | Optional editable check-ins | Wearables and validated personal associations |
| Focus sessions | Local | Fixed budget, start, pause, resume, stop, confirm, zero and discard | Detailed interval editing in the UI and offline sync |
| Productivity prediction | Gated | At-start ridge model estimates confirmed minutes, with reasons for abstention | Real validation and a separate planning-time forecast |
| Task completion probability | Gated | Logistic probability at explicit commitment with outcome tracking and feedback | Independent calibration and approved error and coverage thresholds |
| Behavioural patterns | Local | Focus-time associations, deferrals, habit comparisons and evidence counts | Prospective evaluation of stability and bias |
| Intelligent scheduling | Local | One-day and seven-day optimization, baseline, commitments, manual edits and replanning | Calendar sync, splitting tasks into multiple blocks and learned productive-slot models |
| Personalized recommendations | Partial | Preference rules, explanations, opt-in timing adjustments, ratings, accept and reject | Demonstrated benefit in real users |
| Weekly and monthly insights | Local | Period summaries, comparisons, charts and tables | Longer-term and seasonal analysis |
| Continuous learning | Partial | Evidence checks, weekly candidate command, drift, versioning, feedback exclusion, reset and rollback | Hosted scheduler, operator sign-off, first-party outcomes and live monitoring |

## Evaluation

**Research.** Six independent studies support separate proxy tasks. On
recorded OULAD attempts, LightGBM reduced Brier loss from 0.21485 for
the majority baseline to 0.12076. Late recall was 0.49794. This illustrates
why a strong overall metric needs a class-specific check. On daily learning
ratings, exponential smoothing achieved 0.70175 MAE compared with 0.73543
for XGBoost. The separate personalization study failed to confirm the
four-report minimum. These are historical [offline results](ML_EXPERIMENTS.md).

**Performance.** The [Phase 12 audit](PHASE_12_AUDIT.md) reduced an
eight-habit fixture from 32 individual activity reads to one paged read.
The earlier median comparison was 3,990.18 ms against 114.60 ms. It
measured that request sequence in a local test client. End-to-end mobile
performance and production throughput remain unknown.

**Release verification.** The production export generated 27 pages. The
two Linux images built and ran together on Docker Desktop. Both migration
passes applied or verified the nine scripts. The local rehearsal checked
a verified database TLS connection, an HTTPS session bootstrap, anonymous
rejection, restricted probe and documentation paths, browser navigation
under the generated content policy, structured log summaries and a fresh
database restore. The fixture contained two accounts and two tasks.
Restored sessions were cleared. A proxy address collision in the first
rehearsal was corrected by separating dynamic allocation from the reserved
proxy address. The [progress log](../PROGRESS.md) records the suite results.

### Phase 13 verification ledger

| Final local run | Passed |
| --- | ---: |
| Research and preprocessing | 31 |
| PostgreSQL | 27 |
| Backend, domain and inference | 53 |
| Supplemental isolation, performance and scheduling | 4 |
| Deployment guards and monitoring | 4 |
| Web logic and browser flows | 15 |
| HTTPS end-to-end workflows | 2 |
| **Total** | **136** |

The initial backend run failed one synthetic focus-session review. Its
response detail was lost to the output filter. The isolated test and a
full rerun passed without changing that code. The cause is unresolved
and tracked as [P13-4](KNOWN_ISSUES.md). The isolated rerun is excluded
from the total. The HTTPS test runner also printed Windows connection
reset warnings while completing both scenarios successfully.

Ruff, ESLint, TypeScript, workflow linting and production builds passed.
The frontend dependency scan and audit of the 33 Python packages in the
API image reported no known vulnerabilities. Neither scan evaluates the
base operating system. The container rehearsal and artifact replays are
separate from the test count.

**Limitations.** The restore used the same PostgreSQL cluster and roles.
The GitHub workflow was checked locally. No hosted CI execution, registry
push, managed restore or public deployment has been tested. The local
integration harness substitutes the identity provider. A private pilot
requires independent checks of provider behaviour and operational controls.

## Completion decision

The repository now supports a portfolio demonstration and a local release
rehearsal. Treat the following items as conditions before real users.

1. Approve a budget, region, provider and privacy terms. Test sign-in,
   account lifecycle, backups and deletion reconciliation in staging.
2. Exercise concurrent planning and long histories. Verify mobile hardware,
   assistive technology, incident response, log retention and recovery time.
3. Keep forecasting optional and inactive until a consented prospective
   evaluation beats the predefined baselines at adequate coverage.
4. Review [open risks](KNOWN_ISSUES.md) before any release decision.

[Demo script, interview answers and résumé bullets](PORTFOLIO.md) ·
[Technical architecture](ARCHITECTURE.md) · [Experiment log](ML_EXPERIMENTS.md)
