export const KEY = "terraform-quest.empire.v1";
export const LIMIT = 200_000;
export const tiers = ["guided", "standard", "expert"] as const;
export type Tier = typeof tiers[number];
export type Region = "L01" | "L02";
type Slot = `${Region}:${Tier}`;
export type Hint = { hint: string; cursor: string; layer: number; remaining: number; xp_cost: number };
export type Save = {
  version: 1;
  tier: Tier;
  xp: number;
  completed: Region[];
  drafts: Partial<Record<Slot, string>>;
  hints: Partial<Record<Slot, Hint>>;
  quiz: null;
};

export function blank(): Save {
  return { version: 1, tier: "guided", xp: 0, completed: [], drafts: {}, hints: {}, quiz: null };
}
export function slot(id: Region, tier: Tier): Slot { return `${id}:${tier}`; }
const object = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v);
const integer = (v: unknown): v is number => typeof v === "number" && Number.isSafeInteger(v);
const fields = (o: Record<string, unknown>, names: string[]) =>
  names.length === Object.keys(o).length && names.every(k => Object.hasOwn(o, k));
const validSlot = (k: string) => /^L0[12]:(guided|standard|expert)$/.test(k);

function isHint(h: unknown): h is Hint {
  return object(h) && fields(h, ["hint", "cursor", "layer", "remaining", "xp_cost"]) &&
    typeof h.hint === "string" && h.hint.length > 0 && h.hint.length <= 2048 &&
    typeof h.cursor === "string" && /^[0-9a-f]{64}$/.test(h.cursor) &&
    integer(h.layer) && h.layer >= 1 && h.layer <= 3 && h.remaining === 3 - h.layer && h.xp_cost === 1;
}

function decode(text: string): Save {
  let v: unknown;
  try { v = JSON.parse(text); } catch { throw new Error("The file is not valid JSON."); }
  if (!object(v) || v.version !== 1) throw new Error("Expected a version 1 Terraform Quest browser save.");
  if (!fields(v, Object.keys(blank())) || !tiers.some(t => t === v.tier) || v.quiz !== null ||
      !Array.isArray(v.completed) || v.completed.length > 2 ||
      !v.completed.every((id, i) => id === (i === 0 ? "L01" : "L02")) ||
      !integer(v.xp) || v.xp < 0 || v.xp > 20 * v.completed.length ||
      !object(v.drafts) || !Object.entries(v.drafts).every(([k, d]) => validSlot(k) && typeof d === "string") ||
      !object(v.hints) || !Object.entries(v.hints).every(([k, h]) => validSlot(k) && !k.endsWith(":expert") && isHint(h))) {
    throw new Error("Invalid progress, tier, drafts or hint records. Your current save was not replaced.");
  }
  return v as Save;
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
  return decode(text);
}
export function openSave(storage: () => Pick<Storage, "getItem" | "setItem">) {
  let save = blank(), notice = "", store: ReturnType<typeof storage> | undefined;
  try {
    store = storage();
    const raw = store.getItem(KEY);
    if (raw !== null) save = decode(raw);
  } catch {
    store = undefined;
    notice = "Browser storage is unavailable or unreadable. Progress is in memory only; export before leaving.";
  }
  return {
    save, get notice() { return notice; },
    persist(value: Save) {
      try { store?.setItem(KEY, JSON.stringify(value)); }
      catch {
        store = undefined;
        notice = "Browser storage could not save. Progress is in memory only; export before leaving.";
      }
    },
  };
}
export function claim(save: Save, id: Region): number {
  if (save.completed.includes(id) || (id === "L02" && !save.completed.includes("L01"))) return 0;
  const reward = { guided: 10, standard: 15, expert: 20 }[save.tier];
  save.completed.push(id);
  save.xp += reward;
  return reward;
}
