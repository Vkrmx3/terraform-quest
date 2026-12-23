import type { Hint, Region, Tier } from "./save";

export type Level = { id: Region; title: string; tier: Tier; goal: string; starter_code: string;
  story?: string; concept_card?: string; hint?: Hint; hint_count: number };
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
export const submit = (id: Region, tier: Tier, code: string) =>
  request<Grade>("/v1/submissions", { level_id: id, tier, files: { "main.tf": code } });
