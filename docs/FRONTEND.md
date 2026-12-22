# LifeSync web client

See [First Light](FIRST_LIGHT.md) for the component map, verification and remaining limits.

After login or onboarding, **Planify** opens a blank [chat](../apps/web/src/components/coach.tsx).
Choose **Plan** to draft or revise tasks and **Ask** for a text answer.
Earlier proposals collapse on revision. The current draft remains editable
after a question. Enter sends and Shift+Enter adds a line. New chat clears
the thread and ignores late responses. Leaving the page clears the chat.
Review steps before saving. Use the planner for confirmed bookings.
The homepage opens Ask at `/demo/recommendations/?mode=ask`. The demo and
hosted workspace support browser rules and optional on-device generation.
Ask checks deadlines, habits and draft questions against current records.
Plan honors ordered lists after “Steps:” and checks model suggestions for
topic overlap and time limits. If no guide applies, it asks for a list.
The Goals form has a separate browser drafting option.

The [AI notice](../apps/web/src/components/terms.tsx) stays below the
Planify composer even when a study attachment or character count is shown.
The landing page and other workspace screens also show it. The public
[Terms and Conditions](../apps/web/src/app/terms/page.tsx) at `/terms/`
open in another tab to preserve drafts. Sign-in links to the same page.
Local registration displays the agreement notice before **Send code**. There
is no separate record of acceptance or terms version in the database.

When enabled by the daily API, **Study** opens a keyboard-accessible
[attachment dialog](../apps/web/src/components/study-context.tsx).
Change or remove the attachment before sending. The next reply includes
a study tip with an expandable explanation or a reason for abstention.
The attachment clears on send, reset or navigation. The language model
and rules can still provide a draft if a comparison cannot be made.

The current export requires [API 1.7.0](API.md). The dashboard and
Planify link to `/goals/`. Review the [draft](../apps/web/src/components/goal-draft.tsx)
before saving. The [roadmap](../apps/web/src/lib/goals.ts) derives progress
from linked tasks and reserves room for saved goal bookings. Use the daily
planner for time windows and overrides. Weekly previews require a signed-in
account. `/demo/goals/` uses disposable tasks and resets on reload.

The [device adapter](../apps/web/src/lib/local-coach.ts) offers AI drafting
only when the browser reports an available model. The brief stays in the
browser during drafting. Output is limited to editable text and minutes.
Errors use the rule draft with a visible notice. No browser model download,
remote inference, personal history or account credentials are requested.

Phase 8 delivers a static Next.js App Router application. Its
[manifest](../apps/web/package.json) and lockfile pin the frontend packages.
Local development was checked with Node 24 and npm 11.

Phase 13 builds the export in the [web image](../deploy/web.Dockerfile).
The release build hashes its inline scripts before Caddy serves the files.
Run the [deployment rehearsal](DEPLOYMENT.md) to exercise the same-origin
paths and optional browser check. The [portfolio screenshots](screenshots)
show the sample workspace.

For [daily local use](LOCAL_TESTING.md), the web image is built with
`NEXT_PUBLIC_LIFESYNC_LOCAL_MAIL=1` to explain terminal code retrieval.
This public flag only changes text. Authentication still uses FastAPI.

## Explore without an account

From the repository root in PowerShell, run the following commands.

```powershell
Set-Location apps/web
npm ci
npm run dev
```

