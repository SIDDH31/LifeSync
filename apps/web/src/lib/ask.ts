import {
  clock,
  duration,
  isoDay,
  pretty,
  type Data,
  type GoalDraft,
} from "./model";
import { readingPlan } from "./reading";
import { guide } from "./goal-plan";
import { readPlan } from "./chat-plan";
import { localAnswer } from "./local-coach";

// Answer workspace questions from current records, never model guesses.
export async function ask(
  question: string,
  data: Data,
  draft?: GoalDraft,
  context?: string,
  previousQuestion?: string,
) {
  const rules = (answer: string) => ({ source: "rules" as const, answer });
  const q = question.toLowerCase();
  const { zone, break_minutes: gap } = data.prefs;
  const open = data.tasks.filter((t) => t.state === "open");
  const deadlines = open
    .filter((t) => t.due_at)
    .sort(
      (a, b) =>
        Date.parse(a.due_at!) - Date.parse(b.due_at!) ||
        b.priority - a.priority,
    );
  const next = deadlines[0];
  const when = (at: string) =>
    pretty(isoDay(zone, new Date(at))) + " at " + clock(at, zone);
  const first = draft?.steps[0];
  // A short follow-up can refine a reading estimate on this device only.
  const reading =
    readingPlan(question, data.today) ??
    (previousQuestion &&
    /^(?:i have |there are |about |around )?\d+ pages?\b/i.test(question)
      ? readingPlan(previousQuestion + "\n" + question, data.today)
      : undefined);
  if (reading) {
    const answer = await localAnswer(question, context).catch(() => undefined);
    return answer
      ? { source: "local_ai" as const, answer }
      : rules(reading.answer);
  }
  // A question about starting a named goal is not a request to pick a saved task.
  if (
    /\b(how|help|tips|advice)\b/.test(q) &&
    !/\b(my plan|my draft|my tasks|my deadlines)\b/.test(q)
  ) {
    const { brief } = readPlan(question, data.today);
    const [first, second] = guide(brief, question);
    if (first)
      return rules(
        first.title +
          ". " +
          first.criterion +
          (second
            ? " Next, " + second.title.toLowerCase() + ". " + second.criterion
            : ""),
      );
  }
  if (/\b(deadlines?|due|overdue)\b/.test(q)) {
    if (draft && /\b(draft|plan|goal)\b/.test(q))
      return rules(
        "The current draft is due " +
          pretty(draft.deadline) +
          ". Check the date before saving.",
      );
    if (!next)
      return rules(
        draft
          ? "No open tasks have deadlines. The draft is due " +
              pretty(draft.deadline) +
              "."
          : "No open tasks have deadlines. Add a due date in Tasks to compare them.",
      );
    const due = next.due_at!;
    return rules(
      "The earliest deadline among open tasks is “" +
        next.title +
        "” on " +
        when(due) +
        ". " +
        (Date.parse(due) < Date.now()
          ? "That deadline has passed. Check whether to finish or reschedule it."
          : "Reserve a focus block before then.") +
        (deadlines[1]
          ? " Next up is “" +
            deadlines[1].title +
            "” on " +
            when(deadlines[1].due_at!) +
            "."
          : ""),
    );
  }
  if (/\b(breaks?|rest|burnout|tired)\b/.test(q))
    return rules(
      "Try a short focus block, then take " +
        (gap ? "your " + gap + "-minute break" : "a five-minute break") +
        " away from the screen. Write down the next action before you pause. Shorten the block if you feel tired.",
    );
  if (/\b(habits?|streaks?)\b/.test(q)) {
    const habits = data.habits.filter(
      (h) => !h.archived && h.started <= data.today,
    );
    const pending = habits.filter((h) => !data.logs[h.id]);
    if (!habits.length)
      return rules(
        "Choose one small action you can repeat after a daily routine. Add it in Habits and log it after you do it.",
      );
    return rules(
      pending.length
        ? "You have " +
            pending.length +
            " habits without a log today. Try “" +
            pending[0].name +
            "” after your next routine, then log what happened."
        : "Every active habit has a log today. Review your streaks in Habits before adding another.",
    );
  }
  if (
    draft &&
    /\b(fit|budget|how long|how much time|hours?|minutes?)\b/.test(q)
  ) {
    const total = draft.steps.reduce((sum, s) => sum + s.minutes, 0);
    const over = total - draft.weekly_minutes;
    return rules(
      "Your draft totals " +
        duration(total) +
        " of work before breaks. " +
        (over > 0
          ? "That exceeds one week’s budget by " +
            duration(over) +
            ". Shorten a step or spread work across more days if the deadline allows."
          : "That fits within one week’s budget. Check actual availability and breaks before saving."),
    );
  }
  if (
    !/\b(start|begin)\s+(?!today\b|first\b|next\b|with\b|my day\b|my tasks?\b|this (?:plan|task)\b|a big task\b)\w+/i.test(
      q,
    ) &&
    /\b(priority|prioriti[sz]e|priorities|first|start|begin|next|stuck|unstuck|today)\b/.test(
      q,
    )
  ) {
    if (first && !/\b(tasks|today)\b/.test(q))
      return rules(
        "Start with “" +
          first.title +
          "” (" +
          duration(first.minutes) +
          "). " +
          first.criterion,
      );
    const task = next ?? open.sort((a, b) => b.priority - a.priority)[0];
    if (task)
      return rules(
        "Start with “" +
          task.title +
          "”. " +
          (next
            ? "It has the earliest open deadline, " + when(next.due_at!) + "."
            : "It has the highest priority among your open tasks.") +
          " Pick one small result and spend the first " +
          Math.min(task.block_minutes ?? 10, 10) +
          " minutes on it, then check what remains.",
      );
    return rules(
      "Write down what finished looks like. Choose one action you can do in five minutes and start there. Use Plan to turn the rest into steps.",
    );
  }
  try {
    const answer = await localAnswer(question, context);
    if (answer) return { source: "local_ai" as const, answer };
  } catch {
    // A missing or interrupted device model must not strand the conversation.
  }
  if (/\b(practice|study|learn|exam|revise|revision|memorize)\b/.test(q))
    return rules(
      "Try active recall. " +
        (first
          ? first.criterion + " "
          : "Answer three questions without notes. ") +
        "Check your answers, then retry the hardest question tomorrow.",
    );
  if (/\b(focus|concentrate|distractions?|procrastinat\w*)\b/.test(q))
    return rules(
      "Choose one visible result. Silence notifications, set a 15-minute focus timer and keep a note for distractions. At the end, check the result and take a break.",
    );
  return rules(
    "I can help with your plan, deadlines, priorities, habits and breaks. Try “What should I do first?” or use Plan to draft steps for a goal. Open-ended chat needs an available on-device model.",
  );
}
