"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { CalendarPlus, Check, Pencil, SlidersHorizontal } from "lucide-react";
import { useApp } from "@/lib/context";
import {
  clock,
  duration,
  errorText,
  isoDay,
  localTime,
  pretty,
  shift,
  toUTC,
  type Span,
} from "@/lib/model";
import { Timeline } from "./tasks";
import { Button } from "./ui/button";

type Summary = { scheduled: number; minutes: number; peak_minutes: number };
type Plan = {
  proof: object;
  zone: string;
  status: "optimal" | "feasible" | "priority_fallback" | "empty";
  result: Summary;
  baseline: Summary;
  suggestions: (Span & { task_id: string; reasons: string[] })[];
  unplaced: { task_id: string; reason: string }[];
};

const explanations: Record<string, string> = {
  no_availability: "Add a window of available time.",
  deadline_passed: "The deadline passed. Review it before scheduling.",
  no_fit: "No uninterrupted opening fits your hours, breaks and deadline.",
  already_saved: "This task already has a reserved block.",
  daily_limit: "This would exceed your daily limit.",
  capacity:
    "Other tasks took the remaining space. Try another day or fewer tasks.",
  missing_duration: "Set an estimated duration first.",
  not_open: "This task is no longer open.",
};

export function SchedulePlanner() {
  const { data, busy, open, href } = useApp();
  const { prefs, today } = data;
  const [start, setStart] = useState(today);
  const [days, setDays] = useState(1);
  const [omit, exclude] = useState<string[]>([]);
  const [now, tick] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => tick(Date.now()), 30000);
    return () => clearInterval(timer);
  }, []);
  const active = data.plans.filter((p) => Date.parse(p.ends_at) > now);
  const reserved = new Set(active.map((p) => p.task_id));
  const omitted = new Set(omit);
  const candidates = data.tasks.filter(
    (t) => t.state === "open" && !reserved.has(t.id),
  );
  const ids = candidates.filter((t) => !omitted.has(t.id)).map((t) => t.id);
  const valid =
    start >= today &&
    start <= shift(today, 366) &&
    /^\d{4}-\d\d-\d\d$/.test(start);
  // Reuse the API's existing row comparisons. Counts also catch deletions.
  // No preview can be generated beyond the 50-task selection limit.
  const version = JSON.stringify([
    start,
    days,
    ids.length <= 50 ? ids : null,
    prefs,
    data.planRevision,
    data.tasks.length,
    data.plans.length,
    data.windows.length,
    data.sessions.length,
    data.commitments.length,
    data.me.ml_consent,
    data.me.adaptive,
  ]);
  return (
    <div className="columns">
      <div className="stack">
        <section className="sheet panel stack">
          <div className="row">
            <h2>Plan your time</h2>
            <Link href={href("settings")} className="text-link">
              <SlidersHorizontal />
              Limits
            </Link>
          </div>
          <div className="pair">
            <label>
              Start date
              <input
                type="date"
                min={today}
                max={shift(today, 366)}
                value={start}
                onChange={(e) => setStart(e.target.value)}
              />
            </label>
            <label>
              Plan for
              <select
                value={days}
                onChange={(e) => setDays(Number(e.target.value))}
              >
                <option value="1">One day</option>
                <option value="7">Seven days</option>
              </select>
            </label>
          </div>
          <small>
            {duration(prefs.daily_limit)} per day ·{" "}
            {duration(prefs.break_minutes)} between tasks ·{" "}
            {prefs.strict_hours ? "Preferred hours only" : "Flexible hours"}
          </small>
          <div className="row">
            <h3>Open tasks · {ids.length}</h3>
            <Button
              variant="outline"
              size="sm"
              onClick={() => open({ type: "task" })}
            >
              <CalendarPlus />
              Add task
            </Button>
          </div>
          {candidates.length > 0 ? (
            <div>
              {candidates.map((t) => (
                <div className="row record" key={t.id}>
                  <label className="line">
                    <input
                      type="checkbox"
                      checked={!omitted.has(t.id)}
                      onChange={(e) =>
                        exclude(
                          e.target.checked
                            ? omit.filter((id) => id !== t.id)
                            : [...omit, t.id],
                        )
                      }
                    />
                    <span>
                      {t.title}
                      <small className="block">
                        {t.block_minutes
                          ? duration(t.block_minutes)
                          : "Estimate needed"}{" "}
                        · {["", "Low", "Normal", "High"][t.priority]} priority ·{" "}
                        {["", "Light", "Moderate", "Demanding"][t.difficulty]}
                        {data.plans.some((p) => p.task_id === t.id) &&
                          " · Unfinished"}
                        {t.due_at &&
                          " · Due " +
                            localTime(t.due_at, prefs.zone).replace("T", " ")}
                      </small>
                    </span>
                  </label>
                  <Button
                    size="icon"
                    variant="ghost"
                    aria-label={"Edit " + t.title}
                    onClick={() => open({ type: "task", task: t })}
                  >
                    <Pencil />
                  </Button>
                </div>
              ))}
            </div>
          ) : (
            <p className="muted">
              No unscheduled tasks. Add another task or release a future block
              to replan.
            </p>
          )}
          {active.length > 0 && (
            <details>
              <summary className="cursor-pointer">
                Reserved blocks · {active.length}
              </summary>
              {active
                .sort((a, b) => a.starts_at.localeCompare(b.starts_at))
                .map((p) => (
                  <div className="record row" key={p.id}>
                    <button
                      className="text-link text-left"
                      onClick={() =>
                        setStart(isoDay(prefs.zone, new Date(p.starts_at)))
                      }
                    >
                      {data.tasks.find((t) => t.id === p.task_id)?.title} ·{" "}
                      {localTime(p.starts_at, prefs.zone).replace("T", " ")}
                      {p.conflict && " · Conflict"}
                    </button>
                    {Date.parse(p.starts_at) > now && (
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() =>
                          open({
                            type: "delete",
                            path: "/plans/" + p.id,
                            name:
                              data.tasks.find((t) => t.id === p.task_id)
                                ?.title || "block",
                          })
                        }
                      >
                        Release
                      </Button>
                    )}
                  </div>
                ))}
            </details>
          )}
        </section>
        <Timeline start={valid ? start : today} days={days} now={now} />
      </div>
      <Review
        key={version}
        start={start}
        days={days}
        ids={ids}
        disabled={!valid || busy}
      />
    </div>
  );
}

