"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import {
  ArrowRight,
  Check,
  CalendarPlus,
  CalendarMinus,
  CalendarCheck,
  Play,
  Pencil,
  Trash2,
  Plus,
  Lock,
  Flag,
  CalendarClock,
} from "lucide-react";
import { useApp } from "@/lib/context";
import {
  type Task,
  clock,
  pretty,
  isoDay,
  shift,
  duration,
  active,
} from "@/lib/model";
import { Button } from "./ui/button";
import { Empty, Prediction } from "./common";

export function TaskList({ short = false }: { short?: boolean }) {
  const { api, href, open, run, busy, data } = useApp();
  const [quick, setQuick] = useState("");
  const [filter, change] = useState("Open");
  const router = useRouter();
  const tasks = data.tasks
    .filter((t) =>
      short
        ? t.state === "open"
        : filter === "All" || t.state === filter.toLowerCase(),
    )
    .slice(0, short ? 4 : undefined);
  function row(t: Task) {
    const path = "/tasks/" + t.id,
      done = t.state === "completed",
      reopen = done || t.state === "cancelled",
      zone = data.prefs.zone;
    const promise = data.commitments.find(
      (p) => p.task_id === t.id && p.local_date === data.today,
    );
    const due = t.due_at ? isoDay(zone, new Date(t.due_at)) : null;
    return (
      <div className="record task-record" data-priority={t.priority} key={t.id}>
        <div className="line">
          <button
            className={"tick " + (done ? "checked" : "")}
            aria-label={(reopen ? "Reopen " : "Complete ") + t.title}
            disabled={busy}
            onClick={() =>
              run(
                () =>
                  api.write(
                    "POST",
                    path + "/events",
                    {
                      action: reopen ? "reopen" : "complete",
                    },
                    path,
                  ),
                reopen ? "Task reopened" : "Task updated",
              )
            }
          >
            {done && <Check />}
          </button>
          <div className="grow min-w-0">
            <b className={done ? "line-through muted" : ""}>{t.title}</b>
            <div className="meta">
              <Flag className={"priority" + t.priority} />
              {t.state === "cancelled" && <span>Cancelled</span>}
              {t.state === "deferred" && <span>Deferred</span>}
              {t.block_minutes && <span>{duration(t.block_minutes)}</span>}
              {due && (
                <span>
                  {due === data.today
                    ? "Today"
                    : pretty(due, { month: "short", day: "numeric" })}{" "}
                  · {clock(t.due_at!, zone)}
                </span>
              )}
              {promise && (
                <span className="chip">
                  <CalendarCheck />
                  Committed
                </span>
              )}
            </div>
          </div>
          <div className="actions">
            {!short && promise && t.state === "open" && (
              <Button
                variant="ghost"
                size="icon"
                title="Remove commitment"
                aria-label={"Remove commitment · " + t.title}
                disabled={busy}
                onClick={() =>
                  open({
                    type: "delete",
                    path: "/commitments/" + promise.id,
                    name: t.title,
                  })
                }
              >
                <CalendarMinus />
              </Button>
            )}
            {!short && !promise && t.state === "open" && (
              <Button
                variant="ghost"
                size="icon"
                title="Commit to today"
                aria-label={"Commit to today · " + t.title}
                disabled={busy}
                onClick={() =>
                  run(
                    () => api.write("POST", "/commitments", { task_id: t.id }),
                    "Committed to today",
                  )
                }
              >
                <CalendarPlus />
              </Button>
            )}
            {t.state === "open" && (
              <Button
                variant="ghost"
                size="icon"
                aria-label={
                  data.sessions.some(active)
                    ? "Open focus timer"
                    : "Start focus · " +
                      t.title +
                      " · " +
                      duration(t.block_minutes || 25)
                }
                title={
                  data.sessions.some(active)
                    ? "Open focus timer"
                    : "Start " + duration(t.block_minutes || 25) + " focus"
                }
                disabled={busy}
                onClick={async () => {
                  if (
                    data.sessions.some(active) ||
                    (await run(() =>
                      api.write("POST", "/sessions", {
                        budget_minutes: t.block_minutes || 25,
                        task_id: t.id,
                      }),
                    ))
                  )
                    router.push(href("focus"));
                }}
              >
                <Play />
              </Button>
            )}
            <Button
              size="icon"
              variant="ghost"
              aria-label={"Edit " + t.title}
              onClick={() => open({ type: "task", task: t })}
            >
              <Pencil />
            </Button>
            {!short && (
              <Button
                size="icon"
                variant="ghost"
                aria-label={"Delete " + t.title}
                onClick={() => open({ type: "delete", path, name: t.title })}
              >
                <Trash2 />
              </Button>
            )}
          </div>
        </div>
        {!short && promise && (
          <Prediction path={"/commitments/" + promise.id} />
        )}
      </div>
    );
  }
  return (
    <section className="sheet panel">
      <div className="row">
        <h2>{short ? "Open tasks" : "My tasks"}</h2>
        {short ? (
          <Link className="text-link" href={href("tasks")}>
            View all <ArrowRight />
          </Link>
        ) : (
          <select
            className="inline-field"
            aria-label="Task filter"
            value={filter}
            onChange={(e) => change(e.target.value)}
          >
            {["Open", "Completed", "All"].map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        )}
      </div>
      {!short && (
        <p className="hint">
          Use the calendar button to commit to finishing a task today and check
          its completion forecast.
        </p>
      )}
      {!short && (
        <form
          className="task-create"
          onSubmit={async (e) => {
            e.preventDefault();
            if (!quick.trim() || busy) return;
            if (
              await run(
                () =>
                  api.write("POST", "/tasks", {
                    title: quick.trim(),
                    block_minutes: 25,
                    priority: 2,
                    difficulty: 2,
                    due_at: null,
                  }),
                "Task added",
              )
            ) {
              setQuick("");
              change("Open");
            }
          }}
        >
          <input
            id="quick-task"
            aria-label="Quick task title"
            disabled={busy}
            maxLength={200}
            placeholder="Add a task · 25 min"
            value={quick}
            onChange={(e) => setQuick(e.target.value)}
          />
          <Button
            variant="outline"
            size="icon"
            aria-label="Save quick task"
            disabled={busy || !quick.trim()}
          >
            <Plus />
          </Button>
        </form>
      )}
      {tasks.length ? (
        tasks.map(row)
      ) : (
        <Empty label="Add task" action={() => open({ type: "task" })}>
          No {filter.toLowerCase() === "all" ? "" : filter.toLowerCase()} tasks
          here.
        </Empty>
      )}
    </section>
  );
}
export function Timeline({
  short = false,
  start,
  days = 1,
  now,
}: {
  short?: boolean;
  start?: string;
  days?: number;
  now?: number;
}) {
  const { data, open, href, api, run, busy } = useApp(),
    zone = data.prefs.zone;
  const from = start || data.today,
    through = shift(from, days - 1);
  const within = (instant: string) => {
    const d = isoDay(zone, new Date(instant));
    return from <= d && d <= through;
  };
  const events = [
    ...data.plans
      .filter((p) => within(p.starts_at))
      .map((p) => ({
        ...p,
        label: "Saved · " + data.tasks.find((t) => t.id === p.task_id)?.title,
        type: "saved",
      })),
    ...data.windows
      .filter(
        (w) =>
          isoDay(zone, new Date(w.starts_at)) <= through &&
          isoDay(zone, new Date(Date.parse(w.ends_at) - 1)) >= from,
      )
      .map((w) => ({
        ...w,
        label: w.kind === "available" ? "Available" : "Busy",
        type: w.kind,
      })),
    ...data.sessions
      .filter((s) => within(s.started_at))
      .map((s) => ({
        id: s.id,
        starts_at: s.started_at,
        ends_at: s.cutoff_at,
        label:
          "Focus · " +
          (data.tasks.find((t) => t.id === s.task_id)?.title || s.state),
        type: "session",
      })),
    ...data.tasks
      .filter((t) => t.state === "open" && t.due_at && within(t.due_at))
      .map((t) => ({
        id: t.id,
        starts_at: t.due_at!,
        ends_at: "",
        label: "Due · " + t.title,
        type: "due",
      })),
  ].sort((a, b) => a.starts_at.localeCompare(b.starts_at));
  return (
    <section className="sheet panel">
      <div className="row">
        <h2>{days === 7 ? "Week ahead" : "Daily timeline"}</h2>
        {short ? (
          <Link href={href("planner")} aria-label="Open daily planner">
            <CalendarClock />
          </Link>
        ) : (
          <Button
            variant="outline"
            size="sm"
            onClick={() => open({ type: "window", day: from })}
          >
            Add window
          </Button>
        )}
      </div>
      <p className="hint">
        {from === data.today ? "Today" : pretty(from)}
        {days === 7 ? " – " + pretty(through) : ""} · {zone}
      </p>
      {events.length ? (
        events.slice(0, short ? 4 : undefined).map((w) => (
          <div className="time-row" key={w.id}>
            <time dateTime={w.starts_at}>
              {days > 1 && (
                <>
                  {pretty(isoDay(zone, new Date(w.starts_at)), {
                    weekday: "short",
                    day: "numeric",
                  })}
                  <br />
                </>
              )}
              {clock(w.starts_at, zone)}
            </time>
            <div className={w.type}>
              <b>
                {w.type === "busy" && <Lock className="inline mr-1" />}
                {w.label}
              </b>
              {!short && w.type === "saved" && (
                <div
                  className="flex flex-wrap gap-2 my-1"
                  role="group"
                  aria-label={"Rate timing for " + w.label}
                >
                  {(["helpful", "unhelpful"] as const).map((rating) => {
                    const checked =
                      data.plans.find((p) => p.id === w.id)?.rating === rating;
                    const path = "/plans/" + w.id;
                    return (
                      <Button
                        key={rating}
                        size="sm"
                        disabled={busy}
                        variant={checked ? "default" : "outline"}
                        aria-pressed={checked}
                        onClick={() =>
                          run(
                            () =>
                              api.write(
                                "PUT",
                                path + "/feedback",
                                { rating: checked ? null : rating },
                                path,
                              ),
                            "Timing feedback saved",
                          )
                        }
                      >
                        {rating === "helpful" ? "Good time" : "Poor time"}
                      </Button>
                    );
                  })}
                </div>
              )}
              {"conflict" in w && w.conflict === true && (
                <small className="font-semibold">
                  Calendar conflict · still reserved
                </small>
              )}
              {!short &&
                "response" in w &&
                now &&
                Date.parse(w.starts_at) > now && (
                  <Button
                    size="icon"
                    variant="ghost"
                    aria-label={"Release " + w.label}
                    title="Release block"
                    onClick={() =>
                      open({
                        type: "delete",
                        name: w.label,
                        path: "/plans/" + w.id,
                      })
                    }
                  >
                    <Trash2 />
                  </Button>
                )}
              {w.ends_at && (
                <small>
                  {w.type === "session" ? "Cutoff" : "Until"}{" "}
                  {clock(w.ends_at, zone)}
                </small>
              )}
              {!short && ["available", "busy"].includes(w.type) && (
                <Button
                  size="icon"
                  variant="ghost"
                  aria-label={"Remove " + w.label}
                  onClick={() =>
                    open({
                      type: "delete",
                      name: w.label,
                      path: "/windows/" + w.id,
                    })
                  }
                >
                  <Trash2 />
                </Button>
              )}
            </div>
          </div>
        ))
      ) : (
        <Empty
          label="Add availability"
          action={() => open({ type: "window", day: from })}
        >
          Add your free and busy hours to start planning.
        </Empty>
      )}
    </section>
  );
}
export function Planning({ select = false }: { select?: boolean }) {
  const { data, open, href, demo } = useApp();
  const tasks = data.tasks.filter((t) => t.state === "open");
  const [omit, set] = useState<string[]>([]);
  const selected = tasks.filter((t) => !omit.includes(t.id)).slice(0, 50);
  const query = new URLSearchParams(selected.map((t) => ["task_id", t.id]));
  return (
    <section className="sheet panel">
      <div className="row">
        <h2>Suggested blocks</h2>
        <Link href={href("planner")} className="text-link">
          Planner <ArrowRight />
        </Link>
      </div>
      <p className="hint">
        {demo
          ? "Rule-based preview · Sign in for weekly optimization and saved blocks."
          : "Today’s preview · Review, edit and save blocks in the planner."}
      </p>
      {select && tasks.length > 0 && (
        <div className="choices">
          {tasks.map((t) => (
            <label key={t.id}>
              <input
                type="checkbox"
                checked={!omit.includes(t.id)}
                onChange={() =>
                  set(
                    omit.includes(t.id)
                      ? omit.filter((v) => v !== t.id)
                      : [...omit, t.id],
                  )
                }
              />
              {t.title}
            </label>
          ))}
        </div>
      )}
      {selected.length ? (
        <>
          <Blocks query={query.toString()} />
          {tasks.length - omit.length > 50 && (
            <small>Showing the first 50 selected tasks.</small>
          )}
        </>
      ) : (
        <Empty action={() => open({ type: "task" })} label="Add task">
          Choose open tasks for your plan.
        </Empty>
      )}
    </section>
  );
}
import { Remote } from "@/lib/context";
import type { Plan } from "@/lib/model";
function Blocks({ query }: { query: string }) {
  const { data, open } = useApp();
  const name = (id: string) => data.tasks.find((t) => t.id === id)?.title;
  const reasons: Record<string, string> = {
    no_fit: "No free block fits before cutoff.",
    deadline_passed: "The deadline has passed.",
    missing_duration: "Add an estimate.",
    no_availability: "Add availability in the planner.",
    not_open: "This task isn’t open.",
    preferred_time: "Fits your preferred hours",
    deadline: "Fits before the deadline",
    availability: "Fits your available time",
    capacity: "Another task needs this time.",
    already_saved: "Already reserved in the planner.",
    daily_limit: "Exceeds the daily limit.",
  };
  return (
    <Remote<Plan> path={"/recommendations?" + query}>
      {(plan) => (
        <>
          {plan.suggestions.map((s) => (
            <article className="suggestion" key={s.task_id}>
              <b>{name(s.task_id)}</b>
              <p>
                {clock(s.starts_at, data.prefs.zone)} –{" "}
                {clock(s.ends_at, data.prefs.zone)}
              </p>
              <small>{s.reasons?.join(" · ") || reasons[s.reason]}</small>
            </article>
          ))}
          {plan.unplaced.map((t) => (
            <div className="record row" key={t.task_id}>
              <div>
                <b>{name(t.task_id)}</b>
                <p className="muted">{reasons[t.reason]}</p>
              </div>
              <Button
                variant="ghost"
                size="icon"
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
        </>
      )}
    </Remote>
  );
}
