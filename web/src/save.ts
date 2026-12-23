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
export const canEnter = (completed: Region[], id: Region) => regions.indexOf(id) <= completed.length;
const openChapter = (completed: Region[]) => Math.min(5, 1 + Math.floor(completed.length / 3));
type Slot = `${Region}:${Tier}`;
export type Hint = { hint: string; cursor: string; layer: number; remaining: number; xp_cost: number };
export type Files = Record<string, string>;
export type Phase = 1 | 2 | 3;
export type BossProgress = {
  phase: Phase;
  receipts: Partial<Record<Phase, string>>;
  choices: Partial<Record<1 | 2, (number | null)[]>>;
};
export type Save = {
  version: 2;
  tier: Tier;
  xp: number;
  completed: Region[];
  unlockedChapter: number;
  drafts: Partial<Record<Slot, Files>>;
  hints: Partial<Record<Slot, Hint>>;
  bosses: Partial<Record<Slot, BossProgress>>;
  quiz: null;
};

export function blank(): Save {
  return { version: 2, tier: "guided", xp: 0, completed: [], unlockedChapter: 1, drafts: {}, hints: {}, bosses: {}, quiz: null };
}
export const startBoss = (): BossProgress => ({ phase: 1, receipts: {}, choices: {} });
export function slot(id: Region, tier: Tier): Slot { return `${id}:${tier}`; }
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

function isHint(h: unknown): h is Hint {
  return object(h) && fields(h, ["hint", "cursor", "layer", "remaining", "xp_cost"]) &&
    typeof h.hint === "string" && h.hint.length > 0 && h.hint.length <= 2048 &&
    typeof h.cursor === "string" && /^[0-9a-f]{64}$/.test(h.cursor) &&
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
function decode(text: string): { value: Save; migrated: boolean } {
  let v: unknown;
  try { v = JSON.parse(text); } catch { throw new Error("The file is not valid JSON."); }
  if (!object(v) || (v.version !== 1 && v.version !== 2)) throw new Error("Expected a version 1 or 2 Terraform Quest browser save.");
  const legacy = v.version === 1;
  const keys = legacy ? ["version", "tier", "xp", "completed", "drafts", "hints", "quiz"] : Object.keys(blank());
  if (!fields(v, keys) || !tiers.some(t => t === v.tier) || v.quiz !== null ||
      !Array.isArray(v.completed) || v.completed.length > (legacy ? 2 : regions.length) ||
      !v.completed.every((id, i) => id === regions[i]) ||
      typeof v.xp !== "number" || !integer(v.xp * (legacy ? 1 : 2)) || v.xp < 0 ||
      v.xp > v.completed.reduce((cap, id) => cap + (isBoss(id) ? 50 : 20), 0) ||
      !object(v.drafts) || !Object.entries(v.drafts).every(([k, d]) => {
        const id = slotId(k, legacy); return id && (legacy ? typeof d === "string" : validDraft(id, d));
      }) ||
      !object(v.hints) || !Object.entries(v.hints).every(([k, h]) => slotId(k, legacy) && !k.endsWith(":expert") && isHint(h))) {
    throw new Error("Invalid progress, tier, drafts or hint records. Your current save was not replaced.");
  }
  if (legacy) {
    const drafts = Object.fromEntries(Object.entries(v.drafts).map(([k, code]) => [k, { "main.tf": code as string }]));
    return { value: { ...blank(), tier: v.tier as Tier, xp: v.xp, completed: v.completed, drafts, hints: v.hints as Save["hints"] }, migrated: true };
  }
  const completed = v.completed as Region[];
  if (v.unlockedChapter !== openChapter(completed) || !object(v.bosses) || !Object.entries(v.bosses).every(([k, b]) => {
    const id = slotId(k, false); return id && isBoss(id) && canEnter(completed, id) && validBoss(b);
  })) throw new Error("Invalid chapter or crisis progress. Your current save was not replaced.");
  return { value: v as Save, migrated: false };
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
export function claim(save: Save, id: Region): number {
  if (regions[save.completed.length] !== id) return 0;
  const reward = (isBoss(id) ? 25 : 10) * { guided: 1, standard: 1.5, expert: 2 }[save.tier];
  save.completed.push(id);
  save.unlockedChapter = openChapter(save.completed);
  save.xp += reward;
  return reward;
}