Open [the local landing page](http://localhost:3000/) and choose **Explore
demo**. The landing preview and every demo page display a sample label.
The [fictional records](../apps/web/src/lib/demo.ts) live in memory. Refreshing
the page resets the demo. It uses a simplified scheduling example, sends no
personal API requests and never supplies prediction numbers. The theme is
the only local storage preference.

## Sign in with the real API

Serve the contents of `apps/web/out/` at the HTTPS origin configured for
[FastAPI](API.md). Route `/api/v1/` requests to that service first. Preserve
cookies, Origin, CSRF, Idempotency-Key, conditional headers and ETags.
Serve each route directory's index, `_next` assets and all exported
`.txt` navigation files. Use `npm run build` so the postbuild step also
provides dot-separated prefetch paths when exporting on Windows. A plain
static server or Next development server alone cannot process sign-ins.

Configure the provider on the API only. No secret, database URL, bearer
token, mail configuration or alternate backend URL is required by the web
build. The [HTTP client](../apps/web/src/lib/api.ts) uses same-origin requests
and fetches fresh private state after mutations. Network failures show an
error or retry control. Authenticated screens never fall back to demo data.
Login and registration check the browser session before offering to send
a code. Existing sessions can open Planify or explicitly sign out. A changed
or expired sign-in session clears the code and rechecks the browser without
automatically resending mail or retrying a logout. A mistyped code can be
corrected in place.
The first workspace read binds the tab to the active session. A session
change requires a reload. Retrying a stale form keeps its original edit
token until fresh data is loaded. Unchanged task deadlines retain the
original instant, including seconds and repeated local hours.

## Workflows

With adaptive planning enabled, Habits can offer one unlogged
habit. Mark done or skip today using the usual habit log. Edit the result
in Habits. Expand **Patterns and feedback** to inspect the evidence.

| Route | Interaction and source |
| --- | --- |
| `/` | First Light hero, Sort / Planify / Schedule walkthrough, daily rituals, FAQ, replay, sign-in and demo links |
| `/login/` and `/register/` | Email challenge, code verification, resend and change email through `/auth/*` |
| `/onboarding/` | Choose name, reporting zone, preferred hours and optional personal modeling |
| `/dashboard/` | Live commitment counts, confirmed focus, habits, sleep, open tasks, timeline and weekly trend |
| `/planner/` | Plan one or seven days, enter available and busy windows, compare proposals with priority first, edit, approve, reject or release blocks |
| `/tasks/` | Create, edit, delete, prioritize, complete, reopen, start a timer and commit to today. A commitment enables a forecast lookup. |
| `/habits/` | Log done, missed, skipped or clear. Count consecutive done days back to a gap or the display limit of 30+. An unanswered today keeps yesterday’s streak. |
| `/focus/` | Pause freezes the remaining focus budget. Resume counts active seconds again. The original session end remains visible and fixed even when paused. |
| `/wellbeing/` | Record optional sleep, energy, mood and activity. Save replaces today’s answers. Clear day deletes the record. |
| `/analytics/` | Choose week or month, move between periods and switch chart metrics. Expand the table for exact daily values. |
| `/recommendations/` | Planify chat, provisional times, step review and explicit save. No automatic booking. |
| `/reports/` | Review weekly totals, coverage, unresolved commitments and latest forecast status. Reconcile outcomes only after cutoff. |
| `/settings/` | Edit profile, preferences, appearance and model consent. Withdrawing consent clears personal model history. |

The [landing route](../apps/web/src/app/page.tsx) pairs the sunrise and
dusk illustrations with [scroll styles](../apps/web/src/app/landing.css).
The header returns on upward scroll. The eight scenes cover the hero,
sorting, Planify, scheduling, daily rituals, suggestion sources, privacy
and closing invitation. Short viewports and reduced motion stack the
chapters. Replay resets examples without touching account records.

The visible navigation names Today, Planner, Focus, Check-in, Reports
and Settings retain the original URLs. On a phone, open More for
secondary pages. On desktop use Ctrl+K or Cmd+K to open quick actions.
The palette lists shortcuts such as G then T for Today. On Tasks,
N focuses quick entry. It creates a 25-minute task with normal priority,
medium difficulty and no deadline. Use Add task to set every field.
F toggles full screen during focus on supported browsers.

The four onboarding steps share a profile form. The consent switches
use their own API calls and take effect immediately. The code input
keeps support for pasting 6–10 digits. Resend has a 30-second cooldown.
The Study attachment still applies to one message. A failed model request
can fall back to a rule draft in Plan mode. Authentication, throttling
and validation errors are surfaced. Ask never fabricates an answer.

Habits reads six prior days only when the user requests the week.
These are paginated reads per day, shared by every visible habit.
Only today's entry is editable here. Analytics groups sleep into eight
equal intervals with a minimum span of eight hours, rounding to the
nearest interval for each energy rating. The table retains exact values.
Three paired records enable the plot for display only.


The dashboard links to a rule-based next action. It checks active or
unreviewed sessions, missing tasks, deadlines, durations and availability.
The planner still checks feasibility. Forecast cards reuse the existing
authenticated forecast endpoints. Retained history counts are descriptive.
They can include records outside the eligible training period.

**Commit to today** on a saved goal step uses the existing task commitment
endpoint. For live commitments and sessions, [advice rules](../apps/web/src/lib/forecast-advice.ts)
can include the linked completion criterion, account for a reserved block
or a paused timer, or use a validated focus estimate or task factor.
Historical views and finished tasks omit live tips. Suggested blocks show
the scheduler's reasons, including any eligible ML priority adjustment.

Each workspace route also has a `/demo/` prefix variant. The calendar
uses the account zone. Weekly and monthly totals come from the report
endpoints. A dash means no measured value. A real zero still renders.
A task forecast is the probability of finishing by the committed local
day boundary. A focus forecast estimates confirmed minutes for the original
session. Both require eligible issued estimates from the service. See the
[measurement rules](MEASUREMENT.md) and [current limits](KNOWN_ISSUES.md).

Phase 9 labels experimental ML estimates and rule-based tips separately.
An available estimate shows the revision and an expandable explanation
of contributing factors, validation support and error. Use **Helpful** or
**Not helpful** to rate the estimate. Press the same button again to
clear it. The rating has no effect on the historical outcome.
**Original forecast** fetches an estimate on demand after a session or
from the past task section of an authenticated report. Weekly and monthly
views group ended windows by local start hour, separate pending reviews
and show error versus the historical baseline when outcomes are available.
The demo keeps sample records separate and never serves ML estimates.

## Personalization controls

**Local testing only.** After [migration 009](DATABASE.md), a new adaptive
interval excludes earlier forecasts from planning. Totals cover retained
reviews during the current opt-in, even after unrelated task deletions.
The panel keys tasks and habits by their stable IDs. The planner reuses
row comparisons during refresh and tracks collection sizes for deletions.
Its preview key includes at most 50 task IDs. The server still verifies
the signed inputs when saving.

Use the same toggles during onboarding or in **Profile & settings**.
Both start off. Enable **Allow personal modeling** to save snapshots for
the two prediction targets. **Learn from my routines and feedback** adds
analysis of subsequent activity and plan responses. Choose preferred
hours to allow timing bonuses. Turn off the first switch to withdraw both
permissions and clear personal model history. Ordinary logs stay available.

On the planner, try **Use supported personal patterns** on and off.
Rate a saved time with **Good time** or **Poor time**. Choose the same
button again to clear it. The original choice is counted separately
from subsequent release. In **Habits**, the evidence panel
shows comparison days, errors, timing feedback, observed focus shares,
repeated deferrals and habit associations where data permits. Weekly
and monthly reports continue to show eligible forecast versions and
observed losses. Small samples are descriptive.

To clear prior activity open **Reset behavioral history**, review the
[scope](DATABASE.md) and type `RESET`. Finish an active timer first.
Both options will be off afterward. These controls require an authenticated
workspace. The demo does not simulate successful training.

## Scheduling in a signed-in workspace

1. Choose **Daily planner**, a start date and either one or seven days.
   Add availability for the relevant dates. Mark classes and meetings
   **Busy**. The account clock applies even if the browser travels.
2. Add tasks with an estimate, priority and difficulty. In **Limits**,
   set a maximum number of work minutes per day, minimum gap between
   tasks and whether preferred hours are mandatory.
3. Select up to 50 open tasks and choose **Generate preview**. Compare the
   planned minutes and busiest day with the priority-first baseline. The
   reasons and comparison describe the original proposal.
4. Edit start times, uncheck unwanted blocks and use **Save selected**.
   **Reject all** records dismissal. Simply leaving discards the preview.
   The server rejects stale changes and invalid times as a batch.
5. To change a future reservation, release it explicitly and preview again.
   An unfinished task returns to the candidate list after its block ends.
   Adding unexpected work leaves saved times intact. A conflict warning
   means an availability or busy window now conflicts with a saved block.

The dashboard also shows saved blocks. Completing a task, recording focus
and committing to a daily outcome are separate actions. The offline demo
retains its simplified same-day preview.

## Design and maintenance

- [Theme tokens](../apps/web/src/app/globals.css) define the light and dark
  palettes, local Inter and Instrument Serif fonts, shared surfaces and
  focus rings. Tailwind handles layout utilities. The
  [workspace layout](../apps/web/src/app/workspace.css) provides the base
  controls and grids. [Journal styles](../apps/web/src/app/journal.css)
  cover responsive navigation, forms, the timer and data views.
  [Planify styles](../apps/web/src/app/planify.css) cover chat and drafts.
  The shared [origin label](../apps/web/src/components/ui/origin.tsx)
  pairs text and icons with ember for AI, teal for estimates and muted
  ink for rules. Small text uses darker ember on light backgrounds.
- The [button](../apps/web/src/components/ui/button.tsx) and
  [dialog](../apps/web/src/components/ui/dialog.tsx) follow the shadcn/ui
  source-component approach with Radix primitives. Lucide icons accompany
  text or accessible labels. Recharts loads on demand and tables provide
  equivalent values. Reduced motion is respected in CSS.
- [First Light illustration source](../apps/web/tools/first-light.cjs)
  renders seeded ridgelines, sun, pines and grain offline. Run
  `node tools/first-light.cjs` from `apps/web` to regenerate the WebP pair
  using the Sharp version installed with Next. No graphics engine runs
  in the client. The original dawn and dusk files are unused.
- The [workspace](../apps/web/src/components/workspace.tsx) owns account
  state, updates, focus recovery, navigation and feedback. Actions and
  presentation are grouped by feature. API response types are maintained in
  [model.ts](../apps/web/src/lib/model.ts). Check them against the server
  OpenAPI schema whenever a response changes.

## Verify the export

The current client uses [API 1.7.0](API.md). After loading the
dashboard date, it requests active habit summaries in pages of 100.
Each row supplies the current log's edit token. A stale edit still fails
with 412 and a new entry still uses `If-None-Match: *`. The separate demo
implements the same read shape using fictional records.

With Python 3 and Chrome installed, run from `apps/web`. To use a different
installed Playwright Chromium channel set `BROWSER_CHANNEL` appropriately.

```powershell
npm run lint
npm run typecheck
npm run build
npm test
```

Run `python -m http.server 4378 --bind 127.0.0.1 --directory out`
in one terminal and `node tools/check-layout.cjs` in another, both from
`apps/web`. This [optional check](../apps/web/tools/check-layout.cjs)
uses Chrome and the copy of axe-core in the pinned ESLint toolchain.
It expects a local static export with no personal sessions.

The [logic tests](../apps/web/tests/model.spec.ts) include local clock
changes, streaks, pagination and missing measurements.
The [browser suite](../apps/web/tests/web.spec.ts) serves the export on
loopback port 4260 and uses one worker. The separate
[HTTPS harness](../apps/web/tests/integration.py) needs the [test environment](../requirements-personal.txt)
and [PostgreSQL tools](DATABASE.md). Run from the repository root after
building the export, with `PG_BIN` set and the API interpreter active.

```powershell
python -m apps.web.tests.integration
```

This starts a temporary loopback server with a one-use certificate and
disposable PostgreSQL database. Supabase HTTP responses are fixtures.
The test logs in through the browser, enables adaptive planning, reviews
a weekly proposal, saves an edited time, reloads, rates and releases it,
then rejects a daily proposal. It verifies the timer, check-in, reports,
review counts, history reset and logout. A second test uses
an isolated [synthetic history](DATASETS.md) to check both numerical
estimates, persisted feedback and later outcome reporting. No real mail is sent.
Run the suites sequentially on resource-constrained machines.
On Windows, keep a preview server's working directory outside `out`.
For example, run `python -m http.server 4278 --bind 127.0.0.1 --directory out`
from `apps/web` so the next build can replace the export.
