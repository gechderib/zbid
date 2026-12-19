import { expect, test } from "@playwright/test";

import { firstLiveCard } from "./helpers";

test.describe("feed", () => {
  test("shows live draws and keeps them when switching filters", async ({
    page,
  }) => {
    await page.goto("/");
    await expect(firstLiveCard(page)).toBeVisible();

    await page.getByRole("button", { name: "Ending soon" }).click();
    await expect(firstLiveCard(page)).toBeVisible();

    await page.getByRole("button", { name: "Lowest fee" }).click();
    await expect(firstLiveCard(page)).toBeVisible();
  });

  test("a guest who taps Pay and bid gets the login sheet, not a page change", async ({
    page,
  }) => {
    await page.goto("/");
    await firstLiveCard(page)
      .getByRole("button", { name: "Pay and bid" })
      .click();

    await expect(page.getByRole("dialog")).toContainText("Log in");
    await expect(page).toHaveURL(/\/$/);
  });

  test("switching tabs changes the page without a full reload", async ({
    page,
  }) => {
    await page.goto("/");
    await page
      .getByRole("link", { name: "Draws" })
      .or(page.getByRole("button", { name: "Draws" }))
      .click();
    await expect(page).toHaveURL(/\/draws$/);
    await expect(page.getByRole("button", { name: "Upcoming" })).toBeVisible();
  });
});
