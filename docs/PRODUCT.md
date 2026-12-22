# Product scope and user journeys

**Phase 1 product proposal · 11 December 2026.** The database subset was
authorized separately. The [Phase 7 backend](API.md) includes both forecast
lookups and monthly reports. The [Phase 8 client](FRONTEND.md) implements
tracking screens and previews. Phase 9 integrates both forecast paths
locally, with real release still gated by [model evidence](MODEL_CARDS.md).
Phase 10 brings forward daily and weekly optimization, minimum breaks,
editable acceptance and replanning for local use. Calendar sync is still
proposed. Phase 11 adds consented patterns, timing feedback, history
reset and an offline weekly candidate job. No pilot is active.
The original release matrix below describes the
future user experience. Remaining MVP decisions are tracked in the [log](DECISIONS.md).

The first release should answer three questions. What can I realistically fit
in today? What did I actually work on? Which parts of my history are useful
when I plan again? A person should get value on day one, even with predictive
features turned off.

## Release boundaries

Read each column as additions to the previous release. The MVP is a
responsive web app for one person per account, initially an online private
pilot. The versions describe product scope. The [phases](../ROADMAP.md)
describe the order of engineering work. The [Phase 13 report](PROJECT_REPORT.md)
compares each original capability with the working application and lists gaps.

| Capability | Minimum viable product (MVP) | Version 2 | Long-term options |
| --- | --- | --- | --- |
| Registration and authentication | Explicit registration, email code sign-in, logout, profile, export and deletion | Additional sign-in methods and session management UI | Passkeys and device management |
| Personal dashboard | Today’s plan, confirmed focus minutes, task outcomes, coverage and next action | Monthly comparisons and goal views | Custom views across devices |
| Daily tasks | Create, edit, prioritize, estimate, set deadline, commit, complete, defer, reopen or delete | Recurring tasks, dependencies and subtasks | Import from work or study tools |
| Habits | Daily yes/no habits with optional skip, missed and unreported states | Custom frequencies and reminders | Context-sensitive prompts |
| Sleep, mood and energy | Optional manual daily check-in, editable and deletable | Opt-in association views with sample counts | Consented wearable import |
| Focus sessions | One fixed window at a time, pause, resume, finish, confirm, correct or discard | Templates and interruption categories | Offline synchronization |
| Productivity prediction | Evaluate an opt-in personal focus-duration model. Show an estimate at session start only if validated | Separately evaluated planning-time forecasts | Sequence models if supported by data |
| Task completion probability | Capture explicit day commitments and outcomes | Calibrated chance of finishing a committed task by day end, subject to validation | Multi-day forecasts with dependencies |
| Behavioural patterns | Weekly counts and observed focus by time of day with coverage | Compare similar sessions across weeks and contexts | User-controlled experiments to test hypotheses |
| Intelligent scheduling | Explainable constraints, editable same-day suggestions and unscheduled list | Multiple blocks, breaks, replanning and optional forecast ranking | Multi-day optimization and calendar sync |
| Personalized recommendations | Explain a feasible next block using explicit preferences, time and deadline | Suggestions grounded in supported personal patterns, with feedback | Evaluate adaptive interventions with consent |
| Weekly and monthly insights | Weekly review and prior full week | Monthly review and prior full month | Longer-term changes and seasonality |
| Continuous model personalization | Preferences apply immediately. Review personal models in batches | Monitored recurring evaluation and promotion with rollback | Investigate incremental updates if drift warrants them |

The MVP limits input burden to a task, available time and a session
confirmation for the core workflow. Habits, wellness data and model training
are optional. No employer dashboard, social ranking, diagnosis, autonomous
calendar edits, third-party LLM calls or cross-account model training.

## User journey

```mermaid
flowchart LR
    A[Register or sign in] --> B[Confirm timezone and preferences]
    B --> C[Choose tasks and free time]
    C --> D[Review proposed blocks]
    D -->|Edit or accept| E[Today]
    D -->|No fit| C
    E --> F[Start a focus window]
    F --> G[Confirm minutes and update task]
    G --> E
    E --> H[Review commitments and weekly patterns]
    H --> C
```

1. **Welcome and settings.** Explain which data stays in the account. Ask
   for the time zone and optionally preferred work hours. Leave ML off by
   default. Show an empty day with an option to add a task.
2. **Today.** Enter a task, the desired length of its next work block, and
   availability. Add a class or meeting as busy time. Explicitly commit
   chosen tasks for today. A suggested block alone never creates a commitment.
3. **Plan.** Preview suggestions, see reasons and conflicts, edit, pin,
   reject or accept. Allow manual use without generating a plan.
4. **Focus.** Start from a task or independently. Show the end time and any
   validated estimate. Recover state after reload. Confirm or trim active
   time and record task completion separately. A timer cannot infer success.
5. **Reflect.** Optionally check habits and log sleep, mood or energy.
   Reconcile unresolved commitments after day end. View weekly results with
   missing observations visible. Correct, export or delete history in settings.

## Walkthroughs and acceptance cases

These are design exercises with illustrative times, not results from users.

| Scenario | Expected behaviour and design implication |
| --- | --- |
| Student preparing for an exam | Availability 16:00–18:00, class 16:30–17:00, 45-minute revision block due at 18:00. Only the second free interval fits. Suggest 17:00–17:45. If the student confirms 35 focused minutes and the assignment is still open, show 35 minutes and leave the assignment open. |
| Professional managing meetings | A pinned call ends at 11:30. A 45-minute report block due at noon cannot fit between 11:30 and 12:00. Explain the shortfall, retain the call and let the user choose a smaller block or change the deadline. Never silently shorten the task. |
| New or privacy-conscious user | With no history or ML consent, allow all core actions. Show preferences as the reason for a suggestion, no forecast, and an empty history. Skipping every check-in must still work. |
| Lost connection | A reloaded timer uses the server record. A retried start cannot create a second session. A late pause that never reached the server requires a visible correction before confirmation. |
| Schedule changed in another tab | Reject stale acceptance. Reload current commitments and offer another preview. No partial writes or moving pinned work. |
| Withdrawal and deletion | Disable serving immediately, cancel pending training, remove derived records and let the user keep ordinary tracking. Account deletion also removes source data. |

## Release checks to implement later

- Walk the two primary journeys on mobile and desktop using keyboard alone,
  readable focus states, labeled inputs and text alternatives for every chart.
  Do not rely on colour to convey missing data or conflicts.
- Verify correct ownership, concurrent writes, elapsed time across clock
  changes, retries, exports, deletion and restore. Exercise the full workflow
  with authentication available and ML unavailable.
- Compare the dashboard with the worked [measurement cases](MEASUREMENT.md).
  Mark partial periods. Never display a made-up estimate to fill an empty card.
- Measure whether users can finish planning, whether suggestions are edited
  or rejected and why, and whether logging is burdensome in a consented pilot.
  Test usefulness separately from prediction accuracy. No pilot has occurred.
