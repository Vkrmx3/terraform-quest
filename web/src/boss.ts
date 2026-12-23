import { answers, CheckerError, evidence, type Card, type Dossier, type Level } from "./api";
import { startBoss, type BossProgress } from "./save";

function firstSheet(level: Level): Dossier | undefined {
  if (level.receipt && level.questions)
    return { phase: 1, receipt: level.receipt, questions: level.questions, log: level.log };
}
export function restart(level: Level, previous?: BossProgress) {
  const progress = startBoss(), card = firstSheet(level);
  if (previous) progress.choices = previous.choices;
  if (card) progress.receipts[1] = card.receipt;
  return { progress, card };
}
export async function resume(level: Level, previous?: BossProgress):
  Promise<{ progress: BossProgress; card?: Card; notice?: string }> {
  const fresh = restart(level, previous);
  if (!previous?.receipts[1]) return fresh;
  // Expert sees the dossier only after requesting it on this tier.
  const first = fresh.card ?? await evidence(level.id, level.tier);
  const expired = () => ({ ...fresh, notice: "The checker needs fresh crisis receipts. Start again at evidence; your choices and repair draft are safe." });
  if (first.receipt !== previous.receipts[1]) return expired();
  level.log = first.log;
  if (previous.phase === 1) return { progress: previous, card: first };
  // Re-fetch the current public sheet with the player's preceding submission.
  // Do not store a server-authored caller, questions or repair goal in an importable save.
  const prior = previous.phase === 2 ? 1 : 2;
  const picked = previous.choices[prior], receipt = previous.receipts[prior];
  if (!receipt || !picked || !picked.every((v): v is number => v !== null)) return expired();
  try {
    const sheet = await answers(level.id, level.tier, prior, receipt, picked);
    if (!sheet.passed || sheet.phase !== previous.phase || sheet.receipt !== previous.receipts[previous.phase]) return expired();
    return { progress: previous, card: sheet };
  } catch (e) {
    if (e instanceof CheckerError && e.code === "phase_locked") return expired();
    throw e;
  }
}
