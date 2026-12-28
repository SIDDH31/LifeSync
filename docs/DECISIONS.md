# Decision log

## Phase 15 · 22 December 2026 · Approved free pilot

The owner approved an optional Cloudflare boundary. Only the newly approved
message goes to Workers AI. Previous chat, raw study history, identity and
workspace records stay out of provider requests. Keep paid plans disabled.
Prior local-only guidance applies whenever this option is off.

Use at most one provider call per approved message with a 2,048-token
generation budget. Keep strict output limits and reject unfinished replies.
Log only a coarse failure category for fallback diagnostics. A reading
routine can be generated on the device without another provider call.

On 28 December the owner approved a limited Workers AI token, private
backend configuration and fictional test prompts. Use the existing
PostgreSQL throttle table for cross-process daily limits. Migration 011
extends the goal source constraint so cloud drafts retain their origin.

## 22 December 2026 · Hosted sign-in and Planify

The owner approved free Google sign-in through Supabase and skipped Apple.
Keep GitHub for existing users. Preserve the existing hosted privacy boundary
for Ask and Plan. Do not send chat to a remote model or install weights on
a visitor’s device. Use an existing browser model where available, provide
labeled guidance for supported goals and request details for unfamiliar ones.
Keep the separate public-data study comparisons out of general goal planning.
This limits open-ended chat on unsupported devices while keeping hosting free.

Use this log to distinguish approved choices from ideas under discussion.
Record the date, context, options, trade-offs, outcome, and who approved
each major decision. When a choice changes, link the new entry to the old
one so readers can follow the reasoning.

## D001 — Phase boundaries and review

**Accepted on 2026-12-11 by project owner instruction.**

LifeSync is both a product and a learning project. The owner wants time to
understand and review technical decisions. Work proceeds in separate phases
with explicit approval before each transition and before major architectural
changes. Phase 0 is limited to repository setup and documentation.

This adds review points and gives the owner control over scope and design.
The [roadmap](../ROADMAP.md) proposes future work. The
[progress log](../PROGRESS.md) records actual work and approvals.

## D002 — Evidence for productivity predictions

**Accepted on 2026-12-11 by project owner instruction.**

Predictive functionality must include actual machine learning. A solution
based solely on calls to an LLM API would leave the project's learning
objective unmet. Dataset provenance, reproducible evaluations, and honest
reporting of unsuccessful experiments are part of the work. No particular
production algorithm or API has been approved.

## Phase 1 review — 2026-12-11

These were proposals at the time of Phase 1. D011 records later authorization
for the measurement and PostgreSQL components of D004, D006 and D007.
The full MVP scope, hosting, production models and deployment remain open.

| ID | Proposed decision | Alternatives considered and consequences |
| --- | --- | --- |
| D003 | [MVP scope](PRODUCT.md) covers day planning, a small set of trackers, weekly review and a gated personal focus experiment. | Requiring two validated models before first use leaves no way to collect outcomes. Task probabilities, monthly insights and automated updating move to V2. |
| D004 | [Measure](MEASUREMENT.md) confirmed focus minutes, commitment follow-through and observation coverage separately. | A weighted score needs unproven value judgments. Task count favours small tasks. Time alone overlooks completion and quality. This design requires explicit review. |
| D005 | [One static Next.js client and modular FastAPI backend](ARCHITECTURE.md), with TypeScript, Tailwind, selected shadcn/ui components and Recharts. | A single TypeScript backend reduces tooling but splits ML integration later. Microservices add deployment and network failure modes. Static hosting limits request-time rendering. |
| D006 | [Supabase-hosted PostgreSQL](DATA_AND_API.md), server-mediated email codes, private SQL and owner policies. | A browser data client reduces API code but distributes authorization and workflow logic. Server sessions require secure token rotation and CSRF controls. Managed identity creates a provider dependency. |
| D007 | [Personal ML](ML_EXPERIMENTS.md) uses opt-in decision snapshots, scikit-learn baselines and reviewed batch promotion. | Pooling could help cold start but adds consent and retention complexity. XGBoost and PyTorch need evidence of benefit. Some users may never have enough observations. |
| D008 | Propose editable blocks using a deterministic greedy planner and explicit constraints. | Exact optimization may improve packing but requires a defensible objective. Greedy choices may leave work unplaced. Always surface the reason. |
| D009 | [Deploy](SECURITY_AND_OPERATIONS.md) under one origin with private scheduled commands, independent rollback and separate environments. | Multiple independently hosted APIs add operational overhead. The host must support routing, private jobs and secure secrets. |

