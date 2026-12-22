import {
  isoDay,
  shift,
  type Data,
  type Goal,
  type GoalBrief,
  type GoalDraft,
} from "./model";

type Template = [string, string, number][];
const study: Template = [
  [
    "Test your starting point",
    "Answer five representative questions without notes. List the topics you missed.",
    20,
  ],
  [
    "Practice the weakest topic",
    "Work through one example and solve two similar questions independently.",
    45,
  ],
  [
    "Check recall after a break",
    "Repeat missed questions from memory and write down what still needs practice.",
    25,
  ],
  [
    "Check progress under time pressure",
    "Finish a timed practice set, grade it and compare errors with the first attempt.",
    45,
  ],
];
const build: Template = [
  [
    "Define one working example",
    "Write one input, the expected result and how you will check it.",
    15,
  ],
  [
    "Build the smallest working version",
    "Run the example end to end and capture the actual output.",
    60,
  ],
  [
    "Test the riskiest case",
    "Add a failing case, fix it and rerun both checks.",
    40,
  ],
  [
    "Demonstrate the result",
    "Show the working outcome to someone and record one improvement.",
    25,
  ],
];
export function ruleDraft(brief: GoalBrief): GoalDraft {
  const fallback: Template = [
    [
      "Define a finish line for " + brief.title,
      "Write one observable result and one way to verify it by the deadline.",
      10,
    ],
    [
      "Try the smallest unfinished part",
      "Produce one example or complete one practice attempt. Record what worked and the main obstacle.",
      25,
    ],
    [
      "Work through the main obstacle",
      "Pick one change, repeat the attempt and compare it with the first result.",
      30,
    ],
    [
      "Check the outcome",
      "Compare your evidence with the finish line. Record any gap before marking this complete.",
      15,
    ],
  ];
  const template =
    /\b(study|learn|revise|exam\w*|test|course|syllabus|prepare for)\b/i.test(
      brief.title,
    )
      ? study
      : /\b(build|app|code|project|portfolio|website|software)\b/i.test(
            brief.title,
          )
        ? build
        : fallback;
  const steps = template.map(([title, criterion, minutes]) => ({
    title,
    criterion,
    minutes,
  }));
  if (brief.starting_point.trim()) {
    steps[0].criterion =
      "Check what is already done first. " + steps[0].criterion;
  }
  return { ...brief, source: "rules", steps };
}

export function roadmap(goal: Goal, data: Data, now: number) {
  const { today, prefs } = data;
  const start = isoDay(prefs.zone, new Date(goal.created_at));
  const span = Math.max(
    0,
    (Date.parse(goal.deadline) - Date.parse(start)) / 86400000,
  );
  const through = shift(today, 6);
  const tasks = new Map(data.tasks.map((t) => [t.id, t]));
  const rows = goal.steps.map((step, index) => {
    const task = step.task_id ? tasks.get(step.task_id) : undefined;
    const blocks = task ? data.plans.filter((p) => p.task_id === task.id) : [];
    const saved = blocks.find((p) => Date.parse(p.ends_at) > now);
    const target = shift(start, Math.floor((index * span) / goal.steps.length));
    const missed =
      !saved &&
      (task?.state === "deferred" ||
        (task?.state === "open" && (target < today || blocks.length > 0)));
    return { task, criterion: step.criterion, saved, target, missed };
  });
  const done = rows.filter((r) => r.task?.state === "completed").length;
  const pending = rows.filter(
    (r) => r.task?.state === "open" || r.task?.state === "deferred",
  );
  const total = pending.reduce(
    (sum, r) => sum + (r.task?.block_minutes ?? 0),
    0,
  );
  // This is a forward planning allowance, not a measurement of hours worked.
  let left = goal.weekly_minutes;
  for (const { saved } of rows) {
    if (saved && isoDay(prefs.zone, new Date(saved.starts_at)) <= through)
      left -= Math.ceil(
        (Date.parse(saved.ends_at) -
          Math.max(now, Date.parse(saved.starts_at))) /
          60000,
      );
  }
  const available = Math.max(0, left);
  const ids: string[] = [];
  for (const { task, saved } of pending) {
    if (saved) continue;
    if (
      !task?.block_minutes ||
      task.state !== "open" ||
      task.block_minutes > left
    )
      break;
    ids.push(task.id);
    left -= task.block_minutes;
  }
  return {
    rows,
    done,
    total,
    ids,
    available,
    next: pending[0],
    missed: pending.some((r) => r.missed),
    through,
  };
}
