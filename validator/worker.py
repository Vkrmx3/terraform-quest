"""Runs only inside the private mount, PID and network namespaces."""

import json
import os
import subprocess
import sys
from pathlib import Path

from .checks import check_plan
from .inputs import Rejected
from .safety import scan


def verify_jail() -> None:
    interfaces = {
        line.split(":")[0].strip() for line in Path("/proc/net/dev").read_text().splitlines()[2:]
    }
    status = dict(
        line.split(":", 1)
        for line in Path("/proc/self/status").read_text().splitlines()
        if ":" in line
    )
    if (
        os.getuid() == 0
        or os.getcwd() != "/work"
        or interfaces != {"lo"}
        or int(status["CapEff"].strip(), 16) != 0
        or status["NoNewPrivs"].strip() != "1"
        or not all(
            os.statvfs(p).f_flag & os.ST_RDONLY
            for p in ("/", "/mirror", "/work/quest_runtime.tf", "/work/.terraform.lock.hcl")
        )
    ):
        raise SystemExit(
            "Refusing to parse input without the private, non-root, read-only sandbox."
        )


def _validate(request: dict) -> dict:
    stages = []

    def stage(name: str, status: str, message: str, raw: str = "") -> None:
        row = {"name": name, "status": status, "message": message[:3000]}
        if raw:
            row["output"] = raw[-6000:]
        stages.append(row)

    files = request["files"]
    try:
        scan(files, request["allowed_resources"])
    except Rejected as exc:
        stage("safety", "fail", str(exc))
        return {"passed": False, "stages": stages}
    stage("safety", "pass", "HCL and workspace passed the lite safety policy.")
    for name, text in files.items():
        with Path(name).open("x", encoding="utf-8") as file:
            file.write(text)

    steps = [
        ("fmt", ["fmt", "-check", "-no-color"]),
        ("init", ["init", "-backend=false", "-input=false", "-lockfile=readonly", "-no-color"]),
        ("validate", ["validate", "-no-color"]),
        (
            "plan",
            [
                "plan",
                "-refresh=false",
                "-lock=false",
                "-input=false",
                "-parallelism=1",
                "-no-color",
                "-out=plan.bin",
            ],
        ),
        ("show", ["show", "-json", "plan.bin"]),
    ]
    for name, args in steps:
        run = subprocess.run(
            ["/bin/terraform", *args], capture_output=True, encoding="utf-8", errors="replace"
        )
        if name == "fmt" and run.returncode == 3:
            stage("fmt", "warn", "Run terraform fmt to format these files.", run.stdout)
            continue
        if run.returncode:
            detail = (run.stderr or run.stdout).strip()
            stage(name, "fail", f"terraform {name}: {detail[:1200]}", detail)
            return {"passed": False, "stages": stages}
        stage(name, "pass", f"terraform {name} succeeded.", "" if name == "show" else run.stdout)
    errors = check_plan(json.loads(run.stdout), request["checks"])
    stage(
        "checks", "fail" if errors else "pass", "\n".join(errors) or "The plan satisfies the quest."
    )
    return {"passed": not errors, "stages": stages}


def main() -> None:
    verify_jail()
    request = json.load(sys.stdin)
    if request.get("probe") is True:
        result = {
            "passed": True,
            "stages": [{"name": "sandbox", "status": "pass", "message": "Lite sandbox ready."}],
        }
    else:
        result = _validate(request)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
