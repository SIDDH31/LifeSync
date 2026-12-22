"use client";
import { useState } from "react";
import {
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  Clock,
  Flame,
  Moon,
  CircleCheckBig,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Remote, useApp } from "@/lib/context";
import {
  pretty,
  shift,
  duration,
  pct,
  type Report,
  type Patterns,
} from "@/lib/model";
import { Stats, Empty, OriginalForecast } from "./common";
import { Button } from "./ui/button";

const metrics = {
  focus_minutes: "Focus minutes",
  done: "Habits done",
  sleep_minutes: "Sleep minutes",
  energy: "Energy (1–5)",
  mood: "Mood (1–5)",
  completed: "Commitments kept",
};
type Metric = keyof typeof metrics;
export function Trend({
  report,
  initial = "focus_minutes",
}: {
  report: Report;
  initial?: Metric;
}) {
  const [key, set] = useState<Metric>(initial);
  const rows = report.days.map((d) => ({
    ...d,
    label: pretty(d.local_date, { day: "numeric", month: "short" }),
  }));
  const axes = (
    <>
      <CartesianGrid
        vertical={false}
        stroke="var(--line)"
        strokeDasharray="4 5"
      />
      <XAxis
        dataKey="label"
        axisLine={false}
        tickLine={false}
        minTickGap={14}
        tickMargin={10}
        tick={{ fontSize: 11, fill: "var(--sub)" }}
      />
      <YAxis
        width={36}
        axisLine={false}
        tickLine={false}
        allowDecimals={false}
        tick={{ fontSize: 11, fill: "var(--sub)" }}
      />
      <Tooltip
        contentStyle={{
          border: "1px solid var(--line)",
          background: "var(--paper)",
          borderRadius: 12,
        }}
        cursor={{ stroke: "var(--green)", fill: "var(--mint)" }}
      />
    </>
  );
  return (
    <section className="panel sheet trend">
      <div className="row flex-wrap">
        <h2>
          {
            {
              focus_minutes: "How much time did I focus?",
              done: "Which days did I follow through?",
              sleep_minutes: "How much sleep did I log?",
              energy: "How did my energy change?",
              mood: "How did my mood change?",
              completed: "Am I keeping my commitments?",
            }[key]
          }
        </h2>
        <select
          aria-label="Chart metric"
          className="inline-field"
          value={key}
          onChange={(e) => set(e.target.value as Metric)}
        >
          {Object.entries(metrics).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
      </div>
      {rows.some((r) => r[key] != null) ? (
        <div className="plot" role="group" aria-label={metrics[key]}>
          <ResponsiveContainer
            width="100%"
            height="100%"
            minWidth={0}
            initialDimension={{ width: 300, height: 225 }}
          >
            {key === "focus_minutes" || key === "sleep_minutes" ? (
              <AreaChart
                data={rows}
                margin={{ top: 10, left: 0, right: 15, bottom: 5 }}
              >
                <defs>
                  <linearGradient id="wash" x1="0" y1="0" x2="0" y2="1">
                    <stop
                      offset="0"
                      stopColor="var(--accent)"
                      stopOpacity={0.38}
                    />
                    <stop
                      offset="1"
                      stopColor="var(--accent)"
                      stopOpacity={0}
                    />
                  </linearGradient>
                </defs>
                {axes}
                <Area
                  name={metrics[key]}
                  type="linear"
                  dataKey={key}
                  dot={{ r: 3, fill: "var(--paper)" }}
                  stroke="var(--green)"
                  strokeWidth={2.5}
                  fill="url(#wash)"
                  isAnimationActive={false}
                />
              </AreaChart>
            ) : (
              <BarChart data={rows}>
                {axes}
                <Bar
                  name={metrics[key]}
                  dataKey={key}
                  fill="var(--green)"
                  radius={[5, 5, 0, 0]}
                  maxBarSize={38}
                  isAnimationActive={false}
                />
              </BarChart>
            )}
          </ResponsiveContainer>
        </div>
      ) : (
        <Empty>No {metrics[key].toLowerCase()} recorded for this period.</Empty>
      )}
      <details>
        <summary>View daily values</summary>
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>{metrics[key]}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((d) => (
              <tr key={d.local_date}>
                <td>{d.label}</td>
                <td>{d[key] ?? "Not recorded"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
function SleepEnergy({ report }: { report: Report }) {
  const days = report.days.flatMap((d) =>
    d.sleep_minutes == null || d.energy == null
      ? []
      : [{ date: d.local_date, sleep: d.sleep_minutes, energy: d.energy }],
  );
  const latest = Math.max(480, ...days.map((d) => d.sleep));
  const interval = Math.ceil(latest / 120) * 15;
  const span = interval * 8;
  // Only paired observations. Co-located days share a point and a keyboard stop.
  const groups = new Map<string, typeof days>();
  for (const day of days) {
    const key = Math.round(day.sleep / interval) + "-" + day.energy;
    groups.set(key, [...(groups.get(key) ?? []), day]);
  }
  const [selected, pick] = useState<string>();
  return (
    <section className="sheet panel stack">
      <h2>How do sleep and energy move together?</h2>
      {days.length < 3 ? (
        <p className="muted">
          Log both sleep and energy on at least three days in this period to
          compare them.
        </p>
      ) : (
        <>
          <p className="muted">
            Sleep is grouped to the nearest {duration(interval)} for each energy
            rating. Select a point for exact values. An association doesn’t
            establish cause.
          </p>
          <div
            className="pair-chart"
            role="group"
            aria-label="Sleep hours against energy from 1 to 5"
          >
            {[1, 2, 3, 4, 5].map((n) => (
              <span style={{ bottom: (n - 1) * 25 + "%" }} key={n}>
                {n}
              </span>
            ))}
            {[...groups].map(([key, records]) => {
              const d = records[0];
              const label =
                "Energy " +
                d.energy +
                " of 5 · " +
                records
                  .map((r) => pretty(r.date) + " (" + duration(r.sleep) + ")")
                  .join(", ");
              return (
                <button
                  key={key}
                  aria-label={label}
                  onClick={() => pick(label)}
                  onFocus={() => pick(label)}
                  onBlur={() => pick(undefined)}
                  onMouseEnter={() => pick(label)}
                  onMouseLeave={() => pick(undefined)}
                  style={{
                    left: Math.round(d.sleep / interval) * 12.5 + "%",
                    bottom: 25 * (d.energy - 1) + "%",
                  }}
                />
              );
            })}
            <div className="row">
              <small>0 h</small>
              <small>Sleep</small>
              <small>{span / 60} h</small>
            </div>
          </div>
          <small role="status">
            {selected ?? "Select a point to see the recorded days."}
          </small>
          <details>
            <summary>View paired values</summary>
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Sleep</th>
                  <th>Energy</th>
                </tr>
              </thead>
              <tbody>
                {days.map((d) => (
                  <tr key={d.date}>
                    <td>{pretty(d.date)}</td>
                    <td>{duration(d.sleep)}</td>
                    <td>{d.energy}/5</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </details>
        </>
      )}
    </section>
  );
}
function PatternsPanel({ path }: { path: string }) {
  return (
    <Remote<Patterns> path={path}>
      {({ hours, versions }) => (
        <>
          <section className="panel sheet">
            <h2>When do I focus most?</h2>
            <p className="hint">
              Local start times · Confirmed minutes as a share of planned time
              for reviewed sessions. Task mix and missing reviews can change
              this pattern.
            </p>
            {!hours.length && (
              <Empty>Finish a session to see its start hour here.</Empty>
            )}
            {hours.map((h) => (
              <div className="record" key={h.hour}>
                <div className="row flex-wrap">
                  <b>{String(h.hour).padStart(2, "0")}:00</b>
                  <span>
                    {h.share == null
                      ? "Awaiting review"
                      : duration(h.minutes) +
                        " of " +
                        duration(h.planned) +
                        " · " +
                        pct(h.share)}
                  </span>
                </div>
                {h.share != null && (
                  <div className="hour-share" aria-hidden="true">
                    <span style={{ width: pct(h.share) }} />
                  </div>
                )}
                <small>
                  {h.reviewed} reviewed · {h.pending} pending
                </small>
              </div>
            ))}
          </section>
          {versions.length > 0 && (
            <section className="panel sheet">
              <h2>Forecast review</h2>
              <p className="hint">
                ML estimates issued this period with known outcomes. Lower error
                is better. The comparison uses your history at each decision.
              </p>
              {versions.map((v) => {
                const focus = v.target === "focus";
                const display = (loss: number) =>
                  focus ? loss.toFixed(1) + " min" : loss.toFixed(3);
                return (
                  <div key={v.target + v.revision} className="record">
                    <b>
                      {focus ? "Focus" : "Completion"} · {v.revision}
                    </b>
                    <p>
                      {v.observed} of {v.issued} outcomes known
                    </p>
                    {v.loss != null && v.baseline_loss != null && (
                      <p>
                        {focus ? "Mean absolute error" : "Brier score"} ·{" "}
                        {display(v.loss)} with ML · {display(v.baseline_loss)}{" "}
                        using history alone
                      </p>
                    )}
                    {!focus && (
                      <small>
                        The Brier score averages the squared difference between
                        the forecast probability and the outcome, coded 1 for
                        kept and 0 for missed.
                      </small>
                    )}
                  </div>
                );
              })}
            </section>
          )}
        </>
      )}
    </Remote>
  );
}
export function Analytics({ weekly = false }: { weekly?: boolean }) {
  const { data, api, busy, run, demo } = useApp();
  const [period, set] = useState(weekly ? "week" : "month");
  const [date, jump] = useState(data.today);
  return (
    <Remote<Report> path={`/insights?period=${period}&start=${date}`}>
      {(report) => {
        const total = report.totals;
        const resolved = data.me.ml_consent
          ? data.commitments.filter(
              (c) =>
                ["yes", "no"].includes(c.state) &&
                c.local_date >= report.start &&
                c.local_date <= report.through,
            )
          : [];
        const outstanding = data.commitments.filter(
          (c) =>
            c.state === "unresolved" &&
            c.local_date >= report.start &&
            c.local_date <= report.through,
        );
        return (
          <div className="stack">
            <div className="row flex-wrap">
              <div className="flex items-center gap-2">
                <CalendarDays />
                {pretty(report.start, {
                  day: "numeric",
                  month: "short",
                })}{" "}
                –{" "}
                {pretty(report.through, {
                  day: "numeric",
                  month: "short",
                  year: "numeric",
                })}
                {report.so_far ? " · So far" : ""}
              </div>
              <div className="flex items-center gap-1">
                {!weekly && (
                  <select
                    aria-label="Period"
                    className="inline-field"
                    value={period}
                    onChange={(e) => {
                      set(e.target.value);
                      jump(data.today);
                    }}
                  >
                    <option value="week">Weekly</option>
                    <option value="month">Monthly</option>
                  </select>
                )}
                <Button
                  variant="outline"
                  size="icon"
                  aria-label="Previous period"
                  onClick={() => jump(shift(report.start, -1))}
                >
                  <ChevronLeft />
                </Button>
                <Button
                  variant="outline"
                  size="icon"
                  aria-label="Next period"
                  disabled={report.so_far}
                  onClick={() => jump(shift(report.through, 1))}
                >
                  <ChevronRight />
                </Button>
              </div>
            </div>
            {weekly && (
              <p className="report-note">
                {total.reviewed
                  ? "You confirmed " +
                    duration(total.focus_minutes) +
                    " of focus. "
                  : "No focus sessions have been confirmed. "}
                {total.completed + total.missed
                  ? "You kept " +
                    total.completed +
                    " of " +
                    (total.completed + total.missed) +
                    " resolved commitments."
                  : "No commitments have been resolved yet."}
              </p>
            )}
            <Stats
              items={[
                {
                  label: "Follow-through",
                  value: pct(total.follow_through),
                  icon: <CircleCheckBig />,
                  hint: `${total.completed} kept · ${total.missed} missed`,
                },
                {
                  label: "Focus time",
                  value: duration(total.focus_minutes),
                  icon: <Clock />,
                  hint: `${total.reviewed} reviewed sessions`,
                },
                {
                  label: "Habit adherence",
                  value: pct(total.habit_adherence),
                  icon: <Flame />,
                  hint: `${total.done} done · ${total.habit_missed} missed`,
                },
                {
                  label: "Average sleep",
                  value: duration(total.mean_sleep_minutes),
                  icon: <Moon />,
                  hint: "Recorded nights only",
                },
              ]}
            />
            <Trend report={report} />
            {!weekly && <SleepEnergy key={report.start} report={report} />}
            {!demo && (
              <PatternsPanel
                path={`/insights/patterns?period=${period}&start=${date}`}
              />
            )}
            <section className="panel sheet stack">
              <h2>Review & coverage</h2>
              <p>
                Follow-through covers resolved commitments on closed days.{" "}
                {total.outcome_coverage == null
                  ? "No eligible commitments yet."
                  : pct(total.outcome_coverage) +
                    " of eligible outcomes are known."}
              </p>
              <p className="muted">
                {total.unresolved} unresolved · {total.live_completed} of{" "}
                {total.live} live commitments complete · {total.awaiting_review}{" "}
                sessions awaiting review
              </p>
              {outstanding.map((c) => (
                <div className="record" key={c.id}>
                  <p>
                    {c.local_date} ·{" "}
                    {data.tasks.find((t) => t.id === c.task_id)?.title}
                  </p>
                  <div className="flex gap-2 mt-2">
                    {["yes", "no", "withdrawn"].map((outcome, i) => (
                      <Button
                        key={outcome}
                        size="sm"
                        variant="outline"
                        disabled={busy}
                        onClick={() =>
                          run(
                            () =>
                              api.write("PATCH", "/commitments/" + c.id, {
                                outcome,
                              }),
                            "Outcome saved",
                          )
                        }
                      >
                        {["Kept", "Missed", "Withdrawn"][i]}
                      </Button>
                    ))}
                  </div>
                </div>
              ))}
              {resolved.length > 0 && (
                <details>
                  <summary className="text-link">
                    Review past task estimates
                  </summary>
                  {resolved.map((c) => (
                    <div className="record" key={c.id}>
                      <p>
                        {c.local_date} ·{" "}
                        {data.tasks.find((t) => t.id === c.task_id)?.title} ·{" "}
                        {c.state === "yes" ? "Kept" : "Missed"}
                      </p>
                      <OriginalForecast path={"/commitments/" + c.id} />
                    </div>
                  ))}
                </details>
              )}
            </section>
          </div>
        );
      }}
    </Remote>
  );
}
