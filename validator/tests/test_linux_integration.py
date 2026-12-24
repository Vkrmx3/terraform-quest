import json
import os
import subprocess
import sys
import time
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from textwrap import dedent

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
def production_peaks():
    return {}


@pytest.fixture(scope="module")
def measured_grades(production_peaks):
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
                if district == 5:
                    # Append a separate numeric section to the last public results step.
                    mem = production_peaks["test_production_memory_enforcement"]
                    tasks = production_peaks["test_production_task_enforcement"]
                    cpu = production_peaks["test_production_one_cpu_enforcement"]
                    values += (
                        f" | production memory={mem['peak_job_bytes']:d}/{mem['oom_events']:d}"
                        f" tasks={tasks['peak_tasks']:d}/{tasks['pids_max_events']:d}"
                        f" cpu={cpu['usage_usec']:d}/{cpu['wall_usec']:d}"
                        f"/{cpu['nr_throttled']:d}/{cpu['throttled_usec']:d}"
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
        "status=dict(row.split(':',1) for row in p.splitlines());"
        "assert all(int(status[k],16)==0 for k in ('CapPrm','CapEff','CapAmb'));"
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


@pytest.fixture
def hosted_vm():
    if (
        os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
    ):
        pytest.skip("kernel enforcement probes run only on a GitHub-hosted VM")


@pytest.fixture
def production_grade(hosted_vm, tmp_path, monkeypatch, request, production_peaks):
    available_kib = next(
        int(line.split()[1])
        for line in Path("/proc/meminfo").read_text().splitlines()
        if line.startswith("MemAvailable:")
    )
    assert available_kib >= 2 * 1024**2, "Need 2 GiB available on the CI VM before testing"
    leaf = None
    usage = {}
    read_counters = posixjob.counters

    def observe(path):
        nonlocal leaf
        assert leaf is None or path == leaf
        leaf = path
        sample = read_counters(path)
        usage["oom_events"], usage["pids_max_events"] = sample[3:]
        return sample

    monkeypatch.setattr(posixjob, "counters", observe)

    def run(body):
        guard = (
            "import sys\nfrom pathlib import Path\nsys.path.insert(0, sys.argv[1])\n"
            "from validator import posixjob\nleaf = posixjob.own_leaf()\n"
            "posixjob.verify_leaf(leaf)\n"
        )
        return posixjob.run_limited(
            [sys.executable, "-IS", "-c", guard + dedent(body), sandbox.ROOT],
            tmp_path,
            {},
            timeout=15,
            usage=usage,
        )

    yield run, usage
    assert leaf is not None and not leaf.exists(), "The production grade leaf was not removed"
    fields = (
        "peak_processes",
        "peak_tasks",
        "peak_job_bytes",
        "oom_events",
        "pids_max_events",
        "wall_usec",
        "usage_usec",
        "nr_throttled",
        "throttled_usec",
    )
    metrics = " ".join(f"{k}={usage[k]:d}" for k in fields if k in usage)
    if os.environ.get("QUEST_PUBLIC_PEAKS") == "1":
        production_peaks[request.node.name] = usage
        path, line, name = request.node.location
        print(f"::notice file={path},line={line + 1},title={name}::{metrics}", flush=True)
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as out:
            print(f"- `{name}`: {metrics}", file=out)


def test_production_memory_enforcement(production_grade):
    run, usage = production_grade
    with pytest.raises(posixjob.LimitError, match="exceeded the cgroup memory limit"):
        run("""
            import mmap
            size = posixjob.MEMORY + 1
            assert size <= 800_000_000
            with mmap.mmap(-1, size, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS) as pages:
                for offset in range(0, size, mmap.PAGESIZE):
                    pages[offset] = 1
        """)
    assert usage["oom_events"] > 0


def test_production_task_enforcement(production_grade):
    run, usage = production_grade
    with pytest.raises(posixjob.LimitError, match="exceeded the cgroup task limit"):
        run("""
            import threading
            parked = threading.Event()
            threading.stack_size(128 * 1024)
            assert posixjob.TASKS <= 400
            for _ in range(posixjob.TASKS):
                try:
                    threading.Thread(target=parked.wait, args=(6,), daemon=True).start()
                except RuntimeError:
                    parked.wait(2)
                    break
        """)
    assert usage["pids_max_events"] > 0 and usage["peak_tasks"] == posixjob.TASKS


def test_production_one_cpu_enforcement(production_grade, tmp_path):
    run, usage = production_grade
    assert len(os.sched_getaffinity(0)) >= 2, "Need two schedulable CPUs to exercise throttling"
    assert (
        run("""
        import json, os, time
        def stat():
            return dict((key, int(value)) for key, value in
                        (row.split() for row in (leaf / 'cpu.stat').read_text().splitlines()))
        before = stat()
        start = time.monotonic_ns()
        deadline = start + 6_000_000_000
        child = os.fork()
        while time.monotonic_ns() < deadline:
            sum(range(4096))
        if child == 0:
            os._exit(0)
        assert os.waitpid(child, 0)[1] == 0
        after = stat()
        delta = {key: after[key] - before[key]
                 for key in ('usage_usec', 'nr_throttled', 'throttled_usec')}
        delta['wall_usec'] = (time.monotonic_ns() - start) // 1000
        Path('cpu.json').write_text(json.dumps(delta))
    """)
        == 0
    )
    usage.update(json.loads((tmp_path / "cpu.json").read_text()))
    assert usage["wall_usec"] >= 6_000_000
    assert usage["nr_throttled"] > 0 and usage["throttled_usec"] > 0
    assert 0 < 10 * usage["usage_usec"] <= 13 * usage["wall_usec"]


@pytest.mark.parametrize("kind", ["task", "memory"])
def test_kernel_enforcement_with_small_disposable_service(kind, hosted_vm):
    # These tiny control probes are separate from the production runner.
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
    if Path("/.dockerenv").is_file():
        check_container_unit(kind, program)
        return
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


def check_container_unit(kind, program):
    # The image has no systemd manager. Use a disposable sibling in the CI
    # container only, with the same small budgets. Never change the grade limits.
    assert Path("/proc/self/cgroup").read_text().strip() == "0::/terraform-quest/session"
    unit = posixjob.PARENT / "ci-probe"
    sudo = ["/usr/bin/sudo", "-n", "--"]
    launch = """
import os, sys
from pathlib import Path
if Path("/proc/self/cgroup").read_text().strip() != "0::/terraform-quest/session":
    raise SystemExit("Not in the private test container")
p = Path("/sys/fs/cgroup/terraform-quest/ci-probe")
task = sys.argv[1] == "task"
(p / "memory.swap.max").write_text("0")
(p / "memory.oom.group").write_text("1")
(p / "memory.max").write_text(str((32 if task else 1) * 1024**2))
(p / "pids.max").write_text("1" if task else "4")
(p / "cgroup.procs").write_text("0")
os.execl("/usr/bin/setpriv", "setpriv", "--no-new-privs", "--clear-groups",
         "--reuid", os.environ["SUDO_UID"], "--regid", os.environ["SUDO_GID"],
         "/usr/bin/python3", "-IS", "-")
"""
    subprocess.run([*sudo, "/usr/bin/mkdir", unit], check=True, timeout=5)
    try:
        result = subprocess.run(
            [*sudo, "/usr/bin/python3", "-IS", "-c", launch, kind],
            input=program,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            text=True,
            timeout=5,
        )
        if kind == "task":
            assert result.returncode == 0
        else:
            events = dict(row.split() for row in (unit / "memory.events").read_text().splitlines())
            assert result.returncode != 0 and int(events["oom_kill"]) > 0
    finally:
        subprocess.run([*sudo, "/usr/bin/rmdir", unit], check=True, timeout=5)


def test_live_checker_grades_five_districts_and_checks_forwarded_origin(hosted_vm):
    env = {
        **os.environ,
        "CODESPACES": "true",
        "CODESPACE_NAME": "quest-demo",
        "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN": "app.github.dev",
    }
    host = "quest-demo-8765.app.github.dev"

    def request(path, data=None, headers=None):
        with closing(HTTPConnection("127.0.0.1", 8765, timeout=70)) as conn:
            fields = dict(headers or {})
            if data is not None:
                fields["Content-Type"] = "application/json"
                conn.request("POST", path, json.dumps(data), fields)
            else:
                conn.request("GET", path, headers=fields)
            response = conn.getresponse()
            return response.status, json.load(response)

    server = subprocess.Popen(["tools/tasks.sh", "serve"], cwd=sandbox.ROOT, env=env)
    try:
        end = time.monotonic() + 75
        while server.poll() is None and time.monotonic() < end:
            try:
                status, health = request("/health")
                break
            except ConnectionRefusedError:
                time.sleep(0.1)
        else:
            pytest.fail("The live checker did not start")
        assert status == 200 and health["runner"] == "ready"
        headers = {"Host": host, "Origin": f"https://{host}"}
        assert request("/health", headers=headers) == (200, health)
        assert request("/health", headers=headers | {"Origin": "https://other.invalid"})[0] == 400
        selected = {"L01", "L03", "L05", "L07", "L09"}
        graded = set()
        for case in references():
            spec, directory, label = case.values
            if label not in selected:
                continue
            files = read_submission(directory, uses_modules(spec))
            status, grade = request(
                "/v1/submissions",
                {"level_id": label, "files": files},
                headers if label == "L01" else None,
            )
            assert status == 200 and grade["passed"], label
            assert grade["stages"][-1]["name"] == "checks", label
            assert {"plan", "show"} <= {t["stage"] for t in grade["timings"]}, label
            graded.add(spec["chapter"])
        assert graded == {1, 2, 3, 4, 5} and server.poll() is None
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
