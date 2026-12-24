import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient

from validator import sandbox
from validator.api import MAX_JSON_BYTES, app
from validator.inputs import CHILD_FILE, MAX_BYTES, read_submission
from validator.levels import LEVELS, load_level

URL = "http://127.0.0.1:8765"
ROOT = LEVELS / "ch1" / "storehouse"
SPEC = load_level(ROOT / "level.yaml")
SUBMISSION = {"level_id": "L01", "files": {"main.tf": ""}}
BOSS_ROOT = LEVELS / "ch1" / "phantom-bucket"
BOSS = load_level(BOSS_ROOT / "level.yaml")
BOSS_URL = "/v1/bosses/B01"


@pytest.fixture
def client(monkeypatch):
    def probe(request):
        assert request == {"probe": True}
        return {"passed": True}

    monkeypatch.setattr(sandbox, "run_worker", probe)
    monkeypatch.setattr(sandbox, "submit", lambda *_: pytest.fail("unexpected runner invocation"))
    with TestClient(app, base_url=URL) as c:
        yield c


def test_browser_build_and_assets_share_checker_host_without_masking_api(
    client, tmp_path, monkeypatch
):
    from validator import web

    monkeypatch.setattr(web, "DIST", tmp_path)
    assert client.get("/").status_code == 503
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<title>Territories</title>")
    (tmp_path / "assets" / "atlas-ui.js").write_text("export {};")
    page = client.get("/")
    assert page.status_code == 200 and page.headers["content-type"].startswith("text/html")
    assert "connect-src 'self'" in page.headers["content-security-policy"]
    asset = client.get("/assets/atlas-ui.js")
    assert asset.text == "export {};" and asset.headers["x-content-type-options"] == "nosniff"
    assert client.get("/", headers={"Host": "invalid.test"}).status_code == 400
    assert client.get("/assets/atlas-ui.js", headers={"Host": "invalid.test"}).status_code == 400
    assert client.get("/assets/missing.js").status_code == 404
    assert client.get("/v1/missing").json() == {"code": "not_found", "message": "Not Found"}
    assert client.post("/v1/submissions", content="{}").status_code == 415
    assert "access-control-allow-origin" not in page.headers


def test_codespace_forwarding_accepts_only_the_configured_https_origin(client, monkeypatch):
    domain = "app.github.dev"
    host = f"quest-demo-8765.{domain}"
    monkeypatch.setenv("CODESPACE_NAME", "quest-demo")
    monkeypatch.setenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", domain)
    monkeypatch.delenv("CODESPACES", raising=False)
    assert client.get("/health", headers={"Host": host}).status_code == 400
    monkeypatch.setenv("CODESPACES", "true")
    assert client.get("/health", headers={"Host": host}).status_code == 200
    for origin in [f"https://{host}", f"https://{host}.example.org", "null"]:
        response = client.post("/v1/hints/L01", json={}, headers={"Host": host, "Origin": origin})
        assert response.status_code == (200 if origin == f"https://{host}" else 400)
        assert "access-control-allow-origin" not in response.headers
    for other in [host + ".example.org", host + ":8765", host.replace("8765", "8766")]:
        assert client.get("/health", headers={"Host": other}).status_code == 400
    for missing in ("CODESPACE_NAME", "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"):
        with monkeypatch.context() as m:
            m.delenv(missing)
            assert client.get("/health", headers={"Host": host}).status_code == 400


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


