import re
import sys
from pathlib import Path

MAX_BYTES = 100_000
MODULE_DIR = "modules/bucket"
CHILD_FILE = MODULE_DIR + "/main.tf"
MAX_INSTANCES = 20
MAX_GUILDS = 4
NAME = re.compile(r"[a-z][a-z0-9_-]{0,62}\.(?:tf|txt|tftpl)")


def uses_modules(spec):
    return spec.get("scale_policy") in {"module", "locked_module"} or spec.get("state_policy") in {
        "hall",
        "monolith",
    }


class Rejected(ValueError):
    """A submission cannot be safely processed."""


class TooLarge(Rejected):
    """The decoded submission exceeded the shared byte budget."""


def check_name(name: str, modules=False) -> None:
    if modules and isinstance(name, str) and name.startswith(MODULE_DIR + "/"):
        name = name[len(MODULE_DIR) + 1 :]
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise Rejected("Use flat, lowercase .tf, .txt or .tftpl filenames.")
    if name in {"override.tf", "quest_runtime.tf"} or name.endswith("_override.tf"):
        raise Rejected(f"{name} is reserved for the validator.")
    if re.fullmatch(r"con|aux|prn|nul|(?:com|lpt)[0-9]", name.partition(".")[0]):
        raise Rejected(f"{name} is a reserved Windows device name.")


def check_files(files: dict[str, str], modules=False) -> None:
    total = 0
    for name, text in files.items():
        check_name(name, modules)
        if not isinstance(text, str) or "\0" in text:
            raise Rejected(f"{name} must be UTF-8 text without NUL bytes.")
        if len(text) > MAX_BYTES:
            raise TooLarge(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
        total += len(name) + len(text.encode("utf-8"))
        if total > MAX_BYTES:
            raise TooLarge(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
    if not any(name.endswith(".tf") for name in files):
        raise Rejected("Submit at least one .tf file.")


def read_submission(directory: Path, modules=False) -> dict[str, str]:
    if sys.platform == "linux":
        from .posixfiles import read_directory
    else:
        from .winfiles import read_directory

    return read_directory(directory, modules)
