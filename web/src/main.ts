import "./style.css";
import { answerQuiz, answers, CheckerError, detectChecker, evidence, fixtureState, levelView, nextHint, repair, startQuiz, submit, trialCatalog,
  type Blueprint, type Card, type Grade, type Level, type Question, type QuizSheet } from "./api";
import { restart, resume } from "./boss";
import { districts, drawMap } from "./map";
import { ending, journal, spellbook } from "./office";
import { canEnter, chapterOf, claim, exportSave, importSave, isBoss, openSave, place, regions, slot, tiers, trialIds,
  type Files, type Hint, type Region, type Tier } from "./save";
import type { makeEditor } from "./editor";
import content from "virtual:quest-content";
import { covered, needsChecker, staticHint, staticLevel, upgradeNote } from "./static";
import { structuralCheck } from "./structural";

const el = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const screen = el("screen"), tier = el<HTMLSelectElement>("tier"), file = el<HTMLInputElement>("save-file");
const storage = openSave(() => window.localStorage);
let save = storage.save, level: Level | undefined, editor: ReturnType<typeof makeEditor> | undefined;
let createEditor: typeof makeEditor, card: Card | undefined;
let busy = false, district = save.unlockedChapter, overview = false;
let offline = false;
let trialList: Promise<{ levels: Region[] }> | undefined;
const scope = (data: Level) => slot(data.id, data.tier, data.kind === "trial");
function announce(target: HTMLElement, text: string) {
  target.tabIndex = -1; target.focus();
  el("announce").replaceChildren(document.createTextNode(text));
}
function heading(text: string, id?: string) {
  announce(id ? el(id) : screen.querySelector("h1") ?? screen, text); window.scrollTo(0, 0);
}
function nav(active: string) {
  for (const b of el("menu").querySelectorAll("button")) {
    if (b.id === `menu-${active}`) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  }
  el("menu").hidden = !save.quiz;
  el("menu-ending").hidden = !save.completed.includes("B05");
}
function notice(id: string, text: string) { const n = el(id); if (n.textContent !== text) n.textContent = text; n.hidden = !text; }
function persist() {
  storage.persist(save);
  const xp = `${save.xp} XP`; if (el("xp").textContent !== xp) el("xp").textContent = xp;
  tier.value = save.tier;
  notice("storage", storage.notice);
}
function setBusy(next: boolean) {
  busy = next;
  for (const ctl of document.querySelectorAll<HTMLButtonElement | HTMLSelectElement>(
    "#tier,#import,#export,#detect,#back,#restore,#plan,#apply,#file-select,#lock-answer,#read-state,#restart-boss,#collect,#send-answers,#questions select,#menu button,#quiz-skip,#quiz-start,#quiz-submit,#quiz-choice,#enter-map"))
    ctl.disabled = next;
  editor?.busy(next);
  if (level && el("hint")) {
    const hint = save.hints[scope(level)];
    el<HTMLButtonElement>("hint").disabled = next || hint?.remaining === 0;
  }
}
function message(error: unknown) {
  if (error instanceof CheckerError && error.code === "phase_locked")
    return `${error.message} Restart this crisis to obtain fresh receipts. Your draft is safe.`;
  if (error instanceof DOMException && error.name === "TimeoutError")
    return "No response after 70 seconds. Your draft is safe; check that the local checker is running.";
  if (error instanceof TypeError) return "Cannot reach the local checker. Start tools\\tasks.cmd serve and retry.";
  return error instanceof Error ? error.message : "The local operation could not finish.";
}
function leaveDesk() {
  editor?.destroy(); editor = undefined; level = undefined; card = undefined;
  if (location.hash) history.replaceState(null, "", location.pathname + location.search);
  notice("message", "");
}
function home(focus = true) {
  leaveDesk(); nav("map");
  drawMap(screen, save, district, overview,
    id => { if (!busy) void openLevel(id, save.tier); },
    n => { if (!busy && (offline || n <= save.unlockedChapter)) { district = n; overview = false; home(); } },
    () => { if (!busy) { overview = !overview; home(); } }, offline);
  const board = el("trial-board");
  const claimed = save.completed.filter(id => chapterOf(id) === district && trialIds.includes(id));
  if (board && claimed.length) {
    const list = offline ? Promise.resolve({ levels: trialIds }) : trialList ??= trialCatalog().catch(e => { trialList = undefined; throw e; });
    void list.then(({ levels }) => {
      if (!board.isConnected) return;
      const available = claimed.filter(id => levels.includes(id));
      if (!available.length) return;
      board.innerHTML = '<div><p class="eyebrow">Veteran trials</p><p>Optional, harder field orders. A first clear earns 5 XP; no trial blocks the map.</p></div>';
      for (const id of available) {
        const button = document.createElement("button"); button.id = `trial-${id.toLowerCase()}`; button.className = "secondary";
        button.textContent = `${id} veteran trial${save.trials[id] ? " · cleared" : ""}${offline ? " · real checker needed" : ""}`;
        button.onclick = () => { if (!busy) void openLevel(id, save.tier, false, true); }; board.append(button);
      }
      board.hidden = false;
    }).catch(e => { if (board.isConnected) { board.hidden = false; board.textContent = `Trial list unavailable. ${message(e)}`; } });
  }
  if (focus) heading(overview ? "Full empire map. Five districts." : `Charter map. District ${district}: ${districts[district - 1].name}.`);
  if (!performance.getEntriesByName("quest-map-interactive").length) performance.mark("quest-map-interactive");
}
async function openLevel(id: Region, wanted: Tier, fromStart = false, trial = false) {
  if (!busy && offline && (trial || !covered(id))) {
    leaveDesk(); nav("map"); district = chapterOf(id); overview = false;
    screen.innerHTML = `<section class="folio-panel"><p class="eyebrow">Static mode / Field orders</p><h1 id="unavailable"></h1>
      <p class="intro">${needsChecker}</p><p class="field-slip">No structural check, claim or XP is available here. Use the local checker today. The full checker is available in the Codespaces route once it launches.</p>
      <button id="back" class="secondary">Return to charter map</button></section>`;
    el("unavailable").textContent = `${content.notes[id].title}${trial ? " · veteran trial" : ""}`;
    el("back").onclick = () => home(); heading(needsChecker, "unavailable"); return;
  }
  if (busy || !canEnter(save, id) || (trial && (!trialIds.includes(id) || !save.completed.includes(id)))) return;
  setBusy(true); notice("message", "Opening the field notes…");
  try {
    const [data, tools] = await Promise.all([offline ? staticLevel(id, wanted) : levelView(id, wanted, trial), import("./editor")]);
    const key = scope(data);
    if (data.id !== id || data.tier !== wanted || (data.kind === "trial") !== trial) throw new Error("The checker returned notes for a different quest or tier.");
    const crisis = isBoss(id) ? (fromStart ? { ...restart(data, save.bosses[key]), notice: "Crisis restarted. Your drafts are safe." } :
      await resume(data, save.bosses[key])) : undefined;
    if (crisis) save.bosses[key] = crisis.progress;
    save.tier = wanted; level = data; card = crisis?.card; district = chapterOf(id); overview = false;
    createEditor = tools.makeEditor;
    if (data.hint && !save.hints[key]) save.hints[key] = data.hint;
    if (crisis) history.replaceState(null, "", `#${id}`);
    persist(); nav("map"); render(data); notice("message", crisis?.notice ?? "");
  } catch (e) { tier.value = save.tier; notice("message", message(e)); announce(el("message"), message(e)); }
  finally { setBusy(false); }
}
const phaseNames = ["Read the evidence", "Name the cause", "Repair the blueprint"];
function render(data: Level) {
  editor?.destroy(); editor = undefined;
  const boss = isBoss(data.id), phase = card?.phase ?? 1, districtInfo = districts[chapterOf(data.id) - 1];
  screen.innerHTML = `<button id="back" class="map-link">&larr; Charter map</button>
    <div class="level-title"><p class="eyebrow" id="level-number"></p><h1 id="title"></h1></div>
    ${boss ? `<div class="crisis-bar"><div><p class="eyebrow">Crisis ledger</p><h2 id="phase-title">Phase ${phase} of 3 &middot; ${phaseNames[phase - 1]}</h2></div>
      <button class="quiet" id="restart-boss">Restart crisis</button></div>` : ""}
    <div class="work-grid"><aside class="brief"><p class="eyebrow">${boss ? "Crisis dispatch" : "Field orders"}</p><p id="story"></p>
      ${boss ? '<p class="threat" id="threat"></p>' : ""}<h2>${boss && phase < 3 ? "The symptom" : "The goal"}</h2><p id="goal"></p>
      <div id="concept-wrap"><h3>Survey note</h3><p id="concept"></p></div>
      <div id="hints"><h3>Field hint</h3><p id="hint-text"></p><button class="quiet" id="hint"></button></div></aside>
    <article class="workbench" id="work"></article></div>`;
  el("level-number").textContent = `${districtInfo.name} / ${data.id} / ${data.tier} tier${data.kind === "trial" ? " / Veteran trial · optional, harder · 5 XP once" : ""}`;
  el("title").textContent = data.title; el("goal").textContent = card?.phase === 3 ? card.goal : data.goal;
  el("story").textContent = data.story ?? ""; el("story").hidden = !data.story;
  el("concept-wrap").hidden = !data.concept_card; el("concept").textContent = data.concept_card ?? "";
  if (boss) {
    el("threat").textContent = save.completed.includes(data.id) ? "District secured. Revisit this crisis for practice." : districtInfo.threat;
    el("restart-boss").onclick = () => {
      if (busy || !confirm("Return to phase 1 on this tier? Your selections, repair draft and earned XP will be kept.")) return;
      void openLevel(data.id, data.tier, true);
    };
  }
  paintHint(); el("hint").onclick = () => void buyHint();
  el("back").onclick = () => { if (!busy) { notice("message", ""); home(); } };
  if (boss && card?.phase !== 3) questionDesk(data);
  else blueprintDesk(data, card?.phase === 3 ? card : data);
  heading(`${data.title}. ${boss ? `Phase ${phase} of 3: ${phaseNames[phase - 1]}.` : data.kind === "trial" ? "Optional veteran trial." : "Field orders."}`, boss ? "phase-title" : "title");
}
function questionSelect(select: HTMLSelectElement, q: Question, chosen?: number | null) {
  select.add(new Option("Choose a finding…", ""));
  q.choices.forEach((s, i) => select.add(new Option(s, String(i))));
  select.value = chosen == null ? "" : String(chosen);
}
function questionDesk(data: Level) {
  const key = slot(data.id, data.tier), track = save.bosses[key]!, sheet = card;
  if (sheet?.phase === 3) return;
  const phase = sheet?.phase ?? 1;
  el("work").innerHTML = `<div class="desk-heading"><p class="eyebrow">${phase === 1 ? "Evidence desk" : "Diagnosis desk"}</p>
    <h2>${phase === 1 ? "Examine the incident" : "File your diagnosis"}</h2></div>
    ${!sheet ? `<div class="question-body"><p>Only the symptom is known. Request the incident record before drawing a conclusion.</p>
      <button id="collect" class="secondary">Collect evidence</button></div>` :
    `<div class="question-body"><details id="log-panel" ${phase === 1 ? "open" : ""}><summary>Incident log</summary><pre id="log"></pre></details>
      <div id="questions"></div><button id="send-answers" class="primary">${phase === 1 ? "Submit evidence" : "Submit diagnosis"}</button></div>`}
    <div id="phase-feedback" class="phase-feedback"></div>`;
  const feedback = el("phase-feedback");
  if (!sheet) {
    el("collect").onclick = async () => {
      if (busy) return;
      setBusy(true);
      try {
        const found = await evidence(data.id, data.tier);
        track.receipts[1] = found.receipt; data.log = found.log; card = found;
        persist(); render(data); notice("message", "");
      } catch (e) { feedback.textContent = message(e); announce(feedback, message(e)); } finally { setBusy(false); }
    };
    return;
  }
  el("log").textContent = sheet.log ?? data.log ?? ""; el("log-panel").hidden = !el("log").textContent;
  const picks = track.choices[phase] ?? [];
  sheet.questions.forEach((q, i) => {
    const label = document.createElement("label"), text = document.createElement("span"), sel = document.createElement("select");
    text.textContent = `${i + 1}. ${q.prompt}`; questionSelect(sel, q, picks[i]);
    label.append(text, sel); el("questions").append(label);
    sel.onchange = () => {
      track.choices[phase] = Array.from(el("questions").querySelectorAll("select"), s => s.value === "" ? null : Number(s.value));
      persist(); feedback.replaceChildren(); delete feedback.dataset.state;
    };
  });
  el("send-answers").onclick = async () => {
    if (busy) return;
    const selected = track.choices[phase] ?? [];
    if (selected.length !== sheet.questions.length || !selected.every((v): v is number => v !== null)) {
      feedback.textContent = "Choose one finding for every question before submitting."; announce(feedback, feedback.textContent); return;
    }
    setBusy(true); notice("message", "");
    try {
      const result = await answers(data.id, data.tier, phase, sheet.receipt, selected);
      if (!result.passed) {
        const real = document.createElement("strong"), help = document.createElement("p");
        real.textContent = result.message;
        help.textContent = phase === 1 ? "At least one finding does not match the record. Compare the log, change a choice and retry." :
          "At least one cause does not explain the evidence. Revise your diagnosis and retry.";
        feedback.replaceChildren(real, help); feedback.dataset.state = "fail";
        announce(feedback, `${result.message} ${help.textContent}`);
      } else {
        if (result.phase !== phase + 1 || !result.receipt) throw new Error("The checker did not issue the next phase.");
        track.phase = result.phase; track.receipts[result.phase] = result.receipt; card = result;
        persist(); render(data);
      }
    } catch (e) { feedback.textContent = message(e); announce(feedback, message(e)); } finally { setBusy(false); }
  };
}
function blueprintDesk(data: Level, blueprint: Blueprint) {
  const key = scope(data), first = blueprint.edit_file ?? "main.tf";
  const starters: Files = { [first]: blueprint.starter_code, ...blueprint.extra_files };
  let active = first;
  el("work").innerHTML = `<div class="file-tab"><strong id="active-file"></strong><select id="file-select" aria-label="Editable file" hidden></select>
    <button class="quiet" id="restore">Restore starter code</button></div>
    <div id="editor"></div><details id="readonly" class="inset" hidden><summary>Signed caller &middot; read only</summary><pre></pre></details>
    <div id="state-panel" class="inset" hidden><button class="quiet" id="read-state">Inspect fixture state</button><pre id="state-output" hidden></pre></div>
    <label id="lock-panel" class="inset" hidden><span></span><select id="lock-answer"></select></label>
    <div class="actions"><button id="plan" class="secondary">${offline ? "Preview structure" : "Plan"}</button><button id="apply" class="primary">${offline ? "Claim structurally" : "Apply to map"}</button>
    <small>${offline ? "Quick structural check (no Terraform)" : data.lock_question ? "Structure only. No remote backend is opened." : "Local plan only. Nothing is deployed."}</small></div>
    <div id="result" class="result" role="region" aria-label="Checker dispatch"><p class="eyebrow">${offline ? `Structural check / ${data.tier} tier` : "Checker dispatch"}</p><strong id="summary">Awaiting a blueprint.</strong>
    <p id="detail"></p><p id="grade-advice"></p><details id="transcript" hidden><summary>Full checker output</summary><pre id="raw"></pre></details></div>`;
  const files = el<HTMLSelectElement>("file-select");
  for (const path of Object.keys(starters)) files.add(new Option(path, path));
  files.hidden = files.length === 1; el("active-file").hidden = !files.hidden;
  function edit(path: string) {
    editor?.destroy(); active = path; el("active-file").textContent = path;
    editor = createEditor(el("editor"), save.drafts[key]?.[path] ?? starters[path], code => {
      (save.drafts[key] ??= {})[path] = code; persist();
    });
  }
  edit(first); files.onchange = () => edit(files.value);
  if (blueprint.readonly_files) {
    el("readonly").hidden = false;
    el("readonly").querySelector("pre")!.textContent = Object.entries(blueprint.readonly_files).map(([p, text]) => `${p}\n${text}`).join("\n");
  }
  if (data.state_viewer) {
    el("state-panel").hidden = false;
    el("read-state").onclick = async () => {
      if (busy) return;
      setBusy(true); const out = el("state-output"); out.hidden = false; out.textContent = "Reading disposable fixture…";
      try {
        const v = await fixtureState(data.id); out.textContent = `Fixture: ${v.address}\n\nterraform state list\n${v.list}\n\nterraform state show\n${v.show}`;
      } catch (e) { out.textContent = message(e); } finally { setBusy(false); announce(out, out.textContent || "Fixture read."); }
    };
  }
  const lock = el<HTMLSelectElement>("lock-answer");
  if (data.lock_question) {
    el("lock-panel").hidden = false; el("lock-panel").querySelector("span")!.textContent = data.lock_question.prompt;
    questionSelect(lock, data.lock_question);
    lock.value = save.drafts[key]?.["lock-answer.txt"] ?? "";
    lock.onchange = () => {
      const draft = save.drafts[key] ??= {};
      if (lock.value) draft["lock-answer.txt"] = lock.value; else delete draft["lock-answer.txt"];
      persist();
    };
  }
  el("restore").onclick = () => {
    if (!busy && editor && (editor.text() === starters[active] || confirm(`Replace this tier’s draft for ${active} with its starter code?`))) {
      editor.set(starters[active]); notice("message", "Starter code restored for this tier."); announce(el("message"), el("message").textContent!);
    }
  };
  function submission() {
    const out: Files = {};
    for (const path of Object.keys(starters)) out[path] = save.drafts[key]?.[path] ?? starters[path];
    if (data.lock_question && lock.value) out["lock-answer.txt"] = lock.value;
    return out;
  }
  el("plan").onclick = () => void grade(false, submission()); el("apply").onclick = () => void grade(true, submission());
}
function paintHint() {
  if (!level) return;
  const h = save.hints[scope(level)];
  el("hints").hidden = level.tier === "expert";
  el("hint-text").textContent = h ? `${h.layer} / ${level.hint_count} · ${h.hint}` : "Ask the survey office for a nudge.";
  el("hint").textContent = h?.remaining === 0 ? "All hints revealed" : `Next hint · ${h?.xp_cost ?? 1} XP`;
}
async function buyHint() {
  if (!level || busy || level.tier === "expert") return;
  const { id, tier: difficulty } = level, key = scope(level), old = save.hints[key], trial = level.kind === "trial";
  if (old?.remaining === 0) return;
  setBusy(true); notice("message", "");
  try {
    let h: Hint;
    async function replayHints() {
      let replay = await nextHint(id, difficulty, undefined, trial);
      while (replay.layer < old!.layer) replay = await nextHint(id, difficulty, replay.cursor, trial);
      return nextHint(id, difficulty, replay.cursor, trial);
    }
    if (offline) h = staticHint(id, (old?.layer ?? 0) + 1);
    else if (old?.cursor === null) h = await replayHints();
    else {
      try { h = await nextHint(id, difficulty, old?.cursor, trial); }
      catch (e) {
        if (!(e instanceof CheckerError) || e.code !== "invalid_cursor" || !old) throw e;
        h = await replayHints();
      }
    }
    save.hints[key] = h; save.xp = Math.max(0, save.xp - h.xp_cost); persist(); paintHint(); announce(el("hint-text"), h.hint);
  } catch (e) { notice("message", message(e)); announce(el("message"), message(e)); } finally { setBusy(false); }
}
const advice: Record<string, string> = {
  safety: "This configuration uses something the quest does not allow.",
  validate: "Terraform could not read this resource as written.",
  checks: "The plan works, but it does not meet the field order yet.",
  sandbox: "The checker stopped; this is not a wrong answer.",
};
function showGrade(data: Grade, apply: boolean, id: Region, trial: boolean) {
  if (typeof data.passed !== "boolean" || !Array.isArray(data.stages) || !data.stages.length)
    throw new Error("The checker returned an incomplete grade. No region was claimed.");
  const plan = data.stages.find(s => s.name === "plan" && s.status === "pass");
  const failed = data.stages.find(s => s.status === "error" || s.status === "fail");
  const last = data.stages.at(-1)!;
  const structural = id === "L08" && data.stages.some(s => s.name === "validate" && s.status === "pass");
  const verified = data.passed && (id === "L08" ? structural : !!plan) && !failed && last.name === "checks" && last.status === "pass";
  let title: string, detail: string;
  if (!apply && plan && id !== "L08") {
    title = "Plan preview · nothing claimed";
    detail = plan.output?.split("\n").map(l => l.trim()).filter(l => /^(# |Plan:|No changes\.)/.test(l)).join("\n") || plan.message;
  } else if (failed) {
    const help = id === "L08" && failed.name === "checks" ? "The backend structure or lock answer does not match the field order." :
      advice[failed.name] ?? "The checker could not finish this blueprint.";
    title = isBoss(id) ? "Repair not accepted" : help;
    const prefix = failed.name === "validate" ? "Terraform diagnostic · validate" : failed.name;
    detail = `${prefix}: ${failed.message}${failed.output?.trim() && failed.output.trim() !== failed.message ? "\n" + failed.output.trim() : ""}`;
    if (isBoss(id)) el("grade-advice").textContent = `${help} Edit the file and retry, or restore its starter.`;
  } else if (!apply && structural && verified) {
    title = "Structure preview · nothing claimed"; detail = last.message;
  } else if (apply && verified) {
    const upgrading = !trial && save.ledger[id]?.verified === "structural";
    const reward = claim(save, id, trial); persist();
    const what = trial ? "Veteran trial" : isBoss(id) ? "Crisis" : "Region", action = trial || isBoss(id) ? "cleared" : "claimed";
    title = upgrading ? "Region now Terraform-verified · no extra XP" : reward ? `${what} ${action} · +${reward} XP` : `${what} already ${action} · no extra XP`;
    detail = last.message;
    if (isBoss(id)) el("threat").textContent = "District secured. Return to the charter map to see the cleared crisis.";
  } else { throw new Error("The checker did not confirm the expected stages. No region was claimed."); }
  el("result").dataset.state = failed && (apply || !plan) ? "fail" : "pass";
  el("summary").textContent = title; el("detail").textContent = detail;
  el("raw").textContent = data.stages.map(s => `${s.name} · ${s.status}\n${s.message}${s.output ? "\n" + s.output.trim() : ""}`).join("\n\n");
  el("transcript").hidden = false;
  if (id === "B05" && verified && apply) closeSurvey({ title, detail, raw: el("raw").textContent! });
  else announce(el("result"), `${title}. ${failed && apply ? failed.message : last.message}`);
}
async function grade(apply: boolean, files: Files) {
  if (busy || !editor || !level) return;
  const { id, tier: difficulty } = level, trial = level.kind === "trial";
  if (offline) {
    const r = structuralCheck(!trial ? content.rules[id] : undefined, files);
    const xp = r.passed && apply ? claim(save, id, false, "structural") : 0;
    if (xp) persist();
    const title = !r.passed ? "Structural check did not pass" : !apply ? "Structural preview · nothing claimed" :
      xp ? `Structurally checked · +${xp} XP` : "Structural check passed · no extra XP";
    el("result").dataset.state = r.passed ? "pass" : "fail"; el("summary").textContent = title;
    el("detail").textContent = r.message; el("grade-advice").textContent = r.passed && apply ? upgradeNote : "Quick structural check (no Terraform).";
    el("transcript").hidden = true; announce(el("result"), `${title}. ${r.message}`); return;
  }
  setBusy(true); notice("message", ""); el("result").dataset.state = "busy";
  el("summary").textContent = "Checking your blueprint…";
  el("detail").textContent = "Checking can take up to a minute. Your draft is safe.";
  el("grade-advice").textContent = "";
  el("transcript").hidden = true; el<HTMLDetailsElement>("transcript").open = false;
  try {
    const result = card?.phase === 3 ? await repair(id, difficulty, card.receipt, files) : await submit(id, difficulty, files, trial);
    showGrade(result, apply, id, trial);
  }
  catch (e) { el("result").dataset.state = "fail"; el("summary").textContent = "No reward was claimed."; el("detail").textContent = message(e); announce(el("result"), message(e)); }
  finally { setBusy(false); }
}
function welcome() {
  leaveDesk(); nav("quiz");
  screen.innerHTML = `<section id="welcome" class="folio-panel"><p class="eyebrow">Survey office / Placement</p>
    <h1>${save.quiz ? "Revisit placement" : "Choose your starting shore"}</h1>
    <p class="intro">${offline ? "Placement is unavailable in static mode. The full checker selects and scores the questions; the answer key is not downloaded." : "Six short Terraform questions suggest a tier and a district. The next question adapts to your answer. The survey awards no XP."}</p>
    <div class="field-slip"><b>Prefer to explore?</b><p>${save.quiz ? "Your claims, open districts and balance stay in your charter." :
    offline ? "Start in Foundations on Guided. You can take placement later with the local checker." :
    "Skip placement to start in Foundations on Guided. You can retake it from the office menu at any time."}</p></div>
    <div class="screen-actions">${offline ? "" : '<button class="primary" id="quiz-start">Start placement quiz</button>'}
    <button class="secondary" id="quiz-skip">${save.quiz ? "Return to map" : "Skip quiz · start Guided"}</button></div></section>`;
  el("quiz-skip").onclick = () => {
    if (busy) return;
    if (!save.quiz) { save.quiz = { source: "skip" }; save.tier = "guided"; district = 1; persist(); }
    home();
  };
  if (!offline) el("quiz-start").onclick = async () => {
    if (busy) return;
    setBusy(true);
    try { quizQuestion(await startQuiz()); }
    catch (e) { notice("message", message(e)); announce(el("message"), message(e)); }
    finally { setBusy(false); }
  };
  heading(offline ? "Static mode. Placement needs the real checker. Continue to the map." : "Placement. Take six questions or return to the map.");
}
function quizQuestion(sheet: QuizSheet) {
  const { question, number, total } = sheet;
  screen.innerHTML = `<section class="folio-panel"><p class="eyebrow">Placement / Question ${number} of ${total}</p>
    <h1 id="quiz-heading"></h1><label class="quiz-field"><span>Your answer</span><select id="quiz-choice"></select></label>
    <p id="choice-note" class="choice-note"></p><div class="screen-actions"><button id="quiz-submit" class="primary">Submit answer</button>
    <button id="quiz-skip" class="quiet">Leave quiz</button></div></section>`;
  el("quiz-heading").textContent = question.prompt;
  const select = el<HTMLSelectElement>("quiz-choice"); questionSelect(select, question);
  select.onchange = () => { el("choice-note").textContent = select.value === "" ? "" : question.choices[Number(select.value)]; };
  el("quiz-skip").onclick = () => { if (!busy) { if (save.quiz) home(); else welcome(); } };
  el("quiz-submit").onclick = async () => {
    if (busy) return;
    if (select.value === "") { notice("message", "Choose an answer before submitting."); announce(el("message"), el("message").textContent!); return; }
    setBusy(true); notice("message", "");
    try {
      const next = await answerQuiz(sheet.receipt, Number(select.value));
      if (!("result" in next)) { quizQuestion(next); return; }
      place(save, next.result); persist(); nav("quiz");
      district = next.result.intended_chapter; overview = false;
      screen.innerHTML = `<section id="quiz-result" tabindex="-1" class="folio-panel"><p class="eyebrow">Placement / Six answers recorded</p>
        <h1>Survey recommendation</h1><p class="recommendation"></p><p class="intro">Your tier can be changed at any time. Earlier districts stay open; no region was claimed and no XP was awarded by placement.</p>
        <button id="enter-map" class="primary">Enter recommended district</button></section>`;
      const rec = `${next.result.recommended_tier} tier · District ${district}: ${districts[district - 1].name}`;
      screen.querySelector(".recommendation")!.textContent = rec; el("enter-map").onclick = () => home();
      heading(`Placement complete. ${rec}.`, "quiz-result");
    } catch (e) {
      welcome(); notice("message", `${message(e)} Start the quiz again; your progress is safe.`); announce(el("message"), el("message").textContent!);
    } finally { setBusy(false); }
  };
  heading(`Placement question ${number} of ${total}. ${question.prompt}`, "quiz-heading");
}
async function library(where: "book" | "journal") {
  if (busy) return;
  leaveDesk(); nav(where); setBusy(true);
  try {
    if (where === "book") await spellbook(screen, save, id => void openLevel(id, save.tier), offline);
    else await journal(screen, save, offline);
    heading(where === "book" ? "Spellbook. Field notes from your claims." : "Field journal. Read-only record of your awards.");
  } catch (e) { home(); notice("message", message(e)); announce(el("message"), message(e)); }
  finally { setBusy(false); }
}
function closeSurvey(result?: { title: string; detail: string; raw: string }) {
  if (!save.completed.includes("B05")) return;
  leaveDesk(); nav("ending");
  ending(screen, save, () => home(), () => void library("journal"), () => {
    save.tier = tiers[Math.min(tiers.length - 1, tiers.indexOf(save.tier) + 1)]; district = 1; overview = false; persist(); home();
    notice("message", `Replaying on ${save.tier}. All prior claims and XP are kept.`);
  }, result);
  heading(`${result ? result.title + ". " : ""}Closing survey. ${save.completed.length} claims; ${save.xp} XP.`, "ending");
}
el("menu-map").onclick = () => { if (!busy) home(); };
el("menu-book").onclick = () => void library("book");
el("menu-journal").onclick = () => void library("journal");
el("menu-quiz").onclick = () => { if (!busy) welcome(); };
el("menu-ending").onclick = () => { if (!busy) closeSurvey(); };
tier.onchange = () => {
  const wanted = tier.value as Tier;
  if (level) { void openLevel(level.id, wanted, false, level.kind === "trial"); }
  else { save.tier = wanted; persist(); if (el("ending")) closeSurvey(); notice("message", `Tier set to ${wanted}.`); }
};
el("export").onclick = () => {
  try {
    const url = URL.createObjectURL(new Blob([exportSave(save)], { type: "application/json" }));
    const a = document.createElement("a"); a.href = url; a.download = "terraform-quest-save.json"; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000); notice("message", "Browser save exported."); announce(el("message"), "Browser save exported.");
  } catch (e) { notice("message", message(e)); announce(el("message"), message(e)); }
};
el("import").onclick = () => file.click();
file.onchange = async () => {
  const f = file.files?.[0]; file.value = ""; if (!f || busy) return;
  setBusy(true);
  try {
    const imported = await importSave(f);
    if (window.confirm("Replace your current browser progress with this save?")) {
      save = imported; district = save.unlockedChapter; overview = false; persist(); if (save.quiz) home(); else welcome();
      notice("message", "Save imported. Your charter is ready."); announce(el("message"), el("message").textContent!);
    }
  } catch (e) { notice("message", message(e)); announce(el("message"), message(e)); } finally { setBusy(false); }
};
el("xp").textContent = `${save.xp} XP`; tier.value = save.tier; notice("storage", storage.notice);
async function connect(first = false) {
  if (busy) return;
  setBusy(true);
  const next = await detectChecker(), changed = offline !== (next === "static");
  offline = next === "static"; el("static-banner").hidden = !offline; el("mode-label").textContent = offline ? "Static mode" : "Local checker";
  setBusy(false);
  if (first || changed) {
    const bookmarked = first && regions.find(id => isBoss(id) && location.hash === `#${id}` && canEnter(save, id));
    district = save.unlockedChapter; overview = false;
    if (save.quiz) home(!first); else welcome();
    if (bookmarked) void openLevel(bookmarked, save.tier);
  }
  if (!first) { notice("message", offline ? "Static mode. No live checker detected." : "Local checker detected. Claims require a real passing Apply."); announce(el("message"), el("message").textContent!); }
}
el("detect").onclick = () => void connect();
void connect(true);
