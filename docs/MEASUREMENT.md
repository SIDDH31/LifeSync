# Measuring productivity in LifeSync

**Measurement contract v1 · implemented in the Phase 4 database.**
The Phase 9 personal forecasts implement these two labels locally and
still need first-party validation. Ratings never supply outcome labels.

LifeSync can measure effort recorded in the app and progress against a user's
own commitments. It cannot observe attention, quality, impact or the value of
rest. Show the following measures side by side. Never weight them into a
single score or use them to rank people.

| Question | Display | Why it matters |
| --- | --- | --- |
| How much focused effort did I confirm? | Confirmed focus minutes and number of sessions awaiting review | A duration the user can check against the timer |
| Which commitments did I keep? | Completed on time / resolved commitments, with unresolved and withdrawn counts | An outcome independent of time spent |
| How much evidence is there? | Resolved / eligible, confirmed / ended and days with records | Exposes selective logging and incomplete periods |

A user finishing a difficult task quickly can record less time and still
succeed. A long study session can be useful even when the task remains open.
Sleep, habits, mood and energy are separate context. They earn no points
and incur no penalties.

## Confirmed focus minutes

1. At the server-accepted start instant `s`, freeze an integer budget `B`
   in minutes and cutoff `e = s + B minutes`. Use a positive duration up to
   24 hours as an input guard. The window ends at the earlier of stop and
   cutoff. Pausing never moves the cutoff. A user wanting more time starts
   another window.
2. Count running intervals only. Start or resume opens one interval. Pause,
   stop or cutoff closes it. The review screen asks which elapsed intervals
   the user spent on the intended activity. Permit trimming, removing or
   splitting intervals within the original window and an explicit zero.
   Store the confirmed set separately from the original timer history.
3. For reporting period `P`, intersect every confirmed interval with `P` and
   sum the duration of their **union** in seconds. Divide once by 60. Keep
   seconds for calculations and round only the displayed total to one decimal
   minute. Reject overlaps on write. Taking the union also protects against
   accidental duplicate reads.
4. Attribute effort across midnight by actual elapsed time. Count sessions
   for confirmation coverage by their window end or earlier stop in the
   reporting period, including abandoned windows awaiting review. Discarded
   windows leave the denominator and appear as a separate count. Deleted
   records leave all reports. Pending sessions contribute no confirmed time.
5. Show “No confirmed time” for periods without a reviewed window touching
   them. Show zero for explicitly confirmed zero effort. If some sessions are
   pending, show the known total as partial. Never infer the rest of the day.

**Forecast A · MVP experiment.** Just before the first interval runs, predict
the confirmed focused minutes within this specific started window, conditional
on eventual confirmation. One label per reviewed window equals the union of
its confirmed intervals in seconds divided by 60, bounded by `[0, B]`.
A pause or early finish does not change the original budget. Missing,
discarded and deleted outcomes cannot become zero labels. Historical time
outside the window and work never started are outside this prediction.

## Commitment follow-through

A commitment is an explicit promise to finish one open task on the current
local date. A scheduled work block can be just one step in a larger task.
Keep the two concepts separate.

- Freeze the task, local date, zone, commitment instant and **exclusive next
  local midnight** at commitment. One commitment per task per local date.
  A task's optional deadline constrains scheduling independently. This
  measure answers “by day end”, even when the task has an earlier deadline.
- For a closed day, reconstruct task state immediately before cutoff from
  timestamped events. Completed and still complete counts as `yes`. Reopening
  before cutoff reverses it. Reopening after cutoff does not. An explicit
  deferral for that day counts as `no` unless subsequently completed by cutoff.
  A later correction of the historical outcome supersedes the prior answer.
- Resolve events by effective time and then server sequence. Apply a direct
  reconciliation for that date in preference to inferred state. The latest
  explicit correction wins. A deferral followed by a return to open work
  before cutoff requires reconciliation if still unfinished. Cancellation
  withdraws the commitment. Show the current result after correction.
