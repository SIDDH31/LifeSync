import { ChartNoAxesCombined, Workflow } from "lucide-react";
import { PlanifyMark } from "../brand";
export function Origin({
  kind,
  children,
}: {
  kind: "ai" | "ml" | "rule";
  children?: React.ReactNode;
}) {
  return (
    <span className="origin" data-origin={kind}>
      {kind === "ai" ? (
        <PlanifyMark />
      ) : kind === "ml" ? (
        <ChartNoAxesCombined />
      ) : (
        <Workflow />
      )}
      {children ??
        { ai: "AI suggestion", ml: "ML estimate", rule: "Rule-based" }[kind]}
    </span>
  );
}
