import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
import yaml
from fastapi.testclient import TestClient

from validator import sandbox
from validator.api import MAX_JSON_BYTES, app
from validator.inputs import MAX_BYTES, read_submission
from validator.levels import LEVELS, load_level

URL = "http://127.0.0.1:8765"
ROOT = LEVELS / "ch1" / "storehouse"
SPEC = load_level(ROOT / "level.yaml")
BAD = yaml.safe_load((ROOT / "bad" / "expected.yaml").read_text())
SUBMISSION = {"level_id": "L01", "files": {"main.tf": ""}}


@pytest.fixture
def client(monkeypatch):
    def probe(request):
        assert request == {"probe": True}
        return {"passed": True}

    monkeypatch.setattr(sandbox, "run_worker", probe)
    monkeypatch.setattr(sandbox, "submit", lambda *_: pytest.fail("unexpected runner invocation"))
    with TestClient(app, base_url=URL) as c:
        yield c


def test_catalog_is_public_and_starter_and_hints_follow_the_tier(client):
    assert client.get("/health").json()["runner"] == "ready"
    entries = client.get("/v1/levels").json()
    assert {"id": "L01", "title": SPEC["title"], "chapter": 1, "kind": "level"} in entries
    for tier in ("Guided", "Standard", "Expert"):
        response = client.get("/v1/levels/L01", params={"tier": tier})
        assert response.status_code == 200
        data = response.json()
        assert data["goal"] == SPEC["goal"] and data["fixtures"] == []
        assert not {"checks", "reference_solution", "allowed_resources", "hints"} & data.keys()
        assert all(text not in response.text for text in SPEC["hints"][1:])
        if tier == "Guided":
            assert data["starter_code"] == (ROOT / SPEC["starter_code"]).read_text()
            assert data["story"] == SPEC["story"] and data["concept_card"] == SPEC["concept_card"]
            assert data["hint"]["hint"] == SPEC["hints"][0]
        else:
            assert not {"story", "hint", "concept_card"} & data.keys()
            assert SPEC["hints"][0] not in response.text
            if tier == "Standard":
                assert "resource " in data["starter_code"] and "#" not in data["starter_code"]
            else:
                assert data["starter_code"] == "" and data["hint_count"] == 0


def test_hints_require_previous_receipt_and_do_not_mutate_progress(client):
    url = "/v1/hints/L01"
    cursor = None
    for index, expected in enumerate(SPEC["hints"], start=1):
        resp = client.post(url, json={"cursor": cursor})
        assert resp.status_code == 200 and resp.json()["hint"] == expected
        assert resp.json()["layer"] == index and resp.json()["remaining"] == 3 - index
        assert all(later not in resp.text for later in SPEC["hints"][index:])
        cursor = resp.json()["cursor"]
    assert client.post(url, json={"cursor": cursor}).json()["code"] == "hints_exhausted"
    assert client.post(url, json={}).json()["layer"] == 1
    guided = client.get("/v1/levels/L01?tier=guided").json()["hint"]["cursor"]
    assert client.post(url, json={"tier": "guided", "cursor": guided}).json()["layer"] == 2
    assert client.post(url, json={"cursor": guided}).json()["code"] == "invalid_cursor"
    assert client.post(url, json={"cursor": "3"}).status_code == 400
    assert client.post(url, json={"layer": 3}).status_code == 422
    assert client.post(url, json={"tier": "expert"}).json()["code"] == "hints_disabled"


def test_signpost_content_and_hint_receipts_are_scoped_to_the_second_level(client):
    assert [entry["id"] for entry in client.get("/v1/levels").json()][:2] == ["L01", "L02"]
    guided, standard, expert = [
        client.get(f"/v1/levels/L02?tier={tier}").json()
        for tier in ("guided", "standard", "expert")
    ]
    assert guided["id"] == "L02" and guided["fixtures"] == ["variables.tfvars.json"]
    assert "variable_values" not in guided and "reference_solution" not in guided
    assert guided["starter_code"].startswith("#") and standard["starter_code"].startswith(
        "variable "
    )
    assert expert["starter_code"] == "" and expert["hint_count"] == 0
    body = {"tier": "guided", "cursor": guided["hint"]["cursor"]}
    assert client.post("/v1/hints/L01", json=body).json()["code"] == "invalid_cursor"
    assert client.post("/v1/hints/L02", json=body).json()["layer"] == 2


@pytest.mark.parametrize(
    "method,path,kwargs,status,code",
    [
        ("GET", "/v1/levels/L99", {}, 404, "unknown_level"),
        ("GET", "/v1/levels/L01?tier=other", {}, 422, "invalid_request"),
        ("GET", "/health", {"headers": {"Host": "outside.invalid"}}, 400, "invalid_host"),
        ("GET", "/v1/submissions", {}, 405, "method_not_allowed"),
        ("GET", "/solution/main.tf", {}, 404, "not_found"),
        ("POST", "/v1/hints/L99", {"json": {}}, 404, "unknown_level"),
        (
            "POST",
            "/v1/submissions",
            {"json": SUBMISSION | {"level_id": "L99"}},
            404,
            "unknown_level",
        ),
        ("POST", "/v1/submissions", {"json": SUBMISSION | {"files": []}}, 422, "invalid_request"),
        (
            "POST",
            "/v1/submissions",
            {"json": SUBMISSION | {"tier": "other"}},
            422,
            "invalid_request",
        ),
        ("POST", "/v1/submissions", {"json": SUBMISSION | {"checks": []}}, 422, "invalid_request"),
        (
            "POST",
            "/v1/submissions",
            {"json": SUBMISSION | {"files": {"a.tf": 1}}},
            422,
            "invalid_request",
        ),
        (
            "POST",
            "/v1/submissions",
            {"json": SUBMISSION | {"files": {"..\\a.tf": ""}}},
            422,
            "invalid_files",
        ),
        (
            "POST",
            "/v1/submissions",
            {"json": SUBMISSION | {"files": {"a.tf": "\0"}}},
            422,
            "invalid_files",
        ),
    ],
)
def test_api_errors_are_structured_and_never_grade(client, method, path, kwargs, status, code):
    resp = client.request(method, path, **kwargs)
    assert resp.status_code == status
    assert set(resp.json()) == {"code", "message"} and resp.json()["code"] == code


