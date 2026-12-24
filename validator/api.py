"""Loopback HTTP interface to the existing plan-only validator."""

import hmac
import json
import os
import platform
import re
import secrets
import tomllib
from contextlib import asynccontextmanager, contextmanager
from itertools import dropwhile
from threading import Lock
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, BeforeValidator, ConfigDict, ValidationError
from starlette.exceptions import HTTPException

from . import sandbox
from .inputs import CHILD_FILE, MAX_BYTES, Rejected, TooLarge, check_files, uses_modules
from .levels import LEVELS, load_level, trial_spec
from .placement import Placement
from .web import mount_web

HOST, PORT = "127.0.0.1", 8765
# A single submitted byte can occupy six bytes in JSON (e.g. \u0009).
MAX_JSON_BYTES = 6 * MAX_BYTES + 1024
Tier = Annotated[
    Literal["guided", "standard", "expert"],
    BeforeValidator(lambda v: v.lower() if isinstance(v, str) else v),
]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    tier: Tier = "standard"


class TrialFiles(Body):
    files: dict[str, str]


class Submission(TrialFiles):
    level_id: str


class Hint(Body):
    cursor: str | None = None


class Answers(Body):
    phase: Literal[1, 2]
    receipt: str
    answers: list[int]


class Repair(Body):
    receipt: str
    files: dict[str, str]


class QuizStart(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class QuizAnswer(QuizStart):
    receipt: str
    choice: int


def problem(status, code, message):
    return HTTPException(status, {"code": code, "message": message})


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON field.")
    return obj


def json_body(model, limit):
    async def read(request: Request):
        if (
            request.headers.get("content-type", "").partition(";")[0].strip().lower()
            != "application/json"
        ):
            raise problem(415, "media_type", "Send an application/json body.")
        if request.headers.get("content-encoding", "identity").lower() != "identity":
            raise problem(415, "media_type", "Compressed request bodies are not supported.")
        length = request.headers.get("content-length")
        oversize = problem(413, "too_large", "Request exceeds the JSON transport budget.")
        if length is not None:
            if not length.isascii() or not length.isdecimal():
                raise problem(400, "invalid_request", "Invalid Content-Length.")
            if len(length) > 16 or int(length) > limit:
                raise oversize
        data = bytearray()
        async for part in request.stream():
            if len(part) > limit - len(data):
                raise oversize
            data.extend(part)
        if length is not None and int(length) != len(data):
            raise problem(400, "invalid_request", "Content-Length did not match the body.")
        try:
            obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields)
            return model.model_validate(obj)
        except ValidationError as exc:
            raise problem(
                422, "invalid_request", "Invalid fields, types or difficulty tier."
            ) from exc
        except (ValueError, RecursionError) as exc:
            raise problem(
                400, "invalid_json", "Expected one UTF-8 JSON object with unique fields."
            ) from exc

    return read


@asynccontextmanager
async def lifespan(app):
    catalog = {}
    for path in sorted(LEVELS.glob("ch*/*/level.yaml")):
        spec = load_level(path)
        if spec["id"] in catalog:
            raise ValueError(f"Duplicate level id: {spec['id']}")
        catalog[spec["id"]] = (path.parent, spec)
    app.state.catalog = catalog
    app.state.hint_key = secrets.token_bytes(32)
    app.state.grade_lock = Lock()
    app.state.placement = Placement()
    with (sandbox.ROOT / "tools" / "versions.toml").open("rb") as f:
        pins = tomllib.load(f)
    app.state.versions = {k: pins[k]["version"] for k in ("terraform", "aws")}
    app.state.versions["python"] = platform.python_version()
    app.state.probe = sandbox.run_worker({"probe": True})
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
mount_web(app)


