"use client";
import Link from "next/link";
import { useEffect, useState, useRef } from "react";
import {
  ArrowRight,
  Check,
  Maximize,
  Flame,
  Trash2,
  Pause,
  Play,
  Square,
  Moon,
  Sun,
  Smile,
} from "lucide-react";
import { all } from "@/lib/api";
import { type HabitActivity, shift, pretty } from "@/lib/model";
import { useApp } from "@/lib/context";
import {
  active,
  elapsed,
  recordKey,
  duration,
  clock,
  type Session,
} from "@/lib/model";
import { Empty, Prediction, OriginalForecast } from "./common";
import { Button } from "./ui/button";

function HabitStreak({ value }: { value: number | undefined }) {
  const label =
    value === undefined
      ? "Unavailable"
      : value + (value >= 30 ? "+" : "") + " day" + (value === 1 ? "" : "s");
  return (
    <small className="streak">
      <Flame />
      {label}
    </small>
  );
}
export function Habits({ short = false }: { short?: boolean }) {
  const { api, data, href, open, busy, run } = useApp();
  const [week, showWeek] = useState(false);
  const [past, setPast] = useState<{ day: string; rows: HabitActivity[] }[]>();
  const [failed, setFailed] = useState(false);
  const today = data.today;
  useEffect(() => {
    if (!week) return;
    let live = true;
    async function load() {
      const days = Array.from({ length: 6 }, (_, i) => shift(today, i - 6));
      const history = await Promise.all(
        days.map(async (day) => ({
          day,
          rows: await all<HabitActivity>(api, "/habit-activity/" + day),
        })),
      );
      if (live) setPast(history);
    }
    load().catch(() => {
      if (live) setFailed(true);
    });
    return () => {
      live = false;
    };
  }, [api, today, week]);
  const habits = data.habits.filter(
    (h) => !h.archived && h.started <= data.today,
  );
  return (
    <section className="panel sheet">
      <div className="row">
        <h2>Daily habits</h2>
        {short ? (
          <Link href={href("habits")} className="text-link">
            View all <ArrowRight />
          </Link>
        ) : (
          <small>
            {habits.filter((h) => data.logs[h.id]?.status === "done").length} /{" "}
            {habits.length} done
          </small>
        )}
      </div>
      {!short && (
        <p className="hint">
          Streaks count consecutive days marked done. An unanswered today keeps
          yesterday’s streak visible.
        </p>
      )}
      {!short && habits.length > 0 && (
        <>
          <button
            className="text-link"
            aria-expanded={week}
            onClick={() => {
              showWeek(!week);
              setFailed(false);
              setPast(undefined);
            }}
          >
            {week ? "Hide last seven days" : "Show last seven days"}
          </button>
          {week && (!past || past.at(-1)?.day !== shift(today, -1)) && (
            <p role="status">
              {failed
                ? "Couldn’t load history. Close and reopen to retry."
                : "Loading your week…"}
            </p>
          )}
        </>
      )}
      {habits.length ? (
        habits.slice(0, short ? 4 : undefined).map((h) => {
          const status = data.logs[h.id]?.status,
            path = recordKey(h.id, data.today);
          const mark = (next: string) =>
            run(() =>
              !next
                ? api.write("DELETE", path)
                : api.write("PUT", path, { status: next }),
            );
          return (
            <div key={h.id} className="line record">
              <button
                aria-label={"Mark " + h.name + " done"}
                aria-pressed={status === "done"}
                className={"tick " + (status === "done" ? "checked" : "")}
                disabled={busy}
                onClick={() => mark(status === "done" ? "" : "done")}
              >
                {status === "done" && <Check />}
              </button>
              <div className="grow">
                <b>{h.name}</b>
                {!short && <HabitStreak value={data.streaks[h.id]} />}
                {week && past?.at(-1)?.day === shift(today, -1) && (
                  <div className="habit-week">
                    {[
                      ...past.map((d) => ({
                        day: d.day,
                        status: d.rows.find((r) => r.id === h.id)?.log?.status,
                      })),
                      { day: today, status },
                    ].map((item) => {
                      const label =
                        item.day +
                        " · " +
                        (item.day < h.started
                          ? "Before start"
                          : (item.status ?? "Unlogged"));
                      return (
                        <span
                          key={item.day}
                          role="img"
                          aria-label={label}
                          title={label}
                        >
                          {pretty(item.day, { weekday: "short" }).slice(0, 1)}
                          <i data-state={item.status}>
                            {item.status === "done"
                              ? "✓"
                              : item.status === "skipped"
                                ? "–"
                                : item.status === "missed"
                                  ? "×"
                                  : "·"}
                          </i>
                        </span>
                      );
                    })}
                  </div>
                )}
              </div>
              {short ? (
                <small>{status || "Not logged"}</small>
              ) : (
                <>
                  <select
                    className="inline-field"
                    aria-label={h.name + " status"}
                    value={status ?? ""}
                    disabled={busy}
                    onChange={(e) => mark(e.target.value)}
                  >
                    <option value="">Not logged</option>
                    <option value="done">Done</option>
                    <option value="missed">Missed</option>
                    <option value="skipped">Skipped</option>
                  </select>
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={"Delete " + h.name}
                    onClick={() =>
                      open({
                        type: "delete",
                        name: h.name,
                        path: "/habits/" + h.id,
                      })
                    }
                  >
                    <Trash2 />
                  </Button>
                </>
              )}
            </div>
          );
        })
      ) : (
        <Empty action={() => open({ type: "habit" })} label="Add habit">
          Start with one small daily habit.
        </Empty>
      )}
    </section>
  );
}

