import { expect, test, type APIRequestContext } from "@playwright/test";

const API = "http://127.0.0.1:8001/api";

async function decide(
  request: APIRequestContext,
  claimId: string,
  payout: number,
) {
  await request.post(`${API}/claims/${claimId}/start`);
  await request.post(`${API}/claims/${claimId}/decision`, {
    data: {
      decision: "approve",
      payout,
      reason: "The documents support the claim.",
      policy_section: "7. Emergency Medical",
    },
  });
}

test("the queue lists every claim and opens one", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("row")).toHaveCount(26);
  await page.getByRole("link", { name: "CLM-1001" }).click();
  await expect(page.getByText("My flight home from Rome")).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(4);
  await expect(page.getByText("POL-2001")).toBeVisible();
  await page.goBack();
  await expect(
    page.getByRole("heading", { name: "Claims queue" }),
  ).toBeVisible();
});

test("the agent's steps appear as it works", async ({ page, request }) => {
  await page.goto("/#/claims/CLM-1002");
  await expect(page.getByText("hasn't started this claim")).toBeVisible();
  await request.post(`${API}/claims/CLM-1002/start`);
  for (const text of ["Reading the claim", "Checking the policy"]) {
    await request.post(`${API}/claims/CLM-1002/steps`, { data: { text } });
    await expect(page.getByText(text)).toBeVisible();
  }
  await expect(page.getByText("In progress")).toBeVisible();
});

test("a payout over $1,000 is blocked until a handler signs off", async ({
  page,
  request,
}) => {
  await decide(request, "CLM-1003", 3750);
  const payment = await request.post(`${API}/claims/CLM-1003/payment`, {
    data: { amount: 3750 },
  });
  expect(payment.status()).toBe(409);

  await page.goto("/#/claims/CLM-1003");
  await expect(page.getByText("Not paid")).toBeVisible();
  const button = page.getByRole("button", { name: "Sign off and pay" });
  await expect(button).toBeDisabled();
  await page.getByLabel("Handler").selectOption("Priya Raman");
  await button.click();
  await expect(page.getByText("Paid $3,750.00")).toBeVisible();
  await expect(page.getByText("Priya Raman")).toBeVisible();
  await expect(page.getByText("Decided", { exact: true })).toBeVisible();
  await expect(button).toBeHidden();
});

test("the instructions are shown, read only", async ({ page }) => {
  await page.goto("/#/instructions");
  await expect(page.getByText("You are the UnderCover Agent")).toBeVisible();
  await expect(page.getByRole("textbox")).toHaveCount(0);
  await expect(page.getByRole("button")).toHaveCount(0);
});
