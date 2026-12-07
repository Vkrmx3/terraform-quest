import hashlib
import shutil
import subprocess
import zipfile

import pytest

from tools import setup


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
