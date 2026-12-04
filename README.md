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

The original [architecture plan](docs/terraform-quest-plan.md) defines later milestones.
See [decisions and pins](docs/DECISIONS.md) before changing tooling or level contracts.
