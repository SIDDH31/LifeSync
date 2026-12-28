import { test, expect, type Page } from "@playwright/test";

async function addTask(page: Page, title: string) {
  await page
    .getByRole("button", { name: "Add task", exact: true })
    .first()
    .click();
  const modal = page.getByRole("dialog");
  await modal.getByLabel("Task title").fill(title);
  await modal
    .getByRole("button", { name: "Add task", exact: true })
    .first()
    .click();
  await expect(modal).toBeHidden();
  await expect(page.getByText(title, { exact: true })).toBeVisible();
}
async function navigate(page: Page, name: string) {
  await page
    .getByRole("navigation", { name: "Workspace" })
    .getByRole("link", {
      name: name === "Sleep & energy" ? "Check-in · Sleep & energy" : name,
      exact: true,
    })
    .click();
  await expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
}

async function studyDraft(page: Page) {
  await page
    .getByLabel("Goal", { exact: true })
    .fill("Prepare for a calculus exam");
  await page.getByLabel(/Where are you now/).fill("Reviewed the first chapter");
  await page.getByRole("button", { name: "Preview plan" }).click();
  await expect(page.getByLabel("Step 1", { exact: true })).toHaveValue(
    "Test your starting point",
  );
  await expect(page.getByLabel("Step 4", { exact: true })).toHaveValue(
    /Check progress under time pressure/,
  );
}
test("terms are public and reading them preserves a Planify draft", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const link = page.getByRole("link", { name: /Terms and Conditions/ });
  for (const path of [
    "/",
    "/login/",
    "/register/",
    "/demo/dashboard/",
    "/demo/recommendations/",
  ]) {
    await page.goto(path);
    await expect(link).toHaveAttribute("href", "/terms/");
    await expect(link).toBeVisible();
    if (path === "/register/") {
      await expect(page.getByText(/By selecting Send code/)).toBeVisible();
    }
  }
  const chat = page.getByLabel("Message Planify");
  await chat.fill("Plan my reading week");
  await expect(page.getByText(/AI can make mistakes/)).toBeInViewport();
  const opened = page.waitForEvent("popup");
  await link.click();
  const terms = await opened;
  await expect(terms).toHaveURL(/\/terms\/$/);
  await expect(
    terms.getByRole("heading", { name: "AI disclaimer" }),
  ).toBeVisible();
  await expect(
    terms.getByRole("heading", { name: "Liability and your rights" }),
  ).toBeVisible();
  await terms.close();
  await expect(chat).toHaveValue("Plan my reading week");
});

test("Ask explains deadlines and breaks without posting a chat", async ({
  page,
}) => {
  const posts: string[] = [];
  page.on("request", (request) => {
    if (request.method() === "POST") posts.push(request.url());
  });
  await page.goto("/demo/recommendations/");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  const chat = page.getByLabel("Message Planify");
  await chat.fill("Which deadline comes first?");
  await chat.press("Enter");
  await expect(
    page.getByText(/earliest deadline among open tasks/),
  ).toContainText("Prepare design presentation");
  await chat.fill("How can I protect my breaks?");
  await chat.press("Enter");
  await expect(page.getByText(/your 5-minute break/)).toBeVisible();
  await expect(
    page.getByText("Rule-based answer", { exact: true }),
  ).toHaveCount(2);
  expect(posts).toEqual([]);
});

test("an available browser model receives the full goal and supports Ask", async ({
  page,
}) => {
  await page.addInitScript(() =>
    Object.defineProperty(window, "LanguageModel", {
      value: {
        availability: async () => "available",
        create: async () => ({
          prompt: async (
            text: string,
            options: { responseConstraint?: object },
          ) =>
            options.responseConstraint
              ? JSON.stringify({
                  steps: [
                    {
                      title: text.includes("kiln")
                        ? "Check kiln capacity"
                        : "Unrelated",
                      criterion: "Count pottery pieces per shelf.",
                      minutes: 15,
                    },
                  ],
                })
              : "Compare the kiln shelf width with the widest piece.",
          destroy() {},
        }),
      },
    }),
  );
  await page.goto("/demo/recommendations/");
  const chat = page.getByLabel("Message Planify");
  await chat.fill(
    "Organize a pottery fair by Friday\nCheck kiln space before firing",
  );
  await chat.press("Enter");
  await expect(page.getByLabel("Draft title 1", { exact: true })).toHaveValue(
    "Check kiln capacity",
  );
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await chat.fill("Which measurements matter?");
  await chat.press("Enter");
  await expect(page.locator(".planify-answer")).toContainText("kiln shelf");
  await expect(page.getByText("Local AI", { exact: true })).toHaveCount(2);
});