def test_trial_routes_keep_hints_tiers_and_grading_separate(client, monkeypatch):
    assert set(client.get("/v1/trials").json()["levels"]) == {"L02", "L03", "L06", "L07", "L09"}
    url = "/v1/trials/L06"
    assert client.get("/v1/trials/B03").json()["code"] == "no_trial"
    guided, standard, expert = [
        client.get(url, params={"tier": tier}).json() for tier in ("guided", "standard", "expert")
    ]
    assert guided["kind"] == "trial" and guided["starter_code"].startswith("#")
    assert standard["starter_code"] and not standard["starter_code"].startswith("#")
    assert not expert["starter_code"] and expert["extra_files"] == {CHILD_FILE: ""}
    assert not {"hint", "story", "checks", "reference_solution"} & expert.keys()
    cursor = guided["hint"]["cursor"]
    body = {"tier": "guided", "cursor": cursor}
    assert client.post("/v1/hints/L06", json=body).json()["code"] == "invalid_cursor"
    assert client.post(url + "/hints", json=body).json()["layer"] == 2
    assert client.post(url + "/hints", json=body | {"tier": "standard"}).status_code == 400
    assert client.post(url + "/hints", json={"tier": "expert"}).status_code == 403
    base = client.get("/v1/levels/L06?tier=guided").json()
    assert (
        client.post(url + "/hints", json=body | {"cursor": base["hint"]["cursor"]}).status_code
        == 400
    )
    assert client.post(url + "/submissions", json={"files": {}, "checks": []}).status_code == 422
    with app.state.grade_lock:
        assert client.post(url + "/submissions", json={"files": {"main.tf": ""}}).status_code == 409
    seen = []
    monkeypatch.setattr(sandbox, "submit", lambda spec, files: seen.append(spec["checks"]) or {})
    assert client.post(url + "/submissions", json={"files": {"main.tf": ""}}).status_code == 200
    original = app.state.catalog["L06"][1]
    assert seen == [original["checks"] + original["trial"]["checks"]]


def boss_questions(phase):
    return [q["answer"] for q in BOSS["boss"]["evidence" if phase == 1 else "causes"]]


@pytest.mark.parametrize(
    ("hits", "expected_tier", "chapter"),
    [([False] * 6, "guided", 1), ([True, False] * 3, "standard", 1), ([True] * 6, "expert", 3)],
)
def test_placement_adapts_without_repeating_or_returning_answers(
    client, hits, expected_tier, chapter
):
    quiz = app.state.placement
    bands = list(quiz.bank)
    band, seen = 1, set()
    view = client.post("/v1/placement/start", json={}).json()
    for number, correct in enumerate(hits, 1):
        question = view["question"]
        assert view["number"] == number and view["total"] == 6
        assert set(question) == {"id", "prompt", "choices"} and question["id"] not in seen
        seen.add(question["id"])
        private = quiz.by_id[question["id"]]
        assert private in quiz.bank[bands[band]]
        key = question["choices"].index(private["choices"][private["answer"]])
        chosen = key if correct else (key + 1) % len(question["choices"])
        reply = client.post(
            "/v1/placement/answer", json={"receipt": view["receipt"], "choice": chosen}
        )
        assert reply.status_code == 200
        view = reply.json()
        band = min(2, max(0, band + (1 if correct else -1)))
    assert view == {
        "result": {
            "recommended_tier": expected_tier,
            "intended_chapter": chapter,
            "starting_chapter": 1,
        }
    }


def test_placement_rejects_replays_invalid_choices_and_client_selected_scores(client):
    start, answer = "/v1/placement/start", "/v1/placement/answer"
    assert client.post(start, json={"tier": "expert"}).status_code == 422
    body = {"receipt": client.post(start, json={}).json()["receipt"], "choice": 0}
    assert client.post(answer, json=body | {"choice": -1}).json()["code"] == "invalid_choice"
    assert client.post(answer, json=body | {"hits": 6}).status_code == 422
    assert client.post(answer, json=body | {"receipt": "x" * 1025}).status_code == 413
    assert client.post(answer, json=body).status_code == 200
    assert client.post(answer, json=body).json()["code"] == "quiz_expired"


def boss_step(client, view, tier="standard", choices=None):
    phase = view["phase"]
    body = {
        "tier": tier,
        "phase": phase,
        "receipt": view["receipt"],
        "answers": boss_questions(phase) if choices is None else choices,
    }
    return client.post(BOSS_URL + "/answers", json=body)


