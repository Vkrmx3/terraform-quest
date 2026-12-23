import { expect } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { capture, evidenceRow, observeJSON, readSave, referenceFixtures, results, test, watchLocalPage, w1cFrame } from "./journey.mjs";
import { activate, announced, choose, keyboardExport, keyboardImport, navigate, screenFocus, tabTo, typeBlueprint } from "./keyboard.mjs";
import { checkMotion, reflows, swatches } from "./accessibility.mjs";
import { placement } from "./placement.mjs";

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
const trials = ["L02", "L03", "L06", "L07", "L09"];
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

const keyJSON = (page, button, method, pathname, timeout) =>
  observeJSON(page, () => activate(page, button), method, pathname, { timeout });

async function progress(page, earned) {
  await expect(page.locator("#xp")).toHaveText(`${earned.xp} XP`);
  const saved = await readSave(page);
  expect(saved).toMatchObject({ version: 4, xp: earned.xp, unlockedChapter: earned.chapter });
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
    await choose(page, select, choice);
  }
  const { body, data } = await announced(page, pass ? "#phase-title" : "#phase-feedback", () =>
    keyJSON(page, "#send-answers", "POST", `/v1/bosses/${id}/answers`));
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
    const evidence = await announced(page, "#phase-title", () => keyJSON(page, "#collect", "POST", `/v1/bosses/${id}/evidence`));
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
    await choose(page, questions(page).first(), record.answers[2][0]);
    await reloadQuest(page, id); await showQuestions(page, second);
    await expect(questions(page).first()).toHaveValue(String(record.answers[2][0]));
    for (let i = 1; i < second.questions.length; i++) await expect(questions(page).nth(i)).toHaveValue("");
    await answer(page, id, tier, second, record.answers[2], false); await progress(page, earned);
    await frame(page, "02-guided-B01-phase2-retry", page.locator("#phase-feedback"));
  }
  if (id === "B04") {
    const confirm = dialog => dialog.accept();
    page.on("dialog", confirm);
    try { await navigate(page, "#restart-boss", "#phase-title"); await showQuestions(page, first); }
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
    if (sources.length > 1) await choose(page, tabs, name);
    await typeBlueprint(page, text);
  }
}

function assertFiles(actual, expected) {
  expect(Object.keys(actual).sort()).toEqual(Object.keys(expected).sort());
  const normalized = text => text.replaceAll("\r\n", "\n").trimEnd();
  for (const [name, text] of Object.entries(expected)) expect(normalized(actual[name]), name).toBe(normalized(text));
}

async function grade(page, id, tier, view, files, action, pass, grades, trial = false) {
  const boss = id.startsWith("B"), route = trial ? `/v1/trials/${id}/submissions` : boss ? `/v1/bosses/${id}/fix` : "/v1/submissions";
  const { body, data } = await announced(page, id === "B05" && pass && action === "apply" ? "#ending" : "#result", () =>
    observeJSON(page, async () => {
      await activate(page, "#" + action);
      if (id === "L01") {
        await expect(page.locator("#result")).toHaveAttribute("data-state", "busy"); await checkMotion(page, "busy real L01 Apply");
      }
    }, "POST", route, { timeout: 80_000, grade: { id, tier, action, trial } }));
  const last = data.stages.at(-1);
  const row = { id, tier, action, trial, status: data.passed ? "pass" : "fail", stage: last.name, elapsed_s: data.elapsed_s };
  grades.push(row);
  await writeFile(path.join(output, "grades.json"), JSON.stringify(grades, null, 2) + "\n");
  expect(body.tier).toBe(tier);
  if (boss) expect(body.receipt).toBe(view.receipt); else if (!trial) expect(body.level_id).toBe(id);
  assertFiles(body.files, files);
  expect(data.elapsed_s).toEqual(expect.any(Number)); expect(data.elapsed_s).toBeGreaterThanOrEqual(0);
  expect(data.passed, `${id}: ${last.name}: ${last.message}`).toBe(pass);
  expect(last).toMatchObject({ name: "checks", status: pass ? "pass" : "fail" });
  await expect(page.locator("#result")).toHaveAttribute("data-state", pass ? "pass" : "fail");
  await expect(page.locator("#summary")).not.toBeEmpty();
  if (!pass) {
    await expect(page.locator("#detail")).toContainText(last.message);
    if (boss) await expect(page.locator("#grade-advice")).toContainText(/retry|restore/i);
  }
  if (action === "plan") await expect(page.locator("#summary")).toContainText(/preview|nothing claimed/i);
  await expect(page.locator("#announce")).toContainText(await page.locator("#summary").innerText());
}

