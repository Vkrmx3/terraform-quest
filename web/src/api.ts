import type { Files, Hint, Recommendation, Region, Tier } from "./save";

export type Question = { prompt: string; choices: string[] };
export type Blueprint = { goal: string; starter_code: string; edit_file?: string; extra_files?: Files; readonly_files?: Files };
export type Dossier = { phase: 1 | 2; receipt: string; questions: Question[]; log?: string };
export type Card = Dossier | (Blueprint & { phase: 3; receipt: string });
export type Level = Blueprint & { id: Region; kind: "level" | "boss" | "trial"; title: string; tier: Tier; story?: string; concept_card?: string;
  hint?: Hint; hint_count: number; phase?: 1; receipt?: string; log?: string; questions?: Question[];
  state_viewer?: boolean; lock_question?: Question };
export type Stage = { name: string; status: string; message: string; output?: string };
export type Grade = { passed: boolean; stages: Stage[] };

export class CheckerError extends Error {
  code: string;
  constructor(code: string, message: string) { super(message); this.code = code; }
}
export async function detectChecker(): Promise<"local" | "static"> {
  try {
    const r = await fetch("/health", { mode: "same-origin", redirect: "error", cache: "no-store", signal: AbortSignal.timeout(2200) });
    if (!r.headers.get("content-type")?.includes("application/json")) return "static";
    const value = await r.json();
    return (value?.runner === "ready" && typeof value.versions?.terraform === "string") ||
      value?.code === "runner_unavailable" ? "local" : "static";
  } catch { return "static"; }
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
export const levelView = (id: Region, tier: Tier, trial = false) => request<Level>(`/v1/${trial ? "trials" : "levels"}/${id}?tier=${tier}`);
export const nextHint = (id: Region, tier: Tier, cursor?: string, trial = false) =>
  request<Hint & { cursor: string }>(trial ? `/v1/trials/${id}/hints` : `/v1/hints/${id}`, { tier, cursor });
export const submit = (id: Region, tier: Tier, files: Files, trial = false) => trial ?
  request<Grade>(`/v1/trials/${id}/submissions`, { tier, files }) : request<Grade>("/v1/submissions", { level_id: id, tier, files });
export const trialCatalog = () => request<{ levels: Region[] }>("/v1/trials");
export const districtCatalog = (chapter: number) => request<{ id: Region; title: string }[]>(`/v1/levels?chapter=${chapter}`);
export type QuizSheet = { number: number; total: number; receipt: string; question: Question & { id: string } };
export const startQuiz = () => request<QuizSheet>("/v1/placement/start", {});
export const answerQuiz = (receipt: string, choice: number) => request<QuizSheet | { result: Recommendation }>("/v1/placement/answer", { receipt, choice });
export const evidence = (id: Region, tier: Tier) => request<Dossier>(`/v1/bosses/${id}/evidence`, { tier });
export const answers = (id: Region, tier: Tier, phase: 1 | 2, receipt: string, choices: number[]) =>
  request<({ passed: true } & Card) | { passed: false; message: string }>(`/v1/bosses/${id}/answers`,
    { tier, phase, receipt, answers: choices });
export const repair = (id: Region, tier: Tier, receipt: string, files: Files) =>
  request<Grade>(`/v1/bosses/${id}/fix`, { tier, receipt, files });
export const fixtureState = (id: Region) =>
  request<{ address: string; list: string; show: string }>(`/v1/levels/${id}/state`);
