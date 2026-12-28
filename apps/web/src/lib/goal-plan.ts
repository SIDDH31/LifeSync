import type { GoalBrief, GoalDraft } from "./model";
import { localDraft } from "./local-coach";
import { ruleDraft } from "./goals";
import { readingPlan } from "./reading";
import { readPlan } from "./chat-plan";

type Steps = GoalDraft["steps"];
type Result =
  { draft: GoalDraft; reply?: never } | { reply: string; draft?: never };

const step = (title: string, criterion: string, minutes: number) => ({
  title,
  criterion,
  minutes,
});
const terms = (text: string) =>
  (text.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? []).filter(
    (word) =>
      word.length >= 3 &&
      !/^(the|and|for|from|want|have|will|this|with|that|plan|need|help|please|make|goal|step|steps|finish|complete|days?|weeks?|hours?|minutes?|daily|today|tomorrow|\d+)$/.test(
        word,
      ),
  );

function related(steps: Steps, goal: string) {
  const words = new Set(terms(goal));
  const names = new Set(steps.map((s) => s.title.trim().toLowerCase()));
  return (
    steps.length > 0 &&
    names.size === steps.length &&
    steps.some((s) =>
      terms(s.title + " " + s.criterion).some((word) => words.has(word)),
    )
  );
}

// Use the user's own list in order, including for topics outside the built-in guides.
function checklist(text: string) {
  const marker = Array.from(
    text.matchAll(
      /\b(?:steps?|tasks?|milestones?|remaining|to do|todo|checklist|plan)\s*:\s*|(?:^|\n)\s*(?=[-*•] |\d+[.)] )/gi,
    ),
  );
  const explicit = marker.filter((m) => m[0].includes(":")).at(-1);
  const start = explicit ?? marker[0];
  if (!start) return [];
  const items = text
    .slice(start.index! + start[0].length)
    .split(/[\n;,]|\s+(?:and then|then|and)\s+/i)
    .map((s) => s.trim().replace(/^(?:[-*•]|\d+[.)])\s*|[.!]$/g, ""))
    .filter(
      (s) =>
        s &&
        !/^(?:make it|skip |already |i have |by |\d+\s*(?:min|hour|day))/i.test(
          s,
        ),
    );
  return Array.from(new Set(items));
}

function studySteps(brief: GoalBrief, name: string) {
  const steps = ruleDraft({ ...brief, title: "Study" }).steps;
  steps[0].criterion =
    "For “" +
    name +
    "”, answer five questions from a past paper or your notes without looking. Mark the topics you missed.";
  return steps;
}