async function quest(page, id, tier, record, earned, grades) {
  const boss = id.startsWith("B");
  const opened = await announced(page, boss ? "#phase-title" : screenFocus, () => keyJSON(page, pin(page, id), "GET", `/v1/levels/${id}`));
  expect(opened.data).toMatchObject({ id, tier, kind: boss ? "boss" : "level" });
  const view = boss ? await reachRepair(page, id, tier, opened.data, record, earned) : opened.data;
  await expect(editor(page)).toBeVisible();
  if (id === "B01") {
    const note = "# Field note: compare the tag map with the work order.";
    await typeBlueprint(page, note); await reloadQuest(page, id); await expect(editor(page)).toContainText(note);
    await enterFiles(page, record.nonpassing);
    await grade(page, id, tier, view, record.nonpassing, "apply", false, grades); await progress(page, earned);
  }
  if (id === "B03") {
    const caller = page.locator("#readonly");
    await expect(caller).toContainText(view.readonly_files["main.tf"].trim());
    await expect(page.locator("#file-select")).toBeHidden();
    const disclosure = page.locator("details#readonly:not([open]) > summary, #readonly details:not([open]) > summary");
    if (await disclosure.count()) await activate(page, disclosure);
    await frame(page, "06-expert-B03-readonly-callers", caller);
  }
  if (id === "L07") {
    const { data } = await keyJSON(page, "#read-state", "GET", "/v1/levels/L07/state", 80_000);
    const state = page.locator("#state-output");
    await expect(state).toContainText(data.list); await expect(state).toContainText(data.show.trim());
    await frame(page, "07-guided-L07-fixture-state", state);
  }
  if (id === "L01") {
    await expect(page.locator(".cm-line span").first()).toBeVisible();
    await swatches(page, "CodeMirror starter text and syntax tokens", ".cm-content, .cm-line, .cm-line span");
    await swatches(page, "CodeMirror line numbers", ".cm-lineNumbers .cm-gutterElement");
    await swatches(page, "Plan control boundary", "#plan", "boundary");
    await swatches(page, "Apply control boundary", "#apply", "boundary");
  }
  if (id === "L02") {
    await keyJSON(page, "#hint", "POST", "/v1/hints/L02");
    earned.xp -= 1; await progress(page, earned);
  }
  await enterFiles(page, record.files);
  if (id === "L01") {
    await tabTo(page, "#plan"); await tabTo(page, editor(page), true);
    await page.keyboard.press("Tab"); await expect(page.locator("#plan")).toBeFocused();
    await swatches(page, "Keyboard focus ring on Plan", "#plan", "focus");
    await w1cFrame(page, "10-guided-keyboard-focus");
  }
  if (id === "L08") {
    const lock = page.locator("#lock-answer");
    expect(record.files["lock-answer.txt"].trim()).toBe(String(record.lock));
    await expect(lock.locator(`option[value="${record.lock}"]`)).toContainText(view.lock_question.choices[record.lock]);
    await choose(page, lock, record.lock);
  }
  if (id === "L10") {
    await choose(page, "#file-select", "main.tf"); await tabTo(page, editor(page)); await page.keyboard.press("Control+Home");
    await frame(page, "08-standard-L10-multifile-refactor", page.locator("#file-select"));
  }
  if (id === "B05") {
    // Neither file is re-entered: the actual /fix payload below proves both survived the reload.
    await reloadQuest(page, id); await expect(page.locator("#file-select")).toBeVisible();
  }
  if (id === "B01" || id === "L08") {
    if (boss) {
      await tabTo(page, editor(page)); await page.keyboard.press("Control+Home");
      await frame(page, "03-guided-B01-phase3-repair", page.locator("#phase-title"));
    }
    await grade(page, id, tier, view, record.files, "plan", true, grades); await progress(page, earned);
  }
  await grade(page, id, tier, view, record.files, "apply", true, grades);
  const reward = rewards[tier][boss ? "boss" : "level"];
  earned.xp += reward; earned.ids.push(id);
  if (boss) earned.chapter = Math.min(chapters.length, earned.chapter + 1);
  await expect(page.locator("#summary")).toContainText(`+${reward} XP`); await progress(page, earned);
  expect((await readSave(page)).ledger[id]).toEqual({ tier, xp: reward, verified: "terraform" });
  if (id === "L01") await swatches(page, "Passing checker summary and detail", "#result :is(#summary,#detail)");
  if (id === "B02") await frame(page, "05-standard-B02-crisis-cleared-37.5XP", page.locator("#summary"));
  if (id === "B05") {
    const ending = page.locator("#ending");
    await expect(ending).toBeFocused(); await expect(ending).toContainText("15 / 15"); await expect(ending).toContainText(`${earned.xp} XP`);
    await expect(ending).toContainText(/nothing was deployed/i); await expect(ending).toContainText(/nothing cost money/i);
    await expect(ending).toContainText(/1\s*hints? requested/i);
    for (const [t, n] of [["guided", 7], ["standard", 6], ["expert", 3]]) await expect(ending).toContainText(new RegExp(`${t}\\s+${n}`, "i"));
    await swatches(page, "Closing balance, tier mix and actions", "#ending .tallies p,#tier-mix,#ending-journal,#harder");
    await w1cFrame(page, "06-standard-ending");
  }
  await navigate(page, "#back"); await expect(page.locator(`#district-${Math.floor(earned.ids.indexOf(id) / 3) + 1}`)).toHaveAttribute("aria-current", "location");
}

