import {
  isoDay,
  shift,
  toUTC,
  clock,
  pretty,
  type Data,
  type GoalDraft,
} from "./model";

const last = (message: string, pattern: RegExp) =>
  Array.from(message.matchAll(pattern)).at(-1);

export function readPlan(message: string, today: string) {
  // Normalize small written quantities only next to units. Keep the original goal title.
  const quantities: Record<string, number> = {
    one: 1,
    two: 2,
    three: 3,
    four: 4,
    five: 5,
    six: 6,
    seven: 7,
    eight: 8,
    nine: 9,
    ten: 10,
    eleven: 11,
    twelve: 12,
  };
  const normalized = message.replace(
    /\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?=\s+(?:days?|weeks?|hours?|hrs?|minutes?|mins?)\b)/gi,
    (word) => String(quantities[word.toLowerCase()]),
  );
  const when = last(
    normalized,
    /\b(?:(\d+)\s*(days?|weeks?)\b|(20\d\d-\d\d-\d\d)|(?:by\s+)?(today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday))\b/gi,
  );
  let deadline = shift(today, 7);
  if (when?.[1])
    deadline = shift(
      today,
      Math.min(3650, Number(when[1]) * (/^week/i.test(when[2]) ? 7 : 1)),
    );
  if (
    when?.[3] &&
    Number.isFinite(Date.parse(when[3])) &&
    shift(when[3], 0) === when[3]
  )
    deadline = when[3];
  if (when?.[4]) {
    const day = when[4].toLowerCase();
    const index = [
      "sunday",
      "monday",
      "tuesday",
      "wednesday",
      "thursday",
      "friday",
      "saturday",
    ].indexOf(day);
    deadline = shift(
      today,
      day === "today"
        ? 0
        : day === "tomorrow"
          ? 1
          : (index - new Date(today).getUTCDay() + 7) % 7,
    );
  }
  const time = last(
    normalized,
    /\b(\d+(?:\.\d+)?)\s*(hours?|hrs?|h|minutes?|mins?|m)\s*(?:per\s+|a\s+|each\s+|every\s+|\/\s*)?(week(?:ly)?|day|daily|total)?\b/gi,
  );
  const count = Math.max(
    1,
    Math.min(7, (Date.parse(deadline) - Date.parse(today)) / 86400000),
  );
  const daily = time && /day|daily/i.test(time[3] || "");
  const mins = time
    ? Math.round(Number(time[1]) * (/^h/i.test(time[2]) ? 60 : 1))
    : 0;
  const weekly_minutes = Math.min(
    10080,
    Math.max(5, mins ? (daily ? mins * count : mins) : 300),
  );
  const first = message.split("\n")[0].trim();
  const brief = {
    title: first.slice(0, 120),
    starting_point:
      last(
        message,
        /\b(?:i (?:already |have (?:finished|completed) |know |completed |finished )|already (?:finished|completed) )[^.!?\n]*/gi,
      )?.[0].slice(0, 300) ?? "",
    deadline,
    weekly_minutes,
  };
  return {
    brief,
    daily: daily ? mins : undefined,
    assumed: !time || !when,
    hasDeadline: Boolean(when),
  };
}

