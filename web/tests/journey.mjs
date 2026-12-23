import { test as base, expect } from "@playwright/test";
import { execFileSync, spawn } from "node:child_process";
import { once } from "node:events";
import { appendFile, mkdir, readFile } from "node:fs/promises";
import path from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

export const root = fileURLToPath(new URL("../../", import.meta.url));
export const results = path.join(root, "web", "test-results");
export const key = "terraform-quest.empire.v1";
export const w1c = path.join(results, "w1c");
export async function chapterBlueprint(id, good) {
  const [dir, bad] = { L01: ["storehouse", "misspelled-argument"], L02: ["signpost-square", "wrong-tags"] }[id];
  return readFile(path.join(root, "levels", "ch1", dir, ...(good ? ["solution"] : ["bad", bad]), "main.tf"), "utf8");
}
let fixtures;
export function referenceFixtures() {
  return fixtures ??= JSON.parse(execFileSync(path.join(root, ".tools", "python", "python.exe"),
    ["-I", path.join(root, "web", "tests", "campaign_fixtures.py")], { encoding: "utf8", windowsHide: true }));
}
export const test = base.extend({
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
      await use(url);
    } finally {
      server.stdin.end();
      const exited = await Promise.race([closed.then(() => true), sleep(70_000, false, { ref: false })]);
      if (!exited) { server.kill(); await closed; }
      lines.close();
    }
  }, { scope: "worker", timeout: 160_000 }],
});

export async function watchLocalPage(page, checker, { pageOnly = false } = {}) {
  const errors = [], external = [];
  page.on("pageerror", e => errors.push(e.message));
  await (pageOnly ? page : page.context()).route("**/*", route => {
    if (new URL(route.request().url()).origin === checker) return route.continue();
    external.push(route.request().url()); return route.abort();
  });
  return () => { expect(errors).toEqual([]); expect(external).toEqual([]); };
}

export async function evidenceRow(file, row) {
  const info = test.info();
  await mkdir(w1c, { recursive: true });
  await appendFile(path.join(w1c, file), JSON.stringify({
    time: new Date().toISOString(), test: info.title, retry: info.retry, worker: info.workerIndex, ...row,
  }) + "\n");
}

// Observe the request made by the real UI. Record each grade before asserting its outcome.
export async function observeJSON(page, trigger, method, pathname, { timeout = 20_000, grade } = {}) {
  const origin = new URL(page.url()).origin;
  const observed = page.waitForResponse(r => r.request().method() === method &&
    new URL(r.url()).origin === origin && new URL(r.url()).pathname === pathname, { timeout }).then(async response => {
    const data = await response.json();
    if (grade) {
      const stage = data.stages?.at(-1)?.name ?? null;
      const row = { ...grade, pathname, http: response.status(), passed: data.passed ?? null, stage, elapsed_s: data.elapsed_s ?? null };
      await evidenceRow("grades.jsonl", row);
      console.log(`grade ${row.id} ${row.tier} ${row.action}: ${row.passed}; ${stage}; ${row.elapsed_s} s`);
      expect(data.elapsed_s, `${pathname} real checker timing`).toEqual(expect.any(Number));
      expect(data.elapsed_s).toBeGreaterThanOrEqual(0);
    }
    expect(response.status(), `${method} ${pathname}: ${data.message ?? ""}`).toBe(200);
    return { data, body: method === "POST" ? response.request().postDataJSON() : undefined };
  });
  const [exchange] = await Promise.all([observed, trigger()]);
  return exchange;
}

export async function skipWelcome(page) {
  await expect(page.locator("#welcome")).toBeVisible();
  await expect(page.locator("#quiz-start")).toBeEnabled();
  await page.locator("#quiz-skip").click();
  await expect(page.locator("#l01")).toBeEnabled();
  await expect(page.locator("#tier")).toHaveValue("guided");
}

export async function edit(page, text) {
  const area = page.getByRole("textbox", { name: "Terraform code" });
  await area.focus(); await area.press("ControlOrMeta+a");
  await page.keyboard.insertText(text.replaceAll("\r\n", "\n"));
}

export async function capture(page, directory, name) {
  await mkdir(directory, { recursive: true });
  return page.screenshot({ path: path.join(directory, name + ".png"), animations: "disabled" });
}

export async function w1cFrame(page, name) {
  const { width, height } = page.viewportSize();
  const png = await capture(page, w1c, `${name}-${width}x${height}`);
  expect([png.readUInt32BE(16), png.readUInt32BE(20)], `Native PNG dimensions: ${name}`).toEqual([width, height]);
}

export const readSave = page => page.evaluate(k => JSON.parse(localStorage.getItem(k)), key);

export async function exportSave(page) {
  const [download] = await Promise.all([page.waitForEvent("download"),
    page.getByRole("button", { name: "Export save" }).click()]);
  expect(download.suggestedFilename()).toBe("terraform-quest-save.json");
  return readFile(await download.path(), "utf8");
}

export async function importSave(page, name, raw) {
  await expect(page.locator("#import")).toBeEnabled();
  page.once("dialog", dialog => dialog.accept());
  await page.locator("#save-file").setInputFiles({
    name, mimeType: "application/json", buffer: Buffer.from(raw),
  });
  await expect(page.locator("#message")).toContainText("Save imported");
}
