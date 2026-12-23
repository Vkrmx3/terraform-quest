import { expect } from "@playwright/test";
import { readFile, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { evidenceRow, test, watchLocalPage } from "./journey.mjs";
import { navigate, tabTo } from "./keyboard.mjs";
import { reflows } from "./accessibility.mjs";

const metrics = page => page.evaluate(() => ({
  inner: innerWidth, outer: outerWidth, dpr: devicePixelRatio,
  visualScale: visualViewport.scale, layout: document.documentElement.clientWidth,
}));

test("native Edge 200% zoom halves the CSS viewport and keeps map and workbench operable", async ({ playwright, checker }, info) => {
  const profile = info.outputPath("isolated-zoom-profile");
  const launch = () => playwright.chromium.launchPersistentContext(profile, {
    channel: "msedge", headless: true, viewport: null, artifactsDir: info.outputPath("zoom-artifacts"),
    args: ["--window-size=1280,900", "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost"],
  });
  let context = await launch();
  try {
    const visit = async () => {
      const page = context.pages()[0], local = await watchLocalPage(page, checker, { pageOnly: true });
      await page.goto(checker); await expect(page.locator("#welcome")).toBeVisible();
      return { page, local };
    };
    const initial = await visit(), before = await metrics(initial.page); initial.local();
    await context.close();
    // Edge stores native zoom in log-base-1.2 units. Only this test's closed profile is changed.
    const file = path.join(profile, "Default", "Preferences"), prefs = JSON.parse(await readFile(file, "utf8"));
    ((prefs.partition ??= {}).default_zoom_level ??= {}).x = Math.log(2) / Math.log(1.2);
    await writeFile(file, JSON.stringify(prefs)); context = await launch();
    const { page, local } = await visit(), after = await metrics(page);
    console.log("Native zoom:", JSON.stringify({ before, after }));
    await evidenceRow("accessibility.jsonl", { state: "native browser zoom", method: "disposable Edge default zoom", before, after });
    expect(after.dpr / before.dpr).toBeCloseTo(2, 1);
    expect(before.inner / after.inner).toBeCloseTo(2, 1); expect(after.outer).toBe(before.outer);
    expect(after.visualScale).toBe(1);
    await reflows(page); await navigate(page, "#quiz-skip");
    await reflows(page); await navigate(page, "#atlas-toggle"); await reflows(page);
    await navigate(page, "#district-1"); await navigate(page, "#l01");
    const editor = page.getByRole("textbox", { name: "Terraform code" }); await tabTo(page, editor);
    await page.keyboard.press("Tab"); await expect(editor).not.toBeFocused();
    await tabTo(page, "#apply"); await expect(page.locator("#apply")).toBeInViewport({ ratio: 1 }); await reflows(page); local();
  } finally { await context.close(); await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); }
});
