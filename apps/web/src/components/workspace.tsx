"use client";
import Link from "next/link";
import { accountPath } from "@/lib/account";
import { usePathname, useRouter } from "next/navigation";
import {
  useState,
  useEffect,
  useLayoutEffect,
  useRef,
  useCallback,
} from "react";
import {
  LayoutDashboard,
  Target,
  CalendarDays,
  CircleCheckBig,
  Repeat2,
  Timer,
  Moon,
  ChartNoAxesCombined,
  Search,
  Settings2,
  NotebookText,
  Menu,
  Plus,
  X,
  RefreshCw,
  LogOut,
  Sun,
  PanelLeft,
} from "lucide-react";
import { App, type Dialog } from "@/lib/context";
import { type Screen, screens } from "@/lib/routes";
import { createApi, loadData, ApiError, type Transport } from "@/lib/api";
import { errorText, pretty, active, isoDay, type Data } from "@/lib/model";
import { Button } from "./ui/button";
import { Brand, Theme, PlanifyMark } from "./brand";
import { Editor } from "./editor";
import { PlanningNotice } from "./terms";
import { Modal } from "./ui/dialog";

const icons = {
  recommendations: PlanifyMark,
  dashboard: LayoutDashboard,
  planner: CalendarDays,
  tasks: CircleCheckBig,
  goals: Target,
  habits: Repeat2,
  focus: Timer,
  wellbeing: Moon,
  analytics: ChartNoAxesCombined,
  reports: NotebookText,
  settings: Settings2,
};

const shortcuts: Partial<Record<string, Screen>> = {
  p: "recommendations",
  t: "dashboard",
  l: "planner",
  a: "tasks",
  g: "goals",
  h: "habits",
  f: "focus",
  c: "wellbeing",
  i: "analytics",
  r: "reports",
  s: "settings",
};
const mobileRoutes = [
  "recommendations",
  "dashboard",
  "planner",
  "tasks",
] as const;
const shortName: Partial<Record<Screen, string>> = {
  dashboard: "Today",
  planner: "Planner",
  wellbeing: "Check-in",
  focus: "Focus",
  settings: "Settings",
  reports: "Reports",
};

function workspaceError(error: unknown) {
  return error instanceof ApiError && error.status === 401
    ? (401 as const)
    : errorText(error);
}

