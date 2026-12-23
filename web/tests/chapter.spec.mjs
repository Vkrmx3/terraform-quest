import { expect } from "@playwright/test";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { capture, edit, exportSave, importSave, key, observeJSON, readSave, results, root, skipWelcome, test, watchLocalPage } from "./journey.mjs";

const frame = (page, name) => capture(page, path.join(results, "frames"), name);
const cases = {
  L01: ["storehouse", "misspelled-argument"],
  L02: ["signpost-square", "wrong-tags"],
};
async function fixture(id, good) {
  const [dir, bad] = cases[id];
  return readFile(path.join(root, "levels", "ch1", dir, ...(good ? ["solution"] : ["bad", bad]), "main.tf"), "utf8");
}
async function bothRegionsClaimed(page) {
  await expect(page.getByText("2 / 2 regions claimed", { exact: true })).toBeVisible();
  for (const name of ["Storehouse Claimed", "Signpost Square Claimed"])
    await expect(page.getByRole("button", { name, exact: true })).toBeEnabled();
  await expect(page.locator("#b01")).toBeEnabled();
  await expect(page.locator("#district-2")).toBeDisabled();
}
async function grade(page, apply, id, tier, expected) {
  const { data, body } = await observeJSON(page, async () => {
    await page.getByRole("button", { name: apply ? "Apply to map" : "Plan", exact: true }).click();
    await expect(page.getByText("Checking can take up to a minute.", { exact: false })).toBeVisible();
  }, "POST", "/v1/submissions", { timeout: 80_000, grade: { id, tier, action: apply ? "apply" : "plan" } });
  expect(body.level_id).toBe(id); expect(body.tier).toBe(tier);
  expect(data.passed).toBe(expected);
  if (!expected) expect(data.stages.at(-1).name).toBe(id === "L01" ? "validate" : "checks");
  await expect(page.locator("#result")).not.toHaveAttribute("data-state", "busy");
  await expect(page.locator("#result")).toBeFocused();
}

for (const [tier, width, height, reward] of [["guided", 960, 640, 10], ["standard", 1152, 648, 15], ["expert", 390, 844, 20]]) {
  test(`${tier}: real blueprints, map claims and portable saves`, async ({ page, checker, browser }) => {
    await page.setViewportSize({ width, height });
    const assertLocal = await watchLocalPage(page, checker);
    await page.goto(checker); await skipWelcome(page);
    await expect(page.locator("#l01")).toBeEnabled();
    const mapMs = await page.evaluate(() => performance.getEntriesByName("quest-map-interactive").at(-1)?.startTime);
    expect(mapMs).toEqual(expect.any(Number));
    console.log(`Edge ${browser.version()} ${width}x${height}: navigation start to interactive map after Skip ${mapMs.toFixed(1)} ms`);
    const tierSelect = page.getByRole("combobox", { name: "Tier", exact: true });
    if (await tierSelect.inputValue() !== tier) await tierSelect.selectOption(tier);
    await expect(page.locator("#l02")).toBeDisabled();
    const mapBounds = await page.locator(".chart-card").boundingBox();
    for (const pin of await page.locator(".pin").all()) {
      const box = await pin.boundingBox();
      expect(box.x).toBeGreaterThanOrEqual(mapBounds.x);
      expect(box.x + box.width).toBeLessThanOrEqual(mapBounds.x + mapBounds.width);
    }
    if (tier !== "standard") await frame(page, `${tier === "guided" ? "01" : "06"}-${tier}-map-${width}x${height}`);
    for (const id of ["L01", "L02"]) {
      const before = id === "L01" ? 0 : reward;
      const { data: view } = await observeJSON(page, () => page.locator("#" + id.toLowerCase()).click(), "GET", `/v1/levels/${id}`);
      const area = page.getByRole("textbox", { name: "Terraform code" });
      await expect(area).toBeVisible();
      expect(await area.locator(".cm-line").allTextContents()).toEqual(view.starter_code.replaceAll("\r\n", "\n").split("\n"));
      await expect(page.locator("#goal")).toHaveText(view.goal);
      if (tier === "expert") await expect(page.locator("#hints")).toBeHidden();
      if (tier === "standard") {
        expect(view.hint).toBeUndefined();
        await expect(page.locator("#hint-text")).not.toContainText(/\b1\s*\/\s*3\b/);
      }
      if (id === "L01" && tier !== "expert") {
        await page.locator("#hint").click(); await expect(page.locator("#hint-text")).toContainText(tier === "guided" ? "2 / 3" : "1 / 3");
      }
      if (tier === "guided" && id === "L01") {
        await page.evaluate(() => window.scrollTo(0, 0));
        await frame(page, "02-guided-L01-960x640");
      }
      if (tier === "expert" && id === "L01") {
        await area.scrollIntoViewIfNeeded(); await frame(page, "07-expert-L01-editor-390x844");
      }
      await edit(page, await fixture(id, false)); await grade(page, true, id, tier, false);
      await expect(page.locator("#result")).toHaveAttribute("data-state", "fail");
      await expect(page.locator("#detail")).not.toBeEmpty();
      await expect(page.locator("#xp")).toHaveText(`${before} XP`);
      if (tier === "standard" && id === "L01") {
        await page.locator("#result").scrollIntoViewIfNeeded(); await frame(page, "04-standard-L01-diagnostic-1152x648");
      }
      await edit(page, await fixture(id, true));
      await grade(page, false, id, tier, true);
      await expect(page.locator("#summary")).toContainText("nothing claimed");
      await expect(page.locator("#detail")).toContainText("Plan:");
      await expect(page.locator("#xp")).toHaveText(`${before} XP`);
      if (tier === "standard" && id === "L02") {
        await page.locator("#result").scrollIntoViewIfNeeded(); await frame(page, "05-standard-L02-plan-1152x648");
      }
      await grade(page, true, id, tier, true);
      await expect(page.locator("#summary")).toContainText(`+${reward} XP`);
      await expect(page.locator("#xp")).toHaveText(`${before + reward} XP`);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
      await page.locator("#back").click();
    }
    await bothRegionsClaimed(page);
    if (tier !== "standard") await frame(page, `${tier === "guided" ? "03" : "08"}-${tier}-claimed-${width}x${height}`);
    const raw = await exportSave(page), exported = JSON.parse(raw);
    expect(exported.version).toBe(3); expect(exported.unlockedChapter).toBe(1);
    expect(exported.completed).toEqual(["L01", "L02"]); expect(exported.xp).toBe(reward * 2);
    expect(exported.drafts[`L02:${tier}`]["main.tf"]).toContain("resource"); expect(exported.quiz).toMatchObject({ source: "skip" });
    if (tier !== "expert") expect(exported.hints[`L01:${tier}`].cursor).toMatch(/^[a-f0-9]{64}$/);
    await page.reload(); await bothRegionsClaimed(page);
    await page.locator("#l02").click();
    await expect(page.locator(".cm-content")).toContainText("resource");
    const other = tier === "expert" ? "standard" : "expert";
    await tierSelect.selectOption(other);
    await expect(page.locator("#level-number")).toContainText(`${other} tier`);
    if (other === "expert") await expect(page.locator(".cm-content")).toHaveText("");
    await tierSelect.selectOption(tier);
    await expect(page.locator("#level-number")).toContainText(`${tier} tier`);
    await expect(page.locator(".cm-content")).toContainText("resource");
    page.once("dialog", dialog => dialog.accept()); await page.locator("#restore").click();
    await page.evaluate(k => localStorage.removeItem(k), key); await page.reload(); await skipWelcome(page);
    await expect(page.locator("#l02")).toBeDisabled();
    const beforeImport = await readSave(page);
    await page.locator("#save-file").setInputFiles({ name: "wrong.json", mimeType: "application/json", buffer: Buffer.from('{"version":4}') });
    await expect(page.locator("#message")).toContainText(/version/i);
    expect(await readSave(page)).toEqual(beforeImport);
    await importSave(page, "charter.json", raw);
    await expect(page.locator("#xp")).toHaveText(`${reward * 2} XP`);
    expect(await readSave(page)).toEqual(exported); assertLocal();
  });
}

