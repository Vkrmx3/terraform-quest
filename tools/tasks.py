"""Windows developer tasks. Invoke via tasks.cmd to use the verified portable interpreter."""

import argparse
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / ".tools" / "bin"


def run(*args) -> None:
    subprocess.run(args, cwd=ROOT, check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    tasks = parser.add_subparsers(dest="task", required=True)
    tasks.add_parser("setup").add_argument("--offline", type=Path, metavar="BUNDLE")
    tasks.add_parser("test").add_argument(
        "--all", action="store_true", help="include real Terraform"
    )
    tasks.add_parser("lint")
    tasks.add_parser("serve")
    play_task = tasks.add_parser("play")
    mode = play_task.add_mutually_exclusive_group()
    mode.add_argument("--headless-smoke", action="store_true")
    mode.add_argument(
        "--screenshots", type=Path, metavar="FOLDER", help="capture a disposable game"
    )
    mode.add_argument(
        "--trial-screenshots",
        type=Path,
        metavar="FOLDER",
        help="capture veteran trials and check choice layouts",
    )
    mode.add_argument(
        "--grade-timing", choices=("L02", "B01"), help="measure three real previews in a fresh game"
    )
    play_task.add_argument(
        "--chapter", type=int, choices=range(1, 6), default=1, help="district for --screenshots"
    )
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().lower() not in {"amd64", "x86_64"}:
        parser.exit(2, "Use x64 Windows.\n")
    if platform.python_version() != (ROOT / ".python-version").read_text().strip():
        parser.exit(2, "Use the pinned portable Python via tools\\tasks.cmd.\n")
    os.environ.pop("PYTHONPATH", None)
    os.environ["PYTHONNOUSERSITE"] = "1"
    py = sys.executable
    if args.task == "setup":
        bundle = [str(args.offline.resolve())] if args.offline else []
        run(py, "-I", ROOT / "tools/setup.py", *bundle)
        run(py, "-m", "validator.sandbox")
    elif args.task == "test":
        run(py, "-m", "pytest", "-q", *([] if args.all else ["-m", "not slow"]))
    elif args.task == "serve":
        run(py, "-m", "validator")
    elif args.task == "play":
        # Keep the checker in this process, even if a terminal closes the launcher.
        sys.path.insert(0, str(ROOT))
        from tools.play import play

        try:
            play(
                args.headless_smoke,
                args.screenshots,
                args.grade_timing,
                args.chapter,
                args.trial_screenshots,
            )
        except (RuntimeError, OSError) as exc:
            parser.exit(1, f"{exc}\n")
    else:
        run(py, "-m", "ruff", "check", "validator", "tools")
        run(py, "-m", "ruff", "format", "--check", "validator", "tools")
        for folder in ("tools", "levels"):
            run(BIN / "terraform.exe", "fmt", "-check", "-recursive", folder)
        run(BIN / "tflint.exe", "--chdir=tools/policy", f"--config={ROOT / 'tools/tflint.hcl'}")
        run(py, "-m", "tools.lint_levels")
        run(
            py,
            "-I",
            "-S",
            "-c",
            "import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); runpy.run_module('gdtoolkit.linter',run_name='__main__')",
            str(ROOT / ".tools" / "gdstyle"),
            "game",
        )


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode or 1)