export function Workspace({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const [first, second] = path.split("/").filter(Boolean);
  const demo = first === "demo";
  const screen = demo
    ? !second || second === "today"
      ? "dashboard"
      : second
    : first;
  return (
    <Provider key={String(demo)} demo={demo} screen={screen as Screen}>
      {children}
    </Provider>
  );
}
function Provider({
  demo,
  screen,
  children,
}: {
  demo: boolean;
  screen: Screen;
  children: React.ReactNode;
}) {
  const router = useRouter();
  const [current, set] = useState<{ data: Data; api: Transport }>();
  const [failure, fail] = useState<string | 401>("");
  const [busy, wait] = useState(false);
  const [error, warn] = useState("");
  const [notice, tell] = useState("");
  const [dialog, show] = useState<Dialog>();
  const [menu, toggle] = useState(false);
  const [compact, collapse] = useState(false);
  const [palette, command] = useState(false);
  const [query, search] = useState("");
  const generation = useRef(0);
  const href = (p: Screen) => (demo ? "/demo/" : "/") + p + "/";
  const refresh = useCallback(async (api: Transport) => {
    const id = ++generation.current;
    try {
      const data = await loadData(api);
      if (generation.current === id) {
        set({ data, api });
        fail("");
      }
    } catch (e) {
      if (generation.current === id) fail(workspaceError(e));
    }
  }, []);
  useEffect(() => {
    let live = true;
    async function start() {
      const api = demo
        ? (await import("@/lib/demo")).createDemo()
        : createApi();
      if (live) await refresh(api);
    }
    start().catch((e) => fail(workspaceError(e)));
    return () => {
      live = false;
    };
  }, [demo, refresh]);
  useEffect(() => {
    if (notice) {
      const timer = setTimeout(() => tell(""), 5000);
      return () => clearTimeout(timer);
    }
  }, [notice]);
  useEffect(() => {
    if (!menu) return;
    const desktop = window.matchMedia("(min-width: 768px)");
    const dismiss = () => {
      if (desktop.matches) toggle(false);
    };
    desktop.addEventListener("change", dismiss);
    dismiss();
    return () => desktop.removeEventListener("change", dismiss);
  }, [menu]);
  const running = current?.data.sessions.find(active);
  useEffect(() => {
    if (!current || busy || dialog) return;
    const update = () => void refresh(current.api);
    const onVisibility = () => {
      if (document.visibilityState === "visible") update();
    };
    document.addEventListener("visibilitychange", onVisibility);
    const checkDay = setInterval(() => {
      if (!demo && isoDay(current.data.prefs.zone) !== current.data.today)
        update();
    }, 60000);
    const timer = running
      ? setTimeout(
          update,
          Math.max(1000, Date.parse(running.cutoff_at) - Date.now() + 300),
        )
      : undefined;
    return () => {
      document.removeEventListener("visibilitychange", onVisibility);
      clearTimeout(timer);
      clearInterval(checkDay);
    };
  }, [busy, current, dialog, refresh, running, demo]);
  // Bind shortcuts before the first visible frame of the new screen.
  useLayoutEffect(() => {
    if (!current || dialog || failure || menu || palette || busy) return;
    let prefix = 0;
    function key(e: KeyboardEvent) {
      if (
        e.defaultPrevented ||
        e.isComposing ||
        document.querySelector('[role="dialog"]')
      )
        return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        search("");
        command(true);
        return;
      }
      if (
        e.ctrlKey ||
        e.altKey ||
        e.metaKey ||
        e.repeat ||
        (e.target instanceof Element &&
          e.target.closest("input,textarea,select,[contenteditable=true]"))
      )
        return;
      const dest = shortcuts[e.key];
      if (prefix > Date.now() && dest) {
        prefix = 0;
        router.push((demo ? "/demo/" : "/") + dest + "/");
        return;
      }
      prefix = e.key === "g" ? Date.now() + 1100 : 0;
      if (e.key === "n" && screen === "tasks") {
        e.preventDefault();
        document.getElementById("quick-task")?.focus();
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [demo, busy, screen, dialog, current, failure, menu, palette, router]);
  if (failure)
    return (
      <main className="center-page">
        <div className="stack sheet">
          <Brand />
          {failure === 401 ? (
            <>
              <h1>Sign in to access your workspace</h1>
              <Button asChild>
                <Link href={accountPath("/login/")}>Log in</Link>
              </Button>
            </>
          ) : (
            <>
              <p role="alert">{failure}</p>
              <Button onClick={() => location.reload()}>Retry</Button>
              <Link href={accountPath("/login/")}>Log in</Link>
            </>
          )}
          <Link href="/demo/recommendations/">Explore sample data</Link>
        </div>
      </main>
    );
  if (!current)
    return (
      <main className="center-page">
        <div role="status" className="stack skeleton">
          <Brand />
          Loading your workspace…
        </div>
      </main>
    );
  const { api, data } = current;
  async function run(action: () => Promise<unknown>, success = "") {
    if (busy) return false;
    wait(true);
    warn("");
    tell("");
    try {
      await action();
      show(undefined);
      tell(success);
      await refresh(api);
      return true;
    } catch (e) {
      if (e instanceof ApiError && [401, 403].includes(e.status))
        fail(workspaceError(e));
      else warn(errorText(e));
      return false;
    } finally {
      wait(false);
    }
  }
  const open = (d: Dialog) => {
    warn("");
    show(d);
  };
  const close = () => {
    if (!busy) {
      warn("");
      show(undefined);
    }
  };
  const name = data.me.display_name || "My account";
  const hour = Number(
    new Date().toLocaleTimeString("en-GB", {
      hour: "2-digit",
      hourCycle: "h23",
      timeZone: data.prefs.zone,
    }),
  );
  const nav = (
    <>
      <div className="row">
        <Brand />
        <Button
          size="icon"
          variant="ghost"
          aria-label="Collapse sidebar"
          onClick={() => collapse(true)}
          className="collapse-btn"
        >
          <PanelLeft />
        </Button>
      </div>
      <button
        className="find-command"
        onClick={() => {
          toggle(false);
          search("");
          command(true);
        }}
        title="Search pages or add a task"
        aria-keyshortcuts="Control+k Meta+k"
      >
        <Search />
        <span>Search</span>
        <kbd aria-hidden="true">Ctrl K</kbd>
      </button>
      <nav aria-label="Workspace">
        {Object.entries(icons).map(([key, Icon]) => {
          const k = key as Screen;
          return (
            <Link
              key={k}
              title={screens[k]}
              aria-label={
                k === "dashboard"
                  ? "Today · Dashboard"
                  : k === "wellbeing"
                    ? "Check-in · Sleep & energy"
                    : screens[k]
              }
              href={href(k)}
              onClick={() => toggle(false)}
              aria-current={screen === k ? "page" : undefined}
            >
              <Icon />
              <span>{shortName[k] ?? screens[k]}</span>
              {k === "focus" && running && <span className="dot" />}
            </Link>
          );
        })}
      </nav>
      <div className="identity">
        <Link href={href("settings")} onClick={() => toggle(false)}>
          <b>{name.charAt(0).toUpperCase()}</b>
          <span>{name}</span>
        </Link>
        <Button
          size="icon"
          variant="ghost"
          aria-label={demo ? "Exit demo" : "Sign out"}
          onClick={async () => {
            if (demo) {
              router.push("/");
              return;
            }
            try {
              await api.write("POST", "/auth/logout");
              location.replace("/");
            } catch (e) {
              toggle(false);
              if (e instanceof ApiError && [401, 403].includes(e.status))
                fail(workspaceError(e));
              else warn(errorText(e));
            }
          }}
        >
          <LogOut />
        </Button>
      </div>
    </>
  );
  return (
    <App.Provider
      value={{
        demo,
        api,
        data,
        busy,
        screen,
        href,
        open,
        run,
        refresh: () => refresh(api),
      }}
    >
      <div className={"workspace " + (compact ? "compact" : "")}>
        <a className="skip" href="#content">
          Skip to content
        </a>
        <aside className="rail">{nav}</aside>
        <nav className="mobile-tabs" aria-label="Quick navigation">
          {mobileRoutes.map((k) => {
            const Icon = icons[k];
            return (
              <Link
                key={k}
                href={href(k)}
                aria-current={screen === k ? "page" : undefined}
              >
                <Icon />
                {shortName[k] ?? screens[k]}
              </Link>
            );
          })}
          <button aria-label="More · Open menu" onClick={() => toggle(true)}>
            <Menu />
            More
          </button>
        </nav>
        {palette && (
          <Modal title="Quick actions" close={() => command(false)}>
            <div className="command">
              <input
                aria-label="Search pages"
                placeholder="Find a page or action"
                value={query}
                onChange={(e) => search(e.target.value)}
              />
              <button
                onClick={() => {
                  command(false);
                  open({ type: "task" });
                }}
              >
                <Plus />
                Add task
              </button>
              {Object.entries(icons).map(([key, Icon]) => {
                const k = key as Screen;
                if (
                  !(screens[k] + " " + (shortName[k] ?? ""))
                    .toLowerCase()
                    .includes(query.trim().toLowerCase())
                )
                  return null;
                return (
                  <Link key={key} href={href(k)} onClick={() => command(false)}>
                    <Icon />
                    {shortName[k] ?? screens[k]}
                    <kbd>
                      G{" "}
                      {Object.keys(shortcuts)
                        .find((x) => shortcuts[x] === key)
                        ?.toUpperCase()}
                    </kbd>
                  </Link>
                );
              })}
            </div>
          </Modal>
        )}
        {menu && (
          <Modal title="Menu" close={() => toggle(false)}>
            <div className="drawer">{nav}</div>
          </Modal>
        )}
        <main id="content" data-screen={screen}>
          <div className="toolbar row">
            <div className="flex items-center gap-2">
              <span className="mobile-name">
                <Brand />
              </span>
              {compact && (
                <Button
                  size="icon"
                  variant="ghost"
                  aria-label="Show sidebar"
                  className="collapse-btn"
                  onClick={() => collapse(false)}
                >
                  <PanelLeft />
                </Button>
              )}
              {demo ? (
                <Link className="demo-label" href="/">
                  <span>Demo · Sample data</span>
                  <small>Resets on refresh</small>
                </Link>
              ) : (
                <span className="muted">{data.prefs.zone}</span>
              )}
            </div>
            <div className="flex items-center gap-1">
              {running && (
                <Link href={href("focus")} className="chip">
                  <Timer />{" "}
                  {running.state === "running" ? "Focusing" : "Paused"}
                </Link>
              )}
              <Button
                size="icon"
                variant="ghost"
                aria-label="Refresh workspace"
                disabled={busy}
                onClick={() => refresh(api)}
              >
                <RefreshCw />
              </Button>
              <Theme />
            </div>
          </div>
          <div className="content">
            {screen !== "recommendations" && screen !== "onboarding" && (
              <div className="row heading">
                <div>
                  <h1>
                    {screen === "dashboard" ? (
                      <>
                        Good{" "}
                        {hour < 12
                          ? "morning"
                          : hour < 18
                            ? "afternoon"
                            : "evening"}
                        {data.me.display_name ? ", " + name.split(" ")[0] : ""}{" "}
                        <Sun />
                      </>
                    ) : (
                      screens[screen]
                    )}
                  </h1>
                  <p>{pretty(data.today)}</p>
                </div>
                {["tasks", "planner", "dashboard"].includes(screen) && (
                  <Button
                    className={screen === "planner" ? "" : "quick-create"}
                    aria-label="Add task"
                    onClick={() => open({ type: "task" })}
                  >
                    <Plus />
                    Add task
                  </Button>
                )}
                {screen === "habits" && (
                  <Button onClick={() => open({ type: "habit" })}>
                    <Plus />
                    Add habit
                  </Button>
                )}
              </div>
            )}
            {error && !dialog && (
              <div role="alert" className="row">
                {error}
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label="Dismiss"
                  onClick={() => warn("")}
                >
                  <X />
                </Button>
              </div>
            )}
            {notice && (
              <div role="status" className="notice">
                {notice}
              </div>
            )}
            <div className="route-body" key={screen} aria-busy={busy}>
              {children}
            </div>
            {screen !== "recommendations" && (
              <footer className="mt-8">
                <PlanningNotice />
              </footer>
            )}
          </div>
        </main>
        {dialog && <Editor dialog={dialog} close={close} error={error} />}
      </div>
    </App.Provider>
  );
}
