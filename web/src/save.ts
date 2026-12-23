export const KEY = "terraform-quest.empire.v1";
export const LIMIT = 200_000;
export const tiers = ["guided", "standard", "expert"] as const;
export type Tier = typeof tiers[number];
export const regions = [
  "L01", "L02", "B01", "L03", "L04", "B02", "L05", "L06", "B03",
  "L07", "L08", "B04", "L09", "L10", "B05",
] as const;
export type Region = typeof regions[number];
export const chapterOf = (id: Region) => 1 + Math.floor(regions.indexOf(id) / 3);
export const isBoss = (id: Region) => id.startsWith("B");
export const trialIds: readonly Region[] = ["L02", "L03", "L06", "L07", "L09"];
export function canEnter(s: Pick<Save, "completed" | "unlockedChapter">, id: Region) {
  const i = regions.indexOf(id);
  return i >= 0 && chapterOf(id) <= s.unlockedChapter && (i % 3 === 0 || s.completed.includes(regions[i - 1]));
}
const openChapter = (completed: Region[], placement: number) =>
  Math.min(5, Math.max(placement, ...completed.filter(isBoss).map(id => chapterOf(id) + 1)));
type Slot = `${Region}:${Tier}` | `trial:${Region}:${Tier}`;
export type Recommendation = { recommended_tier: Tier; intended_chapter: number; starting_chapter: number };
type Quiz = null | { source: "skip" | "legacy" } | ({ source: "quiz" } & Recommendation);
export type Verification = "terraform" | "structural";
export const structuralRegions: readonly Region[] = ["L01", "L02"];
type Entry = { tier: Tier; xp: number; verified: Verification };
type LegacyEntry = { tier: null; xp: null; verified: "terraform" };
const legacyEntry = (): LegacyEntry => ({ tier: null, xp: null, verified: "terraform" });
export type Hint = { hint: string; cursor: string | null; layer: number; remaining: number; xp_cost: number };
export type Files = Record<string, string>;
export type Phase = 1 | 2 | 3;
export type BossProgress = {
  phase: Phase;
  receipts: Partial<Record<Phase, string>>;
  choices: Partial<Record<1 | 2, (number | null)[]>>;
};
export type Save = {
  version: 4;
  tier: Tier;
  xp: number;
  completed: Region[];
  unlockedChapter: number;
  drafts: Partial<Record<Slot, Files>>;
  hints: Partial<Record<Slot, Hint>>;
  bosses: Partial<Record<Slot, BossProgress>>;
  quiz: Quiz;
  placementChapter: number;
  ledger: Partial<Record<Region, Entry | LegacyEntry>>;
  trials: Partial<Record<Region, Entry>>;
};

export function blank(): Save {
  return { version: 4, tier: "guided", xp: 0, completed: [], unlockedChapter: 1, placementChapter: 1,
    drafts: {}, hints: {}, bosses: {}, quiz: null, ledger: {}, trials: {} };
}
export const startBoss = (): BossProgress => ({ phase: 1, receipts: {}, choices: {} });
export function slot(id: Region, tier: Tier, trial = false): Slot { return trial ? `trial:${id}:${tier}` : `${id}:${tier}`; }
const object = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v);
const integer = (v: unknown): v is number => typeof v === "number" && Number.isSafeInteger(v);
const fields = (o: Record<string, unknown>, names: string[]) =>
  names.length === Object.keys(o).length && names.every(k => Object.hasOwn(o, k));
function slotId(key: string, legacy: boolean) {
  const [id, tier, ...extra] = key.split(":");
  return !extra.length && tiers.some(t => t === tier)
    ? regions.slice(0, legacy ? 2 : regions.length).find(r => r === id) : undefined;
}

function isHint(h: unknown, offline: boolean): h is Hint {
  return object(h) && fields(h, ["hint", "cursor", "layer", "remaining", "xp_cost"]) &&
    typeof h.hint === "string" && h.hint.length > 0 && h.hint.length <= 2048 &&
    ((offline && h.cursor === null) || (typeof h.cursor === "string" && /^[0-9a-f]{64}$/.test(h.cursor))) &&
    integer(h.layer) && h.layer >= 1 && h.layer <= 3 && h.remaining === 3 - h.layer && h.xp_cost === 1;
}

