"""Time the fixed L01 reference, never arbitrary player files. See docs/DECISIONS.md."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from validator.inputs import read_submission
from validator.levels import LEVELS, find_level
from validator.safety import scan
from validator.sandbox import ROOT, TERRAFORM, prepare, submit, workspace
from validator.winjob import LimitError, run_limited, verify
from validator.worker import STEPS


def reference():
    level = find_level("L01")
    return level, read_submission(LEVELS / "ch1/storehouse" / level["reference_solution"])


def fixed_step(index):
    verify()
    if index == 0:
        level, files = reference()
        scan(files, level["allowed_resources"])
        for name, text in files.items():
            with Path(name).open("x", encoding="utf-8") as file:
                file.write(text)
    name, args = STEPS[index]
    start = time.perf_counter()
    run = subprocess.run([TERRAFORM, *args], capture_output=True)
    (Path.cwd().parent / "step.json").write_text(
        json.dumps(
            {
                "stage": name,
                "s": round(time.perf_counter() - start, 3),
                "exit": run.returncode,
                "error": run.stderr.decode(errors="replace")[-500:] if run.returncode else "",
            }
        )
    )


def observe_stages():
    # A diagnostic, NOT the grading path: each stage gets its own normal capped job.
    entry = "import sys; sys.path.insert(0,sys.argv[1]); from tools.measure import fixed_step; fixed_step(int(sys.argv[2]))"
    with workspace() as base:
        work, env = prepare(base)
        observations = []
        for i, (name, _) in enumerate(STEPS):
            try:
                code = run_limited(
                    [sys.executable, "-I", "-B", "-c", entry, str(ROOT), str(i)], work, env
                )
                if code:
                    raise LimitError(f"stage worker exited {code:#x}")
                row = json.loads((base / "step.json").read_text())
                observations.append(row)
                if row["exit"]:
                    break
            except LimitError as exc:
                observations.append({"stage": name, "error": str(exc)})
                # Only this fixed-reference diagnostic may time plan after a validate
                # timeout. Submission grading always stops at its first non-passing stage.
                if name != "validate":
                    break
        return observations


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stages",
        action="store_true",
        help="diagnose individual stages on the fixed reference only",
    )
    args = parser.parse_args()
    level, files = reference()
    for label in ("first", "repeat"):
        if args.stages:
            print(json.dumps({"run": label, "isolated_stages": observe_stages()}), flush=True)
            continue
        result = submit(level, files)
        stages = {r["stage"]: r["elapsed_s"] for r in result.get("timings", [])}
        print(
            json.dumps(
                {
                    "run": label,
                    "wall_s": result.get("elapsed_s"),
                    "stages_s": stages,
                    "passed": result["passed"],
                    "last": result["stages"][-1]["message"],
                }
            ),
            flush=True,
        )


if __name__ == "__main__":
    main()
