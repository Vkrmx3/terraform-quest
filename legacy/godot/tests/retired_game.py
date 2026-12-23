import ctypes
import json
import os
import socket
import subprocess
import tempfile
import time
from ctypes.wintypes import DWORD, HANDLE
from pathlib import Path

import pytest

from tools import play
from validator.inputs import read_submission
from validator.levels import LEVELS, load_level
from validator.winjob import SECONDS


def memory_bytes(process):
    class Counters(ctypes.Structure):
        _fields_ = [
            ("cb", DWORD),
            ("faults", DWORD),
            ("peak_ws", ctypes.c_size_t),
            ("ws", ctypes.c_size_t),
            ("quotas_and_pagefile", ctypes.c_size_t * 6),
            ("private", ctypes.c_size_t),
        ]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    if not ctypes.windll.kernel32.K32GetProcessMemoryInfo(
        HANDLE(int(process._handle)), ctypes.byref(counters), counters.cb
    ):
        raise ctypes.WinError()
    return counters.ws, counters.private


def engine(tmp_path, script, marker, timeout, *user_args):
    args = [
        play.executable(),
        "--headless",
        "--path",
        play.GAME,
        "--script",
        f"res://tests/{script}.gd",
        "--",
        tmp_path,
        *user_args,
    ]
    log = tmp_path / "engine.log"
    peak_ws = peak_private = samples = 0
    with (
        log.open("wb") as out,
        subprocess.Popen(args, stdout=out, stderr=subprocess.STDOUT) as proc,
    ):
        deadline = time.monotonic() + timeout
        try:
            while proc.poll() is None and time.monotonic() < deadline:
                if (tmp_path / "grading").is_file() and proc.poll() is None:
                    ws, private = memory_bytes(proc)
                    peak_ws, peak_private = max(ws, peak_ws), max(private, peak_private)
                    samples += 1
                time.sleep(0.1)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    text = log.read_text(encoding="utf-8", errors="replace")
    print(text.strip())
    assert proc.returncode == 0 and marker in text and "ERROR:" not in text, text[-4000:]
    return peak_ws, peak_private, samples


def test_headless_save_feedback_tiers_hints_and_double_click(tmp_path):
    engine(tmp_path, "fast", "M3 fast:", 25)


def test_legacy_profiles_migrate_on_disk_and_recover_exact_half_xp(tmp_path):
    engine(tmp_path, "migration", "Saved v1/v2/v3 migrated to v4", 25)


@pytest.mark.slow
@pytest.mark.parametrize("tier", ("guided", "standard", "expert"))
def test_fresh_profile_completes_scale_state_production_and_standard_full_path(
    tmp_path, tier, monkeypatch
):
    monkeypatch.setenv("AWS_PROFILE", "nonexistent-test-profile")
    monkeypatch.setenv("TF_CLI_ARGS_plan", "-invalid-test-option")
    with tempfile.TemporaryDirectory(dir=tmp_path) as temp, play.checker():
        profile = Path(temp)
        (profile / "cases.json").write_text(json.dumps(play.chapter_cases()), encoding="utf-8")
        route = ["whole-game"] if os.getenv("QUEST_WHOLE_GAME") == "1" else []
        # Up to fifteen grades and the Archives fixture viewer, plus the game interactions.
        engine(
            profile,
            "chapter_run",
            "Disposable chapter run complete.",
            16 * SECONDS + 120,
            tier,
            *route,
        )
        if tier == "standard":
            assert_campaign_references(json.loads((profile / "reference-grades.json").read_bytes()))


