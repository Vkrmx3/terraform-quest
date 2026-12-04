# Terraform Quest

Learn Terraform by rebuilding a village with real AWS resource types and no AWS account.
This repository starts with the **lite, plan-only validator**. There is no game client,
HTTP server, cloud deployment, Docker container or LocalStack process in these milestones.

## Developer setup

Use an x86-64 Linux machine with systemd and cgroup v2 (Debian 12+ or Ubuntu 24.04),
or a systemd-enabled Linux distribution in WSL2 on Windows. Use a normal login, **not root**.
Install `bubblewrap` (0.8+), `dbus-user-session`, `uv` (0.9.13) and `just` (1.43.1).
If `just` isn't packaged by your distribution: `uv tool install rust-just==1.43.1`.
Keep the checkout on the Linux filesystem for best provider-mirror performance.

```sh
just setup    # online installation of pinned Python, packages, Terraform, AWS mirror and TFLint
just test     # offline pytest, including real Terraform
just lint     # offline Ruff, Terraform formatting, and TFLint
```

In PowerShell the same recipes forward to `just` in the default WSL2 distribution.
Setup does not enable Windows features, install a system service, read AWS settings or
modify a user's Terraform configuration. If required isolation is unavailable, the
validator must fail closed; there is no native unsandboxed fallback.

## Try the Storehouse

From the repository root in Linux, copy the starter to your own directory, edit `main.tf`,
and check it. Nothing is applied, and no completion or save data is written.

```sh
cp -r levels/ch1/storehouse/starter ~/my-storehouse
uv run --offline --no-sync python -m validator L01 ~/my-storehouse
```

The JSON response lists the stages reached, feedback, and bounded Terraform output. A format
warning does not fail a valid plan. Exit codes: `0` pass, `1` rejected/incorrect submission,
`2` unavailable sandbox or invalid invocation.

## Sandbox prerequisites

On Debian/Ubuntu the OS packages are `bubblewrap` and `dbus-user-session`. The current
user must have a working `systemctl --user` session and delegated cgroup v2 `cpu` and
`memory` controllers. `just setup` starts a disposable probe and refuses to proceed
without enforced limits. If the user bus was installed during an existing login,
log out and back in, or run `systemctl --user daemon-reload && systemctl --user start dbus.socket`.

If a host does not delegate the controllers, its administrator can set the following
drop-in for `user@.service`, reload systemd, and start a fresh login:

```ini
[Service]
Delegate=cpu memory pids
```

On Windows, install a systemd-enabled x86-64 WSL2 distribution before using the recipes.
From its shell, this checkout is at `/mnt/d/IP/Proof of Concepts/Terraform-Quest` under
the default drive mapping. Native Windows and macOS do not execute player code directly.
Do not run the validator as root, disable the firewall, or turn off isolation to fix setup.

The original [architecture plan](docs/terraform-quest-plan.md) defines later milestones.
See the [decisions and pins](docs/DECISIONS.md) and [level authoring guide](docs/level-authoring.md).
