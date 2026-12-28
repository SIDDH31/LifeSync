"use client";
import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { ArrowRight, Timer, Moon, Flame, CircleCheckBig } from "lucide-react";
import { useApp, Remote } from "@/lib/context";
import { active, duration, isoDay, type Data, type Report } from "@/lib/model";
import { Goals, GoalHighlight } from "./goals";
import { Planify } from "./coach";
import { Origin } from "./ui/origin";
import { Prediction, Stats } from "./common";
import { TaskList, Timeline, Planning } from "./tasks";
import { SchedulePlanner } from "./planner";
import { Learning } from "./learning";
import { Focus, Habits, CheckIn } from "./tracking";
import { Profile } from "./profile";
const Analytics = dynamic(
  () => import("./analytics").then((m) => m.Analytics),
  { loading: Loading },
);
const Trend = dynamic(() => import("./analytics").then((m) => m.Trend), {
  loading: Loading,
});
function Loading() {
  return <p role="status">Loading trends…</p>;
}

// Suggestions are deterministic and never change a task or reserve time.
function nextStep(data: Data, now: number) {
  const open = data.tasks.filter((t) => t.state === "open");
  if (data.sessions.some(active))
    return [
      "focus",
      "Return to your focus timer",
      "You already have a session in progress.",
    ] as const;
  if (data.sessions.some((s) => s.state === "pending"))
    return [
      "focus",
      "Review your last session",
      "Only confirmed minutes count toward focus time.",
    ] as const;
  if (!open.length)
    return [
      "tasks",
      "Choose one task for today",
      "Add an open task with a time estimate to get a suggested block.",
    ] as const;
  const overdue = open.find((t) => t.due_at && Date.parse(t.due_at) <= now);
  if (overdue)
    return [
      "tasks",
      "Review a past deadline",
      "“" +
        overdue.title +
        "” is still open. Update its deadline or mark it complete.",
    ] as const;
  const estimate = open.find((t) => !t.block_minutes);
  if (estimate)
    return [
      "tasks",
      "Estimate your next task",
      "Add a duration to “" +
        estimate.title +
        "” so the planner can find a free block.",
    ] as const;
  if (
    !data.windows.some(
      (w) =>
        w.kind === "available" &&
        Date.parse(w.ends_at) > now &&
        isoDay(data.prefs.zone, new Date(w.starts_at)) <= data.today,
    )
  )
    return [
      "planner",
      "Set your available hours",
      "No available window remains today. Add one or plan for a later day.",
    ] as const;
  const priority = open.sort((a, b) => b.priority - a.priority)[0];
  return [
    "planner",
    "Review your plan",
    "Check that “" +
      priority.title +
      "” fits around your commitments before saving any changes.",
  ] as const;
}
function NextAction() {
  const { data, href } = useApp();
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 60000);
    return () => clearInterval(id);
  }, []);
  const [route, title, why] = nextStep(data, now);
  return (
    <Link className="sheet panel action-card" href={href(route)}>
      <div>
        <Origin kind="rule">Rule-based suggestion</Origin>
        <h2>{title}</h2>
        <p>{why}</p>
      </div>
      <span>
        {"Open " +
          { tasks: "tasks", focus: "timer", planner: "planner" }[route]}
        <ArrowRight />
      </span>
    </Link>
  );
}
function ForecastStatus() {
  const { demo, data, href } = useApp();
  const task = data.commitments.reduce<Data["commitments"][number] | undefined>(
    (last, c) =>
      !last || Date.parse(c.committed_at) > Date.parse(last.committed_at)
        ? c
        : last,
    undefined,
  );
  const focus = data.sessions[0];
  return (
    <section className="panel sheet stack">
      <h2>Personal forecasts</h2>
      {demo ? (
        <p>Forecasts unavailable in demo. The planner uses sample data.</p>
      ) : !data.me.ml_consent ? (
        <p>
          Personal forecasts are off. Enable personal modeling in settings to
          start collecting outcomes for future estimates.
        </p>
      ) : (
        <>
          <p>
            Recording enabled. Commit to a task before starting it and review
            your focus minutes when you stop. Outcomes help evaluate future
            forecasts. A model still needs validation before it can be used.
          </p>
          <small>
            Saved history ·{" "}
            {
              data.commitments.filter((c) => ["yes", "no"].includes(c.state))
                .length
            }{" "}
            resolved commitments ·{" "}
            {data.sessions.filter((s) => s.state === "confirmed").length}{" "}
            reviewed sessions. Training eligibility is checked separately.
          </small>
          <div>
            <h3>Latest commitment</h3>
            {task ? (
              <>
                <small>
                  {data.tasks.find((t) => t.id === task.task_id)?.title} ·{" "}
                  {task.local_date}
                </small>
                <Prediction path={"/commitments/" + task.id} />
              </>
            ) : (
              <p>Commit to a task today to check forecast availability.</p>
            )}
          </div>
          <div>
            <h3>Latest focus session</h3>
            {focus ? (
              <>
                <small>
                  {isoDay(data.prefs.zone, new Date(focus.started_at))} ·{" "}
                  {duration(focus.budget_minutes)} planned
                </small>
                <Prediction path={"/sessions/" + focus.id} />
              </>
            ) : (
              <p>Start a focus session to check forecast availability.</p>
            )}
          </div>
        </>
      )}
      <Link className="text-link" href={href("settings")}>
        Personalization settings <ArrowRight />
      </Link>
    </section>
  );
}
export function View() {
  const { data, screen, href, demo } = useApp();
  const day = data.dashboard.days[0];
  const totalHabits = data.habits.filter(
    (h) => !h.archived && h.started <= data.today,
  ).length;
  switch (screen) {
    case "goals":
      return <Goals />;
    case "tasks":
      return <TaskList />;
    case "planner":
      if (!demo) return <SchedulePlanner />;
      return (
        <div className="columns">
          <Timeline />
          <Planning select />
        </div>
      );
    case "habits":
      return (
        <div className="stack">
          <Habits />
          {!demo && data.me.adaptive && <Learning />}
        </div>
      );
    case "focus":
      return <Focus />;
    case "wellbeing":
      return (
        <div className="columns">
          <CheckIn />
          <Remote<Report> path="/insights?period=week">
            {(report) => <Trend report={report} initial="sleep_minutes" />}
          </Remote>
        </div>
      );
    case "analytics":
      return <Analytics />;
    case "reports":
      return (
        <div className="stack">
          <Analytics weekly />
          {!demo && <ForecastStatus />}
        </div>
      );
    case "settings":
      return <Profile />;
    case "onboarding":
      return <Profile welcome />;
    case "recommendations":
      return <Planify key={data.me.user_id} />;
    default:
      return (
        <div className="stack">
          <NextAction />
          <Stats
            items={[
              {
                icon: <CircleCheckBig />,
                label: "Commitments",
                progress: day.live ? day.live_completed / day.live : undefined,
                value: day.live ? day.live_completed + " / " + day.live : "—",
                hint: "Only tasks you commit to today count.",
              },
              {
                icon: <Timer />,
                label: "Focus time",
                value: duration(day.focus_minutes),
                hint: "Confirmed",
              },
              {
                icon: <Flame />,
                label: "Habits",
                progress: totalHabits ? day.done / totalHabits : undefined,
                value: totalHabits ? day.done + " / " + totalHabits : "—",
                hint: "Done today",
              },
              {
                icon: <Moon />,
                label: "Sleep",
                value: duration(day.sleep_minutes),
                hint: "Last night",
              },
            ]}
          />
          <div className="columns">
            <div className="stack">
              <TaskList short />
              <Habits short />
            </div>
            <div className="stack">
              <GoalHighlight />

              <Timeline short />
              <div className="sheet panel stack">
                <h2>Daily check-in</h2>
                <p className="muted">
                  Energy {day.energy ?? "—"} / 5 · Mood {day.mood ?? "—"} / 5
                </p>
                <Link className="text-link" href={href("wellbeing")}>
                  Log sleep & energy <ArrowRight />
                </Link>
              </div>
            </div>
          </div>
          <Remote<Report> path="/insights?period=week">
            {(report) => <Trend report={report} />}
          </Remote>
        </div>
      );
  }
}
