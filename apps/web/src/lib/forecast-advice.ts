import { active, duration, type Data, type Forecast } from "./model";

// The model predicts a number. These rules choose a suggestion for a live
// decision. They never modify that number or send new features to inference.
export function forecastAdvice(
  data: Data,
  path: string,
  f: Forecast,
  now: number,
) {
  const end = Date.parse(f.horizon_at);
  if (f.outcome != null || !Number.isFinite(end) || end <= now) return null;
  const focus = f.unit === "minutes";
  const session = focus
    ? data.sessions.find((s) => "/sessions/" + s.id === path)
    : undefined;
  const commitment = !focus
    ? data.commitments.find((c) => "/commitments/" + c.id === path)
    : undefined;
  if (focus ? !session || !active(session) : commitment?.state !== "open")
    return null;
  const id = session?.task_id ?? commitment?.task_id;
  const task = data.tasks.find((t) => t.id === id);
  if (id && task?.state !== "open") return null;
  const goalStep = id
    ? data.goals.flatMap((g) => g.steps).find((s) => s.task_id === id)
    : undefined;
  const goal = goalStep ? " Finish line · " + goalStep.criterion : "";
  const ml =
    f.source === "ml" &&
    f.status === "available" &&
    f.value != null &&
    Number.isFinite(f.value);
  const rule = (text: string) => ({
    label: "Rule-based tip",
    text: text + goal,
  });
  const informed = (text: string) => ({
    label: "Planning rule using your ML estimate",
    text: text + goal,
  });
  if (session?.state === "paused")
    return rule("Resume when ready. Pausing keeps the original end time.");
  if (focus && session) {
    if (!ml || f.value === null) return f.guidance ? rule(f.guidance) : null;
    const minutes = Math.floor(
      Math.min(f.value, session.budget_minutes, (end - now) / 60000),
    );
    return informed(
      minutes > 0
        ? "Pick one step that could fit in " +
            duration(minutes) +
            " or less. Check your progress before continuing."
        : "Choose a small stopping point and review what you actually completed.",
    );
  }
  if (data.sessions.some((s) => s.task_id === id && active(s)))
    return rule(
      "Use the current timer for this task. Review the result before marking it complete.",
    );
  const booking = data.plans.find(
    (p) => p.task_id === id && Date.parse(p.ends_at) > now,
  );
  if (booking)
    return rule(
      booking.conflict || Date.parse(booking.ends_at) > end
        ? "Review the saved block in your planner. It may conflict with today’s commitment."
        : "Use your saved block for this task. Check the result before marking it complete.",
    );
  if (task?.block_minutes && task.block_minutes * 60000 > end - now)
    return rule(
      "The estimated duration exceeds the time left today. Review the scope before starting.",
    );
  if (!ml) return f.guidance ? rule(f.guidance) : null;
  if (f.factors.includes("open-"))
    return informed(
      "Other commitments lowered this estimate. Choose one task to finish before adding more work.",
    );
  if (f.factors.includes("remaining-") || f.factors.includes("slack-"))
    return informed(
      "Timing lowered this estimate. Check the earliest available block and trim the scope if needed.",
    );
  return rule(
    "Check that a block fits before the cutoff. The estimate alone cannot confirm availability.",
  );
}
