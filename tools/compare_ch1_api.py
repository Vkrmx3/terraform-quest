"""Compare existing district and placement HTTP exchanges at two local Git revisions."""

import hashlib
import io
import json
import random
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import patch


def responses(
    root, placement=False, wiring=False, scale=False, state=False, production=False, trials=False
):
    sys.path.insert(0, str(root))
    from fastapi.testclient import TestClient

    from validator import api

    assert Path(api.__file__).resolve().parents[1] == Path(root).resolve()
    rows = []
    with (
        patch.object(
            api.sandbox,
            "run_worker",
            side_effect=lambda request: {
                "passed": True,
                "view": {
                    "address": "aws_s3_bucket.records",
                    "list": "fixture list",
                    "show": "fixture show",
                },
            }
            if "view_seed" in request
            else {"passed": True},
        ),
        patch.object(api.sandbox, "submit", return_value={"passed": True, "stages": []}),
        TestClient(api.app, base_url="http://127.0.0.1:8765") as client,
    ):
        api.app.state.hint_key = bytes(range(32))

        def record(method, path, status=200, **kwargs):
            r = client.request(method, path, **kwargs)
            assert r.status_code == status, (method, path, status, r.status_code, r.text)
            rows.append(
                (
                    method,
                    path,
                    hashlib.sha256(r.request.content).hexdigest(),
                    status,
                    r.content.hex(),
                )
            )
            return r.json()

        def post(path, body, status=200):
            return record("POST", path, status, json=body)

        for path in ("/health", "/v1/levels"):
            record("GET", path)
        tiers = ("guided", "standard", "expert")
        ids = ["L01", "L02", "B01"]
        if wiring:
            ids.extend(["L03", "L04", "B02"])
            record("GET", "/v1/levels?chapter=1")
            record("GET", "/v1/levels?chapter=2")
        if scale:
            ids.extend(["L05", "L06", "B03"])
            record("GET", "/v1/levels?chapter=3")
        if state:
            ids.extend(["L07", "L08", "B04"])
            record("GET", "/v1/levels?chapter=4")
            record("GET", "/v1/levels/L07/state")
            record("GET", "/v1/levels/L07/state?command=show", 422)
            record("GET", "/v1/levels/B04/state", 404)
        if production:
            ids.extend(["L09", "L10", "B05"])
            record("GET", "/v1/levels?chapter=5")
            record("GET", "/v1/levels?chapter=6")
        for level in ids:
            url = f"/v1/levels/{level}"
            hint = f"/v1/hints/{level}"
            record("GET", url)
            record("GET", url + "?tier=invalid", 422)
            for tier in tiers:
                body = {"tier": tier}
                record("GET", url + "?tier=" + tier)
                if tier == "expert":
                    post(hint, body, 403)
                    continue
                post(hint, body | {"cursor": "invalid"}, 400)
                for _ in range(3):
                    body["cursor"] = post(hint, body)["cursor"]
                post(hint, body, 409)

        files = {"main.tf": "# local wire fixture"}
        submit = "/v1/submissions"
        for level in ids:
            post(submit, {"level_id": level, "files": files}, 403 if level.startswith("B") else 200)
        if scale:
            post(
                submit, {"level_id": "L06", "files": files | {"modules/bucket/main.tf": "# child"}}
            )
        if state:
            post(submit, {"level_id": "L08", "files": files | {"lock-answer.txt": "0"}})
            post(submit, {"level_id": "L07", "files": files | {"terraform.tfstate": "{}"}}, 422)
        if production:
            multi = files | {"modules/bucket/main.tf": "# child"}
            post(submit, {"level_id": "L10", "files": multi})
            post(submit, {"level_id": "L09", "files": multi}, 422)
        if trials:
            base = "/v1/trials"
            for level in record("GET", base)["levels"]:
                url = f"{base}/{level}"
                for tier in tiers:
                    body = {"tier": tier}
                    record("GET", f"{url}?tier={tier}")
                    post(url + "/submissions", body | {"files": files})
                    if tier == "expert":
                        post(url + "/hints", body, 403)
                    else:
                        for _ in range(3):
                            body["cursor"] = post(url + "/hints", body)["cursor"]
                        post(url + "/hints", body, 409)
            record("GET", base + "/L01", 404)
        busy_fixes = []
        for level in (i for i in ids if i.startswith("B")):
            base = "/v1/bosses/" + level
            spec = api.app.state.catalog[level][1]["boss"]
            for tier in tiers:
                body = {"tier": tier}
                receipt = post(base + "/evidence", body)["receipt"]
                post(base + "/fix", body | {"files": files, "receipt": receipt}, 403)
                for phase, group in enumerate(("evidence", "causes"), 1):
                    q = body | {"phase": phase, "receipt": receipt}
                    key = [item["answer"] for item in spec[group]]
                    post(base + "/answers", q | {"answers": []})
                    post(base + "/answers", q | {"answers": key, "receipt": "invalid"}, 403)
                    receipt = post(base + "/answers", q | {"answers": key})["receipt"]
                repair_files = {"modules/bucket/main.tf": "# child"} if level == "B03" else files
                if level == "B05":
                    repair_files = multi
                post(base + "/fix", body | {"receipt": receipt, "files": repair_files})
            busy_fixes.append((base + "/fix", body | {"receipt": receipt, "files": files}))

        record("GET", "/v1/levels/unknown", 404)
        post("/v1/bosses/L01/evidence", {}, 404)
        record("GET", "/health", 400, headers={"Host": "invalid.test"})
        record("GET", submit, 405)
        record("POST", submit, 415, content=b"{}")
        record("POST", submit, 400, headers={"Content-Type": "application/json"}, content=b"{")
        post(submit, {"files": files}, 422)
        post(submit, {"level_id": "L01", "files": {}}, 422)
        post(submit, {"level_id": "L01", "files": {"main.tf": "a" * 100_001}}, 413)
        request = {"level_id": "L01", "files": files}
        with api.app.state.grade_lock:
            post(submit, request, 409)
            if state:
                record("GET", "/v1/levels/L07/state", 409)
            for url, repair in busy_fixes:
                post(url, repair, 409)
        if placement:
            quiz_responses(api, post)
        api.app.state.probe = {"passed": False, "stages": [{"message": "probe unavailable"}]}
        record("GET", "/health", 503)
        post(submit, request, 503)
    return rows


