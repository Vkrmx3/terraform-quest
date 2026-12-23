import { canEnter, regions, type Region } from "./save";

export const districts = [
  { name: "Foundations", pins: ["Storehouse", "Signpost Square", "Phantom Bucket"], dispatch: "A roof for the harvest", threat: "The well rattles. Until the Phantom Bucket is repaired, the road to Wiring stays closed.", glyph: "M5 31h30V16L20 6 5 16Zm9 0V20h10v11" },
  { name: "Wiring", pins: ["Road Network", "Gatehouse", "Circular Gate"], dispatch: "Lay a road to the gates", threat: "The two gates wait on each other. Break the cycle to open the road to Scale.", glyph: "M4 31h32M6 31V13h6v18m16 0V13h6v18M12 17q8-10 16 0M12 24q8-7 16 0" },
  { name: "Scale", pins: ["Barracks", "Workshop", "Broken Module"], dispatch: "Equip the guilds", threat: "Both guild orders are stalled. Repair their shared blueprint to reach the Archives.", glyph: "m3 30 9-17 10 17Zm16 0 10-19 9 19ZM10 30l3-6 3 6" },
  { name: "State", pins: ["Archives", "Vault", "Drifted Vault"], dispatch: "Recover the ledger", threat: "The vault and the ledger no longer agree. Reconcile them before the bridge can reopen.", glyph: "m4 14 16-8 16 8ZM6 32h28M9 29V17m7 12V17m8 12V17m7 12V17" },
  { name: "Production", pins: ["Broken Bridge", "Guild Hall", "Legacy Monolith"], dispatch: "Carry the charter forward", threat: "The refactor threatens four working stores. Keep them standing while the guilds separate their plans.", glyph: "M3 32h34M5 31V12h7v7h6v-6h5v6h6v-7h6v19M17 31v-6q3-5 6 0v6" },
];

const chart = `<svg class="terrain" viewBox="0 0 640 290" preserveAspectRatio="none" aria-hidden="true">
  <defs>
    <pattern id="water" width="21" height="11" patternUnits="userSpaceOnUse"><path d="M1 7q4-3 8 0t8 0" fill="none" stroke="#719e97" stroke-width="1"/></pattern>
    <pattern id="fog" width="9" height="9" patternUnits="userSpaceOnUse"><path d="m-2 2 4-4M0 9 9 0m-2 11 4-4" stroke="#8e9484" opacity=".34" fill="none"/></pattern>
    <g id="trees" fill="#699377" stroke="#486c55" stroke-width="1.5"><path d="m1 12 6-10 6 10h-4l5 8H0l5-8ZM17 17l5-9 5 9h-3l4 7H16l4-7Z"/></g>
    <g id="peaks" fill="#d2c7a6" stroke="#9e9174" stroke-width="1.4"><path d="m0 22 17-22 8 14 7-9 13 17Z"/><path d="m11 10 6-10 5 9-5-3Z" fill="#f3ecd8"/></g>
  </defs>
  <rect width="640" height="290" fill="#b9d1c5"/><rect width="640" height="290" fill="url(#water)"/>
  <path class="parcel p1" d="m23 38 59-18 83 11 46-17 63 18 2 40-30 29 18 44-18 31 16 32-24 34-51 9-37 18-51-13-41 5-27-15-28 2 17-32-12-34 20-30-14-35 15-23-14-30Z"/>
  <path class="parcel p2" d="m279 31 45-18 59 12 43-7 32 13 19 24-19 31 13 26-28 31-50-1-40 21-33-10-49 10 14-22-16-40 26-29Z"/>
  <path class="parcel crisis" d="m469 137 30-28 28 5 31-19 43 12 19 34-8 39 15 28-23 19-4 31-32 7-19-9-53 20-33-17-48 5-24-24 10-35-27-29 30-23Z"/>
  <path class="veil f2" d="m279 31 45-18 59 12 43-7 32 13 19 24-19 31 13 26-28 31-50-1-40 21-33-10-49 10 14-22-16-40 26-29Z"/>
  <path class="veil f3" d="m469 137 30-28 28 5 31-19 43 12 19 34-8 39 15 28-23 19-4 31-32 7-19-9-53 20-33-17-48 5-24-24 10-35-27-29 30-23Z"/>
  <g fill="none" stroke="#688978" stroke-width="2" opacity=".48"><path d="M39 59q73-33 113-12t87-2m-196 11q68-24 103-8t72-2M44 210q41 16 72 8t61 12m-117-13q36 11 66 6t45 10M300 112q23 7 28-5m172 125 35 6 46-14"/></g>
  <path d="M130 160q83-75 132-42t96-43q-2 40 77 58t83 62" fill="none" stroke="#594d35" stroke-width="2.5" stroke-dasharray="4 7"/>
  <g><use href="#trees" x="48" y="74"/><use href="#trees" x="174" y="192"/><use href="#trees" x="189" y="179"/><use href="#peaks" x="188" y="43"/><use href="#peaks" x="382" y="22"/><use href="#trees" x="420" y="99"/><use href="#peaks" x="544" y="127"/></g>
  <g transform="translate(590 45)" stroke="#375951" fill="none"><circle r="18" stroke-dasharray="2 3"/><path d="m0-16 5 16-5-3-5 3Z" fill="#375951"/><path d="m0 16 5-16-5 3-5-3Z"/></g>
</svg>`;

