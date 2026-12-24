"""Supervise a Linux grade; only the fixed, installed helper can change its cgroup."""

import json
import os
import re
import select
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SECONDS, MEMORY, PROCESSES, TASKS = 60, 512_000_000, 8, 256
PARENT = Path("/sys/fs/cgroup/terraform-quest")
HELPER = "/usr/local/libexec/terraform-quest-cgroup"
LIMITS = {
    "memory.max": str(MEMORY),
    "memory.swap.max": "0",
    "memory.oom.group": "1",
    "cpu.max": "100000 100000",
    "pids.max": str(TASKS),
}


class LimitError(RuntimeError):
    """A required cgroup control is missing or the grade exceeded its budget."""


def leaf_path(name):
    if not re.fullmatch(r"grade-[a-z0-9_]{8}", name):
        raise LimitError("Invalid grade cgroup from helper.")
    return PARENT / name


def verify_leaf(leaf):
    for name, expected in LIMITS.items():
        control = leaf / name
        if control.read_text().strip() != expected or os.access(control, os.W_OK):
            raise LimitError(f"Missing, mismatched or writable Linux limit: {name}.")
    if not (leaf / "cgroup.kill").is_file():
        raise LimitError("Whole-cgroup kill is unavailable.")


def own_leaf():
    path = Path("/proc/self/cgroup").read_text().strip().removeprefix("0::")
    leaf = leaf_path(path.rsplit("/", 1)[-1])
    if os.geteuid() == 0 or str(os.getpid()) not in (leaf / "cgroup.procs").read_text().split():
        raise LimitError("Worker is not unprivileged in the expected cgroup.")
    return leaf


def verify():
    verify_leaf(own_leaf())


def peak_job_bytes():
    return int((own_leaf() / "memory.peak").read_text())


def counters(leaf):
    memory = dict(line.split() for line in (leaf / "memory.events").read_text().splitlines())
    pids = dict(line.split() for line in (leaf / "pids.events").read_text().splitlines())
    peak = leaf / "pids.peak"
    return (
        len(set((leaf / "cgroup.procs").read_text().split())),
        int((peak if peak.is_file() else leaf / "pids.current").read_text()),
        int((leaf / "memory.peak").read_text()),
        int(memory["oom"]) or int(memory["oom_kill"]),
        int(pids["max"]),
    )


def supervise(sample, wait, deadline, usage, clock=time.monotonic):
    code = None
    while True:
        procs, tasks, memory, oom, denied = sample()
        for key, value in (
            ("peak_processes", procs),
            ("peak_tasks", tasks),
            ("peak_job_bytes", memory),
        ):
            usage[key] = max(usage.get(key, 0), value)
        if oom:
            raise LimitError("Submission exceeded the cgroup memory limit.")
        if denied or procs > PROCESSES:
            kind = "task" if denied else "process"
            raise LimitError(f"Submission exceeded the cgroup {kind} limit.")
        remaining = deadline - clock()
        if remaining <= 0:
            raise LimitError("Submission exceeded its wall-clock deadline.")
        if code is not None:
            return code
        code = wait(min(0.025, remaining))


def run_limited(args, cwd, env, *, timeout=SECONDS, usage=None):
    if not 0 < timeout <= SECONDS or os.geteuid() == 0:
        raise LimitError("A non-root user and valid wall-clock budget are required.")
    deadline = time.monotonic() + timeout
    stats = {} if usage is None else usage
    with tempfile.TemporaryFile() as errors:
        broker = subprocess.Popen(
            ["/usr/bin/sudo", "-n", "--", HELPER],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=errors,
            bufsize=0,
            cwd="/",
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            start_new_session=True,
        )

        def line(wait):
            if not select.select([broker.stdout], [], [], max(0, wait))[0]:
                return None
            raw = broker.stdout.readline(128)
            if not raw.endswith(b"\n"):
                errors.seek(0)
                reason = errors.read(1200).decode(errors="replace").strip()
                raise LimitError(
                    reason or "Linux cgroup helper exited before completing the grade."
                )
            return raw.decode("ascii").strip()

        try:
            name = line(deadline - time.monotonic())
            if name is None:
                raise LimitError("Submission exceeded its wall-clock deadline during startup.")
            leaf = leaf_path(name)
            verify_leaf(leaf)
            counters(leaf)  # Require readable measurement and enforcement events before release.
            request = json.dumps([[os.fspath(a) for a in args], os.fspath(cwd), env]).encode()
            if len(request) >= 65536:
                raise LimitError("Worker bootstrap request is too large.")
            broker.stdin.write(request + b"\n")

            def wait(seconds):
                result = line(seconds)
                return None if result is None else int(result)

            return supervise(lambda: counters(leaf), wait, deadline, stats)
        finally:
            stats["stopped_at"] = time.monotonic()
            broker.stdin.close()  # EOF also reaches the privileged guardian if this parent dies.
            broker.stdout.close()
            try:
                status = broker.wait(timeout=5)
            except subprocess.TimeoutExpired as exc:
                raise LimitError("Could not confirm cgroup cleanup.") from exc
            if status and sys.exception() is None:
                raise LimitError("The cgroup guardian reported a cleanup failure.")
