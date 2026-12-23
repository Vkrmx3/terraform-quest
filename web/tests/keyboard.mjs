import { expect } from "@playwright/test";
import { readFile } from "node:fs/promises";

const asLocator = (page, target) => typeof target === "string" ? page.locator(target) : target;
export const screenFocus = "#screen, #screen :is(h1,h2,h3)";

// Inspect the tab order; never call locator.focus()/press(), which can focus an unreachable control.
export async function tabTo(page, target, backward = false) {
  const control = asLocator(page, target);
  await expect(control).toBeVisible(); await expect(control).toBeEnabled();
  for (let n = 0; n < 96; n++) {
    if (await control.evaluate(el => el === document.activeElement)) return control;
    await page.keyboard.press(backward ? "Shift+Tab" : "Tab");
    const invisible = await page.evaluate(() => {
      const el = document.activeElement;
      if (!el.matches("button, a[href], select, summary, input, [contenteditable=true]")) return "";
      const ring = node => {
        const s = getComputedStyle(node);
        return (s.outlineStyle !== "none" && parseFloat(s.outlineWidth) > 0 && s.outlineColor !== "transparent" &&
          s.outlineColor !== "rgba(0, 0, 0, 0)") || (node.matches(":focus-visible, .cm-focused") && s.boxShadow !== "none");
      };
      return el.matches(":focus-visible") && (ring(el) || (el.closest(".cm-editor") && ring(el.closest(".cm-editor"))))
        ? "" : el.outerHTML.slice(0, 135);
    });
    expect(invisible, "Every tabbed control needs a visible keyboard focus indicator").toBe("");
  }
  throw Error(`Unreachable by ${backward ? "Shift+Tab" : "Tab"}: ${control}`);
}

export async function activate(page, target, { backward = false, key = "Enter" } = {}) {
  await tabTo(page, target, backward); await page.keyboard.press(key);
}

export async function choose(page, target, value) {
  const select = await tabTo(page, target);
  const { current, choices } = await select.evaluate(el => ({
    current: el.value, choices: [...el.options].filter(o => !o.disabled).map(o => o.value),
  }));
  const desired = choices.indexOf(String(value));
  expect(desired, `Native choice ${value}`).toBeGreaterThanOrEqual(0);
  if (current !== String(value)) {
    if (desired === 0) await page.keyboard.press("Home");
    else if (desired === choices.length - 1) await page.keyboard.press("End");
    else {
      const distance = desired - choices.indexOf(current);
      for (let n = 0; n < Math.abs(distance); n++) await page.keyboard.press(distance > 0 ? "ArrowDown" : "ArrowUp");
    }
  }
  await expect(select).toHaveValue(String(value));
}

export async function typeBlueprint(page, text) {
  const editor = await tabTo(page, page.getByRole("textbox", { name: "Terraform code" }));
  await page.keyboard.press("Control+a");
  await page.keyboard.insertText(text.replaceAll("\r\n", "\n"));
  await page.keyboard.press("Tab");
  await expect(editor, "Tab must leave CodeMirror, not insert an indent").not.toBeFocused();
}

export async function announced(page, focus, act) {
  const status = page.locator("#announce");
  await expect(status).toHaveAttribute("role", "status"); await expect(status).toHaveAttribute("aria-live", "polite");
  const audit = await status.evaluateHandle(node => {
    const messages = [];
    const observer = new MutationObserver(() => { if (node.textContent.trim()) messages.push(node.textContent.trim()); });
    observer.observe(node, { childList: true, subtree: true, characterData: true });
    return { node, messages, observer };
  });
  try {
    const value = await act();
    await expect(page.locator(`:is(${focus}):focus`), `Focus should move to ${focus}`).toHaveCount(1);
    await expect.poll(() => audit.evaluate(a => a.messages.length), { message: "No new polite announcement for this transition" })
      .toBeGreaterThan(0);
    expect(await audit.evaluate(a => a.node.isConnected && !a.node.closest("[hidden],[aria-hidden=true]") &&
      getComputedStyle(a.node).display !== "none" && getComputedStyle(a.node).visibility !== "hidden")).toBe(true);
    await expect(status).not.toBeEmpty();
    return value;
  } finally { await audit.evaluate(a => a.observer.disconnect()); await audit.dispose(); }
}

export function navigate(page, target, focus = screenFocus) {
  return announced(page, focus, () => activate(page, target));
}

export async function keyboardExport(page) {
  const [download] = await announced(page, "#message", () =>
    Promise.all([page.waitForEvent("download"), activate(page, "#export")]));
  expect(download.suggestedFilename()).toBe("terraform-quest-save.json");
  return readFile(await download.path(), "utf8");
}

export async function keyboardImport(page, name, raw) {
  const [chooser] = await Promise.all([page.waitForEvent("filechooser"), activate(page, "#import", { key: "Space" })]);
  // The actual keyboard-activated native picker and browser confirm are automation boundaries.
  console.log("Keyboard import: Space opened the native file chooser; Playwright supplies the file and accepts the browser confirmation.");
  const confirmed = page.waitForEvent("dialog").then(async dialog => {
    expect(dialog.type()).toBe("confirm"); await dialog.accept();
  });
  await announced(page, `${screenFocus}, #message`, async () => {
    await chooser.setFiles({ name, mimeType: "application/json", buffer: Buffer.from(raw) });
    await confirmed; await expect(page.locator("#message")).toContainText("Save imported");
  });
}
