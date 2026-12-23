"""Export only the public concept labels for Vite's spellbook index."""

import json
from pathlib import Path

import yaml

levels = Path(__file__).resolve().parents[1] / "levels"
specs = (
    yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(levels.glob("ch*/*/level.yaml"))
)
print(json.dumps({s["id"]: s["concepts"] for s in specs}))
