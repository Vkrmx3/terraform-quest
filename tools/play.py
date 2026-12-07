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
            deadline = time.monotonic() + 40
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
            thread.join(40)
            if thread.is_alive():
                server.force_exit = True
                raise RuntimeError("The checker did not finish its shutdown before the deadline.")


def play(smoke=False, screenshots=None):
    godot = executable()
    if not godot.is_file():
        raise RuntimeError("Portable Godot is missing. Run tools\\tasks.cmd setup.")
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
        elif screenshots is not None:
            frames = Path(temp) / "frames"
            frames.mkdir()
            shutil.copyfile(
                ROOT / "levels/ch1/storehouse/solution/main.tf", Path(temp) / "reference.tf"
            )
            shutil.copyfile(
                ROOT / "levels/ch1/signpost-square/solution/main.tf", Path(temp) / "signpost.tf"
            )
            args += ["--script", "res://tests/screenshots.gd", "--", temp]
            marker, timeout = b"Window captures complete; no level recorded.", 260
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
                if marker not in output or b"ERROR:" in output:
                    raise RuntimeError(
                        "Godot did not finish the requested play check successfully."
                    )
            if game.returncode:
                raise RuntimeError(f"Godot exited with status {game.returncode}.")
            if screenshots is not None:
                screenshots.mkdir(parents=True, exist_ok=True)
                for frame in sorted(frames.glob("*.png")):
                    with frame.open("rb") as src, (screenshots / frame.name).open("xb") as dst:
                        shutil.copyfileobj(src, dst)
                print(f"Captured game PNGs: {screenshots}")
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
    args = parser.parse_args()
    try:
        play(args.headless_smoke, args.screenshots)
    except (OSError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")
