"use client";
import { useApp, type Dialog } from "@/lib/context";
import { localTime, toUTC, shift } from "@/lib/model";
import { Modal } from "./ui/dialog";
import { Button } from "./ui/button";

export function Editor({
  dialog: d,
  close,
  error,
}: {
  dialog: Dialog;
  close: () => void;
  error: string;
}) {
  const { api, run, busy, data } = useApp(),
    zone = data.prefs.zone;
  const task = d.type === "task" ? d.task : null;
  const release = d.type === "delete" && d.path.startsWith("/plans/");
  const uncommit = d.type === "delete" && d.path.startsWith("/commitments/");
  const title = uncommit
    ? "Remove commitment?"
    : release
      ? "Release block?"
      : d.type === "delete"
        ? "Delete record?"
        : d.type === "window"
          ? "Add time window"
          : d.type === "habit"
            ? "Add habit"
            : task
              ? "Edit task"
              : "Add task";
  return (
    <Modal title={title} close={close}>
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          const value = (key: string) => String(form.get(key) || "").trim();
          void run(
            async () => {
              if (d.type === "delete") return api.write("DELETE", d.path);
              if (d.type === "habit")
                return api.write("POST", "/habits", {
                  name: value("name"),
                  started: data.today,
                });
              if (d.type === "window") {
                const starts_at = toUTC(
                  value("day") + "T" + value("start"),
                  zone,
                );
                const ends_at = toUTC(
                  (value("end") === "00:00"
                    ? shift(value("day"), 1)
                    : value("day")) +
                    "T" +
                    value("end"),
                  zone,
                );
                if (starts_at >= ends_at)
                  throw Error("Choose an end time after the start.");
                return api.write("POST", "/windows", {
                  kind: value("kind"),
                  starts_at,
                  ends_at,
                });
              }
              const body = {
                title: value("title"),
                priority: Number(value("priority")),
                difficulty: Number(value("difficulty")),
                block_minutes: Number(value("duration")) || null,
                due_at: value("due")
                  ? toUTC(value("due"), zone, task?.due_at)
                  : null,
              };
              if (!body.title) throw Error("Enter a task title.");
              await api.write(
                task ? "PATCH" : "POST",
                task ? "/tasks/" + task.id : "/tasks",
                body,
              );
            },
            d.type === "delete"
              ? release
                ? "Block released"
                : uncommit
                  ? "Commitment removed"
                  : "Record removed"
              : task
                ? "Task updated"
                : "Saved",
          );
        }}
      >
        {d.type === "task" && (
          <>
            <label>
              Task title
              <input
                name="title"
                maxLength={200}
                required
                defaultValue={task?.title}
                placeholder="What needs doing?"
              />
            </label>
            <div className="pair">
              <label>
                Minutes
                <input
                  type="number"
                  name="duration"
                  min={1}
                  max={1440}
                  defaultValue={task ? (task.block_minutes ?? "") : 25}
                />
              </label>
              <label>
                Priority
                <select name="priority" defaultValue={task?.priority ?? 2}>
                  <option value="1">Low</option>
                  <option value="2">Normal</option>
                  <option value="3">High</option>
                </select>
              </label>
            </div>
            <label>
              Difficulty
              <select name="difficulty" defaultValue={task?.difficulty ?? 2}>
                <option value="1">Light</option>
                <option value="2">Moderate</option>
                <option value="3">Demanding</option>
              </select>
            </label>
            <label>
              Deadline · {zone} (optional)
              <input
                type="datetime-local"
                name="due"
                defaultValue={task?.due_at ? localTime(task.due_at, zone) : ""}
              />
            </label>
          </>
        )}
        {d.type === "habit" && (
          <label>
            Daily habit
            <input
              name="name"
              required
              maxLength={100}
              placeholder="Read 10 pages"
            />
          </label>
        )}
        {d.type === "window" && (
          <>
            <label>
              Window date · {zone}
              <input
                name="day"
                type="date"
                required
                min={data.today}
                max={shift(data.today, 372)}
                defaultValue={d.day || data.today}
              />
            </label>
            <label>
              Time window
              <select name="kind">
                <option value="available">Available</option>
                <option value="busy">Busy</option>
              </select>
            </label>
            <div className="pair">
              <label>
                From
                <input type="time" name="start" required defaultValue="09:00" />
              </label>
              <label>
                Until
                <input type="time" name="end" required defaultValue="17:00" />
              </label>
            </div>
          </>
        )}
        {d.type === "delete" &&
          (uncommit ? (
            <p>
              Remove “{d.name}” from today’s commitments? Your task and deadline
              stay. This also removes the linked commitment history and
              predictions.
            </p>
          ) : release ? (
            <p>
              Free the time reserved for “{d.name}”? The task and its
              commitments stay unchanged.
            </p>
          ) : (
            <p>
              Remove “{d.name}” and its linked records? This can’t be undone.
            </p>
          ))}
        {error && <div role="alert">{error}</div>}
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={close}>
            Cancel
          </Button>
          <Button
            variant={d.type === "delete" ? "danger" : "default"}
            disabled={busy}
          >
            {busy
              ? "Saving…"
              : d.type === "delete"
                ? release
                  ? "Release block"
                  : uncommit
                    ? "Remove commitment"
                    : "Delete"
                : task
                  ? "Save changes"
                  : title}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
