"""Install the locked Linux user-space tools; never invoked by a grade."""

import hashlib
import os
import stat
import tarfile
import tempfile
import tomllib
from pathlib import Path

from tools import setup, web_tooling


def install_node(version, checksum):
    dist = f"node-v{version}-linux-x64"
    archive = setup.verified_download(
        f"https://nodejs.org/dist/v{version}/{dist}.tar.xz", checksum, None
    )
    home = web_tooling.NODE
    with tarfile.open(archive, "r:xz") as release:
        if not os.path.lexists(home):
            with tempfile.TemporaryDirectory(dir=home.parent) as tmp:
                release.extractall(tmp, filter="data")
                (Path(tmp) / dist).rename(home)
            return
        expected = set()
        for entry in release:
            relative = Path(entry.name).relative_to(dist)
            expected.add(relative)
            path = home / relative
            info = path.lstat()
            if entry.isdir() and stat.S_ISDIR(info.st_mode):
                continue
            if entry.issym() and path.is_symlink() and os.readlink(path) == entry.linkname:
                continue
            if entry.isfile() and stat.S_ISREG(info.st_mode) and info.st_size == entry.size:
                with release.extractfile(entry) as src, path.open("rb") as installed:
                    if (
                        hashlib.file_digest(src, "sha256").digest()
                        == hashlib.file_digest(installed, "sha256").digest()
                    ):
                        continue
            raise SystemExit(f"Installed Linux Node differs from its verified archive: {relative}")
        if expected != {Path(), *(p.relative_to(home) for p in home.rglob("*"))}:
            raise SystemExit("Unexpected files in the installed Linux Node tree.")


def main():
    setup.CACHE.mkdir(parents=True, exist_ok=True)
    setup.install_wheels(None)
    from hcl2.parser import reconstruction_parser

    with tempfile.TemporaryDirectory(dir=setup.TOOLS) as tmp:
        parser = Path(tmp) / "hcl2.parser"
        with parser.open("wb") as file:
            reconstruction_parser().save(file)
        parser.replace(setup.TOOLS / parser.name)
    with (setup.ROOT / "tools" / "versions.toml").open("rb") as file:
        pins = tomllib.load(file)
    sha = pins["linux_amd64"]
    tf, aws, lint, node = (pins[k]["version"] for k in ("terraform", "aws", "tflint", "node"))
    mirror = setup.TOOLS / "mirror/registry.terraform.io/hashicorp/aws" / aws / "linux_amd64"
    provider = f"terraform-provider-aws_v{aws}_x5"
    hc = "https://releases.hashicorp.com"
    for package, url, member, destination in (
        (
            "terraform",
            f"{hc}/terraform/{tf}/terraform_{tf}_linux_amd64.zip",
            "terraform",
            setup.TOOLS / "bin/terraform",
        ),
        (
            "aws",
            f"{hc}/terraform-provider-aws/{aws}/terraform-provider-aws_{aws}_linux_amd64.zip",
            provider,
            mirror / provider,
        ),
        (
            "tflint",
            f"https://github.com/terraform-linters/tflint/releases/download/v{lint}/tflint_linux_amd64.zip",
            "tflint",
            setup.TOOLS / "bin/tflint",
        ),
    ):
        setup.install(url, sha[package], {member: destination}, None)
        destination.chmod(0o755)
    install_node(node, sha["node"])
    web_tooling.install_packages(None)


if __name__ == "__main__":
    main()