export function guide(brief: GoalBrief, topic: string): Steps {
  const name = topic.slice(0, 78);
  if (
    /\b(?:exam(?:s|ination|inations)?|quiz|test prep)\b/i.test(topic) &&
    !/\binterview\b/i.test(topic)
  )
    return studySteps(brief, name);
  if (/\b(interviews?|interviewing)\b/i.test(topic))
    return [
      step(
        "Match the role to your experience",
        "Read the job description for “" +
          name +
          "”. Pair the top three requirements with examples from your work.",
        20,
      ),
      step(
        "Rehearse two interview stories",
        "For each example, describe the situation, your task, what you did and the result. Keep each answer under two minutes.",
        25,
      ),
      step(
        "Run a mock interview",
        "Answer a role-specific question aloud without notes. Replay it and replace one vague claim with evidence.",
        30,
      ),
      step(
        "Prepare questions for the interviewer",
        "Write two questions about the team’s priorities and how success is measured.",
        10,
      ),
    ];
  if (
    /\b(deploy\w*|go live|ship|publish|launch)\b/i.test(topic) &&
    /\b(app|site|web\w*|api|project|software|server|backend|frontend|portfolio|online|deploy\w*)\b/i.test(
      topic,
    )
  )
    return [
      step(
        "Check the release build",
        "For “" +
          name +
          "”, run the production build and tests from a clean checkout. Record the revision and required settings, never secret values.",
        25,
      ),
      step(
        "Deploy a private preview",
        "Configure the runtime and environment on an approved host. Check that the preview starts and any database migrations succeed on test data.",
        35,
      ),
      step(
        "Test the main user journey",
        "In a fresh browser, complete the main action, reload and verify the result. Test a failure case and check the logs for sensitive data.",
        25,
      ),
      step(
        "Review the rollback and launch",
        "Record how to restore the prior version. After approval, publish, check HTTPS and repeat the main action on the public URL.",
        20,
      ),
    ];
  if (/\b(presentation|slides?|pitch|talk|speech)\b/i.test(topic))
    return [
      step(
        "Write the audience takeaway",
        "For “" +
          name +
          "”, write the one decision or idea the audience should remember.",
        10,
      ),
      step(
        "Build the story in three parts",
        "Show the problem, one concrete example and the proposed action. Give each slide one main point.",
        30,
      ),
      step(
        "Rehearse against the clock",
        "Time a full run, trim the longest section and test the exported slides on another screen.",
        20,
      ),
    ];
  if (/\b(essay|report|article|paper|thesis|blog post)\b/i.test(topic))
    return [
      step(
        "Outline the main argument",
        "Write a one-sentence claim for “" +
          name +
          "” and three supporting section headings.",
        15,
      ),
      step(
        "Match sources to claims",
        "Attach a verifiable source or observation to each heading and flag gaps.",
        25,
      ),
      step(
        "Draft the body, then the introduction",
        "Turn each heading into a paragraph connecting the evidence to your claim. Summarize the conclusion in the opening.",
        40,
      ),
      step(
        "Check citations and proofread",
        "Verify quotes against sources, read the draft aloud and check the submission requirements.",
        20,
      ),
    ];
  if (
    /\b(walks?|walking)\b/i.test(topic) &&
    !/\b(walk through|walkthrough)\b/i.test(topic)
  )
    return [
      step(
        "Choose a walking route and cue",
        "Pick a familiar short route, a daily cue such as after lunch and an indoor alternative.",
        5,
      ),
      step(
        "Try the route after your cue",
        "Take a comfortable walk and note how long it actually took.",
        10,
      ),
      step(
        "Repeat the walk and log it",
        "Try the same cue the next day. If it conflicts with your routine, choose a different time and add a recurring habit.",
        10,
      ),
    ];
  if (
    /\b(python|javascript|typescript|java|sql|rust|coding|programming)\b/i.test(
      topic,
    ) &&
    !/\b(exam|test|quiz|project|app|build)\b/i.test(topic)
  ) {
    const sql = /\bsql\b/i.test(topic);
    return [
      step(
        "Run a small example",
        "For “" +
          name +
          "”, " +
          (sql
            ? "create a practice table with five rows. Select two columns and check the results."
            : "run a program that reads a name and prints a greeting. Change the input and predict the output."),
        15,
      ),
      step(
        sql ? "Filter and group the rows" : "Practice loops and conditions",
        sql
          ? "Use WHERE to filter the table and GROUP BY to count each category. Compare with a hand count."
          : "Write a loop that totals only positive numbers. Test it with negatives, zero and an empty list.",
        25,
      ),
      step(
        sql ? "Join two tables" : "Build a small expense tracker",
        sql
          ? "Join orders to customers by ID. Verify what happens when a customer has no orders."
          : "Write a function to total expenses by category. Check two categories and an empty input by hand.",
        35,
      ),
    ];
  }
  if (/\b(study|revision|revise|syllabus)\b/i.test(topic))
    return studySteps(brief, name);
  if (
    /\b(app|website|software|code|portfolio|web project|coding project)\b/i.test(
      topic,
    )
  ) {
    const steps = ruleDraft({ ...brief, title: "Build" }).steps;
    steps[0].criterion =
      "For “" +
      name +
      "”, choose one user action. Write its input, expected result and how to check it.";
    return steps;
  }
  if (
    /\b(job search|internship|jobs?|résumé|resume|cv|applications?)\b/i.test(
      topic,
    )
  )
    return [
      step(
        "Shortlist relevant openings",
        "For “" +
          name +
          "”, select two openings. Record the required skills and closing dates.",
        20,
      ),
      step(
        "Tailor your résumé",
        "Match two requirements to specific examples from your experience. Keep only claims you can support.",
        30,
      ),
      step(
        "Check the application",
        "Check the employer, attachments and form answers. Submit only when ready, then record the next follow-up date.",
        15,
      ),
    ];
  if (/\b(habit|routine)\b/i.test(topic))
    return [
      step(
        "Choose a daily cue",
        "For “" +
          name +
          "”, choose a routine you already follow and attach a short, repeatable action to it.",
        5,
      ),
      step(
        "Try the first repetition",
        "Do one repetition after the cue. Record how long it took and what made it easy or hard to start.",
        10,
      ),
      step(
        "Repeat and adjust",
        "Use the same cue on the next available day. Log the result and adjust the timing if it clashed with other work.",
        10,
      ),
    ];
  return [];
}

