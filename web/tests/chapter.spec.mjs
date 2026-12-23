import { test as base, expect } from "@playwright/test";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdir, readFile } from "node:fs/promises";
import path from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";
import { setTimeout as sleep } from "node:timers/promises";

const root = fileURLToPath(new URL("../../", import.meta.url));
const frames = path.join(root, "web", "test-results", "frames");
const key = "terraform-quest.empire.v1";
const test = base.extend({
  checker: [async ({}, use) => {
    const server = spawn(path.join(root, ".tools", "python", "python.exe"), ["-I", path.join(root, "web", "tests", "serve.py")], {
      cwd: root, windowsHide: true, stdio: ["pipe", "pipe", "pipe"],
    });
    const lines = createInterface({ input: server.stdout });
    const closed = once(server, "close"); let err = "";
    server.stderr.on("data", chunk => { err = (err + chunk).slice(-1800); });
    try {
      const announced = once(lines, "line", { signal: AbortSignal.timeout(60_000) });
      const url = await Promise.race([announced.then(([l]) => /^QUEST_URL (http:\/\/127\.0\.0\.1:\d+)$/.exec(l)?.[1]),
        closed.then(() => { throw Error("Checker exited: " + err); })]);
      if (!url) throw Error("The test checker did not announce its own socket.");
      await expect.poll(async () => {
        try { return (await (await fetch(url + "/health", { signal: AbortSignal.timeout(3000) })).json()).runner; }
        catch { return ""; }
      }, { timeout: 60_000, message: "Real loopback checker readiness" }).toBe("ready");
      await mkdir(frames, { recursive: true }); await use(url);
    } finally {
      server.stdin.end();
      const exited = await Promise.race([closed.then(() => true), sleep(70_000, false, { ref: false })]);
      if (!exited) { server.kill(); await closed; }
      lines.close();
    }
  }, { scope: "worker", timeout: 160_000 }],
});

const cases = {
  L01: ["storehouse", "misspelled-argument"],
  L02: ["signpost-square", "wrong-tags"],
};
async function fixture(id, good) {
  const [dir, bad] = cases[id];
  return readFile(path.join(root, "levels", "ch1", dir, ...(good ? ["solution"] : ["bad", bad]), "main.tf"), "utf8");
}
async function frame(page, name) {
  await page.screenshot({ path: path.join(frames, name + ".png"), animations: "disabled" });
}
async function edit(page, text) {
  const area = page.getByRole("textbox", { name: "Terraform code" });
  await area.focus(); await area.press("ControlOrMeta+a");
  await page.keyboard.insertText(text.replaceAll("\r\n", "\n"));
}
async function grade(page, apply, id, tier, expected) {
  const reply = page.waitForResponse(r => r.url().endsWith("/v1/submissions") && r.request().method() === "POST", { timeout: 80_000 });
  await page.getByRole("button", { name: apply ? "Apply to map" : "Plan", exact: true }).click();
  await expect(page.getByText("Checking can take up to a minute.", { exact: false })).toBeVisible();
  const response = await reply, data = await response.json(), body = response.request().postDataJSON();
  expect(response.status()).toBe(200); expect(body.level_id).toBe(id); expect(body.tier).toBe(tier);
  expect(data.passed).toBe(expected);
  if (!expected) expect(data.stages.at(-1).name).toBe(id === "L01" ? "validate" : "checks");
  await expect(page.locator("#result")).not.toHaveAttribute("data-state", "busy");
  console.log(`${tier} ${id} ${apply ? "apply" : "plan"}: ${data.passed}; ${data.stages.at(-1).name}; ${data.elapsed_s ?? "?"} s`);
}

