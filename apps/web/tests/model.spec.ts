import { expect, test } from "@playwright/test";
import { ask } from "../src/lib/ask";
import { readPlan, itinerary } from "../src/lib/chat-plan";

test("Planify understands written durations without rewriting a goal title", () => {
  const goal = "Study economics in five days, one hour daily";
  const { brief: draft } = readPlan(goal, "2026-12-18");
  expect(draft.title).toBe(goal);
  expect(draft.deadline).toBe("2026-12-23");
  expect(draft.weekly_minutes).toBe(300);
});

test("chat updates deadlines, respects busy periods, breaks and the daily budget", async () => {
  const data = await loadData(createDemo());
  data.today = "2026-12-18";
  data.prefs.zone = "UTC";
  data.prefs.break_minutes = 5;
  data.windows = [
    {
      id: "b",
      kind: "busy",
      starts_at: "2026-12-18T18:00Z",
      ends_at: "2026-12-18T18:20Z",
    },
  ];
  const msg =
    "Study for an exam in 5 days. 1 hour daily, 6 to 8 pm.\nActually by 2026-12-21.";
  const draft = ruleDraft(readPlan(msg, data.today).brief);
  expect(draft.deadline).toBe("2026-12-21");
  expect(draft.weekly_minutes).toBe(180);
  const slots = itinerary(data, draft, msg, Date.parse("2026-12-18T12:00Z"));
  expect(slots[0]).toContain("6:25 PM");
  expect(slots[1]).toContain("December 19");
});
import { forecastAdvice } from "../src/lib/forecast-advice";
import type { Forecast } from "../src/lib/model";
import { duration, pct, shift, streak, toUTC } from "../src/lib/model";
import { createDemo } from "../src/lib/demo";
import { createApi, loadData } from "../src/lib/api";
import { roadmap, ruleDraft } from "../src/lib/goals";
import { localDraft, canDraft } from "../src/lib/local-coach";

