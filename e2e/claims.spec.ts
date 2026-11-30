import { expect, test } from "@playwright/test";

test("a claim's state and steps change on the page", async ({
  page,
  request,
}) => {
  const claim = "/api/claims/CLM-1001";
  await page.goto("/");
  await page.getByRole("button", { name: "CLM-1001" }).click();
  const heading = page.getByRole("heading", { level: 2 });
  await expect(heading).toContainText("Waiting");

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

test("the agent status is in the title row", async ({ page, request }) => {
  const title = page.getByRole("banner");
  await request.put("/api/agent-status", {
    data: { connected: false, message: "No credit left" },
  });
  await page.goto("/");
  const status = title.getByRole("status");
  await expect(status).toHaveText("Can't connect No credit left");
  await expect(status).toHaveCSS("background-color", "rgb(176, 0, 32)");
  await expect(status).toHaveCSS("color", "rgb(255, 255, 255)");

  await request.put("/api/agent-status", {
    data: { connected: true, message: "" },
  });
  await expect(status).toHaveText("Connected");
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
  await page.getByRole("button", { name: "CLM-1003" }).click();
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
  await page.getByRole("button", { name: "CLM-1007" }).click();
  await page.getByRole("combobox").selectOption("HND-01");
  await page.getByRole("button", { name: "Sign off and pay" }).click();

  await expect(page.getByRole("alert")).toHaveText(
    "CLM-1007 is not waiting for sign-off",
  );
});
