"""First and repeat grades of each checked-in district fixture in a fresh API process."""

import subprocess
import sys

import yaml
from fastapi.testclient import TestClient

from validator.api import app
from validator.inputs import read_submission, uses_modules
from validator.levels import LEVELS, load_level


def fixtures(chapter):
    for path in sorted((LEVELS / chapter).glob("*/level.yaml")):
        spec = load_level(path)
        yield spec, "solution", path.parent / spec["reference_solution"], ("checks", "")
        if chapter == "ch3":
            expected = (
                ("plan", "Invalid value for input variable") if "boss" in spec else ("checks", "")
            )
            yield spec, "starter", path.parent / "starter", expected
        for case, expected in yaml.safe_load(
            (path.parent / "bad/expected.yaml").read_text()
        ).items():
            yield spec, case, path.parent / "bad" / case, expected


def pair(spec, case, folder, expected):
    with TestClient(app, base_url="http://127.0.0.1:8765") as http:
        route = "/v1/submissions"
        body = {"level_id": spec["id"], "files": read_submission(folder, uses_modules(spec))}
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
        failures = []
        for run in ("cold", "warm"):
            reply = http.post(route, json=body)
            reply.raise_for_status()
            grade = reply.json()
            last = grade["stages"][-1]
            if run == "cold" and spec["id"] == "B03" and last["name"] == "plan":
                print(last.get("output", last["message"]), flush=True)
            print(
                f"{spec['id']} {case} {run}: {last['name']}/{last['status']}; {grade['elapsed_s']:.3f} s; {grade['peak_job_bytes']} bytes",
                flush=True,
            )
            if (
                grade["passed"] != (case == "solution")
                or last["name"] != expected[0]
                or last["status"] != ("pass" if case == "solution" else "fail")
                or expected[1] not in last["message"]
            ):
                failures.append((run, last))
                print("Unexpected grade:", last["message"], flush=True)
        if failures:
            raise AssertionError(failures)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    chapter = sys.argv[1] if sys.argv[1:2] in (["ch2"], ["ch3"], ["ch4"], ["ch5"]) else "ch2"
    selected = sys.argv[2:] if sys.argv[1:2] == [chapter] else sys.argv[1:]
    failed = []
    for spec, case, folder, expected in fixtures(chapter):
        if not selected:
            result = subprocess.run(
                [sys.executable, "-m", "tools.measure_wiring", chapter, spec["id"], case]
            )
            if result.returncode:
                failed.append((spec["id"], case))
        elif selected == [spec["id"], case]:
            pair(spec, case, folder, expected)
    if failed:
        sys.exit(f"Failed fixture pairs: {failed}")
