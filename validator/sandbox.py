import json
import os
import shutil
import sys
import sysconfig
import tempfile
import time
import tomllib
from contextlib import contextmanager
from pathlib import Path

from .inputs import Rejected, check_files, uses_modules
from .runner import backend

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "tools" / "policy"
WINDOWS = sys.platform == "win32"
TERRAFORM = ROOT / ".tools" / "bin" / ("terraform.exe" if WINDOWS else "terraform")
START = "import sys; sys.path[:0]=sys.argv[1:3]; from validator.worker import main; main()"


def failure(stage: str, message: str, status: str = "error") -> dict:
    return {"passed": False, "stages": [{"name": stage, "status": status, "message": message}]}


@contextmanager
def workspace():
    if not WINDOWS:
        with tempfile.TemporaryDirectory(prefix="terraform-quest-", dir="/tmp") as name:
            yield Path(name)
        return
    from .winfiles import local_path

    temp = os.environ.get("TEMP") or os.environ.get("TMP")
    if not temp:
        raise Rejected("A local Windows TEMP directory is required.")
    owned = tempfile.TemporaryDirectory(prefix="terraform-quest-", dir=local_path(Path(temp)))
    try:
        yield Path(owned.name)
    finally:
        deadline = time.monotonic() + 3
        while True:
            try:
                owned.cleanup()
                break
            except OSError as exc:
                if exc.winerror not in {5, 32, 33, 145} or time.monotonic() >= deadline:
                    raise
                time.sleep(0.05)


def prepare(base: Path) -> tuple[Path, dict[str, str]]:
    if WINDOWS:
        from .winfiles import local_path
    else:
        local_path = Path.resolve

    work, home, temp = (base / name for name in ("work", "profile", "tmp"))
    for folder in (work, home, temp):
        folder.mkdir()
    for source, name in [
        ("runtime.tf", "quest_runtime.tf"),
        (".terraform.lock.hcl", ".terraform.lock.hcl"),
    ]:
        shutil.copyfile(POLICY / source, work / name)
    mirror = str(local_path(ROOT / ".tools" / "mirror")).replace("${", "$${").replace("%{", "%%{")
    rc = base / "terraform.rc"
    rc.write_text(
        (POLICY / "terraform.rc")
        .read_text()
        .replace('"/mirror"', json.dumps(mirror, ensure_ascii=False)),
        encoding="utf-8",
    )
    empty = home / "empty-config"
    empty.touch()
    cache = base / "tfdata"
    with (ROOT / "tools" / "versions.toml").open("rb") as file:
        version = tomllib.load(file)["aws"]["version"]
    package = (
        Path("registry.terraform.io/hashicorp/aws")
        / version
        / ("windows_amd64" if WINDOWS else "linux_amd64")
    )
    source = local_path(ROOT / ".tools" / "mirror" / package)
    provider = f"terraform-provider-aws_v{version}_x5" + (".exe" if WINDOWS else "")
    if not TERRAFORM.is_file() or not (source / provider).is_file():
        setup = "tools\\tasks.cmd" if WINDOWS else "tools/tasks.sh"
        raise FileNotFoundError(f"Pinned Terraform or AWS mirror is missing; run {setup} setup.")
    installed = cache / "providers" / package
    installed.parent.mkdir(parents=True)
    if WINDOWS:
        import _winapi

        _winapi.CreateJunction(str(source), str(installed))
    else:
        installed.symlink_to(source, target_is_directory=True)
    return work, worker_environment(home, temp, rc, cache, empty)


def worker_environment(home, temp, rc, cache, empty):
    if WINDOWS:
        windows = os.environ["SystemRoot"]
        system = {"SystemRoot": windows, "WINDIR": windows, "PATH": str(Path(windows) / "System32")}
    else:
        system = {"PATH": "/usr/bin:/bin", "TMPDIR": str(temp)}
    return {
        **system,
        "HOME": str(home),
        "USERPROFILE": str(home),
        "APPDATA": str(home),
        "LOCALAPPDATA": str(home),
        "TEMP": str(temp),
        "TMP": str(temp),
        "CHECKPOINT_DISABLE": "1",
        "GOMAXPROCS": "1",
        "TF_CLI_CONFIG_FILE": str(rc),
        "TF_DATA_DIR": str(cache),
        "TF_IN_AUTOMATION": "1",
        "TF_INPUT": "0",
        "AWS_ACCESS_KEY_ID": "test",
        "AWS_SECRET_ACCESS_KEY": "test",
        "AWS_REGION": "us-east-1",
        "AWS_EC2_METADATA_DISABLED": "true",
        "AWS_SHARED_CREDENTIALS_FILE": str(empty),
        "AWS_CONFIG_FILE": str(empty),
    }


