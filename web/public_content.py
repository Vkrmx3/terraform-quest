"""Project public study notes and certified rule shapes; never expose fixtures or solutions."""

import json
import re
from pathlib import Path

import yaml

LEVELS = Path(__file__).resolve().parents[1] / "levels"


def project():
    notes, rules = {}, {}
    for path in sorted(LEVELS.glob("ch*/*/level.yaml")):
        spec = yaml.safe_load(path.read_text(encoding="utf-8"))
        key = spec["id"]
        note = notes[key] = {
            "title": spec["title"],
            "concepts": spec["concepts"],
            "card": spec.get("concept_card", ", ".join(spec["concepts"])),
        }
        if key not in {"L01", "L02"}:
            continue
        checks = {c["type"]: c for c in spec["checks"]}
        shapes = {"plan_resource", "plan_forbid_actions"} | (
            {"plan_output"} if key == "L02" else set()
        )
        assert set(checks) == shapes and len(checks) == len(spec["checks"])
        assert checks["plan_forbid_actions"]["actions"] == ["delete", "replace"]
        assert (
            not {"seed", "state_policy", "scale_policy", "resource_attributes", "boss"}
            & spec.keys()
        )
        r = checks["plan_resource"]
        assert r["count"] == 1 and spec["allowed_resources"] == [r["resource_type"]] == [
            "aws_s3_bucket"
        ]
        assert set(r) == {"type", "resource_type", "count", "attributes"} | (
            {"bindings"} if key == "L02" else set()
        )
        rule = rules[key] = {"resource": {k: v for k, v in r.items() if k != "type"}}
        if key == "L01":
            assert set(r["attributes"]) == {"bucket"} and "variable_fixture" not in spec
            assert r["attributes"]["bucket"] in spec["goal"]
        else:
            o = checks["plan_output"]
            assert (
                set(o) == {"type", "name", "resource_type", "attribute"}
                and o["resource_type"] == r["resource_type"]
                and o["attribute"] == "bucket"
            )
            assert set(r["attributes"]) == {"tags"} and set(r["bindings"]) == {"bucket", "tags"}
            assert r["bindings"]["tags"] == "local.*" and r["bindings"]["bucket"].startswith("var.")
            fixture = json.loads(
                (path.parent / spec["fixtures"] / spec["variable_fixture"]).read_text()
            )
            assert list(fixture) == [r["bindings"]["bucket"][4:]]
            assert re.fullmatch(r"[a-z][a-z0-9-]{1,61}[a-z0-9]", next(iter(fixture.values())))
            assert all(
                k in spec["goal"] and v in spec["goal"] for k, v in r["attributes"]["tags"].items()
            )
            rule["output"] = {k: v for k, v in o.items() if k != "type"}
        note.update(
            goal=spec["goal"],
            story=spec["story"],
            hints=spec["hints"],
            starter=(path.parent / spec["starter_code"]).read_text(encoding="utf-8"),
        )
    assert set(rules) == {"L01", "L02"} and len(notes) == 15
    return {"notes": notes, "rules": rules}


if __name__ == "__main__":
    print(json.dumps(project()))
