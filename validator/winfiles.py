"""Handle-based reads: do not follow junctions, symbolic links, or NT device paths."""

import ctypes as C
import msvcrt
import os
import stat
from contextlib import ExitStack, contextmanager
from ctypes.wintypes import DWORD, HANDLE, LPCWSTR
from pathlib import Path

from .inputs import MAX_BYTES, MODULE_DIR, Rejected, check_files, check_name

kernel = C.WinDLL("kernel32", use_last_error=True)
create_file = kernel.CreateFileW
create_file.argtypes = [LPCWSTR, DWORD, DWORD, C.c_void_p, DWORD, DWORD, HANDLE]
create_file.restype = HANDLE
attributes = kernel.GetFileInformationByHandleEx
attributes.argtypes = [HANDLE, C.c_int, C.c_void_p, DWORD]
attributes.restype = C.c_int
kernel.CloseHandle.argtypes = [HANDLE]
kernel.GetDriveTypeW.argtypes = [LPCWSTR]


def local_path(path: Path) -> Path:
    if str(path).startswith(("\\\\", "//")):
        raise Rejected("Use a local drive, not a network or device path.")
    path = Path(os.path.abspath(path))
    if (
        len(path.drive) != 2
        or path.drive[1] != ":"
        or kernel.GetDriveTypeW(path.anchor) not in {2, 3, 6}
    ):
        raise Rejected("A local Windows drive is required.")
    return path


@contextmanager
def opened(path: Path, directory: bool):
    # No share-write/delete: a checked component cannot be retargeted while reading its children.
    handle = create_file(str(path), 0x80 if directory else 0x80000000, 1, None, 3, 0x02200000, None)
    if handle == C.c_void_p(-1).value:
        raise C.WinError(C.get_last_error())
    try:
        tag = (DWORD * 2)()
        if not attributes(handle, 9, C.byref(tag), C.sizeof(tag)):  # FileAttributeTagInfo
            raise C.WinError(C.get_last_error())
        if (
            tag[0] & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or bool(tag[0] & stat.FILE_ATTRIBUTE_DIRECTORY) != directory
        ):
            raise Rejected(
                f"{path.name} must be a regular {'directory' if directory else 'file'}, not a link."
            )
        if directory:
            yield None
        else:
            fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
            handle = None  # the file descriptor now owns the kernel handle
            with os.fdopen(fd, "rb") as src:
                yield src
    finally:
        if handle is not None:
            kernel.CloseHandle(handle)


def read_directory(directory: Path, modules=False) -> dict[str, str]:
    directory = local_path(directory)
    files = {}
    remaining = MAX_BYTES

    def visit(folder, prefix):
        nonlocal remaining
        with os.scandir(folder) as entries:
            for entry in entries:
                name = prefix + entry.name
                if modules and name in {"modules", MODULE_DIR}:
                    with opened(folder / entry.name, True):
                        visit(folder / entry.name, name + "/")
                    continue
                check_name(name, modules)
                if prefix == "modules/":
                    raise Rejected("Only the quest's bucket module directory is allowed.")
                with opened(folder / entry.name, False) as src:
                    info = os.fstat(src.fileno())
                    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                        raise Rejected(
                            f"{name} must be a regular file without additional hard links."
                        )
                    remaining -= len(name)
                    if info.st_size > remaining:
                        raise Rejected(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
                    data = src.read(remaining + 1)
                    remaining -= len(data)
                    if remaining < 0:
                        raise Rejected(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
                    files[name] = data.decode("utf-8")

    with ExitStack() as locks:
        for component in [*reversed(directory.parents), directory]:
            if component != Path(directory.anchor):
                locks.enter_context(opened(component, True))
        visit(directory, "")
    check_files(files, modules)
    return files
