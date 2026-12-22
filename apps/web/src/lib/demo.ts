/** Fictional, ephemeral playground. This module never makes network requests. */
import type { Transport, Method } from "./api";
import {
  isoDay,
  shift,
  streak,
  toUTC,
  elapsed,
  active,
  type Day,
  type GoalDraft,
  type Session,
  type Task,
  type Habit,
  type Log,
  type WindowSlot,
  type Commitment,
} from "./model";

export function createDemo(): Transport {
  const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  const today = isoDay(zone),
    start = shift(today, -20);
  const at = (t: string) => toUTC(today + "T" + t, zone);
  const me = {
    display_name: "Alex Morgan",
    user_id: "demo",
    ml_consent: false,
    adaptive: false,
  };
  const prefs = {
    zone,
    preferred_start: "09:00",
    strict_hours: false,
    daily_limit: 480,
    break_minutes: 5,
    preferred_end: "12:00",
    retention_days: null,
  };
  const tasks: Task[] = [
    "Prepare design presentation",
    "Read chapter 4",
    "Plan tomorrow’s priorities",
    "Review project notes",
    "Morning walk",
  ].map((title, i) => ({
    id: "t" + i,
    title,
    block_minutes: [45, 30, 15, 30, 20][i],
    priority: [3, 2, 1, 2, 1][i],
    difficulty: 2,
    created_at: shift(today, -i),
    due_at: at(["16:00", "18:00", "21:00", "10:00", "09:00"][i]),
    state: i < 3 ? "open" : "completed",
  }));
  const habits: Habit[] = ["Read 10 pages", "Morning walk", "Drink water"].map(
    (name, i) => ({ id: "h" + i, name, started: start, archived: null }),
  );
  const windows: WindowSlot[] = [
    {
      id: "w1",
      kind: "available",
      starts_at: at("08:00"),
      ends_at: at("22:00"),
    },
    { id: "w2", kind: "busy", starts_at: at("12:00"), ends_at: at("13:00") },
  ];
  const commitments: Commitment[] = tasks.slice(1).map((t) => ({
    id: "c" + t.id,
    committed_at: at("08:00"),
    task_id: t.id,
    local_date: today,
    state: t.state,
    cutoff_at: at("23:59"),
  }));
  const sessions: Session[] = [];
  const logs: Record<string, Log> = {};
  const days: Record<string, Day> = {};
  function day(date: string): Day {
    return (days[date] ??= {
      local_date: date,
      mood: null,
      energy: null,
      activity_minutes: null,
      sleep_minutes: null,
      completed: 0,
      missed: 0,
      unresolved: 0,
      reviewed: 0,
      awaiting_review: 0,
      done: 0,
      habit_missed: 0,
      live: 0,
      live_completed: 0,
      focus_minutes: null,
    });
  }
  for (let i = 0; i <= 20; i++) {
    const date = shift(today, -i);
    Object.assign(day(date), {
      focus_minutes: [75, 100, 65, 145, 110, 55, 90][i % 7],
      reviewed: 2,
      sleep_minutes: [450, 480, 425, 445, 395][i % 5],
      energy: 4,
      mood: 3,
      completed: i ? 2 + (i % 3) : 0,
      missed: i ? i % 2 : 0,
    });
    habits.forEach((h, j) => {
      if (i || j !== 0)
        logs[h.id + date] = {
          local_date: date,
          status: i === 5 + j ? "missed" : "done",
        };
    });
  }
  function report(query: URLSearchParams) {
    const anchor = query.get("start") ?? today;
    const week = query.get("period") === "week";
    const first = week
      ? shift(anchor, -((new Date(anchor + "T12:00Z").getUTCDay() + 6) % 7))
      : query.has("period")
        ? anchor.slice(0, 8) + "01"
        : anchor;
    const rows: Day[] = [];
    for (let d = first; d <= today; d = shift(d, 1)) {
      const row = day(d);
      const records = habits.map((h) => logs[h.id + d]?.status);
      row.done = records.filter((v) => v === "done").length;
      row.habit_missed = records.filter((v) => v === "missed").length;
      if (d === today) {
        row.live = commitments.length;
        row.live_completed = commitments.filter(
          (c) => tasks.find((t) => t.id === c.task_id)?.state === "completed",
        ).length;
        row.focus_minutes =
          75 + sessions.reduce((sum, s) => sum + elapsed(s.confirmed), 0);
        row.reviewed = 2 + sessions.filter((s) => s.confirmed).length;
        row.awaiting_review = sessions.filter(
          (s) => s.state === "pending",
        ).length;
      }
      rows.push(row);
      if (
        !query.has("period") ||
        (week ? rows.length === 7 : shift(d, 1).endsWith("-01"))
      )
        break;
    }
    const sum = (key: keyof Day) =>
      rows.reduce((n, r) => n + Number(r[key]), 0);
    const ratio = (a: number, b: number) => (b ? a / b : null);
    const resolved = sum("completed") + sum("missed");
    const n = rows.filter((r) => r.sleep_minutes != null).length;
    return {
      start: first,
      through: rows.at(-1)?.local_date,
      so_far: rows.at(-1)?.local_date === today,
      days: rows,
      totals: {
        completed: sum("completed"),
        missed: sum("missed"),
        unresolved: 0,
        reviewed: sum("reviewed"),
        awaiting_review: sum("awaiting_review"),
        done: sum("done"),
        habit_missed: sum("habit_missed"),
        live: sum("live"),
        live_completed: sum("live_completed"),
        focus_minutes: rows.some((r) => r.focus_minutes != null)
          ? sum("focus_minutes")
          : null,
        mean_sleep_minutes: ratio(sum("sleep_minutes"), n),
        follow_through: ratio(sum("completed"), resolved),
        outcome_coverage: resolved ? 1 : null,
        habit_adherence: ratio(sum("done"), sum("done") + sum("habit_missed")),
      },
    };
  }
  function preview(ids: string[]) {
    const suggestions = [],
      unplaced = [];
    const busy = windows.filter((w) => w.kind === "busy");
    const free = windows
      .filter((w) => w.kind === "available")
      .sort((a, b) => a.starts_at.localeCompare(b.starts_at));
    let cursor = Date.now();
    for (const t of tasks
      .filter((t) => ids.includes(t.id))
      .sort((a, b) => (a.due_at ?? "z").localeCompare(b.due_at ?? "z"))) {
      let fit = false;
      for (const w of free) {
        let from = Math.max(cursor, Date.parse(w.starts_at));
        const limit = Math.min(
          Date.parse(w.ends_at),
          Date.parse(t.due_at ?? at("23:59")),
          Date.parse(at("23:59")),
        );
        const width = (t.block_minutes ?? 0) * 60000;
        for (const b of [...busy].sort((a, b) =>
          a.starts_at.localeCompare(b.starts_at),
        ))
          if (
            from < Date.parse(b.ends_at) &&
            from + width > Date.parse(b.starts_at)
          )
            from = Date.parse(b.ends_at);
        if (width && from + width <= limit) {
          cursor = from + width;
          suggestions.push({
            task_id: t.id,
            starts_at: new Date(from).toISOString(),
            ends_at: new Date(cursor).toISOString(),
            reason: "availability",
          });
          fit = true;
          break;
        }
      }
      if (!fit)
        unplaced.push({
          task_id: t.id,
          reason: t.block_minutes ? "no_fit" : "missing_duration",
        });
    }
    return { suggestions, unplaced };
  }
  const lists: Record<string, { id: string }[]> = {
    goals: [],
    tasks,
    habits,
    sessions,
    windows,
    commitments,
  };
  function route(path: string, method?: Method, input: object = {}): unknown {
    const [pathname, q] = path.split("?"),
      query = new URLSearchParams(q);
    const [, resource, id, verb, date] = pathname.split("/");
    const body = input as Record<string, string>;
    const now = new Date().toISOString();
    sessions.forEach((s) => {
      if (active(s) && s.cutoff_at <= now) {
        if (s.running_since)
          s.timer.push({ starts_at: s.running_since, ends_at: s.cutoff_at });
        s.state = "pending";
        s.running_since = null;
      }
    });
    if (resource === "me")
      return Object.assign(id === "preferences" ? prefs : me, input);
    if (resource === "dashboard" || resource === "insights")
      return report(query);
    if (resource === "recommendations") return preview(query.getAll("task_id"));
    if (resource === "plans") return [];
    if (resource === "habit-activity") {
      const available = habits.filter((h) => !h.archived && h.started <= id);
      const after = query.get("after");
      const from = after ? available.findIndex((h) => h.id === after) + 1 : 0;
      return available
        .slice(from, from + Number(query.get("limit") || 100))
        .map((h) => ({
          id: h.id,
          log: logs[h.id + id] ?? null,
          etag: null,
          streak: Math.min(
            30,
            streak(
              Array.from(
                { length: 31 },
                (_, i) => logs[h.id + shift(id, -i)]?.status,
              ),
            ),
          ),
        }));
    }
    if (resource === "check-ins")
      return Object.assign(
        day(id),
        method === "DELETE"
          ? {
              sleep_minutes: null,
              mood: null,
              energy: null,
              activity_minutes: null,
            }
          : input,
      );
    if (verb === "forecast")
      return {
        status: "unavailable",
        source: "rules",
        reason: "demo",
        unit: resource === "sessions" ? "minutes" : "probability",
        horizon_at:
          resource === "sessions"
            ? sessions.find((s) => s.id === id)?.cutoff_at
            : at("23:59"),
        outcome: null,
        factors: [],
        value: null,
        guidance:
          resource === "sessions"
            ? "Pick one step for your planned window."
            : "Reserve a block before today’s commitment ends at midnight.",
      };
    if (verb === "logs") {
      if (method === "DELETE") delete logs[id + date];
      else if (method)
        logs[id + date] = {
          local_date: date,
          status: body.status as Log["status"],
        };
      return logs[id + date] ?? null;
    }
    if (resource === "goals" && !id && method === "POST") {
      const draft = input as GoalDraft;
      const steps = draft.steps.map((step, i) => {
        const task = route("/tasks", "POST", {
          title: step.title,
          priority: i ? 2 : 3,
          difficulty: 2,
          block_minutes: step.minutes,
          due_at: toUTC(shift(draft.deadline, 1) + "T00:00", prefs.zone),
        }) as Task;
        return { task_id: task.id, criterion: step.criterion };
      });
      const goal = {
        ...draft,
        steps,
        id: crypto.randomUUID(),
        created_at: now,
      };
      lists.goals.unshift(goal);
      return goal;
    }
    const list = lists[resource];
    if (!list) throw Error("This action requires a real account.");
    if (!id) {
      if (!method) {
        const after = query.get("after");
        const from = after ? list.findIndex((row) => row.id === after) + 1 : 0;
        return list.slice(from, from + Number(query.get("limit") || 100));
      }
      const item = {
        id: crypto.randomUUID(),
        created_at: now,
        state: "open",
        archived: null,
        local_date: today,
        ...input,
      };
      if (resource === "commitments")
        Object.assign(item, { committed_at: now });
      if (resource === "sessions")
        Object.assign(item, {
          state: "running",
          started_at: now,
          running_since: now,
          cutoff_at: new Date(
            Date.now() + Number(body.budget_minutes) * 60000,
          ).toISOString(),
          confirmed: null,
          timer: [],
        });
      list.unshift(item);
      return item;
    }
    const item = list.find((r) => r.id === id);
    if (!item) throw Error("Item no longer exists.");
    if (method === "DELETE") {
      list.splice(list.indexOf(item), 1);
      if (resource === "tasks") {
        const i = commitments.findIndex((c) => c.task_id === id);
        if (i >= 0) commitments.splice(i, 1);
      }
      return;
    }
    if (verb === "events")
      return Object.assign(item, {
        state: (
          {
            complete: "completed",
            reopen: "open",
            defer: "deferred",
            cancel: "cancelled",
          } as Record<string, string>
        )[body.action],
      });
    if (resource === "sessions" && verb) {
      const s = item as Session;
      if (s.running_since)
        s.timer.push({ starts_at: s.running_since, ends_at: now });
      s.running_since = body.action === "resume" ? now : null;
      if (verb === "review") {
        s.state = body.discard ? "discarded" : "confirmed";
        s.confirmed = body.discard ? null : "intervals" in input ? [] : s.timer;
      } else
        s.state =
          body.action === "pause"
            ? "paused"
            : body.action === "resume"
              ? "running"
              : "pending";
      return s;
    }
    return Object.assign(item, input);
  }
  return {
    async read<T>(path: string) {
      return structuredClone(route(path)) as T;
    },
    async write<T>(method: Method, path: string, input?: object) {
      return structuredClone(route(path, method, input)) as T;
    },
  };
}
