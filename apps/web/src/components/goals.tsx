"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useEffect } from "react";
import { ArrowRight, Check, Play, Plus, Target, Pencil } from "lucide-react";
import { useApp } from "@/lib/context";
import { roadmap } from "@/lib/goals";
import {
  active,
  clock,
  duration,
  isoDay,
  pretty,
  type Data,
  type Goal,
  type Task,
} from "@/lib/model";
import { DraftGoal, sources } from "./goal-draft";
import { Button } from "./ui/button";
import { Review } from "./planner";
import { Prediction } from "./common";

function useClock() {
  const [now, tick] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => tick(Date.now()), 30000);
    return () => clearInterval(timer);
  }, []);
  return now;
}
export function GoalHighlight() {
  const { data, href } = useApp();
  const now = useClock();
  const goal = activeGoal(data);
  const step = goal && roadmap(goal, data, now).next;
  return (
    <Link className="sheet panel action-card" href={href("goals")}>
      <div>
        <small>
          <Target />{" "}
          {step && goal
            ? "Next step · " + sources[goal.source]
            : "Goal planner"}
        </small>
        <h2>
          {step?.task?.title ??
            (data.goals.length
              ? "Review your goals"
              : "Turn a goal into a plan")}
        </h2>
        <p className="muted">
          {step
            ? step.criterion
            : "Set a deadline and get a first step you can start today."}
        </p>
      </div>
      <span>
        {step ? "View plan" : "Open goals"}
        <ArrowRight />
      </span>
    </Link>
  );
}
function activeGoal(data: Data) {
  const pending = new Set(
    data.tasks
      .filter((t) => t.state === "open" || t.state === "deferred")
      .map((t) => t.id),
  );
  return data.goals.find((g) =>
    g.steps.some((s) => s.task_id && pending.has(s.task_id)),
  );
}
export function Goals() {
  const { data, busy } = useApp();
  const [selected, select] = useState<string | undefined>(
    () => activeGoal(data)?.id,
  );
  const [creating, create] = useState(false);
  const goal = data.goals.find((g) => g.id === selected) ?? data.goals[0];
  if (!goal || creating)
    return (
      <DraftGoal
        close={(id) => {
          if (id) {
            select(id);
            window.scrollTo({ top: 0, behavior: "instant" });
          }
          create(false);
        }}
      />
    );
  return (
    <div className="stack">
      <div className="goal-actions">
        {data.goals.length > 1 && (
          <select
            className="grow min-w-0"
            aria-label="Current goal"
            value={goal.id}
            onChange={(e) => select(e.target.value)}
          >
            {data.goals.map((g) => (
              <option key={g.id} value={g.id}>
                {g.title}
              </option>
            ))}
          </select>
        )}
        <Button
          variant="outline"
          size="sm"
          disabled={busy}
          onClick={() => create(true)}
        >
          <Plus />
          New goal
        </Button>
      </div>
      <GoalPlan key={goal.id} goal={goal} />
    </div>
  );
}
export function GoalPlan({ goal }: { goal: Goal }) {
  const { data, api, run, busy, open, demo, href } = useApp();
  const router = useRouter();
  const now = useClock();
  const { done, rows, next, ids, available, total, missed, through } = roadmap(
    goal,
    data,
    now,
  );
  const zone = data.prefs.zone;
  const task = next?.task;
  const commitment = data.commitments.find(
    (c) => c.task_id === task?.id && c.local_date === data.today,
  );
  const firstMinutes = task?.block_minutes ?? 25;
  const small = Math.min(firstMinutes, available, 15);
  const running = data.sessions.some(active);
  const short = total > goal.weekly_minutes;
  function change(t: Task, action: "complete" | "reopen" | "defer") {
    const path = "/tasks/" + t.id;
    return run(
      () => api.write("POST", path + "/events", { action }, path),
      "Progress updated",
    );
  }
  async function focus(minutes: number) {
    if (
      running ||
      (await run(() =>
        api.write("POST", "/sessions", {
          task_id: task?.id,
          budget_minutes: minutes,
        }),
      ))
    )
      router.push(href("focus"));
  }
  const previewKey = JSON.stringify([
    data.today,
    data.planRevision,
    data.prefs,
    ids,
    data.me.adaptive,
    data.me.ml_consent,
    data.windows.length,
    data.plans.length,
    data.sessions.length,
    data.commitments.length,
  ]);
  return (
    <>
      <section className="sheet panel stack goal-summary">
        <div>
          <small>
            {sources[goal.source]} · Due {pretty(goal.deadline)}
          </small>
          <h2>{goal.title}</h2>
          {goal.starting_point && (
            <p className="muted">Starting point · {goal.starting_point}</p>
          )}
        </div>
        <div className="goal-meter">
          <progress value={done} max={rows.length} aria-label="Goal progress" />
          <b>
            {done} of {rows.length} complete
          </b>
        </div>
        {task && next ? (
          <div className="stack goal-now">
            <div>
              <small>
                {next.missed ? "Revisit today" : "Next action"} ·{" "}
                {duration(task.block_minutes)}
              </small>
              <h3>{task.title}</h3>
              <p>{next.criterion}</p>
            </div>
            <p className="muted">
              {next.saved
                ? "Already on your calendar. Check the saved time below."
                : next.missed
                  ? "This step is unfinished. Review a new time before changing your plan."
                  : "Start here because this is the first unfinished step in your plan."}
            </p>
            <div className="goal-actions">
              {task.state === "deferred" ? (
                <Button disabled={busy} onClick={() => change(task, "reopen")}>
                  Reopen to replan
                </Button>
              ) : (
                <>
                  {(running || firstMinutes <= available || next.saved) && (
                    <Button disabled={busy} onClick={() => focus(firstMinutes)}>
                      <Play />
                      {running
                        ? "Return to timer"
                        : "Focus for " + duration(firstMinutes)}
                    </Button>
                  )}
                  {!running && small > 0 && small < firstMinutes && (
                    <Button
                      disabled={busy}
                      variant="outline"
                      onClick={() => focus(small)}
                    >
                      Start with {duration(small)}
                    </Button>
                  )}
                  {!running && !available && !next.saved && (
                    <small>
                      Weekly budget already booked. Check your calendar first.
                    </small>
                  )}
                </>
              )}
              <Button
                disabled={busy}
                variant="outline"
                onClick={() => change(task, "complete")}
              >
                <Check />
                Mark complete
              </Button>
              {!demo && !commitment && task.state === "open" && (
                <Button
                  disabled={busy}
                  variant="outline"
                  onClick={() =>
                    run(
                      () =>
                        api.write("POST", "/commitments", { task_id: task.id }),
                      "Committed to today",
                    )
                  }
                >
                  Commit to today
                </Button>
              )}
              {task.state === "open" && !next.saved && (
                <Button
                  disabled={busy}
                  variant="ghost"
                  onClick={() => change(task, "defer")}
                >
                  Defer
                </Button>
              )}
            </div>
            {commitment && (
              <Prediction path={"/commitments/" + commitment.id} />
            )}
          </div>
        ) : (
          <h3>
            {done === rows.length
              ? "All steps complete"
              : "Review missing or cancelled steps"}
          </h3>
        )}
      </section>
      <div className="columns">
        <section className="sheet panel stack">
          <h2>Roadmap</h2>
          <small>
            Target dates are suggestions. Saved times are shown in {zone}.
          </small>
          <ol>
            {rows.map(({ task: t, criterion, target, saved }, i) => {
              const complete = t?.state === "completed";
              return (
                <li
                  key={i}
                  className="goal-row"
                  data-complete={complete}
                  data-next={!!t && t.id === task?.id}
                >
                  <span>{complete ? <Check /> : i + 1}</span>
                  <div>
                    <small>
                      {saved
                        ? "Saved · " +
                          pretty(isoDay(zone, new Date(saved.starts_at))) +
                          " · " +
                          clock(saved.starts_at, zone)
                        : pretty(target)}{" "}
                      · {duration(t?.block_minutes)}
                    </small>
                    <h3 className={complete ? "muted line-through" : ""}>
                      {t?.title ?? "Task removed"}
                    </h3>
                    <p className="muted">{criterion}</p>
                    {t && t.state !== "open" && (
                      <Button
                        size="sm"
                        variant="ghost"
                        disabled={busy}
                        onClick={() => change(t, "reopen")}
                      >
                        {t.state} · Reopen
                      </Button>
                    )}
                  </div>
                  {t && (
                    <Button
                      size="icon"
                      variant="ghost"
                      aria-label={"Edit " + t.title}
                      onClick={() => open({ type: "task", task: t })}
                    >
                      <Pencil />
                    </Button>
                  )}
                </li>
              );
            })}
          </ol>
        </section>
        <div className="stack">
          <section className="sheet panel stack">
            <h2>{missed ? "Revise this week" : "Next seven days"}</h2>
            <p>
              {duration(total)} remaining · {duration(available)} of{" "}
              {duration(goal.weekly_minutes)} budget unbooked
            </p>
            {short && (
              <p>
                This work exceeds one week’s budget by{" "}
                {duration(total - goal.weekly_minutes)}. Shorten a task or plan
                another week.
              </p>
            )}
            {goal.deadline < data.today && task && (
              <p>
                The deadline has passed. Review your task dates before
                replanning.
              </p>
            )}
            {!!task && (
              <>
                <p className="muted">
                  {ids.length} {ids.length === 1 ? "step fits" : "steps fit"}{" "}
                  your remaining budget through {pretty(through)}. Calendar
                  availability is checked separately.
                  {rows.some(
                    (r) =>
                      r.task?.state === "deferred" ||
                      (r.task?.state === "open" && !r.task.block_minutes),
                  ) &&
                    " Reopen deferred steps or add missing estimates to include them."}
                </p>
                {!demo && (
                  <>
                    <small>
                      The scheduler can reorder steps. Review dependencies
                      before accepting. Existing bookings stay in place.
                    </small>
                    <div className="goal-actions">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => open({ type: "window" })}
                      >
                        Add availability
                      </Button>
                      <Link className="text-link" href={href("planner")}>
                        Daily planner <ArrowRight />
                      </Link>
                    </div>
                  </>
                )}
              </>
            )}
          </section>
          {!demo && ids.length > 0 && (
            <Review
              key={previewKey}
              start={data.today}
              days={7}
              ids={ids}
              disabled={busy}
            />
          )}
          <Button
            disabled={busy}
            variant="ghost"
            onClick={() => {
              if (
                window.confirm(
                  "Remove this goal? Its tasks, commitments and calendar blocks will stay.",
                )
              )
                void run(
                  () => api.write("DELETE", "/goals/" + goal.id),
                  "Goal removed",
                );
            }}
          >
            Remove goal
          </Button>
        </div>
      </div>
    </>
  );
}
