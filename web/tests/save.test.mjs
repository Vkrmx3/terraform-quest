import { strict as assert } from "node:assert";
import { test } from "node:test";
import { blank, claim, exportSave, importSave, KEY, LIMIT, openSave } from "../src/save.ts";

const load = value => importSave(new Blob([JSON.stringify(value)]));
const input = "resource \"aws_s3_bucket\" \"dock\" {}";
const hint = { hint: "Read the key.", layer: 2, remaining: 1, cursor: "a1".repeat(32), xp_cost: 1 };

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
  const expected = { ...old, version: 2, unlockedChapter: 1, bosses: {}, drafts: {
    "L01:guided": { "main.tf": input }, "L01:expert": { "main.tf": "" }, "L02:standard": { "main.tf": "  # incomplete\n" },
  } };
  assert.deepEqual(restored.save, expected); assert.deepEqual(JSON.parse(raw), expected);
  assert.deepEqual(await load(old), expected);
  for (const patch of [{ xp: 18.5 }, { completed: ["L01", "L02", "B01"] }, { drafts: { "L03:guided": "" } }])
    await assert.rejects(load({ ...old, ...patch }));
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
    { version: 4 }, { tier: 2 }, { xp: "10" }, { xp: 1 }, { completed: ["L02"] },
    { completed: ["L01", "L01"] }, { completed: {} }, { quiz: [] }, { drafts: [] },
    { drafts: { "L02:standard": 42 } }, { hints: { "L01:expert": hint } },
    { hints: { "L01:guided": { ...hint, layer: 1 } } }, { hints: { "L01:guided": { ...hint, cursor: "" } } },
  ]) await assert.rejects(load({ ...blank(), ...patch }));
  await assert.rejects(importSave(new Blob(["{"])), /valid JSON/);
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
