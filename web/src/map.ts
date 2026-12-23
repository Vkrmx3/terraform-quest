import type { Region } from "./save";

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
  <path class="veil" d="m469 137 30-28 28 5 31-19 43 12 19 34-8 39 15 28-23 19-4 31-32 7-19-9-53 20-33-17-48 5-24-24 10-35-27-29 30-23Z"/>
  <g fill="none" stroke="#688978" stroke-width="2" opacity=".48"><path d="M39 59q73-33 113-12t87-2m-196 11q68-24 103-8t72-2M44 210q41 16 72 8t61 12m-117-13q36 11 66 6t45 10M300 112q23 7 28-5m172 125 35 6 46-14"/></g>
  <path d="M130 160q83-75 132-42t96-43q-2 40 77 58t83 62" fill="none" stroke="#594d35" stroke-width="2.5" stroke-dasharray="4 7"/>
  <g><use href="#trees" x="48" y="74"/><use href="#trees" x="174" y="192"/><use href="#trees" x="189" y="179"/><use href="#peaks" x="188" y="43"/><use href="#peaks" x="382" y="22"/><use href="#trees" x="420" y="99"/><use href="#peaks" x="544" y="127"/></g>
  <g transform="translate(590 45)" stroke="#375951" fill="none"><circle r="18" stroke-dasharray="2 3"/><path d="m0-16 5 16-5-3-5 3Z" fill="#375951"/><path d="m0 16 5-16-5 3-5-3Z"/></g>
</svg>`;

export function drawMap(screen: HTMLElement, completed: Region[], open: (id: Region) => void) {
  const first = completed.includes("L01"), second = completed.includes("L02");
  screen.innerHTML = `<div class="page-heading"><div><p class="eyebrow">Field atlas &nbsp; / &nbsp; Chapter 01</p>
    <h1>The charter map</h1><p>Chart the Foundations district, one working Terraform plan at a time.</p></div>
    <span class="folio">Folio 01 <i></i> Foundations</span></div>
    <div class="map-grid"><article class="chart-card"><div class="chart-head"><span class="eyebrow">Territory survey</span><strong>${completed.length} / 2 regions claimed</strong></div>
    <div class="chart ${first ? "has-l01" : ""} ${second ? "has-l02" : ""}">${chart}
      <button class="pin pin1 ${first ? "claimed" : "ready"}" id="l01"><b>Storehouse</b><small>${first ? "Claimed" : "Claimable"}</small></button>
      <button class="pin pin2 ${second ? "claimed" : first ? "ready" : "fogged"}" id="l02" ${first ? "" : "disabled"}><b>Signpost Square</b><small>${second ? "Claimed" : first ? "Claimable" : "In fog"}</small></button>
      <button class="pin pin3 fogged" disabled><b>Phantom Bucket</b><small>Locked crisis</small></button>
    </div><div class="legend"><span><i class="swatch ready"></i>Claimable</span><span><i class="swatch claimed"></i>Claimed</span><span><i class="swatch fogged"></i>In fog</span></div></article>
    <aside class="orders"><p class="eyebrow">Dispatch / 01</p><h2>${!first ? "A roof for the harvest" : !second ? "A road worth marking" : "The charter is sealed"}</h2>
    <p>${!first ? "The quartermaster is waiting on the western shore. Claim the Storehouse to lift the fog over Signpost Square." : !second ? "Supplies are safe. Follow the road east and give the wayfinders a sign they can trust." : "Both regions are claimed. Revisit either blueprint; the Phantom Bucket crisis is not playable yet."}</p>
    <button class="primary" id="orders">${!first ? "Enter Storehouse" : !second ? "Enter Signpost Square" : "Revisit Storehouse"} <span aria-hidden="true">&rarr;</span></button></aside></div>
    <section class="beyond"><h2 class="eyebrow">Beyond the survey line</h2><div class="fog-bank"><span>Wiring</span><span>Scale</span><span>State</span><span>Production</span></div></section>`;
  screen.querySelector("#l01")!.addEventListener("click", () => open("L01"));
  screen.querySelector("#l02")!.addEventListener("click", () => open("L02"));
  screen.querySelector("#orders")!.addEventListener("click", () => open(first && !second ? "L02" : "L01"));
}
