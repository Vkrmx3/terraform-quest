import json
import subprocess
import sys

import pytest
import yaml
from fastapi.testclient import TestClient

from validator.api import app
from validator.inputs import Rejected, read_submission
from validator.levels import LEVELS, load_level


def cases():
    for path in sorted(LEVELS.glob("ch*/*/level.yaml")):
        spec = load_level(path)
        root = path.parent
        yield pytest.param(
            spec,
            root / spec["reference_solution"],
            None,
            id=f"{spec['id']}-solution",
            marks=pytest.mark.slow,
        )
        known_bad = root / "bad"
        expected = yaml.safe_load((known_bad / "expected.yaml").read_text())
        folders = sorted(p for p in known_bad.iterdir() if p.is_dir())
        assert {p.name for p in folders} == set(expected), (
            f"Missing or stale expectations: {known_bad}"
        )
        for folder in folders:
            yield pytest.param(
                spec,
                folder,
                expected[folder.name],
                id=f"{spec['id']}-{folder.name}",
                marks=() if expected[folder.name][0] == "safety" else pytest.mark.slow,
            )


@pytest.fixture(scope="module")
def real_api():
    with TestClient(app, base_url="http://127.0.0.1:8765") as http:
        yield http


@pytest.mark.parametrize(("spec", "directory", "expected"), list(cases()))
def test_submission(spec, directory, expected, monkeypatch, real_api):
    # Ambient player settings must never reach Terraform.
    monkeypatch.setenv("AWS_PROFILE", "nonexistent-test-profile")
    monkeypatch.setenv("TF_CLI_ARGS_plan", "-invalid-test-option")
    files = read_submission(directory, spec.get("scale_policy") in {"module", "locked_module"})
    level = spec["id"]
    if "boss" in spec:
        url = "/v1/bosses/" + level
        token = real_api.get("/v1/levels/" + level).json()["receipt"]
        for phase, key in enumerate(("evidence", "causes"), 1):
            answers = [q["answer"] for q in spec["boss"][key]]
            token = real_api.post(
                url + "/answers", json={"phase": phase, "receipt": token, "answers": answers}
            ).json()["receipt"]
        reply = real_api.post(url + "/fix", json={"receipt": token, "files": files})
    else:
        reply = real_api.post("/v1/submissions", json={"level_id": level, "files": files})
    assert reply.status_code == 200, reply.text
    result = reply.json()
    final = result["stages"][-1]
    print(
        f"{spec['id']} {directory.name}: {final['name']}/{final['status']}; "
        f"{result.get('elapsed_s')} s; peak job {result.get('peak_job_bytes')} bytes"
    )
    if expected is None:
        assert result["passed"], result
        if level == "L02":
            plan = next(s["output"] for s in result["stages"] if s["name"] == "plan")
            assert "village-signposts" in plan and "fallback-signpost" not in plan
        planned = spec.get("state_policy") != "backend"
        assert [s["name"] for s in result["stages"]] == [
            "safety",
            "fmt",
            "init",
            "validate",
            *(["plan", "show"] if planned else []),
            "checks",
        ]
        if spec.get("state_policy") == "archive":
            assert [r["stage"] for r in result["timings"]] == [
                "fmt",
                "init",
                "validate",
                "plan",
                "show",
            ]
            assert "No changes." in next(
                s["output"] for s in result["stages"] if s["name"] == "plan"
            )
    else:
        assert not result["passed"]
        assert (final["name"], final["status"]) == (expected[0], "fail"), result
        assert expected[1] in final["message"]
        if final["name"] == "safety":
            assert len(result["stages"]) == 1


def test_input_link_is_rejected_without_reading_target(tmp_path):
    directory = tmp_path / "submission"
    directory.mkdir()
    target = tmp_path / "outside.txt"
    target.write_text("test data")
    (directory / "name.txt").hardlink_to(target)
    with pytest.raises(Rejected, match="regular file"):
        read_submission(directory)


def test_unknown_schema_version_is_not_silently_graded(tmp_path):
    path = tmp_path / "level.yaml"
    sample = next(LEVELS.glob("ch*/*/level.yaml")).read_text()
    path.write_text(sample.replace("schema_version: 1", "schema_version: 2"))
    with pytest.raises(ValueError, match="schema_version"):
        load_level(path)


@pytest.mark.slow
def test_cli_accepts_a_different_solution_with_a_format_warning(tmp_path):
    (tmp_path / "main.tf").write_text(
        'resource "aws_s3_bucket" "harvest" {\nbucket=trimspace(file("name.txt"))\n}\n'
    )
    (tmp_path / "name.txt").write_text("village-storehouse\n")
    run = subprocess.run(
        [sys.executable, "-m", "validator", "L01", str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=40,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    result = json.loads(run.stdout)
    assert result["passed"] and any(
        s["name"] == "fmt" and s["status"] == "warn" for s in result["stages"]
    )
    assert {p.name for p in tmp_path.iterdir()} == {"main.tf", "name.txt"}
