import { expect } from "@playwright/test";
import type { Page } from "@playwright/test";

export const PHONE = process.env.E2E_PHONE;
export const PASSWORD = process.env.E2E_PASSWORD;
export const hasAccount = Boolean(PHONE && PASSWORD);

/** Logs in through the bottom sheet on the home screen. */
export async function login(page: Page) {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Log in", exact: true })
    .first()
    .click();
  const sheet = page.getByRole("dialog");
  await sheet.getByLabel("Phone number").fill(PHONE as string);
  await sheet.getByLabel("Password", { exact: true }).fill(PASSWORD as string);
  await sheet.getByRole("button", { name: /^log in$/i }).click();
  await expect(sheet).toBeHidden();
}

/** The first live card on the feed. */
export function firstLiveCard(page: Page) {
  return page
    .locator("article")
    .filter({ has: page.getByRole("button", { name: "Pay and bid" }) })
    .first();
}
