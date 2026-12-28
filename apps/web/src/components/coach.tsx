"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowUp,
  ArrowRight,
  CalendarDays,
  Check,
  MessageCircle,
  GraduationCap,
  SquarePen,
  SlidersHorizontal,
} from "lucide-react";
import { ApiError } from "@/lib/api";
import { ask } from "@/lib/ask";
import { useApp } from "@/lib/context";
import { planGoal } from "@/lib/goal-plan";
import { itinerary } from "@/lib/chat-plan";
import { duration, pretty, shift, type GoalDraft } from "@/lib/model";
import {
  StudyContext,
  StudyNote,
  type Comparison,
  type StudyHistory,
} from "./study-context";
import { DraftReview } from "./goal-draft";
import { PlanifyMark } from "./brand";
import { Origin } from "./ui/origin";
import { Modal } from "./ui/dialog";
import { PlanningNotice } from "./terms";
import { Button } from "./ui/button";

const cloudErrors = {
  limit: "Cloud AI reached a usage limit. Try again later.",
  timeout: "Cloud AI took too long to respond.",
  truncated: "Cloud AI stopped before finishing the reply.",
  invalid: "Cloud AI returned an unreadable or invalid reply.",
  provider: "Cloud AI is temporarily unavailable.",
};
type Answer = {
  cloud_failure?: keyof typeof cloudErrors | null;
  comparison?: Comparison | null;
  source: "cloud_ai" | "local_ai" | "unavailable";
  outline?: Pick<GoalDraft, "title" | "steps">;
  answer?: string;
};
const pilot = process.env.NEXT_PUBLIC_LIFESYNC_PILOT === "1";
type Mode = "plan" | "ask";
type Turn = {
  question: string;
  comparison?: Comparison | null;
  mode: Mode;
  draft?: GoalDraft;
  reply?: string;
  source?: "cloud_ai" | "local_ai" | "rules" | "unavailable";
  cloudFallback?: string;
  saved?: boolean;
  times?: string[];
};

function reference(turns: Turn[]) {
  const last = turns.at(-1);
  const draft = turns.findLast((t) => t.draft)?.draft;
  const summary =
    draft &&
    [
      draft.title,
      draft.deadline,
      draft.weekly_minutes + " minutes per week",
      ...draft.steps.map(
        (s, i) =>
          i + 1 + ". " + s.title + " (" + s.minutes + " min) " + s.criterion,
      ),
    ].join("\n");
  return (
    [summary, last?.reply].filter(Boolean).join("\n").slice(0, 1000) ||
    undefined
  );
}