## D010 — Phase 2 dataset boundary · 2026-12-11

The owner assigned Phase 2 to dataset research and acquisition and referred
to the architecture as approved. Use it as the research baseline. The owner
explicitly approved local downloads of UCI Student Performance and Garment
Productivity only. No further downloads, model training or application work
are authorized by this phase. Keep the two archives separate.

## D011 — Database and personal data collection · 2026-12-14

The owner authorized Phase 4 using the approved architecture. Implemented
the PostgreSQL layer with ordered SQL migrations and a small Psycopg runner.
The [physical design](DATABASE.md) uses the verified subject as the owner key.
SQL functions collect point-in-time inputs and derive training rows on demand,
keeping one source of truth for corrections and withdrawal. Personal ML is
off by default. Invalidating all snapshots for a changed source favors privacy
over retaining usable samples. No production host or real-data policy was chosen.

## D012 — Audit repairs and offline baselines · 2026-12-14

The owner explicitly requested audit fixes and assigned Phase 5 to baseline
ML. Migration 004 implements the six corrections. The [experiment log](ML_EXPERIMENTS.md)
records the permitted public proxy tasks and reasons for withholding personal
predictions. The authorized offline use of scikit-learn extends D007 for
research. It does not select production models. The roadmap keeps application
integration and descriptive analytics as proposals.

## D013 — Advanced ML and evaluation · 2026-12-14

The owner explicitly assigned Phase 6 to advanced ML evaluation. Phases
5.1 and 5.2 remain proposals. Personal model validation remains a future
milestone subject to permission and data availability. This supersedes the
older Phase 6 roadmap label.

- Reuse LS-05 splits for comparison. Separate them from an additional
  2014B transfer check and participant-held-out diary analysis. Earlier
  test results are already known. Record the limits in the [experiment log](ML_EXPERIMENTS.md).
- Use optional XGBoost for each supervised experiment and LightGBM only
  for the largest table to test a leaf-wise growth strategy. The 57,957
  development attempts allow a meaningful comparison. Keep the smaller
  regressions focused on boosting versus simple temporal methods. Native
  TreeSHAP avoids a separate explanation dependency.
- Use one local versioned directory per run with JSON metrics, code and
  data hashes, model checksums and environment details. MLflow would add
  another store and operational work for a single local researcher. Revisit
  if concurrent runs or shared experiment discovery become necessary.
- [Model cards](MODEL_CARDS.md) recommend retaining the OULAD forest and
  compact tree, garment linear regression and diary smoothing for research.
  Limited sequence coverage and modest cluster stability support deferring
  LSTM/GRU and user segmentation. No personal model is approved for release.

## D014 — Backend development · 2026-12-14

The owner assigned Phase 7 to the FastAPI backend, superseding the tentative
schedule milestone. This authorizes the server portions of D005 and D006,
including both forecast reads and monthly insights. It leaves the web client,
real pilot, hosted deployment and production model approval open.

- Keep one Python service with synchronous Psycopg transactions. This reuses
  the tested SQL commands and avoids another ORM, identity store or worker.
  Opening connections on demand costs time. Measure under realistic load
  before deciding on a pool. Use a restricted runtime login.
- Use server-mediated email OTP. The provider supplies the verified subject.
  The browser holds an opaque cookie. Encrypted server-side credentials allow
  refresh without exposing provider tokens to client scripts. See the
  [security plan](SECURITY_AND_OPERATIONS.md) for operational dependencies.
- Implement D008 as a read-only daily preview. Availability is explicit,
  busy time includes user-blocked periods and active focus, and the request
  selects the tasks. Booking, editing and approval workflows need separate
  scope. Expose forecasts only where prior consent and an eligible issued
  estimate exist. D013 still rules out serving the public benchmarks.

## D015 — Frontend and UI/UX development · 2026-12-14

The owner authorized the frontend portion of D005 for Phase 8. This
supersedes the tentative release readiness milestone. Keep one static
Next.js App Router export. Tailwind, locally maintained shadcn/ui components
and CSS variables share typography, spacing, semantic colours and focus
styles. Recharts is loaded on demand. Keep all private records and the
CSRF value in memory. Persist only the browser theme preference.