async function trialJourney(page, record, earned, grades) {
  const tier = "guided", id = "L02", before = await readSave(page);
  const { data: trial } = await announced(page, screenFocus, () => keyJSON(page, "#trial-l02", "GET", "/v1/trials/L02"));
  expect(trial).toMatchObject({ id, tier, kind: "trial" });
  await expect(page.locator("#title")).toHaveText(trial.title); await expect(page.locator("#goal")).toHaveText(trial.goal);
  await expect(page.locator("#level-number")).toContainText(/optional.*harder/i);
  await expect(page.locator("#plan")).toBeEnabled(); await expect(page.locator("#apply")).toBeEnabled();
  await w1cFrame(page, "05-guided-veteran-trial-L02");
  for (const [name, pass] of [["bad", false], ["solution", true]]) {
    const files = { "main.tf": record.trial[name] };
    await enterFiles(page, files); await grade(page, id, tier, trial, files, "apply", pass, grades, true);
    if (pass) {
      earned.xp += 5; await expect(page.locator("#summary")).toContainText("+5 XP");
    } else await swatches(page, "Failed checker diagnostic", "#result :is(#summary,#detail)");
    await progress(page, earned);
    const saved = await readSave(page);
    expect(saved.completed).toEqual(before.completed); expect(saved.ledger).toEqual(before.ledger);
    expect(saved.drafts["L02:guided"]).toEqual(before.drafts["L02:guided"]);
    expect(saved.drafts["trial:L02:guided"]["main.tf"].trimEnd()).toBe(files["main.tf"].replaceAll("\r\n", "\n").trimEnd());
    expect(saved.trials).toEqual(pass ? { L02: { tier, xp: 5, verified: "terraform" } } : before.trials);
  }
  await navigate(page, "#back"); await choose(page, "#tier", "expert");
  await expect(page.locator("#trial-l02")).toContainText(/clear/i);
  await navigate(page, "#trial-l02"); await expect(page.locator("#level-number")).toContainText("expert tier");
  await expect(editor(page)).toHaveText("");
  expect((await readSave(page)).trials).toEqual({ L02: { tier, xp: 5, verified: "terraform" } }); await progress(page, earned);
  await navigate(page, "#back"); await choose(page, "#tier", tier);
}

async function bookJourney(page, records) {
  await navigate(page, "#menu-book");
  const book = page.locator("#spellbook");
  await expect(book).toContainText(records.L01.card);
  const known = book.locator("a[data-level='L01'],button[data-level='L01']");
  await expect(known).toBeVisible();
  const locked = book.locator("article").filter({ has: page.getByRole("heading", { name: records.L02.concepts.join(" · "), exact: true }) });
  await expect(locked).toHaveText(records.L02.concepts.join(" · "));
  await expect(locked.locator("a,button")).toHaveCount(0); await expect(book).not.toContainText(records.L02.card);
  await swatches(page, "Known and locked spellbook entries and links", "#spellbook article :is(h2,p,a)");
  await w1cFrame(page, "03-guided-spellbook");
  await navigate(page, known); await expect(page.locator("#level-number")).toContainText("L01");
  await navigate(page, "#back");
}

