"use client";
import { Remote, useApp } from "@/lib/context";
import { pct, pretty, recordKey } from "@/lib/model";
import { Check, ChevronDown } from "lucide-react";
import { Button } from "./ui/button";

type Comparison = {
  name: string;
  first: number;
  second: number;
  n_first: number;
  n_second: number;
};
type Evidence = {
  signal: "focus" | "completion" | "feedback";
  bucket: number;
  days: number;
  mean: number;
  compared: number;
  loss: number | null;
  baseline: number | null;
  enabled: boolean;
};
type Report = {
  habit_prompt: {
    id: string;
    name: string;
    done: number;
    missed: number;
  } | null;
  adaptive: boolean;
  since: string;
  evidence: Evidence[];
  drift: { target: string; feature: string; alert: boolean; pairs: number }[];
  deferred: { id: string; title: string; days: number }[];
  habits: (Comparison & { id: string })[];
  focus: Comparison | null;
  reviews: {
    accepted: number;
    edited: number;
    dismissed: number;
    released: number;
    helpful: number;
    unhelpful: number;
  } | null;
};
const weekday = [
  "",
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
];
function label(e: Evidence) {
  if (e.signal === "completion") return "Commitments · " + weekday[e.bucket];
  return (
    (e.signal === "focus" ? "Focus" : "Timing feedback") +
    " · " +
    String(e.bucket).padStart(2, "0") +
    ":00"
  );
}

export function Learning() {
  const { data, run, api, busy } = useApp();
  return (
    <Remote<Report> path="/insights/learning">
      {(r) => {
        if (!r.adaptive || !r.reviews) return <p>Adaptive planning is off.</p>;
        const alerts = r.drift.filter((d) => d.alert);
        const blocked = (e: Evidence) =>
          alerts.some((d) => e.signal === "feedback" || d.target === e.signal);
        const eligible = r.evidence.filter((e) => e.enabled && !blocked(e));
        const hours = r.evidence
          .filter((e) => e.signal === "focus")
          .sort((a, b) => b.mean - a.mean);
        const { reviews, focus } = r;
        const habit = r.habit_prompt;
        return (
          <section className="panel sheet habit-guide">
            {habit && !data.logs[habit.id] && (
              <article>
                <div>
                  <small>Daily habit · Rule-based suggestion</small>
                  <h2>{habit.name}</h2>
                  <p>
                    {habit.missed > habit.done
                      ? "Try a smaller version today, or take a break if you need one."
                      : habit.done
                        ? "If it fits, repeat this habit at your next natural break."
                        : "Pick a regular cue, like finishing breakfast, to try this habit."}
                  </p>
                  <small>
                    Previous 7 days · {habit.done} done · {habit.missed} missed
                  </small>
                </div>
                <div className="flex flex-wrap gap-2">
                  {(["done", "skipped"] as const).map((status) => (
                    <Button
                      key={status}
                      disabled={busy}
                      size="sm"
                      variant={status === "done" ? "default" : "outline"}
                      onClick={() =>
                        run(
                          () =>
                            api.write("PUT", recordKey(habit.id, data.today), {
                              status,
                            }),
                          "Habit updated",
                        )
                      }
                    >
                      {status === "done" ? (
                        <>
                          <Check />
                          Mark done
                        </>
                      ) : (
                        "Skip today"
                      )}
                    </Button>
                  ))}
                </div>
              </article>
            )}
            <details>
              <summary>
                Patterns and feedback <ChevronDown />
              </summary>
              <div className="stack">
                <div>
                  <p className="muted">
                    Learning since {pretty(r.since)}. These are associations.
                    Your task mix or what you chose to record could explain
                    them.
                  </p>
                </div>
                {alerts.length > 0 && (
                  <p role="status">
                    Your usual hours or planned durations shifted for{" "}
                    {[...new Set(alerts.map((a) => a.target))].join(" and ")}.
                    Related suggestions are paused while the pattern changes.
                  </p>
                )}
                {hours.length > 1 && (
                  <article className="suggestion">
                    <b>Highest observed focus share</b>
                    {hours
                      .filter((h) => h.mean === hours[0].mean)
                      .slice(0, 3)
                      .map((h) => (
                        <p key={h.bucket}>
                          {label(h)} · {pct(h.mean)} of planned time confirmed
                          across {h.days} days
                        </p>
                      ))}
                    <small>
                      Recent reviewed sessions only. Time spent does not measure
                      work quality.
                    </small>
                  </article>
                )}
                {focus && (
                  <p>
                    Average focus share was {pct(focus.first)} across{" "}
                    {focus.n_first} sessions linked to tasks and{" "}
                    {pct(focus.second)} across {focus.n_second} without a task.
                  </p>
                )}
                {r.deferred.map((t) => (
                  <p key={t.id}>
                    You postponed <b>{t.title}</b> on {t.days} different days.
                  </p>
                ))}
                {r.habits.map((h) => (
                  <div className="record" key={h.id}>
                    <b>{h.name}</b>
                    <p>
                      On days marked done, you completed an average of{" "}
                      {pct(h.first)} of resolved commitments ({h.n_first} days).
                      On days marked missed, it was {pct(h.second)} (
                      {h.n_second} days).
                    </p>
                  </div>
                ))}
                <div>
                  <h3>Schedule feedback</h3>
                  <small>
                    Retained reviews since you last enabled adaptive planning.
                  </small>
                  <p>
                    {reviews.accepted} accepted · {reviews.edited} edited ·{" "}
                    {reviews.dismissed} rejected
                  </p>
                  <small>
                    {reviews.released} later released · Good time (
                    {reviews.helpful}) · Poor time ({reviews.unhelpful})
                  </small>
                </div>
                <div>
                  <h3>What guides your next plan</h3>
                  {!data.prefs.preferred_start ? (
                    <p>Choose preferred hours to use adaptive suggestions.</p>
                  ) : eligible.length ? (
                    eligible.map((e) => (
                      <p key={label(e)}>
                        {label(e)} · stronger results across {e.compared}{" "}
                        comparison days
                      </p>
                    ))
                  ) : (
                    <p>
                      Preferences and rules guide timing until a pattern
                      improves on your usual average across later days.
                    </p>
                  )}
                  <small>
                    Use the planner switch to compare with rules alone. Your
                    limits and reserved blocks always apply.
                  </small>
                </div>
                {r.evidence.length > 0 && (
                  <details>
                    <summary className="cursor-pointer">
                      Review the evidence
                    </summary>
                    <p className="muted">
                      Last 16 weeks of closed days. Lower squared error means a
                      closer estimate. Comparisons use earlier observations
                      only.
                    </p>
                    {r.evidence.map((e) => (
                      <div className="record" key={label(e)}>
                        <b>{label(e)}</b>
                        <p>
                          {e.days} recorded days · {e.compared} comparisons
                        </p>
                        {e.loss !== null && e.baseline !== null && (
                          <small>
                            Pattern {e.loss.toFixed(3)} · usual average{" "}
                            {e.baseline.toFixed(3)}
                          </small>
                        )}
                      </div>
                    ))}
                  </details>
                )}
              </div>
            </details>
          </section>
        );
      }}
    </Remote>
  );
}
