import _winapi
import os
import sys
import time

import pytest

from validator import winjob
from validator.inputs import Rejected, read_submission
from validator.sandbox import prepare, read_timings, workspace


def limited(script, cwd, *, usage=None):
    return winjob.run_limited(
        [sys.executable, "-I", "-S", "-c", script],
        cwd,
        {"SystemRoot": os.environ["SystemRoot"]},
        usage=usage,
    )


@pytest.mark.parametrize("operation", ["set_info", "assign"])
def test_setup_or_assignment_failure_never_executes_a_worker(tmp_path, monkeypatch, operation):
    monkeypatch.setattr(winjob, operation, lambda *_: 0)
    with pytest.raises(winjob.LimitError):
        limited("open('ran.txt', 'w').close()", tmp_path)
    assert not (tmp_path / "ran.txt").exists()


def test_deadline_kills_a_worker_and_its_existing_child(tmp_path):
    script = (
        "import json, os, pathlib, subprocess, sys, time\n"
        "p = subprocess.Popen([sys.executable, '-I', '-S', '-c', 'import time; time.sleep(90)'])\n"
        "pathlib.Path('pids.txt').write_text(f'{os.getpid()} {p.pid}')\n"
        "event = {'stage':'plan','started_at':time.monotonic()}\n"
        "pathlib.Path('timings.jsonl').write_text(json.dumps(event)+'\\n{\"stage\":')\n"
        "time.sleep(90)"
    )
    usage = {}
    start = time.monotonic()
    with pytest.raises(winjob.LimitError, match="deadline"):
        limited(script, tmp_path, usage=usage)
    elapsed = usage["stopped_at"] - start
    assert 60 <= elapsed < 75
    (row,) = read_timings(tmp_path, usage)
    assert row["stage"] == "plan" and row["interrupted"] and row["elapsed_s"] > 0
    assert 0 < row["peak_job_bytes"] == usage["peak_job_bytes"]
    worker, child = map(int, (tmp_path / "pids.txt").read_text().split())
    assert worker != child
    for pid in (worker, child):
        try:
            handle = _winapi.OpenProcess(0x100000, False, pid)  # SYNCHRONIZE
        except OSError as exc:
            assert exc.winerror == 87  # process already gone
        else:
            try:
                assert _winapi.WaitForSingleObject(handle, 1000) == _winapi.WAIT_OBJECT_0
            finally:
                _winapi.CloseHandle(handle)
    print(f"Default deadline stopped the worker and child in {elapsed:.3f} s.")


def test_memory_limit_terminates_the_job_without_touching_large_allocations(tmp_path):
    script = (
        "import ctypes, time\n"
        "allocate = ctypes.windll.kernel32.VirtualAlloc\n"
        "allocate.restype = ctypes.c_void_p\n"
        f"assert not allocate(None, {winjob.MEMORY}, 0x3000, 4)\n"
        "time.sleep(35)"
    )
    with pytest.raises(winjob.LimitError, match="memory limit"):
        limited(script, tmp_path)


def test_child_process_cap_terminates_the_job(tmp_path):
    script = (
        "import subprocess, sys, time\n"
        "try:\n"
        f" for _ in range({winjob.PROCESSES}):\n"
        "  subprocess.Popen([sys.executable, '-I', '-S', '-c', 'import time; time.sleep(35)'])\n"
        "except OSError: pass\n"
        "time.sleep(35)"
    )
    with pytest.raises(winjob.LimitError, match="process limit"):
        limited(script, tmp_path)


def test_parent_directory_junction_is_never_followed(tmp_path):
    target = tmp_path / "outside" / "submission"
    target.mkdir(parents=True)
    (target / "main.tf").write_text("# not submitted")
    link = tmp_path / "link"
    _winapi.CreateJunction(str(target.parent), str(link))
    with pytest.raises(Rejected, match="not a link"):
        read_submission(link / "submission")


def test_workspace_paths_never_reuse_contents_or_collide_with_an_active_run(tmp_path, monkeypatch):
    monkeypatch.setenv("TEMP", str(tmp_path))
    with workspace() as first:
        (first / "marker.txt").write_text("private to this submission")
        with workspace() as concurrent:
            assert first != concurrent and not list(concurrent.iterdir())
        assert not concurrent.exists()
    assert not first.exists()
    with workspace() as fresh:
        assert not list(fresh.iterdir())


def test_private_profile_never_inherits_player_configuration(tmp_path, monkeypatch):
    monkeypatch.setenv("AWS_PROFILE", "not-for-terraform")
    monkeypatch.setenv("TF_REATTACH_PROVIDERS", "not-for-terraform")
    monkeypatch.setenv("HTTPS_PROXY", "not-for-terraform")
    _, env = prepare(tmp_path)
    assert "not-for-terraform" not in env.values()
    assert env["AWS_ACCESS_KEY_ID"] == env["AWS_SECRET_ACCESS_KEY"] == "test"
    for key in [
        "USERPROFILE",
        "APPDATA",
        "HOME",
        "TEMP",
        "AWS_SHARED_CREDENTIALS_FILE",
        "AWS_CONFIG_FILE",
    ]:
        assert os.path.commonpath([tmp_path, env[key]]) == str(tmp_path)