test("private chat revises a plan before review without prefilled goals", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript(() =>
    Object.defineProperty(window, "LanguageModel", { value: undefined }),
  );
  await page.goto("/demo/recommendations/");
  const chat = page.getByLabel("Message Planify");
  await expect(page.locator("h1")).toHaveText("Planify");
  await expect(
    page.getByText(
      /Suggested blocks|Personal forecasts|Daily habit|Goal planner/,
    ),
  ).toHaveCount(0);
  await expect(chat).toHaveValue("");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await chat.fill("How can I start?");
  await chat.press("Enter");
  await expect(
    page.getByText(/Start with “Prepare design presentation”/),
  ).toBeVisible();
  await page.getByRole("button", { name: "New chat" }).click();
  await expect(page.getByRole("log")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Ask", exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "Plan", exact: true }).click();
  await chat.fill("Study for my maths exam in 4 days, 1 hour per day");
  await chat.press("Enter");
  await page.getByText(/Adjust deadline and hours/).click();
  await expect(page.getByLabel("Weekly budget (min)")).toHaveValue("240");
  await chat.fill("Make it 2 hours total");
  await chat.press("Enter");
  await page.getByText(/Adjust deadline and hours/).click();
  await expect(page.getByLabel("Weekly budget (min)")).toHaveValue("120");
  await expect(page.locator("body")).toHaveJSProperty("scrollWidth", 390);
  await expect(page.getByText(/Earlier draft/)).toBeVisible();
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await chat.fill("How should I practice?");
  await chat.press("Enter");
  await expect(page.getByText(/Try active recall/)).toBeVisible();
  const first = page.getByLabel("Draft title 1", { exact: true });
  await expect(first).toHaveValue("Test your starting point");
  await page.getByLabel("Move step 1 down").click();
  await expect(page.getByLabel("Draft title 2", { exact: true })).toHaveValue(
    "Test your starting point",
  );
  await page.getByLabel("Move step 2 up").click();
  await page.getByText("Review and edit tasks").click();
  await expect(page.getByLabel("Step 1", { exact: true })).toHaveValue(
    "Test your starting point",
  );
});
test("a narrow goal review with limited hours creates editable tasks and starts a small focus block", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/demo/goals/");
  await page.getByLabel("Hours per week").fill("0.25");
  await studyDraft(page);
  await expect(page.getByText(/2h over/)).toBeVisible();
  await page.getByLabel("Step 1", { exact: true }).fill("Review derivatives");
  await expect(page.locator("body")).toHaveJSProperty("scrollWidth", 390);
  await page.getByRole("button", { name: "Save goal and tasks" }).click();
  await expect(page.getByText("0 of 4 complete")).toBeVisible();
  await expect(page.getByText("0 of 4 complete")).toBeInViewport();
  await expect(page.locator("body")).toHaveJSProperty("scrollWidth", 390);
  await page.getByRole("button", { name: "Start with 15m" }).click();
  await expect(page.getByRole("timer")).toBeVisible();
  await expect(page.getByText("Review derivatives").first()).toBeVisible();
});

test("invalid on-device suggestions fall back to a labeled, unsaved rule draft", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "LanguageModel", {
      configurable: true,
      value: {
        availability: async () => "available",
        create: async () => ({
          prompt: async () => '{"steps":[]}',
          destroy() {},
        }),
      },
    });
  });
  await page.goto("/demo/goals/");
  await page
    .getByLabel("Goal", { exact: true })
    .fill("Prepare for a statistics exam");
  await page.getByRole("button", { name: "Draft with on-device AI" }).click();
  await expect(page.getByText(/couldn’t make a usable plan/)).toBeVisible();
  await expect(page.getByText("Rule-based plan · Review")).toBeVisible();
  await expect(page.getByLabel("Step 1", { exact: true })).toHaveValue(
    "Test your starting point",
  );
  await page.getByRole("button", { name: "Back", exact: true }).click();
  await expect(page.getByLabel("Goal", { exact: true })).toHaveValue(
    "Prepare for a statistics exam",
  );
});

