import content from "virtual:quest-content";
import { districtCatalog, levelView } from "./api";
import { upgradeNote } from "./static";
import { districts } from "./map";
import { chapterOf, hintRequests, isBoss, regions, tiers, type Region, type Save } from "./save";

const text = (tag: string, value: string) => {
  const node = document.createElement(tag); node.textContent = value; return node;
};
const cards = new Map<Region, string>();
let titles: Map<Region, string> | undefined;
async function catalog(offline: boolean) {
  if (offline) return new Map(regions.map(id => [id, content.notes[id].title]));
  if (!titles) {
    const all = (await Promise.all(districts.map((_, n) => districtCatalog(n + 1)))).flat();
    titles = new Map(all.map(q => [q.id, q.title]));
  }
  return titles;
}
export async function spellbook(screen: HTMLElement, save: Save, open: (id: Region) => void, offline: boolean) {
  const entries = await Promise.all(save.completed.map(async id => {
    if (!offline && !cards.has(id)) {
      const { concept_card } = await levelView(id, "guided");
      if (!concept_card) throw new Error(`The checker did not supply the concept card for ${id}.`);
      cards.set(id, concept_card);
    }
    return id;
  }));
  const labels = await catalog(offline);
  screen.innerHTML = `<section id="spellbook"><p class="eyebrow">Survey office / Reference</p><h1>Spellbook</h1>
    <p class="intro">Each claim adds its field note. Unvisited entries show only the concepts ahead.</p><div class="book-grid"></div></section>`;
  const grid = screen.querySelector(".book-grid")!;
  for (const id of regions) {
    const item = document.createElement("article"), known = entries.includes(id);
    item.className = `leaf ${known ? "known" : "unmet"}`;
    item.append(text("h2", content.notes[id].concepts.join(" · ")));
    if (known) {
      const link = document.createElement("a");
      link.href = `#${id}`; link.dataset.level = id; link.textContent = `Revisit ${labels.get(id) ?? id}`;
      link.onclick = e => { e.preventDefault(); open(id); };
      item.append(text("p", offline ? content.notes[id].card : cards.get(id)!));
      if (save.ledger[id]?.verified === "structural") item.append(text("p", "Structurally checked · no Terraform"));
      item.append(link);
    }
    grid.append(item);
  }
}
export async function journal(screen: HTMLElement, save: Save, offline: boolean) {
  const labels = await catalog(offline);
  screen.innerHTML = `<section id="journal"><p class="eyebrow">Survey office / Record</p><h1>Field journal</h1>
    <p class="intro">First clears earn XP once. Hints count explicit requests on all tiers; the free Guided hint does not count.</p>
    <p class="ledger-note"></p><ol class="ledger"></ol></section>`;
  const note = screen.querySelector(".ledger-note")!;
  const rows: [Region, boolean][] = [...save.completed.map(id => [id, false] as [Region, boolean]),
    ...Object.keys(save.trials).map(id => [id as Region, true] as [Region, boolean])];
  if (!rows.length) note.textContent = offline ? "No claims yet. Claim a covered region structurally to open this journal." :
    "No claims yet. Your first passing Apply will open this journal.";
  else if (Object.values(save.ledger).some(e => e?.tier === null)) note.textContent = "Earlier saves recorded claims and balance, but not the tier or XP of each award. Those entries are marked Not recorded.";
  else note.remove();
  for (const [id, trial] of rows) {
    const item = document.createElement("li"), award = trial ? save.trials[id] : save.ledger[id], hints = hintRequests(save, id, trial);
    const label = `${labels.get(id) ?? id}${trial ? " · veteran trial" : ""}`;
    item.append(text("small", `${districts[chapterOf(id) - 1].name} / ${id} / ${trial ? "Optional trial" : isBoss(id) ? "Crisis" : "Region"}`),
      text("h2", label), text("p", `${award?.tier ? `${award.tier} · +${award.xp} XP` : "Tier and earned XP: Not recorded"} · Hints requested: ${hints}`),
      text("small", award?.verified === "structural" ? "Structurally checked · no Terraform" : "Terraform-verified"));
    screen.querySelector(".ledger")!.append(item);
  }
  if (Object.values(save.ledger).some(a => a?.verified === "structural")) screen.querySelector("#journal")!.append(text("p", upgradeNote));
}
const seal = `<svg class="closing-seal" viewBox="0 0 270 190" role="img" aria-label="A survey flag over five linked islands">
  <rect x="1" y="1" width="268" height="188" rx="9" fill="#c6d9cd" stroke="#455f50"/>
  <g stroke="#53694f" stroke-width="2" fill="#a5be8d"><path d="m18 72 20-23 26-8 22 17-11 20-30 3-13 8Z"/>
  <path d="m98 47 17-16 21 3 12 13-16 13-18-4-10 4Z"/><path d="m177 64 21-24 24 6 22 21-9 13-41 3Z"/>
  <path d="m44 130 23-22 26-1 20 17-14 16-33 8Z"/><path d="m143 140 38-35 42 13 12 20-21 17-43 1Z"/></g>
  <path d="M47 64q32-32 75-20t91 18q42 46-29 65t-106 0" fill="none" stroke="#435e50" stroke-width="2" stroke-dasharray="4 5"/>
  <path d="M181 130V70m0 1 36 7-35 15" fill="#e1ae57" stroke="#264e40" stroke-width="3"/>
  <path d="m21 168 5-7 5 7m-2-2 4-5 4 5m184-70q6-5 12 0t12 0" fill="none" stroke="#698978"/></svg>`;
