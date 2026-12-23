import { expect } from "@playwright/test";
import { key, readSave, test, watchLocalPage } from "./journey.mjs";
import { navigate } from "./keyboard.mjs";
import { placement } from "./placement.mjs";

test("six real hits recommend Expert in District 3; a lower retake preserves access without inventing claims", async ({ page, checker }) => {
  const local = await watchLocalPage(page, checker);
  await page.setViewportSize({ width: 1152, height: 648 }); await page.goto(checker);
  await placement(page, true, { resultFrame: "02-expert-placement-result" });
  const noClaims = { version: 4, xp: 0, completed: [], ledger: {}, trials: {}, unlockedChapter: 3 };
  expect(await readSave(page)).toMatchObject({ ...noClaims, tier: "expert" });
  await expect(page.locator("#l05")).toBeEnabled(); await expect(page.locator("#l06")).toBeDisabled();
  for (const [district, first, second] of [[1, "l01", "l02"], [2, "l03", "l04"]]) {
    await navigate(page, `#district-${district}`);
    await expect(page.locator(`#${first}`)).toBeEnabled(); await expect(page.locator(`#${second}`)).toBeDisabled();
  }
  await expect(page.locator("#district-4")).toBeDisabled(); await expect(page.locator("#menu-ending")).toBeHidden();
  await navigate(page, "#menu-quiz"); await placement(page, false);
  expect(await readSave(page)).toMatchObject({ ...noClaims, tier: "guided" });
  await navigate(page, "#district-3"); await expect(page.locator("#l05")).toBeEnabled();
  await page.reload(); await expect(page.locator("#welcome")).toBeHidden(); await expect(page.locator("#district-3")).toBeEnabled();
  expect(await readSave(page)).toMatchObject(noClaims); local();
});

test("existing v2 opens map, keeps spent half-XP balance, drafts, hints and partial crisis; journal does not guess legacy awards", async ({ page, checker }) => {
  const local = await watchLocalPage(page, checker);
  const legacy = { version: 2, tier: "expert", xp: 85.5, completed: ["L01", "L02", "B01", "L03", "L04"], unlockedChapter: 2,
    drafts: { "L02:standard": { "main.tf": "# My earlier road notes.\n" }, "B02:standard": { "main.tf": "# Repair still in progress.\n" } },
    hints: { "L02:standard": { hint: "Old paid hint", cursor: "1".repeat(64), layer: 2, remaining: 1, xp_cost: 1 } },
    bosses: { "B02:standard": { phase: 2, choices: { 1: [1, 0], 2: [null, 1] }, receipts: { 1: "prior-server-first", 2: "prior-server-second" } } },
    quiz: null };
  await page.addInitScript(({ k, text }) => { if (!localStorage.getItem(k)) localStorage.setItem(k, text); }, { k: key, text: JSON.stringify(legacy) });
  await page.goto(checker); await expect(page.locator("#district-2")).toHaveAttribute("aria-current", "location");
  await expect(page.locator("#b02")).toBeEnabled(); await expect(page.locator("#welcome")).toBeHidden();
  await expect(page.locator("#xp")).toHaveText("85.5 XP");
  const migrated = await readSave(page);
  expect(migrated).toMatchObject({ ...legacy, version: 4, quiz: { source: "legacy" }, trials: {},
    ledger: Object.fromEntries(legacy.completed.map(id => [id, { tier: null, xp: null, verified: "terraform" }])) });
  for (const field of ["completed", "drafts", "hints", "bosses"]) expect(migrated[field]).toEqual(legacy[field]);
  await navigate(page, "#menu-journal");
  const rows = page.locator("#journal").getByRole("listitem"); await expect(rows).toHaveCount(5);
  for (const row of await rows.all()) {
    await expect(row).toContainText(/not recorded/i);
    await expect(row).not.toContainText(/\b(?:expert|standard|guided)\b|\+\d+(?:\.\d+)? XP/i);
  }
  await page.reload(); await expect(page.locator("#b02")).toBeEnabled(); expect(await readSave(page)).toEqual(migrated);
  const raw = JSON.stringify(migrated);
  await page.locator("#save-file").setInputFiles({ name: "too-large.json", mimeType: "application/json",
    buffer: Buffer.from(raw + " ".repeat(200_001 - Buffer.byteLength(raw))) });
  await expect(page.locator("#message")).toContainText(/200 KB/i); expect(await readSave(page)).toEqual(migrated); local();
});
