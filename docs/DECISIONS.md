# Decisions

## M0: the reproducible lite toolchain

- Python **3.12.12** and `uv.lock` pin the interpreter and Python dependencies.
  Bootstrap tools: uv **0.9.13**, just **1.43.1**.
- Terraform **1.9.8**, initially `hashicorp/aws` **5.80.0** (replaced in M1 below), TFLint **0.59.1**.
  Setup verifies release-archive SHA-256 digests before extracting named files.
  Terraform uses an unpacked, symlinkable local mirror and a committed provider lock
  with both the distribution (`zh`) and unpacked (`h1`) hashes. No registry fallback.
- Reserve Godot **4.4.1-stable** and `localstack/localstack:4.3.0` for later milestones;
  neither is needed or installed now. No `docker-compose.yml` until full mode.
- First runner target: unprivileged x86-64 Linux, including WSL2 with systemd.
  This gives CI and local submissions the same kernel-enforced isolation without
  Docker or machine-wide firewall changes. Other native backends are not presumed safe.

## M1: real plans with hard boundaries

- **Current AWS provider: 3.76.1.** With 5.80.0, verifying the 621 MiB binary and
  loading its schema repeatedly used the 30-second budget before `show`. The 245 MiB
  3.76.1 release supports the same real S3 plan while retaining upstream archive and
  directory hashes, read-only locks, and every sandbox limit. Re-evaluate the pin
  against the regression suite before using newer provider features.
- Run the HCL parser, Terraform and all plugin descendants inside one transient user service:
  **30 s total**, **512,000,000 bytes** aggregate memory, zero swap, one CPU quota and
  affinity to one CPU. Check the actual cgroup settings before starting. The outer
  timeout and systemd both terminate the group. The submission budget is **100,000
  UTF-8 bytes**, including filenames and all auxiliary text files.
- Bubblewrap supplies private user/PID/network namespaces (only private loopback), no
  capabilities, a read-only root and toolchain, and disposable tmpfs work and temp
  directories. There is no host home, cloud config, state, registry fallback, or
  internet egress. Only the AWS provider lock and configuration are mounted into the
  workspace. Set fake keys, skip discovery, and point S3, STS, IAM and EC2 at
  `127.0.0.1:4566` **inside** that private namespace. Lite never needs a listener.
- `fmt -check` warns; `init -backend=false -lockfile=readonly` precedes `validate`
  because validation requires the provider schema. `plan -refresh=false` writes a
  binary plan in tmpfs; `show -json` provides the only evidence for grading. Never apply.
- Versioned YAML is validated against a local JSON Schema. The L01 HCL policy is
  deliberately narrower than general Terraform: resource blocks only, no user
  providers/backends, no module sources, and no opaque or dynamically sourced templates.
  Add constructs for later levels deliberately, not as a workaround for a failing case.
- Reference solutions are regression fixtures, not a record of the player's progress.
  No API, save file or unlock transition exists in M0/M1.
