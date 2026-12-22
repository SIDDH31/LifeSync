// Publish only public routes from a fresh Next export. No session API or secrets.
import { cpSync, mkdirSync, readdirSync, readFileSync } from "node:fs";

const origin = process.env.NEXT_PUBLIC_LIFESYNC_APP_ORIGIN;
if (
  !origin ||
  new URL(origin).origin !== origin ||
  !origin.startsWith("https://")
)
  throw Error("Expected the HTTPS account origin without a path");
const html = readFileSync("out/index.html", "utf8");
for (const route of ["login", "register"]) {
  if (!html.includes('href="' + origin + "/" + route + '/"'))
    throw Error("Build the public frontend with the account origin set");
}

const files = [
  "_next",
  "demo",
  "terms",
  "privacy",
  "404",
  "_not-found",
  "404.html",
  "index.html",
  "index.txt",
  "mark.svg",
  "dawn.webp",
  "dusk.webp",
  "evening.webp",
  "first-light.webp",
  ...readdirSync("out").filter((name) => name.startsWith("__next.")),
];
mkdirSync("out/public-site");
for (const file of files)
  cpSync("out/" + file, "out/public-site/" + file, { recursive: true });
