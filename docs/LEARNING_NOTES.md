# Learning notes

## Testing responsive layouts

A page can pass a horizontal overflow check even if almost all of it is
empty. Hiding the sidebar left the first grid track at 190 pixels. Grid
auto-placement put the main content in that track. Resize across the same
breakpoint used by the drawer and assert the actual width of the content
as well as sidebar visibility. Test navigation while the drawer is open.

## Grounding a reading plan

The first live check returned a plausible but wrong author. A valid JSON
object alone cannot establish a fact. When the title and an author or
publisher clue match, Planify gives the model a small verified reference
from [Chip Huyen’s book resources](https://github.com/chiphuyen/aie-book).
The source identifies the author, publisher and themes. The model still
generates the exercises. The API checks common numeric page and chapter
references against the question and formats the sessions for Ask. Plan
keeps the same structure editable. No runtime search or extra call is needed.

## When a chat request succeeds but the answer fails

A successful HTTP request only tells us that LifeSync handled it. A model
can run out of output tokens before it finishes. A complete response can
also wrap a valid plan in a Markdown code block. Check the finish signal,
remove only a single enclosing fence, then validate every field. Avoid
logging exception text because it can include model output or account URLs.

Reading pace is arithmetic. With 121 pages left and 6 reading days, round
121 / 6 up to 21 pages per day. Compare that target with actual progress
in a timed session. No page count or speed can be inferred from a title.

## Validating time zones in a batch

PostgreSQL's timezone catalog can be expensive to enumerate once per row,
especially on Windows. UTC is a known valid zone. Migration 012 uses a
CASE expression so only other names go through the catalog check. Tests
cover UTC, a regional name, an invalid name and a null input.

## Cloud inference and quota limits

Cloud inference sends a request to an already trained model. It does not
retrain the model. Counting requests before sending bounds repeated failures
across processes. A server restart clears Python variables. PostgreSQL
retains a short-lived count per day and per account. Reserving both counts
in a single transaction prevents partial charges when either limit fails. One long answer can consume more compute than several short
ones, so the actual cost boundary is the provider's free plan.

## Why valid model output can still miss the goal

An array of correctly typed tasks can describe the wrong project. Planify
checks for duplicate titles, at least one shared topic word and reasonable
minute totals after validating the shape. This is a cheap filter. It can
reject synonyms or accept a poor answer that repeats the topic. It does
not measure semantic accuracy. For a known workflow, “Steps:” is stronger
evidence than a model guess. The planner keeps that order, then checks
availability separately. A 15-minute block for a longer task is a first
session, not a promise that the task will be finished.

Questions about saved deadlines use the actual open tasks sorted by due time.
A language model never has to invent an account record. A simulated browser
model in tests verifies how the app handles a response. It tells us nothing
about the quality of a real model on another device.

## Browser-bound GitHub sign-in

PKCE links a short-lived authorization code to the browser that began
sign-in. FastAPI creates a random verifier and stores it encrypted in the
anonymous session. Only its SHA-256 challenge goes to Supabase. GitHub
returns to Supabase, which redirects to the account site's root. Caddy
sends the code to FastAPI before the static page loads. The server exchanges
the code together with its original verifier and checks the provider's
user record. It rotates the session cookie and redirects to a clean URL.
A second tab starting sign-in replaces the first pending attempt.

The public site can stay responsive while the API sleeps because it serves
files and fictional demo data. Opening the account site is a normal page
navigation. It keeps the cookie scoped to that host and lets FastAPI check
the origin of every write without opening cross-site access.

These notes connect the product goals to computer science and data science.
Examples are illustrative unless tied to a documented check. Phase 3 ran
preprocessing and Phase 4 tested data collection. Phase 5 trained offline
research baselines. Phase 6 compared boosting, calibration and time-series
methods. Personal models still require consented observations.

## Release verification and repository privacy

A commit includes its author, email and parent. Updating Git configuration
changes future commits. It leaves previous metadata intact. Restricting
repository visibility protects access at the source, while a copy someone
already downloaded is outside that control.

An image tag can point to a different build tomorrow. Recording a digest
lets an operator select the reviewed image again during rollback. A digest
alone cannot confirm who produced that image. Verify its origin in the
approved build and match the database schema before rolling back.

Preflight checks the rendered Compose settings locally and keeps sensitive
output out of the terminal. Rehearsal exercises the images on disposable
data. Staging must still verify the actual mail provider, TLS chain,
database role and recovery plan. Each check answers a different question.

## First Light · Making a responsive interface testable

**Scroll progress.** For a sticky section with height H inside a viewport
of height V, its available travel is H − V. Divide the distance past its
start by that travel and clamp the result between 0 and 1. Multiplying by
three selects a chapter. The final position must map to chapter index
two, since arrays start at zero. LifeSync collects measurements once per
animation frame, then updates movement through transforms and opacity.
Reduced motion presents the chapters in normal reading order.

**Grouping without losing observations.** Several days can share a sleep
duration and energy rating. Distinct buttons on top of each other are hard
to click. Analytics groups nearby points for interaction and retains the
exact measurements in a table. Missing ratings are excluded. The display
threshold of three pairs is a readability choice. It cannot demonstrate
statistical significance or causation.

**Checking identity before input fields.** FastAPI can validate a body
before entering a route function. A session check inside that function
therefore missed malformed requests. A dependency now checks the coach
session before validating message fields. Separate tests cover anonymous
requests, invalid signed-in requests and the normal planning flow.

## Phase 14.3 · What does it cost to run AI?

Separate disk space, network transfer and computation. A server can load
one set of weights for many users, but each generation consumes compute.
Moving inference to each device shifts that work to the visitor. A free
API allowance is shared across requests, so longer conversations can
serve fewer users. A small model export can classify a specific situation
even though it cannot compose a natural-language answer.

The [delivery probe](../deploy/check-planify.cjs) counts encoded response
bodies before disconnecting the browser. A successful draft afterward
shows that this action can run in memory. Offline reload and account
sync require separate tests. See the [measurements](PLANIFY_DELIVERY.md).

## Phase 14.2 · How a fitted model can help a chat assistant

Suppose someone studying a new skill reports daily goal attainment of
1, 2 and 3 on a 0–4 scale. These are illustrative inputs. The diary model
uses exponential smoothing with a weight of 0.2 selected on earlier data.
Start at 1, then compute `0.8 × 1 + 0.2 × 2 = 1.2`. The third rating gives
`0.8 × 1.2 + 0.2 × 3 = 1.56`. A short sequence depends heavily on its
first rating. This number describes a model estimate on the diary scale.
It cannot tell us how likely someone is to finish an arbitrary task.

The second model is linear regression. With study history held fixed,
we average its predictions across the original development wellness inputs.
Because the fitted transformation is affine for the supplied history,
the average has the form `b + w1 × last + w2 × mean + w3 × count`.
An offline script evaluates the original pipeline at zero and each unit
vector to recover these coefficients. This is called marginalization.
Marking every wellness value missing instead activated missingness
indicators. Their combined effect made the estimates worse than simply
using a recent mean. The [experiment log](ML_EXPERIMENTS.md) compares both.

For coursework, two submissions out of three on time and four out of six
give the same fraction. The tree also uses the number of observations.
We therefore match the exact pair of counts, averaging fitted predictions
over the original module and schedule mix within each group. This lookup
can abstain. A weak average association offers no evidence that a proposed
checkpoint will improve an individual's result.

Planify keeps three roles separate. A fitted model supplies a comparison,
a rule selects an optional practice strategy, and Qwen adapts the wording
or plan to the goal. The visible tip remains available if Qwen is offline.
Only prospective testing could establish whether those strategies help.

## Phase 14.1 · How Planify follows a conversation

A language model sees the text included in the current request. When you
ask “How do I start step two?”, the step number alone has no meaning.
The browser sends the typed thread and a short summary of the draft with
the most recent reply. This is context at inference time. The model weights
stay unchanged. Long summaries can lose details, so include important
constraints in your question.

Plan mode asks for structured data. A schema checks the shape of the steps,
their text and their minutes. Valid JSON still cannot prove that a plan is
useful. The browser checks time windows and breaks, and a person reviews
each draft. Ask mode accepts plain text and cannot create or replace tasks.
Starting a new chat changes a request counter so a delayed response from
the old conversation cannot appear in the new one.

## Phase 14 · What makes a recommendation useful?

The public classifier asks whether a recorded coursework submission
was on time. A student who never submitted is missing from that comparison.
LifeSync asks whether someone will complete a task they committed to today.
Substituting the first probability for the second changes both the population
and the event. Correctly loading a model cannot fix that mismatch.

For a reminder, count actual late cases caught. In the [replay](ML_EXPERIMENTS.md),
5,131 divided by 9,955 gives **51.54% late recall**. Overall accuracy was
85.05%. Neither score tells us whether a reminder helps. That requires
a separate evaluation of outcomes with and without the intervention.

The application separates a frozen prediction from a live action.
A predicted focus duration can inform the size of a step, bounded by
time left. Completing the task hides the tip immediately. The original
prediction remains unchanged so later evaluation can compare it with the
actual outcome without leaking the answer into the inputs.

## Phase 14 · From an outcome to a next action

**Decomposition.** An outcome such as “deploy my app” is difficult to
check off in one sitting. A useful step says what to do, approximately
how long to spend and what observable result means done. A template maps
keywords to steps. A browser language model can propose different steps
from the brief. Either approach can miss prerequisites. Review the
sequence before saving. Only the user decides whether a step is finished.

**Planning versus prediction.** A suggested target date divides the days
before the deadline across the ordered steps. Seven steps and seven days
give one step per day with the deadline as a buffer. For the weekly
preview subtract remaining minutes on upcoming goal bookings from the
weekly allowance. With 120 minutes and one 45-minute booking, 75 minutes
remain. A 90-minute first step cannot fit. A 15-minute start can help,
but the step stays open. The scheduler then checks actual windows, busy
periods and limits. A feasible time says nothing about the probability
of finishing.

**Consistency.** A database transaction saves the goal and all its tasks
together. An idempotency key lets a retry after a lost response retrieve
the same result. The roadmap reads completion from the tasks, so completing
one elsewhere or reopening it affects the same progress count. A missing
task is unknown and never counts as complete.

## Phase 14 · Three different kinds of time

**Habit guidance.** For adaptive accounts, choose an active habit still
unanswered today. Rank by recorded misses then completions over the previous
seven local dates within consent. Skip and missing entries are never failures.
These counts can guide a small next action. They cannot establish that a
habit causes productivity or predict task completion with measured accuracy.

**Scroll progress.** Divide the distance the story has travelled by the
height available for scrolling while pinned. Each third selects a chapter.
CSS moves and fades the panels. Inactive controls are inert so Tab cannot
enter an invisible panel. Reduced motion shows all three in reading order.

**Active time.** Subtract completed running intervals and the current
running interval from the planned duration. A pause closes the interval,
so no time accrues until resume. In a 25-minute session with 5 minutes of
work and 2 paused, the budget shows 20 minutes remaining but the window
closes in 18. A fresh request can reconstruct this after reload.

**Prediction time.** A forecast describes what was knowable at a particular
decision. Recomputing after completion could leak the answer. LifeSync
retrieves the original result or the reason it abstained. A scheduling
rule can still suggest a useful next step without any trained parameters.

## Phase 13.1 · Why the task survives a restart

An image packages software. A container runs an instance of that image.
PostgreSQL writes records to a mounted volume with a lifecycle independent
of the container. When Compose replaces PostgreSQL, the new process opens
the same files. Migrations compare stored checksums and apply missing
changes. Rebuilding the client alone does not reset the data.

A browser refresh can reuse a cookie. The stronger check recreates the
containers, signs in from a fresh browser and reads the saved task. This
exercises both the identity database and application database. A volume
still lives on one computer. To check recoverability we can restore the
two dumps into blank databases and verify counts independently.

The one-time code proves the operator can read the local mailbox. It
cannot establish ownership of an external email address. HTTPS lets the
browser enforce the same secure cookie rules during local use, while the
mailbox stays inside Docker. This explains the single-user restriction.

## Phase 13 · What release checks establish

**Liveness and readiness answer different questions.** A running Python
process can still lack permission to query the database. The live probe
checks the process. The ready probe exercises the real role and checks
schema compatibility. During a database outage the service can explain
its unavailability without a restart loop.

**Build once and identify what you tested.** An image tag can move. A
digest identifies a specific image. Test both images together and record
their digests for recovery. A static Next export contains inline scripts.
The build computes hashes of these scripts and passes them to the browser
through the content security policy. Changing a script after building can
block page initialization even when the HTML still appears.

**Rehearse recovery.** A database dump can succeed even if a role is
missing at restore time. Restore into a separate database, count known
records and invalidate old sessions. The local test shares cluster roles.
A managed recovery drill must also check role recreation, identity
reconciliation and deletion requests that arrived after the snapshot.

**Distinguish software readiness from model quality.** Verifying the
scorer reproduces a test estimate says that the implementation agrees
with training. Forecast usefulness requires a later sample of actual
decisions, including the cases where the model declined to predict.

## Phase 12 · What an audit can prove

**Count the work behind the screen.** Eight habits with three consecutive
entries and a gap require 8 × 4 individual reads if each click through
history asks the server for one day. This is a version of the N+1 query
problem. Select the habit IDs for one page first, then join their recent
logs. Limiting rows after the join could split a long streak between pages.
Each log keeps an edit token so a second tab can detect a stale change.

**Separate identity from permission.** Authentication identifies a session.
Authorization checks which rows it may use. Test both an unsigned request
and a signed-in second account. Two valid sessions can expose a missing
owner filter even if every anonymous request is denied. The audit also
checked transaction-local ownership under concurrent reads.

**Use two kinds of time.** Schedules depend on local time, while elapsed
minutes depend on instants. Across a spring clock jump from 01:50 to
03:15 the wall clock advances 85 minutes, but only 25 minutes pass.
Convert to UTC before subtracting. For model evaluation, a decision at
the exact training cutoff cannot use that model. Include the decision in
the denominator for coverage and calculate error only on issued forecasts.

**Reproduce the inputs before interpreting the scores.** A day can contain
many student submissions. Different sorting implementations may return
ties in different orders. Use stable identifiers to break ties, keep those
identifiers out of the predictors and check the outcomes against each
record. A changed order can affect seeded training even when every feature
is correct. The [audit](PHASE_12_AUDIT.md) compares the same stored models.

**Read latency in context.** The median describes a typical run. The 95th
percentile describes a slower part of the observed distribution. Comparing
scoring with scoring plus SQL helps locate the cost. Repeating a synthetic
example checks consistency. Estimating predictive accuracy requires many
independent, later observations with real outcomes.

## Phase 11 · How much evidence is enough to adapt?

**Start with the information the person gives you.** Time zone, availability,
preferred hours, breaks and workload limits work with zero observations.
The application never substitutes another study's student ratings for
an individual's probability of completing a task. The [diary comparison](ML_EXPERIMENTS.md)
shows how a threshold that looks promising on one period can fail to
generalize to the next.

### What the completion audit teaches

**Permission has a purpose and a start time.** Imagine giving permission
for a forecast on Monday and opting into scheduling on Friday. A saved
Tuesday estimate belongs to the first permission. Reading it to choose
Friday's schedule is a second use. Check both when the decision was made
and when its estimate was issued against the start of that second permission.
The older permission may still be uninterrupted when restoring a forecast
model. A single latest timestamp cannot answer both questions.

**A data epoch is a generation number.** When data is removed, changing the
number makes derived models from the old generation ineligible. A screen
that also filters review totals by this number can lose unrelated reviews
even though they still exist. Write separate tests for what may influence
a model, what the user sees and what a reset actually deletes.

**A tie matters to a sign test.** The decimal 0.7 has no exact finite
binary representation. Two ways of averaging the same values can differ
by a tiny amount. A strict greater-than check can turn that difference
into a comparison. Once reduced to win or loss, a tiny difference can
count just as much as a large one. Use consistent summation and explicit
tie handling. The [audit](PHASE_11_AUDIT.md) includes a constant-input check.

**Monitoring reuses evidence.** A later week can be held out from one
training run yet overlap the next run's review window. The weekly reports
help detect changes. To estimate benefit after choosing a policy, reserve
fresh observations and report the fraction of decisions that received
a prediction alongside the errors on those decisions.

### How the corrections work

- [Migration 009](../db/migrations/009_consent_boundaries.sql) follows
  consent events in sequence order. For forecasts, find the last withdrawal
  then the first grant after it. For adaptive planning, use the latest
  active opt-in. A left join keeps the commitment deadline even when the
  optional score is absent.
- Retained feedback can still be counted when the model generation changes.
  Reusing it for training requires a generation match. Because placements
  compete for space, a bonus on one possible slot can displace other tasks.
  The signed proof flags the batch if any feasible slot received a bonus.
  Signals outside all feasible slots leave the batch eligible.
- The replay uses stable summation and an absolute tolerance of `1e-12` for
  unit-scale shares and squared losses. The tolerance is a numerical guard,
  independent of how much evidence is needed for a meaningful effect.
- The weekly job partitions each decision once. A late label cannot move a
  training decision into validation. It is excluded if it arrives at or
  after its own period ends. Only insufficient history has a routine skip
  result. Invalid data still raises an error.

### Describing versus acting

| Mechanism | Minimum evidence and action |
| --- | --- |
| Tracking, rule suggestions and priority baseline | Zero personal labels. A task needs an estimate and legal time to be placed. |
| Counts and feedback | One actual event gives a count. Ratings and acceptance are separate from completion. |
| Descriptive comparisons | Two distinct start hours to compare focus shares. At least one reviewed session per linked/unlinked condition or one resolved commitment day per done/missed habit condition. Repeated deferral means two distinct dates. These are the mathematical or literal minimums to display a comparison, never a reliability test. Show the denominators. |
| Focus hours, completion weekdays and draft timing feedback | A comparison needs a prior day in that bucket and an alternative bucket. A bonus needs lower later error, a currently higher mean and enough favorable comparisons to pass the sign check below. Earliest possible is 11 winning, non-tied comparison days with no losses, after initial history. |
| Drift | At least one same-weekday pair eight weeks apart for a difference. At least nine non-tied pairs all changing in one direction for the earliest possible alert. A mixed history can take much longer. |
| Personal Ridge/logistic models | No defensible universal count. Use a reviewed per-target policy with minimum as-of history, fit sample and validation-band support, maximum error and minimum improvement. The weekly job additionally checks a later fold, two classes per period for completion and eligible-score coverage. Without a policy and release review there is no deployment. |
| Calibration, clusters and pooled models | Research only. Neither an adequate LifeSync sample nor an independently validated minimum exists. |

### Replaying decisions in order

[Learning code](../apps/api/learning.py) groups the last 112 closed local
days by signal and hour or weekday. One row per group-day prevents one
busy afternoon from counting as many independent days. Focus uses the
mean fraction of the original budget confirmed. Completion uses the
resolved yes fraction. Timing uses acceptance or rejection of unadjusted
offers, with an explicit good or poor rating overriding acceptance. Edits
and later releases are ambiguous and excluded. A group becomes available
only after its latest recorded label. Replaying day D uses labels known
strictly before D. Never use a later correction to predict an earlier day.

Let `m` be the mean of prior group-days for this signal, regardless of
time. With `n` prior observations of the bucket and sum `s`, use
`(s + m) / (n + 1)`. One observation's worth of prior weight pulls sparse
averages toward normal. Compare only when the model would have favored
that bucket. For each later observation `y`, compare squared errors
`(prediction − y)²` and `(m − y)²`. A win means the first is smaller.
The baseline here contains personal history but ignores time. The separate
[offline experiment](ML_EXPERIMENTS.md) also tests a pooled baseline.

Under a fair independent win/loss comparison, the probability of at least
`w` wins in `n` non-ties is `Σ(k=w..n) C(n,k) / 2ⁿ`. Screen against
`0.05 / (24 + 7 + 24)` to account for 55 possible buckets per refresh.
Ten perfect wins give `55 / 1024 > 0.05` and eleven give
`55 / 2048 < 0.05`. A loss changes the required count. This is a
conservative engineering screen. Daily behavior can be dependent, and
repeated refreshes undermine a literal false-positive guarantee. The
16-week window, one prior weight, 5% screening budget and small ranking
weights are design choices awaiting pilot evaluation.

### Monitoring change and avoiding self-reinforcement

Compare the last eight complete weeks of days with the preceding eight,
pairing by date 56 days apart. The eight checks cover sine and cosine of
start hour, budget minutes and missing-budget frequency for two targets.
A two-sided sign check requires `2 × 8 × tail ≤ 0.05`. This gives nine
perfectly aligned differences at the earliest. A flag suspends the affected
timing signal and the feedback bonus. It cannot diagnose why a change
happened. Inspect recorded coverage and errors per version before rollback.

Timing bonuses only operate inside preferred hours. Commitment risk can
change a task's priority across all its allowed times. Neither can raise
workload limits, shorten breaks, split work or auto-book a plan. A timing
bonus of 10 is smaller than the existing preferred-hours reward of 30.
Learn from unadjusted offers. Exclude identifiable overlapping outcomes
linked to adapted reservations from the timing comparison. People still
choose their tasks and what to review. A higher completion share on days
with a habit can reflect a lighter workload, reverse causation or missing
reports. It does not establish that the habit caused more completions.

### Incremental updates and scheduled retraining

An expanding average can be updated by `m_new = m + (y − m)/(n + 1)`.
LifeSync recomputes recent statistics from eligible records so corrections,
withdrawals and retention take effect without subtracting stale contributions.
Full coefficient updates are separate. A weekly candidate uses a training
period, a later validation period and a still later evaluation period.
For completion, fitting `sigmoid(a × logit(p) + b)` on validation scores
tests whether rescaling probabilities helps. Keep this diagnostic offline.
The [private job](../scripts/learning_job.py) never switches production
versions. Rolling back requires an eligible revision or returning to rules.

## Phase 10 · How do you decide what fits?

Imagine two openings, 09:00–10:00 and 11:00–11:30. A high-priority task
needs 30 minutes and a lower-priority one needs 60. Priority first puts
the short task at 09:00. It leaves two 30-minute gaps. The long task needs
an uninterrupted hour. Swapping the order makes both fit.

### Formulation

The [scheduler](../apps/api/scheduling.py) uses the Python interface to
[Google OR-Tools CP-SAT](https://developers.google.com/optimization/cp/cp_solver).
Constraint programming lets us describe which combinations are allowed.
The solver searches over integer variables. The [job shop example](https://developers.google.com/optimization/scheduling/job_shop)
illustrates non-overlapping intervals. Here the scarce resource is one
person's time. Our tasks are optional because real calendars can be full.

For task *i* and feasible alternative *a*, choose a Boolean `xᵢₐ` and a
start minute `sᵢₐ`. An alternative groups possible starts on one day with
the same reward and reasons. A domain can contain several separate ranges.
For example, a 30-minute task in 09:00–10:00 can start at any whole minute
from 09:00 through 09:30. This avoids a separate Boolean per start minute.

**Hard constraints** must hold even when a user edits the preview.

- `Σₐ xᵢₐ ≤ 1`. Only open, estimated tasks without a live reservation can
  receive one intact block. The time axis counts elapsed UTC minutes from
  local midnight. A day can have 23 or 25 hours during clock changes.
- Every chosen interval `[s, s + duration)` fits in one local day, inside
  explicit availability, outside busy time and before or exactly at the
  earlier of the task deadline and any active commitment cutoff. Strict
  preferred hours intersect this domain. Rounding is inward for free time
  and outward for busy time. Preview leaves two minutes to review.
- `NoOverlap` applies to selected intervals including the minimum gap after
  each block. Existing reservations and running or paused focus windows
  exclude time on both sides by the same gap. Gaps are spacing between work
  blocks. A calendar event may occupy that space. A saved block never moves
  to make a proposal fit.
- On day *d*, new minutes cannot exceed `max(0, limit − saved_minutes_d)`.
  The cap covers scheduled task time. Changing it preserves existing blocks.
  Manual starts must remain in the future. A second validation checks the
  whole batch including duplicate tasks, gaps and totals.

### What makes one feasible plan preferable?

The following **soft preferences** are tunable design choices. Their units
only rank alternatives for the same request. They do not measure productivity
or predict minutes of benefit. Day index `d` starts at zero.

| Term in a selected block's reward | Reason |
| --- | --- |
| `180 × priority − 3d` | Respect levels 1–3 and gently prefer earlier days. Priority can trade off against completing several other blocks. |
| With a cutoff, `max(0, 120 − 20 × whole_days_remaining) − 8d` | Give approaching deadlines more weight without ever allowing lateness. |
| +25 for previously scheduled work still open | Encourage follow-through after an earlier block ends. |
| `round(40 × (1 − p))` when eligible | Give a modest urgency bonus to tasks at higher risk of missing today's commitment. |
| +30 inside preferred hours, +12 on a stronger weekday, +60 for demanding work starting in a stronger hour | Use preferences and evidence about this person's routines. |
| +6 for a demanding block that leaves five extra minutes before the next proposed task, including the final block | Encourage recovery beyond the required minimum gap. |

Let `C` count extra difficulty bands used per day. Light, moderate and
demanding work on the same day contributes two. Grouping similar demands
reduces this penalty. It is a coarse proxy for switching, since a task has
no subject label and a repeated change between the same bands adds no cost.
Let `P` be the busiest day's minutes including saved blocks. Maximize
`J = 10 × (sum of rewards − 8C) − P`. This makes a 60-minute reduction in
peak load worth six reward points. For equal J, minimize the sum of start
offsets. Multiplying J by one more than the largest possible offset sum
keeps the tie-break from overriding any improvement in J.

### Personalization without future information

Phase 11 supersedes the initial eight-week, three-observation rule.
The evidence checks above now govern timing bonuses. Start hours and
weekdays can qualify independently. Timing feedback adds a separate
small preference. Disable the planner's adaptive switch to remove all
three and the optional completion probability bonus.

An already-issued, eligible completion probability `p` belongs to the
original commitment. Every time slot for that task gets the same bonus.
The timer-start estimate answers a different question and stays out of
planning. Missing history, missing consent and missing models simply
remove the corresponding bonuses. Saving a suggestion creates neither a
completion label nor a commitment.

### Comparison on fixed test inputs · 15 December 2026

Priority first sorts by descending priority, then creation time and ID,
taking each earliest feasible opening. Both methods use the same calendar,
durations, gaps, cap and evaluation function. The solver uses one worker
and a one-second search limit. A feasible result can lack proof of
optimality. If no solution returns in time or it scores below the baseline,
LifeSync returns the validated baseline and labels the fallback.

| Synthetic fixture | Priority first | CP-SAT result |
| --- | --- | --- |
| The two openings above, no gap | 1 block, 30 min, J = 5370 | 2 blocks, 90 min, J = 7110 |
| Two 60-minute tasks, two mornings in a seven-day horizon | 120 min on the busiest day, J = 7080 | 60 min on the busiest day, J = 7110 |
| Two 30-minute tasks, one hour, 5-minute gap | 1 block, J = 3570 | 1 block, J = 3570 |

Run `python -m unittest apps.api.tests.test_scheduling -v` in the API
environment. These [fixtures](../apps/api/tests/test_scheduling.py)
demonstrate feasibility and trade-offs. To evaluate actual benefit, a
future consented pilot would need to measure edits, rejections, missed
deadlines and later outcomes separately.

## Phase 9 · When does a prediction know too much?

Imagine committing to an assignment on Monday and marking it complete that
afternoon. The Monday model must see only what was known at commitment.
Even the afternoon event is provisional until midnight because you can
reopen the task. If you report the result on Wednesday, a Tuesday training
run must also exclude it. This is why the database stores a decision time,
a horizon and a separate observation time.

The [feature function](../apps/api/personal.py) reads a fixed list of
snapshot fields. SQL computes previous outcomes strictly before a decision.
The trainer also removes examples whose labels arrive at or after its split
and windows crossing that split. Those are two different leakage checks.
The first protects each input. The second protects the fitted model.

### One feature contract, two outputs

Fit a mean μ and scale σ on earlier examples only. Transform each input x
to z = (x − μ) / σ, using scale 1 for a constant feature. Both models use
the same kind of weighted sum, b + Σ wᵢzᵢ. A larger coefficient penalty
discourages extreme weights. The prediction depends on the units and
order of the columns, so storing the weights alone would be insufficient.

- A Ridge regressor learns a focus fraction. As an arithmetic example,
  0.6 of a 25-minute budget gives 15 estimated minutes. Clipping rules
  out impossible durations. It cannot tell us whether the work was valuable.
- Logistic regression converts the sum s to `1 / (1 + exp(−s))`. A low
  probability can be well supported. A high probability in a range with
  almost no examples can be unreliable. Check how often comparable tasks
  actually succeeded before displaying a number.
- Raw sine and cosine components for hour make midnight close to 23:00.
  The UI combines the two weighted contributions before explaining the
  start hour. It also combines priority flags. Positive and negative
  contributions explain movement relative to the fitted intercept.
  They cannot tell us what would happen if we changed the input.

### Three kinds of evidence

An estimate is frozen at the decision. A rating answers whether the user
found it useful. A confirmed outcome answers what happened. A person
can appreciate a forecast and still miss the deadline. Mixing helpfulness
with completion labels would teach the model the wrong objective.

The report compares ML and historical errors on the same observed cases.
One zero-minute review counts as one observed zero. A pending review adds
no error term. Reading the numerator and denominator together helps spot
selective reporting. Replaying the same input 200 times checks deterministic
execution. Only fresh, varied outcomes can test predictive accuracy.

## Phase 8 · What the browser knows

The build produces HTML for every route. Anyone with the files can read
that HTML, so the build never fetches an account. The browser requests
private records after opening a personal page. The server checks identity
and ownership on each request. A hidden button alone cannot protect data.

Follow the [client](../apps/web/src/lib/api.ts) when saving a task. The
list does not supply individual version tags. The client checks that the
individual record still matches the one displayed, then sends its ETag.
A later change between that read and the save triggers a server-side 412.
The retry key answers a different question, whether a creation or action
already succeeded before a connection failed.

Suppose two tabs display version 1 of your settings. Tab A saves version 2.
Tab B then tries to save its old form and receives 412. If Tab B quietly
fetched the newest tag on retry, the old form could overwrite version 2.
Retain the displayed tag until the user gets fresh data. The session token
has a similar lifetime. Tabs share browser cookies, so an existing draft
must keep the token from the session in which the workspace opened.

A timer stores its cutoff on the server. The display subtracts the current
clock time on each tick because background tabs can miss ticks. Stop and
review are separate actions. Only the reviewed result contributes to the
chart. An unavailable observation leaves a gap. A confirmed zero is a
measurement, so it belongs at the bottom of the chart.

## Phase 7 · Tracing a request through the backend

Follow [POST /sessions](../apps/api/routes.py). Pydantic checks that a
budget is an integer from 1 to 1440. The browser cannot choose an owner or
backdate a timer. Authentication answers “Who signed in?” Authorization
answers “May this person refer to that task?” The server checks a verified
session, then PostgreSQL applies the owner policy to the task lookup. A
guessed ID from another account behaves like a missing record.

The [service](../apps/api/services.py) starts a timer through the database
command that freezes the budget, current time and cutoff. With opt-in,
the same transaction freezes the prediction inputs. A later review supplies
the label. Recomputing the forecast after seeing the review would leak the
answer. A missing estimate is represented by null plus a reason. A real
zero still carries information and remains numeric.

Imagine the database accepts a start but the network loses the response.
A retry with the same key can recover the existing timer because the key
and the timer commit together. A rollback removes both. An ETag solves a
different problem. When two tabs edit a task, the second tab may have an
old copy. Comparing its tag under the owner lock prevents overwriting the
first edit. A stale client gets 412 and can reload.

The [domain tests](../apps/api/tests/test_domain.py) exercise rules with
ordinary Python values. For example, a week with one success out of one
and one out of three gives two out of four overall. Averaging those daily
percentages would give a day with one observation the same weight as a day
with three. The [HTTP tests](../apps/api/tests/test_api.py) then check
whether those rules survive validation, SQL, transactions and serialization.

## 1. Turn a product idea into a prediction problem

“When will I be productive?” has several possible meanings. Two questions
illustrate how a definition changes the engineering work.

| Possible question | Target observed after a session | ML task |
| --- | --- | --- |
| How many focused minutes will I record in a fixed work period? | Duration in minutes | Regression |
| Will I finish the planned task during that period? | Yes or no | Binary classification |

In **supervised learning**, a model learns from pairs of inputs and observed
outcomes. Inputs are called *features*. The outcome is the *target* or
*label*. Changing the target changes the data we need to record, which
algorithms are suitable, and what counts as a useful answer. For example,
completion depends partly on task size. A person doing ambitious work could
complete fewer tasks while still making substantial progress.

## 2. Build features from the past

Imagine planning tomorrow's study session this evening. Its planned start
time may already be known. Its actual interruption count will only be known
afterward. Giving the model that count during training introduces **data
leakage**. It lets the model use information it cannot have when asked for a
real prediction.

An implementation can guard against this by storing when observations became
available. To compute a rolling average for a historical prediction, first
exclude every outcome unavailable at that prediction time, then average
the eligible history. A late entry for yesterday may still be unavailable
when reconstructing yesterday evening's forecast.

## 3. Compare a model with a simple baseline

For a duration target, a possible **baseline** predicts the person's median
past duration for every session. A candidate **linear regression** model
instead learns a weight for each feature plus an intercept. It multiplies
each input by its weight and adds the results to the intercept. Ordinary
least squares chooses weights that minimize the sum of squared training
errors. A straight-line relationship may miss a midday dip in focus.

One way to compare both predictors is **mean absolute error** (MAE).

```text
MAE = sum of |observed duration − predicted duration| / number of predictions
```

If durations are measured in minutes, MAE is also in minutes. A lower value
means smaller average errors on those observations. Compare both approaches
on the same later sessions. Testing on the sessions used to fit the weights
can make a model look more useful than it will be in practice.

## 4. Separate patterns, forecasts, and decisions

- **Pattern analysis** summarizes past records. Morning focus may look higher
  if a person usually schedules easier tasks then. The summary alone cannot
  establish that moving a difficult task to the morning will help.
- **Prediction** estimates an outcome for a future session. With little or
  no history, the app faces a *cold start*. It should communicate the lack of
  evidence and could use preferences until enough observations exist.
- **Scheduling** chooses a feasible plan. A fixed lecture is a hard constraint.
  A preference for studying early is a soft constraint. A simple scheduling
  algorithm could discard conflicting slots and rank the remaining ones.
  Choosing the best slot for each task in turn can leave no room for a long
  task later. This is a limitation of a greedy algorithm.

## 5. A question to revisit during implementation

When a user skips logging a session, should it count as zero focused minutes?
An absent record tells us the outcome is unknown. Treating it as zero would
teach the model that missing logs always mean unproductive sessions. The
input form, database, and analysis should preserve this distinction.

## 6. Read a dashboard like a data scientist

Imagine three tasks marked done and a fourth with no recorded outcome.
Reporting 100% alone would hide that only three of four are resolved.
Reporting 75% as the definitive result would assume the fourth task failed.
Instead show 3/3 among resolved, coverage 3/4, and a possible overall range
of 75% to 100%. This is why the [measurement contract](MEASUREMENT.md)
keeps the denominator visible.

The binary label proposed for LifeSync uses the end of a commitment day.
The single-session question from section 1 was an illustration. A large
assignment can span many sessions and still be completed on time.

## 7. Why two different models?

**Ridge regression** adds a penalty for large weights to least squares.
This discourages the model from chasing random variation in a small history.
The proposed model estimates the fraction of a planned window that the
person will confirm. Multiplying by the budget converts it back to minutes.
Scaling numeric inputs keeps their units from dominating the penalty.

**Logistic regression** converts a weighted sum into a probability between
zero and one. Accuracy alone hides how confident the model was. Suppose
a task is completed. A probability of 0.8 incurs a Brier loss of
`(0.8 − 1)² = 0.04`. A prediction of 0.2 incurs `0.64`. These are illustrative
calculations. To assess calibration, check whether groups of predictions
near 0.8 actually succeed around eight times in ten over enough observations.

**Cyclical features** represent a clock using sine and cosine of the angle
`2π × hour / 24`. This places 23:00 near 00:00. Treating hours as ordinary
numbers makes them look 23 units apart.

## 8. Why split the application into modules?

When the browser shows a countdown it can be suspended or refreshed. The
server stores the start and cutoff. The page can therefore redraw the
remaining time without sending one write per second. The domain rule
computes elapsed time, the database persists it, and the API checks who
may change it. These modules can be tested separately in one application.

A **transaction** makes related writes succeed or fail together. An
**idempotency key** identifies a retried operation, such as pressing Start
again after a timeout. A **version check** detects a different problem.
It stops a stale browser tab overwriting a newer plan. See the
[API examples](DATA_AND_API.md).

## 9. Why can a good forecast produce a bad schedule?

Imagine two free gaps of 60 and 25 minutes and two tasks of 25 and 60
minutes. Putting the short task first in the large gap leaves no place for
the long one. Putting it in the small gap fits both. This is a counterexample
to greedy optimality. It also shows why testing the scheduler requires
constraint checks even if a prediction model has low error.

The [experiment plan](ML_EXPERIMENTS.md) explains another limitation.
People choose which sessions to start. Their recorded sessions cannot tell
us directly what they would have accomplished at times they never tried.

## 10. What counts as a record?

The **grain** is what one row represents. In the downloaded garment file,
1,197 rows describe production observations involving 12 team codes. Neither
number tells us how many different employees were measured. In the student
archive, some people took both subjects. Counting every subject record as
a separate person would exaggerate the independent sample size.

Before combining anything, finish the sentence “One row is one …”.
For LifeSync focus prediction it is one started window. For commitment
prediction it is one task promised on one date by one person.

## 11. Why a bigger table can be worse

Suppose a learner has two assignments and three clicks. Joining just on
learner ID produces six rows. The extra rows repeat the same outcomes. Even
worse, a click after the first deadline could appear to predict that deadline.
Instead, identify eligible assignments, count clicks available before each
decision and verify the result still has two rows.

Across independent studies, even a perfect match on age and study hours
cannot identify the same learner. Public datasets can teach separate skills
without sharing any actual records.

## 12. Check the measurement before cleaning

- The garment audit found 506 empty work-in-progress entries, all in
  finishing. Verify whether the measure applies to finishing before
  filling anything. Zero is a factual claim about a measurement.
- A response scale from −2 to +2 across 20 items can sum to at most 40.
  The reviewed procrastination survey version describes a cutoff of 50.
  Ask whether the coding changed. Never invent a correction. Even if fixed,
  predicting a class from the exact items used to calculate it would just
  teach the model the scoring rule.
- A public dataset measuring an approximate outcome is a **proxy**.
  Learning-goal attainment is interesting even though a person can meet
  their goals in very few minutes. We need the actual session confirmations
  to evaluate a focus-duration prediction.

## 13. Reproducibility, synthetic data and cold start

A SHA-256 fingerprint helps detect changes in downloaded bytes. It says
nothing about whether a label is meaningful. A seed makes a fictional
scenario repeatable. It cannot turn chosen assumptions into evidence.
Predicting our simulated data well could simply mean rediscovering our
generator rules.

With no history, a new user can still say “I have 40 minutes before class”.
The planner can suggest a 30-minute task because it fits. A personal
forecast of how many minutes they will actually focus needs confirmed
observations over time. Keeping those decisions separate lets the user
benefit immediately and decline data collection.

## 14. Decide who could have produced a label

OULAD records submissions. Comparing the submission day with the deadline
can tell us which recorded attempts were late. Someone who never submitted
can be absent from that table altogether. To estimate the probability of
submitting, first identify who was enrolled and eligible at the prediction
time. Then determine which outcomes are actually observable. Changing that
denominator changes the question the model answers.

In the Flueckiger diary, a rating of zero means the student reported
achieving none of their learning goal. An unanswered item leaves the outcome
unknown. At forecast time, use only earlier reports and keep elapsed days
when checking for a next-day label. Two adjacent rows may span a weekend.

See the [catalog](DATASET_CATALOG.md) and [acquisition guide](DATASETS.md)
for sources and exercises.

## 15. Why a pooled correlation can disappear

In the [diary analysis](EDA.md), students with high earlier ratings also
tended to report high current ratings. That comparison mixes two questions.
Do some people typically report higher scores? Does one person score higher
today when their recent ratings were above their own usual level?

Subtracting each student's mean on the paired observations helps examine
the second question. The correlation shifted from 0.419 to −0.094. This
does not establish a reversal in behaviour. Short series and overlapping
windows affect the comparison. Those person means use information across
the training period, so they stay in the diagnostic notebook only.

## 16. Shift, split and fit

For a forecast on Friday, compute the rolling mean through Thursday.
Shifting before rolling prevents Friday's outcome entering its own predictors.
If Thursday is absent, the last observation may be Wednesday. A previous-row
feature and a yesterday feature therefore answer different questions.

Split the examples before fitting a transformation. A median computed across
both periods would quietly incorporate later values. The pipeline learns
medians, category levels and scaling from labeled training records only.
The [leakage notebook](../notebooks/03_preprocessing_and_leakage.ipynb)
changes later labels in a temporary copy to check that every training row
stays identical. A later forecasting experiment needs this check at each
new split.

## 17. Why a foreign key includes the owner

Imagine Alice creates a task and Bob somehow learns its UUID. A foreign key
on the task ID alone would only prove the task exists. A reference to
`(user_id, task_id)` requires that it belongs to the same person as the
child row. Row policies also filter what a transaction can see. These are
two separate protections. The service still needs to verify who is signed in.
The [integration tests](../db/test_database.py) try the invalid reference
and reuse a database connection across different owners.

## 18. When does a label become knowable?

Imagine a student promises a task on Monday, leaves it unresolved and
confirms on Wednesday that they finished on time. Monday gives the target
date. Wednesday gives the earliest time a program could use that answer.
Tuesday's forecast must exclude it. A join on task ID and calendar date
alone could leak Wednesday's answer into Tuesday's features.

LifeSync freezes features at `decided_at`. The label lives in separate
evidence and becomes eligible at `label_at`. In a chronological split,
filter by both times. A later priority edit leaves the original input intact.
The [database guide](DATABASE.md) lists the fields that must stay out of
the predictors, including IDs and outcome timestamps.

## 19. Why keep an empty interval set?

In a 30-minute timer, suppose the student confirms minutes 0–10 and 15–25.
The union lasts 20 minutes and contributes 20/30 to historical budget use.
An empty confirmed set means the student reviewed the timer and reported
zero. A missing review gives us no evidence about their attention. Filling
every missing review with zero would teach a model to predict logging habits
alongside focused effort.

## 20. What happens when history changes?

A prior average can contain information from a deleted session. Removing
only that session leaves its influence in later inputs. LifeSync increments
`data_epoch`, a per-account generation number, and removes derived history
when the underlying evidence is invalidated. This approach is easy to
audit and costs useful samples. A future optimization could track exactly
which observations contributed to each feature.

## 21. Why retries and prediction timing matter

An operation is idempotent when repeating it has the same effect as doing
it once. A repeated confirmation must leave the original receipt time intact.
Otherwise a network retry could make a label appear later or erase training
history. Migration 004 compares the effective answer before invalidating
history. It also requires an estimate to share the decision transaction.
A pause is already new evidence, so a timer version change blocks a late
estimate even inside the original transaction.

## 22. Choosing a label determines the question

The [Phase 5 experiments](ML_EXPERIMENTS.md) estimate whether an observed
submission arrived by its deadline. Write this as
`P(on time | submitted in the observed sample, features)`. A student who
never submits is absent from the sample. Estimating completion across all
assigned tasks would require an eligible roster and reliable outcomes for
unsubmitted work. Adding more submission rows cannot supply the missing group.

Each training example has input vector `x` and outcome `y`. Reserve validation
for selecting a specification and test for estimating its performance once.
Time splits answer how well the model handles later decisions. Separating
student IDs also tests transfer to unseen students. Earlier reports from the
same user are useful for a different question, personalized forecasting.
Fit imputation and scaling anew inside each training period.

## 23. Four ways to predict on-time submission

For the submission task, `x` includes scheduled assessment type, weight,
deadline density, course day, module and earlier submission behaviour.
Each classifier produces a probability `p`. We call it on time at `p ≥ 0.5`.

- **Majority and prior.** Count successes and divide by training size.
  Every row gets `p = sum(y)/n`. This is the constant probability minimizing
  squared probability error. Its hard prediction is the most frequent class.
  It cannot rank two tasks. It got 71.47% test accuracy while missing every
  late submission, which shows why accuracy alone can mislead.
- **Logistic regression.** Compute `z = b + w·x` and `p = 1/(1+exp(−z))`.
  Fit weights by minimizing binary log loss with an L2 penalty on large
  coefficients. One unit of a predictor shifts log odds by its coefficient
  with other inputs fixed. Additive log odds can miss interactions such as
  deadlines having different effects across modules.
- **Decision tree.** Split rows using questions such as whether previous
  attempts exceed a cutoff. Gini impurity for binary outcomes is `2p(1−p)`.
  Choose a split that reduces size-weighted child impurity. Predict the
  fraction of positive training labels in the reached leaf. Depth and leaf
  size limit memorization. Small data changes can still move a split.
- **Random forest classifier.** Fit many trees on bootstrap samples and
  try random feature subsets at splits. Average their leaf probabilities.
  Averaging reduces noise when trees make different mistakes. Shared bias
  and changing class frequencies can still hurt calibration.

Precision is `TP/(TP+FP)`, recall is `TP/(TP+FN)`, and F1 is their harmonic
mean. Accuracy counts all correct calls divided by sample size. The ROC curve
traces recall against the false-positive rate. ROC AUC describes how often
a positive ranks above a negative with ties worth half. The precision–recall
curve measures precision as recall increases. Trapezoidal area connects points
with lines, while average precision weights precision by each gain in recall.

Calibration asks whether about seven of ten events assigned 0.7 really
succeed. The Brier score is `mean((p−y)²)`. Expected calibration error
averages absolute gaps between mean probability and observed frequency
within bins, weighted by bin size. It depends on the bins. Ranking and
probability accuracy can favor different models, as the forest and tree did.

## 24. Predicting a number

In one experiment the inputs describe a team's production target and
history. In another they summarize earlier learning diaries. Each model
returns one real number in the target's own units.

- **Mean baseline.** Predict the training average. It minimizes squared
  error among constants. A shift in the next period's average hurts it.
- **Linear regression.** Find an intercept and weights minimizing
  `sum((y−b−w·x)²)`. Predict `b+w·x`. This provides a simple way to combine
  prior goal ratings and recent context. It assumes additive effects and
  can extrapolate beyond a rating scale.
- **Random forest regressor.** Split trees to reduce squared error and
  predict a mean within each leaf. Average all tree outputs. The trees can
  represent nonlinear effects but their averages cannot extrapolate outside
  the range of observed training outcomes. They can learn unstable patterns
  in short histories.

For errors `e = y−prediction`, MAE is `mean(|e|)`, RMSE is `sqrt(mean(e²))`
and R² is `1−sum(e²)/sum((y−mean(y))²)`. RMSE puts more weight on large
misses. The R² denominator uses the evaluated period's mean, which explains
why a forecast based on the earlier mean can score below zero.

## 25. Finding groups without a target

Each diary participant contributes one vector of goal level, variability,
sleep quality and transformed activity. Standardizing `(x−mean)/SD` gives
features comparable scales. The equal weighting is a modeling choice.

- **K-Means** alternates nearest-centroid assignment and centroid averaging
  to reduce the sum of squared distances to group centers. Different starts
  can give different partitions. A fitted center can assign new points,
  but elongated groups and extreme values can distort it.
- **Ward hierarchical clustering** begins with one group per person. Merge
  the pair increasing within-group squared error least. The cost for groups
  A and B is `nA·nB/(nA+nB) × ||meanA−meanB||²`. Stop at the requested
  number of groups. Early merges cannot be undone. This fitted hierarchy
  describes the sample and lacks a direct prediction rule for new users.

Silhouette compares average distance within a group `a` with the nearest
other group's average distance `b` via `(b−a)/max(a,b)`. Near zero indicates
overlap. Davies–Bouldin favors small within-group spread relative to distance
between centers. Calinski–Harabasz compares between-group and within-group
variation per degree of freedom. Adjusted Rand index checks agreement of
pair memberships across partitions, allowing for chance and renamed groups.
Even a well-separated partition may change across periods.

## 26. Reading the diagnostics

The learning curve increases training history while keeping validation dates
fixed. A persistent gap suggests checking overfitting and changes over time.
Permutation importance measures the extra validation loss after shuffling
one column. A useful variable can appear weak if another carries the same
information. The plotted spread covers five shuffles and does not measure
uncertainty from drawing a different cohort.

## 27. What boosting changes

Imagine the first model predicts the same chance of being on time for
everyone. A learner with three earlier late attempts may need a lower
estimate. Gradient boosting adds a small correction tree at each step.
Write the running score as `Fₜ(x) = Fₜ₋₁(x) + η fₜ(x)`. Here `η` controls how
strongly each new tree changes the score. For squared error the correction
tracks residuals. For binary log loss the score is in log odds, the gradient
is `p−y` and the local curvature is `p(1−p)`. To obtain a probability use
`1 / (1 + exp(−F))`.

XGBoost uses loss derivatives and penalties on complexity. In a simple L2
regularized leaf the optimal correction is `−sum(gradients)/(sum(curvatures)+λ)`.
Here we capped tree depth. LightGBM grows a high-gain leaf first and we
capped the total leaf count. Both can capture interactions. They can also
specialize in quirks of a particular course. In Phase 6 training Brier losses
near .09 rose above .17 in validation. Different courses and overfitting
can both contribute. The gap alone cannot tell us how much each explains.

We compared fixed grids with identical folds. A hyperparameter such as depth
is a choice about the learning procedure. The best value on validation can
be optimistic after many trials. Repeating an experiment on the same test
period checks the code. A new cohort tests a different question about transfer.

## 28. Rare cases, calibration and useful decisions

The forest correctly recognized more late submissions than LightGBM despite
lower overall accuracy. If the product is supposed to warn people about
missed deadlines, late recall matters. A majority of on-time cases can hide
poor warning coverage. Inverse-frequency weights `n/(2 × class count)` give
each binary class equal total weight during fitting. Weighting can distort
probabilities. Decide the cost of a false alarm before choosing a threshold.

Our sigmoid calibrator fits `p′ = sigmoid(a × log(p/(1−p)) + b)` on later
labels from a second cohort while freezing the original fit. A positive
slope preserves ranking. This explains how Brier loss improved while ROC AUC
stayed unchanged. A probability near .5 indicates ambiguity only if the
underlying probabilities are reliable. Check reliability by period and group.

## 29. One-step forecasting and sequence length

For an observed outcome `yₜ`, update a smoothed history using
`sₜ = α yₜ + (1−α) sₜ₋₁`. Predict the next observation using `sₜ`. With
α .2 the newest diary response contributes 20% and older history 80%.
Initialize with the first observed value. Before any observation use the
training mean. The implementation shifts before smoothing so today's label
cannot predict itself. After a gap this forecasts the next report. We have
no evidence that an unreported day was unproductive.

The boosted models also see recent changes, variability and elapsed days.
For sparse submission histories, `(prior on-time count + 1)/(prior count + 2)`
shrinks extreme rates toward .5. A first success therefore gives 2/3.
This stabilizes the input but the choice of smoothing strength is an assumption.

An LSTM learns gates for writing, retaining and reading a memory cell.
A GRU learns update and reset gates for its hidden state. Both learn many
shared weights over sequences. Sliding one seven-day window forward one day
reuses six observations. The [sequence audit](MODEL_CARDS.md) found only
120 non-overlapping diary blocks with a following label. A simpler forecast
already competed well. Additional sequence evidence would be more useful
than adding recurrent parameters now.

## 30. How three explanations answer different questions

1. Gain measures the training loss reduction credited to splits on a field.
   A variable with many possible cut points has more chances to look useful.
2. Permutation measures how much validation loss rises after shuffling a
   field. Related fields can substitute for each other. Shuffling history
   counts independently of rates can also generate implausible combinations.
3. TreeSHAP assigns contributions to one prediction using the tree structure.
   The baseline plus the signed contributions equals the raw output. For a
   classifier that output is log odds. Add contributions before applying the
   sigmoid. To summarize across people take mean absolute magnitudes, losing
   the direction. The implementation sums dummy columns for one input first.

The submission model relied strongly on assessment weight. That tells us
what the model used. Changing an assignment's weight may leave a particular
learner's behaviour unchanged.

## 31. Two kinds of uncertainty

**Comparison uncertainty.** Subtract the reference loss from the challenger
loss on the same examples. Resample whole people or teams with replacement,
keeping all their observations together. The 2.5th and 97.5th percentiles
of the 1,000 mean differences form an approximate interval. If it spans
zero, the observed ordering could easily change under group resampling.
This omits retraining uncertainty and common shocks across groups.

**Prediction uncertainty.** Freeze a regressor and sort its absolute errors
on a separate calibration period. For desired coverage `q`, take the error
at one-based rank `ceil((n+1)q)` and add and subtract it from each forecast.
This is a split conformal interval. A formal marginal coverage guarantee
depends on exchangeability, which is doubtful for repeated time series.
Report measured coverage and width together. Our diary interval covered
92.35% of ratings but spanned most of the 0–4 scale.
