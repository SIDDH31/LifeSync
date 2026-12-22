"use client";
import { useEffect, useState } from "react";
import { Origin } from "./ui/origin";
import { forecastAdvice } from "@/lib/forecast-advice";
import { Remote, useApp } from "@/lib/context";
import type { Forecast } from "@/lib/model";
import { duration, pct } from "@/lib/model";
import { Sparkles } from "lucide-react";
import { Button } from "./ui/button";
export function Empty({
  children,
  action,
  label,
}: {
  children: React.ReactNode;
  action?: () => void;
  label?: string;
}) {
  return (
    <div className="empty">
      <p>{children}</p>
      {action && (
        <Button size="sm" variant="outline" onClick={action}>
          {label}
        </Button>
      )}
    </div>
  );
}
const factors: Record<string, string> = {
  hour: "Start hour",
  day: "Day of week",
  budget: "Planned duration",
  priority: "Task priority",
  open: "Other commitments",
  remaining: "Time left today",
  age: "Task age",
  slack: "Time to deadline",
  deadline: "Deadline availability",
  history: "Earlier outcomes",
};

function Estimate({ f, path }: { f: Forecast; path: string }) {
  const { api, run, busy } = useApp();
  const focus = f.unit === "minutes";
  const probability =
    f.value != null && f.value < 0.01
      ? "Under 1%"
      : f.value != null && f.value > 0.99
        ? "Over 99%"
        : pct(f.value);
  const describe = (factor: string) =>
    (factors[factor.slice(0, -1)] ?? "Context") +
    (factor.endsWith("+") ? " raised" : " lowered") +
    " the estimate.";
  return (
    <div className="estimate">
      <div className="flex gap-2 items-center flex-wrap">
        <Sparkles aria-hidden="true" />
        <Origin kind="ml">Experimental ML estimate</Origin>
        <span>· {f.version}</span>
      </div>
      <strong>
        {focus
          ? "About " + duration(f.value) + " of confirmed focus"
          : probability + " estimated chance of completion by day end"}
      </strong>
      <p>
        {focus
          ? "Based on reviewed sessions. Your actual focus time may differ."
          : "Based on resolved commitments. Missing outcomes can skew this estimate."}
      </p>
      {f.outcome != null && (
        <b>
          Observed ·{" "}
          {focus
            ? duration(f.outcome) + " confirmed"
            : f.outcome === 1
              ? "Kept"
              : "Missed"}
        </b>
      )}
      <details>
        <summary>How was this estimated?</summary>
        <p>
          LifeSync used the information recorded{" "}
          {focus ? "when you started" : "when you committed"}.
        </p>
        {f.factors.length > 0 && (
          <p>
            {f.factors.map(describe).join(" ")} These comparisons are relative
            to your training history and don’t establish cause.
          </p>
        )}
        {f.support_count != null && f.validation_error != null && (
          <p>
            {focus
              ? "Mean absolute error across " +
                f.support_count +
                " validation sessions with similar budgets was " +
                f.validation_error.toFixed(1) +
                " min."
              : "Across " +
                f.support_count +
                " validation cases in this probability range, the average estimate differed from the observed rate by " +
                (100 * f.validation_error).toFixed(1) +
                " percentage points."}
          </p>
        )}
      </details>
      <div className="flex items-center flex-wrap gap-2">
        <span>Was this useful?</span>
        {(["helpful", "unhelpful"] as const).map((rating) => (
          <Button
            size="sm"
            variant={rating === f.rating ? "default" : "outline"}
            type="button"
            disabled={busy}
            key={rating}
            aria-pressed={rating === f.rating}
            onClick={() =>
              run(
                () =>
                  api.write(
                    "PUT",
                    path + "/feedback",
                    { rating: rating === f.rating ? null : rating },
                    path,
                  ),
                rating === f.rating ? "Rating removed" : "Feedback saved",
              )
            }
          >
            {rating === "helpful" ? "Helpful" : "Not helpful"}
          </Button>
        ))}
      </div>
    </div>
  );
}
export function OriginalForecast({ path }: { path: string }) {
  const [expanded, toggle] = useState(false);
  return (
    <details onToggle={(event) => toggle(event.currentTarget.open)}>
      <summary className="text-link">Original forecast</summary>
      {expanded && <Prediction path={path} historical />}
    </details>
  );
}

function Advice({ path, forecast }: { path: string; forecast: Forecast }) {
  const { data } = useApp();
  const [now, tick] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => tick(Date.now()), 30000);
    return () => clearInterval(timer);
  }, []);
  const advice = forecastAdvice(data, path, forecast, now);
  return advice ? (
    <p>
      <b>{advice.label}</b> · {advice.text}
    </p>
  ) : null;
}
export function Prediction({
  path,
  historical = false,
}: {
  path: string;
  historical?: boolean;
}) {
  const reasons: Record<string, string> = {
    consent_disabled: "Personal forecasts are off",
    no_snapshot: "No snapshot at the start",
    insufficient_history: "More recorded history needed",
    no_validated_model: "No validated model available",
    low_confidence: "Too little reliable evidence for this estimate",
    invalid_model: "Personal model couldn’t be verified",
    inference_failed: "Forecast temporarily unavailable",
    demo: "Forecasts unavailable in demo",
  };
  return (
    <div className="prediction">
      <Remote<Forecast> path={path + "/forecast"}>
        {(f) => (
          <>
            {f.source === "ml" &&
            f.status === "available" &&
            f.value !== null ? (
              <Estimate f={f} path={path + "/forecast"} />
            ) : (
              <div>
                <span>
                  {reasons[f.reason ?? ""] ?? "Prediction unavailable"}
                </span>
              </div>
            )}
            {!historical && <Advice path={path} forecast={f} />}
          </>
        )}
      </Remote>
    </div>
  );
}
export function Stats({
  items,
}: {
  items: {
    label: string;
    value: string;
    icon: React.ReactNode;
    hint?: string;
    progress?: number;
  }[];
}) {
  return (
    <div className="stats">
      {items.map(({ label, value, icon, hint, progress }, i) => (
        <div
          key={label}
          className={"sheet stat " + ["green", "blue", "orange", "purple"][i]}
        >
          <div className="flex items-center gap-2">
            <i>{icon}</i>
            {label}
          </div>
          <div className="row">
            <b>{value}</b>
            {progress != null && (
              <div
                className="ring"
                aria-hidden="true"
                style={{ "--pct": progress * 100 + "%" } as React.CSSProperties}
              />
            )}
          </div>
          {hint && <small>{hint}</small>}
        </div>
      ))}
    </div>
  );
}
