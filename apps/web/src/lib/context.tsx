"use client";
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import type { Transport } from "./api";
import { errorText, type Data, type Task } from "./model";
import type { Screen } from "./routes";
export type Dialog =
  | { type: "task"; task?: Task }
  | { type: "habit" | "window"; day?: string }
  | { type: "delete"; path: string; name: string };
type Context = {
  api: Transport;
  data: Data;
  demo: boolean;
  busy: boolean;
  screen: Screen;
  href: (p: Screen) => string;
  open: (dialog: Dialog) => void;
  run: (action: () => Promise<unknown>, success?: string) => Promise<boolean>;
  refresh: () => void;
};
export const App = createContext<Context | null>(null);
export function useApp() {
  const ctx = useContext(App);
  if (!ctx) throw Error("Workspace required");
  return ctx;
}

export function Remote<T>({
  path,
  children,
}: {
  path: string;
  children: (response: T) => ReactNode;
}) {
  const { api, data } = useApp();
  const [result, set] = useState<{
    value?: T;
    error?: string;
    key: string;
    source: Data;
  }>();
  const [retry, again] = useState(0);
  useEffect(() => {
    let live = true;
    api.read<T>(path).then(
      (value) => {
        if (live) set({ value, key: path, source: data });
      },
      (e) => {
        if (live) set({ error: errorText(e), key: path, source: data });
      },
    );
    return () => {
      live = false;
    };
  }, [api, path, retry, data]);
  if (!result || result.key !== path || result.source !== data)
    return (
      <span role="status" className="muted">
        Loading…
      </span>
    );
  if (result.error)
    return (
      <span role="alert">
        {result.error}{" "}
        <button className="underline" onClick={() => again(retry + 1)}>
          Retry
        </button>
      </span>
    );
  return children(result.value as T);
}
