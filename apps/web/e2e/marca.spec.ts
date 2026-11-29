import { expect, test } from "@playwright/test";

/** Criterios de #97: el inicio muestra el logo y declara el favicon y el ícono de Apple. */

test("el inicio muestra el logo y declara el favicon", async ({ page, request }) => {
  await page.goto("/");

  await expect(page.locator("header p").filter({ hasText: "ViajaTú" })).toBeVisible();
  await expect(page.locator("header svg[aria-hidden='true']")).toBeVisible();

  for (const selector of ['link[rel="icon"][type="image/svg+xml"]', 'link[rel="apple-touch-icon"]']) {
    const href = await page.locator(selector).first().getAttribute("href");
    expect(href, selector).toBeTruthy();
    expect((await request.get(href!)).ok(), href!).toBe(true);
  }
  expect((await request.get("/favicon.ico")).ok()).toBe(true);
});