An explicit demo route makes the workflow usable while hosted authentication
is pending. [Demo records](../apps/web/src/lib/demo.ts) are fictional,
short-lived and isolated from application requests. A forecast is visible only
if the API returns an available value. Display planning previews separately.
No hosting, model promotion or additional service was approved.

## D016 — Machine learning integration · 14 December 2026

The owner authorized Phase 9 for the API and frontend. Implement the D007
personal modeling path for both targets inside the existing FastAPI process
and PostgreSQL boundary. D013's release decision stands. A model for course
submission timing would answer a different question from a personal promise.

- Use the proposed Ridge and logistic candidates to exercise the integration
  in isolated tests. The private fitter emits a pending, versioned parameter
  record. A restricted operator can switch active revisions atomically.
  No public route trains a model or authorizes promotion.
- Read the eligible artifact inside the decision transaction. This adds a
  database round trip and avoids reusing a stale account cache after withdrawal.
  The API uses bounded JSON and arithmetic. Scikit-learn is a test and
  fitting dependency only.
- Show descriptive start-hour patterns, rules and personal estimates under
  separate labels. Save optional helpfulness ratings separately from labels.
  User-selected times cannot establish what would have happened at another hour.
- No approval for a real pilot, numeric release criteria, production candidate
  or automatic retraining is implied. See [model cards](MODEL_CARDS.md).

## D017 — Intelligent scheduling · 15 December 2026

The owner authorized Phase 10 including daily and weekly optimization,
comparison with priority first, edits and explicit approval. This supersedes
D008's greedy-only proposal for authenticated planning.

- Use OR-Tools CP-SAT in FastAPI. Optional intervals and disjoint start
  ranges make packing and daily load constraints explicit. Greedy first
  fit is simpler and cheaper but can strand long tasks. Keep it as the
  comparator and fallback under a one-second search limit.
- The Python wheel adds compiled code and dependencies including NumPy,
  pandas and protobuf. This increases installation size. It requires no
  separate worker, hosted solver, calendar credentials or data transfer.
- Preserve existing recommendation and feedback ownership. Sign proposals,
  recheck the full batch on acceptance, and require an explicit release
  before moving saved time. Retain hard deadlines even when this leaves
  work unscheduled. Keep manual busy windows as the calendar input.
- Use resolved personal history and eligible issued risks as optional soft
  signals. A model for choosing between hypothetical start times remains
  unvalidated. Weights are documented design defaults pending pilot evidence.

## D018 — Personalization and continuous learning · 15 December 2026

The owner authorized Phase 11. Keep the existing API, database and private
trainer boundary. No new service, model family, data transfer or hosted
schedule is required.

- Require separate prospective opt-in for learning from routine and
  recommendation data. Existing forecasting permission alone stays narrower.
  Rules, hard constraints and user choices always apply. A reset retains
  active commitments and current state while clearing past behavioral logs.
- Replace the Phase 10 three-observation heuristic with [walk-forward
  comparisons](LEARNING_NOTES.md). Bound the influence of feedback, keep
  the original choice through release and exclude feedback on adaptive
  suggestions from future ranking. No extra workload is rewarded for
  positive ratings. Keep tracking available at cold start.
- Recompute reversible statistics when inputs change. Use lightweight
  weekly candidates, a diagnostic calibration comparison and explicit
  promotion review. Unstable diary clusters, incompatible public targets
  and an unreplicated prefix threshold do not justify user archetypes,
  pooled forecasts, online weight updates or complex per-person training.
- Policy thresholds for real prediction releases remain unapproved.
  The [research comparison](ML_EXPERIMENTS.md) cannot authorize them.

### D018 initial audit · 15 December 2026

The initial review withheld sign-off.
The [audit](PHASE_11_AUDIT.md) found that one planning input lacks the
adaptive start check, while model activation uses the latest consent
change even under a continuous forecast grant. An adaptive toggle must
neither authorize earlier inputs for planning nor silently disable recovery
of otherwise eligible forecast versions. Test these boundaries together.
The corrective pass below addresses those findings. No pilot, new model
or next phase has been approved.

### D018 corrective pass · 15 December 2026

