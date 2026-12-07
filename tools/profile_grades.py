"""Profile four serial rounds of fixed fixtures without changing the product worker or its limits."""

import ctypes
import json
import time
from pathlib import Path

CASES = (
    ("L01", "solution"),
    ("L05", "wrong-policy"),
    ("B03", "no-description"),
    ("L06", "one-call"),
    ("L07", "solution"),
    ("L07", "would-replace"),
    ("B04", "delete-only"),
    ("B04", "new-address"),
    ("B05", "flat-only"),
    ("L09", "guarded-replacement"),
)


def measured_worker():
    from validator import winjob, worker

    winjob.verify()
    rows = []

    def job_cpu():
        counts = winjob.Accounting()
        winjob.checked(
            winjob.query_info(None, 1, ctypes.byref(counts), ctypes.sizeof(counts), None),
            "read aggregate job CPU time",
        )
        return sum(counts.times[:2]) / 10_000_000

    def observe(fn, name):
        def call(*args, **kwargs):
            start, cpu = time.perf_counter(), job_cpu()
            try:
                return fn(*args, **kwargs)
            finally:
                rows.append(
                    {
                        "stage": name or args[0],
                        "s": round(time.perf_counter() - start, 6),
                        "cpu_s": round(job_cpu() - cpu, 6),
                    }
                )

        return call

    worker.terraform_step = observe(worker.terraform_step, None)
    worker.scan = observe(worker.scan, "scan")
    worker.check_plan = observe(worker.check_plan, "checks")
    worker.state_contract = observe(worker.state_contract, "state_checks")
    worker.main()
    (Path.cwd().parent / "profile.json").write_text(
        json.dumps({"stages": rows, "job_cpu_s": job_cpu(), "cpu_rate": winjob.cpu_rate()}),
        encoding="ascii",
    )


def main():
    from unittest.mock import patch

    from tools.measure_wiring import fixtures
    from validator import sandbox
    from validator.inputs import read_submission, uses_modules

    cases = {
        (spec["id"], case): (spec, read_submission(folder, uses_modules(spec)), expected)
        for chapter in ("ch1", "ch3", "ch4", "ch5")
        for spec, case, folder, expected in fixtures(chapter)
        if (spec["id"], case) in CASES
    }
    original = sandbox.read_timings
    sample = {}

    def observe(base, usage):
        detail = base / "profile.json"
        if detail.is_file():
            sample.update(json.loads(detail.read_bytes()))
        installed = base / "tfdata" / "providers"
        (provider,) = installed.glob("registry.terraform.io/hashicorp/aws/*/*/*.exe")
        mirror = sandbox.ROOT / ".tools" / "mirror" / provider.relative_to(installed)
        sample.update(same_provider=provider.samefile(mirror), provider_bytes=mirror.stat().st_size)
        return original(base, usage)

    entry = (
        "import sys; sys.path[:0]=sys.argv[1:3]; "
        "from tools.profile_grades import measured_worker; measured_worker()"
    )
    failures = 0
    with patch.object(sandbox, "START", entry), patch.object(sandbox, "read_timings", observe):
        for cycle in range(1, 5):
            for level, case in CASES:
                spec, files, expected = cases[level, case]
                sample.clear()
                begin = time.time()
                result = sandbox.submit(spec, files)
                end = time.time()
                last = result["stages"][-1]
                positive = case == "solution"
                ok = (
                    result["passed"] == positive
                    and last["name"] == expected[0]
                    and last["status"] == ("pass" if positive else "fail")
                    and expected[1] in last["message"]
                )
                failures += not ok
                print(
                    json.dumps(
                        dict(
                            cycle=cycle,
                            level=level,
                            case=case,
                            begin=begin,
                            end=end,
                            ok=ok,
                            last=last["name"],
                            status=last["status"],
                            error=None if ok else last["message"],
                            elapsed=result.get("elapsed_s"),
                            peak=result.get("peak_job_bytes"),
                            commands=result.get("timings", []),
                            **sample,
                        )
                    ),
                    flush=True,
                )
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