function PlanReply({
  draft,
  times,
  latest,
  change,
  review,
}: {
  draft: GoalDraft;
  times: string[];
  latest: boolean;
  change: (draft: GoalDraft) => void;
  review: () => void;
}) {
  const { data, busy } = useApp();
  const { today } = data;
  const dragged = useRef<number | null>(null);
  function move(index: number, target: number) {
    if (index === target || target < 0 || target >= draft.steps.length) return;
    const steps = draft.steps.slice();
    steps.splice(target, 0, ...steps.splice(index, 1));
    change({ ...draft, steps });
  }
  function adjust(index: number, patch: Partial<GoalDraft["steps"][number]>) {
    change({
      ...draft,
      steps: draft.steps.map((step, j) =>
        index === j ? { ...step, ...patch } : step,
      ),
    });
  }
  const valid =
    draft.deadline >= today &&
    draft.deadline <= shift(today, 3650) &&
    Number.isInteger(draft.weekly_minutes) &&
    draft.weekly_minutes >= 5 &&
    draft.weekly_minutes <= 10080;
  const total = draft.steps.reduce((sum, s) => sum + s.minutes, 0);
  const summary = (
    <>
      {draft.steps.length} steps · {duration(total)} · Due{" "}
      {pretty(draft.deadline)}
    </>
  );
  if (!latest)
    return (
      <details className="old-plan">
        <summary>{draft.title} · Earlier draft</summary>
        <ol>
          {draft.steps.map((step, i) => (
            <li key={i}>
              {step.title} · {duration(step.minutes)}
            </li>
          ))}
        </ol>
      </details>
    );
  return (
    <div className="plan-reply">
      <h2>{draft.title}</h2>
      <p className="muted">{summary}</p>
      <ol>
        {draft.steps.map((s, i) => (
          <li
            key={i}
            onDragOver={(e) => {
              if (dragged.current !== null) e.preventDefault();
            }}
            onDrop={(e) => {
              e.preventDefault();
              if (dragged.current !== null) move(dragged.current, i);
              dragged.current = null;
            }}
          >
            <span
              title="Drag to reorder"
              draggable={!busy}
              onDragStart={(e) => {
                dragged.current = i;
                e.dataTransfer.setData("text/plain", String(i + 1));
              }}
              onDragEnd={() => (dragged.current = null)}
            >
              {i + 1}
            </span>
            <div className="step-edit">
              <textarea
                aria-label={"Draft title " + (i + 1)}
                rows={1}
                required
                maxLength={200}
                disabled={busy}
                value={s.title}
                onChange={(e) => adjust(i, { title: e.target.value })}
              />
              <div className="inline-duration">
                <button
                  aria-label={"Shorten step " + (i + 1)}
                  disabled={busy || s.minutes <= 5}
                  onClick={() =>
                    adjust(i, { minutes: Math.max(5, s.minutes - 5) })
                  }
                >
                  −
                </button>
                {duration(s.minutes)}
                <button
                  aria-label={"Extend step " + (i + 1)}
                  disabled={busy || s.minutes >= 240}
                  onClick={() =>
                    adjust(i, { minutes: Math.min(240, s.minutes + 5) })
                  }
                >
                  +
                </button>
              </div>
              <div className="inline-duration">
                <button
                  aria-label={"Move step " + (i + 1) + " up"}
                  disabled={busy || i === 0}
                  onClick={() => move(i, i - 1)}
                >
                  ↑
                </button>
                <button
                  aria-label={"Move step " + (i + 1) + " down"}
                  disabled={busy || i === draft.steps.length - 1}
                  onClick={() => move(i, i + 1)}
                >
                  ↓
                </button>
              </div>
              <small>{times[i] ?? "Needs time"}</small>
              <p>{s.criterion}</p>
            </div>
          </li>
        ))}
      </ol>
      {times.length < draft.steps.length && (
        <p role="status">
          Some steps don’t fit this week. Try a shorter step or a wider time
          window.
        </p>
      )}
      <details>
        <summary>
          <SlidersHorizontal /> Adjust deadline and hours ·{" "}
          {duration(draft.weekly_minutes)} per week
        </summary>
        <div className="pair">
          <label>
            Deadline
            <input
              type="date"
              value={draft.deadline}
              min={today}
              max={shift(today, 3650)}
              onChange={(e) => {
                if (e.target.value)
                  change({ ...draft, deadline: e.target.value });
              }}
            />
          </label>
          <label>
            Weekly budget (min)
            <input
              type="number"
              min={5}
              max={10080}
              value={draft.weekly_minutes || ""}
              onChange={(e) =>
                change({ ...draft, weekly_minutes: Number(e.target.value) })
              }
            />
          </label>
        </div>
      </details>
      <small>
        Proposed times in {data.prefs.zone}. Check your deadline and budget
        before saving. Nothing is booked.
      </small>
      <Button disabled={busy || !valid} onClick={review}>
        Review and edit tasks <ArrowRight />
      </Button>
    </div>
  );
}

function timing(
  data: Parameters<typeof itinerary>[0],
  plan: GoalDraft,
  thread: Turn[],
) {
  const goals = thread
    .filter((t) => t.mode === "plan")
    .map((t) => t.question)
    .join("\n");
  try {
    return itinerary(data, plan, goals, Date.now());
  } catch {
    return [];
  }
}

