# Decisions

## M0: the reproducible lite toolchain

- Python **3.12.12** and `uv.lock` pin the interpreter and Python dependencies.
  Bootstrap tools: uv **0.9.13**, just **1.43.1**.
- Terraform **1.9.8**, `hashicorp/aws` **5.80.0**, TFLint **0.59.1**.
  Setup verifies release-archive SHA-256 digests before extracting named files.
  Terraform uses an unpacked, symlinkable local mirror and a committed provider lock
  with both the distribution (`zh`) and unpacked (`h1`) hashes. No registry fallback.
- Reserve Godot **4.4.1-stable** and `localstack/localstack:4.3.0` for later milestones;
  neither is needed or installed now. No `docker-compose.yml` until full mode.
- First runner target: unprivileged x86-64 Linux, including WSL2 with systemd.
  This gives CI and local submissions the same kernel-enforced isolation without
  Docker or machine-wide firewall changes. Other native backends are not presumed safe.