test("story pins, changes chapter on scroll and replays across screen sizes", async ({
  page,
}) => {
  test.setTimeout(120000);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");
  const stage = page.locator("#how");
  const current = page.locator(".steps [aria-current=step]");
  await expect(stage).toHaveAttribute("data-pin", "true");
  for (const [width, height] of [
    [390, 844],
    [768, 900],
    [1024, 768],
    [1440, 900],
  ]) {
    await page.setViewportSize({ width, height });
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
    await expect(page.locator(".landing header")).toHaveAttribute(
      "data-scrolled",
      "false",
    );
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
    for (const [i, title] of ["Sort", "Planify", "Schedule"].entries()) {
      await stage.evaluate((el, index) => {
        const { top, height } = el.getBoundingClientRect();
        window.scrollTo({
          top: top + scrollY + ((height - innerHeight) * (index + 0.5)) / 3,
          behavior: "instant",
        });
      }, i);
      await expect(current).toContainText(title);
      await expect(page.locator(".landing header")).toHaveAttribute(
        "data-scrolled",
        "true",
      );
      const active = stage.locator(".beat:not([inert])");
      await expect(active).toHaveCount(1);
      const bounds = await active.boundingBox();
      expect(bounds!.y).toBeGreaterThan(64);
      expect(bounds!.y + bounds!.height).toBeLessThanOrEqual(height + 1);
      expect(bounds!.x + bounds!.width).toBeLessThanOrEqual(width);
    }
  }
  await page.getByRole("button", { name: /01 Sort/ }).press("Enter");
  await expect(current).toContainText("Sort");
  await page.getByRole("button", { name: /03 Schedule/ }).press("Enter");
  await expect(current).toContainText("Schedule");
  await page.getByText("Add a 14:00 meeting").click();
  await expect(page.getByText("Reschedule reading")).toBeVisible();
  await page.getByText("How ML works").click();
  await page.getByText("Replay story").click();
  await expect(page.locator("h1")).toBeInViewport();
  await expect(page.getByText("Add a 14:00 meeting")).toHaveAttribute(
    "aria-pressed",
    "false",
  );
  await expect(page.getByText("How ML works")).toHaveCount(1);
});

test("reduced motion leaves all three chapters readable without pinning", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.locator(".beat:not([inert])")).toHaveCount(3);
  await expect(page.locator(".stage")).toHaveCSS("position", "static");
  const lines = page.locator(".hero h1 b");
  await expect(lines).toHaveCount(2);
  for (const line of await lines.all())
    await expect(line).toHaveCSS("animation-name", "none");
  await expect(page.locator(".sample-reply").first()).toHaveCSS("opacity", "1");
  await page.getByText("Add a 14:00 meeting").click();
  await expect(page.getByText("Team meeting")).toBeVisible();
});

test("paused focus excludes idle time on repeated resume", async ({ page }) => {
  await page.clock.install();
  await page.goto("/demo/focus/");
  const timer = page.getByRole("timer");
  await page.getByRole("button", { name: "Start focus", exact: true }).click();
  await expect(timer).toBeVisible();
  await page.clock.fastForward(4500);
  for (let i = 0; i < 2; i++) {
    await page.getByRole("button", { name: "Pause", exact: true }).click();
    await expect(
      page.getByRole("button", { name: "Resume", exact: true }),
    ).toBeVisible();
    const frozen = await timer.innerText();
    await page.clock.fastForward(60000);
    await expect(timer).toHaveText(frozen);
    await page.getByRole("button", { name: "Resume", exact: true }).click();
    await expect(
      page.getByRole("button", { name: "Pause", exact: true }),
    ).toBeVisible();
    await page.clock.fastForward(2500);
    await expect(timer).not.toHaveText(frozen);
    await expect(timer).toHaveText(/^24:/);
  }
});

