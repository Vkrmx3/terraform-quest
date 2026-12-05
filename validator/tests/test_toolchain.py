import os
from pathlib import Path

import pytest

from validator.sandbox import POLICY, TERRAFORM, prepare
from validator.winjob import run_limited


@pytest.mark.slow
def test_installed_mirror_initializes_a_fresh_locked_workspace(tmp_path):
    work, env = prepare(tmp_path)
    providers = Path(env["TF_DATA_DIR"]) / "providers"
    # Remove just the junction to also prove init can install from the explicit mirror.
    (junction,) = providers.glob("registry.terraform.io/hashicorp/aws/*/windows_amd64")
    assert junction.is_junction()
    os.rmdir(junction)
    code = run_limited(
        [
            TERRAFORM,
            "init",
            "-backend=false",
            "-input=false",
            "-lockfile=readonly",
            "-no-color",
        ],
        work,
        env,
    )
    assert code == 0
    assert (work / ".terraform.lock.hcl").read_bytes() == (
        POLICY / ".terraform.lock.hcl"
    ).read_bytes()
    assert any(providers.rglob("windows_amd64/terraform-provider-aws*.exe"))