async function journalEvidence(page, records) {
  const before = await readSave(page);
  await navigate(page, "#menu-journal");
  const journal = page.locator("#journal"), rows = journal.getByRole("listitem");
  await expect(rows).toHaveCount(before.completed.length + Object.keys(before.trials).length);
  const level = rows.filter({ has: page.getByRole("heading", { name: records.L02.title, exact: true }) });
  await expect(level).toContainText(/guided.*\+10 XP.*hints requested:\s*1/i);
  const crisis = rows.filter({ has: page.getByRole("heading", { name: records.B02.title, exact: true }) });
  await expect(crisis).toContainText(/standard.*\+37\.5 XP.*hints requested:\s*0/i);
  await expect(rows.filter({ hasText: /veteran trial/i })).toContainText(/guided.*\+5 XP/i);
  await expect(journal.locator("input,textarea,select,[contenteditable=true]")).toHaveCount(0);
  await swatches(page, "Journal awards and captions", "#journal li :is(small,p)");
  await w1cFrame(page, "04-standard-field-journal");
  expect(await readSave(page)).toEqual(before); await navigate(page, "#menu-map");
}

async function atlasFrames(page, complete) {
  await navigate(page, "#atlas-toggle");
  const nav = page.getByRole("navigation", { name: "Empire districts" });
  await expect(nav.getByRole("button")).toHaveCount(chapters.length);
  await expect(pin(page, "B05")).toBeHidden();
  const cards = chapters.map(({ name }) => nav.getByRole("button", { name: new RegExp(`\\b${name}\\b`, "i") }));
  for (const [size, shot, old] of [[desktop, "07", "09"], [{ width: 960, height: 640 }, "08"], [phone, "09", "10"]]) {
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
    await reflows(page);
    for (const [i, card] of cards.entries()) {
      await expect(card).toContainText(complete || i < 2 ? /crisis cleared/i : i === 2 ? "0 / 2 regions" : "In fog");
      if (complete || i < 3) await expect(card).toBeEnabled(); else await expect(card).toBeDisabled();
    }
    if (size.width > 700) {
      const visited = await nav.evaluate(el => {
        const route = el.querySelector(".sailing-route"), land = [...el.querySelectorAll(".coast")];
        const chart = route.getScreenCTM(), intoIsland = land.map(coast => coast.getScreenCTM().inverse());
        const order = [];
        for (let d = 0, end = route.getTotalLength(); d <= end; d += 3) {
          const point = route.getPointAtLength(d).matrixTransform(chart);
          const i = land.findIndex((coast, n) => coast.isPointInFill(point.matrixTransform(intoIsland[n])));
          if (i !== -1 && order.at(-1) !== i) order.push(i);
        }
        return order;
      });
      expect(visited, "The drawn sailing route must visit the islands in curriculum order").toEqual([0, 1, 2, 3, 4]);
    } else {
      expect(boxes.every((b, i) => !i || b.y >= boxes[i - 1].y + boxes[i - 1].height)).toBe(true);
    }
    const islands = await nav.locator(".province").evaluateAll(provinces => provinces.map(p => {
      const land = p.querySelector(".coast").getBoundingClientRect(), button = p.querySelector("button").getBoundingClientRect();
      const overlap = Math.max(0, Math.min(land.right, button.right) - Math.max(land.left, button.left)) *
        Math.max(0, Math.min(land.bottom, button.bottom) - Math.max(land.top, button.top));
      return overlap / (land.width * land.height);
    }));
    expect(islands).toHaveLength(5); expect(islands.every(r => r > 0 && r < 0.75)).toBe(true);
    await evidenceRow("accessibility.jsonl", { state: complete ? "complete atlas" : "partially claimed atlas", size, fractionOfCoastBoundingBoxBehindButton: islands });
    if (!complete) await w1cFrame(page, `${shot}-standard-five-district-atlas`);
    else if (old) await frame(page, `${old}-standard-full-five-chapter-atlas`);
  }
  if (!complete) { await page.setViewportSize(desktop); await navigate(page, "#atlas-toggle"); }
}

