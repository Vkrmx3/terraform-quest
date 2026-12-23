import { strict as assert } from "node:assert";
import { test } from "node:test";
import { blank, canEnter, claim, exportSave, hintRequests, importSave, KEY, LIMIT, openSave, place, slot } from "../src/save.ts";

const load = value => importSave(new Blob([JSON.stringify(value)]));
const input = "resource \"aws_s3_bucket\" \"dock\" {}";
const hint = { hint: "Read the key.", layer: 2, remaining: 1, cursor: "a1".repeat(32), xp_cost: 1 };
const legacyAward = { tier: null, xp: null, verified: "terraform" };

test("a claimed charter, separate drafts, and hint receipts survive export and import", async () => {
  const save = blank();
  assert.equal(claim(save, "L02"), 0);
  assert.equal(claim(save, "L01"), 10);
  save.tier = "expert";
  assert.equal(claim(save, "L01"), 0);
  assert.equal(claim(save, "L02"), 20);
  save.drafts = { "L01:guided": { "main.tf": input }, "L01:expert": { "main.tf": "" } };
  save.hints["L01:guided"] = hint;
  assert.deepEqual(await importSave(new Blob([exportSave(save)])), save);
});

test("v1 migrates in the original slot without losing spent XP, empty drafts or receipts", async () => {
  const old = { version: 1, tier: "standard", xp: 19, completed: ["L01", "L02"], quiz: null,
    drafts: { "L01:guided": input, "L01:expert": "", "L02:standard": "  # incomplete\n" }, hints: { "L01:guided": hint } };
  let raw = JSON.stringify(old);
  const restored = openSave(() => ({
    getItem: k => { assert.equal(k, KEY); return raw; },
    setItem: (k, text) => { assert.equal(k, KEY); raw = text; },
  }));
  const expected = { ...blank(), ...old, version: 4, quiz: { source: "legacy" }, ledger: { L01: legacyAward, L02: legacyAward }, drafts: {
    "L01:guided": { "main.tf": input }, "L01:expert": { "main.tf": "" }, "L02:standard": { "main.tf": "  # incomplete\n" },
  } };
  assert.deepEqual(restored.save, expected); assert.deepEqual(JSON.parse(raw), expected);
  assert.deepEqual(await load(old), expected);
  for (const patch of [{ xp: 18.5 }, { completed: ["L01", "L02", "B01"] }, { drafts: { "L03:guided": "" } }])
    await assert.rejects(load({ ...old, ...patch }));
});

test("v2 migration preserves the balance, half XP, tier drafts and a live crisis without guessing historical awards", async () => {
  const v2 = { version: 2, tier: "expert", xp: 64.5, unlockedChapter: 2, quiz: null,
    completed: ["L01", "L02", "B01"], drafts: { "B01:standard": { "main.tf": "" } }, hints: { "B01:guided": hint },
    bosses: { "B01:standard": { phase: 2, choices: { 1: [0, 2], 2: [1, null] }, receipts: { 1: "issued-one", 2: "issued-two" } } } };
  const s = await load(v2);
  for (const k of ["tier", "xp", "unlockedChapter", "completed", "drafts", "hints", "bosses"]) assert.deepEqual(s[k], v2[k]);
  assert.deepEqual(s.ledger, { L01: legacyAward, L02: legacyAward, B01: legacyAward }); assert.deepEqual(s.trials, {});
  assert.equal(s.quiz.source, "legacy"); assert.equal(hintRequests(s, "B01"), 1); assert.deepEqual(await load(s), s);
  await assert.rejects(load({ ...v2, completed: ["L05"], unlockedChapter: 3 }));
});

test("placement opens an entry point without awarding claims, and a later lower result never relocks it", async () => {
  const s = blank();
  place(s, { recommended_tier: "expert", intended_chapter: 3, starting_chapter: 1 });
  assert.deepEqual(s.completed, []); assert.equal(s.xp, 0); assert.equal(canEnter(s, "L03"), true);
  assert.equal(claim(s, "B03"), 0); assert.equal(claim(s, "L05"), 20);
  place(s, { recommended_tier: "guided", intended_chapter: 1, starting_chapter: 1 });
  assert.equal(s.unlockedChapter, 3); assert.equal(claim(s, "L06"), 10); assert.equal(claim(s, "B03"), 25);
  assert.equal(s.unlockedChapter, 4); assert.equal(claim(s, "L01"), 10); assert.deepEqual(await load(s), s);
  await assert.rejects(load({ ...s, placementChapter: 1 }));
});