const studyBrief = {
  title: "Study for a calculus exam",
  starting_point: "",
  deadline: "2026-12-22",
  weekly_minutes: 420,
};
test("advice follows live goal state, forecast evidence and reserved time", async () => {
  const api = createDemo();
  await api.write("POST", "/goals", ruleDraft(studyBrief));
  const data = await loadData(api);
  const step = data.goals[0].steps[0];
  const now = Date.parse("2026-12-18T09:00Z");
  const horizon = "2026-12-18T20:00Z";
  data.commitments = [
    {
      id: "test",
      task_id: step.task_id!,
      state: "open",
      committed_at: new Date(now).toISOString(),
      cutoff_at: horizon,
      local_date: "2026-12-18",
    },
  ];
  const f: Forecast = {
    unit: "probability",
    status: "available",
    value: 0.4,
    source: "ml",
    horizon_at: horizon,
    reason: null,
    outcome: null,
    issued_at: null,
    observed_at: null,
    rating: null,
    version: "synthetic",
    support_count: 20,
    validation_error: 0.1,
    factors: ["open-"],
    guidance: null,
  };
  const tip = () => forecastAdvice(data, "/commitments/test", f, now);
  expect(tip()?.text).toContain("Other commitments");
  expect(tip()?.text).toContain(step.criterion);
  expect(
    forecastAdvice(data, "/commitments/test", f, Date.parse(horizon)),
  ).toBeNull();
  f.status = "unavailable";
  f.source = "rules";
  f.value = null;
  f.guidance = "Find a block";
  expect(tip()?.text).toContain("Find a block");
  data.plans = [
    {
      task_id: step.task_id!,
      id: "saved",
      starts_at: "2026-12-18T10:00Z",
      ends_at: "2026-12-18T10:45Z",
      proposed_start: "2026-12-18T10:00Z",
      response: "accepted",
      rating: null,
      conflict: false,
    },
  ];
  expect(tip()?.text).toContain("Use your saved block");
  data.commitments[0].state = "completed";
  expect(tip()).toBeNull();
});
test("focus advice respects the remaining window and a confirmed zero", async () => {
  const api = createDemo();
  await api.write("POST", "/sessions", { task_id: null, budget_minutes: 25 });
  const data = await loadData(api);
  const session = data.sessions[0];
  const f: Forecast = {
    unit: "minutes",
    value: 19,
    source: "ml",
    status: "available",
    horizon_at: session.cutoff_at,
    reason: null,
    outcome: null,
    issued_at: null,
    observed_at: null,
    rating: null,
    version: "synthetic",
    support_count: 20,
    validation_error: 1,
    factors: [],
    guidance: null,
  };
  const tip = () =>
    forecastAdvice(
      data,
      "/sessions/" + session.id,
      f,
      Date.parse(session.cutoff_at) - 5 * 60000,
    );
  expect(tip()?.text).toContain("5m or less");
  session.state = "paused";
  expect(tip()?.label).toBe("Rule-based tip");
  f.outcome = 0;
  expect(tip()).toBeNull();
});
test("weekly budget respects reserved time and missed work without silently moving a block", async () => {
  const api = createDemo();
  const draft = ruleDraft(studyBrief);
  expect(draft.steps.reduce((sum, s) => sum + s.minutes, 0)).toBe(135);
  await api.write("POST", "/goals", draft);
  const data = await loadData(api);
  data.prefs.zone = "UTC";
  data.today = "2026-12-19";
  const [goal] = data.goals;
  goal.created_at = "2026-12-18T09:00Z";
  goal.weekly_minutes = 100;
  data.plans = [
    {
      task_id: goal.steps[1].task_id!,
      id: "example",
      starts_at: "2026-12-20T09:00Z",
      ends_at: "2026-12-20T10:30Z",
      response: "accepted",
      proposed_start: "2026-12-20T09:00Z",
      rating: null,
      conflict: false,
    },
  ];
  const plan = roadmap(goal, data, Date.parse("2026-12-19T10:00Z"));
  expect(plan.next?.missed).toBe(true);
  expect(plan.rows.at(-1)?.target).toBe("2026-12-21");
  expect(plan.available).toBe(10);
  expect(plan.ids).toEqual([]);
  expect(data.plans[0].starts_at).toBe("2026-12-20T09:00Z");
});
test("simulated device AI requires a ready model and validates its output", async () => {
  let destroyed = 0;
  let output = JSON.stringify(ruleDraft(studyBrief));
  let status = "downloadable";
  const device = {
    availability: async () => status,
    create: async () => ({
      prompt: async () => output,
      destroy: () => destroyed++,
    }),
  };
  Object.defineProperty(globalThis, "LanguageModel", {
    configurable: true,
    value: device,
  });
  try {
    expect(await canDraft()).toBe(false);
    status = "available";
    expect((await localDraft(studyBrief, "2026-12-18")).source).toBe(
      "local_ai",
    );
    output = '{"steps":[{"title":"bad","minutes":0}]}';
    await expect(localDraft(studyBrief, "2026-12-18")).rejects.toThrow();
    expect(destroyed).toBe(2);
  } finally {
    Reflect.deleteProperty(globalThis, "LanguageModel");
  }
});

test("missing measures and actual zeros display differently", () => {
  expect(duration(null)).toBe("—");
  expect(duration(0)).toBe("0m");
  expect(pct(null)).toBe("—");
  expect(pct(0)).toBe("0%");
  expect(pct(0.625)).toBe("63%");
});

test("local deadlines respect zone boundaries and reject nonexistent times", () => {
  const repeated = "2026-11-01T06:30:42.123Z";
  expect(toUTC("2026-11-01T01:30", "America/New_York", repeated)).toBe(
    repeated,
  );
  expect(toUTC("2026-11-01T04:00", "America/New_York", repeated)).toBe(
    "2026-11-01T09:00:00.000Z",
  );
  expect(toUTC("2026-12-14T02:15", "Asia/Kolkata")).toBe(
    "2026-12-13T20:45:00.000Z",
  );
  expect(() => toUTC("2026-03-08T02:30", "America/New_York")).toThrow(
    /clock change/,
  );
  expect(shift("2024-03-01", -1)).toBe("2024-02-29");
});

test("planner revision changes on edits but stays stable on identical refreshes", async () => {
  const realFetch = globalThis.fetch;
  const task = { id: "fixture", title: "Read", block_minutes: 25 };
  globalThis.fetch = async (url) =>
    Response.json(
      String(url).endsWith("/auth/csrf") ? { csrf_token: "fixture" } : [task],
    );
  try {
    const api = createApi();
    const refresh = () => api.read("/tasks?limit=100");
    await refresh();
    const initial = api.planRevision;
    await refresh();
    expect(api.planRevision).toBe(initial);
    task.block_minutes = 45;
    await refresh();
    expect(api.planRevision).not.toBe(initial);
  } finally {
    globalThis.fetch = realFetch;
  }
});

