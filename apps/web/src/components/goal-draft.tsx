"use client";
import { useState, useEffect, type FormEvent } from "react";
import { ArrowRight, Plus, X } from "lucide-react";
import { useApp } from "@/lib/context";
import {
  duration,
  pretty,
  shift,
  type Goal,
  type GoalBrief,
  type GoalDraft,
} from "@/lib/model";
import { ruleDraft } from "@/lib/goals";
import { canDraft, localDraft } from "@/lib/local-coach";
import { Button } from "./ui/button";

export const sources = {
  rules: "Rule-based plan",
  local_ai: "On-device AI draft",
  cloud_ai: "Cloud AI draft",
  custom: "Edited plan",
};
export function DraftGoal({ close }: { close: (id?: string) => void }) {
  const {
    data: { today, goals },
  } = useApp();
  const [brief, update] = useState<GoalBrief>({
    title: "",
    deadline: shift(today, 7),
    weekly_minutes: 420,
    starting_point: "",
  });
  const [draft, show] = useState<GoalDraft>();
  const [ready, setReady] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [notice, warn] = useState("");
  useEffect(() => {
    void canDraft().then(setReady);
  }, []);
  async function preview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    warn("");
    if (
      (event.nativeEvent as SubmitEvent).submitter?.getAttribute("value") ===
      "ai"
    ) {
      setWaiting(true);
      try {
        show(await localDraft(brief, today));
        return;
      } catch {
        warn(
          "The device model couldn’t make a usable plan. Review the rule-based version instead.",
        );
      } finally {
        setWaiting(false);
      }
    }
    show(ruleDraft(brief));
  }
  if (!draft)
    return (
      <form className="sheet panel stack goal-form" onSubmit={preview}>
        <div className="row">
          <h2>What do you want to achieve?</h2>
          {!!goals.length && (
            <Button
              type="button"
              disabled={waiting}
              variant="ghost"
              onClick={() => close()}
            >
              Cancel
            </Button>
          )}
        </div>
        <fieldset className="stack" disabled={waiting}>
          <label>
            Goal
            <input
              required
              pattern=".*\S.*"
              maxLength={120}
              placeholder="Describe your goal"
              value={brief.title}
              onChange={(e) => update({ ...brief, title: e.target.value })}
            />
          </label>
          <label>
            Where are you now? (optional)
            <input
              maxLength={300}
              placeholder="What’s already done or blocking you?"
              value={brief.starting_point}
              onChange={(e) =>
                update({ ...brief, starting_point: e.target.value })
              }
            />
          </label>
          <div className="pair">
            <label>
              Deadline
              <input
                type="date"
                required
                min={today}
                max={shift(today, 3650)}
                value={brief.deadline}
                onChange={(e) => update({ ...brief, deadline: e.target.value })}
              />
            </label>
            <label>
              Hours per week
              <input
                type="number"
                min={0.09}
                max={168}
                step="any"
                required
                defaultValue={brief.weekly_minutes / 60}
                onChange={(e) =>
                  update({
                    ...brief,
                    weekly_minutes: Math.round(Number(e.target.value) * 60),
                  })
                }
              />
            </label>
          </div>
          <small>
            Adjust the suggested hours to your actual availability. Leave out
            passwords and private details.
          </small>
          <div className="goal-actions">
            <Button type="submit">
              {waiting ? "Drafting…" : "Preview plan"} <ArrowRight />
            </Button>
            {ready && (
              <Button type="submit" variant="outline" value="ai">
                Draft with on-device AI
              </Button>
            )}
          </div>
          <small>
            Preview uses rules and works from day one.{" "}
            {ready
              ? "Optional AI uses only these fields on this device."
              : "On-device AI is unavailable in this browser."}
          </small>
        </fieldset>
      </form>
    );
  return (
    <DraftReview
      draft={draft}
      close={close}
      back={() => show(undefined)}
      notice={notice}
      show={show}
    />
  );
}

export function DraftReview({
  draft,
  close,
  back,
  notice = "",
  show,
}: {
  draft: GoalDraft;
  close: (id?: string) => void;
  back: () => void;
  notice?: string;
  show: (draft: GoalDraft) => void;
}) {
  const { api, run, busy } = useApp();
  const brief = draft;
  const total = draft.steps.reduce((sum, s) => sum + s.minutes, 0);
  function edit(steps: GoalDraft["steps"]) {
    show({
      ...draft,
      source: draft.source === "cloud_ai" ? "cloud_ai" : "custom",
      steps,
    });
  }
  return (
    <form
      className="sheet panel stack goal-form"
      onSubmit={async (e) => {
        e.preventDefault();
        let id: string | undefined;
        if (
          await run(async () => {
            id = (await api.write<Goal>("POST", "/goals", draft)).id;
          }, "Goal and tasks saved")
        )
          close(id);
      }}
    >
      <div className="row">
        <small>{sources[draft.source]} · Review</small>
        <Button disabled={busy} variant="ghost" type="button" onClick={back}>
          Back
        </Button>
      </div>
      {notice && <p role="status">{notice}</p>}
      <h2>{brief.title}</h2>
      <p>
        {duration(total)} estimated · {duration(brief.weekly_minutes)} per week
        · Due {pretty(brief.deadline)}
      </p>
      {total > brief.weekly_minutes && (
        <p role="status">
          This is {duration(total - brief.weekly_minutes)} over one week’s
          budget. Start with a smaller step or spread the work over more weeks.
        </p>
      )}
      {brief.starting_point && <p>Starting point · {brief.starting_point}</p>}
      <small>
        Start with the first unfinished step. Later steps build on it. Edit
        estimates and remove anything you’ve done. Saving creates tasks and
        leaves your calendar unchanged.
      </small>
      <fieldset disabled={busy} className="stack">
        {draft.steps.map((step, i) => {
          const change = (patch: Partial<typeof step>) =>
            edit(draft.steps.map((s, j) => (j === i ? { ...s, ...patch } : s)));
          return (
            <div key={i} className="goal-step">
              <label>
                Step {i + 1}
                <input
                  required
                  maxLength={200}
                  pattern=".*\S.*"
                  value={step.title}
                  onChange={(e) => change({ title: e.target.value })}
                />
              </label>
              <label>
                Minutes
                <input
                  type="number"
                  min={5}
                  max={240}
                  required
                  value={step.minutes || ""}
                  onChange={(e) => change({ minutes: Number(e.target.value) })}
                />
              </label>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                disabled={draft.steps.length === 1}
                aria-label={"Remove step " + (i + 1)}
                onClick={() => edit(draft.steps.filter((_, j) => i !== j))}
              >
                <X />
              </Button>
              <label>
                Done when
                <textarea
                  rows={2}
                  maxLength={240}
                  required
                  value={step.criterion}
                  onChange={(e) => change({ criterion: e.target.value })}
                />
              </label>
            </div>
          );
        })}
        <div className="goal-actions">
          <Button
            type="submit"
            disabled={draft.steps.some((s) => !s.criterion.trim())}
          >
            Save goal and tasks
          </Button>
          <Button
            type="button"
            disabled={draft.steps.length >= 12}
            variant="outline"
            onClick={() =>
              edit([...draft.steps, { title: "", criterion: "", minutes: 25 }])
            }
          >
            <Plus />
            Add step
          </Button>
        </div>
      </fieldset>
    </form>
  );
}
