import threading

import pytest
from fastapi.testclient import TestClient

from tools.probe_state import Trap
from validator import sandbox
from validator.api import app
from validator.checks import check_plan, seed_identity
from validator.inputs import Rejected, read_submission
from validator.levels import LEVELS, find_level
from validator.safety import scan


def test_unchanged_state_alone_does_not_prove_the_resource_declares_its_bucket():
    spec = find_level("L07")
    address, bucket = seed_identity(spec["seed"])
    obj = {"bucket": bucket, "id": bucket}
    plan = {
        "resource_changes": [
            {
                "address": address,
                "change": {
                    "actions": ["no-op"],
                    "before": obj,
                    "after": obj,
                },
            }
        ]
    }
    declared = {"kind": "resource", "name": address}
    assert (
        "explicitly"
        in check_plan(plan, spec["checks"], {"state": [declared]}, seed=spec["seed"])[0]
    )
    assert not check_plan(
        plan, spec["checks"], {"state": [declared | {"bucket": bucket}]}, seed=spec["seed"]
    )


@pytest.mark.parametrize(
    "name",
    [
        "terraform.tfstate",
        "terraform.tfstate.backup",
        ".tfstate.backup",
        ".terraform/private.tf",
        ".terraform.lock.hcl",
        ".terraform.tfstate.lock.info",
        "village.tflock",
    ],
)
def test_state_lock_and_terraform_artifacts_cannot_enter(name):
    with pytest.raises(Rejected, match="filenames"):
        scan({"main.tf": "", name: "untrusted"}, ["aws_s3_bucket"], policy="archive")


@pytest.mark.parametrize(
    "field",
    [
        "endpoints = {}",
        'access_key = "example"',
        'secret_key = "example"',
        'profile = "example"',
        "assume_role {}",
        "use_lockfile = true",
        "region = var.region",
        'encrypt = "true"',
        'key = file("note.txt")',
    ],
)
def test_vault_accepts_only_the_five_typed_literals(field):
    src = 'terraform {\n backend "s3" {\n' + field + "\n }\n}"
    with pytest.raises(Rejected):
        scan({"main.tf": src}, [], policy="backend")


@pytest.mark.parametrize(
    "body",
    [
        'backend "local" {}',
        "cloud {}",
        "required_providers {}",
        'required_version = "1.9.8"',
        'backend "s3" {}\n backend "s3" {}',
        'backend "s3" {}\n cloud {}',
    ],
)
def test_vault_terraform_block_contains_one_s3_backend_only(body):
    with pytest.raises(Rejected):
        scan({"main.tf": "terraform {\n" + body + "\n}"}, [], policy="backend")


def test_state_policies_do_not_leak_or_allow_additive_files_to_change_the_operation():
    backend = 'terraform {\n backend "s3" {}\n}'
    imp = 'import {\n to = aws_s3_bucket.records\n id = "quest-archive-records"\n}'
    for policy, src in ((None, backend), ("archive", backend), ("drift", imp), ("backend", imp)):
        with pytest.raises(Rejected):
            scan({"main.tf": src}, ["aws_s3_bucket"], policy=policy)
    for policy, src in (("backend", backend), ("archive", imp)):
        with pytest.raises(Rejected, match="at most one"):
            scan({"a.tf": src, "b.tf": src}, [], policy=policy)
    with pytest.raises(Rejected, match="direct bucket address"):
        scan({"main.tf": imp.replace("aws_s3_bucket.records", "var.target")}, [], policy="archive")


def test_archive_receipt_is_one_named_direct_output_only():
    expr = "aws_s3_bucket.records.id"
    text = 'output "record_id" { value = ' + expr + " }"
    assert (
        scan({"main.tf": text}, ["aws_s3_bucket"], policy="archive_receipt")["state"][0]["value"]
        == expr
    )
    for rejected in (
        text.replace("record_id", "other"),
        text.replace(expr, '"quest-archive-records"'),
        text.replace(expr, "upper(" + expr + ")"),
        text.replace(expr, "aws_s3_bucket.records.bucket"),
        text + "\n" + text,
    ):
        with pytest.raises(Rejected):
            scan({"main.tf": rejected}, ["aws_s3_bucket"], policy="archive_receipt")
    for policy in ("archive", "backend", "drift"):
        with pytest.raises(Rejected):
            scan({"main.tf": text}, ["aws_s3_bucket"], policy=policy)