export function Review({
  start,
  days,
  ids,
  disabled,
}: {
  start: string;
  days: number;
  ids: string[];
  disabled: boolean;
}) {
  const { data, api, run, open, busy } = useApp();
  const [plan, show] = useState<Plan>();
  const [personalized, setPersonalized] = useState(data.me.adaptive);
  const [loading, wait] = useState(false);
  const [error, warn] = useState("");
  const [skip, decline] = useState<string[]>([]);
  const [changes, edit] = useState<Record<string, string>>({});
  const name = (id: string) => data.tasks.find((t) => t.id === id)?.title;
  async function generate() {
    wait(true);
    warn("");
    show(undefined);
    decline([]);
    edit({});
    try {
      show(
        await api.write<Plan>("POST", "/plans/preview", {
          start,
          days,
          task_ids: ids,
          personalized,
        }),
      );
    } catch (e) {
      warn(errorText(e));
    } finally {
      wait(false);
    }
  }
  const kept = plan?.suggestions.filter((s) => !skip.includes(s.task_id)) || [];
  async function save(reject: boolean) {
    if (!plan) return;
    const ok = await run(
      async () => {
        const selected = reject
          ? []
          : kept.map((s) => ({
              task_id: s.task_id,
              starts_at:
                changes[s.task_id] === undefined
                  ? s.starts_at
                  : toUTC(changes[s.task_id], plan.zone, s.starts_at),
            }));
        return api.write("POST", "/plans/decisions", {
          proof: plan.proof,
          selected,
        });
      },
      reject ? "Suggestions rejected" : "Schedule saved",
    );
    if (ok) show(undefined);
  }
  return (
    <section className="sheet panel stack preview-sheet" aria-busy={loading}>
      <h2>Schedule preview</h2>
      {data.me.adaptive &&
        (data.prefs.preferred_start ? (
          <label className="line">
            <input
              type="checkbox"
              checked={personalized}
              disabled={busy || loading}
              onChange={(e) => {
                setPersonalized(e.target.checked);
                show(undefined);
              }}
            />
            Use supported personal patterns
          </label>
        ) : (
          <small>
            Set preferred hours in Limits to enable adaptive timing.
          </small>
        ))}
      <p className="muted">
        Add your availability and mark fixed events as busy. New tasks can fill
        openings. Saved blocks stay put.
      </p>
      {ids.length > 50 && (
        <p role="alert">Select up to 50 tasks per preview.</p>
      )}
      <Button
        disabled={disabled || loading || !ids.length || ids.length > 50}
        onClick={generate}
      >
        {loading
          ? "Comparing schedules…"
          : plan
            ? "Regenerate preview"
            : "Generate preview"}
      </Button>
      {error && <p role="alert">{error}</p>}
      {plan && (
        <>
          <div role="status">
            <h3>
              {plan.status === "priority_fallback"
                ? "Priority fallback"
                : plan.status === "feasible"
                  ? "Best found in time"
                  : plan.status === "optimal"
                    ? "Optimized schedule"
                    : "No blocks available"}
            </h3>
            <p className="muted">
              Proposal · {plan.result.scheduled} tasks ·{" "}
              {duration(plan.result.minutes)} · busiest day{" "}
              {duration(plan.result.peak_minutes)}
            </p>
            <small>
              Priority first · {plan.baseline.scheduled} tasks ·{" "}
              {duration(plan.baseline.minutes)} · busiest day{" "}
              {duration(plan.baseline.peak_minutes)}
            </small>
          </div>
          {plan.suggestions.length > 0 && (
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                void save(false);
              }}
            >
              <small>
                Review times in {plan.zone}. Uncheck a block to reject it.
                Comparisons and reasons refer to the original proposal.
              </small>
              {plan.suggestions.map((s) => {
                const id = s.task_id,
                  checked = !skip.includes(id);
                const local = localTime(s.starts_at, plan.zone);
                return (
                  <article className="suggestion" key={id}>
                    <label className="line">
                      <input
                        type="checkbox"
                        checked={checked}
                        disabled={busy}
                        onChange={(e) =>
                          decline(
                            e.target.checked
                              ? skip.filter((v) => v !== id)
                              : [...skip, id],
                          )
                        }
                      />
                      <b>{name(id)}</b>
                    </label>
                    <p>
                      {pretty(local.slice(0, 10))} ·{" "}
                      {clock(s.starts_at, plan.zone)} –{" "}
                      {clock(s.ends_at, plan.zone)}
                    </p>
                    <small>{s.reasons.join(" · ")}</small>
                    <label>
                      Start · {name(id)}
                      <input
                        type="datetime-local"
                        disabled={!checked || busy}
                        required
                        min={start + "T00:00"}
                        max={shift(start, days - 1) + "T23:59"}
                        value={changes[id] ?? local}
                        onChange={(e) =>
                          edit({ ...changes, [id]: e.target.value })
                        }
                      />
                    </label>
                  </article>
                );
              })}
              <div className="flex flex-wrap gap-2">
                <Button disabled={!kept.length || busy}>
                  <Check />
                  Save selected ({kept.length})
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  disabled={busy}
                  onClick={() => save(true)}
                >
                  Reject all
                </Button>
              </div>
            </form>
          )}
          {plan.unplaced.length > 0 && (
            <div>
              <h3>Needs attention</h3>
              {plan.unplaced.map((t) => (
                <div className="record row" key={t.task_id}>
                  <div>
                    <b>{name(t.task_id)}</b>
                    <p className="muted">{explanations[t.reason]}</p>
                  </div>
                  <Button
                    size="icon"
                    variant="ghost"
                    aria-label={"Adjust " + name(t.task_id)}
                    onClick={() =>
                      open({
                        type: "task",
                        task: data.tasks.find((v) => v.id === t.task_id),
                      })
                    }
                  >
                    <Pencil />
                  </Button>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
}
