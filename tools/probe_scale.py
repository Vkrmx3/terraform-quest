"""Author-only offline probe. Only the two fixed, checked-in solutions can be run."""

import json
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path


def observe(quest):
    from validator.sandbox import ROOT, TERRAFORM, prepare, workspace
    from validator.winjob import run_limited

    level = ROOT / "levels" / "ch3" / quest
    with workspace() as base, socket.socket() as trap:
        work, env = prepare(base)
        trap.bind(("127.0.0.1", 0))
        trap.listen()
        endpoint = f"http://127.0.0.1:{trap.getsockname()[1]}"
        # All configured service endpoints and the HTTP(S) proxy lead to our own socket.
        runtime = work / "quest_runtime.tf"
        runtime.write_text(runtime.read_text().replace("http://127.0.0.1:1", endpoint))
        env.update(HTTP_PROXY=endpoint, HTTPS_PROXY=endpoint, NO_PROXY="localhost,127.0.0.1,::1")
        shutil.copytree(level / "solution", work, dirs_exist_ok=True)
        fixture = level / "fixtures" / "variables.tfvars.json"
        if fixture.is_file():
            shutil.copyfile(fixture, work / "guilds.auto.tfvars.json")
        usage = {}
        start = time.monotonic()
        status = run_limited(
            [sys.executable, "-I", "-S", __file__, "--fixed-steps", str(TERRAFORM)],
            work,
            env,
            usage=usage,
        )
        trap.setblocking(False)
        try:
            conn, _ = trap.accept()
        except BlockingIOError:
            pass
        else:
            conn.close()
            raise RuntimeError("The fixed fixture contacted a service/proxy endpoint.")
        if status:
            raise RuntimeError((base / "step.log").read_text(encoding="utf-8"))
        plan = json.loads((base / "result.json").read_text(encoding="utf-8"))
        root = plan["planned_values"]["root_module"]
        rows = [*root.get("resources", [])]
        for module in root.get("child_modules", []):
            rows.extend(module["resources"])
        print(
            f"{quest}: init -lockfile=readonly; plan -refresh=false; "
            f"{[r['address'] for r in rows]}; 0 service/proxy connections; "
            f"{time.monotonic() - start:.3f} s, peak {usage['peak_job_bytes']} bytes."
        )
        if quest == "barracks":
            policies = [json.loads(raw) for raw in plan["output_changes"]["roster"]["after"]]
            assert len(policies) == 2 and all(p["Statement"] for p in policies)
            print("Two local policy documents:", [p["Statement"][0]["Resource"] for p in policies])
        else:
            assert len(root["child_modules"]) == 2 and len(rows) == 2


def fixed_steps():
    base = Path.cwd().parent
    for args in (
        ["init", "-backend=false", "-input=false", "-lockfile=readonly", "-no-color"],
        [
            "plan",
            "-refresh=false",
            "-lock=false",
            "-input=false",
            "-parallelism=1",
            "-out=plan.bin",
        ],
        ["show", "-json", "plan.bin"],
    ):
        run = subprocess.run([sys.argv[2], *args], capture_output=True)
        if run.returncode:
            (base / "step.log").write_bytes(run.stdout + run.stderr)
            sys.exit(1)
    (base / "result.json").write_bytes(run.stdout)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--fixed-steps"]:
        fixed_steps()
    else:
        for quest in ("barracks", "workshop"):
            observe(quest)