// Proposed times only. Actual bookings go through the existing scheduler.
export function itinerary(
  data: Data,
  plan: GoalDraft,
  message: string,
  now: number,
) {
  const { today, prefs } = data;
  const { daily } = readPlan(message, today);
  const range = last(
    message.replace(/\d{4}-\d\d-\d\d/g, ""),
    /\b(\d{1,2})(?::(\d\d))?\s*(am|pm)?\s*(?:-|–|to)\s*(\d{1,2})(?::(\d\d))?\s*(am|pm)?\b/gi,
  );
  function hm(h: string, m: string, ap?: string) {
    const hours = ap ? (Number(h) % 12) + (/pm/i.test(ap) ? 12 : 0) : Number(h);
    return hours * 60 + Number(m || 0);
  }
  const from = range
    ? hm(
        range[1],
        range[2],
        range[3] ||
          (Number(range[1]) < Number(range[4]) ? range[6] : undefined),
      )
    : 0;
  const until = range ? hm(range[4], range[5], range[6]) : 1440;
  const zone = prefs.zone;
  const gap = prefs.break_minutes * 60000;
  const available = data.windows.filter((w) => w.kind === "available");
  const busy = [
    ...data.windows.filter((w) => w.kind === "busy"),
    ...data.plans,
    ...data.sessions
      .filter((s) => ["running", "paused"].includes(s.state))
      .map((s) => ({ starts_at: s.started_at, ends_at: s.cutoff_at })),
  ];
  const times: string[] = [];
  let remaining = plan.weekly_minutes;
  for (let n = 0; n < 7 && times.length < plan.steps.length; n++) {
    const day = shift(today, n);
    if (day > plan.deadline) break;
    const weekday = new Date(day).getUTCDay();
    if (
      (/weekdays only|no weekends/i.test(message) &&
        (weekday === 0 || weekday === 6)) ||
      (/weekends only/i.test(message) && weekday > 0 && weekday < 6)
    )
      continue;
    const wall = (m: number) =>
      Date.parse(
        toUTC(
          m === 1440
            ? shift(day, 1) + "T00:00"
            : day +
                "T" +
                String(Math.floor(m / 60)).padStart(2, "0") +
                ":" +
                String(m % 60).padStart(2, "0"),
          zone,
        ),
      );
    const limit =
      prefs.daily_limit -
      data.plans
        .filter((b) => isoDay(zone, new Date(b.starts_at)) === day)
        .reduce(
          (t, b) =>
            t + (Date.parse(b.ends_at) - Date.parse(b.starts_at)) / 60000,
          0,
        );
    let capacity = Math.min(daily ?? limit, limit);
    if (from >= until || until > 1440) break;
    let start = Math.max(wall(from), Math.ceil(now / 60000) * 60000 + 120000),
      end = wall(until);
    if (prefs.strict_hours && prefs.preferred_start && prefs.preferred_end) {
      start = Math.max(
        start,
        Date.parse(toUTC(day + "T" + prefs.preferred_start.slice(0, 5), zone)),
      );
      end = Math.min(
        end,
        Date.parse(toUTC(day + "T" + prefs.preferred_end.slice(0, 5), zone)),
      );
    }
    const windows = available.length
      ? available
          .map((w) => [Date.parse(w.starts_at), Date.parse(w.ends_at)])
          .sort((a, b) => a[0] - b[0])
      : [[start, end]];
    if (!range && !available.length) {
      if (end <= start) continue;
      const minutes = plan.steps[times.length].minutes;
      for (const block of busy
        .slice()
        .sort((a, b) => Date.parse(a.starts_at) - Date.parse(b.starts_at))) {
        if (start + minutes * 60000 > Date.parse(block.starts_at) - gap)
          start = Math.max(start, Date.parse(block.ends_at) + gap);
      }
      if (minutes <= Math.min(remaining, capacity, (end - start) / 60000)) {
        times.push(pretty(day) + " · time to confirm");
        remaining -= minutes;
      }
      continue;
    }
    for (const [lo, hi] of windows) {
      start = Math.max(start, lo);
      while (times.length < plan.steps.length) {
        const minutes = plan.steps[times.length].minutes;
        const finish = start + minutes * 60000;
        if (
          minutes > Math.min(remaining, capacity) ||
          finish > Math.min(end, hi)
        )
          break;
        const clash = busy.find(
          (b) =>
            Date.parse(b.starts_at) - gap < finish &&
            Date.parse(b.ends_at) + gap > start,
        );
        if (clash) {
          start = Date.parse(clash.ends_at) + gap;
          continue;
        }
        times.push(
          pretty(day) +
            " · " +
            clock(new Date(start).toISOString(), zone) +
            " – " +
            clock(new Date(finish).toISOString(), zone),
        );
        remaining -= minutes;
        capacity -= minutes;
        start = finish + gap;
      }
    }
  }
  return times;
}
