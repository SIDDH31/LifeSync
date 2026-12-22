// Optional review of the static export. Start a local static server first.
// Uses the axe-core copy included in this project's pinned ESLint tooling.
const { chromium } = require("@playwright/test");
const paths = [
  "",
  "login/",
  "register/",
  "terms/",
  ...[
    "recommendations",
    "dashboard",
    "onboarding",
    "planner",
    "tasks",
    "habits",
    "goals",
    "focus",
    "wellbeing",
    "settings",
    "analytics",
    "reports",
  ].map((s) => "demo/" + s + "/"),
];
const sizes = [320, 375, 390, 430, 768, 1024, 1280, 1440, 1920, 2560];
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    const p = await browser.newPage({ reducedMotion: "reduce" });
    const errors = [];
    p.on("pageerror", (e) => errors.push(String(e)));
    for (const path of paths) {
      const res = await p.goto("http://127.0.0.1:4378/" + path);
      if (!res.ok()) throw Error(path + res.status());
      await p.locator("h1").first().waitFor();
      if (path.endsWith("analytics/") || path.endsWith("reports/"))
        await p.locator(".trend").waitFor();
      await p.evaluate(() => document.fonts.ready);
      await p.addScriptTag({ path: require.resolve("axe-core/axe.min.js") });
      for (const width of sizes) {
        await p.setViewportSize({ width, height: 900 });
        await p.evaluate(
          () =>
            new Promise((resolve) =>
              requestAnimationFrame(() =>
                requestAnimationFrame(() => resolve()),
              ),
            ),
        );
        const metrics = await p.evaluate(() => [
          document.documentElement.scrollWidth,
          document.querySelectorAll("h1").length,
        ]);
        if (metrics[0] > width || metrics[1] !== 1)
          errors.push([path, width, metrics]);
        if (width === 390 || width === 1440) {
          const theme = width === 390 ? "light" : "dark";
          await p.evaluate(
            (t) => (document.documentElement.dataset.theme = t),
            theme,
          );
          const violations = await p.evaluate(async () =>
            (
              await window.axe.run({
                runOnly: {
                  type: "tag",
                  values: [
                    "wcag2a",
                    "wcag2aa",
                    "wcag21a",
                    "wcag21aa",
                    "wcag22aa",
                  ],
                },
              })
            ).violations.map((v) => [
              v.id,
              v.nodes.length,
              v.nodes[0].target,
              v.nodes[0].failureSummary.slice(0, 160),
            ]),
          );
          if (violations.length) errors.push([path, theme, violations]);
        }
      }
    }
    console.log(
      "Pages",
      paths.length,
      "width checks",
      sizes.length * paths.length,
      "axe scans",
      2 * paths.length,
    );
    console.log(JSON.stringify(errors));
    if (errors.length) process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
