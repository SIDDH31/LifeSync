// Hash the inline bootstrap scripts of the exact static export in this image.
import { createHash } from "node:crypto";
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
const hashes = new Set();
for (const file of readdirSync("out", { recursive: true })) {
  if (!file.endsWith(".html")) continue;
  const html = readFileSync("out/" + file, "utf8");
  for (const [, source] of html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)) {
    if (source) hashes.add("'sha256-" + createHash("sha256").update(source).digest("base64") + "'");
  }
}
if (!hashes.size) throw Error("No exported bootstrap scripts found");
const config = readFileSync("Caddyfile", "utf8");
writeFileSync("Caddyfile", config.replace("SCRIPT_HASHES", [...hashes].join(" ")));
