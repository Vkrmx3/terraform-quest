import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from validator import posixjob, sandbox
from validator.inputs import read_submission, uses_modules
from validator.levels import LEVELS, load_level, trial_spec

pytestmark = pytest.mark.linux_only


def references():
    for path in sorted(LEVELS.glob("ch*/*/level.yaml")):
        spec = load_level(path)
        yield pytest.param(
            spec, path.parent / spec["reference_solution"], spec["id"], id=spec["id"]
        )
        if spec.get("trial"):
            label = spec["id"] + "-trial"
            yield pytest.param(trial_spec(spec), path.parent / "trial/solution", label, id=label)


@pytest.mark.parametrize(("spec", "directory", "label"), list(references()))
def test_real_reference_with_peak_usage(spec, directory, label, monkeypatch, measured_grades):
    observed = {}
    launch = posixjob.run_limited

    def measured(*args, **kwargs):
        try:
            return launch(*args, **kwargs)
        finally:
            observed.update(kwargs["usage"])

    monkeypatch.setattr(posixjob, "run_limited", measured)
    result = sandbox.submit(spec, read_submission(directory, uses_modules(spec)))
    assert result["passed"] and result["stages"][-1]["name"] == "checks", result
    data = {
        "reference": label,
        "district": spec["chapter"],
        **{k: observed[k] for k in ("peak_processes", "peak_tasks", "peak_job_bytes")},
    }
    assert 0 < data["peak_processes"] <= 8 and 0 < data["peak_tasks"] <= 256
    assert 0 < data["peak_job_bytes"] <= posixjob.MEMORY
    measured_grades.append(data)
    print(json.dumps(data, separators=(",", ":")))


@pytest.fixture(scope="module")
def measured_grades():
    rows = []
    yield rows
    if os.environ.get("QUEST_PUBLIC_PEAKS") == "1":
        assert {r["reference"] for r in rows} == {case.values[-1] for case in references()}
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as out:
            for district in range(1, 6):
                group = sorted(
                    (r for r in rows if r["district"] == district), key=lambda r: r["reference"]
                )
                values = " ".join(
                    "{reference}={peak_processes}/{peak_tasks}/{peak_job_bytes}".format(**r)
                    for r in group
                )
                print(f"district{district}={values}", file=out)
    if os.environ.get("GITHUB_ACTIONS") == "true" and (
        path := os.environ.get("GITHUB_STEP_SUMMARY")
    ):
        with Path(path).open("a", encoding="utf-8") as out:
            print(
                "| Reference | Processes | Tasks | Memory (bytes) |\n|---|---:|---:|---:|", file=out
            )
            for row in rows:
                print(
                    "| {reference} | {peak_processes} | {peak_tasks} | {peak_job_bytes} |".format(
                        **row
                    ),
                    file=out,
                )


def test_limit_readback_private_worker_and_cleanup(tmp_path):
    before = set(posixjob.PARENT.glob("grade-*"))
    script = (
        "import os,pathlib; p=pathlib.Path('/proc/self/status').read_text();"
        "assert os.geteuid()!=0 and 'NoNewPrivs:\\t1' in p;"
        "pathlib.Path('group').write_text(pathlib.Path('/proc/self/cgroup').read_text())"
    )
    assert posixjob.run_limited([sys.executable, "-IS", "-c", script], tmp_path, {}) == 0
    leaf = posixjob.leaf_path((tmp_path / "group").read_text().strip().rsplit("/", 1)[-1])
    assert leaf not in before and not leaf.exists()


def test_default_deadline_stops_a_passive_worker_at_sixty_seconds(tmp_path):
    start = time.monotonic()
    with pytest.raises(posixjob.LimitError, match="deadline"):
        posixjob.run_limited(
            [sys.executable, "-IS", "-c", "import time; time.sleep(75)"], tmp_path, {}
        )
    assert 60 <= time.monotonic() - start < 72


def test_supervisor_death_removes_only_its_grade(tmp_path):
    child = (
        "import pathlib,time; pathlib.Path('group').write_text(pathlib.Path('/proc/self/cgroup').read_text());"
        "time.sleep(15)"
    )
    caller = (
        "import sys; from validator.posixjob import run_limited; "
        "sys.exit(run_limited([sys.executable,'-IS','-c',sys.argv[2]],sys.argv[1],{}))"
    )
    supervisor = subprocess.Popen(
        [sys.executable, "-c", caller, str(tmp_path), child], cwd=sandbox.ROOT
    )
    try:
        marker = tmp_path / "group"
        end = time.monotonic() + 8
        while not marker.is_file() and time.monotonic() < end and supervisor.poll() is None:
            time.sleep(0.025)
        leaf = posixjob.leaf_path(marker.read_text().strip().rsplit("/", 1)[-1])
        assert leaf.is_dir()
    finally:
        supervisor.kill()
        supervisor.wait(timeout=3)
    end = time.monotonic() + 4
    while leaf.exists() and time.monotonic() < end:
        time.sleep(0.025)
    assert not leaf.exists()


@pytest.mark.parametrize("kind", ["task", "memory"])
def test_kernel_enforcement_with_small_disposable_service(kind):
    # Do not fill the production budgets. An ordinary interpreter under deliberately
    # tiny test-only limits exercises the same kernel denials on the hosted test VM.
    if (
        os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
    ):
        pytest.skip("low-budget systemd control probes run only on a GitHub-hosted VM")
    task = kind == "task"
    program = (
        (
            "import errno,subprocess,pathlib\n"
            "try: subprocess.run(['/usr/bin/true'],check=True)\n"
            "except OSError as e: assert e.errno==errno.EAGAIN\n"
            "else: raise SystemExit('One extra task was unexpectedly permitted')\n"
            "p=pathlib.Path('/proc/self/cgroup').read_text().strip().split('::')[1].lstrip('/')\n"
            "assert int(dict(s.split() for s in (pathlib.Path('/sys/fs/cgroup')/p/'pids.events').read_text().splitlines())['max'])>0\n"
        )
        if task
        else "pass"
    )
    command = [
        "/usr/bin/sudo",
        "-n",
        "--",
        "/usr/bin/systemd-run",
        "--wait",
        "--collect",
        "--pipe",
        f"--uid={os.getuid()}",
        f"--gid={os.getgid()}",
        "-p",
        "NoNewPrivileges=yes",
        "-p",
        "RuntimeMaxSec=5s",
        "-p",
        "MemorySwapMax=0",
        "-p",
        "OOMPolicy=kill",
        "-p",
        "TasksMax=1" if task else "TasksMax=4",
        "-p",
        "MemoryMax=32M" if task else "MemoryMax=1M",
        "/usr/bin/python3",
        "-IS",
        "-c",
        program,
    ]
    r = subprocess.run(
        command,
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
        capture_output=True,
        text=True,
        timeout=15,
    )
    if task:
        assert r.returncode == 0, r.stderr
    else:
        assert r.returncode != 0 and "oom-kill" in (r.stdout + r.stderr).lower(), r.stderr
