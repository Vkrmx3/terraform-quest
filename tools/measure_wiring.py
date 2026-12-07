"""First and repeat grades of each checked-in Wiring fixture in a fresh API process."""

import subprocess
import sys

import yaml
from fastapi.testclient import TestClient

from validator.api import app
from validator.inputs import read_submission
from validator.levels import LEVELS, load_level


def fixtures():
    for path in sorted((LEVELS / "ch2").glob("*/level.yaml")):
        spec = load_level(path)
        yield spec, "solution", path.parent / spec["reference_solution"], ("checks", "")
        for case, expected in yaml.safe_load(
            (path.parent / "bad/expected.yaml").read_text()
        ).items():
            yield spec, case, path.parent / "bad" / case, expected


def pair(spec, case, folder, expected):
    with TestClient(app, base_url="http://127.0.0.1:8765") as http:
        route = "/v1/submissions"
        body = {"level_id": spec["id"], "files": read_submission(folder)}
        if "boss" in spec:
            route = "/v1/bosses/" + spec["id"]
            token = http.post(route + "/evidence", json={}).json()["receipt"]
            for phase, group in enumerate(("evidence", "causes"), 1):
                keys = [q["answer"] for q in spec["boss"][group]]
                token = http.post(
                    route + "/answers", json={"phase": phase, "receipt": token, "answers": keys}
                ).json()["receipt"]
            body = {"receipt": token, "files": body["files"]}
            route += "/fix"
        for run in ("cold", "warm"):
            reply = http.post(route, json=body)
            reply.raise_for_status()
            grade = reply.json()
            last = grade["stages"][-1]
            print(
                f"{spec['id']} {case} {run}: {last['name']}/{last['status']}; {grade['elapsed_s']:.3f} s; {grade['peak_job_bytes']} bytes",
                flush=True,
            )
            assert (
                grade["passed"] == (case == "solution")
                and last["name"] == expected[0]
                and expected[1] in last["message"]
            ), last


if __name__ == "__main__":
    for spec, case, folder, expected in fixtures():
        if len(sys.argv) == 1:
            subprocess.run(
                [sys.executable, "-m", "tools.measure_wiring", spec["id"], case], check=True
            )
        elif sys.argv[1:] == [spec["id"], case]:
            pair(spec, case, folder, expected)
