import { expect, test } from "@playwright/test";
import { RELAYED_DASHBOARD_URL, startRelayedDashboard } from "./relay";

test("a claim's state and steps change on the page", async ({
  page,
  request,
}) => {
  const claim = "/api/claims/CLM-1001";
  await page.goto("/");
  await page.getByRole("link", { name: "CLM-1001" }).click();
  const heading = page.getByRole("heading", { level: 2 });
  await expect(heading).toContainText("Waiting");
  await page.locator("summary", { hasText: "Agent steps" }).click();

  await request.post(`${claim}/start`);
  await request.post(`${claim}/steps`, {
    data: { label: "Read the claim", detail: "" },
  });
  await expect(heading).toContainText("In progress");
  await expect(page.getByText("Read the claim")).toBeVisible();

  await request.post(`${claim}/decision`, {
    data: {
      outcome: "approve",
      payout: 370,
      explanation: "The delay is covered. The receipts support the amount.",
      policy_section: 3,
    },
  });
  await request.post(`${claim}/payment`, { data: { amount: 370 } });
  await expect(heading).toContainText("Decided");
  await expect(page.getByText("Paid $370.00")).toBeVisible();
});

test("the state counts match the queue and update when a claim starts", async ({
  page,
  request,
}) => {
  await page.goto("/");
  const tiles = page.getByRole("list", { name: "Claims by state" });
  await expect(tiles).toBeVisible();
  const labels = ["Waiting", "In progress", "Waiting for sign-off", "Decided"];
  const tileFor = (label: string) =>
    tiles.locator("li").filter({ has: page.getByText(label, { exact: true }) });
  for (const label of labels) {
    const rows = await page
      .locator("tbody")
      .getByText(label, { exact: true })
      .count();
    await expect(tileFor(label).locator(".tile-count")).toHaveText(
      String(rows),
    );
  }

  const inProgress = tileFor("In progress").locator(".tile-count");
  const before = Number(await inProgress.textContent());
  await request.post("/api/claims/CLM-1025/start");
  await expect(inProgress).toHaveText(String(before + 1), { timeout: 500 });
});

test("the steps box opens and closes", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "CLM-1002" }).click();
  const box = page.locator("details.steps");
  const summary = page.locator("summary", { hasText: "Agent steps" });
  await expect(box).not.toHaveAttribute("open");
  await summary.click();
  await expect(box).toHaveAttribute("open", "");
  await expect(page.getByText("No steps yet")).toBeVisible();
  await summary.click();
  await expect(box).not.toHaveAttribute("open");
});

const MIDNIGHT = "rgb(7, 59, 76)";
const STATUSES = [
  {
    state: "connected",
    message: "",
    text: "Connected",
    color: MIDNIGHT,
    background: "rgb(180, 243, 226)",
  },
  {
    state: "disconnected",
    message: "",
    text: "Disconnected",
    color: MIDNIGHT,
    background: "rgb(205, 216, 219)",
  },
  {
    state: "cant_connect",
    message: "No credit left",
    text: "Can't connect No credit left",
    color: "rgb(255, 255, 255)",
    background: "rgb(176, 0, 32)",
  },
];

for (const colorScheme of ["light", "dark"] as const) {
  test(`the agent status colors in ${colorScheme} mode`, async ({
    page,
    request,
  }) => {
    await page.emulateMedia({ colorScheme });
    // A problem is cleared only by connecting, so start from there.
    await request.put("/api/agent-status", {
      data: { state: "connected", message: "" },
    });
    await page.goto("/");
    const status = page.getByRole("banner").getByRole("status");
    for (const { state, message, text, color, background } of STATUSES) {
      await request.put("/api/agent-status", { data: { state, message } });
      await expect(status).toHaveText(text);
      await expect(status).toHaveCSS("color", color);
      await expect(status).toHaveCSS("background-color", background);
    }
  });
}

test("the instructions can be read but not edited", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Instructions" }).click();
  await expect(
    page.getByRole("heading", { name: "Agent instructions" }),
  ).toBeVisible();
  await expect(page.getByText("You are the UnderCover Agent")).toBeVisible();
  await expect(
    page.locator("input, textarea, select, [contenteditable]"),
  ).toHaveCount(0);
});

test("a backend that fails shows Can't connect", async ({ page }) => {
  await page.route("**/api/**", (route) => route.fulfill({ status: 500 }));
  await page.goto("/");
  await expect(page.getByRole("banner").getByRole("status")).toHaveText(
    "Can't connect Backend not responding",
  );
});

function approval(payout: number) {
  return {
    outcome: "approve",
    payout,
    explanation: "The wording covers this. The bill supports the amount.",
    policy_section: 7,
  };
}

