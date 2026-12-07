"""Compare the pre-placement Chapter 1 HTTP contract at two local Git revisions."""

import hashlib
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import patch


def responses(root):
    sys.path.insert(0, str(root))
    from fastapi.testclient import TestClient

    from validator import api

    assert Path(api.__file__).resolve().parents[1] == Path(root).resolve()
    rows = []
    with (
        patch.object(api.sandbox, "run_worker", return_value={"passed": True}),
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
        for level in ("L01", "L02", "B01"):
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
        for level in ("L01", "L02", "B01"):
            post(submit, {"level_id": level, "files": files}, 403 if level == "B01" else 200)
        base = "/v1/bosses/B01"
        spec = api.app.state.catalog["B01"][1]["boss"]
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
            post(base + "/fix", body | {"receipt": receipt, "files": files})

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
            post(base + "/fix", body | {"receipt": receipt, "files": files}, 409)
        api.app.state.probe = {"passed": False, "stages": [{"message": "probe unavailable"}]}
        record("GET", "/health", 503)
        post(submit, request, 503)
    return rows


def snapshot(revision):
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", revision, "validator", "levels", "tools/versions.toml"]
    )
    with tempfile.TemporaryDirectory(prefix="quest-api-") as root:
        with zipfile.ZipFile(io.BytesIO(archive)) as files:
            files.extractall(root)
        return json.loads(
            subprocess.check_output([sys.executable, "-I", __file__, "--snapshot", root])
        )


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: python -m tools.compare_ch1_api BASE_COMMIT TESTED_COMMIT")
    if sys.argv[1] == "--snapshot":
        print(json.dumps(responses(sys.argv[2])))
    else:
        before, after = (snapshot(ref) for ref in sys.argv[1:])
        if before != after:
            changed = [a[:2] for a, b in zip(before, after, strict=False) if a != b]
            sys.exit(f"Changed HTTP exchanges: {changed}; counts: {len(before)}, {len(after)}")
        print(f"{len(before)} identical requests and byte-identical HTTP status/body pairs.")
