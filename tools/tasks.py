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
    for name in ("setup", "web-setup"):
        tasks.add_parser(name).add_argument("--offline", type=Path, metavar="BUNDLE")
    tasks.add_parser("test").add_argument(
        "--all", action="store_true", help="include real Terraform"
    )
    tasks.add_parser("lint")
    tasks.add_parser("serve")
    tasks.add_parser("web-serve-static").add_argument("--port", type=int, default=8766)
    tasks.add_parser("web-parity")
    for name in ("web-build", "web-build-static", "web-dev", "web-test"):
        tasks.add_parser(name)
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().lower() not in {"amd64", "x86_64"}:
        parser.exit(2, "Use x64 Windows.\n")
    if platform.python_version() != (ROOT / ".python-version").read_text().strip():
        parser.exit(2, "Use the pinned portable Python via tools\\tasks.cmd.\n")
    os.environ.pop("PYTHONPATH", None)
    os.environ["PYTHONNOUSERSITE"] = "1"
    py = sys.executable
    sys.path.insert(0, str(ROOT))
    from tools import web_tooling

    if args.task in {"setup", "web-setup"}:
        bundle = args.offline.resolve() if args.offline else None
        if bundle is not None and not bundle.is_dir():
            parser.exit(2, f"Offline bundle directory not found: {bundle}\n")
        if args.task == "setup":
            run(py, "-I", ROOT / "tools/setup.py", *([bundle] if bundle else []))
            run(py, "-m", "validator.sandbox")
        web_tooling.install_node(bundle)
        web_tooling.install_packages(bundle)
        if args.task == "setup":
            web_tooling.npm("run", "build")
            web_tooling.npm("run", "build-static")
    elif args.task == "web-parity":
        run(py, "-m", "tools.web_parity")
    elif args.task == "web-serve-static":
        directory = ROOT / "web" / "dist-static"
        if not (directory / "index.html").is_file():
            parser.exit(2, "Run tools\\tasks.cmd web-build-static first.\n")
        run(
            py,
            "-I",
            "-u",
            "-m",
            "http.server",
            str(args.port),
            "--bind",
            "127.0.0.1",
            "--directory",
            directory,
        )
    elif args.task.startswith("web-"):
        web_tooling.npm("run", args.task.removeprefix("web-"))
    elif args.task == "test":
        run(py, "-m", "pytest", "-q", *([] if args.all else ["-m", "not slow"]))
    elif args.task == "serve":
        run(py, "-m", "validator")
    else:
        python_sources = ("validator", "tools", "web/public_content.py")
        run(py, "-m", "ruff", "check", *python_sources)
        run(py, "-m", "ruff", "format", "--check", *python_sources)
        for folder in ("tools", "levels"):
            run(BIN / "terraform.exe", "fmt", "-check", "-recursive", folder)
        run(BIN / "tflint.exe", "--chdir=tools/policy", f"--config={ROOT / 'tools/tflint.hcl'}")
        run(py, "-m", "tools.lint_levels")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode or 1)
