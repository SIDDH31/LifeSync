import { readPlan } from "./chat-plan";

// Use only the reader's own numbers. A title doesn't identify an edition or pace.
export function readingPlan(message: string, today: string) {
  const subject = message.split("\n")[0];
  const intent = subject.match(
    /\b(?:read(?:ing)?|finish(?:ing)?|study(?:ing)?|get through|work through)\s+(.+)/i,
  );
  if (
    !intent ||
    !/\b(?:books?|textbooks?|novels?|chapters?|pages?|e-?books?)\b/i.test(
      intent[1],
    )
  )
    return;
  const name = intent[1]
    .replace(/^(?:(?:the|my|a|an|book|novel|textbook)\s+)+/i, "")
    .split(
      /[,?!]|\s+by\s+|\s+(?:within|with|for|in|over)\s+(?=\d|a |one |two |three |four )|\s+(?:book|textbook|novel)\b/i,
    )[0]
    .replace(/^(?:book|textbook|novel|in \d+.*|\d+ pages?.*)$/i, "")
    .replace(/\b(ai|ml|sql|llm|nlp|api)\b/gi, (w) => w.toUpperCase())
    .replace(/\b[a-z]/g, (w) => w.toUpperCase())
    .trim()
    .slice(0, 96);
  const title = "Read " + (name || "the book");
  const { brief, daily, hasDeadline } = readPlan(message, today);
  const days = Math.round(
    (Date.parse(brief.deadline) - Date.parse(today)) / 86400000,
  );
  const pages = Array.from(
    message.matchAll(
      /\b(\d{1,5})\s+pages?\b(?!\s+(?:per|each|a|daily|read|done|completed)\b)/gi,
    ),
  ).at(-1);
  const pace =
    pages && Number(pages[1]) && hasDeadline && days > 0
      ? "With " +
        pages[1] +
        " pages to go, aim for about " +
        Math.ceil(Number(pages[1]) / days) +
        " pages per day over " +
        days +
        " days. Use the first session to check whether this is realistic."
      : "Track how many pages you cover in one session. Divide the pages left by that number and round up for an estimate of sessions remaining.";
  const practice =
    /\b(?:ai|llms?|machine learning|artificial intelligence)\b/i.test(subject)
      ? "Use a chatbot as a running example. Write three test questions and what a good answer must include. Use one idea from the reading to improve a reply."
      : /\b(?:python|sql|coding|programming|javascript)\b/i.test(subject)
        ? "Recreate one example without copying. Change an input, predict the result and run it to check your understanding."
        : /\bnovel\b/i.test(subject)
          ? "Pick one character decision. Note what changed, then predict what might happen next."
          : "Explain one idea in your own words, then write down a situation where you could use it. Check your explanation against the text.";
  const actions = [
    [
      "Preview " + (name || "the book"),
      "Scan the contents and pick a section that answers one question you care about. Write that question down.",
      5,
    ],
    [
      "Read one section",
      "Read until you can answer your question. Mark your stopping point. " +
        pace,
      25,
    ],
    ["Test your understanding", practice, 15],
    [
      "Recall and continue",
      "Next session, answer the question from memory before checking your notes. Continue from your bookmark and repeat this cycle for each section.",
      20,
    ],
  ] as const;
  let left = brief.weekly_minutes;
  const steps = actions.flatMap(([title, criterion, estimate]) => {
    const minutes = Math.min(estimate, daily ?? estimate, left);
    if (minutes < 5) return [];
    left -= minutes;
    return [{ title, criterion, minutes }];
  });
  if (!steps.length)
    return {
      title,
      steps,
      answer:
        "Could you set aside five minutes to preview the book and choose a section?",
    };
  const answer = [
    title + " · Starter plan",
    ...steps.map(
      (s, i) =>
        i + 1 + ". " + s.title + " (" + s.minutes + " minutes). " + s.criterion,
    ),
  ];
  if (!pages) answer.push("How many pages do you have left?");
  else if (!hasDeadline) answer.push("When would you like to finish?");
  return { title, steps, answer: answer.join("\n") };
}