def forwarded_host():
    if os.environ.get("CODESPACES") != "true":
        return None
    name = os.environ.get("CODESPACE_NAME", "")
    domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "")
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    host = f"{name}-{PORT}.{domain}"
    if (
        re.fullmatch(label, name)
        and len(f"{name}-{PORT}") <= 63
        and len(host) <= 253
        and re.fullmatch(rf"{label}(?:\.{label})+", domain)
    ):
        return host
    return None


@app.middleware("http")
async def local_host(request: Request, call_next):
    hosts = request.headers.getlist("host")
    host = hosts[0].lower() if len(hosts) == 1 else ""
    if host.partition(":")[0] not in {HOST, "localhost"} and (
        host != forwarded_host()
        or request.headers.getlist("origin") not in ([], [f"https://{host}"])
    ):
        return JSONResponse({"code": "invalid_host", "message": "Use the loopback host."}, 400)
    return await call_next(request)


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    content = exc.detail
    if not isinstance(content, dict):
        code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
        content = {"code": code, "message": str(exc.detail)}
    return JSONResponse(content, exc.status_code, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def invalid_parameter(request, exc):
    return JSONResponse(
        {"code": "invalid_request", "message": "Invalid route parameters or tier."}, 422
    )


@app.exception_handler(Exception)
async def internal_error(request, exc):
    return JSONResponse({"code": "internal_error", "message": "Local API request failed."}, 500)


def ready():
    if not app.state.probe["passed"]:
        raise problem(503, "runner_unavailable", app.state.probe["stages"][-1]["message"])


@app.get("/health")
def health():
    ready()
    return {"versions": app.state.versions, "runner": "ready"}


@app.post("/v1/placement/start")
def quiz_start(_: Annotated[QuizStart, Depends(json_body(QuizStart, 1024))]):
    return app.state.placement.start()


@app.post("/v1/placement/answer")
def quiz_answer(body: Annotated[QuizAnswer, Depends(json_body(QuizAnswer, 1024))]):
    try:
        return app.state.placement.answer(body.receipt, body.choice)
    except KeyError as exc:
        raise problem(
            409, "quiz_expired", "This question is no longer active. Restart the quiz."
        ) from exc
    except ValueError as exc:
        raise problem(422, "invalid_choice", str(exc)) from exc


def level_entry(level_id):
    entry = app.state.catalog.get(level_id)
    if entry is None:
        raise problem(404, "unknown_level", "Unknown level ID.")
    return entry


def summary(spec):
    return {k: spec[k] for k in ("id", "chapter", "title")} | {
        "kind": "boss" if "boss" in spec else "level"
    }


@app.get("/v1/levels")
def levels(chapter: int = 1):
    entries = [
        summary(spec) for _, spec in app.state.catalog.values() if spec["chapter"] == chapter
    ]
    return sorted(entries, key=lambda e: (e["chapter"], e["kind"] == "boss", e["id"]))


def receipt(level_id, tier, layer):
    payload = f"{level_id}:{tier}:{layer}".encode("ascii")
    return hmac.digest(app.state.hint_key, payload, "sha256").hex()


def reveal(spec, tier, index):
    return {
        "hint": spec["hints"][index],
        "layer": index + 1,
        "xp_cost": 1,
        "remaining": len(spec["hints"]) - index - 1,
        "cursor": receipt(spec.get("hint_scope", spec["id"]), tier, index + 1),
    }


def boss_entry(level_id):
    root, spec = level_entry(level_id)
    if "boss" not in spec:
        raise problem(404, "not_a_boss", "This quest does not have boss phases.")
    return root, spec


def starter(root, spec, tier, path=None):
    source = (root / (path or spec["starter_code"])).read_text(encoding="utf-8")
    if tier == "guided":
        return source
    return "".join(dropwhile(lambda line: line.startswith("#"), source.splitlines(keepends=True)))


def boss_phase(root, spec, tier, phase):
    view = {"phase": phase, "receipt": receipt("boss/" + spec["id"], tier, phase)}
    if phase == 3:
        view["starter_code"] = starter(root, spec, tier)
        view["goal"] = spec["goal"]
        if spec.get("scale_policy") == "locked_module":
            view.update(edit_file=CHILD_FILE, readonly_files={"main.tf": spec["caller_text"]})
        elif spec.get("state_policy") == "monolith":
            view["extra_files"] = {CHILD_FILE: starter(root, spec, tier, "starter/" + CHILD_FILE)}
    else:
        questions = spec["boss"]["evidence" if phase == 1 else "causes"]
        view["questions"] = [{k: q[k] for k in ("prompt", "choices")} for q in questions]
        if phase == 1:
            view["log"] = spec["boss"]["log"]
    return view


def require_phase(level_id, body, phase):
    expected = receipt("boss/" + level_id, body.tier, phase)
    if not body.receipt.isascii() or not hmac.compare_digest(body.receipt, expected):
        raise problem(403, "phase_locked", "Complete the preceding phase on this tier first.")


@app.get("/v1/levels/{level_id}")
def level(level_id: str, tier: Tier = "standard"):
    return level_view(*level_entry(level_id), tier)


def level_view(root, spec, tier):
    view = summary(spec) | {
        "tier": tier,
        "goal": spec.get("goal", spec["story"]),
        "starter_code": "",
        "hint_count": 0 if tier == "expert" else len(spec["hints"]),
        "fixtures": sorted(
            p.name
            for p in (root / spec["fixtures"]).iterdir()
            if p.is_file() and not p.name.startswith(".")
        ),
    }
    if "boss" in spec:
        view.update(goal=spec["boss"]["symptom"], phase=1, fixtures=[])
        if tier != "expert":
            view.update(boss_phase(root, spec, tier, 1))
        if tier == "guided":
            view.update(
                story=spec["story"], concept_card=spec["concept_card"], hint=reveal(spec, tier, 0)
            )
        return view
    if tier != "expert":
        view["starter_code"] = starter(root, spec, tier)
        if tier == "guided":
            view.update(
                story=spec["story"],
                concept_card=spec.get("concept_card", ", ".join(spec["concepts"])),
                hint=reveal(spec, tier, 0),
            )
    if spec.get("scale_policy") == "module" or spec.get("state_policy") == "hall":
        view["extra_files"] = {
            CHILD_FILE: starter(root, spec, tier, "starter/" + CHILD_FILE)
            if tier != "expert"
            else ""
        }
    if spec.get("state_policy") == "archive":
        view["state_viewer"] = True
    if "lock_questions" in spec:
        view["lock_question"] = {k: spec["lock_questions"][0][k] for k in ("prompt", "choices")}
    return view


@app.get("/v1/levels/{level_id}/state")
def fixture_state(level_id: str, request: Request):
    _, spec = level_entry(level_id)
    if spec.get("state_policy") != "archive":
        raise problem(404, "no_state_view", "No fixture viewer is available here.")
    if request.query_params:
        raise problem(422, "invalid_request", "The fixture viewer accepts no arguments.")
    with job_slot():
        result = sandbox.run_worker({"view_seed": spec["seed"]})
    if not result["passed"]:
        raise problem(503, "viewer_unavailable", result["stages"][-1]["message"])
    return result["view"]


@app.post("/v1/hints/{level_id}")
def hint(level_id: str, body: Annotated[Hint, Depends(json_body(Hint, 1024))]):
    _, spec = level_entry(level_id)
    return next_hint(spec, body)


def next_hint(spec, body):
    if body.tier == "expert":
        raise problem(403, "hints_disabled", "Expert tier has no hints.")
    index = 0
    if body.cursor is not None:
        for index in range(1, len(spec["hints"]) + 1):
            if body.cursor.isascii() and hmac.compare_digest(
                body.cursor, receipt(spec.get("hint_scope", spec["id"]), body.tier, index)
            ):
                break
        else:
            raise problem(
                400, "invalid_cursor", "Use the cursor from the preceding hint for this tier."
            )
    if index == len(spec["hints"]):
        raise problem(409, "hints_exhausted", "There are no more hints for this level.")
    return reveal(spec, body.tier, index)


def trial_entry(level_id):
    root, spec = level_entry(level_id)
    if not spec.get("trial"):
        raise problem(404, "no_trial", "This quest does not have a veteran trial.")
    return root, trial_spec(spec)


@app.get("/v1/trials")
def trials():
    return {"levels": [spec["id"] for _, spec in app.state.catalog.values() if spec.get("trial")]}


@app.get("/v1/trials/{level_id}")
def trial_level(level_id: str, tier: Tier = "standard"):
    return level_view(*trial_entry(level_id), tier) | {"kind": "trial"}


@app.post("/v1/trials/{level_id}/hints")
def trial_hint(level_id: str, body: Annotated[Hint, Depends(json_body(Hint, 1024))]):
    return next_hint(trial_entry(level_id)[1], body)


@app.post("/v1/trials/{level_id}/submissions")
def trial_submission(
    level_id: str, body: Annotated[TrialFiles, Depends(json_body(TrialFiles, MAX_JSON_BYTES))]
):
    return grade_files(trial_entry(level_id)[1], body.files)


@app.post("/v1/submissions")
def submission(body: Annotated[Submission, Depends(json_body(Submission, MAX_JSON_BYTES))]):
    _, spec = level_entry(body.level_id)
    if "boss" in spec:
        raise problem(403, "phase_locked", "Use the boss repair route after both answer phases.")
    return grade_files(spec, body.files)


@app.post("/v1/bosses/{level_id}/evidence")
def evidence(level_id: str, body: Annotated[Body, Depends(json_body(Body, 1024))]):
    root, spec = boss_entry(level_id)
    return boss_phase(root, spec, body.tier, 1)


@app.post("/v1/bosses/{level_id}/answers")
def answers(level_id: str, body: Annotated[Answers, Depends(json_body(Answers, 1024))]):
    root, spec = boss_entry(level_id)
    require_phase(level_id, body, body.phase)
    questions = spec["boss"]["evidence" if body.phase == 1 else "causes"]
    if body.answers != [q["answer"] for q in questions]:
        return {"passed": False, "message": "Recheck the evidence and try your choices again."}
    return {"passed": True, **boss_phase(root, spec, body.tier, body.phase + 1)}


@app.post("/v1/bosses/{level_id}/fix")
def fix(level_id: str, body: Annotated[Repair, Depends(json_body(Repair, MAX_JSON_BYTES))]):
    _, spec = boss_entry(level_id)
    require_phase(level_id, body, 3)
    return grade_files(spec, body.files)


def grade_files(spec, files):
    try:
        check_files(files, uses_modules(spec))
    except TooLarge as exc:
        raise problem(413, "too_large", str(exc)) from exc
    except Rejected as exc:
        raise problem(422, "invalid_files", str(exc)) from exc
    except UnicodeError as exc:
        raise problem(422, "invalid_files", "Submitted files must be valid UTF-8 text.") from exc
    with job_slot():
        return sandbox.submit(spec, files)


@contextmanager
def job_slot():
    ready()
    if not app.state.grade_lock.acquire(blocking=False):
        raise problem(409, "busy", "Another submission is being graded; retry after it finishes.")
    try:
        yield
    finally:
        app.state.grade_lock.release()


def local_server():
    import uvicorn

    from .runner import backend

    return uvicorn.Server(
        uvicorn.Config(
            app,
            host=HOST,
            port=PORT,
            workers=1,
            proxy_headers=False,
            ws="none",
            access_log=False,
            timeout_graceful_shutdown=backend().SECONDS + 5,
        )
    )


def serve():
    print(f"Terraform Quest: http://{HOST}:{PORT}/", flush=True)
    local_server().run()
