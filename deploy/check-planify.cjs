// Read-only local delivery probe. Run from the root after python local.py start.
const assert = require("node:assert/strict");
const { chromium } = require(
  require.resolve("playwright", { paths: ["./apps/web"] }),
);
const origin = "https://localhost:8443";

async function probe(browser, width) {
  const context = await browser.newContext({
    viewport: { width, height: 900 },
    serviceWorkers: "block",
  });
  try {
    const blocked = [];
    await context.route("**/*", (route) => {
      const url = new URL(route.request().url());
      if (
        url.origin !== origin ||
        url.pathname.startsWith("/api/") ||
        /\.(gguf|onnx|safetensors|bin)$/i.test(url.pathname)
      ) {
        blocked.push(url.origin === origin ? url.pathname : "external request");
        return route.abort();
      }
      return route.continue();
    });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.goto(origin + "/demo/recommendations/");
    const input = page.getByLabel("Message Planify");
    await input.waitFor();
    await page.evaluate(() => document.fonts.ready);
    await page.waitForLoadState("networkidle");
    const sample = await page.evaluate(async () => {
      const entries = ["navigation", "resource"]
        .flatMap((type) => performance.getEntriesByType(type))
        .filter((entry) => entry.name.startsWith(location.origin + "/"));
      const bytes = (key) =>
        entries.reduce((total, entry) => total + entry[key], 0);
      let readiness = "absent";
      if (globalThis.LanguageModel?.availability) {
        try {
          readiness = await globalThis.LanguageModel.availability();
        } catch {
          readiness = "probe failed";
        }
      }
      return {
        entries: entries.length,
        encodedBodyBytes: bytes("encodedBodySize"),
        decodedBodyBytes: bytes("decodedBodySize"),
        readiness,
      };
    });
    assert(sample.encodedBodyBytes > 0);
    // Only the already loaded demo is offline. Never create a language session.
    await page.evaluate(() => Object.defineProperty(window, "LanguageModel", { value: undefined }));
    await context.setOffline(true);
    await input.fill("Study algebra in five days, 30 minutes daily");
    await input.press("Enter");
    await page.getByText("Demo · Rules only", { exact: true }).waitFor();
    await page.getByText("Review and edit tasks").click();
    await page.getByLabel("Step 1", { exact: true }).waitFor();
    assert.deepEqual(blocked, []);
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ width, ...sample, offlineDraftReview: true }));
  } finally {
    await context.close();
  }
}

(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    console.log("Chrome", browser.version());
    for (const width of [390, 1440]) await probe(browser, width);
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
