// On Windows the static exporter can emit nested prefetch files while the
// browser requests their dot-separated names. Keep both layouts available.
import { copyFileSync, existsSync, readdirSync } from "node:fs";
import { join, sep } from "node:path";

for (const file of readdirSync("out", { recursive: true })) {
  const parts = file.split(sep);
  const first = parts.findIndex((part) => part.startsWith("__next."));
  if (first < 0 || first === parts.length - 1 || !file.endsWith(".txt"))
    continue;
  const alias = join(
    "out",
    ...parts.slice(0, first),
    parts.slice(first).join("."),
  );
  if (!existsSync(alias)) copyFileSync(join("out", file), alias);
}
