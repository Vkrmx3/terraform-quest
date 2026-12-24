import io
from types import SimpleNamespace

import pytest

from validator import posixjob, sandbox


@pytest.mark.parametrize(
    ("sample", "reason"),
    [
        ((9, 20, 2000, 0, 0), "process limit"),
        ((2, 14, 5000, 1, 0), "memory limit"),
        ((2, 256, 2000, 0, 1), "task limit"),
    ],
)
def test_kernel_events_and_sampled_ninth_process_reject_even_at_exit(sample, reason):
    samples = iter([(1, 3, 1000, 0, 0), sample])
    usage = {}
    with pytest.raises(posixjob.LimitError, match=reason):
        posixjob.supervise(lambda: next(samples), lambda _: 0, 60, usage, clock=lambda: 0)
    assert usage["peak_processes"] == sample[0] and usage["peak_job_bytes"] == sample[2]


def test_deadline_and_sample_interval_with_a_waiting_worker():
    now = 0.0
    waits = []

    def wait(seconds):
        nonlocal now
        waits.append(seconds)
        now += seconds

    with pytest.raises(posixjob.LimitError, match="deadline"):
        posixjob.supervise(lambda: (1, 1, 0, 0, 0), wait, 0.1, {}, clock=lambda: now)
    assert now == 0.1 and max(waits) <= 0.05


@pytest.mark.parametrize("fail_verify", [True, False])
def test_broker_lifeline_closes_and_unverified_worker_never_receives_launch(
    monkeypatch, fail_verify
):
    written = []
    waited = []

    class Input(io.BytesIO):
        def write(self, data):
            written.append(data)
            return super().write(data)

    broker = SimpleNamespace(
        stdin=Input(),
        stdout=io.BytesIO(b"grade-abcdefgh\n0\n"),
        wait=lambda timeout: waited.append(timeout) or 0,
    )
    monkeypatch.setattr(posixjob.os, "geteuid", lambda: 1000, raising=False)
    monkeypatch.setattr(posixjob.subprocess, "Popen", lambda *_, **kw: broker)
    monkeypatch.setattr(posixjob.select, "select", lambda handles, *args: (handles, [], []))
    monkeypatch.setattr(posixjob, "counters", lambda _: (1, 5, 8000, 0, 0))

    def verify(_):
        if fail_verify:
            raise posixjob.LimitError("unverified")

    monkeypatch.setattr(posixjob, "verify_leaf", verify)
    if fail_verify:
        with pytest.raises(posixjob.LimitError, match="unverified"):
            posixjob.run_limited(["/bin/true"], "/", {})
        assert not written
    else:
        assert posixjob.run_limited(["/bin/true"], "/", {}) == 0
        assert len(written) == 1
    assert broker.stdin.closed and broker.stdout.closed and waited


def test_guardian_detects_parent_pipe_closure_without_a_worker_exit(monkeypatch):
    from tools import quest_cgroup

    registered = []
    poll = SimpleNamespace(register=lambda *args: registered.append(args), poll=lambda _: [(0, 16)])
    monkeypatch.setattr(
        quest_cgroup, "select", SimpleNamespace(poll=lambda: poll, POLLHUP=16, POLLERR=8, POLLIN=1)
    )
    assert 0 in quest_cgroup.wait_for_parent_or_worker(4, 30)
    assert (0, 24) in registered and (4, 1) in registered


def test_linux_environment_is_an_allowlist_with_a_private_home_and_temp(tmp_path, monkeypatch):
    monkeypatch.setattr(sandbox, "WINDOWS", False)
    for name in ("AWS_PROFILE", "TF_CLI_ARGS", "HTTPS_PROXY", "GITHUB_TOKEN", "LD_PRELOAD"):
        monkeypatch.setenv(name, "must-not-reach-child")
    env = sandbox.worker_environment(
        *(tmp_path / n for n in ("home", "tmp", "rc", "data", "empty"))
    )
    assert "must-not-reach-child" not in env.values()
    assert env["AWS_ACCESS_KEY_ID"] == env["AWS_SECRET_ACCESS_KEY"] == "test"
    assert env["HOME"] == str(tmp_path / "home") and env["TMPDIR"] == str(tmp_path / "tmp")