function validDraft(id: Region, value: unknown): boolean {
  return object(value) && Object.entries(value).every(([path, text]) => typeof text === "string" && (
    (path === "main.tf" && id !== "B03") ||
    (path === "modules/bucket/main.tf" && ["L06", "L10", "B03", "B05"].includes(id)) ||
    (path === "lock-answer.txt" && id === "L08" && /^[0-2]$/.test(text))
  ));
}
function validBoss(v: unknown): boolean {
  if (!object(v) || !fields(v, ["phase", "receipts", "choices"]) || !integer(v.phase) ||
      v.phase < 1 || v.phase > 3 || !object(v.receipts) || !object(v.choices)) return false;
  const { phase, receipts, choices } = v;
  for (let p = 1; p <= phase; p++) {
    if ((phase > 1 || p in receipts) && (typeof receipts[p] !== "string" || !receipts[p] || (receipts[p] as string).length > 256)) return false;
    const picked = choices[p];
    if (p < phase && (!Array.isArray(picked) || !picked.length || picked.includes(null))) return false;
  }
  return Object.keys(receipts).every(k => ["1", "2", "3"].includes(k) && +k <= phase) &&
    Object.entries(choices).every(([k, a]) => ["1", "2"].includes(k) &&
      Array.isArray(a) && a.length <= 32 && a.every(i => i === null || (integer(i) && i >= 0 && i < 32)));
}
const rewardFor = (id: Region, tier: Tier) => (isBoss(id) ? 25 : 10) * { guided: 1, standard: 1.5, expert: 2 }[tier];
function recommendation(v: Record<string, unknown>) {
  return tiers.some(t => t === v.recommended_tier) && v.intended_chapter === (v.recommended_tier === "expert" ? 3 : 1) &&
    v.starting_chapter === 1;
}
function validQuiz(v: unknown): boolean {
  return v === null || (object(v) && (
    (fields(v, ["source"]) && (v.source === "skip" || v.source === "legacy")) ||
    (fields(v, ["source", "recommended_tier", "intended_chapter", "starting_chapter"]) && v.source === "quiz" && recommendation(v))
  ));
}
export function place(save: Save, result: Recommendation) {
  if (!recommendation(result)) throw new Error("Unrecognized checker recommendation. Your progress was not changed.");
  save.quiz = { ...result, source: "quiz" };
  save.tier = result.recommended_tier;
  save.placementChapter = Math.max(save.placementChapter, result.intended_chapter);
  save.unlockedChapter = openChapter(save.completed, save.placementChapter);
}
function decode(text: string): { value: Save; migrated: boolean } {
  let v: unknown;
  try { v = JSON.parse(text); } catch { throw new Error("The file is not valid JSON."); }
  if (!object(v) || ![1, 2, 3, 4].includes(v.version as number))
    throw new Error("Expected a version 1, 2, 3 or 4 Terraform Quest browser save.");
  const legacy = v.version === 1, v4 = v.version === 4, current = v.version === 3 || v4;
  const oldKeys = ["version", "tier", "xp", "completed", "drafts", "hints", "quiz"];
  const keys = current ? Object.keys(blank()) : legacy ? oldKeys : [...oldKeys, "unlockedChapter", "bosses"];
  const invalid = () => new Error("Invalid progress, tier, drafts or hint records. Your current save was not replaced.");
  if (!fields(v, keys) || !tiers.some(t => t === v.tier) || (current ? !validQuiz(v.quiz) : v.quiz !== null) ||
      !Array.isArray(v.completed) || v.completed.length > (legacy ? 2 : regions.length) ||
      !v.completed.every((id, i) => current ? regions.includes(id) : id === regions[i]) ||
      typeof v.xp !== "number" || !integer(v.xp * (legacy ? 1 : 2)) || v.xp < 0) throw invalid();
  const completed = v.completed as Region[], placement = current ? v.placementChapter : 1;
  if ((placement !== 1 && placement !== 3) || (placement === 3 && (!object(v.quiz) || v.quiz.source !== "quiz")) ||
      (object(v.quiz) && v.quiz.source === "quiz" && Number(v.quiz.intended_chapter) > placement)) throw invalid();
  const prior: Region[] = [];
  for (const id of completed) {
    if (prior.includes(id) || !canEnter({ completed: prior, unlockedChapter: openChapter(prior, placement) }, id)) throw invalid();
    prior.push(id);
  }
  const unlockedChapter = openChapter(completed, placement);
  function recordId(k: string) {
    if (!k.startsWith("trial:")) return slotId(k, legacy);
    const id = slotId(k.slice(6), false);
    return current && id && trialIds.includes(id) && completed.includes(id) ? id : undefined;
  }
  if ((!legacy && v.unlockedChapter !== unlockedChapter) ||
      !object(v.drafts) || !Object.entries(v.drafts).every(([k, d]) => {
        const id = recordId(k); return id && (legacy ? typeof d === "string" : validDraft(id, d));
      }) ||
      !object(v.hints) || !Object.entries(v.hints).every(([k, h]) => {
        const id = recordId(k); return id && !k.endsWith(":expert") && isHint(h, v4 && !k.startsWith("trial:") && structuralRegions.includes(id));
      }) ||
      (!legacy && (!object(v.bosses) || !Object.entries(v.bosses).every(([k, b]) => {
        const id = slotId(k, false); return id && isBoss(id) && canEnter({ completed, unlockedChapter }, id) && validBoss(b);
      })))) throw invalid();
  let max = completed.reduce((n, id) => n + rewardFor(id, "expert"), 0);
  if (!current) {
    if (v.xp > max) throw invalid();
    const drafts = legacy ? Object.fromEntries(Object.entries(v.drafts).map(([k, code]) => [k, { "main.tf": code as string }])) : v.drafts as Save["drafts"];
    return { value: { ...blank(), tier: v.tier as Tier, xp: v.xp, completed, unlockedChapter, drafts, hints: v.hints as Save["hints"],
      bosses: legacy ? {} : v.bosses as Save["bosses"], ledger: Object.fromEntries(completed.map(id => [id, legacyEntry()])), quiz: { source: "legacy" } }, migrated: true };
  }
  const entry = (e: unknown, id: Region, trial: boolean) => object(e) && fields(e, v4 ? ["tier", "xp", "verified"] : ["tier", "xp"]) &&
    (!v4 || e.verified === "terraform" || (e.verified === "structural" && !trial && structuralRegions.includes(id))) &&
    ((v4 && !trial && e.verified === "terraform" && e.tier === null && e.xp === null) ||
     (tiers.some(t => t === e.tier) && e.xp === (trial ? 5 : rewardFor(id, e.tier as Tier))));
  if (!object(v.ledger) || !fields(v.ledger, completed) || !Object.entries(v.ledger).every(([k, e]) =>
    (!v4 && e === null) || entry(e, k as Region, false)) || !object(v.trials) || !Object.entries(v.trials).every(([k, e]) =>
    trialIds.includes(k as Region) && completed.includes(k as Region) && entry(e, k as Region, true))) throw invalid();
  const upgrade = (rows: Record<string, unknown>) => Object.fromEntries(Object.entries(rows).map(([id, e]) =>
    [id, e === null ? legacyEntry() : { ...(e as Entry), verified: "terraform" }]));
  const value = (v4 ? v : { ...v, version: 4, ledger: upgrade(v.ledger), trials: upgrade(v.trials) }) as Save;
  max = completed.reduce((n, id) => n + (value.ledger[id]?.xp ?? rewardFor(id, "expert")), 5 * Object.keys(value.trials).length);
  if (value.xp > max) throw invalid();
  return { value, migrated: !v4 };
}
const withinLimit = (text: string) => new TextEncoder().encode(text).byteLength <= LIMIT;
export function exportSave(save: Save): string {
  const text = JSON.stringify(save);
  if (!withinLimit(text)) throw new Error("This save exceeds 200 KB. Shorten a draft before exporting.");
  return text;
}
export async function importSave(file: Pick<File, "size" | "text">): Promise<Save> {
  if (file.size > LIMIT) throw new Error("Choose a save file no larger than 200 KB.");
  const text = await file.text();
  if (!withinLimit(text)) throw new Error("Choose a save file no larger than 200 KB.");
  return decode(text).value;
}
export function openSave(storage: () => Pick<Storage, "getItem" | "setItem">) {
  let save = blank(), notice = "", store: ReturnType<typeof storage> | undefined;
  function persist(value: Save) {
    try { store?.setItem(KEY, JSON.stringify(value)); }
    catch {
      store = undefined;
      notice = "Browser storage could not save. Progress is in memory only; export before leaving.";
    }
  }
  try {
    store = storage();
    const raw = store.getItem(KEY);
    if (raw !== null) {
      const { value, migrated } = decode(raw);
      save = value;
      if (migrated) persist(save);
    }
  } catch {
    store = undefined;
    notice = "Browser storage is unavailable or unreadable. Progress is in memory only; export before leaving.";
  }
  return { save, get notice() { return notice; }, persist };
}
export function claim(save: Save, id: Region, trial = false, verified: Verification = "terraform"): number {
  if (!canEnter(save, id) || (verified === "structural" && (trial || !structuralRegions.includes(id)))) return 0;
  const reward = trial ? 5 : rewardFor(id, save.tier);
  if (trial) {
    if (!trialIds.includes(id) || !save.completed.includes(id) || save.trials[id]) return 0;
    save.trials[id] = { tier: save.tier, xp: reward, verified };
  } else {
    if (save.completed.includes(id)) {
      const earned = save.ledger[id];
      if (earned?.verified === "structural" && verified === "terraform") earned.verified = "terraform";
      return 0;
    }
    save.completed.push(id);
    save.ledger[id] = { tier: save.tier, xp: reward, verified };
    save.unlockedChapter = openChapter(save.completed, save.placementChapter);
  }
  save.xp += reward;
  return reward;
}
export function hintRequests(save: Save, id: Region, trial = false): number {
  return tiers.reduce((n, tier) => {
    const h = save.hints[slot(id, tier, trial)];
    return n + (h ? h.layer - (tier === "guided" ? 1 : 0) : 0);
  }, 0);
}
