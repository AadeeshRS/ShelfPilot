import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const root = resolve(__dirname, "../../..");
const accountsPath = resolve(root, ".phase1-local/accounts.json");
const evidence = process.env.SHELFPILOT_EVIDENCE;
const associate = "30000000-0000-4000-8000-000000000001";

function testAccount(role: string): { email: string; password: string } {
  return JSON.parse(readFileSync(accountsPath, "utf8"))[role];
}

test("@phase1 manager reviews scans and assigns seeded work", async ({ page }) => {
  const manager = testAccount("MANAGER");
  await page.goto("/");
  await page.getByLabel("Email").fill(manager.email);
  await page.getByLabel("Email").press("Tab");
  await expect(page.getByLabel("Password")).toBeFocused();
  await page.getByLabel("Password").fill(manager.password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Store overview" })).toBeVisible();
  await page.getByRole("button", { name: "Scans", exact: true }).click();
  const row = page.getByRole("row").filter({ has: page.getByRole("cell", { name: "ok", exact: true }) });
  await row.getByRole("button", { name: /^Open scan/ }).click();
  await expect(page.getByText("Slot A · Missing-facing candidate")).toBeVisible();
  await expect(page.getByText("2 visible / 4 expected")).toBeVisible();
  await expect(page.getByText("Fixture evidence · fixture-1")).toBeVisible();
  const image = page.getByRole("img", { name: /Shelf photo/ });
  await expect.poll(() => image.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBe(640);
  if (evidence) await page.screenshot({ path: resolve(evidence, "web-full-fixture.png") });
  await page.getByRole("button", { name: "Back to scans" }).click();
  const inconclusive = page.getByRole("row").filter({
    has: page.getByRole("cell", { name: "inconclusive", exact: true }),
  });
  await expect(inconclusive.first()).toBeVisible();
  let coverage = false;
  for (let index = 0; index < await inconclusive.count(); index++) {
    await inconclusive.nth(index).getByRole("button", { name: /^Open scan/ }).click();
    await expect(page.getByText("Fixture evidence · fixture-1")).toBeVisible();
    if (await page.getByText(/Shelf coverage is incomplete/).isVisible()) {
      await expect(page.getByText("No discrepancy candidates.")).toBeVisible();
      await expect.poll(() => image.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBe(492);
      if (evidence) await page.screenshot({ path: resolve(evidence, "web-incomplete-coverage.png") });
      coverage = true;
      break;
    }
    await page.getByRole("button", { name: "Back to scans" }).click();
    await expect(inconclusive.first()).toBeVisible();
  }
  expect(coverage).toBe(true);
  await page.getByRole("button", { name: "Tasks", exact: true }).click();
  if (process.env.SHELFPILOT_COMPLETED === "1") {
    await expect(page.getByRole("cell", { name: "done", exact: true })).toBeVisible();
    await page.reload();
    await expect(page.getByRole("heading", { name: "Store overview" })).toBeVisible();
    await expect(page.getByText("Completed tasks", { exact: true }).locator("..").locator("dd")).toHaveText("1");
    await expect(page.getByText("Scans today", { exact: true }).locator("..").locator("dd")).toHaveText("3");
    if (evidence) await page.screenshot({ path: resolve(evidence, "web-overview-completed.png") });
  } else {
    await page.getByLabel("Assignee UUID").fill(associate);
    await page.getByRole("button", { name: "Save assignment" }).click();
    await expect(page.getByRole("status").filter({ hasText: "Assignment saved." })).toBeVisible();
  }
});

test("@phase1 inactive membership gets an empty manager workspace", async ({ page }) => {
  const inactive = testAccount("INACTIVE_MEMBER");
  await page.goto("/");
  await page.getByLabel("Email").fill(inactive.email);
  await page.getByLabel("Password").fill(inactive.password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("heading", { name: "No manager stores" })).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Manager sign-in" })).toBeVisible();
});