@pytest.mark.parametrize("tier", ["guided", "standard", "expert"])
def test_boss_tiers_and_each_wrong_choice_stays_in_its_phase(client, tier):
    catalog = client.get("/v1/levels").json()
    assert [row["id"] for row in catalog] == ["L01", "L02", "B01"] and catalog[-1]["kind"] == "boss"
    view = client.get("/v1/levels/B01", params={"tier": tier}).json()
    assert view["phase"] == 1 and not view["starter_code"] and not view["fixtures"]
    assert ("concept_card" in view) == ("hint" in view) == ("story" in view) == (tier == "guided")
    if tier == "expert":
        assert not {"questions", "receipt", "log"} & view.keys() and view["hint_count"] == 0
        assert client.post("/v1/hints/B01", json={"tier": tier}).status_code == 403
        view = client.post(BOSS_URL + "/evidence", json={"tier": tier}).json()
    assert view["log"] == BOSS["boss"]["log"]
    for phase in (1, 2):
        assert view["phase"] == phase
        expected = boss_questions(phase)
        assert len(view["questions"]) == len(expected)
        for i, question in enumerate(view["questions"]):
            assert set(question) == {"prompt", "choices"}
            wrong = expected.copy()
            wrong[i] = (wrong[i] + 1) % len(question["choices"])
            retry = boss_step(client, view, tier, wrong).json()
            assert set(retry) == {"passed", "message"} and not retry["passed"]
        view = boss_step(client, view, tier).json()
        assert view["passed"]
    assert view["phase"] == 3 and "buckte =" in view["starter_code"]
    assert view["starter_code"].startswith("#") == (tier == "guided")
    assert view["starter_code"] != read_submission(BOSS_ROOT / "solution")["main.tf"]


def test_boss_receipts_do_not_cross_phases_routes_or_tiers(client):
    start = client.get("/v1/levels/B01").json()
    hint = client.post("/v1/hints/B01", json={}).json()["cursor"]
    repair = {"files": {"main.tf": ""}}
    assert client.post("/v1/submissions", json=repair | {"level_id": "B01"}).status_code == 403
    for bad in ("", "invented", hint):
        assert boss_step(client, start | {"receipt": bad}).status_code == 403
    assert boss_step(client, start | {"phase": 2}).status_code == 403
    assert boss_step(client, start, "expert").status_code == 403
    second = boss_step(client, start).json()
    fix_url = BOSS_URL + "/fix"
    for token in ("", hint, start["receipt"], second["receipt"]):
        assert client.post(fix_url, json=repair | {"receipt": token}).status_code == 403
    repair["receipt"] = boss_step(client, second).json()["receipt"]
    assert client.post(fix_url, json=repair | {"tier": "guided"}).status_code == 403
    assert (
        client.post(fix_url, json=repair | {"files": {"main.tf": "x" * MAX_BYTES}}).status_code
        == 413
    )
    assert (
        client.post(
            BOSS_URL + "/answers", content=b"x" * 1025, headers={"Content-Type": "application/json"}
        ).status_code
        == 413
    )
    assert (
        client.post(
            BOSS_URL + "/evidence", json={}, headers={"Host": "outside.invalid"}
        ).status_code
        == 400
    )
    with app.state.grade_lock:
        assert client.post(fix_url, json=repair).json()["code"] == "busy"
    assert client.post("/v1/bosses/L02/evidence", json={}).status_code == 404


def test_second_district_is_additive_and_uses_its_own_phase_receipts(client):
    assert [r["id"] for r in client.get("/v1/levels?chapter=2").json()] == ["L03", "L04", "B02"]
    boss = "/v1/bosses/B02"
    assert client.post("/v1/submissions", json=SUBMISSION | {"level_id": "B02"}).status_code == 403
    start = client.get("/v1/levels/B02?tier=expert").json()
    assert "log" not in start and "receipt" not in start
    start = client.post(boss + "/evidence", json={"tier": "expert"}).json()
    assert "Error: Cycle:" in start["log"] and "answer" not in start["questions"][0]
    request = {"tier": "expert", "phase": 1, "answers": [], "receipt": start["receipt"]}
    assert not client.post(boss + "/answers", json=request).json()["passed"]
    assert client.post(BOSS_URL + "/answers", json=request).status_code == 403
    assert client.post(boss + "/answers", json=request | {"phase": 2}).status_code == 403
    assert (
        client.post(
            boss + "/fix",
            json={"tier": "expert", "receipt": start["receipt"], "files": {"main.tf": ""}},
        ).status_code
        == 403
    )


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