def test_rejects_bad_json_and_limits_wire_bytes_even_without_content_length(client):
    url = "/v1/submissions"
    headers = {"Content-Type": "application/json"}
    assert client.post(url, content=b"{}").status_code == 415
    assert client.post(url, content=b"\xff", headers=headers).status_code == 400
    duplicate = b'{"level_id":"L01","files":{"main.tf":"a","main.tf":"b"}}'
    assert client.post(url, content=duplicate, headers=headers).json()["code"] == "invalid_json"
    over = str(MAX_JSON_BYTES + 1)
    assert (
        client.post(url, content=b"{}", headers=headers | {"Content-Length": over}).status_code
        == 413
    )
    resp = client.post(
        url,
        content=iter([b" " * (MAX_JSON_BYTES // 2), b" " * (MAX_JSON_BYTES // 2 + 1)]),
        headers=headers,
    )
    assert resp.status_code == 413
    files = {"main.tf": "\u00e9" * ((MAX_BYTES - len("main.tf")) // 2 + 1)}
    assert client.post(url, json=SUBMISSION | {"files": files}).json()["code"] == "too_large"


def test_wire_escaping_does_not_reduce_the_decoded_budget_or_wrap_the_result(client, monkeypatch):
    result = {
        "passed": False,
        "stages": [{"name": "safety", "status": "fail", "message": "fixture"}],
        "timings": [],
        "peak_job_bytes": 100,
    }
    files = {"main.tf": "\t" * (MAX_BYTES - len("main.tf"))}

    def grade(spec, actual):
        assert spec == SPEC and actual == files
        return result

    monkeypatch.setattr(sandbox, "submit", grade)
    wire = json.dumps(SUBMISSION | {"files": files}).replace("\\t", "\\u0009")
    response = client.post(
        "/v1/submissions", content=wire, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 200 and response.json() == result


def test_busy_request_does_not_queue_or_launch_a_second_job(client, monkeypatch):
    started, release = Event(), Event()
    calls = []

    def grade(*_):
        calls.append(True)
        started.set()
        assert release.wait(10)
        return {"passed": True, "stages": []}

    monkeypatch.setattr(sandbox, "submit", grade)
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(client.post, "/v1/submissions", json=SUBMISSION)
        try:
            assert started.wait(10)
            busy = client.post("/v1/submissions", json=SUBMISSION)
            assert busy.status_code == 409 and busy.json()["code"] == "busy"
            assert client.get("/health").status_code == 200 and len(calls) == 1
        finally:
            release.set()
        assert first.result(timeout=10).json()["passed"]
    assert client.post("/v1/submissions", json=SUBMISSION).json()["passed"] and len(calls) == 2


def test_unavailable_job_probe_refuses_grading(monkeypatch):
    monkeypatch.setattr(
        sandbox, "run_worker", lambda _: sandbox.failure("sandbox", "Limits unavailable")
    )
    monkeypatch.setattr(sandbox, "submit", lambda *_: pytest.fail("must not grade"))
    with TestClient(app, base_url=URL) as client:
        for resp in (client.get("/health"), client.post("/v1/submissions", json=SUBMISSION)):
            assert resp.status_code == 503 and resp.json()["code"] == "runner_unavailable"


@pytest.fixture(scope="module")
def real_api():
    with TestClient(app, base_url=URL) as c:
        yield c


@pytest.mark.slow
@pytest.mark.parametrize("case", ["solution", *sorted(BAD)])
def test_real_l01_grade_through_api(real_api, case):
    folder = ROOT / SPEC["reference_solution"] if case == "solution" else ROOT / "bad" / case
    reply = real_api.post("/v1/submissions", json=SUBMISSION | {"files": read_submission(folder)})
    assert reply.status_code == 200, reply.text
    result = reply.json()
    final = result["stages"][-1]
    assert result["passed"] == (case == "solution"), final
    if case == "solution":
        assert (final["name"], final["status"]) == ("checks", "pass"), final
    else:
        stage, text = BAD[case]
        assert (final["name"], final["status"]) == (stage, "fail"), final
        assert text in final["message"], final


@pytest.mark.slow
def test_real_l02_reference_uses_fixture_instead_of_player_default(real_api):
    files = read_submission(LEVELS / "ch1/signpost-square/solution")
    response = real_api.post("/v1/submissions", json={"level_id": "L02", "files": files})
    assert response.status_code == 200
    result = response.json()
    assert result["passed"] and result["stages"][-1]["name"] == "checks", result["stages"][-1]
    plan = next(s["output"] for s in result["stages"] if s["name"] == "plan")
    assert "village-signposts" in plan and "fallback-signpost" not in plan
