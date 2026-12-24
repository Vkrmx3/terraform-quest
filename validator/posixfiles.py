"""Read a bounded submission relative to directory handles without following links."""

import os
import stat
from contextlib import ExitStack

from .inputs import MAX_BYTES, MODULE_DIR, Rejected, check_files, check_name


def read_directory(directory, modules=False):
    directory = directory.absolute()
    if ".." in directory.parts:
        raise Rejected("Parent traversal is not a submission directory.")
    files = {}
    remaining = MAX_BYTES
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:

        def subdir(name, parent=None):
            fd = os.open(name, flags, dir_fd=parent)
            stack.callback(os.close, fd)
            return fd

        def visit(fd, prefix):
            nonlocal remaining
            for entry in os.listdir(fd):
                name = prefix + entry
                if modules and name in {"modules", MODULE_DIR}:
                    visit(subdir(entry, fd), name + "/")
                    continue
                check_name(name, modules)
                if prefix == "modules/":
                    raise Rejected("Only the quest's bucket module directory is allowed.")
                info = os.stat(entry, dir_fd=fd, follow_symlinks=False)
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                    raise Rejected(f"{name} must be a regular file without additional hard links.")
                handle = os.open(entry, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
                with os.fdopen(handle, "rb") as src:
                    opened = os.fstat(handle)
                    if not os.path.samestat(info, opened) or opened.st_nlink != 1:
                        raise Rejected(f"{name} changed while opening a regular file.")
                    remaining -= len(name)
                    if opened.st_size > remaining:
                        raise Rejected(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
                    data = src.read(remaining + 1)
                    remaining -= len(data)
                    if remaining < 0:
                        raise Rejected(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
                    files[name] = data.decode("utf-8")

        fd = subdir(directory.anchor)
        for component in directory.parts[1:]:
            fd = subdir(component, fd)
        visit(fd, "")
    check_files(files, modules)
    return files
