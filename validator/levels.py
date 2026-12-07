import json
import re
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from .inputs import MAX_GUILDS

LEVELS = Path(__file__).resolve().parents[1] / "levels"
SCHEMA = Draft202012Validator(
    json.loads(Path(__file__).with_name("level-v1.schema.json").read_text())
)


def load_level(path: Path) -> dict:
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    error = next(SCHEMA.iter_errors(spec), None)
    if error:
        raise ValueError(f"{path}: {error.json_path}: {error.message}")
    if "boss" in spec:
        for question in spec["boss"]["evidence"] + spec["boss"]["causes"]:
            if question["answer"] >= len(question["choices"]):
                raise ValueError(f"{path}: boss answer must identify one of its choices.")
    for key in ("starter_code", "fixtures", "reference_solution"):
        relative = Path(spec[key])
        target = (path.parent / relative).resolve()
        exists = target.is_file() if key == "starter_code" else target.is_dir()
        if relative.is_absolute() or not target.is_relative_to(path.parent.resolve()) or not exists:
            raise ValueError(f"{path}: {key} must name an existing path inside the level.")
    if "variable_fixture" in spec:
        folder = (path.parent / spec["fixtures"]).resolve()
        fixture = (folder / spec["variable_fixture"]).resolve()
        if fixture.parent != folder or not fixture.is_file():
            raise ValueError(f"{path}: missing variable fixture inside the fixture directory.")
        values = json.loads(fixture.read_text(encoding="utf-8"))
        if spec.get("scale_policy") == "guilds":
            guilds = values.get("guilds") if isinstance(values, dict) else None
            if (
                not isinstance(guilds, dict)
                or set(values) != {"guilds"}
                or not 1 <= len(guilds) <= MAX_GUILDS
                or not all(isinstance(v, str) for v in guilds.values())
            ):
                raise ValueError(
                    f"{fixture}: expected a guild map of at most {MAX_GUILDS} strings."
                )
        elif (
            not isinstance(values, dict)
            or not values
            or not all(
                re.fullmatch(r"[a-z][a-z0-9_]*", key) and isinstance(value, str)
                for key, value in values.items()
            )
        ):
            raise ValueError(f"{fixture}: expected named string inputs.")
        spec["variable_values"] = values
    if spec.get("scale_policy") == "locked_module":
        spec["caller_text"] = (path.parent / spec["fixtures"] / "caller.tf").read_text(
            encoding="utf-8"
        )
    if "scale_policy" in spec and (
        spec["allowed_resources"] != ["aws_s3_bucket"]
        or (spec["scale_policy"] == "guilds") != ("variable_values" in spec)
    ):
        raise ValueError(
            f"{path}: Scale permits only buckets; only Barracks takes a guild fixture."
        )
    if "state_policy" in spec:
        policy = spec["state_policy"]
        if {"scale_policy", "variable_fixture", "resource_attributes"} & spec.keys():
            raise ValueError(f"{path}: State policies cannot be combined with other scan policies.")
        expected = {
            "backend": "locked_backend",
            "bridge": "protected_bridge",
            "hall": "module_moves",
            "monolith": "module_moves",
        }.get(policy, "seed_noop")
        if [c["type"] for c in spec["checks"]] != [expected]:
            raise ValueError(f"{path}: expected exactly one {expected} check.")
        if policy == "backend":
            q = spec["lock_questions"][0]
            if q["answer"] >= len(q["choices"]):
                raise ValueError(f"{path}: invalid lock answer.")
        else:
            if spec["allowed_resources"] != ["aws_s3_bucket"]:
                raise ValueError(f"{path}: seeded State quests permit only an S3 bucket.")
            seed = json.loads((path.parent / spec["fixtures"] / "seed.json").read_text("utf-8"))
            names, ids = set(), set()
            for resource in seed["resources"]:
                (instance,) = resource["instances"]
                attrs = instance["attributes"]
                if (
                    seed["version"] != 4
                    or resource["type"] != "aws_s3_bucket"
                    or resource["mode"] != "managed"
                    or "module" in resource
                    or not re.fullmatch(r"[a-z][a-z0-9_]*", resource["name"])
                    or "index_key" in instance
                    or attrs["id"] != attrs["bucket"]
                    or not re.fullmatch(r"[a-z0-9-]+", attrs["bucket"])
                    or resource["name"] in names
                    or attrs["id"] in ids
                ):
                    raise ValueError(
                        f"{path}: invalid or duplicate bound bucket in trusted seed.json."
                    )
                names.add(resource["name"])
                ids.add(attrs["id"])
            required = {
                "bridge": {"anchor", "span"},
                "hall": {"dev_hall", "prod_hall"},
                "monolith": {f"{e}_{k}" for e in ("dev", "prod") for k in ("records", "assets")},
            }
            if (policy in required and names != required[policy]) or (
                policy not in required and len(names) != 1
            ):
                raise ValueError(f"{path}: the seed must contain the quest's original resources.")
            spec["seed"] = seed
    if "resource_attributes" in spec and set(spec["resource_attributes"]) != set(
        spec["allowed_resources"]
    ):
        raise ValueError(f"{path}: every allowed resource needs its own attribute allowlist.")
    trial = spec.get("trial")
    if trial and ("boss" in spec or not (path.parent / "trial" / "solution" / "main.tf").is_file()):
        raise ValueError(f"{path}: a veteran trial needs a base level and a reference solution.")
    for check in spec["checks"] + (trial["checks"] if trial else []):
        if check["type"] == "module_output" and spec.get("scale_policy") != "module":
            raise ValueError(f"{path}: module outputs require the Workshop module policy.")
        if check["type"] == "both_guards" and spec.get("state_policy") != "bridge":
            raise ValueError(f"{path}: both guards require the Bridge policy.")
        if "resource_type" in check and check["resource_type"] not in spec["allowed_resources"]:
            raise ValueError(f"{path}: check uses a resource outside allowed_resources.")
        if "target_type" in check and check["target_type"] not in spec["allowed_resources"]:
            raise ValueError(f"{path}: reference target is outside allowed_resources.")
        for ref in check.get("bindings", {}).values():
            if not spec.get("variable_values") or (
                ref.startswith("var.") and ref[4:] not in spec["variable_values"]
            ):
                raise ValueError(f"{path}: {ref} requires a matching level fixture.")
    return spec


def trial_spec(spec: dict) -> dict:
    trial = spec["trial"]
    return (
        spec
        | trial
        | {
            "checks": [*spec["checks"], *trial["checks"]],
            "hint_scope": "trial/" + spec["id"],
            "archive_receipt": spec["id"] == "L07" and spec.get("state_policy") == "archive",
        }
    )


def find_level(level_id: str) -> dict:
    for path in sorted(LEVELS.glob("ch*/*/level.yaml")):
        level = load_level(path)
        if level["id"] == level_id:
            return level
    raise ValueError(f"Unknown level: {level_id}")