def quiz_responses(api, post):
    from validator import placement

    rng = random.Random(842)
    start, answer = "/v1/placement/start", "/v1/placement/answer"
    with (
        patch.object(placement.secrets, "choice", rng.choice),
        patch.object(placement.secrets, "SystemRandom", return_value=rng),
        patch.object(
            placement.secrets, "token_urlsafe", side_effect=lambda n: rng.randbytes(n).hex()
        ),
    ):
        post(start, {"tier": "expert"}, 422)
        post(answer, {"receipt": "missing", "choice": 0}, 409)
        for hits in (0, 3, 6):
            view = post(start, {})
            for i in range(6):
                q = view["question"]
                private = api.app.state.placement.by_id[q["id"]]
                key = q["choices"].index(private["choices"][private["answer"]])
                body = {
                    "receipt": view["receipt"],
                    "choice": key if i < hits else (key + 1) % len(q["choices"]),
                }
                if i == 0:
                    post(answer, body | {"choice": -1}, 422)
                view = post(answer, body)
                if i == 0:
                    post(answer, body, 409)


def snapshot(revision, flags):
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", revision, "validator", "levels", "tools/versions.toml"]
    )
    with tempfile.TemporaryDirectory(prefix="quest-api-") as root:
        with zipfile.ZipFile(io.BytesIO(archive)) as files:
            files.extractall(root)
        return json.loads(
            subprocess.check_output([sys.executable, "-I", __file__, "--snapshot", root, *flags])
        )


if __name__ == "__main__":
    flags = sys.argv[3:]
    scopes = [
        [],
        ["--placement"],
        ["--wiring"],
        ["--scale"],
        ["--state"],
        ["--production"],
        ["--trials"],
    ]
    if len(sys.argv) < 3 or flags not in scopes:
        sys.exit(
            "Usage: python -m tools.compare_ch1_api BASE_COMMIT TESTED_COMMIT [--placement|--wiring|--scale|--state|--production|--trials]"
        )
    if sys.argv[1] == "--snapshot":
        scope = scopes.index(flags)
        print(
            json.dumps(
                responses(
                    sys.argv[2],
                    placement=scope >= 1,
                    wiring=scope >= 2,
                    scale=scope >= 3,
                    state=scope >= 4,
                    production=scope >= 5,
                    trials=scope >= 6,
                )
            )
        )
    else:
        before, after = (snapshot(ref, flags) for ref in sys.argv[1:3])
        if before != after:
            changed = [a[:2] for a, b in zip(before, after, strict=False) if a != b]
            sys.exit(f"Changed HTTP exchanges: {changed}; counts: {len(before)}, {len(after)}")
        print(f"{len(before)} identical requests and byte-identical HTTP status/body pairs.")
