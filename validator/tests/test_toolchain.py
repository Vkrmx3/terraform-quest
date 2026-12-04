import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_installed_mirror_initializes_a_fresh_locked_workspace(tmp_path):
    policy = ROOT / "tools" / "policy"
    for name in ("runtime.tf", ".terraform.lock.hcl"):
        shutil.copyfile(policy / name, tmp_path / name)
    mirror = ROOT / ".tools" / "mirror"
    rc = tmp_path / "terraform.rc"
    rc.write_text((policy / "terraform.rc").read_text().replace('"/mirror"', f'"{mirror}"'))
    run = subprocess.run(
        [
            ROOT / ".tools/bin/terraform",
            "init",
            "-backend=false",
            "-input=false",
            "-lockfile=readonly",
            "-no-color",
        ],
        cwd=tmp_path,
        env={
            "HOME": str(tmp_path),
            "PATH": os.defpath,
            "CHECKPOINT_DISABLE": "1",
            "TF_CLI_CONFIG_FILE": str(rc),
        },
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert run.returncode == 0, run.stderr
    assert (tmp_path / ".terraform.lock.hcl").read_bytes() == (
        policy / ".terraform.lock.hcl"
    ).read_bytes()
    assert any((tmp_path / ".terraform/providers").rglob("linux_amd64"))
