"""Own the listening socket in the launcher process; never adopt somebody else's API."""

import http.client
import json
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import tomllib
from contextlib import contextmanager
from pathlib import Path

from validator.api import HOST, PORT, local_server
from validator.inputs import CHILD_FILE, read_submission, uses_modules
from validator.levels import LEVELS, load_level
from validator.placement import Placement
from validator.winjob import SECONDS

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game"


def executable():
    with (ROOT / "tools" / "versions.toml").open("rb") as f:
        version = tomllib.load(f)["godot"]["version"]
    return ROOT / ".tools" / "godot" / f"Godot_v{version}_win64.exe"


@contextmanager
def checker():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            listener.bind((HOST, PORT))
        except OSError as exc:
            raise RuntimeError(
                f"Cannot own {HOST}:{PORT}; close the existing checker first. No process was stopped."
            ) from exc
        server = local_server()
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + SECONDS + 10
            while thread.is_alive() and time.monotonic() < deadline:
                if server.started:
                    conn = http.client.HTTPConnection(HOST, PORT, timeout=2)
                    try:
                        conn.request("GET", "/health")
                        resp = conn.getresponse()
                        if resp.status != 200 or json.load(resp).get("runner") != "ready":
                            raise RuntimeError(
                                "The checker is not ready. Run tools\\tasks.cmd setup."
                            )
                        break
                    finally:
                        conn.close()
                time.sleep(0.05)
            else:
                raise RuntimeError("The local checker failed to start before the health deadline.")
            yield
        finally:
            server.should_exit = True
            thread.join(SECONDS + 10)
            if thread.is_alive():
                server.force_exit = True
                raise RuntimeError("The checker did not finish its shutdown before the deadline.")


def boss_cases(district="ch1/phantom-bucket"):
    root = LEVELS / district
    spec = load_level(root / "level.yaml")
    return {
        "choices": [[q["answer"] for q in spec["boss"][key]] for key in ("evidence", "causes")],
        "reference": read_submission(root / spec["reference_solution"], True)
        if spec.get("state_policy") == "monolith"
        else (
            root
            / spec["reference_solution"]
            / (CHILD_FILE if spec.get("scale_policy") == "locked_module" else "main.tf")
        ).read_text(encoding="utf-8"),
    }


def chapter_cases():
    return {
        "quiz": {q["id"]: q["choices"][q["answer"]] for q in Placement().by_id.values()},
        "L01": (LEVELS / "ch1/storehouse/solution/main.tf").read_text(encoding="utf-8"),
        "L02": (LEVELS / "ch1/signpost-square/solution/main.tf").read_text(encoding="utf-8"),
        "L03": (LEVELS / "ch2/road-network/solution/main.tf").read_text(encoding="utf-8"),
        "L04": (LEVELS / "ch2/gatehouse/solution/main.tf").read_text(encoding="utf-8"),
        "boss": boss_cases(),
        "B02": boss_cases("ch2/circular-gate"),
        "L05": (LEVELS / "ch3/barracks/solution/main.tf").read_text(encoding="utf-8"),
        "L06": read_submission(LEVELS / "ch3/workshop/solution", True),
        "B03": boss_cases("ch3/broken-module"),
        "L07": (LEVELS / "ch4/archives/solution/main.tf").read_text(encoding="utf-8"),
        "L08": read_submission(LEVELS / "ch4/vault/solution"),
        "B04": boss_cases("ch4/drifted-vault"),
        "L09": (LEVELS / "ch5/broken-bridge/solution/main.tf").read_text(encoding="utf-8"),
        "L10": read_submission(LEVELS / "ch5/guild-hall/solution", True),
        "B05": boss_cases("ch5/legacy-monolith"),
    }


def trial_cases():
    cases = {}
    for path in sorted(LEVELS.glob("ch*/*/level.yaml")):
        spec = load_level(path)
        if not spec.get("trial"):
            continue
        folder = path.parent / "trial"
        modules = uses_modules(spec)
        bad = read_submission(path.parent / spec["reference_solution"], modules)
        if (folder / "bad.tf").is_file():
            bad["main.tf"] += "\n" + (folder / "bad.tf").read_text(encoding="utf-8")
        cases[spec["id"]] = {"bad": bad, "reference": read_submission(folder / "solution", modules)}
    return cases


