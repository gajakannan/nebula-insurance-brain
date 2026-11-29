import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { reviewItem, seed, signIn } from "./support";

// A2: WCAG 2.2 AA, zero serious or critical axe violations, at desktop and a 360 px viewport.
for (const viewport of [
  { name: "desktop", width: 1280, height: 800 },
  { name: "narrow", width: 360, height: 740 },
]) {
  test(`axe: Home, review route and status pages (${viewport.name})`, async ({ page }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    const scan = async (label: string) => {
      const results = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
      expect(serious.map((v) => `${label}: ${v.id}`)).toEqual([]);
    };
    await signIn(page, seed.alice.username);
    await scan("home");
    await page.goto(`/reviews/${reviewItem(seed.alice, 0)}`);
    await expect(page.getByTestId("field-list")).toBeVisible();
    await scan("review");
    await page.goto("/no-such-page");
    await scan("not-found");
    await page.goto("/sign-in-failed");
    await scan("sign-in-failed");
    await page.goto("/too-many-attempts");
    await scan("too-many-attempts");
    await page.goto("/signed-out");
    await scan("signed-out");
  });
}
