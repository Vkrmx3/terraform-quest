"""Own the listening socket in the launcher process; never adopt somebody else's API."""

import http.client
import json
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


def play(smoke=False):
    godot = executable()
    if not godot.is_file():
        raise RuntimeError("Portable Godot is missing. Run tools\\tasks.cmd setup.")
    with checker(), tempfile.TemporaryDirectory(prefix="quest-play-") as temp:
        args = [godot, "--path", GAME]
        if smoke:
            args += ["--headless", "--script", "res://tests/smoke.gd", "--", temp]
        game = subprocess.Popen(
            args,
            cwd=GAME,
            stdout=subprocess.PIPE if smoke else None,
            stderr=subprocess.STDOUT if smoke else None,
        )
        try:
            output, _ = game.communicate(timeout=50 if smoke else None)
            if smoke:
                print(output.decode("utf-8", "replace"), end="")
                if (
                    b"Village, L01 Scroll and loopback checker ready" not in output
                    or b"ERROR:" in output
                ):
                    raise RuntimeError(
                        "The headless village did not report a successful L01 fetch."
                    )
            if game.returncode:
                raise RuntimeError(f"Godot exited with status {game.returncode}.")
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("The headless village smoke did not finish.") from exc
        finally:
            if game.poll() is None:
                game.terminate()
                game.wait()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--headless-smoke", action="store_true")
    try:
        play(parser.parse_args().headless_smoke)
    except (OSError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")