export function ending(screen: HTMLElement, save: Save, back: () => void, read: () => void, replay: () => void,
  result?: { title: string; detail: string; raw: string }) {
  const awards = [...Object.values(save.ledger), ...Object.values(save.trials)], unknown = awards.filter(a => a?.tier == null).length;
  const hints = regions.reduce((s, id) => s + hintRequests(save, id) + hintRequests(save, id, true), 0);
  screen.innerHTML = `<section id="ending" tabindex="-1"><p class="eyebrow">Final folio / The empire survey</p><h1>The charter holds</h1>
    <div class="closing"><div>${seal}</div><div><h2>The last bridge stays open.</h2><p>The guilds have new blueprints, but the stores on their shores are still the same stores. The surveyors fold the map and leave their notes for the next crew.</p>
    <p><strong>Nothing was deployed anywhere. Nothing cost money.</strong></p></div></div>
    <div class="tallies"><p><b>${save.completed.length} / 15</b>regions and crises claimed</p><p><b>${save.xp} XP</b>current balance</p>
    <p><b>${Object.keys(save.trials).length} / 5</b>optional trials</p><p><b>${hints}</b>hints requested</p></div>
    <p id="tier-mix"></p><div class="screen-actions"><button class="primary" id="ending-journal">Read field journal</button>
    <button class="secondary" id="harder">${save.tier === "expert" ? "Play again on Expert" : "Play again on a harder tier"}</button>
    <button class="quiet" id="back">Return to charter map</button></div><p>Replay keeps your save and previous rewards.</p>
    ${result ? '<div id="result" class="result" data-state="pass"><strong id="summary"></strong><p id="detail"></p><details><summary>Full checker output</summary><pre></pre></details></div>' : ""}</section>`;
  screen.querySelector("#tier-mix")!.textContent = "Award tier mix: " + tiers.map(t => `${t} ${awards.filter(a => a?.tier === t).length}`).join(" · ") +
    (unknown ? ` · not recorded ${unknown}` : "");
  const structural = Object.entries(save.ledger).filter(([, a]) => a?.verified === "structural").map(([id]) => id);
  if (structural.length) screen.querySelector("#tier-mix")!.after(text("p", `Structurally checked, not Terraform-verified: ${structural.join(", ")}. ${upgradeNote}`));
  if (result) {
    screen.querySelector("#summary")!.textContent = result.title; screen.querySelector("#detail")!.textContent = result.detail;
    screen.querySelector("pre")!.textContent = result.raw;
  }
  screen.querySelector("#back")!.addEventListener("click", back);
  screen.querySelector("#harder")!.addEventListener("click", replay);
  screen.querySelector("#ending-journal")!.addEventListener("click", read);
}
