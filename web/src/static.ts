import content from "virtual:quest-content";
import type { Level } from "./api";
import type { Hint, Region, Tier } from "./save";

export const needsChecker = "This level needs the real Terraform checker.";
export const upgradeNote = "Replay a structurally checked region with the local checker to verify it. The full checker is available in the Codespaces route once it launches.";
export const covered = (id: Region) => Object.hasOwn(content.rules, id);
export function staticHint(id: Region, layer: number): Hint {
  const hints = content.notes[id].hints;
  if (!hints || layer < 1 || layer > hints.length) throw Error("No more field hints are available.");
  return { layer, remaining: hints.length - layer, hint: hints[layer - 1], xp_cost: 1, cursor: null };
}
export function staticLevel(id: Region, tier: Tier): Level {
  const n = content.notes[id];
  if (!covered(id) || n.starter === undefined || !n.goal || !n.hints) throw Error(needsChecker);
  return { id, tier, kind: "level", title: n.title, goal: n.goal, hint_count: tier === "expert" ? 0 : n.hints.length,
    starter_code: tier === "expert" ? "" : tier === "guided" ? n.starter : n.starter.replace(/^(?:#[^\n]*\n)+/, ""),
    ...(tier === "guided" ? { story: n.story, concept_card: n.card, hint: staticHint(id, 1) } : {}) };
}
