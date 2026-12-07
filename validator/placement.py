"""Server-owned adaptive placement. A receipt can advance exactly one question."""

import secrets
from threading import Lock

import yaml

from .levels import LEVELS

BANDS = ("easy", "standard", "hard")
TOTAL = 6
MAX_PENDING = 128


class Placement:
    def __init__(self):
        self.bank = yaml.safe_load((LEVELS / "placement.yaml").read_text(encoding="utf-8"))
        self.by_id = {}
        for band in BANDS:
            if len(self.bank[band]) < TOTAL:
                raise ValueError(f"Too few distinct placement questions for {band}.")
            for q in self.bank[band]:
                if (
                    q["id"] in self.by_id
                    or not q["prompt"]
                    or len(set(q["choices"])) != len(q["choices"])
                    or len(q["choices"]) < 2
                    or not 0 <= q["answer"] < len(q["choices"])
                ):
                    raise ValueError(f"Invalid placement question: {q['id']}.")
                self.by_id[q["id"]] = q
        self.pending = {}
        self.lock = Lock()

    def _next(self, band, seen, hits):
        pool = [q for q in self.bank[BANDS[band]] if q["id"] not in seen]
        question = secrets.choice(pool)
        choices = secrets.SystemRandom().sample(question["choices"], len(question["choices"]))
        token = secrets.token_urlsafe(24)
        if len(self.pending) >= MAX_PENDING:
            del self.pending[next(iter(self.pending))]
        self.pending[token] = (
            band,
            (*seen, question["id"]),
            hits,
            choices.index(question["choices"][question["answer"]]),
        )
        return {
            "number": len(seen) + 1,
            "total": TOTAL,
            "receipt": token,
            "question": {"id": question["id"], "prompt": question["prompt"], "choices": choices},
        }

    def start(self):
        with self.lock:
            return self._next(1, (), 0)

    def answer(self, token, choice):
        with self.lock:
            band, seen, hits, expected = self.pending[token]
            question = self.by_id[seen[-1]]
            if not 0 <= choice < len(question["choices"]):
                raise ValueError("Choose one of the displayed answers.")
            del self.pending[token]
            correct = choice == expected
            hits += int(correct)
            if len(seen) == TOTAL:
                tier = "expert" if hits >= 5 else "standard" if hits >= 3 else "guided"
                return {
                    "result": {
                        "recommended_tier": tier,
                        "intended_chapter": 3 if tier == "expert" else 1,
                        "starting_chapter": 1,
                    }
                }
            return self._next(max(0, min(2, band + (1 if correct else -1))), seen, hits)
