import "./style.css";
import { CheckerError, levelView, nextHint, submit, type Grade, type Level } from "./api";
import { drawMap } from "./map";
import { claim, exportSave, importSave, openSave, slot, type Hint, type Region, type Tier } from "./save";
import type { makeEditor } from "./editor";

const el = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const screen = el("screen"), tier = el<HTMLSelectElement>("tier"), file = el<HTMLInputElement>("save-file");
const storage = openSave(() => window.localStorage);
let save = storage.save, level: Level | undefined, editor: ReturnType<typeof makeEditor> | undefined;
let busy = false;
function notice(id: string, text: string) { const n = el(id); n.textContent = text; n.hidden = !text; }
function persist() {
  storage.persist(save);
  el("xp").textContent = `${save.xp} XP`;
  tier.value = save.tier;
  notice("storage", storage.notice);
}
function setBusy(next: boolean) {
  busy = next;
  for (const id of ["tier", "import", "export", "back", "restore", "plan", "apply"])
    if (el(id)) el<HTMLButtonElement>(id).disabled = next;
  editor?.busy(next);
  if (level && el("hint")) {
    const hint = save.hints[slot(level.id, level.tier)];
    el<HTMLButtonElement>("hint").disabled = next || hint?.remaining === 0;
  }
}
function message(error: unknown) {
  if (error instanceof DOMException && error.name === "TimeoutError")
    return "No response after 70 seconds. Your draft is safe; check that the local checker is running.";
  if (error instanceof TypeError) return "Cannot reach the local checker. Start tools\\tasks.cmd serve and retry.";
  return error instanceof Error ? error.message : "The local operation could not finish.";
}
function home(focus = true) {
  editor?.destroy(); editor = undefined; level = undefined;
  drawMap(screen, save.completed, id => { if (!busy) void openLevel(id, save.tier); });
  if (focus) { screen.focus(); window.scrollTo(0, 0); }
}
async function openLevel(id: Region, wanted: Tier) {
  if (busy || (id === "L02" && !save.completed.includes("L01"))) return;
  setBusy(true); notice("message", "Opening the field notes…");
  try {
    const [data, tools] = await Promise.all([levelView(id, wanted), import("./editor")]);
    editor?.destroy(); editor = undefined;
    save.tier = wanted; level = data;
    const key = slot(id, wanted);
    if (data.hint && !save.hints[key]) save.hints[key] = data.hint;
    persist();
    screen.innerHTML = `<button id="back" class="map-link">&larr; Charter map</button>
      <div class="level-title"><p class="eyebrow" id="level-number"></p><h1 id="title"></h1></div>
      <div class="work-grid"><aside class="brief"><p class="eyebrow">Field orders</p><p id="story"></p>
        <h2>The goal</h2><p id="goal"></p><div id="concept-wrap"><h3>Survey note</h3><p id="concept"></p></div>
        <div id="hints"><h3>Field hint</h3><p id="hint-text"></p><button class="quiet" id="hint"></button></div></aside>
      <article class="workbench"><div class="file-tab"><strong>main.tf</strong><button class="quiet" id="restore">Restore starter code</button></div>
        <div id="editor"></div><div class="actions"><button id="plan" class="secondary">Plan</button><button id="apply" class="primary">Apply to map</button>
        <small>Local plan only. Nothing is deployed.</small></div>
        <div id="result" class="result" role="status"><p class="eyebrow">Checker dispatch</p><strong id="summary">Awaiting a blueprint.</strong>
        <p id="detail"></p><details id="transcript" hidden><summary>Full checker output</summary><pre id="raw"></pre></details></div>
      </article></div>`;
    el("level-number").textContent = `Foundations / ${id} / ${wanted} tier`;
    el("title").textContent = data.title; el("goal").textContent = data.goal;
    el("story").textContent = data.story ?? ""; el("story").hidden = !data.story;
    el("concept-wrap").hidden = !data.concept_card; el("concept").textContent = data.concept_card ?? "";
    paintHint();
    editor = tools.makeEditor(el("editor"), save.drafts[key] ?? data.starter_code, code => {
      save.drafts[key] = code; persist();
    });
    el("back").onclick = () => { if (!busy) { notice("message", ""); home(); } };
    el("restore").onclick = () => {
      if (!busy && editor && (editor.text() === data.starter_code || window.confirm("Replace this tier’s draft with its starter code?"))) {
        editor.set(data.starter_code); notice("message", "Starter code restored for this tier.");
      }
    };
    el("plan").onclick = () => void grade(false); el("apply").onclick = () => void grade(true);
    el("hint").onclick = () => void buyHint();
    notice("message", ""); screen.focus(); window.scrollTo(0, 0);
  } catch (e) { tier.value = save.tier; notice("message", message(e)); }
  finally { setBusy(false); }
}
function paintHint() {
  if (!level) return;
  const h = save.hints[slot(level.id, level.tier)];
  el("hints").hidden = level.tier === "expert";
  el("hint-text").textContent = h ? `${h.layer} / ${level.hint_count} · ${h.hint}` : "Ask the survey office for a nudge.";
  el("hint").textContent = h?.remaining === 0 ? "All hints revealed" : `Next hint · ${h?.xp_cost ?? 1} XP`;
}
async function buyHint() {
  if (!level || busy || level.tier === "expert") return;
  const { id, tier: difficulty } = level, key = slot(id, difficulty), old = save.hints[key];
  if (old?.remaining === 0) return;
  setBusy(true); notice("message", "");
  try {
    let h: Hint;
    try { h = await nextHint(id, difficulty, old?.cursor); }
    catch (e) {
      if (!(e instanceof CheckerError) || e.code !== "invalid_cursor" || !old) throw e;
      // The checker rotates its signing key at restart. Reissue bought layers without charging again.
      let replay = await nextHint(id, difficulty);
      while (replay.layer < old.layer) replay = await nextHint(id, difficulty, replay.cursor);
      h = await nextHint(id, difficulty, replay.cursor);
    }
    save.hints[key] = h; save.xp = Math.max(0, save.xp - h.xp_cost); persist(); paintHint();
  } catch (e) { notice("message", message(e)); } finally { setBusy(false); }
}
const advice: Record<string, string> = {
  safety: "This configuration uses something the quest does not allow.",
  validate: "Terraform could not read this resource as written.",
  checks: "The plan works, but it does not meet the field order yet.",
  sandbox: "The checker stopped; this is not a wrong answer.",
};
function showGrade(data: Grade, apply: boolean, id: Region) {
  if (typeof data.passed !== "boolean" || !Array.isArray(data.stages) || !data.stages.length)
    throw new Error("The checker returned an incomplete grade. No region was claimed.");
  const plan = data.stages.find(s => s.name === "plan" && s.status === "pass");
  const failed = data.stages.find(s => s.status === "error" || s.status === "fail");
  const last = data.stages.at(-1)!;
  const verified = data.passed && !!plan && !failed && last.name === "checks" && last.status === "pass";
  let title: string, detail: string;
  if (!apply && plan) {
    title = "Plan preview · nothing claimed";
    detail = plan.output?.split("\n").map(l => l.trim()).filter(l => /^(# |Plan:|No changes\.)/.test(l)).join("\n") || plan.message;
  } else if (failed) {
    title = advice[failed.name] ?? "The checker could not finish this blueprint.";
    detail = `${failed.name}: ${failed.output?.trim() || failed.message}`;
  } else if (apply && verified) {
    const reward = claim(save, id); persist();
    title = reward ? `Region claimed · +${reward} XP` : "Region already claimed · no extra XP";
    detail = last.message;
  } else { throw new Error("The checker did not confirm a complete plan. No region was claimed."); }
  el("result").dataset.state = failed && (apply || !plan) ? "fail" : "pass";
  el("summary").textContent = title; el("detail").textContent = detail;
  el("raw").textContent = data.stages.map(s => `${s.name} · ${s.status}\n${s.message}${s.output ? "\n" + s.output.trim() : ""}`).join("\n\n");
  el("transcript").hidden = false;
}
async function grade(apply: boolean) {
  if (busy || !editor || !level) return;
  const { id, tier: difficulty } = level, text = editor.text();
  setBusy(true); notice("message", ""); el("result").dataset.state = "busy";
  el("summary").textContent = "Checking your blueprint…";
  el("detail").textContent = "Checking can take up to a minute. Your draft is safe.";
  el("transcript").hidden = true; el<HTMLDetailsElement>("transcript").open = false;
  try { showGrade(await submit(id, difficulty, text), apply, id); }
  catch (e) { el("result").dataset.state = "fail"; el("summary").textContent = "No region was claimed."; el("detail").textContent = message(e); }
  finally { setBusy(false); }
}
tier.onchange = () => {
  const wanted = tier.value as Tier;
  if (level) { void openLevel(level.id, wanted); }
  else { save.tier = wanted; persist(); notice("message", `Tier set to ${wanted}.`); }
};
el("export").onclick = () => {
  try {
    const url = URL.createObjectURL(new Blob([exportSave(save)], { type: "application/json" }));
    const a = document.createElement("a"); a.href = url; a.download = "terraform-quest-save.json"; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000); notice("message", "Browser save exported.");
  } catch (e) { notice("message", message(e)); }
};
el("import").onclick = () => file.click();
file.onchange = async () => {
  const f = file.files?.[0]; file.value = ""; if (!f || busy) return;
  setBusy(true);
  try {
    const imported = await importSave(f);
    if (window.confirm("Replace your current browser progress with this save?")) {
      save = imported; persist(); home(); notice("message", "Save imported. Your charter map is ready.");
    }
  } catch (e) { notice("message", message(e)); } finally { setBusy(false); }
};
el("xp").textContent = `${save.xp} XP`; tier.value = save.tier; notice("storage", storage.notice);
home(false); performance.mark("quest-map-interactive");