export function CheckIn() {
  const { data, run, api, busy, open } = useApp();
  const day = data.dashboard.days[0];
  const path = "/check-ins/" + data.today;
  const has = [
    day.sleep_minutes,
    day.mood,
    day.energy,
    day.activity_minutes,
  ].some((v) => v != null);
  return (
    <form
      className="sheet panel stack"
      key={JSON.stringify(day)}
      onSubmit={(e) => {
        e.preventDefault();
        const values = new FormData(e.currentTarget);
        const number = (name: string) =>
          values.get(name) ? Number(values.get(name)) : null;
        const sleep =
          number("hours") === null && number("minutes") === null
            ? null
            : (number("hours") ?? 0) * 60 + (number("minutes") ?? 0);
        const body = {
          sleep_minutes: sleep,
          energy: number("energy"),
          mood: number("mood"),
          activity_minutes: number("activity"),
        };
        void run(async () => {
          if (Object.values(body).every((v) => v === null))
            throw Error("Choose at least one answer.");
          if ((sleep ?? 0) > 1440) throw Error("Sleep can’t exceed 24 hours.");
          return api.write("PUT", path, body);
        }, "Check-in saved");
      }}
    >
      <h2>Today’s check-in</h2>
      <p className="muted">
        All answers are optional. Clearing a field removes its previous value.
      </p>
      <h3>
        <Moon />
        Last night’s sleep
      </h3>
      <div className="pair">
        <label>
          Hours
          <input
            type="number"
            name="hours"
            min={0}
            max={24}
            defaultValue={
              day.sleep_minutes == null
                ? ""
                : Math.floor(day.sleep_minutes / 60)
            }
          />
        </label>
        <label>
          Minutes
          <input
            name="minutes"
            type="number"
            min={0}
            max={59}
            defaultValue={
              day.sleep_minutes == null ? "" : day.sleep_minutes % 60
            }
          />
        </label>
      </div>
      {(["energy", "mood"] as const).map((key) => (
        <fieldset key={key}>
          <legend>
            {key === "energy" ? (
              <>
                <Sun />
                Energy
              </>
            ) : (
              <>
                <Smile />
                Mood
              </>
            )}
          </legend>
          <div className="scale">
            {[1, 2, 3, 4, 5, 0].map((n) => (
              <label key={n}>
                <input
                  type="radio"
                  name={key}
                  value={n || ""}
                  defaultChecked={(day[key] ?? 0) === n}
                />
                <span>
                  {n || "Clear"}
                  {n > 0 && (
                    <small aria-hidden="true">
                      {
                        (key === "energy"
                          ? ["Drained", "Tired", "Steady", "Alert", "High"]
                          : ["Low", "Down", "Okay", "Good", "Great"])[n - 1]
                      }
                    </small>
                  )}
                </span>
              </label>
            ))}
          </div>
          <div className="row">
            <small>1 · {key === "energy" ? "Drained" : "Low"}</small>
            <small>5 · {key === "energy" ? "Energized" : "Great"}</small>
          </div>
        </fieldset>
      ))}
      <label>
        Physical activity in minutes
        <input
          type="number"
          name="activity"
          min={0}
          max={1440}
          defaultValue={day.activity_minutes ?? ""}
        />
      </label>
      <div className="flex gap-2">
        <Button disabled={busy}>Save check-in</Button>
        {has && (
          <Button
            type="button"
            variant="ghost"
            onClick={() =>
              open({ type: "delete", path, name: "Today’s check-in" })
            }
          >
            Clear day
          </Button>
        )}
      </div>
    </form>
  );
}
function Countdown({ session }: { session: Session }) {
  const [now, set] = useState(() => Date.now());
  useEffect(() => {
    if (!session.running_since) return;
    const interval = setInterval(() => set(Date.now()), 500);
    return () => clearInterval(interval);
  }, [session.running_since]);
  // Closed intervals survive refresh. A pause closes the current interval
  // without moving the end of the original measurement window.
  const running = session.running_since
    ? Math.max(
        0,
        Math.min(now, Date.parse(session.cutoff_at)) -
          Date.parse(session.running_since),
      )
    : 0;
  const secs = Math.max(
    0,
    Math.ceil(
      ((session.budget_minutes - elapsed(session.timer)) * 60000 - running) /
        1000,
    ),
  );
  return (
    <div className="focus-face" data-paused={session.state === "paused"}>
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <circle cx="50" cy="50" r="47" />
        <circle
          cx="50"
          cy="50"
          r="47"
          pathLength="1"
          strokeDasharray="1"
          strokeDashoffset={1 - secs / (session.budget_minutes * 60)}
        />
      </svg>
      <div className="clock" role="timer" aria-label="Focus time remaining">
        {String(Math.floor(secs / 60)).padStart(2, "0")}:
        {String(secs % 60).padStart(2, "0")}
      </div>
      <small>of {duration(session.budget_minutes)} planned</small>
    </div>
  );
}
export function Focus() {
  const { data, api, busy, run } = useApp();
  const current = data.sessions.find(active);
  const [mins, set] = useState("25");
  const timer = useRef<HTMLElement>(null);
  const [full, inFull] = useState(false);
  const [fullError, displayError] = useState("");
  const activeId = current?.id;
  useEffect(() => {
    if (!activeId) return;
    const sync = () => inFull(document.fullscreenElement === timer.current);
    const key = (e: KeyboardEvent) => {
      if (
        e.key === "f" &&
        !e.repeat &&
        !e.ctrlKey &&
        !e.altKey &&
        !e.metaKey &&
        !(
          e.target instanceof Element &&
          e.target.closest("input,textarea,select,dialog,[role=dialog]")
        )
      ) {
        timer.current?.querySelector<HTMLButtonElement>(".immersive")?.click();
      }
    };
    document.addEventListener("fullscreenchange", sync);
    document.addEventListener("keydown", key);
    const el = timer.current;
    return () => {
      document.removeEventListener("fullscreenchange", sync);
      document.removeEventListener("keydown", key);
      if (el && document.fullscreenElement === el)
        void document.exitFullscreen();
    };
  }, [activeId]);
  const path = "/sessions/" + current?.id;
  const action = (name: string) =>
    run(() => api.write("POST", path + "/actions", { action: name }, path));
  return (
    <div className="columns">
      <section ref={timer} className="sheet panel timer">
        {current ? (
          <>
            <span className="chip">
              {current.state === "paused" ? "Paused" : "Focusing"}
            </span>
            <Countdown session={current} />
            {document.fullscreenEnabled && (
              <Button
                className="immersive"
                variant="ghost"
                size="sm"
                onClick={async () => {
                  try {
                    displayError("");
                    if (document.fullscreenElement)
                      await document.exitFullscreen();
                    else await timer.current?.requestFullscreen();
                  } catch {
                    displayError(
                      "Full screen is unavailable here. Your timer is unchanged.",
                    );
                  }
                }}
              >
                <Maximize />
                {full ? "Exit full screen" : "Full screen"} · F
              </Button>
            )}
            {fullError && <small role="alert">{fullError}</small>}
            <h2>
              {data.tasks.find((t) => t.id === current.task_id)?.title ??
                "Open focus"}
            </h2>
            <p className="muted">
              Session ends at {clock(current.cutoff_at, data.prefs.zone)}.
              Pauses stop the timer but don’t extend the session.
            </p>
            <div className="flex justify-center gap-2 my-6">
              <Button
                disabled={busy}
                onClick={() =>
                  action(current.state === "paused" ? "resume" : "pause")
                }
              >
                {current.state === "paused" ? (
                  <>
                    <Play />
                    Resume
                  </>
                ) : (
                  <>
                    <Pause />
                    Pause
                  </>
                )}
              </Button>
              <Button
                variant="outline"
                disabled={busy}
                onClick={() => action("stop")}
              >
                <Square />
                Stop
              </Button>
            </div>
            <Prediction path={path} />
          </>
        ) : (
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              const value = new FormData(e.currentTarget).get("task");
              void run(() =>
                api.write("POST", "/sessions", {
                  task_id: value || null,
                  budget_minutes: Number(mins),
                }),
              );
            }}
          >
            <h2>Start a focus session</h2>
            <div className="clock">{(mins || "0").padStart(2, "0")}:00</div>
            <div className="flex gap-2 justify-center">
              {[15, 25, 45, 60].map((n) => (
                <Button
                  type="button"
                  key={n}
                  size="sm"
                  variant={Number(mins) === n ? "default" : "outline"}
                  onClick={() => set(String(n))}
                >
                  {n}m
                </Button>
              ))}
            </div>
            <label>
              Minutes
              <input
                type="number"
                min={1}
                max={1440}
                required
                value={mins}
                onChange={(e) => set(e.target.value)}
              />
            </label>
            <label>
              Task
              <select name="task">
                <option value="">Open focus</option>
                {data.tasks
                  .filter((t) => t.state === "open")
                  .map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.title}
                    </option>
                  ))}
              </select>
            </label>
            <Button disabled={busy}>
              <Play />
              Start focus
            </Button>
          </form>
        )}
      </section>
      <section className="panel sheet">
        <h2>Session review</h2>
        <p className="hint">
          Only confirmed time counts. Discard interruptions or confirm zero
          minutes.
        </p>
        {!data.sessions.some((s) => !active(s)) && (
          <Empty>Your finished sessions will appear here.</Empty>
        )}
        {data.sessions
          .filter((s) => !active(s))
          .map((s) => {
            const review = (body: object) =>
              run(
                () =>
                  api.write(
                    "PUT",
                    "/sessions/" + s.id + "/review",
                    body,
                    "/sessions/" + s.id,
                  ),
                "Review saved",
              );
            return (
              <div key={s.id} className="record stack">
                <b>
                  {data.tasks.find((t) => t.id === s.task_id)?.title ||
                    "Open focus"}
                </b>
                <small>
                  {new Date(s.started_at).toLocaleString("en-US", {
                    dateStyle: "medium",
                    timeStyle: "short",
                    timeZone: data.prefs.zone,
                  })}{" "}
                  · {s.state}
                </small>
                {s.state === "pending" ? (
                  <div className="flex flex-wrap gap-1">
                    <Button
                      size="sm"
                      disabled={busy}
                      onClick={() => review({})}
                    >
                      Confirm {Number(elapsed(s.timer).toFixed(1))} min
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={busy}
                      onClick={() => review({ intervals: [] })}
                    >
                      Zero
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      disabled={busy}
                      onClick={() => review({ discard: true })}
                    >
                      Discard
                    </Button>
                  </div>
                ) : (
                  s.confirmed && (
                    <span>{duration(elapsed(s.confirmed))} confirmed</span>
                  )
                )}
                {data.me.ml_consent && s.state !== "discarded" && (
                  <OriginalForecast path={"/sessions/" + s.id} />
                )}
              </div>
            );
          })}
      </section>
    </div>
  );
}
