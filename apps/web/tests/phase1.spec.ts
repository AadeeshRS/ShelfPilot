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
  const status = page.getByLabel("Scan status");
  await status.selectOption("ANALYZED");
  await expect(page.getByRole("navigation").getByRole("button", { name: "Scans" })).toHaveAttribute("aria-current", "page");
  const row = page.getByRole("row").filter({ has: page.getByRole("cell", { name: "Coverage complete", exact: true }) });
  const openFull = row.getByRole("button", { name: /^Open scan/ });
  await page.route(/\/scans\/[^/]+\/image-access$/, (route) => route.abort(), { times: 1 });
  await openFull.press("Enter");
  await expect(page.getByRole("heading", { name: "Scan evidence" })).toBeFocused();
  await expect(page.getByText("Slot A · Missing-facing candidate")).toBeVisible();
  await expect(page.getByText("2 visible / 4 expected")).toBeVisible();
  await expect(page.getByText("Fixture evidence · fixture-1")).toBeVisible();
  await expect(page.getByRole("alert").filter({ hasText: "Couldn’t open the private photo." })).toBeVisible();
  await expect(page.locator("ol.numbered").getByRole("listitem")).toHaveCount(5);
  await page.getByRole("button", { name: "Retry photo" }).press("Enter");
  await expect(page.getByRole("group", { name: "Photo evidence" })).toBeFocused();
  const image = page.getByRole("img", { name: /Shelf photo/ });
  await expect.poll(() => image.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBe(640);
  if (evidence) await page.screenshot({ path: resolve(evidence, "web-full-fixture.png") });
  const boxes = page.locator(".photo .box");
  const toggle = page.getByRole("checkbox", { name: "Show boxes" });
  await expect(boxes).toHaveCount(5);
  await toggle.press("Space");
  await expect(toggle).toBeFocused();
  await expect(boxes).toHaveCount(0);
  await expect(page.locator("ol.numbered").getByRole("listitem")).toHaveCount(5);
  await toggle.press("Space");
  await expect(boxes).toHaveCount(5);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(page.locator(".evidence-grid")).toHaveCSS("animation-name", "none");
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  if (evidence) await page.screenshot({ path: resolve(evidence, "web-narrow-full-fixture.png"), fullPage: true });
  await page.setViewportSize({ width: 1366, height: 900 });
  await page.getByRole("button", { name: "Back to scans" }).click();
  await expect(status).toHaveValue("ANALYZED");
  await expect(openFull).toBeFocused();
  const inconclusive = page.getByRole("row").filter({
    has: page.getByRole("cell", { name: "inconclusive", exact: true }),
  });
  await expect(inconclusive.first()).toBeVisible();
  let coverage = false;
  for (let index = 0; index < await inconclusive.count(); index++) {
    await inconclusive.nth(index).getByRole("button", { name: /^Open scan/ }).click();
    await expect(image).toBeVisible();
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
  await page.getByRole("button", { name: "Back to scans" }).press("Enter");
  const scanPage = /\/scans\?/;
  await page.route(scanPage, async (route) => {
    const url = new URL(route.request().url());
    url.searchParams.set("limit", "1");
    await route.fulfill({ response: await route.fetch({ url: url.toString() }) });
  });
  await page.getByRole("button", { name: "Refresh", exact: true }).press("Enter");
  await page.getByRole("button", { name: "Next page" }).press("Enter");
  const pageTwo = page.getByRole("button", { name: /^Open scan/ });
  await expect(pageTwo).toHaveCount(1);
  const pageTwoLabel = await pageTwo.getAttribute("aria-label");
  await pageTwo.press("Enter");
  await page.getByRole("button", { name: "Back to scans" }).press("Enter");
  await expect(status).toHaveValue("ANALYZED");
  await expect(page.getByRole("button", { name: "First page" })).toBeVisible();
  await expect(page.getByRole("button", { name: pageTwoLabel ?? "", exact: true })).toBeFocused();
  await page.unroute(scanPage);
  await page.getByRole("button", { name: "Tasks", exact: true }).click();
  if (process.env.SHELFPILOT_COMPLETED === "1") {
    await expect(page.getByRole("cell", { name: "Completed", exact: true })).toBeVisible();
    if (evidence) await page.screenshot({ path: resolve(evidence, "web-task-completed.png") });
    await page.reload();
    await expect(page.getByRole("heading", { name: "Store overview" })).toBeVisible();
    await expect(page.getByText("Completed tasks", { exact: true }).locator("..").locator("dd")).toHaveText("1");
    await expect(page.getByText("Scans today", { exact: true }).locator("..").locator("dd")).toHaveText("3");
    if (evidence) await page.screenshot({ path: resolve(evidence, "web-overview-completed.png") });
  } else {
    const assignee = page.getByLabel("Assignee UUID");
    const save = page.getByRole("button", { name: "Save assignment" });
    const taskRoute = /\/tasks\/[^/]+$/;
    const inactive = "30000000-0000-4000-8000-000000000005";
    await assignee.fill(inactive);
    await save.press("Enter");
    await expect(page.getByRole("alert").filter({ hasText: "Enter the UUID of an active member of this store." })).toBeVisible();
    await expect(assignee).toHaveValue(inactive);
    await expect(save).toBeFocused();
    if (evidence) await page.screenshot({ path: resolve(evidence, "web-assignment-error.png") });

    await page.route(taskRoute, async (route) => {
      const otherManagerSave = await route.fetch({ postData: { assignee_user_id: null } });
      expect(otherManagerSave.ok()).toBe(true);
      await route.fulfill({ response: await route.fetch() });
    }, { times: 1 });
    await assignee.fill(associate);
    await save.press("Enter");
    await expect(page.getByRole("alert").filter({ hasText: "The task changed. Review its current status and assignee." })).toBeVisible();
    await expect(assignee).toHaveValue(associate);
    await expect(save).toBeFocused();

    let release: () => void = () => {};
    const wait = new Promise<void>((resolve) => { release = resolve; });
    let submissions = 0;
    await page.route(taskRoute, async (route) => {
      submissions++;
      await wait;
      await route.continue();
    });
    await save.press("Enter");
    const saving = page.getByRole("button", { name: "Saving…" });
    try {
      await expect(saving).toBeFocused();
      await expect(assignee).toHaveValue(associate);
      await saving.press("Enter");
    } finally {
      release();
    }
    await expect(page.getByRole("status").filter({ hasText: "Assignment saved." })).toBeVisible();
    await expect(save).toBeFocused();
    expect(submissions).toBe(1);
    if (evidence) await page.screenshot({ path: resolve(evidence, "web-assignment.png") });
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