test("importing a v1 charter preserves its tier, XP and existing editor draft without unlocking a chapter", async ({ page, checker }) => {
  const local = await watchLocalPage(page, checker);
  const draft = "# Notes from my old Signpost Square survey.\n";
  const legacy = { version: 1, tier: "standard", xp: 15, completed: ["L01"], quiz: null, hints: {},
    drafts: { "L02:standard": draft } };
  await page.goto(checker); await importSave(page, "v1-charter.json", JSON.stringify(legacy));
  expect(await readSave(page)).toMatchObject({ version: 3, quiz: { source: "legacy" }, ledger: { L01: null }, tier: "standard", xp: 15, completed: ["L01"],
    unlockedChapter: 1, drafts: { "L02:standard": { "main.tf": draft } } });
  await expect(page.locator("#b01")).toBeDisabled(); await expect(page.locator("#district-2")).toBeDisabled();
  await page.locator("#l02").click(); await expect(page.locator(".cm-content")).toContainText(draft.trim()); local();
});

test("a stale receipt replays bought hints without charging twice", async ({ page, checker }) => {
  const local = await watchLocalPage(page, checker);
  await page.addInitScript(k => localStorage.setItem(k, JSON.stringify({
    version: 1, tier: "guided", xp: 10, completed: ["L01"], drafts: {}, quiz: null,
    hints: { "L01:guided": { layer: 2, remaining: 1, hint: "Already bought", xp_cost: 1, cursor: "0".repeat(64) } },
  })), key);
  await page.goto(checker);
  await expect(page.locator("#welcome")).toBeHidden(); await expect(page.locator("#l01")).toBeEnabled();
  expect(await readSave(page)).toMatchObject({ version: 3, quiz: { source: "legacy" }, ledger: { L01: null }, tier: "guided", xp: 10, completed: ["L01"], unlockedChapter: 1 });
  await page.locator("#l01").click();
  await expect(page.locator("#hint-text")).toContainText("Already bought");
  await page.locator("#hint").click();
  await expect(page.locator("#hint-text")).toContainText("3 / 3");
  await expect(page.locator("#xp")).toHaveText("9 XP");
  await expect(page.locator("#hint")).toBeDisabled(); local();
});

test("when storage is unavailable, the page still opens and explains how to keep progress", async ({ page, checker }) => {
  const local = await watchLocalPage(page, checker);
  await page.addInitScript(() => Object.defineProperty(window, "localStorage", {
    get() { throw new DOMException("Unavailable in this test context", "SecurityError"); },
  }));
  await page.goto(checker); await expect(page.locator("#storage")).toContainText("in memory only"); await skipWelcome(page);
  await page.locator("#l01").click(); await expect(page.getByRole("textbox", { name: "Terraform code" })).toBeVisible();
  const download = page.waitForEvent("download"); await page.locator("#export").click();
  expect((await download).suggestedFilename()).toBe("terraform-quest-save.json"); local();
});
