// The temporary Caddy CA is verified separately by the Python HTTPS client.
const { chromium } = require(require.resolve("playwright", { paths: ["./apps/web"] }));
(async () => {
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || "chrome" });
  try {
    const page = await browser.newPage({ ignoreHTTPSErrors: true });
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.on("console", msg => {
      if (/Content Security Policy|Content-Security-Policy/i.test(msg.text())) errors.push(msg.text());
    });
    await page.goto("https://localhost:" + Number(process.argv[2]) + "/demo/dashboard/");
    await page.getByRole("heading", { name: "Daily habits" }).waitFor();
    for (const name of ["Daily planner", "Analytics"]) {
      await page.getByRole("navigation", {name: "Workspace"}).getByRole("link", {name}).click();
      await page.getByRole("heading", {level: 1, name}).waitFor();
    }
    if (errors.length) throw Error(errors.join("\n"));
    console.log("Browser hydration and navigation passed under the release policy.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
