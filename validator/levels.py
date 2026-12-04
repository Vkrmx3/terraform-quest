import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

LEVELS = Path(__file__).resolve().parents[1] / "levels"
SCHEMA = Draft202012Validator(
    json.loads(Path(__file__).with_name("level-v1.schema.json").read_text())
)


def load_level(path: Path) -> dict:
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    error = next(SCHEMA.iter_errors(spec), None)
    if error:
        raise ValueError(f"{path}: {error.json_path}: {error.message}")
    for key in ("starter_code", "fixtures", "reference_solution"):
        relative = Path(spec[key])
        target = (path.parent / relative).resolve()
        exists = target.is_file() if key == "starter_code" else target.is_dir()
        if relative.is_absolute() or not target.is_relative_to(path.parent.resolve()) or not exists:
            raise ValueError(f"{path}: {key} must name an existing path inside the level.")
    for check in spec["checks"]:
        if (
            check["type"] == "plan_resource"
            and check["resource_type"] not in spec["allowed_resources"]
        ):
            raise ValueError(f"{path}: check uses a resource outside allowed_resources.")
    return spec


def find_level(level_id: str) -> dict:
    for path in sorted(LEVELS.glob("ch*/*/level.yaml")):
        level = load_level(path)
        if level["id"] == level_id:
            return level
    raise ValueError(f"Unknown level: {level_id}")
