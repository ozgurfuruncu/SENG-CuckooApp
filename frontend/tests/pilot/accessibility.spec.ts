import { expect, test } from "@playwright/test";
import { AxeBuilder } from "@axe-core/playwright";

for (const colorScheme of ["light", "dark"] as const) {
  test("public pages pass automated accessibility rules in " + colorScheme, async ({ page }) => {
    await page.emulateMedia({ colorScheme });
    for (const path of ["/", "/signup", "/signin", "/recover"]) {
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await page.evaluate(() => document.fonts.ready);
      await page.keyboard.press("Tab");
      await expect(page.locator(".skip")).toBeFocused();
      const report = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      expect(report.violations.map(v => [v.id, v.nodes.map(n => n.target)])).toEqual([]);
    }
  });
}
