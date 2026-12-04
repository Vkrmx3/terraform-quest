"""Online installation only. Play and tests never call this module."""

import hashlib
import os
import platform
import shutil
import tempfile
import tomllib
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"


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


def install(url: str, checksum: str, members: dict[str, Path]) -> None:
    cache = TOOLS / "downloads" / url.rsplit("/", 1)[1]
    cache.parent.mkdir(parents=True, exist_ok=True)
    if not cache.is_file():
        with tempfile.TemporaryDirectory(dir=cache.parent) as tmp:
            download = Path(tmp) / "download"
            fetch(url, download)
            download.replace(cache)
    with cache.open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != checksum:
            raise SystemExit(f"Checksum mismatch: {cache}. Remove this archive and rerun setup.")
    with zipfile.ZipFile(cache) as archive:
        for name, path in members.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as dst:
                pending = Path(dst.name)
                try:
                    with archive.open(name) as src:
                        shutil.copyfileobj(src, dst)
                except BaseException:
                    pending.unlink(missing_ok=True)
                    raise
            pending.chmod(0o644 if name.endswith(".txt") else 0o755)
            pending.replace(path)


def main() -> None:
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise SystemExit("Use x86-64 Linux, or WSL2 with systemd. See README.md.")
    if os.getuid() == 0:
        raise SystemExit("Run setup as the ordinary user who will play, not as root.")
    with (ROOT / "tools" / "versions.toml").open("rb") as file:
        pins = tomllib.load(file)
    tf, aws, lint = (pins[k]["version"] for k in ("terraform", "aws", "tflint"))
    releases = "https://releases.hashicorp.com"
    install(
        f"{releases}/terraform/{tf}/terraform_{tf}_linux_amd64.zip",
        pins["terraform"]["sha256"],
        {"terraform": TOOLS / "bin" / "terraform"},
    )
    mirror = TOOLS / "mirror" / "registry.terraform.io/hashicorp/aws" / aws / "linux_amd64"
    binary = f"terraform-provider-aws_v{aws}_x5"
    install(
        f"{releases}/terraform-provider-aws/{aws}/terraform-provider-aws_{aws}_linux_amd64.zip",
        pins["aws"]["sha256"],
        {name: mirror / name for name in (binary, "LICENSE.txt")},
    )
    install(
        f"https://github.com/terraform-linters/tflint/releases/download/v{lint}/tflint_linux_amd64.zip",
        pins["tflint"]["sha256"],
        {"tflint": TOOLS / "bin" / "tflint"},
    )
    print(f"Installed Terraform {tf}, hashicorp/aws {aws} (offline mirror), TFLint {lint}.")


if __name__ == "__main__":
    main()
