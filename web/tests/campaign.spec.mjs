import { expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { capture, edit, exportSave, importSave, readSave, results, root, test, watchLocalPage } from "./journey.mjs";

const chapters = [
  { name: "Foundations", tier: "guided", ids: ["L01", "L02", "B01"] },
  { name: "Wiring", tier: "standard", ids: ["L03", "L04", "B02"] },
  { name: "Scale", tier: "expert", ids: ["L05", "L06", "B03"] },
  { name: "State", tier: "guided", ids: ["L07", "L08", "B04"] },
  { name: "Production", tier: "standard", ids: ["L09", "L10", "B05"] },
];
const rewards = { guided: { level: 10, boss: 25 }, standard: { level: 15, boss: 37.5 }, expert: { level: 20, boss: 50 } };
const output = path.join(results, "w1b");
const desktop = { width: 1152, height: 648 }, phone = { width: 390, height: 844 };
const pin = (page, id) => page.locator("#" + id.toLowerCase());
const tierSelect = page => page.getByRole("combobox", { name: "Tier", exact: true });
const editor = page => page.getByRole("textbox", { name: "Terraform code" });
const questions = page => page.locator("#questions select");

async function frame(page, name, anchor) {
  if (anchor) {
    await expect(anchor).toBeVisible();
    await anchor.evaluate(el => el.scrollIntoView({ block: "center", behavior: "instant" }));
  }
  const { width, height } = page.viewportSize();
  await capture(page, output, `${name}-${width}x${height}`);
}

// Observe the request triggered by the actual control. No Playwright API client or mocked replies.
async function clickJSON(page, button, method, pathname, timeout = 20_000) {
  const [response] = await Promise.all([
    page.waitForResponse(r => r.request().method() === method && new URL(r.url()).pathname === pathname, { timeout }),
    button.click(),
  ]);
  const data = await response.json();
  expect(response.status(), `${method} ${pathname}: ${data.message ?? ""}`).toBe(200);
  return { data, body: method === "POST" ? response.request().postDataJSON() : undefined };
}

async function progress(page, earned) {
  await expect(page.locator("#xp")).toHaveText(`${earned.xp} XP`);
  const saved = await readSave(page);
  expect(saved).toMatchObject({ version: 2, xp: earned.xp, unlockedChapter: earned.chapter });
  expect(saved.completed.toSorted()).toEqual(earned.ids.toSorted());
}

async function district(page, chapter, cleared, unlocked) {
  for (const [i, id] of chapter.ids.entries()) {
    if (i <= cleared) await expect(pin(page, id)).toBeEnabled();
    else await expect(pin(page, id)).toBeDisabled();
  }
  for (let n = unlocked + 1; n <= chapters.length; n++) await expect(page.locator(`#district-${n}`)).toBeDisabled();
}

async function reloadQuest(page, id) {
  const url = page.url();
  expect(new URL(url).hash.toLowerCase()).toContain(id.toLowerCase());
  await page.reload(); await expect(page).toHaveURL(url);
}

async function showQuestions(page, view, blank = false) {
  await expect(page.locator("#phase-title")).toContainText(`Phase ${view.phase} of 3`);
  await expect(questions(page)).toHaveCount(view.questions.length);
  for (const [i, q] of view.questions.entries()) {
    expect(q).not.toHaveProperty("answer");
    await expect(page.locator("#questions")).toContainText(q.prompt);
    if (blank) await expect(questions(page).nth(i)).toHaveValue("");
  }
}

async function answer(page, id, tier, view, keys, pass = true) {
  const chosen = [...keys];
  if (!pass) chosen[0] = (chosen[0] + 1) % view.questions[0].choices.length;
  expect(chosen).toHaveLength(view.questions.length);
  for (const [i, choice] of chosen.entries()) {
    const select = questions(page).nth(i);
    await expect(select.locator(`option[value="${choice}"]`)).toContainText(view.questions[i].choices[choice]);
    await select.selectOption(String(choice));
  }
  const { body, data } = await clickJSON(page, page.locator("#send-answers"), "POST", `/v1/bosses/${id}/answers`);
  expect(body).toMatchObject({ phase: view.phase, tier, receipt: view.receipt, answers: chosen });
  expect(data.passed).toBe(pass);
  if (pass) {
    expect(data.phase).toBe(view.phase + 1); expect(data.receipt).toEqual(expect.any(String));
  } else {
    await expect(page.locator("#phase-feedback")).toContainText(data.message);
    await expect(page.locator("#phase-feedback p")).not.toBeEmpty();
    await expect(page.locator("#phase-feedback")).toBeVisible();
    await showQuestions(page, view); await expect(editor(page)).toHaveCount(0);
  }
  return data;
}

async function reachRepair(page, id, tier, initial, record, earned) {
  let first = initial;
  if (tier === "expert") {
    expect(first).not.toHaveProperty("log"); expect(first).not.toHaveProperty("receipt");
    await expect(questions(page)).toHaveCount(0);
    const evidence = await clickJSON(page, page.locator("#collect"), "POST", `/v1/bosses/${id}/evidence`);
    expect(evidence.body.tier).toBe(tier); first = evidence.data;
  }
  expect(first.phase).toBe(1); expect(first.log).toBeTruthy(); expect(first.receipt).toBeTruthy();
  await showQuestions(page, first, true);
  await expect(page.locator("#log")).toContainText(first.log.trim());
  if (id === "B01") {
    await frame(page, "01-guided-B01-phase1-evidence", page.locator("#phase-title"));
    await answer(page, id, tier, first, record.answers[1], false); await progress(page, earned);
  }
  let second = await answer(page, id, tier, first, record.answers[1]);
  await showQuestions(page, second, true); await progress(page, earned);
  if (id === "B01") {
    await questions(page).first().selectOption(String(record.answers[2][0]));
    await reloadQuest(page, id); await showQuestions(page, second);
    await expect(questions(page).first()).toHaveValue(String(record.answers[2][0]));
    for (let i = 1; i < second.questions.length; i++) await expect(questions(page).nth(i)).toHaveValue("");
    await answer(page, id, tier, second, record.answers[2], false); await progress(page, earned);
    await frame(page, "02-guided-B01-phase2-retry", page.locator("#phase-feedback"));
  }
  if (id === "B04") {
    const confirm = dialog => dialog.accept();
    page.on("dialog", confirm);
    try { await page.locator("#restart-boss").click(); await showQuestions(page, first); }
    finally { page.off("dialog", confirm); }
    for (const [i, choice] of record.answers[1].entries()) await expect(questions(page).nth(i)).toHaveValue(String(choice));
    await progress(page, earned);
    second = await answer(page, id, tier, first, record.answers[1]); await showQuestions(page, second, true);
  }
  const third = await answer(page, id, tier, second, record.answers[2]);
  await expect(editor(page)).toBeVisible(); await expect(page.locator("#phase-title")).toContainText("Phase 3 of 3");
  await progress(page, earned);
  return third;
}

async function enterFiles(page, files) {
  const sources = Object.entries(files).filter(([name]) => name.endsWith(".tf"));
  expect(sources.length).toBeGreaterThan(0);
  const tabs = page.locator("#file-select");
  if (sources.length > 1) {
    await expect(tabs).toBeVisible();
    expect(await tabs.locator("option").evaluateAll(opts => opts.map(o => o.value).sort()))
      .toEqual(sources.map(([name]) => name).sort());
  }
  for (const [name, text] of sources) {
    if (sources.length > 1) await tabs.selectOption(name);
    await edit(page, text);
  }
}

function assertFiles(actual, expected) {
  expect(Object.keys(actual).sort()).toEqual(Object.keys(expected).sort());
  const normalized = text => text.replaceAll("\r\n", "\n").trimEnd();
  for (const [name, text] of Object.entries(expected)) expect(normalized(actual[name]), name).toBe(normalized(text));
}

async function grade(page, id, tier, view, files, action, pass, grades) {
  const boss = id.startsWith("B"), route = boss ? `/v1/bosses/${id}/fix` : "/v1/submissions";
  const { body, data } = await clickJSON(page, page.locator("#" + action), "POST", route, 80_000);
  const last = data.stages.at(-1);
  const row = { id, tier, action, status: data.passed ? "pass" : "fail", stage: last.name, elapsed_s: data.elapsed_s };
  grades.push(row);
  await writeFile(path.join(output, "grades.json"), JSON.stringify(grades, null, 2) + "\n");
  console.log(`W1b ${id} ${tier} ${action}: ${row.status}; ${row.stage}; ${row.elapsed_s} s`);
  expect(body.tier).toBe(tier);
  if (boss) expect(body.receipt).toBe(view.receipt); else expect(body.level_id).toBe(id);
  assertFiles(body.files, files);
  expect(data.elapsed_s).toEqual(expect.any(Number)); expect(data.elapsed_s).toBeGreaterThanOrEqual(0);
  expect(data.passed, `${id}: ${last.name}: ${last.message}`).toBe(pass);
  expect(last).toMatchObject({ name: "checks", status: pass ? "pass" : "fail" });
  await expect(page.locator("#result")).toHaveAttribute("data-state", pass ? "pass" : "fail");
  await expect(page.locator("#summary")).not.toBeEmpty();
  if (!pass) {
    await expect(page.locator("#detail")).toContainText(last.message);
    await expect(page.locator("#grade-advice")).toContainText(/retry|restore/i);
  }
  if (action === "plan") await expect(page.locator("#summary")).toContainText(/preview|nothing claimed/i);
}

async function quest(page, id, tier, record, earned, grades) {
  const opened = await clickJSON(page, pin(page, id), "GET", `/v1/levels/${id}`);
  const boss = id.startsWith("B");
  expect(opened.data).toMatchObject({ id, tier, kind: boss ? "boss" : "level" });
  const view = boss ? await reachRepair(page, id, tier, opened.data, record, earned) : opened.data;
  await expect(editor(page)).toBeVisible();
  if (id === "B01") {
    const note = "# Field note: compare the tag map with the work order.";
    await edit(page, note); await reloadQuest(page, id); await expect(editor(page)).toContainText(note);
    await enterFiles(page, record.nonpassing);
    await grade(page, id, tier, view, record.nonpassing, "apply", false, grades); await progress(page, earned);
  }
  if (id === "B03") {
    const caller = page.locator("#readonly");
    await expect(caller).toContainText(view.readonly_files["main.tf"].trim());
    await expect(page.locator("#file-select")).toBeHidden();
    const disclosure = page.locator("details#readonly:not([open]) > summary, #readonly details:not([open]) > summary");
    if (await disclosure.count()) await disclosure.click();
    await frame(page, "06-expert-B03-readonly-callers", caller);
  }
  if (id === "L07") {
    const { data } = await clickJSON(page, page.locator("#read-state"), "GET", "/v1/levels/L07/state", 80_000);
    const state = page.locator("#state-output");
    await expect(state).toContainText(data.list); await expect(state).toContainText(data.show.trim());
    await frame(page, "07-guided-L07-fixture-state", state);
  }
  await enterFiles(page, record.files);
  if (id === "L08") {
    const lock = page.locator("#lock-answer");
    expect(record.files["lock-answer.txt"].trim()).toBe(String(record.lock));
    await expect(lock.locator(`option[value="${record.lock}"]`)).toContainText(view.lock_question.choices[record.lock]);
    await lock.selectOption(String(record.lock));
  }
  if (id === "L10") {
    await page.locator("#file-select").selectOption("main.tf"); await editor(page).press("ControlOrMeta+Home");
    await frame(page, "08-standard-L10-multifile-refactor", page.locator("#file-select"));
  }
  if (id === "B05") {
    // Neither file is re-entered: the actual /fix payload below proves both survived the reload.
    await reloadQuest(page, id); await expect(page.locator("#file-select")).toBeVisible();
  }
  if (id === "B01" || id === "L08") {
    if (boss) {
      await editor(page).press("ControlOrMeta+Home");
      await frame(page, "03-guided-B01-phase3-repair", page.locator("#phase-title"));
    }
    await grade(page, id, tier, view, record.files, "plan", true, grades); await progress(page, earned);
  }
  await grade(page, id, tier, view, record.files, "apply", true, grades);
  const reward = rewards[tier][boss ? "boss" : "level"];
  earned.xp += reward; earned.ids.push(id);
  if (boss) earned.chapter = Math.min(chapters.length, earned.chapter + 1);
  await expect(page.locator("#summary")).toContainText(`+${reward} XP`); await progress(page, earned);
  if (id === "B02") await frame(page, "05-standard-B02-crisis-cleared-37.5XP", page.locator("#summary"));
  await page.locator("#back").click();
}

async function atlasFrames(page) {
  await page.locator("#atlas-toggle").click();
  const nav = page.getByRole("navigation", { name: "Empire districts" });
  await expect(nav.getByRole("button")).toHaveCount(chapters.length);
  await expect(pin(page, "B05")).toBeHidden();
  const cards = chapters.map(({ name }) => nav.getByRole("button", { name: new RegExp(`\\b${name}\\b`, "i") }));
  for (const [size, shot] of [[desktop, "09"], [phone, "10"]]) {
    await page.setViewportSize(size); await page.evaluate(() => window.scrollTo(0, 0));
    for (const card of cards) await expect(card).toBeVisible();
    const boxes = await Promise.all(cards.map(card => card.boundingBox()));
    const top = Math.min(...boxes.map(b => b.y)), bottom = Math.max(...boxes.map(b => b.y + b.height));
    if (bottom > size.height) await page.evaluate(y => window.scrollTo({ top: y, behavior: "instant" }), (top + bottom - size.height) / 2);
    for (const card of cards) {
      const box = await card.boundingBox();
      expect(box.x).toBeGreaterThanOrEqual(-1); expect(box.y).toBeGreaterThanOrEqual(-1);
      expect(box.x + box.width).toBeLessThanOrEqual(size.width + 1); expect(box.y + box.height).toBeLessThanOrEqual(size.height + 1);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
    await frame(page, `${shot}-standard-full-five-chapter-atlas`);
  }
}

test.describe.configure({ mode: "serial", retries: 0 });
test("fresh five-chapter campaign: Guided → Standard → Expert → Guided → Standard; 15 real claims", async ({ page, context, browser, checker }) => {
  test.setTimeout(30 * 60_000);
  const records = JSON.parse(execFileSync(path.join(root, ".tools", "python", "python.exe"),
    ["-I", path.join(root, "web", "tests", "campaign_fixtures.py")], { encoding: "utf8", windowsHide: true }));
  expect(Object.keys(records).sort()).toEqual(chapters.flatMap(c => c.ids).sort());
  const grades = [], earned = { xp: 0, ids: [], chapter: 1 };
  expect(await context.storageState()).toEqual({ cookies: [], origins: [] });
  const assertLocal = await watchLocalPage(page, checker);
  await mkdir(output, { recursive: true }); await page.setViewportSize(desktop); await page.goto(checker);
  await expect(page.locator("#xp")).toHaveText("0 XP");
  for (const [index, chapter] of chapters.entries()) {
    if (index) await page.locator(`#district-${index + 1}`).click();
    await district(page, chapter, 0, earned.chapter);
    await tierSelect(page).selectOption(chapter.tier);
    for (const [i, id] of chapter.ids.entries()) {
      await test.step(`Chapter ${index + 1} · ${id} · ${chapter.tier}`, async () => {
        await quest(page, id, chapter.tier, records[id], earned, grades);
        await district(page, chapter, i + 1, earned.chapter);
        if (i === 2 && index + 1 < chapters.length) await expect(page.locator(`#district-${index + 2}`)).toBeEnabled();
        if (id === "B01") await frame(page, "04-guided-foundations-boss-cleared", pin(page, id));
      });
    }
  }
  expect(grades.filter(g => g.action === "apply" && g.status === "pass").map(g => g.id)).toEqual(chapters.flatMap(c => c.ids));
  expect(earned.xp).toBe(315); await atlasFrames(page); assertLocal();

  const raw = await exportSave(page), exported = JSON.parse(raw);
  expect(exported).toEqual(await readSave(page));
  const other = await browser.newContext({ viewport: desktop });
  try {
    const restored = await other.newPage(), assertImportLocal = await watchLocalPage(restored, checker);
    await restored.goto(checker); await expect(pin(restored, "L02")).toBeDisabled();
    await importSave(restored, "campaign-v2.json", raw); await progress(restored, earned);
    expect(await readSave(restored)).toEqual(exported); assertImportLocal();
  } finally { await other.close(); }
});