test("a handler signs off a payout over the limit", async ({
  page,
  request,
}) => {
  const claim = "/api/claims/CLM-1003";
  await request.post(`${claim}/start`);
  await request.post(`${claim}/decision`, { data: approval(3750) });
  const blocked = await request.post(`${claim}/payment`, {
    data: { amount: 3750 },
  });
  expect(blocked.status()).toBe(409);

  await page.goto("/");
  await page.getByRole("link", { name: "CLM-1003" }).click();
  await page.getByRole("combobox").selectOption("HND-01");
  await page.getByRole("button", { name: "Sign off and pay" }).click();

  await expect(page.getByRole("heading", { level: 2 })).toContainText(
    "Decided",
  );
  await expect(page.getByText("Paid $3,750.00")).toBeVisible();
  await expect(page.getByText("Dana Whitfield")).toBeVisible();
});

test("a refused sign-off shows its reason", async ({ page, request }) => {
  const claim = "/api/claims/CLM-1007";
  await request.post(`${claim}/start`);
  await request.post(`${claim}/decision`, { data: approval(1050) });
  // Another handler signs off just before this one.
  await page.route(`**${claim}/sign-off`, async (route) => {
    await request.post(`${claim}/sign-off`, {
      data: { handler_id: "HND-02" },
    });
    await route.continue();
  });

  await page.goto("/");
  await page.getByRole("link", { name: "CLM-1007" }).click();
  await page.getByRole("combobox").selectOption("HND-01");
  await page.getByRole("button", { name: "Sign off and pay" }).click();

  await expect(page.getByRole("alert")).toHaveText(
    "CLM-1007 is not waiting for sign-off",
  );
});

test("a new status and step show within half a second", async ({
  page,
  request,
}) => {
  const claim = "/api/claims/CLM-1009";
  await request.post(`${claim}/start`);
  await page.goto("/");
  await page.getByRole("link", { name: "CLM-1009" }).click();
  await page.locator("summary", { hasText: "Agent steps" }).click();
  await expect(page.getByText("No steps yet")).toBeVisible();
  const status = page.getByRole("banner").getByRole("status");
  const soon = { timeout: 500 };

  await request.put("/api/agent-status", {
    data: { state: "connected", message: "" },
  });
  await expect(status).toHaveText("Connected", soon);
  await request.post(`${claim}/steps`, {
    data: { label: "Read the policy", detail: "" },
  });
  await expect(page.getByText("Read the policy")).toBeVisible(soon);
  await request.put("/api/agent-status", {
    data: { state: "cant_connect", message: "Key rejected" },
  });
  await expect(status).toHaveText("Can't connect Key rejected", soon);
});

test("the page recovers when a cut connection returns", async ({
  page,
  request,
}) => {
  const relayed = await startRelayedDashboard();
  try {
    await request.put("/api/agent-status", {
      data: { state: "connected", message: "" },
    });
    await page.goto(RELAYED_DASHBOARD_URL);
    const status = page.getByRole("banner").getByRole("status");
    await expect(status).toHaveText("Connected");

    relayed.cut();
    await expect(status).toHaveText("Can't connect Backend not responding");

    // Changed while cut off, so only reading again can show it.
    await request.put("/api/agent-status", {
      data: { state: "disconnected", message: "" },
    });
    relayed.restore();
    await expect(status).toHaveText("Disconnected");
  } finally {
    await relayed.close();
  }
});

test("back returns to the queue and forward to the claim", async ({ page }) => {
  const heading = page.getByRole("heading", { level: 2 });
  await page.goto("/");
  await expect(heading).toHaveText("Claims queue");
  await page.getByRole("link", { name: "CLM-1011" }).click();
  await expect(heading).toContainText("CLM-1011");

  await page.goBack();
  await expect(heading).toHaveText("Claims queue");

  await page.goForward();
  await expect(heading).toContainText("CLM-1011");
});

test("reloading a claim page stays on it", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "CLM-1012" }).click();
  const heading = page.getByRole("heading", { level: 2 });
  await expect(heading).toContainText("CLM-1012");
  await page.reload();
  await expect(heading).toContainText("CLM-1012");
});

test("a claim's address opens the claim", async ({ page }) => {
  await page.goto("/#/claims/CLM-1013");
  await expect(page.getByRole("heading", { level: 2 })).toContainText(
    "CLM-1013",
  );
});

test("an unknown claim's address says there is none", async ({ page }) => {
  await page.goto("/#/claims/CLM-9999");
  await expect(page.getByText("No claim CLM-9999")).toBeVisible();
});
