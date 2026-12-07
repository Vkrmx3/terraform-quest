"""Loopback HTTP interface to the existing plan-only validator."""

import hmac
import json
import platform
import secrets
import tomllib
from contextlib import asynccontextmanager
from itertools import dropwhile
from threading import Lock
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, BeforeValidator, ConfigDict, ValidationError
from starlette.exceptions import HTTPException

from . import sandbox
from .inputs import MAX_BYTES, Rejected, TooLarge, check_files
from .levels import LEVELS, load_level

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


class Submission(Body):
    level_id: str
    files: dict[str, str]


class Hint(Body):
    cursor: str | None = None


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
    with (sandbox.ROOT / "tools" / "versions.toml").open("rb") as f:
        pins = tomllib.load(f)
    app.state.versions = {k: pins[k]["version"] for k in ("terraform", "aws")}
    app.state.versions["python"] = platform.python_version()
    app.state.probe = sandbox.run_worker({"probe": True})
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def local_host(request: Request, call_next):
    if request.headers.get("host", "").partition(":")[0].lower() not in {HOST, "localhost"}:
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


def level_entry(level_id):
    entry = app.state.catalog.get(level_id)
    if entry is None:
        raise problem(404, "unknown_level", "Unknown level ID.")
    return entry


def summary(spec):
    return {k: spec[k] for k in ("id", "chapter", "title")} | {"kind": "level"}


@app.get("/v1/levels")
def levels():
    return [summary(app.state.catalog[key][1]) for key in sorted(app.state.catalog)]


def receipt(level_id, tier, layer):
    payload = f"{level_id}:{tier}:{layer}".encode("ascii")
    return hmac.digest(app.state.hint_key, payload, "sha256").hex()


def reveal(spec, tier, index):
    return {
        "hint": spec["hints"][index],
        "layer": index + 1,
        "xp_cost": 1,
        "remaining": len(spec["hints"]) - index - 1,
        "cursor": receipt(spec["id"], tier, index + 1),
    }


@app.get("/v1/levels/{level_id}")
def level(level_id: str, tier: Tier = "standard"):
    root, spec = level_entry(level_id)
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
    if tier != "expert":
        starter = (root / spec["starter_code"]).read_text(encoding="utf-8")
        if tier == "guided":
            view.update(
                story=spec["story"],
                concept_card=spec.get("concept_card", ", ".join(spec["concepts"])),
                hint=reveal(spec, tier, 0),
                starter_code=starter,
            )
        else:
            view["starter_code"] = "".join(
                dropwhile(lambda line: line.startswith("#"), starter.splitlines(keepends=True))
            )
    return view


@app.post("/v1/hints/{level_id}")
def hint(level_id: str, body: Annotated[Hint, Depends(json_body(Hint, 1024))]):
    _, spec = level_entry(level_id)
    if body.tier == "expert":
        raise problem(403, "hints_disabled", "Expert tier has no hints.")
    index = 0
    if body.cursor is not None:
        for index in range(1, len(spec["hints"]) + 1):
            if body.cursor.isascii() and hmac.compare_digest(
                body.cursor, receipt(level_id, body.tier, index)
            ):
                break
        else:
            raise problem(
                400, "invalid_cursor", "Use the cursor from the preceding hint for this tier."
            )
    if index == len(spec["hints"]):
        raise problem(409, "hints_exhausted", "There are no more hints for this level.")
    return reveal(spec, body.tier, index)


@app.post("/v1/submissions")
def submission(body: Annotated[Submission, Depends(json_body(Submission, MAX_JSON_BYTES))]):
    _, spec = level_entry(body.level_id)
    try:
        check_files(body.files)
    except TooLarge as exc:
        raise problem(413, "too_large", str(exc)) from exc
    except Rejected as exc:
        raise problem(422, "invalid_files", str(exc)) from exc
    except UnicodeError as exc:
        raise problem(422, "invalid_files", "Submitted files must be valid UTF-8 text.") from exc
    ready()
    if not app.state.grade_lock.acquire(blocking=False):
        raise problem(409, "busy", "Another submission is being graded; retry after it finishes.")
    try:
        return sandbox.submit(spec, body.files)
    finally:
        app.state.grade_lock.release()


def local_server():
    import uvicorn

    return uvicorn.Server(
        uvicorn.Config(
            app,
            host=HOST,
            port=PORT,
            workers=1,
            proxy_headers=False,
            ws="none",
            access_log=False,
            timeout_graceful_shutdown=35,
        )
    )


def serve():
    local_server().run()
