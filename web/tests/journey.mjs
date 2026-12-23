import { test as base, expect } from "@playwright/test";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdir, readFile } from "node:fs/promises";
import path from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";

export const root = fileURLToPath(new URL("../../", import.meta.url));
export const results = path.join(root, "web", "test-results");
export const key = "terraform-quest.empire.v1";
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

export async function watchLocalPage(page, checker) {
  const errors = [], external = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.context().route("**/*", route => {
    if (new URL(route.request().url()).origin === checker) return route.continue();
    external.push(route.request().url()); return route.abort();
  });
  return () => { expect(errors).toEqual([]); expect(external).toEqual([]); };
}

export async function edit(page, text) {
  const area = page.getByRole("textbox", { name: "Terraform code" });
  await area.focus(); await area.press("ControlOrMeta+a");
  await page.keyboard.insertText(text.replaceAll("\r\n", "\n"));
}

export async function capture(page, directory, name) {
  await mkdir(directory, { recursive: true });
  await page.screenshot({ path: path.join(directory, name + ".png"), animations: "disabled" });
}

export const readSave = page => page.evaluate(k => JSON.parse(localStorage.getItem(k)), key);

export async function exportSave(page) {
  const [download] = await Promise.all([page.waitForEvent("download"),
    page.getByRole("button", { name: "Export save" }).click()]);
  expect(download.suggestedFilename()).toBe("terraform-quest-save.json");
  return readFile(await download.path(), "utf8");
}

export async function importSave(page, name, raw) {
  page.once("dialog", dialog => dialog.accept());
  await page.locator("#save-file").setInputFiles({
    name, mimeType: "application/json", buffer: Buffer.from(raw),
  });
  await expect(page.locator("#message")).toContainText("Save imported");
}
