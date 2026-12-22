"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useApp } from "@/lib/context";
import { Button } from "./ui/button";
import { Theme, setTheme } from "./brand";
export function Profile({ welcome = false }: { welcome?: boolean }) {
  const { data, busy, demo, api, run, href } = useApp();
  const router = useRouter();
  const { prefs, me } = data;
  const [step, go] = useState(0);
  const questions = [
    "What should we call you?",
    "Which time zone do you use?",
    "When do you work best?",
    "What can LifeSync learn?",
  ];
  const [confirmation, setConfirmation] = useState("");
  const activeTimer = data.sessions.some(
    (s) => s.state === "running" || s.state === "paused",
  );
  const zones = [
    ...new Set([prefs.zone, "UTC", ...Intl.supportedValuesOf("timeZone")]),
  ];
  return (
    <div className={welcome ? "welcome-flow stack" : "columns"}>
      {welcome && (
        <div className="welcome-head" aria-live="polite">
          <small>Step {step + 1} of 4</small>
          <div className="step-dots" aria-hidden="true">
            {questions.map((q, i) => (
              <i key={q} data-active={i <= step} />
            ))}
          </div>
          <h1>{questions[step]}</h1>
          {step === 3 && (
            <p>
              Both choices are optional. Changes here take effect immediately.
            </p>
          )}
        </div>
      )}
      <form
        id="profile-form"
        hidden={welcome && step === 3}
        key={JSON.stringify([prefs, me.display_name])}
        className="panel sheet stack"
        onSubmit={async (e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          const value = (k: string) => String(form.get(k) || "").trim();
          const name = value("name") || null;
          const start = value("start"),
            end = value("end");
          const strict_hours = form.has("strict");
          const daily_limit = Number(value("limit") || prefs.daily_limit);
          const break_minutes = Number(value("gap") || prefs.break_minutes);
          if (welcome && step < 3) {
            if (
              step === 2 &&
              (start || end || strict_hours) &&
              (!start || !end || start >= end)
            ) {
              const field = e.currentTarget.elements.namedItem(
                "end",
              ) as HTMLInputElement;
              field.setCustomValidity(
                "Choose both times, with the end after the start.",
              );
              field.reportValidity();
              field.setCustomValidity("");
              return;
            }
            go(step + 1);
            return;
          }
          const success = await run(async () => {
            if (
              (start || end || strict_hours) &&
              (!start || !end || start >= end)
            )
              throw Error("Select both times with the end after the start.");
            if (
              (value("zone") || prefs.zone) !== prefs.zone ||
              daily_limit !== prefs.daily_limit ||
              strict_hours !== prefs.strict_hours ||
              break_minutes !== prefs.break_minutes ||
              start !== (prefs.preferred_start?.slice(0, 5) ?? "") ||
              end !== (prefs.preferred_end?.slice(0, 5) ?? "")
            )
              await api.write("PUT", "/me/preferences", {
                zone: value("zone") || prefs.zone,
                strict_hours,
                daily_limit,
                break_minutes,
                preferred_start: start || null,
                preferred_end: end || null,
                retention_days: prefs.retention_days,
              });
            if (name !== me.display_name)
              await api.write("PATCH", "/me", { display_name: name });
          }, "Profile saved");
          if (success && welcome) router.replace(href("recommendations"));
        }}
      >
        {!welcome && <h2>Profile</h2>}
        <label hidden={welcome && step !== 0}>
          Display name
          <input
            name="name"
            maxLength={80}
            defaultValue={me.display_name ?? ""}
            placeholder="Your name"
          />
        </label>
        <label hidden={welcome && step !== 1}>
          Time zone
          <select name="zone" defaultValue={prefs.zone} disabled={demo}>
            {zones.map((z) => (
              <option key={z}>{z}</option>
            ))}
          </select>
        </label>
        <div hidden={welcome && step !== 2} className="stack">
          <h3>Preferred focus hours</h3>
          <div className="pair">
            <label>
              From
              <input
                type="time"
                name="start"
                defaultValue={prefs.preferred_start?.slice(0, 5)}
              />
            </label>
            <label>
              Until
              <input
                type="time"
                name="end"
                defaultValue={prefs.preferred_end?.slice(0, 5)}
              />
            </label>
          </div>
          <small>
            Optional. Add your free hours in the planner to see suggestions.
          </small>
          {!demo && (
            <>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  name="strict"
                  defaultChecked={prefs.strict_hours}
                />
                Only schedule within these hours
              </label>
              <div className="pair">
                <label>
                  Daily limit (min)
                  <input
                    type="number"
                    name="limit"
                    min={1}
                    max={1440}
                    required
                    defaultValue={prefs.daily_limit}
                  />
                </label>
                <label>
                  Break (min)
                  <input
                    type="number"
                    name="gap"
                    min={0}
                    max={60}
                    required
                    defaultValue={prefs.break_minutes}
                  />
                </label>
              </div>
              <small>
                New plans respect these limits. Saved blocks stay fixed until
                you release them.
              </small>
            </>
          )}
        </div>
        {!welcome && <Button disabled={busy}>Save profile</Button>}
      </form>
      <div className="stack" hidden={welcome && step !== 3}>
        <section className="sheet panel stack">
          <h2>Personal forecasts</h2>
          <p>
            With your permission, LifeSync saves task and focus details at
            decision time and links them to your outcomes for personal modeling.
            Turning this off removes your model history.
          </p>
          <p className="muted">
            Estimates require a validated personal model. Optional ratings help
            assess usefulness. Only confirmed outcomes count toward accuracy.
          </p>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={me.ml_consent}
              disabled={busy || demo}
              onChange={(e) => {
                const granted = e.target.checked;
                if (
                  !granted &&
                  !confirm(
                    "Remove personal model history and turn off forecasts?",
                  )
                )
                  return;
                void run(
                  () => api.write("PUT", "/me/consent/ml", { granted }, "/me"),
                  "Consent updated",
                );
              }}
            />{" "}
            Allow personal modeling
          </label>
          {!demo && (
            <>
              <h3>Adaptive planning</h3>
              <p className="muted">
                Use future focus reviews, commitments, task deferrals, habit
                logs and schedule feedback to find patterns. Time suggestions
                stay within your preferred hours when using learned timing
                bonuses.
              </p>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={me.adaptive}
                  disabled={!me.ml_consent || busy}
                  onChange={(e) => {
                    const adaptive = e.target.checked;
                    void run(
                      () =>
                        api.write(
                          "PUT",
                          "/me/consent/ml",
                          { granted: true, adaptive },
                          "/me",
                        ),
                      adaptive
                        ? "Adaptive planning enabled"
                        : "Adaptive planning disabled",
                    );
                  }}
                />{" "}
                Learn from my routines and feedback
              </label>
              <small>
                {!me.ml_consent
                  ? "Enable personal modeling first. Leave both off for rules and preferences only."
                  : "Switch off adaptive planning to keep forecasts only. Switch off personal modeling to clear learned estimates and disable both."}
              </small>
            </>
          )}
          {demo && <small>Consent and time zone are fixed in the demo.</small>}
        </section>
        {!welcome && !demo && (
          <details className="panel sheet danger-zone">
            <summary className="cursor-pointer font-medium">
              Reset behavioral history
            </summary>
            <div className="stack mt-4">
              <p>
                This permanently clears focus history, check-ins, sleep and
                activity logs, habit logs, closed commitments, past calendar
                entries, plan feedback and learned models. Both personalization
                options turn off.
              </p>
              <p className="muted">
                Your account, preferences, tasks and their current status, habit
                definitions, ongoing commitments and live or future reservations
                stay in place.
              </p>
              {activeTimer && (
                <p role="alert">Finish your timer before resetting.</p>
              )}
              <label>
                Type RESET to confirm
                <input
                  value={confirmation}
                  onChange={(e) => setConfirmation(e.target.value)}
                  autoComplete="off"
                />
              </label>
              <Button
                variant="danger"
                disabled={activeTimer || busy || confirmation !== "RESET"}
                onClick={async () => {
                  if (
                    await run(
                      () =>
                        api.write(
                          "POST",
                          "/me/history/reset",
                          { confirmation },
                          "/me",
                        ),
                      "History reset and personalization disabled",
                    )
                  )
                    setConfirmation("");
                }}
              >
                Clear history
              </Button>
            </div>
          </details>
        )}
        {!welcome && (
          <div className="panel sheet stack">
            <div className="row">
              <h2>Appearance</h2>
              <Theme />
            </div>
            <div className="flex flex-wrap gap-2">
              {(["light", "dark", "system"] as const).map((mode) => (
                <Button
                  key={mode}
                  size="sm"
                  variant="outline"
                  onClick={() => setTheme(mode)}
                >
                  {mode.charAt(0).toUpperCase() + mode.slice(1)}
                </Button>
              ))}
            </div>
          </div>
        )}
      </div>
      {welcome && (
        <div className="row">
          <Button
            disabled={step === 0 || busy}
            variant="ghost"
            onClick={() => go(step - 1)}
          >
            Back
          </Button>
          <Button disabled={busy} form="profile-form" type="submit">
            {step === 3 ? "Open Planify" : "Continue"}
          </Button>
        </div>
      )}
    </div>
  );
}
