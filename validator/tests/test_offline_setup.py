import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import zipfile

import pytest

from tools import setup, web_tooling


def test_plain_setup_with_complete_wheel_cache_never_contacts_an_index(tmp_path, monkeypatch):
    wheel = next(setup.CACHE.glob("colorama-0.4.6-*.whl"))
    cache = tmp_path / "cache"
    cache.mkdir()
    shutil.copyfile(wheel, cache / wheel.name)
    monkeypatch.setattr(setup, "CACHE", cache)
    lock = tmp_path / "requirements.txt"
    lock.write_text(
        f"colorama==0.4.6 --hash=sha256:{hashlib.sha256(wheel.read_bytes()).hexdigest()}\n"
    )
    installed = tmp_path / "isolated"
    run = subprocess.run

    def offline_command(args, **kwargs):
        assert "--no-index" in args, "plain setup tried to use the network despite a complete cache"
        return run(args, **kwargs)

    monkeypatch.setattr(setup.subprocess, "run", offline_command)
    setup.install_locked(lock, None, installed)
    assert (installed / "colorama/__init__.py").is_file()


@pytest.mark.parametrize("algorithm", ["sha256", "sha512"])
def test_offline_artifacts_are_required_and_checked_before_extraction(
    tmp_path, monkeypatch, algorithm
):
    bundle = tmp_path / "offline bundle"
    bundle.mkdir()
    monkeypatch.setattr(setup, "CACHE", tmp_path / "download cache")
    monkeypatch.setattr(
        setup, "fetch", lambda *_: pytest.fail("offline setup attempted a download")
    )
    dest = tmp_path / "installed" / "tool.exe"
    url = "https://example.invalid/tool.zip"
    invalid = "0" * (2 * hashlib.new(algorithm).digest_size)
    with pytest.raises(SystemExit, match="missing tool.zip"):
        setup.install(url, invalid, {"tool.exe": dest}, bundle, algorithm=algorithm)
    archive = bundle / "tool.zip"
    with zipfile.ZipFile(archive, "w") as out:
        out.writestr("tool.exe", b"fixture")
    with pytest.raises(SystemExit, match="Checksum mismatch"):
        setup.install(url, invalid, {"tool.exe": dest}, bundle, algorithm=algorithm)
    assert not dest.exists()
    digest = hashlib.new(algorithm, archive.read_bytes()).hexdigest()
    setup.install(url, digest, {"tool.exe": dest}, bundle, algorithm=algorithm)
    assert dest.read_bytes() == b"fixture"
    dest.write_bytes(b"changed")
    setup.install(url, digest, {"tool.exe": dest}, bundle, algorithm=algorithm)
    assert dest.read_bytes() == b"fixture"


def test_repeated_node_setup_verifies_the_full_tree_without_rotating_a_held_binary(
    tmp_path, monkeypatch
):
    bundle = tmp_path / "offline bundle"
    bundle.mkdir()
    dist = "node-v24.0.0-win-x64"
    archive = bundle / f"{dist}.zip"
    cli = "node_modules/npm/bin/npm-cli.js"
    with zipfile.ZipFile(archive, "w") as out:
        out.writestr(f"{dist}/node.exe", b"fixture executable")
        out.writestr(f"{dist}/{cli}", b"original")
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "versions.toml").write_text(
        f'[node]\nversion = "24.0.0"\nsha256 = "{hashlib.sha256(archive.read_bytes()).hexdigest()}"'
    )
    home = tmp_path / ".tools" / "node"
    monkeypatch.setattr(web_tooling, "NODE", home)
    monkeypatch.setattr(setup, "ROOT", tmp_path)
    monkeypatch.setattr(setup, "CACHE", home.parent / "downloads")
    web_tooling.install_node(bundle)
    exe = home / "node.exe"
    with exe.open("rb") as held:
        identity = os.fstat(held.fileno())
        web_tooling.install_node(bundle)
        assert os.path.samestat(identity, exe.stat())
        (home / cli).write_bytes(b"modified")  # Same length; the executable still matches.
        with pytest.raises(SystemExit, match=r"differs.*npm-cli\.js"):
            web_tooling.install_node(bundle)
        assert (home / cli).read_bytes() == b"modified" and os.path.samestat(identity, exe.stat())
        (home / cli).write_bytes(b"original")
        archive.write_bytes(b"unverified distribution")
        with pytest.raises(SystemExit, match="Checksum mismatch"):
            web_tooling.install_node(bundle)


def test_clean_web_install_uses_only_bundle_and_skips_lifecycle_scripts(tmp_path, monkeypatch):
    web = tmp_path / "web project"
    web.mkdir()
    package = {"name": "offline-fixture", "version": "1.0.0"}
    tarfile_bytes = io.BytesIO()
    with tarfile.open(fileobj=tarfile_bytes, mode="w:gz") as archive:
        manifest = json.dumps(package | {"scripts": {"install": 'node -e "process.exit(1)"'}})
        entry = tarfile.TarInfo("package/package.json")
        entry.size = len(manifest)
        archive.addfile(entry, io.BytesIO(manifest.encode("ascii")))
    content = tarfile_bytes.getvalue()
    digest = hashlib.sha512(content)
    root = {"name": "consumer", "version": "1.0.0", "devDependencies": {"offline-fixture": "1.0.0"}}
    lock = {
        "name": root["name"],
        "version": root["version"],
        "lockfileVersion": 3,
        "packages": {
            "": root,
            "node_modules/offline-fixture": package
            | {
                "dev": True,
                "hasInstallScript": True,
                "resolved": "https://registry.npmjs.org/offline-fixture/-/offline-fixture-1.0.0.tgz",
                "integrity": "sha512-" + base64.b64encode(digest.digest()).decode("ascii"),
            },
        },
    }
    (web / "package.json").write_text(json.dumps(root))
    lockfile = web / "package-lock.json"
    lockfile.write_text(json.dumps(lock))
    original = lockfile.read_bytes()
    bundle = tmp_path / "copied offline bundle"
    (bundle / "npm").mkdir(parents=True)
    tarball = bundle / "npm" / f"{digest.hexdigest()[:64]}.tgz"
    tarball.write_bytes(content)
    monkeypatch.setattr(setup, "CACHE", tmp_path / "fresh downloads")
    monkeypatch.setattr(setup, "fetch", lambda *_: pytest.fail("tried to fetch an offline tarball"))
    monkeypatch.setattr(web_tooling, "WEB", web)
    monkeypatch.setattr(web_tooling, "NPM_STATE", tmp_path / "isolated npm")
    monkeypatch.setenv("NODE_ENV", "production")
    monkeypatch.setenv("NODE_OPTIONS", "--not-an-option")
    ambient_cache = tmp_path / "ambient npm cache"
    monkeypatch.setenv("NPM_CONFIG_CACHE", str(ambient_cache))
    web_tooling.install_packages(bundle)
    assert lockfile.read_bytes() == original
    assert not ambient_cache.exists()
    installed = web / "node_modules" / "offline-fixture" / "package.json"
    assert json.loads(installed.read_bytes())["version"] == "1.0.0"
    # Even a warm local cache cannot mask a corrupt or incomplete explicit bundle.
    tarball.write_bytes(b"corrupt")
    with pytest.raises(SystemExit, match="Checksum mismatch"):
        web_tooling.install_packages(bundle)
    tarball.unlink()
    with pytest.raises(SystemExit, match="Offline bundle is missing"):
        web_tooling.install_packages(bundle)
