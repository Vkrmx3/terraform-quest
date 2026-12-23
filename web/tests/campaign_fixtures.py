"""Read reference material for the Playwright driver, never for the served page."""

import json
from pathlib import Path

import yaml


def fixtures():
    levels = Path(__file__).resolve().parents[2] / "levels"
    records = {}
    for spec_file in sorted(levels.glob("ch*/*/level.yaml")):
        spec = yaml.safe_load(spec_file.read_text(encoding="utf-8"))
        solution = spec_file.parent / spec["reference_solution"]
        record = {
            "files": {
                file.relative_to(solution).as_posix(): file.read_text(encoding="utf-8")
                for file in sorted(solution.rglob("*"))
                if file.is_file()
            }
        }
        if "boss" in spec:
            record["answers"] = {
                phase: [q["answer"] for q in spec["boss"][section]]
                for phase, section in [(1, "evidence"), (2, "causes")]
            }
        if "lock_questions" in spec:
            record["lock"] = spec["lock_questions"][0]["answer"]
        if spec["id"] == "B01":
            record["nonpassing"] = {
                "main.tf": (spec_file.parent / "bad/incomplete-repair/main.tf").read_text(
                    encoding="utf-8"
                )
            }
        records[spec["id"]] = record
    return records


if __name__ == "__main__":
    print(json.dumps(fixtures()))