def test_unresolved_archive_trial_stops_before_plan(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from validator import worker
    from validator.levels import trial_spec

    spec = trial_spec(find_level("L07"))
    files = read_submission(LEVELS / "ch4/archives/trial/solution")
    files["main.tf"] = files["main.tf"].replace('id = "quest-archive-records"', 'id = "other"')
    monkeypatch.chdir(tmp_path)
    calls = []

    def command(name, _):
        assert name in {"fmt", "init", "validate"}
        calls.append(name)
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(worker, "terraform_step", command)
    grade = worker._validate(spec | {"files": files})
    assert not grade["passed"] and grade["stages"][-1]["name"] == "checks"
    assert "Declare an import" in grade["stages"][-1]["message"]
    assert calls == ["fmt", "init", "validate"]


def test_fixture_view_is_not_a_command_interface_and_uses_the_single_job(monkeypatch):
    seen = []

    def worker(request):
        seen.append(request)
        return {"passed": True, "view": {"list": "fixture"}}

    monkeypatch.setattr(sandbox, "run_worker", worker)
    with TestClient(app, base_url="http://127.0.0.1:8765") as http:
        route = "/v1/levels/L07/state"
        seen.clear()
        assert http.get(route + "?command=list").status_code == 422
        assert http.post(route, json={"path": "different"}).status_code == 405
        assert http.get("/v1/levels/B04/state").status_code == 404
        with app.state.grade_lock:
            assert http.get(route).status_code == 409
        invalid = http.post(
            "/v1/submissions",
            json={"level_id": "L07", "files": {"main.tf": "", "terraform.tfstate": "{}"}},
        )
        assert invalid.status_code == 422 and invalid.json()["code"] == "invalid_files" and not seen
        assert http.get(route).json() == {"list": "fixture"}
        assert seen == [{"view_seed": app.state.catalog["L07"][1]["seed"]}]
        assert "answer" not in http.get("/v1/levels/L08").json()["lock_question"]
        bare = http.get("/v1/levels/B04?tier=expert").json()
        assert not {"log", "questions", "receipt"} & bare.keys()
        early = http.post("/v1/bosses/B04/evidence", json={}).json()["receipt"]
        assert (
            http.post(
                "/v1/bosses/B04/fix", json={"receipt": early, "files": {"main.tf": ""}}
            ).status_code
            == 403
        )


@pytest.mark.slow
def test_real_disabled_backend_never_calls_the_endpoint_or_proxy(monkeypatch):
    original = sandbox.prepare
    with Trap() as trap:
        endpoint = f"http://127.0.0.1:{trap.server_port}"

        def guarded(base):
            work, env = original(base)
            runtime = work / "quest_runtime.tf"
            runtime.write_text(runtime.read_text().replace("http://127.0.0.1:1", endpoint))
            env.update(
                HTTP_PROXY=endpoint, HTTPS_PROXY=endpoint, NO_PROXY="localhost,127.0.0.1,::1"
            )
            return work, env

        monkeypatch.setattr(sandbox, "prepare", guarded)
        server = threading.Thread(target=trap.serve_forever, kwargs={"poll_interval": 0.05})
        server.start()
        try:
            grade = sandbox.submit(
                find_level("L08"), read_submission(LEVELS / "ch4/vault/solution")
            )
            print(f"L08 backend endpoint test: {grade.get('elapsed_s')} grading s")
            assert grade["passed"], grade
            assert [t["stage"] for t in grade["timings"]] == ["fmt", "init", "validate"]
            assert trap.connections == 0
        finally:
            trap.shutdown()
            server.join()
