import os
import re
import stat
from pathlib import Path

MAX_BYTES = 100_000
NAME = re.compile(r"[a-z][a-z0-9_-]{0,62}\.(?:tf|txt|tftpl)")


class Rejected(ValueError):
    """A submission cannot be safely processed."""


def check_name(name: str) -> None:
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise Rejected("Use flat, lowercase .tf, .txt or .tftpl filenames.")
    if name in {"override.tf", "quest_runtime.tf"} or name.endswith("_override.tf"):
        raise Rejected(f"{name} is reserved for the validator.")


def check_files(files: dict[str, str]) -> None:
    total = 0
    for name, text in files.items():
        check_name(name)
        if not isinstance(text, str) or "\0" in text:
            raise Rejected(f"{name} must be UTF-8 text without NUL bytes.")
        if len(text) > MAX_BYTES:
            raise Rejected(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
        total += len(name) + len(text.encode("utf-8"))
        if total > MAX_BYTES:
            raise Rejected(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
    if not any(name.endswith(".tf") for name in files):
        raise Rejected("Submit at least one .tf file.")


def read_submission(directory: Path) -> dict[str, str]:
    """Read only flat regular files; never follow player-supplied links or block on a FIFO."""
    files = {}
    remaining = MAX_BYTES
    root = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with os.scandir(root) as entries:
            for entry in entries:
                name = entry.name
                check_name(name)
                if not entry.is_file(follow_symlinks=False):
                    raise Rejected(f"{name} must be a regular file, not a link or directory.")
                data = read_regular(root, name, remaining - len(name))
                remaining -= len(name) + len(data)
                files[name] = data.decode("utf-8")
    finally:
        os.close(root)
    check_files(files)
    return files


def read_regular(root: int, name: str, budget: int) -> bytes:
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=root)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise Rejected(f"{name} must be a regular file without additional hard links.")
        if info.st_size > budget:
            raise Rejected(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
        with os.fdopen(fd, "rb", closefd=False) as src:
            data = src.read(budget + 1)
        if len(data) > budget:
            raise Rejected(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
        return data
    finally:
        os.close(fd)
