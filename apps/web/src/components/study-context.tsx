import { useState } from "react";
import { Origin } from "./ui/origin";
import { Button } from "./ui/button";
import { Modal } from "./ui/dialog";

export type StudyHistory =
  | { kind: "ratings"; ratings: number[] }
  | {
      kind: "coursework";
      days_until_due: 7;
      submitted: number;
      on_time: number;
    };

export type Comparison = {
  status: "matched" | "unsupported" | "unavailable";
  tip?: string | null;
  explanation: string;
  version?: string | null;
  models?: string | null;
};

export function StudyContext({
  current,
  apply,
  close,
}: {
  current?: StudyHistory;
  apply: (history?: StudyHistory) => void;
  close: () => void;
}) {
  const [kind, setKind] = useState(current?.kind ?? "ratings");
  const [values, setValues] = useState(
    current?.kind === "ratings" ? current.ratings.join(", ") : "",
  );
  const [attempts, setAttempts] = useState(
    current?.kind === "coursework" ? String(current.submitted) : "",
  );
  const [hits, setHits] = useState(
    current?.kind === "coursework" ? String(current.on_time) : "",
  );
  const [confirm, setConfirm] = useState(current?.kind === "coursework");
  const validRatings = /^[0-4](?:(?:\s*,\s*|\s+)[0-4]){0,6}$/.test(
    values.trim(),
  );
  const validCoursework =
    /^\d+$/.test(attempts) &&
    /^\d+$/.test(hits) &&
    Number(attempts) > 0 &&
    Number(attempts) <= 10000 &&
    Number(hits) <= Number(attempts);
  return (
    <Modal title="Study" close={close}>
      <form
        className="stack"
        onSubmit={(event) => {
          event.preventDefault();
          if (kind === "ratings" && validRatings)
            apply({
              kind,
              ratings: values
                .trim()
                .split(/[\s,]+/)
                .map(Number),
            });
          if (kind === "coursework" && validCoursework && confirm)
            apply({
              kind,
              days_until_due: 7,
              submitted: Number(attempts),
              on_time: Number(hits),
            });
        }}
      >
        <p>
          Get a study tip for any subject. Planify uses your recent progress and
          public research models to suggest a strategy. Tips are experimental.
        </p>
        <label>
          Compare with
          <select
            value={kind}
            onChange={(e) =>
              setKind(
                e.target.value === "coursework" ? "coursework" : "ratings",
              )
            }
          >
            <option value="ratings">Daily learning goals</option>
            <option value="coursework">Coursework submissions</option>
          </select>
        </label>
        {kind === "ratings" ? (
          <>
            <label>
              Recent study ratings
              <input
                value={values}
                onChange={(e) => setValues(e.target.value)}
                placeholder="For example, 1, 2, 3"
                required
                maxLength={50}
                aria-describedby="rating-guide"
              />
            </label>
            <small id="rating-guide">
              How much of your study goal did you reach? Use 0 for none and 4
              for all. Enter up to seven consecutive days ending yesterday,
              oldest first. Leave out missing days and start after the last gap.
            </small>
            {values && !validRatings && (
              <p role="alert">
                Enter one to seven whole numbers from 0 to 4, separated by
                commas or spaces.
              </p>
            )}
          </>
        ) : (
          <>
            <p>
              Count only earlier submissions for this course, through yesterday.
              Leave out missing work and transferred credit.
            </p>
            <div className="pair">
              <label>
                Submitted
                <input
                  required
                  type="number"
                  min={1}
                  max={10000}
                  value={attempts}
                  onChange={(e) => setAttempts(e.target.value)}
                />
              </label>
              <label>
                On time
                <input
                  required
                  type="number"
                  min={0}
                  max={attempts || 10000}
                  value={hits}
                  onChange={(e) => setHits(e.target.value)}
                />
              </label>
            </div>
            {hits && attempts && !validCoursework && (
              <p role="alert">
                Check the counts. On-time work cannot exceed submissions.
              </p>
            )}
            <label className="study-confirm">
              <input
                type="checkbox"
                checked={confirm}
                onChange={(e) => setConfirm(e.target.checked)}
              />
              My tutor-marked assignment is due in seven days.
            </label>
          </>
        )}
        <small>
          The comparison runs locally. These fields are used once and stay out
          of your saved tasks. Only the strategy is passed to the chat model.
        </small>
        <div className="row">
          <Button
            type="submit"
            disabled={
              kind === "ratings" ? !validRatings : !validCoursework || !confirm
            }
          >
            Use for next message
          </Button>
          {current && (
            <Button type="button" variant="ghost" onClick={() => apply()}>
              Remove
            </Button>
          )}
        </div>
      </form>
    </Modal>
  );
}

export function StudyNote({ comparison }: { comparison: Comparison }) {
  if (comparison.status !== "matched")
    return <small role="status">{comparison.explanation}</small>;
  return (
    <div className="study-note">
      <Origin kind="ml">Experimental study comparison</Origin>
      <p>
        <strong>Study tip · </strong>
        {comparison.tip}
      </p>
      <details>
        <summary>Why this study tip?</summary>
        <p>{comparison.explanation}</p>
        <small>
          {comparison.models} · {comparison.version} · Strategy chosen by a
          planning rule. This comparison is not a guarantee or medical advice.
        </small>
      </details>
    </div>
  );
}
