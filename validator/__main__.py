import argparse
import json
import sys
from pathlib import Path

from .inputs import read_submission, uses_modules
from .levels import find_level
from .sandbox import failure, submit


def main() -> int:
    if sys.platform in {"win32", "linux"} and len(sys.argv) == 1:
        from .api import serve

        serve()
        return 0
    parser = argparse.ArgumentParser(description="Check a local submission without applying it.")
    parser.add_argument("level", help="Level ID, for example L01")
    parser.add_argument("directory", type=Path, help="Directory containing the submission files")
    args = parser.parse_args()
    if sys.platform not in {"win32", "linux"}:
        parser.exit(2, "Run the validator on x64 Windows or supported Linux.\n")
    try:
        spec = find_level(args.level)
    except ValueError as exc:
        parser.exit(2, f"{exc}\n")
    try:
        result = submit(
            spec,
            read_submission(args.directory, uses_modules(spec)),
        )
    except (OSError, ValueError) as exc:
        result = failure("safety", str(exc), "fail")
    print(json.dumps(result, indent=2))
    if result["passed"]:
        return 0
    return 2 if result["stages"][-1]["status"] == "error" else 1


if __name__ == "__main__":
    sys.exit(main())
