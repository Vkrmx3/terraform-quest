import type { Files, Hint, Region, Tier } from "./save";

export type Question = { prompt: string; choices: string[] };
export type Blueprint = { goal: string; starter_code: string; edit_file?: string; extra_files?: Files; readonly_files?: Files };
export type Dossier = { phase: 1 | 2; receipt: string; questions: Question[]; log?: string };
export type Card = Dossier | (Blueprint & { phase: 3; receipt: string });
export type Level = Blueprint & { id: Region; title: string; tier: Tier; story?: string; concept_card?: string;
  hint?: Hint; hint_count: number; phase?: 1; receipt?: string; log?: string; questions?: Question[];
  state_viewer?: boolean; lock_question?: Question };
export type Stage = { name: string; status: string; message: string; output?: string };
export type Grade = { passed: boolean; stages: Stage[] };

export class CheckerError extends Error {
  code: string;
  constructor(code: string, message: string) { super(message); this.code = code; }
}
async function request<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method: body === undefined ? "GET" : "POST", mode: "same-origin", cache: "no-store",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body), signal: AbortSignal.timeout(70_000),
  });
  if (!response.headers.get("content-type")?.includes("application/json"))
    throw new Error("The local checker did not return JSON. Start it with tools\\tasks.cmd serve.");
  const value = await response.json();
  if (!response.ok) throw new CheckerError(value.code, value.message || `Checker returned HTTP ${response.status}.`);
  return value;
}
export const levelView = (id: Region, tier: Tier) => request<Level>(`/v1/levels/${id}?tier=${tier}`);
export const nextHint = (id: Region, tier: Tier, cursor?: string) =>
  request<Hint>(`/v1/hints/${id}`, { tier, cursor });
export const submit = (id: Region, tier: Tier, files: Files) =>
  request<Grade>("/v1/submissions", { level_id: id, tier, files });
export const evidence = (id: Region, tier: Tier) => request<Dossier>(`/v1/bosses/${id}/evidence`, { tier });
export const answers = (id: Region, tier: Tier, phase: 1 | 2, receipt: string, choices: number[]) =>
  request<({ passed: true } & Card) | { passed: false; message: string }>(`/v1/bosses/${id}/answers`,
    { tier, phase, receipt, answers: choices });
export const repair = (id: Region, tier: Tier, receipt: string, files: Files) =>
  request<Grade>(`/v1/bosses/${id}/fix`, { tier, receipt, files });
export const fixtureState = (id: Region) =>
  request<{ address: string; list: string; show: string }>(`/v1/levels/${id}/state`);
