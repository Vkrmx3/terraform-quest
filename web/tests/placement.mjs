import { expect } from "@playwright/test";
import { observeJSON, readSave, referenceFixtures, w1cFrame } from "./journey.mjs";
import { activate, announced, choose, navigate } from "./keyboard.mjs";
import { swatches } from "./accessibility.mjs";

export async function placement(page, hits, { questionFrame, resultFrame } = {}) {
  const tier = hits ? "expert" : "guided", district = hits ? 3 : 1;
  const welcome = page.locator("#welcome"), select = page.locator("select#quiz-choice");
  await expect(welcome).toBeVisible();
  for (const id of ["quiz-start", "quiz-skip"]) await expect(welcome.locator(`button#${id}`)).toBeEnabled();
  let { data: sheet } = await announced(page, "#quiz-heading", () =>
    observeJSON(page, () => activate(page, "#quiz-start"), "POST", "/v1/placement/start"));
  const ids = new Set(), receipts = new Set(), bank = referenceFixtures().placement;
  for (let number = 1; number <= 6; number++) {
    expect(sheet).toMatchObject({ number, total: 6, receipt: expect.any(String) });
    expect(sheet.receipt.length).toBeGreaterThan(0); expect(receipts.has(sheet.receipt)).toBe(false); receipts.add(sheet.receipt);
    const q = sheet.question;
    expect(Object.keys(q).sort()).toEqual(["choices", "id", "prompt"]);
    expect(ids.has(q.id)).toBe(false); ids.add(q.id);
    await expect(page.locator("#screen")).toContainText(q.prompt);
    expect(bank[q.id].band).toBe(number === 1 ? "standard" : hits ? "hard" : "easy");
    // The checker shuffles the public choices. Resolve answer text against this response only, outside the page.
    const correct = q.choices.indexOf(bank[q.id].text);
    expect(correct).toBeGreaterThanOrEqual(0);
    const choice = hits ? correct : (correct + 1) % q.choices.length;
    for (const [i, text] of q.choices.entries()) await expect(select.locator(`option[value="${i}"]`)).toHaveText(text);
    await choose(page, select, choice);
    if (number === 1 && questionFrame) {
      await swatches(page, "Quiz prompt, chosen answer and controls", "#quiz-heading,#quiz-choice,#choice-note,#quiz-submit");
      await swatches(page, "Quiz select boundary", "#quiz-choice", "boundary");
      await w1cFrame(page, questionFrame);
    }
    const { data: next, body } = await announced(page, number === 6 ? "#quiz-result" : "#quiz-heading", () =>
      observeJSON(page, () => activate(page, "#quiz-submit"), "POST", "/v1/placement/answer"));
    expect(body).toEqual({ receipt: sheet.receipt, choice }); sheet = next;
  }
  expect(sheet.result).toMatchObject({ recommended_tier: tier, intended_chapter: district });
  const result = page.locator("#quiz-result");
  await expect(result).toBeVisible(); await expect(result).toContainText(new RegExp(tier, "i"));
  if (resultFrame) await w1cFrame(page, resultFrame);
  await navigate(page, "#enter-map");
  await expect(page.locator("#tier")).toHaveValue(tier);
  await expect(page.locator(`#district-${district}`)).toHaveAttribute("aria-current", "location");
  expect((await readSave(page)).quiz).toEqual({ source: "quiz", ...sheet.result });
}
