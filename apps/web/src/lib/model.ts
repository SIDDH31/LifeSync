export type Profile = {
  user_id: string;
  study_models?: boolean;
  cloud_coach?: boolean;
  display_name: string | null;
  ml_consent: boolean;
  adaptive: boolean;
};
export type Preferences = {
  zone: string;
  strict_hours: boolean;
  daily_limit: number;
  break_minutes: number;
  preferred_start: string | null;
  preferred_end: string | null;
  retention_days: number | null;
};
export type Task = {
  id: string;
  title: string;
  block_minutes: number | null;
  priority: number;
  difficulty: number;
  due_at: string | null;
  created_at: string;
  state: "open" | "deferred" | "completed" | "cancelled";
};
export type Commitment = {
  committed_at: string;
  id: string;
  task_id: string;
  local_date: string;
  state: string;
  cutoff_at: string;
};
export type Habit = {
  id: string;
  name: string;
  started: string;
  archived: string | null;
};
export type Log = { status: "done" | "missed" | "skipped"; local_date: string };
export type HabitActivity = {
  id: string;
  log: Log | null;
  etag: string | null;
  streak: number;
};
export type Daily = {
  sleep_minutes: number | null;
  energy: number | null;
  mood: number | null;
  activity_minutes: number | null;
};
export type Span = { starts_at: string; ends_at: string };
export type Booking = Span & {
  rating: "helpful" | "unhelpful" | null;
  id: string;
  task_id: string;
  proposed_start: string;
  response: "accepted" | "edited";
  conflict: boolean;
};
export type WindowSlot = Span & { kind: "busy" | "available"; id: string };
export type Session = {
  id: string;
  task_id: string | null;
  started_at: string;
  cutoff_at: string;
  budget_minutes: number;
  running_since: string | null;
  state: "running" | "paused" | "pending" | "confirmed" | "discarded";
  timer: Span[];
  confirmed: Span[] | null;
};
export type Forecast = {
  source: "ml" | "rules";
  guidance: string | null;
  factors: string[];
  support_count: number | null;
  validation_error: number | null;
  rating: "helpful" | "unhelpful" | null;
  issued_at: string | null;
  outcome: number | null;
  observed_at: string | null;
  status: "available" | "unavailable";
  reason: string | null;
  value: number | null;
  unit: "minutes" | "probability";
  version: string | null;
  horizon_at: string;
};
export type Patterns = {
  hours: {
    hour: number;
    reviewed: number;
    pending: number;
    planned: number;
    minutes: number | null;
    share: number | null;
  }[];
  versions: {
    target: "focus" | "completion";
    revision: string;
    issued: number;
    observed: number;
    loss: number | null;
    baseline_loss: number | null;
  }[];
};
export type Plan = {
  suggestions: (Span & {
    task_id: string;
    reason: string;
    reasons?: string[];
  })[];
  unplaced: { task_id: string; reason: string }[];
};
type Stats = {
  focus_minutes: number | null;
  completed: number;
  missed: number;
  unresolved: number;
  reviewed: number;
  awaiting_review: number;
  done: number;
  habit_missed: number;
  live: number;
  live_completed: number;
};
export type Day = Daily & Stats & { local_date: string };
export type Report = {
  days: Day[];
  start: string;
  through: string;
  so_far: boolean;
  totals: Stats & {
    outcome_coverage: number | null;
    follow_through: number | null;
    mean_sleep_minutes: number | null;
    habit_adherence: number | null;
  };
};
export type GoalBrief = {
  title: string;
  starting_point: string;
  deadline: string;
  weekly_minutes: number;
};
export type GoalDraft = GoalBrief & {
  source: "rules" | "local_ai" | "cloud_ai" | "custom";
  steps: { title: string; criterion: string; minutes: number }[];
};
export type Goal = Omit<GoalDraft, "steps"> & {
  id: string;
  created_at: string;
  steps: { task_id: string | null; criterion: string }[];
};
export type Data = {
  goals: Goal[];
  planRevision: number;
  me: Profile;
  prefs: Preferences;
  tasks: Task[];
  habits: Habit[];
  sessions: Session[];
  commitments: Commitment[];
  windows: WindowSlot[];
  plans: Booking[];
  today: string;
  dashboard: Report;
  logs: Record<string, Log | null>;
  streaks: Record<string, number>;
};
export const isoDay = (zone: string, now = new Date()) =>
  new Intl.DateTimeFormat("sv-SE", { timeZone: zone }).format(now);
export function shift(day: string, n: number) {
  const d = new Date(day + "T12:00Z");
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}
export const pretty = (
  day: string,
  opts: Intl.DateTimeFormatOptions = {
    weekday: "long",
    month: "long",
    day: "numeric",
  },
) =>
  new Date(day + "T12:00Z").toLocaleDateString("en-US", {
    ...opts,
    timeZone: "UTC",
  });
export const clock = (instant: string, zone: string) =>
  new Date(instant).toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
    timeZone: zone,
  });
export function localTime(instant: string, zone: string) {
  return (
    isoDay(zone, new Date(instant)) +
    "T" +
    new Date(instant).toLocaleTimeString("en-GB", {
      hour: "2-digit",
      minute: "2-digit",
      timeZone: zone,
    })
  );
}
// Resolve the account's wall time, even when the browser travels to another zone.
export function toUTC(input: string, zone: string, original?: string | null) {
  // A minute-resolution field loses seconds and cannot distinguish a repeated hour.
  if (original && localTime(original, zone) === input) return original;
  const wall = Date.parse(input + "Z");
  let t = wall;
  for (let i = 0; i < 3; i++) {
    const actual = localTime(new Date(t).toISOString(), zone);
    if (actual === input) return new Date(t).toISOString();
    t += wall - Date.parse(actual + "Z");
  }
  throw Error("This time is skipped by a clock change. Choose another time.");
}
export const duration = (minutes: number | null | undefined) => {
  if (minutes == null) return "—";
  const n = Math.round(minutes);
  if (n < 60) return n + "m";
  return Math.floor(n / 60) + "h" + (n % 60 ? " " + (n % 60) + "m" : "");
};
export const pct = (value: number | null) =>
  value == null ? "—" : Math.round(100 * value) + "%";
export const active = (s: Session) => ["running", "paused"].includes(s.state);
export const elapsed = (spans: Span[] | null) =>
  spans?.reduce(
    (sum, s) => sum + (Date.parse(s.ends_at) - Date.parse(s.starts_at)) / 60000,
    0,
  ) ?? 0;
export const errorText = (e: unknown) =>
  e instanceof Error ? e.message : "Something went wrong. Please try again.";
export const recordKey = (habit: string, date: string) =>
  "/habits/" + habit + "/logs/" + date;
export function streak(statuses: (string | undefined)[]) {
  let n = 0;
  for (const status of statuses.slice(!statuses[0] ? 1 : 0)) {
    if (status !== "done") break;
    n++;
  }
  return n;
}
