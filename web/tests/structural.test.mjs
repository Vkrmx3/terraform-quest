import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { structuralCheck } from "../src/structural.ts";

const root = fileURLToPath(new URL("../../", import.meta.url));
const { rules } = JSON.parse(execFileSync(path.join(root, ".tools", "python", "python.exe"), ["-I", path.join(root, "web", "public_content.py")]));
const fixture = dir => readFileSync(path.join(root, "levels", "ch1", dir, "solution", "main.tf"), "utf8").replaceAll("\r\n", "\n");
const check = (id, text) => structuralCheck(rules[id], { "main.tf": text });
const one = fixture("storehouse"), two = fixture("signpost-square");

test("public rules accept both references, consistent local renames, reordered blocks and CRLF", () => {
  assert.equal(check("L01", one).passed, true);
  assert.equal(check("L02", "# surveyed\n" + two.trim().split("\n\n").reverse().join("\n\n").replaceAll("markers", "sign_labels").replaceAll("\n", "\r\n")).passed, true);
});
test("syntax, misspelled arguments, unresolved binding and invalid output cannot claim", () => {
  assert.match(check("L01", one.replace("bucket =", "buckte =")).message, /Did you mean "bucket"/);
  for (const [id, text] of [["L01", one.replace("\n}", " }")], ["L01", one + one], ["L02",two.replace("local.markers","local.missing")],
    ["L02",two.replace("aws_s3_bucket.sign.bucket","aws_s3_bucket.other.bucket")], ["L02",two.replace('"Square"', '["Square"]')]])
    assert.equal(check(id, text).passed, false);
});
test("comments and literal values cannot supply missing code; unsupported files and scopes fail closed", () => {
  assert.equal(check("L01", one.split("\n").map(line => "# "+line).join("\n")+"\n").passed, false);
  assert.equal(check("L01", one.replace("village-storehouse", "${local.name}")).passed, false);
  assert.equal(check("B01", one).passed, false);
  assert.equal(structuralCheck(rules.L01, { "main.tf": one, "notes.tf": "" }).passed, false);
  assert.equal(check("L01", one+" ".repeat(100_000)).passed, false);
});