- If neither outcome is established, ask “Was this finished by the end of
  that day?” A confirmed miss is `no`. Silence and a completion logged later
  without evidence of its effective time remain unknown. Allow a separate
  withdrawn state for cancelled commitments and count it visibly. A deleted
  task removes its related commitments and triggers recomputation.
- During an open day display progress counts and distinguish pending work
  from confirmed misses. Use only closed days in the ratios below. Let `Y`
  be yes, `N` no, `U` unknown, and `W` withdrawn. Exclude `W` from eligible
  commitments, and always display it.

```text
eligible = Y + N + U
resolved = Y + N
follow-through among resolved = Y / resolved
outcome coverage = resolved / eligible
possible full-cohort range = Y / eligible to (Y + U) / eligible
```

If a denominator is zero, show “Unavailable” for that statistic. The range
assumes every unknown was missed at one extreme and finished at the other.
It is a missing-data bound, not a statistical confidence interval.

**Forecast B · Version 2 experiment.** At the instant of commitment, estimate
the probability of `yes` by its frozen cutoff among resolved, non-withdrawn
commitments. Emit at most one official forecast per commitment. Log the time
remaining, including for late commitments. Compare like horizons and report
coverage. The result may overstate success if people omit difficult days.
A second commitment to the same task tomorrow is another decision and shares
history with today's decision.

For ML, a yes or no becomes usable only after both the day boundary and
receipt of the evidence establishing that outcome. A review received on
Wednesday about Monday cannot affect a prediction made on Tuesday.

## Reporting rules

- Store instants in UTC. Use half-open intervals `[start, end)` and actual
  elapsed seconds. Focus reports use the selected IANA reporting zone. A
  zone change may regroup time, so display the zone. Commitments, daily
  habits and check-ins retain their recorded local dates and original zone.
- Weeks run Monday through Sunday. Months are calendar months. Combine raw
  counts before dividing. Compare complete periods of the same type. Label
  current periods “so far” and separate open-day counts. Never insert
  unlogged days as zeroes into an average.
- Habit adherence uses `done / (done + missed)` on scheduled dates, with
  skipped and unreported counts alongside it. Sleep is user-reported minutes
  on the wake date. Mood and energy are separate ordered categories. Show
  category counts or medians, with missing counts, never causal interpretations.
- For time-of-day patterns group confirmed windows by local start hour in
  the recorded zone. Show session count, total original budget, confirmed
  minutes and `sum(confirmed seconds) / sum(budget seconds)` for those
  windows. Show pending count by the same start hour. This fraction describes
  observed use of planned time. It is sensitive to budget and task mix.
  Avoid declaring a best hour from sparse or self-selected observations.

## Worked checks

These are hypothetical arithmetic examples for future tests, not a dataset.

| Input | Required result |
| --- | --- |
| A 50-minute window begins at 09:00, pauses 09:15–09:25, stops at 09:45 and the remaining running intervals are confirmed | 15 + 20 = 35 focused minutes. Forecast label 35, original budget 50. |
| Confirmed 23:50–00:10 in one zone with no offset transition | 10 minutes on each date, 20 minutes for the one session label |
| Three completed, one confirmed miss, two unknown, one withdrawn on a closed day | Follow-through 3/4 = 75%, coverage 4/6 ≈ 66.7%, range 3/6 to 5/6, one withdrawal |
| No resolved tasks and two unknown | Follow-through unavailable, coverage 0/2, possible range 0–100% |
| No commitments | Both ratios and range unavailable |
| Completed exactly at the next midnight | Outside the previous day. An unresolved prior commitment still needs reconciliation. |
| One completed out of one resolved on Monday and one out of three on Tuesday | Combined 2/4 = 50%, rather than averaging daily percentages |
| A forgotten timer reaches cutoff | Pending review, no training label. Explicitly confirming zero creates a valid zero label. |
