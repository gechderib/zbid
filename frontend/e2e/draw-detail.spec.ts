import { expect, test } from "@playwright/test";

import { firstLiveCard } from "./helpers";

test.describe("draw screen", () => {
  test("opens from a card, keeps the bid bar pinned while scrolling, and goes back", async ({
    page,
  }) => {
    await page.goto("/");
    const card = firstLiveCard(page);
    // The whole card is one link laid over it; the Pay and bid button sits on top of that link.
    await card.getByRole("link").click({ position: { x: 20, y: 20 } });
    await expect(page).toHaveURL(/\/draws\/[^/]+$/);

    const bar = page.getByTestId("bid-bar");
    await expect(bar).toBeVisible();
    const before = await bar.boundingBox();

    // Scroll the draw's own scroller, not the page behind it.
    await page.mouse.move(200, 400);
    await page.mouse.wheel(0, 600);
    await page.waitForTimeout(300);

    const after = await bar.boundingBox();
    expect(after?.y).toBe(before?.y);
    expect(
      await page.evaluate(() => document.scrollingElement?.scrollTop),
    ).toBe(0);

    await page.getByRole("button", { name: "Back" }).first().click();
    await expect(page).toHaveURL(/\/$/);
    await expect(firstLiveCard(page)).toBeVisible();
  });
});
