# Known issues

## Phase 15 · Workspace QA

The reported inactive GitHub button did not reproduce on the hosted login
or registration page. Both POSTs returned 200 and navigated toward Supabase
with GitHub selected. The check stopped at that handoff. A complete GitHub
authorization and cross-browser native select appearance remain unverified.
A due date alone intentionally does not count as a commitment.

## Phase 15 · Cloud limits

The live reading test exposed invented attribution and chapter counts.
Reading safeguards cover common English numeric references and one
verified book reference. Other titles have no catalog lookup. Check
suggested reading goals and timings against your copy before saving.

A plan's source describes the origin of a draft, including one edited before
saving. It is supplied by the client and is not an audit guarantee. No previous
turns are sent to Cloudflare. Restate needed details in each approved message.
Keep Workers on Free. Changes of session key reset the keyed daily counters.
Provider capacity can run out before the application request cap.
Earlier fallback notices did not distinguish causes. A historical HTTP
200 alone cannot identify the provider outcome. Reading rules recognize
common English book requests. The result is a starter routine. A pace
estimate assumes the specified pages remain and every day is available.
Restate the book and limits when requesting another cloud response.

## Hosted pilot

A Google sign-in reached a LifeSync profile. Returning access across
different browsers and provider combinations needs further verification.
The demo has no cloud model. Browser model support varies. Without
an available model, English rules cover a limited set of goals and questions.
Spell out unfamiliar tasks after “Steps:”. A matching word cannot prove a
draft is correct. Check effort, completion criteria and deadlines before saving.
Email codes are disabled in
the hosted build. The separate public site serves sample data only. The free environment
can sleep or pause. Capacity, recovery, retention operations and operational
alerts remain unverified. Keep records fictional. See the [runbook](DEPLOYMENT.md#free-hosted-pilot).

One local consent update returned a database 503 during the GitHub integration
test run. The error had no SQLSTATE. All 64 API tests passed on a fresh
database. The cause remains unknown. If it recurs, correlate the request ID
with database availability and connection timing without logging private data.

## Staging

The release rehearsal uses disposable PostgreSQL and local TLS. Hosted
email delivery, provider role grants, DNS, registry permissions, capacity,
backup restoration and operational alerts still require staging evidence.

## First Light · Remaining checks

See the [review](FIRST_LIGHT.md) for automated coverage. Physical phones,
screen readers, touch keyboards and frame rates on real devices still need
validation. The calendar uses explicit edit controls. Past habit statuses
are read-only in the seven-day view. Some dependencies have newer releases.
Review upgrades separately, especially packages used to load fitted models.

## Local terms and public release

The [terms](../apps/web/src/app/terms/page.tsx) cover the local edition
and demo. They have not had legal review. Before a public launch, confirm
the operator and contact details, intended regions and ages, applicable
rights, privacy disclosures and how to handle acceptance and revisions.
The registration notice does not capture a versioned acceptance record.

## Phase 14.3 · Delivery limits

The [browser checks](PLANIFY_DELIVERY.md) cover the loaded demo only.
Browser AI was unavailable in the test profiles. Physical mobile devices,
public email delivery, regional availability, concurrent inference and
hosted operating costs remain unverified.

## Phase 14.2 · 20 December 2026

- Study comparisons rely on the user's reporting order, course scope
  and seven-day deadline confirmation. They cannot verify those claims
  against a school's records. Sparse coursework matches abstain.
- The models showed small historical differences from simple baselines.
  The linear comparison is sensitive to assumptions about unavailable
  wellness inputs. Advice is exploratory and the language model can
  ignore a strategy. A separate inline tip keeps the suggestion visible.
- The daily stack needs the reviewed JSON export. A missing or changed
  export disables study comparisons. Core chat and scheduling remain
  independent of the feature.


## Phase 14.1 · 20 December 2026

- Heavy load or sleep can interrupt local checks. After allowing the
  isolated inference service time to load, the Docker check passed.
  Both HTTPS workflows also passed together on a fresh test database.

- Planify keeps the thread in page memory. Navigation or reload discards
  unsaved work. Typed messages share 2,000 characters and the summary of
  the draft and previous reply can be truncated at 1,000. A new chat
  ignores old results, though the local server may still be busy briefly.
- On battery, the local model took [about 40 to 52 seconds](ML_EXPERIMENTS.md)
  in two calls. Step names can be generic. Review the action text and edit
  the titles before saving. Cold starts can be slower.
- Ask needs the local model. Plan can use rules when the service reports
  model unavailability. A successful AI reply can still contain errors.
  Use explicit dates or simple English durations and review times. Planify
  does not estimate a user's success probability from the public studies.

## Phase 14 · 18 December 2026

- Chat uses a small local language model that can misunderstand requests.
  Dates and budgets use English patterns. The preview handles a single
  recurring time range and the next seven days. Check unusual hours,
  exceptions, time changes and dependencies manually. Sending a revision
  regenerates the draft. Browser-only chat history clears on navigation.
  The local Docker model works independently of browser AI support.

- **Research replay and personal advice.** Archived model inference passed
  but some training code hashes differ from the saved runs. See the
  [run comparison](ML_EXPERIMENTS.md). Real recommendation benefit has
  not been measured. No eligible personal outcomes were found during the
  local audit. Synthetic ML tests establish software behavior only.

- Rules match common English goals. They cannot infer project readiness from
  free text. Remove completed work and review durations before saving.
  The optional on-device model was unavailable on the test browser. A
  simulated adapter verifies parsing and fallback only.
- Roadmap dates describe a suggested order. The scheduler checks each task
  against availability and deadlines and may reorder steps. Review sequencing
  manually. The budget covers upcoming blocks for one goal. It does not track
  total effort worked. Editing the goal brief or replacing a deleted link
  after saving is still unsupported. Task edits remain available.

## Phase 14 · 16 December 2026

- **Timer display.** The original display subtracted the current time
  from the deadline even while paused. It now subtracts only recorded work
  from the original budget. A paused session still ends at its fixed cutoff.
  The counter can have unused minutes at that point.
- **Personal forecasts.** The daily installation has no approved personal
  model by default. Suggestions are available immediately. Real ML values
  still require consent, eligible data and a reviewed model. Test fixtures
  stay in disposable databases. Saved history counts are not a release gate.
- **Coverage.** Responsive checks use Chrome. Physical mobile devices,
  screen readers, Safari and Firefox remain unverified.

## Phase 13.1 · 16 December 2026

- **Embedded browser certificate warning.** ChatGPT's in-app browser
  returned `ERR_CERT_AUTHORITY_INVALID`. Desktop Chrome opened registration
  with normal validation. Paste the [local address](LOCAL_TESTING.md)
  into desktop Chrome. No extra trust or exception is needed on the tested PC.

- **Single trusted operator. High risk if shared.** [Local sign-in](LOCAL_TESTING.md)
  uses a Docker-only mailbox. Anyone controlling Docker can retrieve codes.
  Keep it off public networks and shared devices.
- **Manual recovery.** Paired backups are unencrypted and sequential. Pause
  writes during backup. Off-device recovery, role restoration and revocation
  after machine loss remain unverified. Protect the settings and archives.
- **Local prerequisites.** Docker needs port 8443 and an unused
  `172.29.134.0/24` range. Renewing the localhost certificate requires
  updating trust for the current Windows account.
- **Test timing.** A release browser process exceeded the 80-second limit
  when checks ran concurrently. The same rehearsal passed in isolation.
  Run the browser suites sequentially on resource-constrained systems. Windows also reported
  connection resets on socket cleanup during the two passing HTTPS tests.

## Phase 13 · 16 December 2026

The [technical report](PROJECT_REPORT.md) compares the original scope
with local functionality. [The deployment guide](DEPLOYMENT.md) records
the proposed hosts and recovery procedure.

| ID | Severity and status | Evidence and next action |
| --- | --- | --- |
| P13-1 · Container network collision | Medium, resolved locally | Docker allocated the reserved proxy address to a dynamic container. Restricting dynamic addresses to the upper half of the subnet fixed startup. Rehearsal then passed. Check for host subnet conflicts before deployment. |
| P13-2 · Remote delivery | Medium, pending | The workflow passed local static validation. A real Actions runner, package permissions, registry visibility, image publication and rollout remain untested. Review billing and permissions before dispatch. |
| P13-3 · Recovery and availability | High before pilot | The local restore reused the cluster roles and cleared restored sessions. Hosted backup encryption, provider identity reconciliation, deletion replay, failover and recovery objectives remain open. A single VM would be a single failure point. |
| P13-4 · Focus review | Medium, monitor | The initial full API run failed a synthetic low-confidence session review. The isolated test and a full 53-test rerun passed without a code change. The first run's log filter discarded the response details. The cause remains unknown. Keep sanitized failure output and investigate any recurrence before a pilot. |

R12-1 through R12-5 remain release considerations. Local browser tests
and a simulated provider do not establish live account security or model
accuracy. No hosting, spending or production use has been authorized.

## Phase 12 · 15 December 2026

[P12-1 through P12-8](PHASE_12_AUDIT.md) were resolved locally. The report
lists severity, cause, change, test evidence and limitations for each.
That release used API 1.4.0 with database revision 009. The Goals
release requires 1.5.0 and revision 010.

| Open risk | Severity | What the review established | Remaining work |
| --- | --- | --- | --- |
| R12-1 · Hosted identity and infrastructure | High before pilot | HTTPS and database isolation passed locally using a simulated provider. No deployed edge or managed service was available for verification. | Test actual email, refresh and revocation, proxy trust, static content security policy, managed roles, secrets rotation, restore and deletion replay on approved staging infrastructure. |
| R12-2 · Personal forecast evidence | High before release | Synthetic estimates reproduced and the diary threshold failed later confirmation. Public labels cannot establish individual accuracy. | Obtain consented first-party outcomes, agree on coverage and quality criteria, evaluate a fresh holdout and review promotion independently. |
| R12-3 · Operational capacity | Medium | Four concurrent accounts, 50-task plans and local latency checks passed. A connection opens per request and other collections still load across pages. | Profile longer histories, concurrency, resource limits, timeouts and slow networks before sizing a hosted service. |
| R12-4 · Legacy Python environment | Medium | The replacement analysis environment passed dependency checks. The old environment inherited flagged packages from shared Anaconda. | Use a fresh, isolated environment with the [updated requirements](../requirements-advanced.txt). Shared installations were left unchanged. Repeat advisory checks at release. |
| R12-5 · Browser coverage | Medium | Local responsive layouts and keyboard flows passed. Simulated widths cannot represent every device. | Test Safari, Firefox, real mobile hardware and assistive technology. |

## Phase 11 audit findings resolved locally · 15 December 2026

See the [audit follow-up and regression tests](PHASE_11_AUDIT.md).

| ID | Original severity | Verified correction |
| --- | --- | --- |
| P11-1 | Blocking | Both decision and issue timestamps must fall in the current adaptive interval. Pre-opt-in and renewed-consent tests preserve the commitment cutoff. |
| P11-2 | Blocking | Forecast staging and recovery use continuous forecast permission. Toggles, rollback, withdrawal, rules fallback and an existing-database upgrade passed. |
| P11-3 | Medium | Retained review totals survive unrelated deletion while opt-out and reset continue to hide old history. |
| P11-4 | Low | Constant and near-equal focus histories produce zero comparisons. A distinct pattern still passes the evidence checks. |

## Phase 11 boundaries · 15 December 2026

- Apply migration 009 before using the new API. Earlier preview proofs
  need regeneration. Local tests used disposable databases only.
- A joint proposal with a feasible personalized bonus remains excluded
  from timing feedback because placements compete. This can reduce sample
  size. Measure coverage and long-history load before a pilot.

- The diary result is specific to an educational proxy and frequent
  reporters. Four earlier reports did not reliably establish a transferable
  minimum. No empirical minimum for serving a LifeSync model or estimate
  of real-world benefit is available.
- The timing checks use repeated, self-selected days. Their sign screens
  can miss small effects or flag chance patterns. Seasonal routines, travel,
  missing outcomes and unlinked work limit inference. Users can compare
  neutral suggestions and turn adaptation off. This is not a randomized trial.
- Drift checks cover timing, duration and missing duration. They can miss
  changes to the relationship between inputs and outcomes. Inspect coverage
  and errors in reports. Rollback and approval remain operator decisions.
- The weekly command has been tested on a disposable database. Provisioning
  a production scheduler, signed-off criteria, real-user evaluation and
  load testing are pending. No hosted jobs or new personal models are active.
- Reset preserves account identity, definitions, current task state,
  open commitments, live or future bookings and consent history. Full
  provider deletion and backup recovery are separate release work.

## Phase 10 boundaries · 15 December 2026

- Plan up to 50 tasks for one or seven days. Each task has one intact
  block. Enter availability and busy events manually. External calendar
  synchronization, recurring rules, travel time and task dependencies
  remain outside the implemented scope.
- CP-SAT has a one-second search budget, independent of request overhead.
  A 50-task synthetic week used the priority fallback in a local check.
  Under load, bounded search can miss better schedules. The UI reports
  fallback or best-found status. Multi-user load testing is pending.
- Difficulty groups approximate switching. The daily cap counts scheduled
  blocks, excluding meetings and unscheduled work. A gap separates tasks
  but does not guarantee a break free of meetings. New busy time or loss of
  availability flags a conflict. Changes to preferences and task details
  do not retroactively move reservations. Release and replan explicitly.
- Historical patterns may reflect self-selection. Phase 11 replaces the
  three-observation threshold. Soft weights need real-world evaluation. No model has
  been validated to predict an individual's benefit from changing slots.
  Synthetic scheduling tests measure feasibility and the chosen objective.

## Phase 9 boundaries · 14 December 2026

- No consented first-party evaluation set, agreed pilot tolerances or
  approved personal revision is available. [Local verification](ML_EXPERIMENTS.md)
  uses synthetic data. Public research labels are incompatible. Personal
  forecast accuracy, subgroup reliability and user benefit remain unknown.
- Band-level errors are coarse. They may hide changes in task mix or timing.
  The private fitter supports fixed temporal folds. An independently reviewed
  holdout, live monitoring, automated scheduling of jobs and deployment
  load tests remain open. Phase 11 added local drift checks.
  No calibration or uncertainty interval for an
  individual is claimed.
- Historical estimates are hidden when their revision becomes inactive.
  Corrected source records can clear an entire model history by design.
  Users still need a tested hosted data lifecycle before a real pilot.

## Phase 8 boundaries · 14 December 2026

- The static preview has no mail or database service. Real accounts require
  the HTTPS deployment described in the [web guide](FRONTEND.md). Live
  Supabase delivery, mobile hardware, Safari, Firefox and a full
  assistive-technology audit remain unverified.
- Phase 12 replaced individual streak reads with paged habit summaries.
  The streak display stops at 30+ consecutive days. Long lists and many
  habits need further profiling before a pilot. Timer reviews support the recorded
  intervals, zero and discard. Editing individual intervals is future work.
- Phase 10 adds saved blocks for authenticated users. Validated personal
  forecasts and account export and erasure screens remain pending.

## Phase 7 integration limits · 14 December 2026

- Authentication tests substitute Supabase HTTP responses. Live OTP mail,
  project settings, managed roles, TLS termination, provider revocation and
  recovery remain unverified. No real pilot or frontend was launched.
  Local logout invalidates the session even if both provider calls fail.
  A durable revocation retry and regular cleanup job remain operational work.
- The server opens a connection per request. Hosted load tests and database
  sizing are pending. Phase 11 updated the test transport to httpx2.
- Phase 10 adds explicit plan approval. Both personal forecasts lack approved models.
  The numeric estimate in the integration suite is a private test fixture.
  No HTTP account deletion or export workflow has been enabled.

## Phase 6 evidence limits · 14 December 2026

The main test periods were reused by request. The reserved check evaluates
only three fixed models on one additional intake of the same study.
Late-submission detection varies sharply by course, prediction intervals
are wide and sequence histories are short. The [model cards](MODEL_CARDS.md)
record the evidence and release decision. Local inference timings exclude
feature retrieval and generation. Fresh first-party evaluation remains open.

## Phase 5 limitations · 14 December 2026

The [research benchmarks](ML_EXPERIMENTS.md) have no direct LifeSync labels.
The submission sample excludes non-submitters. Class frequency changes between
cohorts and the selected forest's probability calibration needs further study.
Diary clusters vary across time. These models are unsuitable for serving.
New model comparisons need a fresh evaluation period.

## Phase 4.1 audit register · Resolved 14 December 2026

The following local PostgreSQL defects are covered by
[migration 004](../db/migrations/004_integrity.sql) and the
[database regression suite](../db/test_database.py).

| ID | Severity | Reproduction and impact before the fix | Corrected behavior |
| --- | --- | --- | --- |
| A01 | High | Repeating a review or answer removed the owner's snapshots | Equivalent confirmations preserve the epoch, timestamps and history |
| A02 | High | A forecast suggestion without a prediction survived withdrawal | Require an issued estimate and cascade withdrawal, preserving independent rule suggestions |
| A03 | High | The API could insert a forecast after a pause | Require the initial decision transaction and untouched session |
| A04 | Medium | Backdating an archive let retention delete today's habit log | Serialize log writes with archive edits and reject conflicts |
| A05 | Medium | Infinite deadlines produced infinite feature values | Reject both signs of infinity and nonfinite derived slack |
| A06 | Medium | Open-day completion appeared unresolved in the final totals | Query `commitment_progress` for provisional states, preserving finalized labels separately |

## Phase 4 boundaries

- Verified on local PostgreSQL 17.12. Managed role permissions, Supabase
  identity matching, session revocation and backup deletion need integration
  tests before any pilot. A trusted service must supply the correct subject.
- Retention runs on invocation. A production worker still needs to schedule
  it per account and report failures. Deleting ML-relevant history clears
  the account's snapshots and models. Frequent pruning may prevent sufficient
  history accumulating for personalization.
- The JSON export aggregates one account in memory. Load-test large histories
  before choosing delivery limits. Phase 7 added HTTP retry controls.
  Web screens and the design risks below remain relevant.

## Phase 1 risk register

| ID | Risk and impact | Mitigation and evidence needed | Review point |
| --- | --- | --- | --- |
| R01 | Too much daily entry discourages use and biases the history. | Keep check-ins optional, reuse task context and observe logging burden in a consented pilot. | MVP usability |
| R02 | Timers capture elapsed time even after attention shifts. | Require review, allow trimming and zero, report pending sessions. Test unattended cutoff. | Phase 4 |
| R03 | Clock transitions, retries or simultaneous edits double-count activity. | Server clock, named zones, half-open intervals, idempotency, transaction locks and version checks. Exercise midnight and repeated-hour cases. | Phase 4 |
| R04 | A missing owner filter, leaked credential or shared cache exposes private history. | Least-privilege roles, RLS, no shared caching, redaction, token rotation and cross-user integration tests. | Before pilot |
| R05 | Deletion races an in-flight job or a backup restore. | Epoch checks, restricted purge ledger, retryable deletion and isolated restore drills. | Before pilot and model serving |
| R06 | Sparse personal history or one outcome class prevents reliable learning. | Preserve manual workflows, audit distinct days and class balance, show no estimate when unsupported. | Phases 5–6 |
| R07 | Selective confirmation, repeated tasks and changing routines inflate apparent performance. | Show coverage and bounds, use time-ordered validation and compare errors by context and task. | Phases 5–6 |
| R08 | Future information leaks through edited records or preprocessing. | Immutable decision inputs, time-aware joins, fold-local preprocessing and parity tests. | Phase 6 |
| R09 | Suggestions change behaviour and reinforce earlier preferences. | Keep user control, log suggestion and actual choice separately, study unplaced tasks, avoid causal claims. | Phase 7 |
| R10 | Limited search misses feasible schedules or inputs change during review. | Preserve fixed blocks, explain unscheduled work, revalidate at commit and compare small cases with exhaustive layouts. | Phase 10 |
| R11 | Managed email, database limits, job hosting or backup costs exceed the pilot budget. | Verify SMTP delivery, connection capacity, region, provider terms, cost and recovery objectives before provisioning. | Before deployment |
| R12 | A lost mailbox blocks sign-in. Sensitive wellness entries may increase privacy obligations. | Review identity recovery, eligible users and retention before rollout. Avoid unverified manual ownership transfers. | Before pilot |

**Current dependency.** Remaining [MVP decisions](DECISIONS.md)
require confirmation before web application work. The [Phase 2 catalog](DATASET_CATALOG.md)
records source-specific limitations. The [Phase 2.1 register](DATASETS.md)
documents sparse energy ratings, incomplete deadline coverage and the
noncommercial terms for the Beck and StudentLife harmonized releases.
First-party evidence is still required for personal focus and commitment forecasts.

## Phase 3 data limitations

The [EDA report](EDA.md) documents ambiguous repeated clicks, negative sensor
durations and missing last-day diary outcomes. The controls exclude click
features, mask invalid durations and drop missing labels. Source receipt
times are unknown. Historical experiments assume timely reporting, so live
evaluation still needs server timestamps. The deadline sample only covers
observed attempts. Review enrollment eligibility before a completion study.

## How to record an issue

- Give it a stable ID, short title, date, affected phase, severity, and status.
- Describe the impact, relevant environment, and steps to reproduce.
- Separate expected behavior from observed behavior. Remove personal data
  and credentials from supporting evidence.
- Document any workaround, next action, and related tests or decisions.
- When resolved, record the fix, verification result, and closure date.
  Link any remaining phase blockers from [PROGRESS.md](../PROGRESS.md).