The owner requested resolution of the audit findings. Preserve the
existing service boundaries and migration history. Use [009](DATABASE.md)
to derive the forecast and adaptive intervals independently. Separate
retained review totals from eligibility for training. Continue to exclude
jointly optimized batches when any feasible option received a personal
bonus. Sign that fact at preview time so it cannot be changed on submission.
Use stable sums and numerical ties in evidence replay. Keep model releases
subject to independent review. The private test environment includes
`httpx2` for Starlette's supported test transport. The production provider
continues to use the existing HTTP client.

## D019 — Local audit corrections · 15 December 2026

**Implemented within the owner-authorized Phase 12 review.** Preserve the
existing stack, roles, schema and deployment boundary. Use a paginated
read for habit activity and keep conditional writes per log. Enforce the
HTTPS and request-size contract in the API as well as at the planned edge.
Use elapsed UTC time for durations and the same strict time boundary for
offline eligibility and serving. Preserve historical research artifacts
with scoped fingerprint checks for the original tied OULAD rows. Keep
research dependencies isolated. The [audit](PHASE_12_AUDIT.md) records
the trade-offs, measured results and pending release checks.

## D020 — Deployment preparation · 16 December 2026

**Authorized scope.** The owner requested local release preparation,
comparison and portfolio material. No approval to spend money or release
a real service was given. The [hosting estimates](DEPLOYMENT.md) remain
proposals. A free static portfolio can demonstrate sample workflows while
a persistent service needs a database, identity service and operational owner.

**Local implementation.** Docker Compose packages the existing HTTPS edge
and private API. Caddy handles static delivery, same-origin proxying and
certificates. This avoids a second application origin and preserves cookie
and CSRF rules. A fixed proxy address requires reserving a separate pool
for dynamically assigned addresses. A single host cannot provide failover.
Use one-off migrations, an isolated login and the existing database-backed
model format. Publishing is manual and separate from rollout. No new
application service, training job or data movement to a provider is enabled.

## D021 — Persistent local use · 16 December 2026

The owner authorized Docker and PostgreSQL for personal testing in
Antigravity IDE and explicitly approved trusting only the LifeSync localhost
certificate in their current Windows account. The separate daily Compose
project reuses the release images with a local build flag for sign-in copy.
Local Supabase Auth and Mailpit exercise the existing code flow without
provider credentials or outgoing mail. This assumes one trusted computer
owner. Anyone controlling Docker can access codes. Keep this mode private.

A named external volume survives container replacement. Independently
generated credentials and backup files live outside the checkout. Migrations
are replayable. No development seed, hosted job or external identity
service is enabled. See [local testing](LOCAL_TESTING.md).

## D022 — Story and daily feedback · 16 December 2026

Owner approved Phase 14. Preserve the draft's examples and landscape,
consolidate the landing experience into the Next.js route and use native
sticky positioning, animation frames and intersection observation. Keep
nonessential motion optional. Preserve the original prediction horizon.
Read the stored forecast when showing a past decision. Never backfill an
estimate with information that arrived later. Show rule-based suggestions
even when consent is off or a model is unavailable.

## D023 — Goal coaching · 16 December 2026

Approved direction, implemented locally on 18 December. Use editable milestones for
goal decomposition, rules for immediate guidance, the existing scheduler
for feasibility and validated personal estimates when available. A language
model may propose steps for review. Provider selection, external data
sharing and spending remain undecided. A missed task should trigger a
replanning suggestion and never silently change an accepted plan.

