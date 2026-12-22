# LifeSync presentation kit

[Project report](PROJECT_REPORT.md) · [Screenshots](screenshots) ·
[ML lifecycle](ML_LIFECYCLE.md) · [Evidence](PHASE_12_AUDIT.md)

## Four-minute demonstration

Use the [local demo](http://localhost:3000/demo/dashboard/) in a fresh tab.
Open the [results table](ML_EXPERIMENTS.md) and [test report](PHASE_12_AUDIT.md)
in two other tabs. All names and entries in the demo are fictional. Rehearse
the date-dependent planner before presenting. Keep the screenshots ready
in case the projector or network fails.

| Time | Show | Suggested narration |
| --- | --- | --- |
| 0:00–0:35 | Dashboard, commitments and focus | “A day can look busy even when an important task slips. I show the time someone confirmed and which promises they kept. Pending reviews stay visible.” |
| 0:35–1:10 | Add a task named Review lab notes, estimate 30 minutes and choose a priority | “A task is a possibility. Committing to finish it today creates a separate outcome I can measure later.” |
| 1:10–1:55 | Daily planner, availability and busy time | “This sample preview illustrates the interaction. The authenticated version compares a constrained solver with a priority-first plan. It protects fixed work and lets the user reject the proposal.” If no time remains, show the conflict and explain the unscheduled result. |
| 1:55–2:30 | Focus timer, start, pause, resume, stop, choose Zero | “A running timer cannot tell whether I was concentrating. I can explicitly confirm zero. Closing the tab without reviewing would leave a missing label.” |
| 2:30–3:05 | Analytics and weekly reports | “I check how much was reported before interpreting a trend. A correlation with a habit could reflect workload or self-selection.” |
| 3:05–3:40 | Show the OULAD table and late recall | “The boosted model improved average probability error but missed about half of late submissions. This target covers recorded assessments. I kept it out of personal forecasts.” |
| 3:40–4:00 | Show the local verification report and release gates | “I tested the prediction pipeline with synthetic accounts and rehearsed deployment and restore locally. A real rollout needs live identity checks and consented evidence.” |

For a technical audience, show the [authenticated browser tests](../apps/web/tests/web.spec.ts)
and the [container rehearsal](../deploy/rehearse.py). Explain which parts are
simulated. Never show environment variables, private logs or account data.

## Interview explanation

> I built LifeSync to turn a task list into a feasible daily plan and to
> measure how it went. The interface uses Next.js, with FastAPI and
> PostgreSQL behind one origin. I separate hard scheduling constraints
> from preferences so the solver can leave work unscheduled when the day is
> full. For ML, I froze features when a decision was made and collected
> outcomes later. I found that an academic dataset could support a timeliness
> experiment but could not answer whether a user would finish a task.
> I kept those models offline, implemented smaller personal models that can
> abstain, and tested the complete path with fictional accounts.
> My next validation step would be a consented comparison against users'
> own historical averages.

## Résumé bullets

Select the two or three most relevant to the role.

- Built a Next.js, FastAPI and PostgreSQL planner with daily and weekly
  OR-Tools scheduling for up to 50 tasks, fixed commitments and editable proposals.
- Reduced habit activity requests from 32 to one in an eight-habit local
  benchmark using a paginated query and per-record edit tokens.
- Evaluated submission timeliness on OULAD with student-disjoint temporal
  splits. LightGBM achieved 0.82289 ROC-AUC and 0.12076 Brier loss on recorded
  attempts, with late recall of 0.49794.
- Implemented opt-in logistic and ridge prediction pipelines with
  decision-time snapshots, abstention, version checks and rollback.
- Packaged a static client and non-root Python API in Docker and verified
  TLS routing, migration replay and a PostgreSQL restore with synthetic accounts.

## Questions to prepare for

**Why separate task completion from focus time?** A task can be finished
quickly. Counting minutes alone could reward slow work. Showing both outcomes
also makes missing reviews easier to understand.

**Why use a constraint solver?** A high-priority task can occupy the only
slot that fits two urgent tasks. The solver can compare combinations.
It must respect fixed events and deadlines even if that leaves work out.

**What happens if optimization times out?** Return a verified feasible
result at least as good as the baseline, or use the priority plan. Label
the result honestly. A feasible answer lacks a proof of optimality.

**What is leakage here?** A completion edit made at noon cannot explain
an 08:00 prediction. Freeze inputs at 08:00 and ensure training labels
were actually known by each training boundary.

**Why measure Brier loss as well as ROC-AUC?** AUC measures ordering.
If two models rank tasks identically but one assigns much more extreme
probabilities, Brier loss can expose the extra cost of overconfidence.

**How do you handle a new user?** Begin with availability, working hours,
deadlines and explicit choices. Show rules while evidence is insufficient.
No personal minimum has been validated for production.

**Why defer deep learning?** Long, regularly observed first-party sequences
are missing. A recurrent network would add complexity without a defensible
test of improvement over simple histories.

**How do you prevent cross-account reads?** Verify the session, bind the
subject within a transaction, restrict database roles and enforce row
policies. Test a second authenticated account as well as anonymous requests.

**What prevents a lost update?** The browser sends the version token of
the displayed record. A stale write receives HTTP 412. Retried creates
use an idempotency key to avoid duplicate actions.

**What was the hardest result to interpret?** Four diary reports appeared
sufficient on validation. The later uncertainty bound crossed zero.
Choosing a larger threshold after inspecting that test would require a
fresh evaluation.

**Is the system production-ready?** It has a local release rehearsal.
Live provider identity, managed database recovery, scale, privacy workflows
and personal model performance remain open.