def assert_campaign_references(observed):
    paths = list(LEVELS.glob("ch*/*/level.yaml"))
    assert len(observed) == len(paths)
    for path in paths:
        spec = load_level(path)
        level = spec["id"]
        row = observed[level]
        files = read_submission(path.parent / spec["reference_solution"], True)
        for key in files:
            if key.endswith(".tf"):
                files[key] = files[key].replace("\r\n", "\n")
            elif key == "lock-answer.txt":
                files[key] = files[key].strip()
        assert row["files"] == files, level
        grade = row["grade"]
        assert grade["passed"], grade
        planned = spec.get("state_policy") != "backend"
        assert [s["name"] for s in grade["stages"]] == [
            "safety",
            "fmt",
            "init",
            "validate",
            *(["plan", "show"] if planned else []),
            "checks",
        ]
        if level in {"L02", "L07"}:
            plan = next(s["output"] for s in grade["stages"] if s["name"] == "plan")
            if level == "L02":
                assert "village-signposts" in plan and "fallback-signpost" not in plan
            else:
                assert [r["stage"] for r in grade["timings"]] == [
                    "fmt",
                    "init",
                    "validate",
                    "plan",
                    "show",
                ]
                assert "No changes." in plan


def test_launcher_leaves_an_existing_listener_alone(monkeypatch):
    with socket.socket() as other:
        other.bind((play.HOST, 0))
        other.listen()
        monkeypatch.setattr(play, "PORT", other.getsockname()[1])
        with pytest.raises(RuntimeError, match="No process was stopped"), play.checker():
            pytest.fail("Must not use an already-owned listener.")
        with socket.create_connection(other.getsockname(), timeout=1):
            pass


@pytest.mark.slow
@pytest.mark.parametrize("level", ["L02", "L03", "L06", "L07", "L09"])
def test_veteran_trials_actual_scroll_and_save(tmp_path, level):
    (tmp_path / "cases.json").write_text(json.dumps(play.trial_test_data()), encoding="utf-8")
    with play.checker():
        timeout = 5 * SECONDS + 90 if level == "L02" else 240
        engine(
            tmp_path,
            "trial_run",
            "Veteran trials verified; disposable profile only.",
            timeout,
            level,
        )


def test_screenshots_do_not_overwrite_existing_files(tmp_path):
    existing = tmp_path / "01-village.png"
    existing.write_bytes(b"keep")
    with pytest.raises(RuntimeError, match="new or empty"):
        play.play(screenshots=tmp_path)
    assert existing.read_bytes() == b"keep"


@pytest.mark.slow
def test_l01_passing_apply_survives_a_game_restart(tmp_path):
    root = LEVELS / "ch1" / "storehouse"
    starter = (root / "starter/main.tf").read_text(encoding="utf-8").splitlines(keepends=True)
    with tempfile.TemporaryDirectory(dir=tmp_path) as temp, play.checker():
        profile = Path(temp)
        (profile / "cases.json").write_text(
            json.dumps(
                {
                    "standard": "".join(starter[1:]),
                    "draft": "# My keeper draft\n" + read_submission(root / "solution")["main.tf"],
                    "signpost": read_submission(LEVELS / "ch1/signpost-square/solution")["main.tf"],
                    "boss": play.boss_cases(),
                }
            ),
            encoding="utf-8",
        )
        engine(profile, "reload", "L01 recorded in disposable profile", 2 * SECONDS + 25, "finish")
        engine(profile, "reload", "L01 restored from disk", 5 * SECONDS + 25, "reload")
        engine(profile, "reload", "B01 defeated and restored from disk", 25, "verify-boss")


@pytest.mark.slow
def test_real_grades_from_headless_godot_scroll(tmp_path):
    root = LEVELS / "ch1" / "storehouse"
    cases = {
        "solution": read_submission(root / "solution")["main.tf"],
        "misspelled-argument": read_submission(root / "bad" / "misspelled-argument")["main.tf"],
    }
    (tmp_path / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
    with play.checker():
        ws, private, samples = engine(tmp_path, "real_grades", "M3 E2E:", 2 * SECONDS + 35)
    assert samples and ws and private
    print(
        f"Godot during grades: max working set {ws} bytes; private commit {private} bytes ({samples} samples)."
    )