Keep the reviewed brief and ordered links in PostgreSQL. Reuse task events
for progress and the planner for user-approved bookings. Drafts stay in
memory until saved. Offer the [browser Prompt API](https://developer.chrome.com/docs/ai/prompt-api)
only when already available and explicitly selected. Keep the core journey
usable with deterministic templates, including when personalization is off.
Treat model text as untrusted suggestions. No model can execute a task.

## D024 · Local chat · 18 December 2026

The owner approved a free local model download and runtime for natural
language planning. Use Qwen2.5 1.5B Instruct in the daily Docker stack only.
Send the typed thread to the local model, validate structured output and
keep decisions user-controlled. No private goals in starter text or sample
plans. No cloud AI or public benchmark transfer was authorized.

## D025 · Planify as the signed-in home · 19 December 2026

The owner approved Phase 14.1. Keep the existing recommendations URL for
bookmarks and make it a single conversation. Plan returns an editable
outline, Ask returns text. Switching modes keeps the current draft. Habit
prompts belong in Habits and forecast status in Weekly reports. Scheduling
and goal writes keep their separate confirmations.

Reuse D024's local model. Send typed messages, a compact draft summary
and the last reply for context. Store the thread only in page memory.
This sacrifices cross-device history and long conversations in exchange
for fewer sensitive records. No new database tables, dependencies, external
services or training data. Using personal prediction outputs in chat and
choosing a worldwide hosting approach require separate approval.

## D026 · Public study comparisons in Planify · 20 December 2026

The owner authorized Phase 14.2 to connect existing public-data models
to Planify. This narrows the earlier offline-only decision for local
one-message learning and coursework comparisons. The existing API accepts
an optional, explicit attachment. It reads a small, digest-checked model
export. The research environment retains all joblib loading and raw data.
No service, dependency, database table or cloud inference was added.

Use the diary smoother with a regression disagreement check and a table
of decision tree averages for matching coursework. The
[replay](ML_EXPERIMENTS.md) showed only modest gains. A fixed rule maps a
comparison to an optional strategy. The local language model gets the
strategy and the usual chat content. A reply also explains the comparison
when the model server is down. The user still controls task creation.
Garment team output, diary clusters and the other unrelated or unsupported
targets stay offline. Production, personal scoring and continuous training
remain separate decisions.

## D027 · Worldwide delivery proposal · 20 December 2026

The owner authorized Phase 14.3 and deferred frontend redesign. The
[feasibility study](PLANIFY_DELIVERY.md) recommends rule-based access on
all supported devices, optional already-installed device AI, and private
Docker for full local Qwen. Browser AI in Planify remains proposed.
A sample-only portfolio is the lowest-cost first release. Hosted accounts
add email, database and operational obligations. No provider selection,
deployment, billing, third-party chat processing or architectural change
was approved.

## D028 · First Light interface · 20 December 2026

The owner authorized a complete frontend redesign and project review.
Keep the static export, local fonts, current routes and authenticated
services. Use CSS and requestAnimationFrame with reduced-motion fallbacks.
The short Study label stays. Inference origin is reported from the actual
reply since there is no live model readiness endpoint for the browser.
Keep one 6–10 digit input and explicit schedule approval. Separate
onboarding consent writes from the profile submit to preserve the API
contract. No new application dependency or remote service was added.

## D029 · Open source and deployment boundaries

The initial release at `e9b6b59` was distributed under the MIT license. Operational
configuration, local research outputs and personal records remain outside
the repository. See [third-party notices](../NOTICE.md) for exclusions.

Release Compose requires explicit images. The operator verifies digests,
database identity, TLS settings and container boundaries before rollout.
Only the disposable rehearsal supplies local image tags by default.
No new hosting service, public endpoint or paid resource was authorized.

## D030 · Public viewing · 22 December 2026

The owner reserved rights to new work and retained public GitHub viewing.
Previously distributed MIT material retains its grant. Keep the private
development history separate. No paid service or overage was authorized.

## Decisions still needed

On 14 December 2026 the owner authorized Phase 2.1 additional acquisition.
This extends D010 for educational research to OULAD and the openESM
releases of Flueckiger, Wang (StudentLife) and Beck. The Phase 2.1
selection and reuse conditions are recorded in the [dataset register](DATASETS.md).

1. Confirm remaining MVP and service choices before hosted integration
   and release testing.
2. Before hosting personal data, agree on region, cost, hosting and mail
   providers, retention and recovery limits, pilot eligibility and consent.
3. Before exposing any model, register a real dataset and predeclare useful
   error, calibration and coverage criteria for the intended decisions.

## D031 · Free hosted pilot

The owner chose Singapore for the app and Mumbai for the database, with
no paid resources. Use one Render web service and Supabase Free. Keep
deployments manual, credentials outside Git and the language model local.
The free tiers constrain email, memory and availability. Wider access
depends on verified mail, operational checks and a privacy review.

## D032 · Hosted GitHub access and public frontend

The owner selected GitHub through Supabase after default email proved
unsuitable and approved separate hosting where beneficial. Put the public
export on the free static CDN and retain the signed-in client and API at
one origin. This avoids asking unrelated websites to share cookies and
keeps the demo usable during backend sleep. Sign-in still needs the web
service. No new paid services, database schema or authentication libraries.