test("landing, theme preference and demo separation", async ({ page }) => {
  const calls: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/v1")) calls.push(request.url());
  });
  page.on("response", (response) => {
    if (response.url().includes("__next.") && response.status() === 404)
      calls.push(response.url());
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "A calmer way to run your day.",
  );
  await page.getByLabel("Toggle light and dark mode").click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("link", { name: "Explore demo", exact: true }).click();
  await expect(page.getByText("Demo · Sample data")).toBeVisible();
  await navigate(page, "Tasks");
  await addTask(page, "Study databases");
  await page.getByLabel("Commit to today · Study databases").click();
  await expect(
    page.getByText("Forecasts unavailable in demo").first(),
  ).toBeVisible();
  await page.getByLabel("Complete Study databases").click();
  await page.getByLabel("Task filter").selectOption("Completed");
  await expect(
    page.getByText("Study databases", { exact: true }),
  ).toBeVisible();
  await navigate(page, "Habits");
  await page.getByLabel("Mark Read 10 pages done").click();
  await expect(page.getByLabel("Read 10 pages status")).toHaveValue("done");
  await navigate(page, "Tasks");
  await page.getByLabel("Task filter").selectOption("Completed");
  await expect(
    page.getByText("Study databases", { exact: true }),
  ).toBeVisible();
  expect(calls).toEqual([]);
});
test("keyboard dialog dismissal and planner constraints", async ({ page }) => {
  await page.goto("/demo/planner/");
  await page.getByRole("button", { name: "Add window" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
  await page.getByRole("checkbox").first().uncheck();
  await expect(page.getByRole("checkbox").first()).not.toBeChecked();
  await expect(page.getByText(/Rule-based preview/)).toBeVisible();
});
test("analytics interactive chart, table and previous report", async ({
  page,
}) => {
  await page.goto("/demo/analytics/");
  await page.getByLabel("Chart metric").selectOption("energy");
  await page.getByText("View daily values").click();
  await expect(
    page.getByRole("columnheader", { name: /Energy/ }),
  ).toBeVisible();
  await expect(page.locator(".recharts-surface").first()).toBeVisible();
  await navigate(page, "Weekly reports");
  await page.getByLabel("Previous period").click();
  await expect(page.getByLabel("Next period")).toBeEnabled();
});
test("verification failures are actionable and private screens never substitute samples", async ({
  page,
}) => {
  await page.route("**/api/v1/**", (r) =>
    r.fulfill({ status: 503, json: { code: "offline" } }),
  );
  await page.goto("/login/");
  await page.getByLabel("Email address").fill("demo@example.com");
  await page.getByRole("button", { name: "Send code" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText(
    "unavailable",
  );
  await page.goto("/dashboard/");
  await expect(page.getByRole("main").getByRole("alert")).toBeVisible();
  await expect(page.getByText("Alex Morgan")).toHaveCount(0);
});
test("dashboard and reports fit compact, tablet and desktop layouts", async ({
  page,
}) => {
  test.setTimeout(120000);
  for (const width of [320, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    for (const route of ["dashboard", "habits", "analytics", "reports"]) {
      await page.goto("/demo/" + route + "/");
      await expect(page.locator("h1")).toBeVisible();
      await page.evaluate(() => document.fonts.ready);
      const result = await page.evaluate(() => ({
        width: document.documentElement.scrollWidth,
        ready: Math.round(performance.now()),
      }));
      console.log("Synthetic UI navigation", route, width, result.ready, "ms");
      expect
        .soft(result.width, route + " at " + width)
        .toBeLessThanOrEqual(width);
    }
  }
});

test("phone navigation and all layouts fit a narrow screen", async ({
  page,
}) => {
  test.setTimeout(120000);
  const exceptions: string[] = [];
  page.on("pageerror", (e) => exceptions.push(e.message));
  await page.setViewportSize({ width: 375, height: 812 });
  for (const route of [
    "",
    "login/",
    "register/",
    "terms/",
    ...[
      "onboarding",
      "goals",
      "tasks",
      "habits",
      "planner",
      "focus",
      "wellbeing",
      "recommendations",
      "settings",
      "reports",
      "analytics",
      "dashboard",
    ].map((s) => "demo/" + s + "/"),
  ]) {
    await page.goto("/" + route);
    await expect(page.locator("h1")).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
      route,
    ).toBeLessThanOrEqual(375);
  }
  await page.getByLabel("Open menu").click();
  await page
    .getByRole("dialog")
    .getByRole("link", { name: "Focus timer" })
    .click();
  await expect(page).toHaveURL(/\/demo\/focus\/$/);
  const start = page.getByRole("button", { name: "Start focus", exact: true });
  await expect(start).toBeVisible();
  await start.click();
  await page.getByRole("button", { name: "Pause" }).click();
  await page.getByRole("button", { name: "Resume" }).click();
  await page.getByRole("button", { name: "Stop" }).click();
  await page.getByRole("button", { name: "Zero" }).click();
  await expect(page.getByText("0m confirmed")).toBeVisible();
  expect(exceptions).toEqual([]);
});

if (process.env.LIFESYNC_E2E_CODE)
  test("HTTPS sign-in recovers an expired challenge and offers explicit account switching", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    const email = page.getByLabel("Email address");
    const otp = page.getByLabel("Verification code");
    const send = page.getByRole("button", { name: "Send code" });
    const verify = page.getByRole("button", { name: "Verify code" });
    const signedIn = page.getByRole("heading", { name: /already signed in/ });
    const alert = page.getByRole("main").getByRole("alert");
    await page.goto("/register/");
    await email.fill("expired-test@example.com");
    await send.click();
    await otp.fill("000000");
    await verify.click();
    await expect(alert).toContainText("Invalid or expired code");
    await page.context().clearCookies();
    await otp.fill(process.env.LIFESYNC_E2E_CODE!);
    await verify.click();
    await expect(alert).toContainText("Request a new code");
    await expect(email).toHaveValue("expired-test@example.com");
    await email.fill("returning-test@example.com");
    await send.click();
    await expect(otp).toHaveValue("");
    await otp.fill(process.env.LIFESYNC_E2E_CODE!);
    await verify.click();
    await expect(page.getByLabel("Display name")).toBeVisible();
    await page.goto("/login/");
    await expect(signedIn).toBeVisible();
    await expect(send).toHaveCount(0);
    await page.getByRole("button", { name: "Open Planify" }).click();
    await expect(page.getByLabel("Message Planify")).toBeVisible();
    await page.goto("/register/");
    await expect(signedIn).toBeVisible();
    await page
      .getByRole("button", { name: "Sign out and switch accounts" })
      .click();
    await expect(email).toHaveValue("");
    await page.goto("/login/");
    await expect(send).toBeEnabled();
  });

if (process.env.LIFESYNC_E2E_CODE)
  test("HTTPS Planify uses public study models for just the selected message", async ({
    page,
  }) => {
    test.setTimeout(100000);
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/register/");
    await page.getByLabel("Email address").fill("study-test@example.com");
    await page.getByRole("button", { name: "Send code" }).click();
    await page
      .getByLabel("Verification code")
      .fill(process.env.LIFESYNC_E2E_CODE!);
    await page.getByRole("button", { name: "Verify code" }).click();
    await page.getByLabel("Display name").fill("Study Test");
    for (let step = 1; step <= 3; step++) {
      await expect(page.getByText("Step " + step + " of 4")).toBeVisible();
      await page.getByRole("button", { name: "Continue", exact: true }).click();
    }
    await page.getByRole("button", { name: "Open Planify" }).click();
    const add = page.getByRole("button", { name: "Study", exact: true });
    const attach = page.getByRole("button", { name: "Use for next message" });
    const chat = page.getByLabel("Message Planify");
    await add.click();
    await expect(
      page.getByRole("dialog", { name: "Study", exact: true }),
    ).toBeVisible();
    await page.getByLabel("Recent study ratings").fill("2, 5");
    await expect(attach).toBeDisabled();
    await page.getByLabel("Recent study ratings").fill("0, 1, 1");
    await attach.click();
    await expect(page.getByText(/AI can make mistakes/)).toBeInViewport();
    await chat.fill("Study French vocabulary in 5 days");
    await chat.press("Enter");
    await expect(
      page.getByText(/Start with one worked example/).first(),
    ).toBeVisible();
    await page.getByText("Why this study tip?").click();
    await expect(page.getByText(/Flueckiger/)).toBeVisible();
    await expect(page.getByText("Review and edit tasks")).toBeVisible();
    await expect(page.locator("body")).toHaveJSProperty("scrollWidth", 390);
    await page.getByRole("button", { name: "New chat" }).click();
    await page.getByRole("button", { name: "Clear and start over" }).click();
    await add.click();
    await expect(page.getByLabel("Recent study ratings")).toHaveValue("");
    await page.getByLabel("Compare with").selectOption("coursework");
    await page.getByLabel("Submitted", { exact: true }).fill("4");
    await page.getByLabel("On time", { exact: true }).fill("1");
    await expect(attach).toBeDisabled();
    await page.getByLabel(/My tutor-marked assignment/).check();
    await attach.click();
    await chat.fill("Write my essay in 7 days");
    await chat.press("Enter");
    await expect(page.getByText(/Set an early checkpoint/)).toBeVisible();
    await page.getByText("Why this study tip?").click();
    await expect(page.getByText(/Open University/)).toBeVisible();
    await page.getByRole("button", { name: "Ask", exact: true }).click();
    await chat.fill("How do I begin?");
    const next = page.waitForResponse((r) => r.url().endsWith("/api/v1/coach"));
    await chat.press("Enter");
    expect((await (await next).json()).comparison).toBeNull();
    await expect(page.getByText("Review and edit tasks")).toBeVisible();
  });

if (process.env.LIFESYNC_E2E_CODE)
  test("HTTPS → real FastAPI → isolated PostgreSQL; simulated email only", async ({
    page,
  }) => {
    test.setTimeout(160000);
    await page.goto("/register/");
    await page.getByLabel("Email address").fill("phase-eight@example.com");
    await page.getByRole("button", { name: "Send code" }).click();
    await page
      .getByLabel("Verification code")
      .fill(process.env.LIFESYNC_E2E_CODE!);
    await page.getByRole("button", { name: "Verify code" }).click();
    await page.getByLabel("Display name").fill("Robin");
    for (let step = 1; step <= 3; step++) {
      await expect(page.getByText("Step " + step + " of 4")).toBeVisible();
      await page.getByRole("button", { name: "Continue", exact: true }).click();
    }
    await page.getByRole("button", { name: "Open Planify" }).click();
    await expect(page.locator("h1")).toHaveText("Planify");
    await page
      .getByRole("navigation", { name: "Workspace" })
      .getByRole("link", { name: "Dashboard" })
      .click();
    await expect(page.locator("h1")).toContainText("Robin");
    await navigate(page, "Tasks");
    await addTask(page, "Review SQL");
    await page.getByLabel("Commit to today · Review SQL").click();
    await expect(page.getByText("Personal forecasts are off")).toBeVisible();
    await expect(page.getByText("Rule-based tip")).toBeVisible();
    await page.getByLabel("Start focus · Review SQL").click();
    const timer = page.getByRole("timer");
    await expect(timer).toBeVisible();
    await page.getByRole("button", { name: "Pause", exact: true }).click();
    await expect(
      page.getByRole("button", { name: "Resume", exact: true }),
    ).toBeVisible();
    const frozen = await timer.innerText();
    await page.reload();
    await expect(timer).toHaveText(frozen);
    await page.getByRole("button", { name: "Resume", exact: true }).click();
    await expect(
      page.getByRole("button", { name: "Pause", exact: true }),
    ).toBeVisible();
    await expect(timer).not.toHaveText(frozen);
    await page.getByRole("button", { name: "Stop" }).click();
    await page.getByRole("button", { name: "Zero" }).click();
    await expect(page.getByText("0m confirmed")).toBeVisible();
    await navigate(page, "Tasks");
    await page.getByLabel("Complete Review SQL").click();
    await expect(page.getByText("No open tasks here.")).toBeVisible();
    await addTask(page, "Research notes");
    await navigate(page, "Profile & settings");
    // The controlled switches update only after the API confirms consent.
    const modeling = page.getByLabel("Allow personal modeling");
    const adaptive = page.getByLabel("Learn from my routines and feedback");
    await modeling.click();
    await expect(modeling).toBeChecked();
    await adaptive.click();
    await expect(adaptive).toBeChecked();
    await navigate(page, "Daily planner");
    await page.setViewportSize({ width: 375, height: 812 });
    const start = await page.getByLabel("Start date").inputValue();
    const next = new Date(start + "T12:00:00Z");
    next.setUTCDate(next.getUTCDate() + 1);
    const date = next.toISOString().slice(0, 10);
    await page.getByLabel("Plan for").selectOption("7");
    await page.getByRole("button", { name: "Add window" }).click();
    await page.getByLabel("Window date").fill(date);
    await page
      .getByRole("button", { name: "Add time window", exact: true })
      .click();
    await expect(page.getByRole("dialog")).toBeHidden();
    await page.getByRole("button", { name: "Generate preview" }).click();
    await expect(
      page.getByText("Priority first", { exact: false }),
    ).toBeVisible();
    await page.getByLabel("Start · Research notes").fill(date + "T11:00");
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(375);
    await page.getByRole("button", { name: "Save selected (1)" }).click();
    await expect(
      page.getByText("Saved · Research notes", { exact: true }),
    ).toBeVisible();
    await page.reload();
    await page.getByLabel("Start date").fill(date);
    await expect(page.getByText("11:00 AM", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Good time", exact: true }).click();
    await expect(
      page.getByRole("button", { name: "Good time", exact: true }),
    ).toHaveAttribute("aria-pressed", "true");
    await page.getByLabel("Release Saved · Research notes").click();
    await page
      .getByRole("button", { name: "Release block", exact: true })
      .click();
    await expect(
      page.getByText("Saved · Research notes", { exact: true }),
    ).toHaveCount(0);
    await page.getByRole("button", { name: "Generate preview" }).click();
    await page.getByRole("button", { name: "Reject all" }).click();
    await expect(page.getByText("Suggestions rejected")).toBeVisible();
    await page.setViewportSize({ width: 1366, height: 900 });
    await navigate(page, "Habits");
    await page
      .getByRole("button", { name: "Add habit", exact: true })
      .first()
      .click();
    await page.getByLabel("Daily habit", { exact: true }).fill("Stretch");
    await page
      .getByRole("dialog")
      .getByRole("button", { name: "Add habit" })
      .click();
    await expect(page.getByRole("dialog")).toBeHidden();
    await expect(
      page.getByText("Daily habit · Rule-based suggestion"),
    ).toBeVisible();
    await page.getByRole("button", { name: "Mark done", exact: true }).click();
    await expect(page.getByText("Habit updated")).toBeVisible();
    await expect(
      page.getByText("Daily habit · Rule-based suggestion"),
    ).toHaveCount(0);
    await navigate(page, "Habits");
    await expect(page.getByLabel("Stretch status")).toHaveValue("done");
    await page.getByLabel("Stretch status").selectOption("missed");
    await expect(page.getByLabel("Stretch status")).toHaveValue("missed");
    await navigate(page, "Sleep & energy");
    await page.getByLabel("Hours").fill("7");
    await page.getByLabel("Minutes", { exact: true }).fill("30");
    await page.getByRole("button", { name: "Save check-in" }).click();
    await expect(page.getByText("Check-in saved")).toBeVisible();
    await page.reload();
    await expect(page.getByLabel("Hours")).toHaveValue("7");
    await navigate(page, "Weekly reports");
    await expect(page.getByText("7h 30m")).toBeVisible();
    await navigate(page, "Habits");
    await page.getByText("Patterns and feedback").click();
    await expect(
      page.getByText("0 accepted · 1 edited · 1 rejected"),
    ).toBeVisible();
    await expect(
      page.getByText("1 later released · Good time (1) · Poor time (0)"),
    ).toBeVisible();
    await navigate(page, "Profile & settings");
    await page.getByText("Reset behavioral history").click();
    const clear = page.getByRole("button", { name: "Clear history" });
    await expect(clear).toBeDisabled();
    await page.getByLabel("Type RESET to confirm").fill("RESET");
    await clear.click();
    await expect(page.getByLabel("Allow personal modeling")).not.toBeChecked();
    await page.reload();
    await expect(
      page.getByLabel("Learn from my routines and feedback"),
    ).toBeDisabled();
    await navigate(page, "Goals");
    await studyDraft(page);
    await page.getByRole("button", { name: "Save goal and tasks" }).click();
    await expect(page.getByText("0 of 4 complete")).toBeVisible();
    await page.reload();
    await page.getByRole("button", { name: "Mark complete" }).click();
    await expect(page.getByText("1 of 4 complete")).toBeVisible();
    await page.getByRole("button", { name: "Defer", exact: true }).click();
    await expect(page.getByText("Revise this week")).toBeVisible();
    await page.getByRole("button", { name: "Reopen to replan" }).click();
    await page.getByRole("button", { name: "Generate preview" }).click();
    await page.getByRole("button", { name: "Reject all" }).click();
    await expect(page.getByText("Suggestions rejected")).toBeVisible();
    await page
      .getByRole("navigation", { name: "Workspace" })
      .getByRole("link", { name: "Dashboard" })
      .click();
    await page
      .getByRole("link", { name: /Practice the weakest topic/ })
      .click();
    await expect(page.getByText("1 of 4 complete")).toBeVisible();
    await page
      .getByRole("button", { name: "Commit to today", exact: true })
      .click();
    await expect(page.getByText("Rule-based tip")).toBeVisible();
    await expect(
      page.getByText(/Finish line · Work through one example/),
    ).toBeVisible();
    page.once("dialog", (dialog) => dialog.accept());
    await page.getByRole("button", { name: "Remove goal" }).click();
    await expect(page.getByText("Goal removed")).toBeVisible();
    await navigate(page, "Tasks");
    await expect(
      page.getByText("Practice the weakest topic", { exact: true }),
    ).toBeVisible();
    await page.getByLabel("Sign out").click();
    await expect(page).toHaveURL("/");
    await page.goto("/dashboard/");
    await expect(
      page.getByRole("heading", { name: "Sign in to access your workspace" }),
    ).toBeVisible();
  });

if (process.env.LIFESYNC_E2E_CODE)
  test("HTTPS synthetic personal ML → frozen estimates, feedback and outcomes", async ({
    page,
  }) => {
    test.setTimeout(160000);
    await page.goto("/login/");
    await page.getByLabel("Email address").fill("synthetic@example.com");
    await page.getByRole("button", { name: "Send code" }).click();
    await page
      .getByLabel("Verification code")
      .fill(process.env.LIFESYNC_E2E_CODE!);
    await page.getByRole("button", { name: "Verify code" }).click();
    await expect(page.locator("h1")).toHaveText("Planify");
    await page
      .getByRole("navigation", { name: "Workspace" })
      .getByRole("link", { name: "Dashboard" })
      .click();
    await expect(page.locator("h1")).toContainText("Fixture");
    await navigate(page, "Tasks");
    await addTask(page, "Study inference");
    await page.getByLabel("Commit to today · Study inference").click();
    await expect(
      page.getByText(/% estimated chance of completion/),
    ).toBeVisible();
    await page.getByText("How was this estimated?").click();
    await expect(page.getByText(/Task priority/)).toBeVisible();
    await expect(page.getByText(/percentage points/)).toBeVisible();
    await page.getByRole("button", { name: "Helpful", exact: true }).click();
    await expect(
      page.getByRole("button", { name: "Helpful", exact: true }),
    ).toHaveAttribute("aria-pressed", "true");
    await page.reload();
    await expect(
      page.getByRole("button", { name: "Helpful", exact: true }),
    ).toHaveAttribute("aria-pressed", "true");
    await page.getByLabel("Start focus · Study inference").click();
    await expect(page.getByText("Experimental ML estimate")).toBeVisible();
    await expect(
      page.getByText("Planning rule using your ML estimate"),
    ).toBeVisible();
    await expect(page.getByText(/About .* of confirmed focus/)).toBeVisible();
    await page.setViewportSize({ width: 375, height: 812 });
    await page.getByText("How was this estimated?").click();
    await expect(page.getByText(/validation sessions/)).toBeVisible();
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(375);
    await page.setViewportSize({ width: 1366, height: 900 });
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.getByRole("button", { name: "Zero", exact: true }).click();
    await expect(page.getByText("0m confirmed", { exact: true })).toBeVisible();
    await page
      .locator(".record")
      .filter({ hasText: "Study inference" })
      .getByText("Original forecast")
      .click();
    await expect(page.getByText("Observed · 0m confirmed")).toBeVisible();
    await navigate(page, "Weekly reports");
    await expect(page.getByText("Experimental ML estimate")).toHaveCount(2);
    const liveTips = page.getByText(
      /^(Planning rule using your ML estimate|Rule-based tip)$/,
    );
    await expect(liveTips).toHaveCount(1);
    await expect(page.getByText("Observed · 0m confirmed")).toBeVisible();
    await expect(page.getByText("1 of 1 outcomes known")).toBeVisible();
    await expect(page.getByText("0 of 1 outcomes known")).toBeVisible();
    await expect(page.getByText(/1 reviewed · 0 pending/)).toBeVisible();
    await expect(page.getByText(/using history alone/)).toBeVisible();
    await navigate(page, "Tasks");
    await page.getByLabel("Complete Study inference").click();
    await expect(page.getByLabel("Complete Study inference")).toHaveCount(0);
    await navigate(page, "Weekly reports");
    await expect(page.getByText("Experimental ML estimate")).toHaveCount(2);
    await expect(liveTips).toHaveCount(0);
  });

test("keyboard quick actions, task entry and past habits stay in the demo", async ({
  page,
}) => {
  await page.goto("/demo/recommendations/");
  await page
    .getByRole("button", { name: "Prepare a presentation by Friday" })
    .click();
  await expect(page.getByLabel("Message Planify")).toHaveValue(
    "Prepare a presentation by Friday",
  );
  await page.keyboard.press("Escape");
  await page.keyboard.press("Control+k");
  const palette = page.getByRole("dialog");
  await palette.getByRole("link", { name: "Tasks" }).click();
  await expect(page.getByLabel("Quick task title")).toBeVisible();
  await page.keyboard.press("n");
  const field = page.getByLabel("Quick task title");
  await expect(field).toBeFocused();
  await field.fill("Book the library room");
  await field.press("Enter");
  await expect(
    page.getByText("Book the library room", { exact: true }),
  ).toBeVisible();
  await field.blur();
  await page.keyboard.press("g");
  await page.keyboard.press("h");
  await page.getByText("Show last seven days").click();
  await expect(
    page.locator(".habit-week").first().getByRole("img"),
  ).toHaveCount(7);
});

test("demo entry points, phone shortcuts and tablet layout survive resizing", async ({
  page,
}) => {
  await page.setViewportSize({ width: 375, height: 812 });
  for (const path of ["/demo/", "/demo/today/"]) {
    expect((await page.goto(path))?.status()).toBe(200);
    await expect(page.getByText("Resets on refresh")).toBeVisible();
    await expect(page.locator("#content")).toHaveAttribute(
      "data-screen",
      "dashboard",
    );
    await expect(
      page.getByRole("heading", { name: "Open tasks" }),
    ).toBeVisible();
  }
  await expect(
    page.getByRole("button", { name: "Add task", exact: true }).first(),
  ).toHaveCSS("position", /static|relative/);
  await page.getByLabel("More · Open menu").click();
  await expect(page.getByRole("dialog")).toBeVisible();
  for (const width of [768, 840, 960, 961]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await expect(page.locator(".rail")).toBeVisible();
    expect(
      await page.locator("#content").evaluate((el) => el.clientWidth),
    ).toBeGreaterThan(width * 0.65);
  }
  await page.goto("/demo/recommendations/");
  await expect(page.getByLabel("Message Planify")).toBeVisible();
  await page.setViewportSize({ width: 840, height: 900 });
  await expect(page.locator(".rail")).toBeVisible();
  expect(
    await page.locator("#content").evaluate((el) => el.clientWidth),
  ).toBeGreaterThan(600);
});

test("open commitments can be removed without deleting tasks", async ({
  page,
}) => {
  await page.goto("/demo/tasks/");
  const remove = page.getByLabel("Remove commitment · Read chapter 4");
  await expect(
    page.getByLabel("Start focus · Read chapter 4"),
  ).toHaveAccessibleName(/30m/);
  await remove.click();
  await page.getByRole("button", { name: "Cancel", exact: true }).click();
  await remove.click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Remove commitment", exact: true })
    .click();
  await expect(
    page.getByLabel("Commit to today · Read chapter 4"),
  ).toBeVisible();
  await expect(page.getByText("Commitment removed")).toHaveCSS(
    "position",
    "static",
  );
  await expect(page.getByLabel("Task filter")).toHaveCSS("appearance", "none");
  await addTask(page, '<example> & "notes"');
  await expect(
    page.getByRole("button", {
      name: 'Complete <example> & "notes"',
      exact: true,
    }),
  ).toBeVisible();
});

test("signed-out workspace presents login first", async ({ page }) => {
  await page.route("**/api/v1/**", (r) =>
    r.fulfill(
      r.request().url().endsWith("/auth/csrf")
        ? { json: { authenticated: false, csrf_token: "fixture" } }
        : { status: 401, json: { code: "session_required" } },
    ),
  );
  await page.goto("/dashboard/");
  await expect(
    page.getByRole("heading", { name: "Sign in to access your workspace" }),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: "Log in" })).toHaveAttribute(
    "href",
    "/login/",
  );
  await expect(page.getByRole("button", { name: "Retry" })).toHaveCount(0);
});