const empire = `<svg class="empire-terrain" viewBox="0 0 960 330" preserveAspectRatio="none" aria-hidden="true">
  <defs><pattern id="tides" width="32" height="18" patternUnits="userSpaceOnUse"><path d="M4 10q5-4 10 0t10 0" fill="none" stroke="#90b5a7"/></pattern></defs>
  <rect width="960" height="330" fill="#bfd6c9"/><rect width="960" height="330" fill="url(#tides)"/>
  <g stroke="#9eaa8e" stroke-width="2" fill="#e1dcba"><path d="M8 31 52 12l54 6 35-12 72 8 45-7 49 18-14 40 14 29-20 27-48 18-67-9-33 13-65-5-51 9-21-26 20-41Z"/>
  <path d="m337 10 52 13 42-16 85 10 33-11 71 24-19 39 22 32-26 34-48-8-56 17-64-14-35 10-57-17 10-36-17-24Z"/>
  <path d="m655 23 43-12 46 8 48-15 58 13 46-5 59 19-16 43 12 35-45 30-58-8-63 14-50-15-58 5-31-30 20-31Z"/>
  <path d="m147 203 44-27 53 5 35-18 77 17 61-4 62 47-20 41 13 21-48 33-51-7-60 12-51-19-62 7-44-31 13-39Z"/>
  <path d="m513 216 55-32 57 3 39-20 65 15 73-3 52 36-16 40 11 31-40 29-65-7-55 16-64-18-48 11-68-22 19-42Z"/></g>
  <path d="M107 74q181 74 346 3t375-1q97 100-134 162t-393 5" stroke="#758a71" stroke-width="2.5" stroke-dasharray="5 7" fill="none"/>
</svg>`;
const folio = (n: number) => String(n).padStart(2, "0");
const seal = (i: number) => `<svg class="seal" viewBox="0 0 40 40" aria-hidden="true"><path d="${districts[i].glyph}" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
export function drawMap(screen: HTMLElement, completed: Region[], chapter: number, overview: boolean,
  open: (id: Region) => void, select: (n: number) => void, toggle: () => void) {
  const i = chapter - 1, d = districts[i], ids = regions.slice(i * 3, i * 3 + 3);
  const count = ids.filter(id => completed.includes(id)).length, crisis = count === 2;
  const next = Math.min(count, 2), onward = count === 3 && chapter < districts.length;
  const nav = districts.map((entry, n) => {
    const earned = Math.min(3, Math.max(0, completed.length - 3 * n)), locked = completed.length < 3 * n;
    const status = locked ? "In fog" : earned === 3 ? "Crisis cleared" : earned === 2 ? "Crisis active" : `${earned} / 2 regions`;
    return `<button id="district-${n + 1}" class="district ${locked ? "mist" : earned === 2 ? "alert" : ""}"
      ${locked ? "disabled" : ""} ${!overview && n === i ? 'aria-current="location"' : ""}>${seal(n)}
      <span><small>District ${folio(n + 1)}</small><b>${entry.name}</b>${overview ? `<em>${entry.pins.join(" &middot; ")}</em>` : ""}</span>
      <strong>${status}</strong></button>`;
  }).join("");
  const pins = ids.map((id, p) => {
    const done = completed.includes(id), available = canEnter(completed, id);
    const label = done ? (p === 2 ? "Crisis cleared" : "Claimed") : available ? (p === 2 ? "Face crisis" : "Claimable") : p === 2 ? "Locked crisis" : "In fog";
    return `<button id="${id.toLowerCase()}" class="pin pin${p + 1} ${done ? "claimed" : available ? (p === 2 ? "danger" : "ready") : "fogged"}" ${available ? "" : "disabled"}>
      <b>${d.pins[p]}</b><small>${label}</small></button>`;
  }).join("");
  screen.innerHTML = `<div class="page-heading"><div><p class="eyebrow">Field atlas &nbsp; / &nbsp; ${overview ? "Five districts" : `Chapter ${folio(chapter)}`}</p>
    <h1>${overview ? "The empire survey" : "The charter map"}</h1><p>${overview ? "Each cleared crisis opens the road to the next district." : `Chart the ${d.name} district, one working blueprint at a time.`}</p></div>
    <button class="secondary map-toggle" id="atlas-toggle">${overview ? "District map" : "Full empire map"}</button></div>
    ${overview ? "" : `<div class="map-grid"><article class="chart-card"><div class="chart-head"><span class="eyebrow">${d.name} / Territory survey</span><strong>${Math.min(2, count)} / 2 regions claimed</strong></div>
      <div class="chart district-${chapter} ${count > 0 ? "has-l01" : ""} ${count > 1 ? "has-l02" : ""} ${crisis ? "at-risk" : count === 3 ? "has-boss" : ""}">${chart}${pins}</div>
      <div class="legend"><span><i class="swatch ready"></i>Claimable</span><span><i class="swatch claimed"></i>Claimed</span><span><i class="swatch fogged"></i>In fog</span></div></article>
      <aside class="orders ${crisis ? "alert" : ""}"><p class="eyebrow">${crisis ? "Crisis dispatch" : "Dispatch"} / ${folio(chapter)}</p>
      <h2>${crisis ? d.pins[2] : count === 3 ? "District secured" : count === 1 ? d.pins[1] : d.dispatch}</h2>
      <p>${crisis ? d.threat : count === 3 ? (onward ? `The road to ${districts[i + 1].name} is open. Your claimed regions can still be revisited.` : "All five districts are secured. Each blueprint and crisis remains open for practice.") : `Claim ${d.pins[next]} to reach ${d.pins[next + 1]}. A region changes hands only after a passing Apply.`}</p>
      <button class="primary" id="orders">${onward ? `Survey ${districts[i + 1].name}` : `${count === 3 ? "Revisit" : crisis ? "Investigate" : "Enter"} ${d.pins[next]}`} &rarr;</button></aside></div>`}
    <nav class="district-nav ${overview ? "overview" : "strip"}" aria-label="Empire districts">${overview ? empire : ""}${nav}</nav>`;
  for (const id of ids) screen.querySelector(`#${id.toLowerCase()}`)?.addEventListener("click", () => open(id));
  districts.forEach((_, n) => screen.querySelector(`#district-${n + 1}`)!.addEventListener("click", () => select(n + 1)));
  screen.querySelector("#orders")?.addEventListener("click", () => onward ? select(chapter + 1) : open(ids[next]));
  screen.querySelector("#atlas-toggle")!.addEventListener("click", toggle);
}
