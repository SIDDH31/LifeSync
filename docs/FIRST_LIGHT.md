# First Light · Local redesign and project review

20 December 2026 · [Progress](../PROGRESS.md) · [Frontend guide](FRONTEND.md) · [Known issues](KNOWN_ISSUES.md)

[Desktop landing](screenshots/first-light.png) · [Mobile landing](screenshots/first-light-mobile.png) · [Desktop Planify](screenshots/planify.png) · [Mobile Planify](screenshots/planify-mobile.png)

## Design and implementation

The new horizon mark, morning and evening landscapes and paper surfaces
connect public pages with the daily workspace. Instrument Serif is used
for display text, Inter for controls, and system monospace fonts for
time. The app uses existing local packages. No new fonts are fetched
from a third party. The small-text ember colors use higher contrast
variants of the brand accent.

Planify stays the first signed-in page. Examples fill the input for
review. They do not send a message. Users can reorder a plan by dragging
or using up and down buttons. They can edit each title and adjust duration
before reviewing and explicitly saving it. Reset asks before clearing an
unsaved plan. The optional Study attachment is still one message only.
The demo supports rules and optional on-device generation. A real AI
response, an experimental study comparison
and a personal forecast have different meanings and labels.

## Route and data map

Paths below omit the common `/api/v1` prefix. The workspace loads
`/me`, `/me/preferences`, `/goals`, `/tasks`, `/habits`, `/sessions`,
`/windows`, `/commitments`, `/dashboard`, `/plans` and dated check-ins
and habit activity. Edits retain ownership checks and version guards.

| Surface | Main component | Additional requests and behavior |
| --- | --- | --- |
| Landing and terms | `page.tsx`, `terms/page.tsx` | Public, no account access. Sample interactions are local. |
| Login and registration | `auth.tsx` | CSRF bootstrap, email challenge and verification through `/auth/*`. |
| Onboarding and settings | `profile.tsx` | Profile, preferences, `/me/consent/ml` and settings-only `/me/history/reset`. |
| Planify | `coach.tsx`, `study-context.tsx` | `POST /coach`, provisional itinerary, goal review and explicit creation. |
| Today | `view.tsx` | Next-action rule, activity lists, timeline and weekly `/insights`. |
| Goals | `goals.tsx`, `goal-draft.tsx` | Goals, linked task events, commitments and focus sessions. |
| Planner | `planner.tsx` | Available and busy windows, daily and weekly plan previews and `/plans/decisions`. |
| Tasks | `tasks.tsx`, `editor.tsx` | Task edits and events, commitments, forecasts and session starts. |
| Habits | `tracking.tsx`, `learning.tsx` | Habit logs, optional prior-day `/habit-activity` reads, adaptive `/insights/learning`. |
| Focus and Check-in | `tracking.tsx` | Session actions, reviews and forecasts, daily `/check-ins` and weekly values. |
| Analytics and Reports | `analytics.tsx` | `/insights`, `/insights/patterns`, outcome review, forecast status and feedback. |

## What was verified

| Check | Observed result |
| --- | --- |
| Web production build | Lint and TypeScript passed. Next emitted 30 static pages including internal framework pages. |
| Browser and frontend logic | 29 passed, including keyboard commands, step ordering, reduced motion, replay and repeated pause and resume. |
| HTTPS with FastAPI and temporary PostgreSQL | 3 passed with simulated identity delivery and isolated fixtures. |
| Database | 28 passed, including migrations, isolation, retention, concurrent operations and training records. |
| API, scheduling and learning | 61 tests passed. Four additional review checks passed, including 61 anonymous operations and concurrent accounts. |
| Research | 31 passed. Eight downloaded inputs verified offline. The study export reproduced 3,314 bytes from the pinned models. |
| Packaging | Four release tests, workflow lint, Ruff, dependency consistency, Docker builds and local health checks passed. |
| Daily Docker rehearsal | Temporary registration, local code, four onboarding steps, task persistence after restart, timer review, real local Qwen planning, Study, follow-up and backup restoration passed. The restored test databases contained one identity, one task and no web sessions. |
| Browser layout | 16 public and sample pages at 320, 375, 390, 430, 768, 1024, 1280, 1440, 1920 and 2560 CSS pixels. All 160 checks found a single primary heading and no page-level horizontal overflow. |
| Automated accessibility | The same 16 pages at 390 light and 1440 dark passed 32 scans using axe-core's selected WCAG tags with reduced motion. Manual accessibility certification is outside these results. |

The seven test groups total 160 tests across separate runs. The layout
checks, scans and Docker rehearsal are counted separately. The
[testing instructions](FRONTEND.md#verify-the-export) cover the browser
suites. The [local guide](LOCAL_TESTING.md) covers Docker.

### Issues resolved during review

- **Authentication consistency.** An unsigned coach request with missing
  fields returned 422 before reaching the session check. The route now
  checks identity in a dependency. The original test passed with 401
  and signed-in invalid inputs still fail validation.
- **Accessibility.** Search and mobile navigation labels differed from
  their visible names. A chart lacked a group role and nearby points
  overlapped. Labels and grouping were corrected before repeating scans.
- **Tooling.** Moved the study exporter path setup ahead of module-level
  constants and checked the resulting export against the existing file.
  The reduced-motion test now checks both headline lines.

### Local performance sample

One headless Chrome run on localhost at 390 × 844 with fourfold CPU
throttling observed largest contentful paint of 852 ms for the landing
page, 1,240 ms for sample Planify and 1,304 ms for sample Today.
The browser recorded 168,558 encoded JavaScript response bytes on landing.
These single observations use local networking and a shared browser
context. They do not establish real-device performance or Lighthouse scores.

### Limits and update status

- npm audit reported no known vulnerabilities. pip-audit found none in
  the installed API test environment. Newer versions were available,
  including Next 16.5.3 versus 16.5.1 and FastAPI 0.168.3 versus 0.168.0
  at check time. Dependency pins were left intact. Retest the export,
  authentication, solver and model compatibility before upgrades.
- The brief informed the redesign. The planner uses reviewable edits,
  not drag booking. There is no swipe-to-delete gesture, task undo toast,
  per-habit monthly editor, stored check-in note, public component gallery
  or new data collection. Consent still uses the existing separate controls.
- Screen readers, physical mobile keyboards, sustained frame rates, public
  hosting, live email and production model quality require separate
  validation. No new model was trained or activated for this redesign.