for (const [tier, width, height, reward] of [["guided", 960, 640, 10], ["standard", 1152, 648, 15], ["expert", 390, 844, 20]]) {
  test(`${tier}: real blueprints, map claims and portable saves`, async ({ page, context, checker, browser }) => {
    await page.setViewportSize({ width, height });
    const errors = [], external = [];
    page.on("pageerror", e => errors.push(e.message));
    await context.route("**/*", route => {
      if (new URL(route.request().url()).origin === checker) return route.continue();
      external.push(route.request().url()); return route.abort();
    });
    await page.goto(checker);
    await expect(page.locator("#l01")).toBeEnabled();
    console.log(`Edge ${browser.version()} ${width}x${height}: navigation start to interactive map ${await page.evaluate(() => performance.getEntriesByName("quest-map-interactive")[0].startTime.toFixed(1))} ms`);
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
      const content = page.waitForResponse(r => r.url().includes(`/v1/levels/${id}?tier=${tier}`));
      await page.locator("#" + id.toLowerCase()).click();
      const view = await (await content).json();
      const area = page.getByRole("textbox", { name: "Terraform code" });
      await expect(area).toBeVisible();
      expect(await area.locator(".cm-line").allTextContents()).toEqual(view.starter_code.replaceAll("\r\n", "\n").split("\n"));
      await expect(page.locator("#goal")).toHaveText(view.goal);
      if (tier === "expert") await expect(page.locator("#hints")).toBeHidden();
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
    await expect(page.getByText("2 / 2 regions claimed")).toBeVisible();
    if (tier !== "standard") await frame(page, `${tier === "guided" ? "03" : "08"}-${tier}-claimed-${width}x${height}`);
    const outgoing = page.waitForEvent("download");
    await page.getByRole("button", { name: "Export save" }).click();
    const downloaded = await outgoing, raw = await readFile(await downloaded.path(), "utf8"), exported = JSON.parse(raw);
    expect(exported.completed).toEqual(["L01", "L02"]); expect(exported.xp).toBe(reward * 2);
    expect(exported.drafts[`L02:${tier}`]).toContain("resource"); expect(exported.quiz).toBeNull();
    if (tier !== "expert") expect(exported.hints[`L01:${tier}`].cursor).toMatch(/^[a-f0-9]{64}$/);
    await page.reload(); await expect(page.getByText("2 / 2 regions claimed")).toBeVisible();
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
    await page.evaluate(k => localStorage.removeItem(k), key); await page.reload();
    await expect(page.locator("#l02")).toBeDisabled();
    await page.locator("#save-file").setInputFiles({ name: "wrong.json", mimeType: "application/json", buffer: Buffer.from('{"version":4}') });
    await expect(page.locator("#message")).toContainText("version 1");
    page.once("dialog", dialog => dialog.accept());
    await page.locator("#save-file").setInputFiles({ name: "charter.json", mimeType: "application/json", buffer: Buffer.from(raw) });
    await expect(page.locator("#message")).toContainText("Save imported");
    await expect(page.locator("#xp")).toHaveText(`${reward * 2} XP`);
    expect(await page.evaluate(k => JSON.parse(localStorage.getItem(k)), key)).toEqual(exported);
    expect(errors).toEqual([]); expect(external).toEqual([]);
  });
}

test("a stale receipt replays bought hints without charging twice", async ({ page, checker }) => {
  await page.addInitScript(k => localStorage.setItem(k, JSON.stringify({
    version: 1, tier: "guided", xp: 10, completed: ["L01"], drafts: {}, quiz: null,
    hints: { "L01:guided": { layer: 2, remaining: 1, hint: "Already bought", xp_cost: 1, cursor: "0".repeat(64) } },
  })), key);
  await page.goto(checker); await page.locator("#l01").click();
  await expect(page.locator("#hint-text")).toContainText("Already bought");
  await page.locator("#hint").click();
  await expect(page.locator("#hint-text")).toContainText("3 / 3");
  await expect(page.locator("#xp")).toHaveText("9 XP");
  await expect(page.locator("#hint")).toBeDisabled();
});

test("when storage is unavailable, the page still opens and explains how to keep progress", async ({ page, checker }) => {
  await page.addInitScript(() => Object.defineProperty(window, "localStorage", {
    get() { throw new DOMException("Unavailable in this test context", "SecurityError"); },
  }));
  await page.goto(checker); await expect(page.locator("#storage")).toContainText("in memory only");
  await page.locator("#l01").click(); await expect(page.getByRole("textbox", { name: "Terraform code" })).toBeVisible();
  const download = page.waitForEvent("download"); await page.locator("#export").click();
  expect((await download).suggestedFilename()).toBe("terraform-quest-save.json");
});
