import { readFileSync } from "node:fs";
import { structuralCheck } from "../src/structural.ts";

const { cases, rules } = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify(cases.map(c => structuralCheck(rules[c.level], c.files))));
