#!/usr/bin/python3 -IS
"""Root-owned Linux helper. No CLI arguments, caller-selected cgroups, PIDs or root commands."""

import ctypes
import json
import os
import select
import signal
import stat
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path("/sys/fs/cgroup")
PARENT = ROOT / "terraform-quest"
PROC = Path("/proc")
DOCKER = Path("/.dockerenv")
CONTROLLERS = {"cpu", "memory", "pids"}
ENABLE = "+memory +cpu +pids"
LIMITS = {
    "memory.max": "512000000",
    "memory.swap.max": "0",
    "memory.oom.group": "1",
    "cpu.max": "100000 100000",
    "pids.max": "256",
}


def protected_group(path):
    path.mkdir(mode=0o755, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        raise RuntimeError("Unsafe cgroup directory ownership or mode.")


def container_controllers():
    control = ROOT / "cgroup.subtree_control"
    if CONTROLLERS <= set(control.read_text().split()):
        return
    if not CONTROLLERS <= set((ROOT / "cgroup.controllers").read_text().split()):
        raise RuntimeError("The container was not delegated CPU, memory and task controls.")
    if any(p.is_dir() and p != PARENT for p in ROOT.iterdir()):
        raise RuntimeError("Unexpected groups in the container cgroup namespace.")

    # A namespace root is a non-root domain to the kernel. Park only its direct
    # members in an unlimited sibling of the grade leaves before distributing limits.
    session = PARENT / "session"
    protected_group(session)
    for _ in range(8):
        members = set((ROOT / "cgroup.procs").read_text().split())
        if not members:
            control.write_text(ENABLE)
            if not CONTROLLERS <= set(control.read_text().split()):
                raise RuntimeError("Container controller readback failed.")
            return
        for pid in members:
            if not pid.isdecimal() or int(pid) <= 0:
                raise RuntimeError("Invalid container cgroup member.")
            process = PROC / pid
            try:
                if (process / "cgroup").read_text().strip() != "0::/" or not all(
                    (process / "ns" / ns).samefile(PROC / "self" / "ns" / ns)
                    for ns in ("pid", "cgroup")
                ):
                    raise RuntimeError("Refusing to move a process outside this container.")
                (session / "cgroup.procs").write_text(pid)
            except (FileNotFoundError, ProcessLookupError):
                continue  # A short-lived member may have exited; resample the root.
    raise RuntimeError("Could not empty the container cgroup root.")


def prepare_subtree():
    entries = (line.split() for line in (PROC / "self/mountinfo").read_text().splitlines())
    mounts = [
        entry for entry in entries if entry[4] == str(ROOT) or entry[4].startswith(f"{ROOT}/")
    ]
    if len(mounts) != 1 or mounts[0][3] != "/" or mounts[0][mounts[0].index("-") + 1] != "cgroup2":
        raise RuntimeError("Expected a single cgroup v2 mount rooted at the namespace root.")

    # cgroup.type exists only below the real hierarchy root. Never initialize
    # a host root, even if Docker was started with a shared cgroup namespace.
    kind = ROOT / "cgroup.type"
    container = DOCKER.is_file()
    if container != kind.is_file():
        raise RuntimeError("Docker requires its own private cgroup namespace.")
    if container:
        allowed = {"0::/", "0::/terraform-quest/session"}
        if kind.read_text().strip() != "domain" or any(
            (PROC / pid / "cgroup").read_text().strip() not in allowed for pid in ("1", "self")
        ):
            raise RuntimeError("Expected the private container domain and its own init process.")
    protected_group(PARENT)
    if container:
        container_controllers()
    (PARENT / "cgroup.subtree_control").write_text(ENABLE)


def unprivileged_child(leaf, uid, gid):
    # Migrate only this new child, never a PID supplied by the caller.
    (leaf / "cgroup.procs").write_text("0")
    os.setgroups([])
    os.setresgid(gid, gid, gid)
    os.setresuid(uid, uid, uid)
    if os.getresuid() != (uid,) * 3 or os.getresgid() != (gid,) * 3 or os.getgroups():
        raise RuntimeError("Could not drop privileges.")
    if ctypes.CDLL(None).prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise RuntimeError("Could not disable privilege gains.")
    os.umask(0o077)
    os.dup2(2, 1)  # Only the broker speaks the stdout control protocol.
    line = sys.stdin.buffer.readline(65537)
    if len(line) > 65536 or not line.endswith(b"\n"):
        raise ValueError("Missing or oversized worker request.")
    argv, cwd, env = json.loads(line)
    if not isinstance(argv, list) or not argv or not all(isinstance(s, str) for s in argv):
        raise ValueError("Invalid worker argv.")
    if not os.path.isabs(argv[0]) or not os.path.isabs(cwd) or not isinstance(env, dict):
        raise ValueError("Invalid worker path or environment.")
    with open(os.devnull, "rb") as null:
        os.dup2(null.fileno(), 0)
    os.chdir(cwd)
    os.execve(argv[0], argv, env)


def wait_for_parent_or_worker(pidfd, deadline):
    poll = select.poll()
    poll.register(0, select.POLLHUP | select.POLLERR)
    if pidfd is not None:
        poll.register(pidfd, select.POLLIN)
    return dict(poll.poll(max(0, int((deadline - time.monotonic()) * 1000))))


def run():
    if len(sys.argv) != 1 or os.getuid() != 0 or os.geteuid() != 0 or os.isatty(0):
        raise ValueError(
            "Expected the installed helper via non-interactive sudo, without arguments."
        )
    uid, gid = (int(os.environ[k]) for k in ("SUDO_UID", "SUDO_GID"))
    if not (0 < uid < 2**32 - 1 and 0 < gid < 2**32 - 1):
        raise ValueError("A non-root caller is required.")
    deadline = time.monotonic() + 60
    prepare_subtree()
    leaf = Path(tempfile.mkdtemp(prefix="grade-", dir=PARENT))
    child = None
    try:
        leaf.chmod(0o755)  # The unprivileged supervisor reads counters, never limit controls.
        for name, value in LIMITS.items():
            control = leaf / name
            control.write_text(value)
            if control.read_text().strip() != value:
                raise RuntimeError(f"{name} readback failed.")
        if not (leaf / "cgroup.kill").is_file():
            raise RuntimeError("A working cgroup.kill is required.")
        (leaf / "cgroup.kill").write_text("1")
        child = os.fork()
        if child == 0:
            try:
                unprivileged_child(leaf, uid, gid)
            except BaseException as exc:
                print(f"Worker bootstrap: {exc}", file=sys.stderr, flush=True)
            os._exit(126)
        pidfd = os.pidfd_open(child)
        try:
            print(leaf.name, flush=True)
            events = wait_for_parent_or_worker(pidfd, deadline)
            if 0 not in events and pidfd in events:
                _, status = os.waitpid(child, 0)
                child = None
                (leaf / "cgroup.kill").write_text("1")
                print(os.waitstatus_to_exitcode(status), flush=True)
                wait_for_parent_or_worker(None, deadline)
        finally:
            os.close(pidfd)
    finally:
        if (leaf / "cgroup.kill").exists():
            (leaf / "cgroup.kill").write_text("1")
        if child:
            try:
                os.kill(
                    child, signal.SIGKILL
                )  # Covers a bootstrap interrupted before self-migration.
            except ProcessLookupError:
                pass
            os.waitpid(child, 0)
        end = time.monotonic() + 3
        while "populated 1" in (leaf / "cgroup.events").read_text():
            if time.monotonic() >= end:
                raise RuntimeError("Grade cgroup did not empty.")
            time.sleep(0.01)
        leaf.rmdir()


if __name__ == "__main__":
    try:
        run()
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        sys.exit(f"Linux isolation unavailable: {error}")
