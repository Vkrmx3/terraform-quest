import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

from .inputs import Rejected, check_files


def failure(stage: str, message: str, status: str = "error") -> dict:
    return {"passed": False, "stages": [{"name": stage, "status": status, "message": message}]}


def run_worker(request: dict) -> dict:
    if sys.platform != "linux" or os.getuid() == 0:
        return failure("sandbox", "Use a non-root Linux/WSL2 login with systemd. See README.md.")
    unit = f"quest-{uuid.uuid4().hex}.service"
    command = [
        "/usr/bin/systemd-run",
        "--user",
        "--pipe",
        "--wait",
        "--collect",
        "--quiet",
        "--service-type=exec",
        f"--unit={unit}",
        "-p",
        "RuntimeMaxSec=30s",
        "-p",
        "KillMode=control-group",
        "-p",
        "KillSignal=SIGKILL",
        "-p",
        "MemoryMax=512000000",
        "-p",
        "MemorySwapMax=0",
        "-p",
        "CPUQuota=100%",
        "-p",
        "TasksMax=128",
        "-p",
        "NoNewPrivileges=yes",
        "-p",
        "OOMPolicy=kill",
        sys.executable,
        "-I",
        str(Path(__file__).with_name("enter.py").resolve()),
    ]
    try:
        proc = subprocess.run(
            command, input=json.dumps(request), capture_output=True, encoding="utf-8", timeout=30
        )
    except subprocess.TimeoutExpired:
        # Killing systemd-run alone does not stop a transient service.
        try:
            subprocess.run(
                ["/usr/bin/systemctl", "--user", "kill", "--signal=KILL", unit],
                capture_output=True,
                timeout=3,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            # RuntimeMaxSec and KillMode remain armed in the service manager.
            pass
        return failure("sandbox", "Submission exceeded the 30-second wall-clock limit.")
    except OSError as exc:
        return failure("sandbox", f"Cannot start the isolated runner: {exc}")
    if proc.returncode:
        return failure(
            "sandbox",
            proc.stderr.strip()[-2000:] or "Isolated worker stopped (check resource limits).",
        )
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return failure("sandbox", "Isolated worker returned no valid result.")


def submit(spec: dict, files: dict[str, str]) -> dict:
    try:
        check_files(files)
    except (Rejected, UnicodeError) as exc:
        return failure("safety", str(exc), "fail")
    return run_worker(
        {"files": files, "allowed_resources": spec["allowed_resources"], "checks": spec["checks"]}
    )


if __name__ == "__main__":
    probe = run_worker({"probe": True})
    print(probe["stages"][-1]["message"])
    sys.exit(0 if probe["passed"] else 2)
