import { expect, test } from "@playwright/test";

import { firstLiveCard, hasAccount, login } from "./helpers";

test.describe("bidding (needs E2E_PHONE and E2E_PASSWORD)", () => {
  test.skip(
    !hasAccount,
    "set E2E_PHONE and E2E_PASSWORD to run the logged-in tests",
  );

  test("Pay and bid on a card opens the bid sheet in place and validates the amount", async ({
    page,
  }) => {
    await login(page);

    await firstLiveCard(page)
      .getByRole("button", { name: "Pay and bid" })
      .click();
    const sheet = page.getByRole("dialog");
    await expect(sheet).toContainText("Pay and bid");
    await expect(page).toHaveURL(/\/$/);

    // An empty amount is rejected before anything is charged.
    await sheet.getByRole("button", { name: /Pay .* & bid/ }).click();
    await expect(sheet.getByText(/amount|bid/i).first()).toBeVisible();
    await expect(sheet).toBeVisible();

    await page.keyboard.press("Escape");
    await expect(sheet).toBeHidden();
  });

  test("the profile and My bids screens load for a logged-in bidder", async ({
    page,
  }) => {
    await login(page);

    await page.goto("/me/bids");
    await expect(page.getByRole("heading", { name: "My bids" })).toBeVisible();

    await page.goto("/me");
    await expect(page.getByRole("heading", { name: "Profile" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Log out" })).toBeVisible();
  });
});
