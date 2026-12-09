import { expect, test } from "@playwright/test";

test("dashbordet har header, main og en skjult h1", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("lang", "nb");
  await expect(page).toHaveTitle("PROGNOS");

  const header = page.getByRole("banner");
  await expect(header).toBeVisible();
  await expect(header).toContainText("PROGNOS");

  const main = page.getByRole("main");
  await expect(main).toBeVisible();

  const h1 = main.getByRole("heading", { level: 1, name: "PROGNOS – dashbord" });
  await expect(h1).toHaveCount(1);
  await expect(h1).toHaveClass(/\bsr-only\b/);
  // Visuelt skjult: 1×1 px og klippet.
  const boks = await h1.boundingBox();
  expect(boks?.width).toBeLessThanOrEqual(1);
  expect(boks?.height).toBeLessThanOrEqual(1);

  for (const omraade of ["rapport", "produktliste", "graf", "scenario", "backtest", "detaljer"]) {
    await expect(main.locator(`[data-omraade="${omraade}"]`)).toHaveCount(1);
  }

  // WAPE-linjen er en `<footer>` rett etter `</main>`, inne i app-roten, som i
  // mockupen `key-dashbord.html` (Story 6.7).
  await expect(main.locator('[data-omraade="wape"]')).toHaveCount(0);
  const wape = page.locator('[data-app-rot] > main + footer[data-omraade="wape"]');
  await expect(wape).toHaveCount(1);
});
