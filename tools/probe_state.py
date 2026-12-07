"""Author-only State feasibility cases. No player files, free-form commands or AWS service."""

import json
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

CASES = (
    "bare-seed",
    "seed",
    "unbound-import",
    "bound-import",
    "moved",
    "viewer",
    "backend",
    "drift",
    "lock",
)
ADDR = "aws_s3_bucket.records"
BUCKET = "quest-archive-records"
RESOURCE = f'resource "aws_s3_bucket" "records" {{\n  bucket = "{BUCKET}"\n}}\n'
IMPORT = f'import {{\n  to = {ADDR}\n  id = "{BUCKET}"\n}}\n'
BACKEND = """terraform {
  backend "s3" {
    bucket         = "quest-vault-state"
    key            = "village/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "quest-vault-locks"
  }
}
"""


class Deny(BaseHTTPRequestHandler):
    def reject(self):
        self.server.requests.append((self.command, self.path))
        self.send_error(403, "Offline feasibility probe")

    do_HEAD = do_GET = do_POST = do_CONNECT = reject

    def log_message(self, *_):
        pass


class Trap(HTTPServer):
    def __init__(self):
        super().__init__(("127.0.0.1", 0), Deny)
        self.connections = 0
        self.requests = []

    def get_request(self):
        conn = super().get_request()
        self.connections += 1
        return conn


def fixed_steps(case, exe):
    def run(*args, fail=False):
        proc = subprocess.run([exe, *args], capture_output=True, encoding="utf-8", errors="replace")
        text = (proc.stdout + proc.stderr).strip()
        if (proc.returncode != 0) != fail:
            raise RuntimeError(f"terraform {args[0]} exited {proc.returncode}: {text}")
        return text

    run("init", "-backend=false", "-lockfile=readonly", "-input=false", "-no-color")
    if case == "backend":
        return {"init": "success", "validate": run("validate", "-no-color")}
    if case == "viewer":
        return {"list": run("state", "list"), "show": run("state", "show", "-no-color", ADDR)}
    plan = [
        "plan",
        "-refresh=false",
        "-input=false",
        "-parallelism=1",
        "-no-color",
        "-out=plan.bin",
    ]
    if case == "lock":
        with subprocess.Popen(
            [exe, "console", "-no-color"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as holder:
            try:
                for _ in range(120):
                    if Path(".terraform.tfstate.lock.info").is_file() or holder.poll() is not None:
                        break
                    time.sleep(0.05)
                return {"diagnostic": run(*plan, "-lock-timeout=0s", fail=True)}
            finally:
                holder.communicate(timeout=6)
    if case in {"unbound-import", "bound-import"}:
        run("validate", "-no-color")
    text = run(*plan, "-lock=false", fail=case == "unbound-import")
    if case == "unbound-import":
        return {"validate": "success", "diagnostic": text}
    changes = json.loads(run("show", "-json", "plan.bin"))["resource_changes"]
    return {
        "changes": [
            {
                "address": c["address"],
                "previous_address": c.get("previous_address"),
                "actions": c["change"]["actions"],
                "diff": {
                    k: [v, c["change"]["after"].get(k)]
                    for k, v in (c["change"]["before"] or {}).items()
                    if v != (c["change"]["after"] or {}).get(k)
                },
            }
            for c in changes
        ],
        "plan_text": text if case == "drift" else "",
    }


def observe(case):
    from validator.sandbox import ROOT, prepare, workspace
    from validator.winjob import run_limited

    if case not in CASES:
        raise ValueError("Unknown fixed case")
    with workspace() as base, Trap() as trap:
        thread = threading.Thread(target=trap.serve_forever, kwargs={"poll_interval": 0.05})
        thread.start()
        try:
            work, env = prepare(base)
            endpoint = f"http://127.0.0.1:{trap.server_port}"
            runtime = work / "quest_runtime.tf"
            runtime.write_text(
                runtime.read_text()
                .replace("http://127.0.0.1:1", endpoint)
                .replace('provider "aws" {', 'provider "aws" {\n  s3_force_path_style = true')
            )
            env.update(
                HTTP_PROXY=endpoint, HTTPS_PROXY=endpoint, NO_PROXY="localhost,127.0.0.1,::1"
            )
            seed = ROOT / "levels/ch4/archives/fixtures/seed.json"
            state = work / "terraform.tfstate"
            if case not in {"unbound-import", "backend"}:
                shutil.copyfile(seed, state)
                if case == "bare-seed":
                    minimal = json.loads(state.read_bytes())
                    minimal["resources"][0]["instances"][0]["attributes"] = {
                        "bucket": BUCKET,
                        "id": BUCKET,
                    }
                    state.write_text(json.dumps(minimal))
                initial = state.read_bytes()
            config = RESOURCE
            if case in {"unbound-import", "bound-import"}:
                config += IMPORT
            elif case == "moved":
                config = RESOURCE.replace('"records"', '"ledger"') + (
                    f"moved {{\n  from = {ADDR}\n  to = aws_s3_bucket.ledger\n}}\n"
                )
            elif case == "backend":
                config = BACKEND
            elif case == "drift":
                config = RESOURCE.replace(BUCKET, BUCKET + "-old")
            (work / "main.tf").write_text(config)
            usage = {}
            start = time.monotonic()
            status = run_limited(
                [sys.executable, "-I", "-S", __file__, "--fixed", case],
                work,
                env,
                usage=usage,
            )
            result = json.loads((base / "output.json").read_text(encoding="utf-8"))
            print(
                f"{case}: {time.monotonic() - start:.3f} s; {usage['peak_job_bytes']} bytes; "
                f"endpoint/proxy requests {trap.requests}; {json.dumps(result)}",
                flush=True,
            )
            assert status == 0 and "error" not in result, result
            assert (case == "unbound-import") == bool(trap.connections), trap.requests
            if case not in {"unbound-import", "backend"}:
                assert state.read_bytes() == initial
            if case in {"seed", "bound-import", "moved", "drift"}:
                (change,) = result["changes"]
                assert change["actions"] == (["delete", "create"] if case == "drift" else ["no-op"])
                if case == "moved":
                    assert change["previous_address"] == ADDR
            elif case == "viewer":
                assert result["list"] == ADDR and BUCKET in result["show"]
            elif case == "unbound-import":
                assert (
                    "HEAD",
                    "/" + BUCKET,
                ) in trap.requests and "error reading S3 Bucket" in result["diagnostic"]
            elif case == "lock":
                assert "Error acquiring the state lock" in result["diagnostic"]
            return result
        finally:
            trap.shutdown()
            thread.join()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--fixed" and sys.argv[2] in CASES:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from validator.sandbox import TERRAFORM
        from validator.winjob import verify

        verify()
        try:
            result = fixed_steps(sys.argv[2], TERRAFORM)
        except Exception as exc:
            result = {"error": str(exc)}
        (Path.cwd().parent / "output.json").write_text(json.dumps(result), encoding="utf-8")
    else:
        for selected in sys.argv[1:] or CASES:
            observe(selected)