test("a stale save cannot silently switch to a newer edit token", async () => {
  const realFetch = globalThis.fetch;
  let revision = '"v1"';
  const sent: (string | null)[] = [];
  globalThis.fetch = async (url, init) => {
    if (String(url).endsWith("/auth/csrf"))
      return Response.json({ csrf_token: "fixture" });
    if (!init?.method)
      return Response.json({ zone: "UTC" }, { headers: { ETag: revision } });
    const tag = new Headers(init.headers).get("If-Match");
    sent.push(tag);
    return tag === revision
      ? Response.json({})
      : Response.json({ code: "stale" }, { status: 412 });
  };
  try {
    const api = createApi(),
      path = "/me/preferences";
    await api.read(path);
    revision = '"v2"';
    const save = () => api.write("PUT", path, { zone: "Asia/Kolkata" });
    await expect(save()).rejects.toMatchObject({ status: 412 });
    await expect(save()).rejects.toMatchObject({ status: 412 });
    await api.read(path);
    await save();
    expect(sent).toEqual(['"v1"', '"v1"', '"v2"']);
  } finally {
    globalThis.fetch = realFetch;
  }
});

test("a draft stays bound to its workspace when another tab changes account", async () => {
  const realFetch = globalThis.fetch;
  let session = "first";
  const sent: (string | null)[] = [];
  globalThis.fetch = async (url, init) => {
    if (String(url).endsWith("/auth/csrf"))
      return Response.json({ csrf_token: session });
    const token = new Headers(init?.headers).get("X-CSRF-Token");
    sent.push(token);
    return token === session
      ? Response.json({})
      : Response.json({ code: "csrf" }, { status: 403 });
  };
  try {
    const api = createApi();
    await api.read("/me");
    session = "second";
    const save = () => api.write("POST", "/tasks", { title: "Private draft" });
    await expect(save()).rejects.toMatchObject({ status: 403 });
    await expect(save()).rejects.toMatchObject({ status: 403 });
    await expect(api.read("/me")).rejects.toMatchObject({ status: 403 });
    await createApi().read("/me");
    expect(sent).toEqual(["first", "first", "first", "first", "second"]);
  } finally {
    globalThis.fetch = realFetch;
  }
});

test("a workspace reads 101 habit summaries in two pages and never polls days", async () => {
  const api = createDemo();
  for (let n = 0; n < 101; n++)
    await api.write("POST", "/habits", {
      name: "Reading",
      started: "2025-01-01",
    });
  const paths: string[] = [];
  const data = await loadData({
    ...api,
    read<T>(path: string, optional?: boolean) {
      paths.push(path);
      return api.read<T>(path, optional);
    },
  });
  expect(Object.keys(data.streaks)).toHaveLength(data.habits.length);
  expect(paths.filter((p) => p.startsWith("/habit-activity/"))).toHaveLength(2);
  expect(paths.filter((p) => p.includes("/logs/"))).toHaveLength(0);
});

test("activity pages supply per-day edit guards and clear removed tokens", async () => {
  const original = globalThis.fetch;
  const sent: Headers[] = [];
  let etag: string | null = '"old"';
  globalThis.fetch = async (url, init) => {
    if (String(url).endsWith("/auth/csrf"))
      return Response.json({ csrf_token: "fixture" });
    if (init?.method) sent.push(new Headers(init.headers));
    return Response.json([{ id: "sample", etag }]);
  };
  try {
    const api = createApi();
    for (const version of ['"old"', null]) {
      etag = version;
      await api.read("/habit-activity/2026-12-01?limit=100");
      await api.write("PUT", "/habits/sample/logs/2026-12-01", {
        status: "done",
      });
    }
    expect(sent[0].get("If-Match")).toBe('"old"');
    expect(sent[1].get("If-Match")).toBeNull();
    expect(sent[1].get("If-None-Match")).toBe("*");
  } finally {
    globalThis.fetch = original;
  }
});

test("a pending today preserves a streak while a gap ends it", () => {
  expect(streak([undefined, "done", "done", "missed", "done"])).toBe(2);
  expect(streak(["done", undefined, "done"])).toBe(1);
  expect(streak(["skipped", "done"])).toBe(0);
});

