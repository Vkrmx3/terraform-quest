"""Reproduce the fixed Production plan evidence. Never takes HCL, paths or state from a player."""

import copy
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ("replace", "prevent", "ignore", "module-fork", "module-move")
ENVS = ("dev", "prod")
KINDS = ("records", "assets")
BRIDGE = {"anchor": "quest-bridge-anchor", "span": "quest-bridge-live"}


def seed(names):
    state = json.loads((ROOT / "levels/ch4/archives/fixtures/seed.json").read_bytes())
    template = state["resources"].pop()
    for label, bucket in names.items():
        resource = copy.deepcopy(template)
        resource["name"] = label
        resource["instances"][0]["attributes"].update(id=bucket, bucket=bucket)
        state["resources"].append(resource)
    return state


def fixed_files(case):
    if case not in CASES:
        raise ValueError("Unknown fixed case")
    if case in ("replace", "prevent", "ignore"):
        rule = {
            "replace": "",
            "prevent": "prevent_destroy = true",
            "ignore": "ignore_changes = [bucket]",
        }[case]
        lifecycle = "  lifecycle {\n    " + rule + "\n  }\n" if rule else ""
        main = (
            'resource "aws_s3_bucket" "anchor" { bucket = "quest-bridge-anchor" }\n'
            'resource "aws_s3_bucket" "span" {\n  bucket = "quest-bridge-next"\n'
            "  depends_on = [aws_s3_bucket.anchor]\n" + lifecycle + "}\n"
        )
        return BRIDGE, {"main.tf": main}
    names = {f"{e}_{k}": f"quest-{e}-{k}" for e in ENVS for k in KINDS}
    child = "".join(
        f'variable "{k}" {{ type = string }}\nresource "aws_s3_bucket" "{k}" {{ bucket = var.{k} }}\n'
        for k in KINDS
    )
    main = ""
    for env in ENVS:
        main += f'module "{env}" {{\n  source = "./modules/bucket"\n'
        main += "".join(f'  {k} = "{names[f"{env}_{k}"]}"\n' for k in KINDS) + "}\n"
        if case == "module-move":
            for kind in KINDS:
                main += (
                    f"moved {{\n  from = aws_s3_bucket.{env}_{kind}\n"
                    f"  to = module.{env}.aws_s3_bucket.{kind}\n}}\n"
                )
    return names, {"main.tf": main, "modules/bucket/main.tf": child}


def fixed_steps(case):
    sys.path.insert(0, str(ROOT))
    from validator.sandbox import TERRAFORM
    from validator.winjob import verify

    verify()

    def run(*args, expected=0):
        proc = subprocess.run(
            [TERRAFORM, *args], capture_output=True, encoding="utf-8", errors="replace"
        )
        text = (proc.stdout + proc.stderr).strip()
        if proc.returncode != expected:
            raise RuntimeError(text[-3000:])
        return text

    run("init", "-backend=false", "-lockfile=readonly", "-input=false", "-no-color")
    text = run(
        "plan",
        "-refresh=false",
        "-lock=false",
        "-input=false",
        "-parallelism=1",
        "-out=plan.bin",
        "-no-color",
        expected=int(case == "prevent"),
    )
    if case == "prevent":
        assert "Instance cannot be destroyed" in text and "lifecycle.prevent_destroy" in text
        return {"diagnostic": text[text.index("Error:") :]}
    plan = json.loads(run("show", "-json", "plan.bin"))
    config = plan["configuration"]["root_module"]
    changes = plan["resource_changes"]
    rows = [
        [
            r["address"],
            r.get("previous_address"),
            r["change"]["actions"],
            (r["change"]["before"] or {}).get("id"),
            (r["change"]["after"] or {}).get("id"),
        ]
        for r in changes
    ]
    if case in ("ignore", "replace"):
        span = next(r for r in config["resources"] if r["name"] == "span")
        change = next(r for r in changes if r["name"] == "span")
        assert span["depends_on"] == ["aws_s3_bucket.anchor"] and "depends_on" not in change
        assert change["change"]["actions"] == (
            ["no-op"] if case == "ignore" else ["delete", "create"]
        )
        return {
            "configuration_depends_on": span["depends_on"],
            "change_keys": sorted(change),
            "rows": rows,
        }
    if case == "module-move":
        assert len(rows) == 4 and all(
            prev and acts == ["no-op"] and before == after for _, prev, acts, before, after in rows
        )
    else:
        assert sum(r[2] == ["delete"] for r in rows) == sum(r[2] == ["create"] for r in rows) == 4
    return {
        "rows": rows,
        "plan_summary": [line for line in text.splitlines() if line.startswith("Plan:")],
    }


def observe(case):
    from tools.probe_state import Trap
    from validator.sandbox import prepare, workspace
    from validator.winjob import run_limited

    names, files = fixed_files(case)
    with workspace() as base, Trap() as trap:
        work, env = prepare(base)
        endpoint = f"http://127.0.0.1:{trap.server_port}"
        runtime = work / "quest_runtime.tf"
        runtime.write_text(runtime.read_text().replace("http://127.0.0.1:1", endpoint))
        env.update(HTTP_PROXY=endpoint, HTTPS_PROXY=endpoint, NO_PROXY="localhost,127.0.0.1,::1")
        state = work / "terraform.tfstate"
        state.write_bytes(json.dumps(seed(names)).encode())
        original = state.read_bytes()
        for name, content in files.items():
            path = work / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        server = threading.Thread(target=trap.serve_forever, kwargs={"poll_interval": 0.05})
        server.start()
        try:
            usage = {}
            start = time.monotonic()
            status = run_limited(
                [sys.executable, "-I", "-S", __file__, "--fixed", case], work, env, usage=usage
            )
            result = json.loads((base / "output.json").read_bytes())
            print(
                f"{case}: {time.monotonic() - start:.3f} s; {usage['peak_job_bytes']} bytes; {trap.connections} connections; {json.dumps(result)}",
                flush=True,
            )
            assert (
                status == 0
                and "error" not in result
                and trap.connections == 0
                and state.read_bytes() == original
            )
        finally:
            trap.shutdown()
            server.join()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--fixed" and sys.argv[2] in CASES:
        try:
            outcome = fixed_steps(sys.argv[2])
        except Exception as exc:
            outcome = {"error": str(exc)}
        (Path.cwd().parent / "output.json").write_text(json.dumps(outcome), encoding="utf-8")
    else:
        for selected in sys.argv[1:] or CASES:
            observe(selected)
