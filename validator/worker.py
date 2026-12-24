"""Plan-only worker; verify isolation before reading any submission."""

import json
import subprocess
import time
from pathlib import Path

from .checks import check_plan, seed_identity, state_contract
from .inputs import Rejected, uses_modules
from .runner import backend
from .safety import scan
from .sandbox import TERRAFORM, WINDOWS, failure

STEPS = [
    ("fmt", ["fmt", "-check", "-no-color"]),
    ("init", ["init", "-backend=false", "-input=false", "-lockfile=readonly", "-no-color"]),
    (
        "plan",
        [
            "plan",
            "-refresh=false",
            "-lock=false",
            "-input=false",
            "-parallelism=1",
            "-no-color",
            "-out=plan.bin",
        ],
    ),
    ("show", ["show", "-json", "plan.bin"]),
]


def timing(**event):
    with (Path.cwd().parent / "timings.jsonl").open("a", encoding="ascii") as log:
        log.write(json.dumps(event) + "\n")


def terraform_step(name, args):
    start = time.monotonic()
    timing(stage=name, started_at=start)
    run = subprocess.run(
        [TERRAFORM, *args], capture_output=True, encoding="utf-8", errors="replace"
    )
    timing(
        stage=name,
        elapsed_s=round(time.monotonic() - start, 3),
        peak_job_bytes=backend().peak_job_bytes(),
    )
    return run


def schema_errors(stderr: str) -> bool:
    # Only unambiguous HCL schema diagnostics count as validation. Never classify
    # provider errors, excerpts of submitted code, or a mixture as a schema failure.
    headings = {line for line in stderr.splitlines() if line.startswith("Error: ")}
    return bool(headings) and headings <= {
        "Error: Unsupported argument",
        "Error: Missing required argument",
        "Error: Unsupported block type",
    }


def install_seed(seed):
    with Path("terraform.tfstate").open("x", encoding="utf-8") as file:
        json.dump(seed, file)


def state_view(seed):
    install_seed(seed)
    address, _ = seed_identity(seed)
    output = {"address": address}
    for name, args in [
        STEPS[1],
        ("list", ["state", "list"]),
        ("show", ["state", "show", "-no-color", address]),
    ]:
        run = terraform_step(name, args)
        if run.returncode:
            return failure("viewer", (run.stderr or run.stdout)[-2000:])
        if name != "init":
            output[name] = run.stdout.strip()
    return {
        "passed": True,
        "stages": [{"name": "viewer", "status": "pass", "message": "Read fixture state."}],
        "view": output,
    }


def _validate(request: dict) -> dict:
    stages = []

    def stage(name: str, status: str, message: str, raw: str = "") -> None:
        row = {"name": name, "status": status, "message": message[:3000]}
        if raw:
            row["output"] = raw[-6000:]
        stages.append(row)

    # Charge the original bytes at admission, then give HCL2 and Terraform the same LF text.
    # Auxiliary files keep their original bytes for file()/templatefile().
    files = {
        name: text.replace("\r\n", "\n") if name.endswith(".tf") else text
        for name, text in request["files"].items()
    }
    variables = request.get("variable_values", {})
    policy = request.get("state_policy")
    try:
        bindings = scan(
            files,
            request["allowed_resources"],
            variables,
            request.get("resource_attributes"),
            "archive_receipt"
            if policy == "archive" and request.get("archive_receipt")
            else policy or request.get("scale_policy"),
            request.get("caller_text"),
        )
    except Rejected as exc:
        stage("safety", "fail", str(exc))
        return {"passed": False, "stages": stages}
    stage("safety", "pass", "HCL and workspace passed the lite safety policy.")
    if request.get("scale_policy") == "locked_module":
        files = {"main.tf": request["caller_text"], **files}
    for name, text in files.items():
        target = Path(name)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8", newline="") as file:
            file.write(text)
    if variables:
        # A player cannot supply a .tfvars.json file. Explicit -var-file overrides defaults.
        with Path("quest.tfvars.json").open("x", encoding="utf-8") as file:
            json.dump(variables, file)

    if "seed" in request:
        install_seed(request["seed"])
    steps = STEPS
    if policy in {"archive", "backend"}:
        steps = [*STEPS[:2], ("validate", ["validate", "-no-color"])]
        if policy == "archive":
            steps.extend(STEPS[2:])
    for name, args in steps:
        if name == "fmt" and uses_modules(request):
            args = [*args, "-recursive"]
        if name == "plan" and variables:
            args = [*args, "-var-file=quest.tfvars.json"]
        run = terraform_step(name, args)
        if name == "fmt" and run.returncode == 3:
            stage("fmt", "warn", "Run terraform fmt to format these files.", run.stdout)
            continue
        if run.returncode:
            detail = (run.stderr or run.stdout).strip()
            failed = "validate" if name == "plan" and schema_errors(run.stderr) else name
            stage(failed, "fail", f"terraform {name}: {detail[:1200]}", detail)
            return {"passed": False, "stages": stages}
        if name == "plan" and policy != "archive":
            stage("validate", "pass", "terraform plan validated the configuration.")
        msg = f"terraform {name} succeeded."
        if policy == "archive" and name == "plan":
            msg = "Already-bound fixture plan only; a live import was not executed."
        stage(name, "pass", msg, "" if name == "show" else run.stdout)
        if name == "validate" and policy in {"archive", "backend"}:
            # Never plan an unresolved import or open a remote backend.
            if error := state_contract(request, bindings["state"], files):
                stage("checks", "fail", error)
                return {"passed": False, "stages": stages}
            if policy == "backend":
                stage(
                    "checks",
                    "pass",
                    "Backend configuration and lock answer correct. No remote backend was opened.",
                )
                return {"passed": True, "stages": stages}
    errors = check_plan(
        json.loads(run.stdout), request["checks"], bindings, variables, request.get("seed")
    )
    stage(
        "checks", "fail" if errors else "pass", "\n".join(errors) or "The plan satisfies the quest."
    )
    return {"passed": not errors, "stages": stages}


def main() -> None:
    backend().verify()
    base = Path.cwd().parent
    try:
        request = json.loads((base / "request.json").read_text(encoding="utf-8"))
        if request.get("probe") is True:
            result = {
                "passed": True,
                "stages": [
                    {
                        "name": "sandbox",
                        "status": "pass",
                        "message": "Windows job limits verified."
                        if WINDOWS
                        else "Linux cgroup limits verified.",
                    }
                ],
            }
        elif "view_seed" in request:
            result = state_view(request["view_seed"])
        else:
            result = _validate(request)
    except (OSError, ValueError, MemoryError) as exc:
        result = failure("sandbox", f"Limited worker failed: {exc}")
    (base / "result.json").write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
