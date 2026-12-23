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
  save.drafts = { "L01:guided": input, "L01:expert": "" };
  save.hints["L01:guided"] = hint;
  assert.deepEqual(await importSave(new Blob([exportSave(save)])), save);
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
  const large = { ...blank(), drafts: { "L01:guided": "é".repeat(LIMIT / 2) } };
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
