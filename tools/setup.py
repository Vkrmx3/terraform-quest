"""Install verified Windows release archives and locked wheels. Never called during play."""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
CACHE = TOOLS / "downloads"


class GitHubAssetOrigin(urllib.request.HTTPRedirectHandler):
    """Keep the upstream signed object and query; use its Azure origin if the CDN is unreachable."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlsplit(newurl)
        if target.scheme == "https" and target.hostname == "release-assets.githubusercontent.com":
            newurl = target._replace(netloc="releaseassetproduction.blob.core.windows.net").geturl()
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str, dest: Path) -> None:
    github = url.startswith("https://github.com/")
    try:
        response = urllib.request.urlopen(url, timeout=15 if github else 120)
    except (TimeoutError, urllib.error.URLError):
        if not github:
            raise
        response = urllib.request.build_opener(GitHubAssetOrigin).open(url, timeout=60)
    with response as src, dest.open("wb") as dst:
        shutil.copyfileobj(src, dst)


def verified_download(
    url: str, checksum: str, bundle: Path | None, *, name: Path | None = None, algorithm="sha256"
) -> Path:
    name = name or Path(url.rsplit("/", 1)[1])
    cache = CACHE / name
    cache.parent.mkdir(parents=True, exist_ok=True)
    source = bundle / name if bundle is not None else cache

    def verify(path):
        with path.open("rb") as src:
            if hashlib.file_digest(src, algorithm).hexdigest() != checksum:
                raise SystemExit(
                    f"Checksum mismatch: {source} ({url}). Replace it and rerun setup."
                )

    if source.is_file() and source.resolve() == cache.resolve():
        verify(source)
        return cache
    with tempfile.TemporaryDirectory(dir=cache.parent) as tmp:
        pending = Path(tmp) / "download"
        if bundle is None:
            fetch(url, pending)
        elif source.is_file():
            shutil.copyfile(source, pending)
        else:
            raise SystemExit(f"Offline bundle is missing {name} ({url})")
        verify(pending)
        pending.replace(cache)
    return cache


def install(
    url: str, checksum: str, members: dict[str, Path], bundle: Path | None, *, algorithm="sha256"
) -> None:
    with zipfile.ZipFile(verified_download(url, checksum, bundle, algorithm=algorithm)) as archive:
        for name, path in members.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            # Keep verified executable identities stable across setup runs (and AV scans).
            if path.is_file() and path.stat().st_size == archive.getinfo(name).file_size:
                with archive.open(name) as expected, path.open("rb") as installed:
                    if (
                        hashlib.file_digest(installed, "sha256").digest()
                        == hashlib.file_digest(expected, "sha256").digest()
                    ):
                        continue
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                pending = Path(tmp) / path.name
                with archive.open(name) as src, pending.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                pending.replace(path)


def install_wheels(bundle: Path | None) -> None:
    with (ROOT / "uv.lock").open("rb") as file:
        packages = tomllib.load(file)["package"]
    requirements = TOOLS / (
        "windows-requirements.txt" if sys.platform == "win32" else "linux-requirements.txt"
    )
    requirements.write_text(
        "\n".join(
            f"{p['name']}=={p['version']} " + " ".join("--hash=" + w["hash"] for w in p["wheels"])
            for p in packages
            if "registry" in p["source"]
        )
        + "\n",
        encoding="utf-8",
    )
    install_locked(requirements, bundle)


def install_locked(requirements: Path, bundle: Path | None, target: Path | None = None) -> None:
    env = {**os.environ, "PIP_CONFIG_FILE": os.devnull, "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
    pip = [
        sys.executable,
        "-I",
        "-m",
        "pip",
        "--isolated",
        "--disable-pip-version-check",
        "--no-cache-dir",
    ]
    locked = ["--only-binary=:all:", "--no-deps", "--require-hashes", "-r", str(requirements)]
    if bundle is None and any(CACHE.glob("*.whl")):
        # Ask pip to verify the whole platform-specific lock, not the installed environment.
        cached = subprocess.run(
            [
                *pip,
                "install",
                "-q",
                "--dry-run",
                "--ignore-installed",
                "--no-index",
                "--find-links",
                str(CACHE),
                *locked,
            ],
            env=env,
            capture_output=True,
        )
        if cached.returncode == 0:
            bundle = CACHE
    source = (
        ["--no-index", "--find-links", str(bundle)]
        if bundle
        else ["--index-url", "https://pypi.org/simple"]
    )
    if not bundle or bundle.resolve() != CACHE.resolve():
        subprocess.run(
            [*pip, "download", "-q", "--dest", str(CACHE), *source, *locked], env=env, check=True
        )
    subprocess.run(
        [
            *pip,
            "install",
            "-q",
            "--no-warn-script-location",
            "--no-index",
            "--find-links",
            str(CACHE),
            *(["--target", str(target), "--upgrade"] if target else []),
            *locked,
        ],
        env=env,
        check=True,
    )


def main() -> None:
    bundle = Path(sys.argv[1]) if len(sys.argv) == 2 else None
    if bundle and not bundle.is_dir():
        raise SystemExit(f"Offline bundle directory not found: {bundle}")
    CACHE.mkdir(parents=True, exist_ok=True)
    install_wheels(bundle)
    from hcl2.parser import reconstruction_parser

    with tempfile.TemporaryDirectory(dir=TOOLS) as temp:
        compiled = Path(temp) / "hcl2.parser"
        with compiled.open("wb") as file:
            reconstruction_parser().save(file)
        compiled.replace(TOOLS / compiled.name)
    with (ROOT / "tools" / "versions.toml").open("rb") as file:
        pins = tomllib.load(file)
    tf, aws, lint = (pins[k]["version"] for k in ("terraform", "aws", "tflint"))
    releases = "https://releases.hashicorp.com"
    install(
        f"{releases}/terraform/{tf}/terraform_{tf}_windows_amd64.zip",
        pins["terraform"]["sha256"],
        {"terraform.exe": TOOLS / "bin" / "terraform.exe"},
        bundle,
    )
    mirror = TOOLS / "mirror" / "registry.terraform.io/hashicorp/aws" / aws / "windows_amd64"
    binary = f"terraform-provider-aws_v{aws}_x5.exe"
    members = {binary: mirror / binary}
    if aws.startswith("5."):
        members["LICENSE.txt"] = mirror / "LICENSE.txt"
    install(
        f"{releases}/terraform-provider-aws/{aws}/terraform-provider-aws_{aws}_windows_amd64.zip",
        pins["aws"]["sha256"],
        members,
        bundle,
    )
    install(
        f"https://github.com/terraform-linters/tflint/releases/download/v{lint}/tflint_windows_amd64.zip",
        pins["tflint"]["sha256"],
        {"tflint.exe": TOOLS / "bin" / "tflint.exe"},
        bundle,
    )
    print(f"Installed Terraform {tf}, hashicorp/aws {aws} (offline mirror), TFLint {lint}.")


if __name__ == "__main__":
    main()