def test_scale_catalog_files_and_phase_isolation(client):
    assert [r["id"] for r in client.get("/v1/levels?chapter=3").json()] == ["L05", "L06", "B03"]
    view = client.get("/v1/levels/L06?tier=expert").json()
    assert view["starter_code"] == "" and view["extra_files"] == {CHILD_FILE: ""}
    boss = "/v1/bosses/B03"
    view = client.get("/v1/levels/B03?tier=expert").json()
    assert not {"readonly_files", "questions", "receipt", "log"} & view.keys()
    files = {CHILD_FILE: "# child"}
    assert (
        client.post("/v1/submissions", json={"level_id": "B03", "files": files}).status_code == 403
    )
    view = client.post(boss + "/evidence", json={}).json()
    for phase, group in enumerate(("evidence", "causes"), 1):
        body = {"phase": phase, "answers": [], "receipt": view["receipt"]}
        assert not client.post(boss + "/answers", json=body).json()["passed"]
        assert (
            client.post(
                boss + "/fix", json={"files": files, "receipt": view["receipt"]}
            ).status_code
            == 403
        )
        assert client.post(boss + "/answers", json=body | {"tier": "expert"}).status_code == 403
        assert client.post("/v1/bosses/B02/answers", json=body).status_code == 403
        spec = app.state.catalog["B03"][1]
        view = client.post(
            boss + "/answers", json=body | {"answers": [q["answer"] for q in spec["boss"][group]]}
        ).json()
    assert view["edit_file"] == CHILD_FILE and view["readonly_files"] == {
        "main.tf": spec["caller_text"]
    }


def test_production_exposes_two_editable_files_only_when_the_boss_repair_is_unlocked(client):
    assert [r["id"] for r in client.get("/v1/levels?chapter=5").json()] == ["L09", "L10", "B05"]
    hall = client.get("/v1/levels/L10?tier=expert").json()
    assert hall["starter_code"] == "" and hall["extra_files"] == {CHILD_FILE: ""}
    assert not {"seed", "checks", "reference_solution"} & hall.keys()
    boss = "/v1/bosses/B05"
    expert = {"tier": "expert"}
    view = client.get("/v1/levels/B05?tier=expert").json()
    assert not {"receipt", "log", "questions", "extra_files"} & view.keys()
    files = {"main.tf": "", CHILD_FILE: ""}
    assert (
        client.post("/v1/submissions", json={"level_id": "B05", "files": files}).status_code == 403
    )
    view = client.post(boss + "/evidence", json=expert).json()
    private = app.state.catalog["B05"][1]["boss"]
    for phase, group in enumerate(("evidence", "causes"), 1):
        assert "extra_files" not in view and all(
            set(q) == {"prompt", "choices"} for q in view["questions"]
        )
        body = expert | {"phase": phase, "receipt": view["receipt"]}
        assert (
            client.post(
                boss + "/fix", json=expert | {"receipt": view["receipt"], "files": files}
            ).status_code
            == 403
        )
        assert client.post("/v1/bosses/B04/answers", json=body | {"answers": []}).status_code == 403
        assert not client.post(boss + "/answers", json=body | {"answers": []}).json()["passed"]
        view = client.post(
            boss + "/answers", json=body | {"answers": [q["answer"] for q in private[group]]}
        ).json()
    assert view["phase"] == 3 and set(view["extra_files"]) == {CHILD_FILE}
    assert "readonly_files" not in view and "moved {" not in view["starter_code"]
    repair = expert | {
        "receipt": view["receipt"],
        "files": files | {"modules/bucket/terraform.tfstate": ""},
    }
    assert client.post(boss + "/fix", json=repair).json()["code"] == "invalid_files"
