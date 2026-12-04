import hashlib
import zipfile

import pytest

from tools import setup


def test_offline_artifacts_are_required_and_checked_before_extraction(tmp_path, monkeypatch):
    bundle = tmp_path / "offline bundle"
    bundle.mkdir()
    monkeypatch.setattr(setup, "CACHE", tmp_path / "download cache")
    monkeypatch.setattr(
        setup, "fetch", lambda *_: pytest.fail("offline setup attempted a download")
    )
    dest = tmp_path / "installed" / "tool.exe"
    url = "https://example.invalid/tool.zip"
    with pytest.raises(SystemExit, match="missing tool.zip"):
        setup.install(url, "0" * 64, {"tool.exe": dest}, bundle)
    archive = bundle / "tool.zip"
    with zipfile.ZipFile(archive, "w") as out:
        out.writestr("tool.exe", b"fixture")
    with pytest.raises(SystemExit, match="Checksum mismatch"):
        setup.install(url, "0" * 64, {"tool.exe": dest}, bundle)
    assert not dest.exists()
    setup.install(url, hashlib.sha256(archive.read_bytes()).hexdigest(), {"tool.exe": dest}, bundle)
    assert dest.read_bytes() == b"fixture"
    dest.write_bytes(b"changed")
    setup.install(url, hashlib.sha256(archive.read_bytes()).hexdigest(), {"tool.exe": dest}, bundle)
    assert dest.read_bytes() == b"fixture"