test("optional trials have isolated drafts and hints, need a base claim, and pay five XP only once", async () => {
  const s = blank(); assert.equal(claim(s, "L02", true), 0);
  claim(s, "L01"); claim(s, "L02"); const before = [...s.completed]; s.tier = "standard";
  s.drafts[slot("L02", s.tier, true)] = { "main.tf": "trial notes" };
  s.hints[slot("L02", s.tier, true)] = hint;
  assert.equal(hintRequests(s, "L02", true), 2); assert.equal(hintRequests(s, "L02"), 0);
  assert.equal(claim(s, "L02", true), 5); s.tier = "expert"; assert.equal(claim(s, "L02", true), 0);
  assert.deepEqual(s.completed, before); assert.equal(s.unlockedChapter, 1); assert.deepEqual(await load(s), s);
  for (const patch of [{ trials: { L03: { tier: "expert", xp: 5 } } }, { trials: { L02: { tier: "guided", xp: 10 } } },
    { ledger: { L01: null } }, { xp: 60 }, { drafts: { "trial:L04:guided": {} } }]) await assert.rejects(load({ ...s, ...patch }));
});
test("only ordered claims open districts; half XP and scoped crisis drafts round-trip", async () => {
  const s = blank(); s.tier = "standard";
  assert.equal(claim(s, "L01"), 15); assert.equal(claim(s, "L02"), 15);
  assert.equal(claim(s, "L03"), 0); assert.equal(s.unlockedChapter, 1);
  s.bosses["B01:standard"] = { phase: 2, receipts: { 1: "issued-one", 2: "issued-two" }, choices: { 1: [1, 0], 2: [null, 2] } };
  assert.deepEqual(await load(s), s);
  assert.equal(claim(s, "B01"), 37.5); assert.equal(s.unlockedChapter, 2);
  s.tier = "expert"; assert.equal(claim(s, "B01"), 0); assert.equal(s.xp, 67.5);
  s.drafts["L06:expert"] = { "main.tf": input, "modules/bucket/main.tf": "" };
  assert.deepEqual(await load(s), s);
  for (const patch of [
    { xp: 1.25 }, { unlockedChapter: 4 }, { completed: ["L01", "B01"] },
    { bosses: { "B05:expert": s.bosses["B01:standard"] } },
    { bosses: { "B01:guided": { phase: 3, receipts: { 1: "one" }, choices: {} } } },
    { drafts: { "B03:expert": { "main.tf": "signed caller" } } },
    { drafts: { "L02:guided": { "another.tf": input } } },
  ]) await assert.rejects(load({ ...s, ...patch }));
});

test("malformed saves cannot replace the current charter or unlock a later region", async () => {
  for (const patch of [
    { version: 5 }, { tier: 2 }, { xp: "10" }, { xp: 1 }, { completed: ["L02"] },
    { completed: ["L01", "L01"] }, { completed: {} }, { quiz: [] }, { drafts: [] },
    { drafts: { "L02:standard": 42 } }, { hints: { "L01:expert": hint } },
    { hints: { "L01:guided": { ...hint, layer: 1 } } }, { hints: { "L01:guided": { ...hint, cursor: "" } } },
  ]) await assert.rejects(load({ ...blank(), ...patch }));
  await assert.rejects(importSave(new Blob(["{"])), /valid JSON/);
});

test("v3 awards gain provenance without changing prior unknowns, tiers, XP or trial history", async () => {
  const old = { ...blank(), version: 3, tier: "expert", quiz: { source: "legacy" }, completed: ["L01","L02"],
    xp: 23, ledger: { L01: null, L02: { tier: "guided", xp: 10 } }, trials: { L02: { tier: "standard", xp: 5 } },
    drafts: { "L01:expert": { "main.tf": "# unfinished" } }, hints: { "L02:standard": hint } };
  const s = await load(old);
  assert.deepEqual(s, { ...old, version: 4, ledger: { L01: legacyAward, L02: { ...old.ledger.L02, verified: "terraform" } },
    trials: { L02: { ...old.trials.L02, verified: "terraform" } } });
  assert.deepEqual(await load(s), s);
});

test("only a real replay upgrades an existing structural claim, without repaying or changing its first-clear tier", async () => {
  const s = blank(); s.quiz = { source: "skip" };
  assert.equal(claim(s, "L01", false, "structural"), 10); assert.equal(claim(s, "L02", false, "structural"), 10);
  assert.equal(claim(s, "B01", false, "structural"), 0); assert.equal(claim(s, "L02", true, "structural"), 0);
  s.tier = "expert"; assert.equal(claim(s, "L01"), 0); assert.equal(claim(s, "L01", false, "structural"), 0);
  assert.deepEqual(s.ledger.L01, { tier: "guided", xp: 10, verified: "terraform" });
  assert.equal(s.ledger.L02.verified, "structural"); assert.equal(s.xp, 20); assert.deepEqual(await load(s), s);
  claim(s, "B01"); s.ledger.B01.verified = "structural"; await assert.rejects(load(s));
});

test("the 200 KB transport cap applies to bytes before reading, in both directions", async () => {
  let read = false;
  await assert.rejects(importSave({ size: LIMIT + 1, text: () => { read = true; return "{}"; } }), /200 KB/);
  assert.equal(read, false);
  const large = { ...blank(), drafts: { "L01:guided": { "main.tf": "é".repeat(LIMIT / 2) } } };
  assert.throws(() => exportSave(large), /200 KB/);
  const exact = exportSave(blank()).padEnd(LIMIT, " ");
  assert.deepEqual(await importSave(new Blob([exact])), blank());
});

test("denied reads, corrupted storage and denied writes leave an exportable in-memory save", () => {
  for (const access of [() => { throw Error(); }, () => ({ getItem: () => "bad" })]) {
    const s = openSave(access); assert.match(s.notice, /in memory/);
    claim(s.save, "L01"); s.persist(s.save); assert.equal(JSON.parse(exportSave(s.save)).xp, 10);
  }
  const s = openSave(() => ({ getItem: k => { assert.equal(k, KEY); return null; }, setItem: () => { throw Error(); } }));
  s.persist(s.save); assert.match(s.notice, /in memory/);
});