test("sample collections paginate without losing or repeating records", async () => {
  const demo = createDemo();
  for (let n = 0; n < 100; n++)
    await demo.write("POST", "/tasks", { title: "Test " + n });
  const { tasks } = await loadData(demo);
  expect(tasks.length).toBeGreaterThan(100);
  expect(new Set(tasks.map((t) => t.id)).size).toBe(tasks.length);
});

import { planGoal } from "../src/lib/goal-plan";

test("Plan separates interviews from exams, budgets and skips completed steps", async () => {
  const message = "Prepare for a design interview in 5 days, 15 minutes daily";
  const { draft } = await planGoal(message, "2026-12-18");
  expect(draft?.steps[2].title).toBe("Run a mock interview");
  expect(draft?.steps.every((s) => s.minutes <= 15)).toBe(true);
  const revised = await planGoal(message + "\nSkip step 1", "2026-12-18");
  expect(revised.draft?.steps[0].title).toBe("Rehearse two interview stories");
});

test("Plan rejects an unrelated outline, requests context and uses a supplied list", async () => {
  const msg = "Organize a pottery fair by Friday";
  const first = await planGoal(msg, "2026-12-18", {
    title: "Study",
    steps: [
      {
        title: "Practice calculus",
        criterion: "Solve a derivative",
        minutes: 10,
      },
    ],
  });
  expect(first.reply).toContain("What still needs to happen");
  const next = await planGoal(
    msg + "\nSteps: Book the hall, invite potters, print tickets",
    "2026-12-18",
  );
  expect(next.draft?.steps.map((s) => s.title)).toEqual([
    "Book the hall",
    "invite potters",
    "print tickets",
  ]);
});

test("Plan keeps release checks distinct from writing and walking", async () => {
  for (const [goal, keyword] of [
    ["Deploy my app in a week", "rollback"],
    ["Write an essay", "citations"],
    ["Make time for daily walks", "walking route"],
    ["Prepare for a SQL exam", "starting point"],
    ["Build a reading habit", "daily cue"],
    ["In 5 days prepare an example presentation", "audience takeaway"],
  ]) {
    const { draft } = await planGoal(goal, "2026-12-18");
    expect(draft?.steps.map((s) => s.title).join(" ")).toContain(keyword);
  }
});

test("Plan preserves cloud attribution only when it actually uses the outline", async () => {
  const text = "Organize a pottery fair in five days";
  const outline = {
    title: "Pottery fair",
    steps: [
      {
        title: "Select pottery vendors",
        criterion: "Confirm available dates.",
        minutes: 20,
      },
    ],
  };
  expect(
    (await planGoal(text, "2026-12-18", outline, "cloud_ai")).draft?.source,
  ).toBe("cloud_ai");
  expect(
    (
      await planGoal(
        text + "\nSteps: hire staff, print tickets",
        "2026-12-18",
        outline,
        "cloud_ai",
      )
    ).draft?.source,
  ).toBe("rules");
});

test("Planify gives a reading schedule without a model and respects time limits", async () => {
  const data = await loadData(createDemo());
  const q = "help me plan reading the ai engineering book b example";
  const reply = await ask(q, data);
  expect(reply.source).toBe("rules");
  expect(reply.answer).toContain("AI Engineering");
  expect(reply.answer).toContain("chatbot");
  expect(reply.answer).toContain("minutes");
  const result = await planGoal(
    q + "\n15 minutes daily for two weeks",
    data.today,
  );
  expect(result.draft?.title).toBe("Read AI Engineering");
  expect(result.draft?.steps.length).toBeGreaterThanOrEqual(3);
  expect(result.draft?.steps.every((s) => s.minutes <= 15)).toBe(true);
  const followup = await ask(
    "120 pages left in 6 days",
    data,
    undefined,
    undefined,
    q,
  );
  expect(followup.answer).toContain("20 pages per day");
  expect(
    (await ask("Read the book Deep Work by Cal Newport", data)).answer,
  ).toContain("Read Deep Work");
  const timed =
    "Read the Python book, 240 pages left in 12 days, 30 minutes daily";
  expect((await ask(timed, data)).answer).toContain("20 pages");
  const tiny = await planGoal(
    "Finish my textbook in 10 minutes total",
    data.today,
  );
  expect(
    tiny.draft?.steps.reduce((n, s) => n + s.minutes, 0),
  ).toBeLessThanOrEqual(10);
  for (const other of ["Book a flight", "Read my email", "Write a book"]) {
    expect((await ask(other, data)).answer).not.toContain("pages");
  }
});
