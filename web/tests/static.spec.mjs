import { expect } from "@playwright/test";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { cp, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { createInterface } from "node:readline";
import { blank, regions } from "../src/save.ts";
import { capture, chapterBlueprint, edit, exportSave, importSave, key, observeJSON, readSave,
  results, root, test as localTest, watchLocalPage } from "./journey.mjs";

const test = localTest.extend({
  staticSite: [async ({}, use) => {
    const dir = await mkdtemp(path.join(tmpdir(), "quest-static-"));
    let server, closed;
    try {
      await cp(path.join(root, "web", "dist-static"), path.join(dir, "Terraform-Quest"), { recursive: true });
      server = spawn(path.join(root, ".tools", "python", "python.exe"),
        ["-I", "-u", "-m", "http.server", "0", "--bind", "127.0.0.1", "--directory", dir],
        { windowsHide: true, stdio: ["ignore", "pipe", "ignore"] });
      closed = once(server, "close");
      const lines = createInterface({ input: server.stdout });
      const [line] = await Promise.race([once(lines, "line", { signal: AbortSignal.timeout(15_000) }),
        closed.then(() => { throw Error("The test static host exited before announcing its port."); })]);
      const port = /^Serving HTTP on 127\.0\.0\.1 port (\d+)/.exec(line)?.[1];
      if (!port) throw Error(`Unexpected static server greeting: ${line}`);
      const origin = `http://127.0.0.1:${port}`, url = origin + "/Terraform-Quest/";
      expect((await fetch(url)).status).toBe(200);
      expect((await fetch(origin + "/health")).status).toBe(404);
      await use({ origin, url });
    } finally {
      if (server && server.exitCode === null) server.kill();
      if (closed) await closed;
      await rm(dir, { recursive: true, force: true });
    }
  }, { scope: "worker" }],
});

async function frame(page, name, anchor) {
  if (anchor) await page.locator(anchor).evaluate(el => el.scrollIntoView({ block: "center", behavior: "instant" }));
  else await page.evaluate(() => window.scrollTo(0, 0));
  const { width, height } = page.viewportSize();
  const png = await capture(page, path.join(results, "w2"), `${name}-${width}x${height}`);
  expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([width, height]);
}
async function startStatic(page, url) {
  await page.goto(url); await expect(page.locator("#static-banner")).toContainText("no Terraform");
  await expect(page.locator("#welcome")).toContainText("Placement is unavailable in static mode");
  await expect(page.locator("#welcome")).toContainText("take placement later with the local checker");
  await expect(page.locator("#quiz-start")).toHaveCount(0);
}
async function unavailable(page, pin) {
  await page.locator(pin).click();
  await expect(page.locator("#screen").getByText("This level needs the real Terraform checker.", { exact: true })).toBeVisible();
  await expect(page.locator("#plan,#apply,.cm-content")).toHaveCount(0);
}
const settings = [["guided", 960, 640, 10], ["standard", 1152, 648, 15], ["expert", 390, 844, 20]];
for (const [tier, width, height, xp] of settings) {
  test(`static ${tier}: fail, preview and claim both regions under a project URL without a checker`, async ({ page, staticSite }) => {
    const traffic = [], sameOrigin = await watchLocalPage(page, staticSite.origin);
    page.on("request", r => traffic.push(new URL(r.url()).pathname));
    await page.setViewportSize({ width, height }); await startStatic(page, staticSite.url);
    if (tier === "guided") await frame(page, "01-guided-static-mode");
    await page.locator("#quiz-skip").click(); await page.locator("#tier").selectOption(tier);
    await expect(page.locator("#l02")).toBeDisabled();
    if (tier === "guided") await frame(page, "02-guided-static-charter");
    for (const [i, id] of ["L01", "L02"].entries()) {
      await page.locator("#" + id.toLowerCase()).click(); await expect(page.locator("#level-number")).toContainText(`${tier} tier`);
      if (tier === "expert") await expect(page.locator("#hints")).toBeHidden();
      else if (tier === "guided") await expect(page.locator("#hint-text")).toContainText("1 / 3");
      else await expect(page.locator("#hint-text")).toContainText("Ask the survey office");
      await edit(page, await chapterBlueprint(id, false)); await page.locator("#apply").click();
      await expect(page.locator("#summary")).toHaveText("Structural check did not pass");
      await expect(page.locator("#detail")).toContainText(id === "L01" ? 'Did you mean "bucket"' : "tag");
      await expect(page.locator("#xp")).toHaveText(`${i * xp} XP`);
      if (tier === "standard" && i === 0) await frame(page, "03-standard-spelling-diagnostic", "#result");
      await edit(page, await chapterBlueprint(id, true)); await page.locator("#plan").click();
      await expect(page.locator("#summary")).toHaveText("Structural preview · nothing claimed");
      expect((await readSave(page)).completed).toHaveLength(i);
      if (tier === "expert" && i === 0) await frame(page, "07-expert-structural-preview", "#result");
      await page.locator("#apply").click(); await expect(page.locator("#summary")).toHaveText(`Structurally checked · +${xp} XP`);
      await expect(page.locator("#transcript")).toBeHidden();
      if (tier === "standard" && i === 1) await frame(page, "04-standard-structural-claim", "#result");
      await page.locator("#apply").click(); await expect(page.locator("#summary")).toContainText("no extra XP");
      await page.locator("#back").click(); await expect(page.locator("#" + id.toLowerCase())).toContainText("Structurally checked");
    }
    await unavailable(page, "#b01");
    if (tier === "expert") await frame(page, "08-expert-crisis-needs-checker");
    await page.locator("#back").click(); await unavailable(page, "#trial-l02"); await page.locator("#back").click();
    await page.locator("#district-2").click(); await unavailable(page, "#l03");
    if (tier === "standard") await frame(page, "05-standard-road-needs-checker");
    await page.locator("#menu-book").click(); await expect(page.locator(".leaf.known")).toHaveCount(2);
    await expect(page.locator(".leaf.known").last()).toContainText("Structurally checked");
    await page.locator("#menu-journal").click(); await expect(page.locator("#journal li")).toHaveCount(2);
    for (const row of await page.locator("#journal li").all()) {
      await expect(row).toContainText("Structurally checked · no Terraform"); await expect(row).toContainText(`${tier} · +${xp} XP`);
    }
    await expect(page.locator("#journal")).toContainText("Replay a structurally checked region");
    if (tier === "standard") await frame(page, "06-standard-structural-journal");
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
    const raw = await exportSave(page), saved = JSON.parse(raw), award = { tier, xp, verified: "structural" };
    expect(saved).toMatchObject({ version: 4, completed: ["L01", "L02"], unlockedChapter: 1, xp: 2 * xp, ledger: { L01: award, L02: award } });
    await page.evaluate(k => localStorage.removeItem(k), key); await startStatic(page, staticSite.url);
    await importSave(page, "portable-static.json", raw); expect(await readSave(page)).toEqual(saved);
    await page.locator("#detect").click(); await expect(page.locator("#message")).toContainText("No live checker");
    expect(traffic.filter(p => p === "/health")).toHaveLength(3); // Two document starts and one explicit recheck.
    expect(traffic.filter(p => p.startsWith("/v1"))).toEqual([]);
    sameOrigin();
  });
}

test("the project 404 recovers a nested URL; existing v3 awards remain Terraform-verified offline", async ({ page, staticSite }) => {
  const sameOrigin = await watchLocalPage(page, staticSite.origin);
  const old = { version: 3, tier: "standard", xp: 21, completed: ["L01", "L02"], quiz: { source: "legacy" },
    drafts: { "L01:expert": { "main.tf": "# unfinished\n" } }, hints: {}, bosses: {}, unlockedChapter: 1, placementChapter: 1,
    ledger: { L01: null, L02: { tier: "guided", xp: 10 } }, trials: { L02: { tier: "expert", xp: 5 } } };
  await page.addInitScript(({ k, save }) => { if (!localStorage.getItem(k)) localStorage.setItem(k, JSON.stringify(save)); }, { k: key, save: old });
  const missing = staticSite.url + "distant/shore/missing";
  // Pages serves the build's 404.html at the originally requested URL; plain http.server does not.
  await page.route(missing, async route => route.fulfill({ status: 404, contentType: "text/html",
    body: await (await page.request.get(staticSite.url + "404.html")).text() }));
  await page.goto(missing); await expect(page).toHaveURL(staticSite.url);
  await expect(page.locator("#static-banner")).toBeVisible(); await expect(page.locator("#l02")).toContainText("Claimed");
  const award = { verified: "terraform" };
  const migrated = { ...old, version: 4, ledger: { L01: { ...award, tier: null, xp: null }, L02: { ...award, ...old.ledger.L02 } },
    trials: { L02: { ...award, ...old.trials.L02 } } };
  expect(await readSave(page)).toEqual(migrated); await page.locator("#menu-journal").click();
  await expect(page.locator("#journal li").first()).toContainText("Not recorded"); await expect(page.locator("#journal li")).toHaveCount(3);
  for (const row of await page.locator("#journal li").all()) await expect(row).toContainText("Terraform-verified");
  sameOrigin();
});

test("the closing survey names the remaining structural region in an imported mixed charter", async ({ page, staticSite }) => {
  const sameOrigin = await watchLocalPage(page, staticSite.origin);
  const ledger = Object.fromEntries(regions.map(id => [id, { tier: "guided", xp: id.startsWith("B") ? 25 : 10,
    verified: id === "L02" ? "structural" : "terraform" }]));
  const mixed = { ...blank(), quiz: { source: "skip" }, xp: 225, completed: [...regions], unlockedChapter: 5, ledger };
  await startStatic(page, staticSite.url); await importSave(page, "mixed-charter.json", JSON.stringify(mixed));
  await page.locator("#menu-ending").click();
  await expect(page.locator("#ending")).toContainText("Structurally checked, not Terraform-verified: L02.");
  await expect(page.locator("#ending")).toContainText("Replay a structurally checked region with the local checker");
  expect(await readSave(page)).toEqual(mixed); sameOrigin();
});

test("only an explicit reconnect changes mode; only a real passing Apply upgrades the replayed region", async ({ page, context, staticSite, checker }) => {
  const off = await context.newPage(), ownStatic = await watchLocalPage(off, staticSite.origin, { pageOnly: true });
  await startStatic(off, staticSite.url); await off.locator("#quiz-skip").click();
  for (const id of ["L01", "L02"]) {
    await off.locator("#" + id.toLowerCase()).click(); await edit(off, await chapterBlueprint(id, true));
    await off.locator("#apply").click();
    if (id === "L01") { await off.locator("#hint").click(); await expect(off.locator("#hint-text")).toContainText("2 / 3"); }
    await off.locator("#back").click();
  }
  const raw = await exportSave(off); ownStatic(); await off.close();
  const ownLocal = await watchLocalPage(page, checker, { pageOnly: true });
  await page.goto(checker); await expect(page.locator("#quiz-start")).toBeVisible();
  await importSave(page, "static.json", raw); await page.reload(); await expect(page.locator("#mode-label")).toHaveText("Local checker");
  expect(await readSave(page)).toEqual(JSON.parse(raw)); await page.locator("#l01").click();
  await expect(page.locator("#hint-text")).toContainText("2 / 3"); await page.locator("#hint").click();
  await expect(page.locator("#hint-text")).toContainText("3 / 3"); await expect(page.locator("#xp")).toHaveText("18 XP");
  expect((await readSave(page)).hints["L01:guided"].cursor).toMatch(/^[a-f0-9]{64}$/);
  await context.setOffline(true);
  try {
    await page.locator("#apply").click(); await expect(page.locator("#summary")).toHaveText("No reward was claimed.");
    await expect(page.locator("#detail")).toContainText("Cannot reach the local checker");
    await expect(page.locator("#static-banner")).toBeHidden(); expect((await readSave(page)).ledger.L01.verified).toBe("structural");
    await page.locator("#detect").click(); await expect(page.locator("#static-banner")).toBeVisible();
  } finally { await context.setOffline(false); }
  await expect(page.locator("#static-banner")).toBeVisible();
  await page.locator("#detect").click(); await expect(page.locator("#mode-label")).toHaveText("Local checker");
  await page.locator("#tier").selectOption("expert"); await page.locator("#l01").click(); await edit(page, await chapterBlueprint("L01", true));
  for (const action of ["plan", "apply"]) {
    const { data } = await observeJSON(page, () => page.locator("#" + action).click(), "POST", "/v1/submissions", {
      timeout: 80_000, grade: { id: "L01", tier: "expert", action: action + "-replay" },
    });
    expect(data.passed).toBe(true);
    await expect(page.locator("#summary")).toContainText(action === "plan" ? "nothing claimed" : "Terraform-verified · no extra XP");
    expect(await readSave(page)).toMatchObject({ xp: 18, completed: ["L01", "L02"], ledger: {
      L01: { tier: "guided", xp: 10, verified: action === "plan" ? "structural" : "terraform" },
      L02: { tier: "guided", xp: 10, verified: "structural" },
    } });
  }
  await page.route("**/health", route => route.fulfill({ status: 503, json: { code: "runner_unavailable", message: "Runner unavailable" } }));
  await page.locator("#detect").click(); await expect(page.locator("#message")).toContainText("Local checker detected");
  await expect(page.locator("#static-banner")).toBeHidden(); ownLocal();
});