export function Planify() {
  const { data, api, demo, busy, href } = useApp();
  const [text, setText] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [mode, choose] = useState<Mode>("plan");
  const [review, edit] = useState(false);
  const [study, attach] = useState<StudyHistory>();
  const [showStudy, openStudy] = useState(false);
  const [confirmReset, confirm] = useState(false);
  const [cloud, allowCloud] = useState(false);
  const [loading, wait] = useState(false);
  const input = useRef<HTMLTextAreaElement>(null);
  const latest = useRef<HTMLElement>(null);
  const requestId = useRef(0);
  const latestPlan = turns.findLast((t) => t.draft);
  const prompt = turns.map((t) => t.question).join("\n");
  const remaining = 2000 - prompt.length - (turns.length ? 1 : 0);
  const empty = !turns.length;
  const draft = latestPlan?.draft;
  useEffect(() => {
    if (new URLSearchParams(window.location.search).get("mode") !== "ask")
      return;
    const id = requestAnimationFrame(() => choose("ask"));
    return () => cancelAnimationFrame(id);
  }, []);
  useEffect(() => {
    if (review) window.scrollTo({ top: 0, behavior: "instant" });
    else
      latest.current?.scrollIntoView({ block: "start", behavior: "instant" });
  }, [turns.length, review, loading]);
  useEffect(() => {
    const viewport = window.visualViewport;
    const field = input.current;
    if (!viewport || !field) return;
    const dock = field.closest<HTMLElement>(".planify-dock");
    function resize() {
      const gap = window.innerHeight - viewport!.height - viewport!.offsetTop;
      if (dock)
        dock.style.setProperty(
          "--keyboard",
          Math.max(0, Math.round(gap)) + "px",
        );
    }
    resize();
    viewport.addEventListener("resize", resize);
    viewport.addEventListener("scroll", resize);
    return () => {
      viewport.removeEventListener("resize", resize);
      viewport.removeEventListener("scroll", resize);
    };
  }, [review]);
  function reset() {
    confirm(false);
    requestId.current++;
    allowCloud(false);
    attach(undefined);
    openStudy(false);
    setTurns([]);
    setText("");
    edit(false);
    wait(false);
    choose("plan");
    input.current?.focus();
  }
  function update(patch: Partial<Turn>) {
    setTurns(turns.map((t) => (t === latestPlan ? { ...t, ...patch } : t)));
  }
  async function send() {
    const question = text.trim();
    if (!question || loading || busy || question.length > remaining) return;
    const id = ++requestId.current;
    const turn: Turn = { question, mode };
    const thread = [...turns, turn];
    setTurns(thread);
    attach(undefined);
    setText("");
    wait(true);
    const share = Boolean(cloud && pilot && !demo && data.me.cloud_coach);
    allowCloud(false);
    let result: Answer = { source: "unavailable" };
    try {
      // Consent covers only this message. Keep the rest of the thread private.
      if (!demo && (!pilot || study || share))
        result = await api.write<Answer>("POST", "/coach", {
          cloud_consent: share,
          message: share
            ? question
            : pilot
              ? "Study comparison"
              : thread.map((t) => t.question).join("\n"),
          mode,
          context: pilot ? undefined : reference(turns),
          study_history: study,
        });
    } catch (error) {
      if (id !== requestId.current) return;
      // Keep authentication and validation errors explicit. Never silently discard a study attachment.
      if (study || (error instanceof ApiError && error.status < 500)) {
        setTurns([
          ...turns,
          {
            ...turn,
            source: "unavailable",
            reply:
              error instanceof ApiError
                ? error.message
                : "I couldn’t reach LifeSync. Check your connection and sign-in, then retry.",
          },
        ]);
        wait(false);
        return;
      }
    }
    if (id !== requestId.current) return;
    let reply: Turn;
    if (mode === "ask") {
      const answer = result.answer
        ? result
        : await ask(
            question,
            data,
            draft,
            reference(turns),
            turns.at(-1)?.question,
          );
      if (id !== requestId.current) return;
      reply = { ...turn, source: answer.source, reply: answer.answer };
    } else {
      const brief = thread
        .filter((t) => t.mode === "plan")
        .map((t) => t.question)
        .join("\n");
      const resultPlan = await planGoal(
        brief,
        data.today,
        result.outline,
        result.source === "cloud_ai" ? "cloud_ai" : "local_ai",
      );
      if (id !== requestId.current) return;
      const plan = resultPlan.draft;
      reply = plan
        ? {
            ...turn,
            draft: plan,
            source: plan.source === "custom" ? "rules" : plan.source,
            times: timing(data, plan, thread),
          }
        : { ...turn, source: "rules", reply: resultPlan.reply };
    }
    setTurns([
      ...turns,
      {
        ...reply,
        cloudFallback:
          share && reply.source !== "cloud_ai"
            ? result.cloud_failure
              ? cloudErrors[result.cloud_failure]
              : result.outline
                ? "The cloud draft didn’t match your request or limits."
                : "Cloud AI couldn’t provide a usable reply."
            : undefined,
        comparison: result.comparison,
      },
    ]);
    wait(false);
  }
  if (draft && review)
    return (
      <>
        <h1 className="sr-only">Review your plan</h1>
        <DraftReview
          draft={draft}
          show={(plan) =>
            update({ draft: plan, times: timing(data, plan, turns) })
          }
          back={() => edit(false)}
          close={(id) => {
            if (id) update({ saved: true });
            edit(false);
          }}
        />
        <PlanningNotice />
      </>
    );
  return (
    <section className={"planify" + (empty ? " is-empty" : "")}>
      <div className="planify-bar row">
        <h1>Planify</h1>
        <div className="planify-mode" role="group" aria-label="Reply type">
          <button
            type="button"
            aria-pressed={mode === "plan"}
            disabled={loading}
            onClick={() => {
              choose("plan");
              input.current?.focus();
            }}
          >
            <CalendarDays />
            Plan
          </button>
          <button
            type="button"
            aria-pressed={mode === "ask"}
            disabled={loading}
            onClick={() => {
              choose("ask");
              input.current?.focus();
            }}
          >
            <MessageCircle />
            Ask
          </button>
        </div>

        <Button
          variant="ghost"
          size="sm"
          disabled={busy || (empty && !text && !study)}
          onClick={() =>
            (draft && !latestPlan?.saved) || text || study
              ? confirm(true)
              : reset()
          }
        >
          <SquarePen /> New chat
        </Button>
      </div>
      {confirmReset && (
        <Modal title="Start a new chat?" close={() => confirm(false)}>
          <p>
            This clears your messages and unsaved draft. Saved goals and tasks
            stay in your workspace.
          </p>
          <div className="row mt-6">
            <Button variant="outline" onClick={() => confirm(false)}>
              Keep editing
            </Button>
            <Button onClick={reset}>Clear and start over</Button>
          </div>
        </Modal>
      )}
      {empty ? (
        <div className="planify-welcome">
          <PlanifyMark />
          <h2>
            {mode === "plan" ? (
              <>
                What are we <em>planning?</em>
              </>
            ) : (
              <>
                What’s on <em>your mind?</em>
              </>
            )}
          </h2>
          <p>
            {mode === "plan"
              ? "Tell me your goal, deadline and free time. Already know the steps? List them after “Steps:”."
              : "Ask me how to start, what to prioritize or how to get unstuck."}
          </p>
          <div className="prompt-examples">
            {(mode === "plan"
              ? [
                  "Prepare for an exam in two weeks",
                  "Prepare a presentation by Friday",
                  "Make time for daily walks",
                ]
              : [
                  "How can I start a big task?",
                  "Which deadline comes first?",
                  "How can I protect my breaks?",
                ]
            ).map((example) => (
              <button
                key={example}
                type="button"
                onClick={() => {
                  setText(example);
                  input.current?.focus();
                }}
              >
                {example}
                <ArrowUp />
              </button>
            ))}
          </div>
        </div>
      ) : (
        <div className="planify-stream" aria-label="Conversation" role="log">
          {turns.map((t, i) => (
            <article key={i} ref={i === turns.length - 1 ? latest : null}>
              <p className="planify-user">{t.question}</p>
              <div className="planify-speaker">
                <PlanifyMark thinking={!t.source} />
                Planify <small>{t.mode === "plan" ? "Plan" : "Ask"}</small>
                {t.source === "rules" && (
                  <Origin kind="rule">
                    {t.reply
                      ? "Rule-based answer"
                      : demo
                        ? "Demo · Rules only"
                        : "Rule-based draft"}
                  </Origin>
                )}
                {t.source === "cloud_ai" && <Origin kind="ai">Cloud AI</Origin>}
                {t.source === "local_ai" && <Origin kind="ai">Local AI</Origin>}
              </div>
              {t.cloudFallback && (
                <p className="muted text-sm">
                  {t.cloudFallback} Planify used this device instead.
                </p>
              )}
              {t.comparison && <StudyNote comparison={t.comparison} />}
              {t.reply ? (
                <p className="planify-answer">{t.reply}</p>
              ) : t.saved ? (
                <p className="planify-saved">
                  <Check />
                  Saved to your tasks.{" "}
                  <Link href={href("goals")}>
                    View goals <ArrowRight />
                  </Link>
                </p>
              ) : t.draft ? (
                <PlanReply
                  draft={t.draft}
                  times={t.times ?? []}
                  latest={t === latestPlan && !loading}
                  change={(plan) =>
                    update({ draft: plan, times: timing(data, plan, turns) })
                  }
                  review={() => edit(true)}
                />
              ) : (
                <p role="status" className="muted">
                  {mode === "plan"
                    ? "Putting your plan together…"
                    : "Thinking…"}
                </p>
              )}
            </article>
          ))}
        </div>
      )}
      <div className="planify-dock">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void send();
          }}
        >
          {pilot && !demo && data.me.cloud_coach && (
            <label className="cloud-choice">
              <input
                type="checkbox"
                checked={cloud}
                disabled={loading}
                onChange={(event) => allowCloud(event.target.checked)}
              />{" "}
              <span>
                <strong>Use Cloud AI once</strong> · Send only the next message
                to Cloudflare. Leave out private details.
              </span>
            </label>
          )}
          <textarea
            ref={input}
            aria-label="Message Planify"
            rows={2}
            placeholder={
              mode === "ask"
                ? "Ask Planify a question…"
                : empty
                  ? "Describe your goal, deadline and available time…"
                  : "Tell me what to change…"
            }
            maxLength={Math.max(0, remaining)}
            readOnly={loading || remaining <= 0}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") e.currentTarget.blur();
              if (
                e.key === "Enter" &&
                !e.shiftKey &&
                !e.nativeEvent.isComposing
              ) {
                e.preventDefault();
                void send();
              }
            }}
          />
          <div className="row">
            <div className="study-controls">
              <small className="origin-state">
                {loading
                  ? "Thinking…"
                  : cloud
                    ? "Cloud AI requested"
                    : "Rules or on-device AI"}
              </small>
              {!demo && data.me.study_models && (
                <button
                  type="button"
                  className="study-trigger"
                  aria-haspopup="dialog"
                  disabled={loading || busy}
                  onClick={() => openStudy(true)}
                >
                  {study ? <Check /> : <GraduationCap />}
                  {study ? "Study added" : "Study"}
                </button>
              )}
            </div>
            <Button
              size="icon"
              type="submit"
              aria-label="Send message"
              disabled={
                busy || loading || !text.trim() || text.length > remaining
              }
            >
              <ArrowUp />
            </Button>
          </div>
        </form>
        {showStudy && (
          <StudyContext
            current={study}
            close={() => openStudy(false)}
            apply={(next) => {
              attach(next);
              openStudy(false);
              input.current?.focus();
            }}
          />
        )}
        <small>
          {remaining <= 0
            ? "Chat limit reached. Start a new chat to continue."
            : remaining - text.length < 180
              ? remaining - text.length + " characters left in this chat"
              : study
                ? "Your study details apply to the next message only. Select Study added to edit them."
                : demo
                  ? "Sample workspace · Chat clears when you leave."
                  : "Chat clears when you leave."}
        </small>
        <PlanningNotice />
      </div>
    </section>
  );
}
