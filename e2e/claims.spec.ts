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
