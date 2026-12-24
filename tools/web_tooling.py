"""Install the locked Windows web toolchain without a global Node, npm cache or registry config."""

import base64
import binascii
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

from tools import setup

WEB = setup.ROOT / "web"
NODE = setup.TOOLS / ("node" if sys.platform == "win32" else "linux-node")
NPM_STATE = setup.TOOLS / "npm"


def node_mismatch(release: zipfile.ZipFile, distribution: str) -> Path | None:
    expected: dict[Path, zipfile.ZipInfo | None] = {Path(): None}
    for member in release.infolist():
        relative = Path(member.filename).relative_to(distribution)
        expected.update((parent, None) for parent in relative.parents)
        expected[relative] = None if member.is_dir() else member

    pending = [Path()]
    while pending:
        relative = pending.pop()
        path = NODE / relative
        info = path.lstat()
        if relative not in expected or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            return path
        member = expected.pop(relative)
        if member is None:
            if not stat.S_ISDIR(info.st_mode):
                return path
            pending.extend(relative / name for name in os.listdir(path))
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_size != member.file_size:
            return path
        with release.open(member) as original, path.open("rb") as installed:
            if (
                hashlib.file_digest(original, "sha256").digest()
                != hashlib.file_digest(installed, "sha256").digest()
            ):
                return path
    return NODE / next(iter(expected)) if expected else None


def install_node(bundle: Path | None) -> None:
    with (setup.ROOT / "tools" / "versions.toml").open("rb") as file:
        pin = tomllib.load(file)["node"]
    version = pin["version"]
    distribution = f"node-v{version}-win-x64"
    archive = setup.verified_download(
        f"https://nodejs.org/dist/v{version}/{distribution}.zip", pin["sha256"], bundle
    )
    with zipfile.ZipFile(archive) as release:
        if os.path.lexists(NODE):
            try:
                mismatch = node_mismatch(release, distribution)
            except OSError as exc:
                raise SystemExit(
                    f"Cannot verify {NODE}: {exc}. The runtime was left untouched."
                ) from exc
            if mismatch is not None:
                raise SystemExit(
                    f"Installed Node differs from the verified release at {mismatch}. "
                    f"Left {NODE} untouched. Once all users have finished, move the directory "
                    "aside and rerun web-setup."
                )
            print(f"Verified existing Node.js {version} at {NODE}; unchanged.", flush=True)
            return
        # Publish only a new tree. Windows may allow renaming a live runtime's directory
        # but deny deleting the executable inside it.
        with tempfile.TemporaryDirectory(dir=NODE.parent) as tmp:
            release.extractall(tmp)
            (Path(tmp) / distribution).rename(NODE)
    print(f"Installed Node.js {version} (Windows x64) at {NODE}.", flush=True)


def npm(*args) -> None:
    windows = sys.platform == "win32"
    exe = NODE / ("node.exe" if windows else "bin/node")
    cli = (NODE if windows else NODE / "lib") / "node_modules" / "npm" / "bin" / "npm-cli.js"
    if not exe.is_file() or not cli.is_file():
        raise SystemExit("Portable Node and npm are missing. Run tools\\tasks.cmd web-setup.")
    if args[0] == "run" and not (WEB / "node_modules" / ".package-lock.json").is_file():
        raise SystemExit("Locked web packages are missing. Run tools\\tasks.cmd web-setup.")
    temp = NPM_STATE / "tmp"
    temp.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("NPM_", "NODE_"))}
    env.update(
        PATH=str(exe.parent) + os.pathsep + os.environ.get("PATH", ""),
        TEMP=str(temp),
        TMP=str(temp),
        NODE_COMPILE_CACHE=str(NPM_STATE / "compile-cache"),
        NPM_CONFIG_CACHE=str(NPM_STATE / "cache"),
        NPM_CONFIG_PREFIX=str(NPM_STATE / "prefix"),
        NPM_CONFIG_USERCONFIG=str(NPM_STATE / "user.npmrc"),
        NPM_CONFIG_GLOBALCONFIG=str(NPM_STATE / "global.npmrc"),
        NPM_CONFIG_OFFLINE="true",
        NPM_CONFIG_UPDATE_NOTIFIER="false",
        PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD="1",
        PLAYWRIGHT_BROWSERS_PATH=str(NPM_STATE / "browsers"),
    )
    subprocess.run([exe, cli, *args], cwd=WEB, env=env, check=True)


def locked_archives() -> dict[str, str]:
    path = WEB / "package-lock.json"
    if not path.is_file():
        raise SystemExit(f"Missing npm lockfile: {path}")
    lock = json.loads(path.read_bytes())
    if lock.get("lockfileVersion") != 3 or "" not in lock.get("packages", {}):
        raise SystemExit("Expected an npm v3 lockfile with pinned registry tarballs.")
    archives = {}
    for package, entry in lock["packages"].items():
        if not package:
            continue
        url = entry.get("resolved", "")
        parsed = urlsplit(url)
        sri = entry.get("integrity", "")
        if (
            (parsed.scheme, parsed.netloc) != ("https", "registry.npmjs.org")
            or not parsed.path.endswith(".tgz")
            or parsed.query
            or parsed.fragment
            or not sri.startswith("sha512-")
        ):
            raise SystemExit(f"Expected a SHA-512 pinned npm registry tarball for {package}.")
        try:
            digest = base64.b64decode(sri[7:], validate=True)
        except (ValueError, binascii.Error) as exc:
            raise SystemExit(f"Invalid lockfile integrity for {package}.") from exc
        if len(digest) != 64:
            raise SystemExit(f"Invalid lockfile integrity for {package}.")
        archives[digest.hex()] = url
    return archives


def install_packages(bundle: Path | None) -> None:
    # Fetch and verify every locked blob, including platform-optional dependencies that npm ci
    # might silently skip. Shorter file keys keep Windows paths usable; verification uses all bits.
    tarballs = [
        setup.verified_download(
            url, digest, bundle, name=Path("npm") / f"{digest[:64]}.tgz", algorithm="sha512"
        )
        for digest, url in locked_archives().items()
    ]
    # Seed npm by content from local files, then use the *unmodified* lockfile, always offline.
    # Bound batch size for Windows command lines and concurrent decompression.
    for start in range(0, len(tarballs), 8):
        npm("cache", "add", "--offline", "--ignore-scripts", *tarballs[start : start + 8])
    npm("ci", "--ignore-scripts", "--no-audit", "--no-fund", "--offline")