def trial_test_data(choices=False):
    base = (LEVELS / "ch1/signpost-square/solution/main.tf").read_text(encoding="utf-8")
    data = {"trials": trial_cases(), "base": base}
    if choices:
        data["placement"] = list(Placement().by_id.values())
        data["bosses"] = {
            spec["id"]: [[q["answer"] for q in spec["boss"][k]] for k in ("evidence", "causes")]
            for path in sorted(LEVELS.glob("ch*/*/level.yaml"))
            if "boss" in (spec := load_level(path))
        }
    return data


def play(smoke=False, screenshots=None, grade_timing=None, chapter=1, trial_screenshots=None):
    godot = executable()
    if not godot.is_file():
        raise RuntimeError("Portable Godot is missing. Run tools\\tasks.cmd setup.")
    if chapter != 1 and screenshots is None:
        raise RuntimeError("--chapter selects the district for --screenshots.")
    if trial_screenshots is not None:
        screenshots = trial_screenshots
    if screenshots is not None:
        screenshots = Path(screenshots).resolve()
        if screenshots.exists() and (not screenshots.is_dir() or any(screenshots.iterdir())):
            raise RuntimeError("Choose a new or empty screenshots folder; nothing was overwritten.")
    with checker(), tempfile.TemporaryDirectory(prefix="quest-play-") as temp:
        args = [godot, "--path", GAME]
        marker = timeout = None
        if smoke:
            args += ["--headless", "--script", "res://tests/smoke.gd", "--", temp]
            marker, timeout = b"Village, L01 Scroll and loopback checker ready", 50
        elif grade_timing is not None:
            cases = (
                boss_cases()
                if grade_timing == "B01"
                else {"reference": (LEVELS / "ch1/signpost-square/solution/main.tf").read_text()}
            )
            (Path(temp) / "timing.json").write_text(json.dumps(cases | {"level": grade_timing}))
            args += ["--headless", "--script", "res://tests/grade_timing.gd", "--", temp]
            marker, timeout = (
                b"Fresh-launch grade timings complete; no level recorded.",
                3 * SECONDS + 30,
            )
        elif screenshots is not None:
            frames = Path(temp) / "frames"
            frames.mkdir()
            if trial_screenshots is None:
                cases = chapter_cases()
                args += ["--script", "res://tests/screenshots.gd", "--", temp, str(chapter)]
                marker, timeout = (
                    b"Window captures complete; disposable profile only.",
                    8 * SECONDS + 60,
                )
            else:
                cases = trial_test_data(choices=True)
                args += ["--script", "res://tests/trial_run.gd", "--", temp]
                marker, timeout = b"Veteran trials verified; disposable profile only.", 600
            (Path(temp) / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
        game = subprocess.Popen(
            args,
            cwd=GAME,
            stdout=subprocess.PIPE if marker else None,
            stderr=subprocess.STDOUT if marker else None,
        )
        try:
            output, _ = game.communicate(timeout=timeout)
            if marker:
                print(output.decode("utf-8", "replace"), end="")
            checked = not marker or (marker in output and b"ERROR:" not in output)
            finished = checked and not game.returncode
            if screenshots is not None and (finished or trial_screenshots is not None):
                screenshots.mkdir(parents=True, exist_ok=True)
                for frame in sorted(frames.glob("*.png")):
                    with frame.open("rb") as src, (screenshots / frame.name).open("xb") as dst:
                        shutil.copyfileobj(src, dst)
                print(f"{'Captured' if finished else 'Partial'} game PNGs: {screenshots}")
            if not checked:
                raise RuntimeError("Godot did not finish the requested play check successfully.")
            if game.returncode:
                raise RuntimeError(f"Godot exited with status {game.returncode}.")
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                "The requested play check did not finish before its deadline."
            ) from exc
        finally:
            if game.poll() is None:
                game.terminate()
                game.wait()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--headless-smoke", action="store_true")
    mode.add_argument("--screenshots", type=Path, metavar="FOLDER")
    mode.add_argument("--trial-screenshots", type=Path, metavar="FOLDER")
    mode.add_argument("--grade-timing", choices=("L02", "B01"))
    parser.add_argument("--chapter", type=int, choices=range(1, 6), default=1)
    args = parser.parse_args()
    try:
        play(
            args.headless_smoke,
            args.screenshots,
            args.grade_timing,
            args.chapter,
            args.trial_screenshots,
        )
    except (OSError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")
