"""Trusted systemd service entry point. Do not inspect player input outside the jail."""

import os
import resource
import sys
import sysconfig
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify_limits() -> None:
    entry = next(
        line
        for line in Path("/proc/self/cgroup").read_text().splitlines()
        if line.startswith("0::")
    )
    group = Path("/sys/fs/cgroup") / entry[3:].lstrip("/")
    try:
        memory = int((group / "memory.max").read_text())
        swap = int((group / "memory.swap.max").read_text())
        quota, period = map(int, (group / "cpu.max").read_text().split())
    except (OSError, ValueError) as exc:
        raise SystemExit("Missing enforced cgroup v2 CPU/memory limits; see README.md.") from exc
    if os.getuid() == 0 or memory > 512_000_000 or swap != 0 or not 0 < quota <= period:
        raise SystemExit("Refusing to run without non-root, 512 MB, no swap, and one CPU.")
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024**2, 16 * 1024**2))


def main() -> None:
    verify_limits()
    bwrap = "/usr/bin/bwrap"
    args = [
        bwrap,
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--die-with-parent",
        "--new-session",
        "--cap-drop",
        "ALL",
        "--clearenv",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--tmpfs",
        "/tmp",
        "--tmpfs",
        "/work",
        "--chmod",
        "0700",
        "/work",
        "--chdir",
        "/work",
    ]
    policy = ROOT / "tools" / "policy"
    mounts = {
        "/lib": "/lib",
        "/lib64": "/lib64",
        "/runtime": sys.base_prefix,
        "/deps": sysconfig.get_path("purelib"),
        "/app/validator": ROOT / "validator",
        "/bin/terraform": ROOT / ".tools/bin/terraform",
        "/mirror": ROOT / ".tools/mirror",
        "/policy/terraform.rc": policy / "terraform.rc",
        "/work/quest_runtime.tf": policy / "runtime.tf",
        "/work/.terraform.lock.hcl": policy / ".terraform.lock.hcl",
    }
    for dest, src in mounts.items():
        args.extend(("--ro-bind", str(src), dest))
    environment = {
        "PATH": "/bin",
        "HOME": "/work",
        "TMPDIR": "/tmp",
        "LANG": "C.UTF-8",
        "PYTHONPATH": "/app:/deps",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "TF_CLI_CONFIG_FILE": "/policy/terraform.rc",
        "TF_IN_AUTOMATION": "1",
        "TF_INPUT": "0",
        "CHECKPOINT_DISABLE": "1",
        "GOMAXPROCS": "1",
        "AWS_ACCESS_KEY_ID": "test",
        "AWS_SECRET_ACCESS_KEY": "test",
        "AWS_REGION": "us-east-1",
        "AWS_EC2_METADATA_DISABLED": "true",
        "AWS_CONFIG_FILE": "/dev/null",
        "AWS_SHARED_CREDENTIALS_FILE": "/dev/null",
    }
    for name, value in environment.items():
        args.extend(("--setenv", name, value))
    args.extend(
        ("--remount-ro", "/", "--", "/runtime/bin/python3.12", "-P", "-m", "validator.worker")
    )
    os.execv(bwrap, args)


if __name__ == "__main__":
    main()