def read_timings(base: Path, usage: dict) -> list[dict]:
    log = base / "timings.jsonl"
    rows = []
    if log.is_file():
        for line in log.read_text(encoding="ascii").splitlines():
            if not line.endswith("}"):  # A killed worker can leave one partial final record.
                continue
            event = json.loads(line)
            if "started_at" in event:
                rows.append(event)
            else:
                rows[-1] = event
    if rows and "started_at" in rows[-1]:
        row = rows[-1]
        start = row.pop("started_at")
        row.update(
            interrupted=True,
            elapsed_s=round(usage["stopped_at"] - start, 3) if "stopped_at" in usage else None,
            peak_job_bytes=usage.get("peak_job_bytes"),
        )
    return rows


def run_worker(request: dict) -> dict:
    if sys.platform not in {"win32", "linux"}:
        return failure("sandbox", "A Windows Job Object is required. See README.md.")
    job = backend()
    platform = "Windows" if WINDOWS else "Linux"
    start = time.monotonic()
    try:
        with workspace() as base:
            work, env = prepare(base)
            (base / "request.json").write_text(json.dumps(request), encoding="utf-8")
            args = [
                sys.executable,
                "-I",
                "-B",
                "-S",
                "-c",
                START,
                str(ROOT),
                sysconfig.get_path("purelib"),
            ]
            usage = {}
            try:
                code = job.run_limited(
                    args,
                    work,
                    env,
                    timeout=job.SECONDS - (time.monotonic() - start),
                    usage=usage,
                )
                if code:
                    raise job.LimitError(f"Worker exited with {platform} status {code:#x}.")
                result = json.loads((base / "result.json").read_text(encoding="utf-8"))
            except job.LimitError as exc:
                result = failure("sandbox", str(exc))
            result["timings"] = rows = read_timings(base, usage)
            result["peak_job_bytes"] = usage.get("peak_job_bytes")
            result["elapsed_s"] = round(time.monotonic() - start, 3)
            final = result["stages"][-1]
            if final["status"] == "error" and "peak_job_bytes" in usage:
                where = "No Terraform command started."
                if rows:
                    last = rows[-1]
                    state = "interrupted" if last.get("interrupted") else "finished"
                    where = (
                        f"Last command: terraform {last['stage']} ({state}, {last['elapsed_s']} s)."
                    )
                final["message"] += (
                    f" {where} Wall {result['elapsed_s']} s; peak job {usage['peak_job_bytes']} bytes."
                )
            return result
    except (OSError, ValueError, job.LimitError) as exc:
        return failure("sandbox", f"Cannot run the limited {platform} worker: {exc}")


def submit(spec: dict, files: dict[str, str]) -> dict:
    policy = spec.get("scale_policy")
    try:
        check_files(files, uses_modules(spec))
    except (Rejected, UnicodeError) as exc:
        return failure("safety", str(exc), "fail")
    request = {
        "files": files,
        "allowed_resources": spec["allowed_resources"],
        "checks": spec["checks"],
        "scale_policy": policy,
        "caller_text": spec.get("caller_text"),
    }
    if state := spec.get("state_policy"):
        request["state_policy"] = state
        if state == "archive" and spec.get("archive_receipt"):
            request["archive_receipt"] = True
        if state == "backend":
            request["lock_answer"] = str(spec["lock_questions"][0]["answer"])
        else:
            request["seed"] = spec["seed"]
    if "variable_values" in spec:
        request["variable_values"] = spec["variable_values"]
    if "resource_attributes" in spec:
        request["resource_attributes"] = spec["resource_attributes"]
    return run_worker(request)


if __name__ == "__main__":
    probe = run_worker({"probe": True})
    print(probe["stages"][-1]["message"])
    sys.exit(0 if probe["passed"] else 2)
