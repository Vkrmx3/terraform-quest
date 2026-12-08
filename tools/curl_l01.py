"""Verify the running local API with Windows curl and the checked-in L01 cases."""

import json
import subprocess
import sys

import yaml

from validator.inputs import read_submission
from validator.levels import LEVELS, load_level
from validator.winjob import SECONDS


def curl(path, payload=None):
    args = [
        "curl.exe",
        "--disable",
        "--noproxy",
        "*",
        "--silent",
        "--show-error",
        "--fail",
        "--max-time",
        str(SECONDS + 10),
    ]
    if payload is not None:
        args += ["--header", "Content-Type: application/json", "--data-binary", "@-"]
    args.append("http://127.0.0.1:8765" + path)
    return json.loads(
        subprocess.check_output(
            args, input=json.dumps(payload).encode() if payload is not None else None
        )
    )


def main():
    root = LEVELS / "ch1" / "storehouse"
    spec = load_level(root / "level.yaml")
    level = curl("/v1/levels/L01?tier=standard")
    if level.get("id") != spec["id"] or level.get("tier") != "standard":
        sys.exit("GET L01 returned the wrong level or tier")
    print(f"GET L01: {level['title']} ({level['tier']})", flush=True)
    bad = yaml.safe_load((root / "bad" / "expected.yaml").read_text())
    ok = True
    for name in ["solution", *sorted(bad)]:
        folder = root / spec["reference_solution"] if name == "solution" else root / "bad" / name
        result = curl(
            "/v1/submissions",
            {"level_id": "L01", "tier": "standard", "files": read_submission(folder)},
        )
        stage = result["stages"][-1]
        if name == "solution":
            matched = result["passed"] and (stage["name"], stage["status"]) == ("checks", "pass")
        else:
            expected, text = bad[name]
            matched = (
                not result["passed"]
                and (stage["name"], stage["status"]) == (expected, "fail")
                and text in stage["message"]
            )
        print(
            f"{name}: {stage['name']}/{stage['status']}; {result.get('elapsed_s')} s; peak {result.get('peak_job_bytes')} bytes",
            flush=True,
        )
        if not matched:
            print(f"  MISMATCH: {stage['message']}", flush=True)
        ok &= matched
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