test.describe.configure({ mode: "serial", retries: 0 });
test("keyboard campaign: real six-miss placement, 15 claims and five crises, trial fail/pass, ending and portable charter", async ({ page, context, browser, checker }) => {
  test.setTimeout(30 * 60_000);
  test.info().annotations.push({ type: "Input scope", description: "All application controls use the real keyboard. The harness reloads to test persistence, frames screenshots and handles browser dialogs/native file selection." });
  const records = referenceFixtures().levels;
  expect(Object.keys(records).sort()).toEqual(chapters.flatMap(c => c.ids).sort());
  const grades = [], earned = { xp: 0, ids: [], chapter: 1 };
  expect(await context.storageState()).toEqual({ cookies: [], origins: [] });
  const assertLocal = await watchLocalPage(page, checker);
  await mkdir(output, { recursive: true }); await page.setViewportSize(desktop); await page.goto(checker);
  await expect(page.locator("html")).toHaveAttribute("lang", /^en(?:-|$)/i);
  for (const role of ["banner", "main", "contentinfo"]) await expect(page.getByRole(role)).toHaveCount(1);
  await placement(page, false, { questionFrame: "01-guided-placement-quiz" });
  for (const id of ["menu-map", "menu-book", "menu-journal", "menu-quiz"]) await expect(page.locator(`button#${id}`)).toBeEnabled();
  await expect(page.locator("#menu-ending")).toBeHidden();
  await expect(page.locator("#xp")).toHaveText("0 XP");
  await swatches(page, "Fogged map pin labels", "#l02 :is(b,small)");
  await swatches(page, "Fogged district status including gradient stops", "#district-2 :is(small,b,strong)");
  await swatches(page, "Tier and XP labels", "#tier,#xp");
  await swatches(page, "Map primary and secondary button text", "#orders,#atlas-toggle");
  await swatches(page, "Tier select boundary", "#tier", "boundary");
  await navigate(page, "#atlas-toggle");
  const atlas = page.getByRole("navigation", { name: "Empire districts" });
  await expect(atlas.locator(".sailing-route")).toBeVisible(); await expect(atlas.locator(".island-art.mist")).toHaveCount(4);
  await expect(atlas.locator("button:disabled")).toHaveCount(4);
  await swatches(page, "Full atlas in-fog district status", "#district-2 strong");
  await navigate(page, "#district-1");
  for (const [index, chapter] of chapters.entries()) {
    if (index) await navigate(page, `#district-${index + 1}`);
    await district(page, chapter, 0, earned.chapter);
    await choose(page, tierSelect(page), chapter.tier);
    for (const [i, id] of chapter.ids.entries()) {
      await test.step(`Chapter ${index + 1} · ${id} · ${chapter.tier}`, async () => {
        if (trials.includes(id)) await expect(page.locator(`#trial-${id.toLowerCase()}:enabled:visible`)).toHaveCount(0);
        if (id === "B05") await expect(page.locator("#menu-ending")).toBeHidden();
        await quest(page, id, chapter.tier, records[id], earned, grades);
        await district(page, chapter, i + 1, earned.chapter);
        if (trials.includes(id)) await expect(page.locator(`#trial-${id.toLowerCase()}`)).toBeEnabled();
        if (id === "L01") {
          await checkMotion(page, "claimed map"); await swatches(page, "Claimed map status", "#l01 :is(b,small)");
          await bookJourney(page, records);
        }
        if (id === "L02") await trialJourney(page, records.L02, earned, grades);
        if (id === "B02") { await journalEvidence(page, records); await atlasFrames(page, false); }
        if (i === 2 && index + 1 < chapters.length) await expect(page.locator(`#district-${index + 2}`)).toBeEnabled();
        if (id === "B01") await frame(page, "04-guided-foundations-boss-cleared", pin(page, id));
      });
    }
  }
  expect(grades.filter(g => !g.trial && g.action === "apply" && g.status === "pass").map(g => g.id)).toEqual(chapters.flatMap(c => c.ids));
  const end = await readSave(page);
  expect(Object.values(end.ledger).reduce((sum, a) => sum + a.xp, 0)).toBe(315);
  expect(earned.xp).toBe(319); // 315 first claims + 5 optional trial - 1 requested hint.
  await atlasFrames(page, true);

  await navigate(page, "#menu-ending", "#ending"); await navigate(page, "#ending-journal");
  await expect(page.locator("#journal").getByRole("listitem")).toHaveCount(16);
  await navigate(page, "#menu-ending", "#ending"); await navigate(page, "#harder");
  await expect(tierSelect(page)).toHaveValue("expert"); await progress(page, earned);
  const raw = await keyboardExport(page), exported = JSON.parse(raw);
  expect(exported).toEqual({ ...end, tier: "expert" });
  expect(exported).toEqual(await readSave(page));
  assertLocal();
  const other = await browser.newContext({ viewport: desktop });
  try {
    const restored = await other.newPage(), assertImportLocal = await watchLocalPage(restored, checker);
    await restored.goto(checker); await navigate(restored, "#quiz-skip");
    await expect(pin(restored, "L02")).toBeDisabled();
    await keyboardImport(restored, "earned-campaign-v3.json", raw); await progress(restored, earned);
    expect(await readSave(restored)).toEqual(exported); assertImportLocal();
  } finally { await other.close(); }
});
