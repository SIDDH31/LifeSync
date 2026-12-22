"use client";
import Link from "next/link";
import { Moon, Sun } from "lucide-react";
import { Button } from "./ui/button";

export function Brand() {
  return (
    <Link href="/" className="brand" aria-label="LifeSync home">
      <span aria-hidden="true" />
      <svg viewBox="0 0 105 44" aria-hidden="true" className="wordmark">
        <text y="33" fill="currentColor">
          LifeSync
        </text>
        <path d="M56 37h20" stroke="currentColor" strokeWidth="1.2" />
      </svg>
    </Link>
  );
}

export function PlanifyMark({ thinking = false }: { thinking?: boolean }) {
  return (
    <svg
      className="planify-mark"
      data-thinking={thinking}
      viewBox="0 0 48 48"
      fill="none"
      aria-hidden="true"
    >
      <rect x="1" y="1" width="46" height="46" rx="14" fill="currentColor" />
      <path
        d="M12 15h24M12 24h16M12 33h8"
        stroke="var(--accent-ink)"
        strokeWidth="3.5"
        strokeLinecap="round"
      />
      <circle cx="33" cy="33" r="3.5" fill="var(--accent-ink)" />
    </svg>
  );
}
export function setTheme(mode: "light" | "dark" | "system") {
  document.documentElement.dataset.theme =
    mode === "system"
      ? matchMedia("(prefers-color-scheme: dark)").matches
        ? "dark"
        : "light"
      : mode;
  try {
    if (mode === "system") localStorage.removeItem("appearance");
    else localStorage.setItem("appearance", mode);
  } catch {}
}
export function Theme() {
  return (
    <Button
      variant="ghost"
      size="icon"
      aria-label="Toggle light and dark mode"
      onClick={() =>
        setTheme(
          document.documentElement.dataset.theme === "dark" ? "light" : "dark",
        )
      }
    >
      <Sun className="sun" />
      <Moon className="moon" />
    </Button>
  );
}