export async function planGoal(
  text: string,
  today: string,
  outline?: Pick<GoalDraft, "title" | "steps">,
  origin: "local_ai" | "cloud_ai" = "local_ai",
): Promise<Result> {
  const { brief, daily } = readPlan(text, today);
  const items = checklist(text);
  const topic =
    text
      .split(/\b(?:steps?|tasks?|milestones?|remaining|checklist|plan)\s*:/i)[0]
      .trim()
      .replace(/\s+/g, " ")
      .replace(
        /\s+(?:in|by|within|for)\s+(?:(?:\d+|one|two|three|a)\s+(?:days?|weeks?|minutes?|hours?)|tomorrow|today|[a-z]+day)\b/gi,
        "",
      )
      .replace(/[,. ]+$/, "") || brief.title;
  const limit = Math.min(daily ?? 240, brief.weekly_minutes, 240);
  if (limit < 5)
    return {
      reply:
        "The shortest task is five minutes. What longer block could you use?",
    };
  if (items.length > 12 || items.some((item) => item.length > 200))
    return {
      reply:
        "Please send a shorter list starting with “Steps:”. I can draft up to 12 tasks, each under 201 characters.",
    };
  if (items.length) {
    const minutes = Math.min(
      25,
      limit,
      Math.max(5, Math.floor(brief.weekly_minutes / items.length)),
    );
    return {
      draft: {
        ...brief,
        source: "rules",
        steps: items.map((item) =>
          step(item, "Check that “" + item + "” is done.", minutes),
        ),
      },
    };
  }
  // A plausible JSON shape alone does not mean the model addressed this goal.
  try {
    const candidate = outline ?? (await localDraft(brief, today, text));
    if (
      related(candidate.steps, topic) &&
      candidate.steps.every((s) => s.minutes <= limit) &&
      candidate.steps.reduce((n, s) => n + s.minutes, 0) <= brief.weekly_minutes
    )
      return {
        draft: {
          ...brief,
          source: outline ? origin : "local_ai",
          steps: candidate.steps,
        },
      };
  } catch {
    // Browser model absent, interrupted or invalid. Keep the draft on this device.
  }
  const reading = readingPlan(text, today);
  if (reading) brief.title = reading.title;
  let steps = reading?.steps ?? guide(brief, topic);
  const focus = Array.from(text.matchAll(/\bfocus on ([^.!?\n,]+)/gi))
    .at(-1)?.[1]
    ?.trim();
  if (focus && steps.length) {
    const subject = focus.slice(0, 90);
    steps.splice(
      1,
      0,
      step(
        "Focus on " + subject,
        "Work through one example of “" +
          subject +
          "”. Check your result and note what still needs work.",
        20,
      ),
    );
  }
  for (const m of text.matchAll(
    /\b(?:skip|already (?:finished|completed|did)|remove)\s+(?:the )?(?:step )?([^.!?\n,]+)/gi,
  )) {
    const key = m[1].trim().toLowerCase();
    steps = steps.filter(
      (s, i) => String(i + 1) !== key && !s.title.toLowerCase().includes(key),
    );
  }
  if (!steps.length)
    return {
      reply:
        "What still needs to happen for “" +
        brief.title +
        "”? Type “Steps:” followed by the actions you have in mind, separated by commas. I’ll put them in order and suggest times.",
    };
  return {
    draft: {
      ...brief,
      source: "rules",
      steps: steps.map((s) =>
        s.minutes <= limit
          ? s
          : step(s.title, "First session only. " + s.criterion, limit),
      ),
    },
  };
}
