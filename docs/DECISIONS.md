# Decisions

The M0/M1 sections below are historical. **M1b supersedes the Linux runner, the
`just` bootstrap and the proposed LocalStack/full mode.** The current target is native
x64 Windows without elevation.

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

- **M1 AWS provider: 3.76.1.** With 5.80.0, verifying the 621 MiB binary and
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

## M1b: the Windows trust boundary

- There is one plan-only Windows mode. Remove the Linux/WSL implementation instead
  of keeping two untested security contracts; it remains in Git history. Do not
  install a service, modify system settings, or execute `terraform apply`.
- Start a private Job Object with **512,000,000 bytes aggregate committed memory**,
  **eight simultaneous processes**, **kill-on-close**, no breakaway and CPU hard-cap
  control. The cap in hundredths of a percent is `floor(10000 / logical CPU count)`,
  i.e. at most one logical processor's throughput across the job. Windows job memory
  is a commit limit, not a Linux RSS limit. A single **30 s wall deadline** covers
  the entire submission, not each Terraform invocation.
- Set and query limits, create the Python worker **suspended**, assign it to the job,
  check membership, then resume it. The worker checks the effective limits again
  before reading input. Use a completion port for memory/process violations; on a
  limit, timeout, failure or return, terminate the tree, wait for descendants to
  leave the job, then delete the temporary directory. If any required job control
  cannot be applied, there is no unrestricted fallback.
- The worker receives a newly constructed environment. Its user profile, app data,
  temp, CLI config and empty AWS credentials/config files are private to the run.
  Pin the provider, disable checkpoint/metadata/credential and account discovery,
  use only fake keys, loopback endpoints, `-backend=false`, `-lockfile=readonly`
  and `-refresh=false`. Local provider plugin RPC is expected; no AWS, registry
  or internet requests are needed during play.
- **Accepted residual risk:** this is process/resource containment, not a restricted
  token, AppContainer, network namespace or read-only filesystem. The executables run
  with the player's OS identity. A native plugin or parsing flaw could access files
  or the network with that identity. Mitigate with verified binaries, a strict HCL
  allowlist, private paths and no `apply`; do not advertise protection equivalent
  to the former Linux jail. This is for a player's own PC, not multi-tenant use.
- Limit real submitted UTF-8 bytes (including filenames) to 100,000 before
  normalizing CRLF in `.tf` files. Scan and execute identical normalized HCL; leave
  auxiliary contents unchanged. Reject device names, streams, hard links and
  reparse points; hold checked directory components open during CLI ingestion.
- Setup compiles the **unchanged pinned python-hcl2 grammar** once rather than
  recompiling it during every 30 s submission. Use a fresh `TF_DATA_DIR` per run;
  its installed Windows provider directory is a no-admin NTFS junction to the
  verified mirror, not a repeated copy of a large executable into every workspace.
  `terraform init` and the read-only package lock are still checked on every run.
- Portable CPython **3.12.12** (python-build-standalone build **20251120**),
  Terraform **1.9.8**, TFLint **0.59.1**; Godot **4.4.1-stable** is reserved for
  the later client. The `.cmd` bootstrap verifies Python before extraction; setup
  verifies Windows archives and uses only binary wheels with hashes from `uv.lock`.
  No `uv` executable or system installation is needed.
- Download probes on this machine: `releases.hashicorp.com` served the verified
  Windows artifacts. GitHub's API and release redirect worked, but its release-asset
  CDN connection timed out. Online setup can use the same signed upstream asset's
  Azure origin; offline setup instead uses a copied downloads folder, including
  the Python runtime and wheels, without a network fallback.

### Provider decision and Windows measurements (2026-12-04)

**Keep `hashicorp/aws` 3.76.1.** The registry's latest stable 5.x was **5.100.0**.
Both full 5.100.0 grade attempts were terminated during `plan` at the single 30 s
deadline (30.03 s observed including termination). The hard limit was not raised.

| 5.100.0 reference-stage diagnostic, seconds | init | validate | plan | show |
| --- | ---: | ---: | ---: | ---: |
| First use after a new local install | 2.96 | 19.51 | 30 s job timeout | Not reached: no plan file |
| Immediate repeat, fresh workspace | 2.08 | 14.49 | 23.87 | 6.10 |

These are elapsed Terraform command times on this machine, not promises for other
hardware. `tools.measure --stages` uses only the checked-in L01 reference and
separately bounded jobs to observe later stages that a normal grade cannot reach.
The four warm commands alone took **46.54 s**, before Python, `fmt` or cleanup.
Cold means first use of newly installed executable paths, not a reboot or a
machine-wide cache flush; antivirus settings were not changed. The normal grader
never continues after failure and never uses per-stage time budgets.

3.76.1 still teaches the real provider/resource relationship, bucket name, and plan
actions. It does **not** make old in-line S3 settings a recommendation for current
AWS deployments: newer provider versions separate concerns such as versioning,
encryption and ACLs into dedicated resources. Keep exercises within the pinned
schema and re-benchmark before teaching version-specific features.

### Acceptance on the target machine

The local account was not elevated. Online and copied-folder offline setup worked,
and `tools\tasks.cmd lint` passed. A focused Windows run reported **37 passed** for
the safety rules, job controls, workspace handling and offline installation. With
3.76.1, two earlier real reference submissions passed in **21.84 s** and **14.91 s**.

**M1b acceptance remains open.** The final `tools\tasks.cmd test` reported
**7 failed, 41 passed in 324.21 s**. Only 440 MiB of physical memory was available
at the start. The reference, four bad cases, the alternative CLI solution and a
fresh provider init hit deadlines rather than returning their expected results.
No timeout counts as a correct rejection. Retry the full suite with spare machine
capacity; do not extend the budget, skip cases or start M2 on this evidence.
