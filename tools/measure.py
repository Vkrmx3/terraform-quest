"""Time the fixed L01 reference, never arbitrary player files. See docs/DECISIONS.md."""

import argparse
import json
import sys
import time
from pathlib import Path

from validator.inputs import read_submission
from validator.levels import LEVELS, find_level
from validator.safety import scan
from validator.sandbox import ROOT, prepare, read_timings, submit, workspace
from validator.winjob import LimitError, run_limited, verify
from validator.worker import STEPS, terraform_step


def reference():
    level = find_level("L01")
    return level, read_submission(LEVELS / "ch1/storehouse" / level["reference_solution"])


def fixed_step(index):
    verify()
    if index == 0:
        level, files = reference()
        scan(files, level["allowed_resources"])
        for name, text in files.items():
            with Path(name).open("x", encoding="utf-8", newline="") as file:
                file.write(text)
    name, args = STEPS[index]
    run = terraform_step(name, args)
    (Path.cwd().parent / "step.json").write_text(
        json.dumps(
            {
                "exit": run.returncode,
                "error": run.stderr[-1200:] if run.returncode else "",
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
            (base / "timings.jsonl").unlink(missing_ok=True)
            usage = {}
            start = time.monotonic()
            try:
                code = run_limited(
                    [sys.executable, "-I", "-B", "-c", entry, str(ROOT), str(i)],
                    work,
                    env,
                    usage=usage,
                )
                if code:
                    raise LimitError(f"stage worker exited {code:#x}")
                row = json.loads((base / "step.json").read_text())
            except LimitError as exc:
                row = {"error": str(exc)}
            timings = read_timings(base, usage)
            observations.append(
                {
                    "stage": name,
                    "job_elapsed_s": round(usage.get("stopped_at", time.monotonic()) - start, 3),
                    "elapsed_s": timings[-1]["elapsed_s"] if timings else None,
                    "peak_job_bytes": usage.get("peak_job_bytes"),
                    **row,
                }
            )
            if row.get("exit") != 0 and not (name == "validate" and "exit" not in row):
                break
        return observations


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="omit the repeat run")
    parser.add_argument(
        "--stages",
        action="store_true",
        help="diagnose individual stages on the fixed reference only",
    )
    args = parser.parse_args()
    level, files = reference()
    for label in ("first",) if args.once else ("first", "repeat"):
        if args.stages:
            print(json.dumps({"run": label, "isolated_stages": observe_stages()}), flush=True)
            continue
        result = submit(level, files)
        print(
            json.dumps(
                {
                    "run": label,
                    "wall_s": result.get("elapsed_s"),
                    "peak_job_bytes": result.get("peak_job_bytes"),
                    "stages_cumulative_peak": result.get("timings", []),
                    "passed": result["passed"],
                    "last": result["stages"][-1]["message"],
                }
            ),
            flush=True,
        )


if __name__ == "__main__":
    main()
