import type {
  Data,
  Goal,
  Daily,
  Habit,
  HabitActivity,
  Profile,
  Preferences,
  Report,
  Task,
  Session,
  WindowSlot,
  Commitment,
  Booking,
} from "./model";
import { recordKey } from "./model";

export type Method = "POST" | "PUT" | "PATCH" | "DELETE";
export type Transport = {
  readonly planRevision?: number;
  read<T>(path: string, optional?: boolean): Promise<T>;
  write<T = unknown>(
    method: Method,
    path: string,
    body?: object,
    parent?: string,
  ): Promise<T>;
};
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code?: string,
  ) {
    super(message);
  }
}

const hints: Record<number, string> = {
  401: "Your session expired. Sign in again.",
  403: "Refresh this page and try again.",
  404: "This item is no longer available.",
  409: "That change conflicts with another record. Refresh and try again.",
  412: "This record changed in another tab. Refresh before editing.",
  422: "Check the values and try again.",
  429: "Too many attempts. Wait a minute before trying again.",
  503: "LifeSync is unavailable. Please try again later.",
};

type BrowserSession = { csrf_token: string; authenticated: boolean };

export function createApi(): Transport & { signedIn(): Promise<boolean> } {
  const tags = new Map<string, string>();
  // Collection responses have no per-record ETags. Compare the displayed
  // item to the individual GET before applying that GET's edit token.
  const displayed = new Map<string, string>();
  let planRevision = 0;
  const retries = new Map<string, string>();
  let session: Promise<BrowserSession> | undefined;
  async function request<T>(path: string, init?: RequestInit): Promise<T> {
    let res: Response;
    try {
      res = await fetch("/api/v1" + path, {
        credentials: "same-origin",
        cache: "no-store",
        signal: AbortSignal.timeout(path === "/coach" ? 95000 : 20000),
        ...init,
      });
    } catch {
      throw Error("Connection interrupted. Check your network and retry.");
    }
    if (!res.ok) {
      // A failed save must keep the displayed version and the original session.
      // Fetching either again on retry could overwrite another tab's edits.
      const info = await res.json().catch(() => null);
      if (!info?.code)
        throw Error(
          "Cannot reach the LifeSync API. Check the connection or explore the demo.",
        );
      throw new ApiError(
        path === "/auth/verify" && res.status === 401
          ? "Invalid or expired code. Try again."
          : path.startsWith("/plans/") &&
              [
                "invalid_plan",
                "invalid_date",
                "invalid_zone",
                "stale",
                "started",
              ].includes(info.code)
            ? info.message
            : hints[res.status] || "Request failed. Try again.",
        res.status,
        info.code,
      );
    }
    const tag = res.headers.get("ETag");
    if (tag) tags.set(path, tag);
    if (res.status === 204) return undefined as T;
    if (!res.headers.get("content-type")?.includes("application/json"))
      throw Error("The LifeSync API isn’t connected here. Try the demo.");
    return res.json();
  }
  function browserSession() {
    session ??= request<BrowserSession>("/auth/csrf").catch((e) => {
      session = undefined;
      throw e;
    });
    return session;
  }
  async function read<T>(path: string, optional = false) {
    try {
      const value = await request<T>(path, {
        headers: { "X-CSRF-Token": (await browserSession()).csrf_token },
      });
      if (Array.isArray(value) && path.includes("?limit=")) {
        const resource = path.split("?")[0];
        if (resource.startsWith("/habit-activity/")) {
          const day = resource.split("/")[2];
          for (const { id, etag } of value as HabitActivity[]) {
            const target = recordKey(id, day);
            if (etag) tags.set(target, etag);
            else tags.delete(target);
          }
          return value;
        }
        for (const item of value) {
          const url = resource + "/" + item.id;
          const snapshot = JSON.stringify(item);
          if (resource !== "/habits" && displayed.get(url) !== snapshot)
            planRevision++;
          displayed.set(url, snapshot);
          tags.delete(url);
        }
      }
      return value;
    } catch (e) {
      if (optional && e instanceof ApiError && e.status === 404) {
        tags.delete(path);
        return null as T;
      }
      throw e;
    }
  }
  async function write<T>(
    method: Method,
    path: string,
    body: object = {},
    parent?: string,
  ) {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      "X-CSRF-Token": (await browserSession()).csrf_token,
    };
    const payload = JSON.stringify(body);
    const signature = method + path + payload;
    if (method === "POST" && path !== "/coach" && !path.startsWith("/auth/")) {
      const key = retries.get(signature) ?? crypto.randomUUID();
      retries.set(signature, key);
      headers["Idempotency-Key"] = key;
    }
    if (method !== "POST" || parent) {
      const target = parent || path;
      if (displayed.has(target)) {
        const actual = await read(target);
        if (JSON.stringify(actual) !== displayed.get(target))
          throw new ApiError(hints[412], 412);
      } else if (
        !tags.has(target) &&
        !target.startsWith("/check-ins/") &&
        !target.includes("/logs/")
      )
        await read(target, true);
      const tag = tags.get(target);
      if (tag) headers["If-Match"] = tag;
      else headers["If-None-Match"] = "*";
    }
    const result = await request<T>(path, {
      method,
      headers,
      body: method === "DELETE" ? undefined : payload,
    });
    retries.delete(signature);
    if (path === "/auth/verify")
      session = Promise.resolve(result as BrowserSession);
    if (parent || method === "DELETE") tags.delete(parent || path);
    return result;
  }
  return {
    read,
    write,
    async signedIn() {
      return (await browserSession()).authenticated;
    },
    get planRevision() {
      return planRevision;
    },
  };
}
export async function all<T extends { id: string }>(
  api: Transport,
  path: string,
) {
  const rows: T[] = [];
  for (;;) {
    const batch = await api.read<T[]>(
      path + "?limit=100" + (rows.length ? "&after=" + rows.at(-1)!.id : ""),
    );
    rows.push(...batch);
    if (batch.length < 100) return rows;
  }
}
export async function loadData(api: Transport): Promise<Data> {
  const me = await api.read<Profile>("/me");
  const [
    prefs,
    goals,
    tasks,
    habits,
    sessions,
    windows,
    commitments,
    dashboard,
    plans,
  ] = await Promise.all([
    api.read<Preferences>("/me/preferences"),
    all<Goal>(api, "/goals"),
    all<Task>(api, "/tasks"),
    all<Habit>(api, "/habits"),
    all<Session>(api, "/sessions"),
    all<WindowSlot>(api, "/windows"),
    all<Commitment>(api, "/commitments"),
    api.read<Report>("/dashboard"),
    all<Booking>(api, "/plans"),
  ]);
  const today = dashboard.through;
  const [check, activity] = await Promise.all([
    api.read<Daily | null>("/check-ins/" + today, true),
    habits.some((h) => !h.archived && h.started <= today)
      ? all<HabitActivity>(api, "/habit-activity/" + today)
      : [],
  ]);
  if (check) Object.assign(dashboard.days[0], check);
  const logs: Data["logs"] = {};
  const streaks: Data["streaks"] = {};
  for (const row of activity) {
    logs[row.id] = row.log;
    streaks[row.id] = row.streak;
  }
  return {
    planRevision: api.planRevision ?? 0,
    me,
    prefs,
    goals: goals.sort((a, b) => b.created_at.localeCompare(a.created_at)),
    tasks: tasks.sort((a, b) => b.created_at.localeCompare(a.created_at)),
    habits,
    sessions: sessions.sort((a, b) => b.started_at.localeCompare(a.started_at)),
    windows,
    plans,
    commitments,
    dashboard,
    today,
    logs,
    streaks,
  };
}
