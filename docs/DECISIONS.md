# Decisions

The M0/M1 sections below are historical. **M1b supersedes the Linux runner, the
`just` bootstrap and the proposed LocalStack/full mode.** The current target is native
x64 Windows without elevation. M7b-r1 supersedes the historical 30-second
wall-clock limit below; other Windows limits are unchanged.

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

### Acceptance on the target machine (2026-12-04)

The local account was not elevated. Online and copied-folder offline setup worked,
and `tools\tasks.cmd lint` passed. A focused Windows run reported **37 passed** for
the safety rules, job controls, workspace handling and offline installation. With
3.76.1, two earlier real reference submissions passed in **21.84 s** and **14.91 s**.

**M1b was not accepted on this run.** The final `tools\tasks.cmd test` reported
**7 failed, 41 passed in 324.21 s**. Only 440 MiB of physical memory was available
at the start. The reference, four bad cases, the alternative CLI solution and a
fresh provider init hit deadlines rather than returning their expected results.
No timeout counts as a correct rejection. Retry the full suite with spare machine
capacity; do not extend the budget, skip cases or start M2 on this evidence.

## M1b closure: accepted on unelevated Windows (2026-12-05)

**Keep AWS 3.76.1 and the CPU hard cap. Remove the separate `terraform validate`
invocation.** The full regression suite passed with the original 30 s, 512,000,000
byte, eight-process and 100,000-byte submission limits. This accepts the runner
on this machine, not a guarantee under the previous day's memory pressure.

### Measuring the L01 reference

From the repository root, run `.\.tools\python\python.exe -m tools.measure` for a
first/repeat pair in fresh workspaces. This is the real grading path: one shared
deadline and one job. Each command reports seconds and the job's cumulative peak
**committed bytes**, not working set or a counter that resets between commands.
The worker records a start before launching Terraform. If it is killed, the parent
uses the recorded start and the still-open job to report the interrupted command's
elapsed time and peak. A command that never started has no measurement.

| AWS | Separate validate | Run | fmt s | init s | validate s | plan s | show s | Wall s | Peak job bytes |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.76.1 | Yes | First | 0.671 | 0.750 | 1.969 | 2.485 | 1.109 | 8.391 | 202,399,744 |
| 3.76.1 | Yes | Repeat | 0.531 | 0.671 | 1.766 | 2.515 | 1.156 | 8.640 | 197,656,576 |
| 3.76.1 | No | First | 0.329 | 0.672 | - | 2.562 | 1.141 | 5.812 | 190,136,320 |
| 3.76.1 | No | Repeat | 0.343 | 0.672 | - | 2.453 | 1.015 | 5.625 | 195,731,456 |
| 4.67.0 | Yes | First | 0.328 | 0.703 | 14.234 | 13.781 (killed) | Not reached | 30.000 | 486,019,072 |
| 4.67.0 | Yes | Repeat | 0.391 | 0.718 | 7.672 | 15.281 | 1.657 | 26.890 | 496,734,208 |
| 4.67.0 | No | First | 0.344 | 0.922 | - | 16.015 | 1.735 | 20.125 | 511,160,320 |
| 4.67.0 | No | Repeat | 0.328 | 0.828 | - | 15.656 | 1.719 | 19.703 | 483,885,056 |

The 3.76.1 installation was already in use; the first 4.67.0 row was its first
reference grade after installation. The later no-validate comparisons used those
same binaries. No caches were flushed or antivirus settings changed. Available
physical memory was 3,279 MiB at the 3.x baseline and 3,181 MiB at the 4.x baseline.
Wall time also includes workspace and worker overhead; it is not the sum of the
Terraform command times.

For **independent per-stage peaks**, add `--stages --once`. Each command for the
fixed reference gets a fresh capped job; its peak includes that job's Python
worker. These jobs are diagnostic only and their budgets are never used for
grading. Cells are **command seconds / peak decimal MB** (1 MB = 1,000,000 bytes).

| AWS | Separate validate | fmt | init | validate | plan | show |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 3.76.1 | Yes | 0.375 / 62.8 | 0.656 / 55.1 | 1.766 / 186.6 | 2.391 / 199.1 | 1.047 / 155.0 |
| 3.76.1 | No | 0.375 / 63.2 | 0.656 / 55.5 | - | 2.391 / 205.9 | 1.063 / 152.0 |
| 4.67.0 | Yes | 0.344 / 62.6 | 0.719 / 54.8 | 8.172 / 461.1 | 16.234 / 458.5 | 1.735 / 305.7 |
| 4.67.0 | No | 0.375 / 62.2 | 0.765 / 55.3 | - | 15.438 / 484.3 | 1.703 / 295.8 |

**Validation decision.** Removing the redundant command saved 2.579 s on the
first 3.76.1 comparison and 3.015 s on the repeat (35% of the repeat wall time).
The successful logical `validate` step now credits `plan` explicitly. All six
fixtures kept the same failing stage, status and diagnostic text, apart from the
command prefix truthfully changing to `terraform plan` for `misspelled-argument`.
It still reports `validate`, `Unsupported argument`, the source line and the
`bucket` spelling suggestion. The three safety rejections still run no Terraform;
`two-buckets` and `wrong-name` still fail the plan checks. Only unambiguous schema
error headings are classified as validation failures; mixed or other plan errors
stay plan errors. A timeout is always a runner error. No fixture expectations changed.

**CPU diagnostic.** On 12 logical processors the product's job rate was 833/10,000.
A disposable copy accepted only the fixed L01 request (checked by digest). After
warming it up, the capped control was **5.719 s / 196,644,864 bytes**; the single
CPU-uncapped run was **5.859 s / 200,294,400 bytes**; restoring the cap gave
**7.359 s / 192,512,000 bytes**. `plan` alone took 2.515, 2.235 and 3.203 s
respectively. Removing the cap was 0.140 s *slower* than the preceding control;
the control variation was larger than that difference. This pair does not establish
a repeatable wall-time saving. All other job limits and `GOMAXPROCS=1` stayed in
force. The disposable copy was removed; there is no product switch to bypass the cap.

### Provider and curriculum decision

The [HashiCorp registry version list](https://registry.terraform.io/v1/providers/hashicorp/aws/versions)
identified **4.67.0** as the last stable 4.x. The Windows amd64 archive matched
the [release SHA-256](https://releases.hashicorp.com/terraform-provider-aws/4.67.0/terraform-provider-aws_4.67.0_SHA256SUMS)
`0843017ecc24385f2b45f2c5fce79dc25b258e50d516877b3affee3bef34f060`.
`terraform providers lock` against the verified scratch mirror yielded
`h1:LfOuBkdYCzQhtiRvVIxdP/KGJODa3cRsKjn8xKCTbVY=`. Both hashes were in the
candidate's read-only lock. Only the scratch provider pin, lock and mirror differed
from the corresponding 3.x harness. The optimized candidate passed both grades,
but one used **511,160,320 of 512,000,000 bytes**: only **839,680 bytes** to spare.
The slower optimized 3.x grade still had over 24 s left; both had over 316 MB of
commit headroom. There is no reason to switch the product pin.

**0 of the 10 planned levels require a newer AWS provider.** This is about what can
be taught, not permission to widen today's L01 allowlist:

| Levels | Why 3.76.1 is sufficient |
| --- | --- |
| 1-2: Storehouse, Signpost Square | The S3 bucket has `bucket` and `tags`; variables, outputs and locals are Terraform language features. |
| 3-4: Road Network, Gatehouse | VPC, subnet, route table, security group/rules and IAM role/policy attachment are registered resource types. |
| 5-6: Barracks, Workshop | `count`, `for_each` and modules are core features. Buckets and the locally computing `aws_iam_policy_document` data source exist. |
| 7-8: Archives, Vault | S3 bucket import is supported, but a live remote import/read cannot be promised offline. Teach the state transition with seeded state or a question. The S3 backend belongs to Terraform **1.9.8**, not the AWS provider; grade its DynamoDB locking configuration structurally, without contacting AWS. Native S3 `use_lockfile` is not in this CLI. |
| 9-10: Broken Bridge, Guild Hall | `lifecycle`, `depends_on`, modules and `moved` blocks are core language/state features; no newer AWS resource is specified. |

The [3.76.1 provider registrations](https://github.com/hashicorp/terraform-provider-aws/blob/v3.76.1/internal/provider/provider.go)
also include `aws_s3_bucket_versioning` and `aws_s3_bucket_server_side_encryption_configuration`.
The [pinned S3 bucket docs](https://github.com/hashicorp/terraform-provider-aws/blob/v3.76.1/website/docs/r/s3_bucket.html.markdown)
already deprecate the inline settings. Dedicated resources are not 4.x-only, and
neither setting is a requirement of these ten levels. For the backend distinction,
see the [pinned CLI's S3 backend](https://github.com/hashicorp/terraform/blob/v1.9.8/internal/backend/remote-state/s3/backend.go).

### Acceptance output

The production checkout ran as a non-administrator, with **3,343 MiB** of physical
memory available at full-suite start:

| Command | Result |
| --- | --- |
| `tools\tasks.cmd setup` | Installed Terraform 1.9.8, AWS 3.76.1 and TFLint 0.59.1; `Windows job limits verified.` |
| `tools\tasks.cmd test` | `43 passed, 6 deselected in 14.98s` |
| `tools\tasks.cmd test --all` | `49 passed in 51.50s` |
| `tools\tasks.cmd lint` | `All checks passed!`, `19 files already formatted`; Terraform fmt and TFLint exited 0. |

Only tests executing real Terraform are marked `slow`; the three static rejection
cases and job-enforcement tests stay in the default fast set. CI and acceptance
use `--all`. M2 has not started, and no player progress was written.

## M2: loopback API accepted on unelevated Windows (2026-12-07)

`tools\tasks.cmd serve` (or the portable `python -m validator` with no arguments)
starts one Uvicorn worker on **127.0.0.1:8765**, with proxy headers, public API
docs and external documentation assets disabled. The directory-submission CLI
is unchanged. The service probes an actual limited worker at startup: `/health`
reports the pinned tool versions and probe status, and a failed probe prevents
grading. Each submission still goes through `sandbox.submit` and verifies its
own Job Object. No service is installed and there is no fallback runner.

- FastAPI **0.165.2** and Uvicorn **0.55.0** were not in the M1b lock; the
  additions were announced before installation. Use **httpx2 2.18.0** for
  FastAPI's in-process test client, not for outbound requests during play.
  The lock targets the supported Windows AMD64 environment. All 18 original
  version entries are unchanged; 16 entries were added including transitive
  dependencies. The hash-locked wheels installed from `.tools\downloads` into
  an empty target with no index. The portable toolchain and Godot pin are unchanged.
- Bound both declared and streamed JSON before decoding (601,024 wire bytes for
  submissions, 1,024 for hints). The larger envelope accommodates JSON escaping;
  it does not change the **100,000-byte** decoded file/name budget. Reject invalid
  media types, duplicate JSON keys, malformed fields, filenames and text before
  invoking the runner. A nonblocking lock is held by the thread doing the grade,
  through return or failure. Other submissions get `409 busy`, not another job
  or a queued grade. Return the runner's complete result unchanged; only HTTP
  errors have the separate `{code, message}` shape.
- Serve an explicit projection of a trusted level, not its spec or filesystem
  paths. Optional `goal` and `concept_card` fields extend schema v1 without
  breaking existing specs. Guided gets story, commented starter, card and the
  first hint. Standard gets the starter without the leading teaching comments;
  Expert gets the goal and empty starter, and cannot request hints.
- A hint response supplies a receipt bound to its level, tier and layer, signed
  with a per-launch random key. The next layer requires that receipt. Replaying a
  receipt repeats the same layer; starting without one returns the first. No
  player session, XP ledger or save file is needed. The provisional **1 XP** cost
  is display metadata only.

The Windows `curl.exe` acceptance fetched L01 and checked the reference plus all
six negative fixtures against their existing stage and diagnostic expectations.
The reference passed in **6.672 s / 203,472,896 peak job bytes**. The slowest of
the seven was `wrong-name` at **7.328 s**; the highest peak was `two-buckets` at
**203,497,472 bytes**. The full suite started with **709 MiB** of physical memory
available: **75 passed in 116.55 s**, and lint passed. The seven API grades are
marked `slow` together, including the three real worker submissions that stop at
the safety scan. The default set reported **62 passed, 13 deselected**. See the
[M2 hand-off report](../Claude%20outputs/report-M2.md) for reproduction and output.

## M3: built and headless-tested, awaiting human playthrough (2026-12-07)

The GDScript project lives in `game\`; the old `client\` skeleton was removed.
The village and its ruined/rebuilt storehouse are drawn with Godot primitives.
Both Scroll buttons call the existing **`POST /v1/submissions`**. Plan shows
the stages through `plan`, with resource lines and the change summary from
Terraform's output. Apply shows the exact failing stage and raw diagnostic, or
rebuilds the village only for a passing grade ending in successful checks.
There is no `/submit` alias, new API field, `terraform apply`, or limit change.

- Portable Windows x64, non-.NET Godot **4.4.1-stable**, executable version
  `4.4.1.stable.official.49a5bc7b6`. The 69,065,928-byte release zip's SHA-512 is
  `266978b803f7532edc69bdd5d8c4fdced0ea97aef1224a8879616398a2559e135520e186add06b532aa92bdfeecf6ac024634024de4b3abd69f6c34e6d6d0563`,
  from Godot's [official SHA512-SUMS.txt](https://github.com/godotengine/godot-builds/releases/download/4.4.1-stable/SHA512-SUMS.txt).
  Setup verifies it before extraction online or offline. `gdtoolkit` **4.5.0**
  runs from a separate hash-locked package directory: its Lark 1.2.2 must not
  replace the validator's locked 1.3.1. Both sets of wheels fit the same bundle.
- `play` takes exclusive ownership of the loopback socket before starting the
  same Uvicorn configuration as `serve`. The checker runs **in the launcher
  process**, not in a shell grandchild. Godot starts only after `/health` says
  ready. Closing the game shuts down the checker; an existing listener is
  neither adopted nor killed. A headless smoke loads the real village and Scroll
  with a temporary save directory and does not submit a grade.
- The version-1 JSON under `user://saves` stores tier, completed level IDs, the
  highest hint layer shown per level, and the player's draft per level **and
  tier**. This prevents a Guided starter leaking into a fresh Expert file. Hint
  receipts live only in memory; reopening fetches new ones, and XP is not tracked.
  Publish each save to a **new** generation by renaming a closed temporary file
  in the same directory; prune the old generation only after success. This avoids
  [Godot 4.4.1's Windows rename-over-existing unlink](https://github.com/godotengine/godot/blob/4.4.1-stable/drivers/windows/dir_access_windows.cpp).
  A crash leaves the previous or new complete generation readable. Ignore partial
  temp files, corrupt JSON and unknown versions.

In the headless E2E, the real Scroll previewed the reference (**9.438 s**,
**197,373,952** peak validator job bytes) and rejected the misspelled argument at
`validate` (**5.250 s**, **194,490,368** bytes). A Windows process-memory sample
every ~100 ms during the submissions found a maximum **91,758,592 bytes working
set** and **40,382,464 bytes private commit** for Godot alone (152 samples).
This is not windowed/GPU memory or a kernel peak for the game. The full suite
started with **660 MiB** available: **79 passed in 126.64 s**. All lint passed.
No automated run submitted a passing Apply or completed L01 for the player.
The human exit criterion and checklist are in the [M3 hand-off](../Claude%20outputs/report-M3.md).

## M3-fix1: first playthrough fixes (2026-12-07)

- The Scroll is an opaque panel over a dimmed village; both village HUD labels are
  hidden until it closes. Keep the editor beside separate, labelled hint and result
  panes. The brief and diagnostics scroll independently. Guided gets room for its
  story and concept card; Standard and Expert give the extra height to the editor.
  The rendered hint and failure text measured **16.54:1** against their backgrounds.
- A floating Godot `CharacterBody2D` slides against static tree crowns and trunks,
  the keeper, and the storehouse walls and roof. The roof collision follows its
  ruined/rebuilt state. Clamp the whole character silhouette to the grass rectangle;
  the road is scenery, not a movement restriction.
- The developer-only `play --screenshots FOLDER` opens a real window. Inject a
  fresh temporary save **before** the village enters the scene tree and disable
  recording completions, not grading. A real passing plan can therefore display
  the rebuild without recording L01 in memory or on disk. Save only Godot's
  rendered viewport after drawing, not the Windows desktop. Publish PNGs only
  after a successful run and do not overwrite existing output.
- No version, API, or runner limit changed. The 35 s Uvicorn *shutdown* timeout
  introduced in M3 is separate from the unchanged 30 s grading deadline.
  Full suite: **80 passed in 100.97 s**. The
  [fix report](../Claude%20outputs/report-M3-fix1.md) includes the exact API
  diff, [window captures](captures/M3-fix1), and the still-pending human checks.

## M4a: Signpost Square and the M3 reload gap (2026-12-07)

The owner accepted M3 without personally verifying a passing Apply, reload or
Standard/Expert. The new slow regression first uses the production recording
path for **L01 only** in a disposable profile. A second Godot process reads the
published save, verifies the rebuilt storehouse, Standard tier and exact draft,
then opens L02 at its unlocked keeper. That L02 reference is a Plan, not a
recorded completion. All screenshot runs still suppress completion recording.

L02 opts into flat variable/local/output declarations through its named, trusted
JSON variable fixture. Terraform receives it via an explicit `-var-file`; no
player variable files, extra input names or inherited `TF_VAR_*` can supply
values. The reference deliberately has a *different* variable default. Use
`resource_changes` for the expected name and tag values, and the already parsed
HCL for the direct variable/local bindings: correct literals alone do not teach
the requested concept. Output grading uses the known `output_changes.after`
value plus the output configuration's reference to the planned bucket. Neither
the resource label nor the local map's name is fixed. These schema-v1 fields
are optional; L01 remains resource-only.

| L02 real worker run | Last stage/status | Elapsed s | Peak job committed bytes |
| --- | --- | ---: | ---: |
| Reference solution | checks/pass | 25.890 | 201,019,392 |
| Forbidden module | safety/fail | 1.735 | 29,433,856 |
| Hardcoded matching name | checks/fail | 10.531 | 207,417,344 |
| Missing output | checks/fail | 11.375 | 201,658,368 |
| Unused local, inline tags | checks/fail | 8.531 | 207,679,488 |
| Unused variable, local literal | checks/fail | 8.531 | 194,805,760 |
| Wrong output | checks/fail | 8.687 | 194,760,704 |
| Wrong tags | checks/fail | 6.797 | 198,529,024 |

These are individual measurements, not performance guarantees. The first
reference took 25.890 of 30 seconds; later references from headless and windowed
Godot took 6.766 and 6.797 seconds respectively. Nothing timed out. No
`terraform apply`, provider upgrade or change to a Job Object or input limit.

The same scene now selects the nearby unlocked keeper. The header counts restored
landmarks, the Scroll shows the active quest, and drafts, hints and rebuilds use
that level ID. The only server change is ordering the catalog by ID so appending
L02 does not move L01. A first screenshot exposed unreadable text after `var.`;
the final captures show the member name in a light color. All 18 frames were
inspected, including failed Applies at four actual window sizes for both levels.

Plain setup initially timed out contacting PyPI despite a complete local wheel
cache. It now asks pip to resolve and hash-check the entire locked set locally
with `--dry-run --ignore-installed` before using the existing online path. The
explicit offline mode stays offline. The ordinary unelevated setup, lint, and
full suite passed: **130 tests in 187.81 s**. See the
[M4a hand-off](../Claude%20outputs/report-M4a.md) for reproduction and the
remaining limits of the evidence.

## M4b: the Phantom Bucket (2026-12-07)

The well keeper appears west of the storehouse only after Signpost Square is
rebuilt. Players first match five Terraform diagnostics, then answer three
cause questions, then repair the file. The casebook uses the pinned
`terraform validate -no-color` output from **separate trusted authoring
fixtures**, including the source line and detail. One real run of the broken
starter cannot produce all five errors: an earlier error can stop Terraform.
In particular, the duplicate-provider page is historical evidence, **not** a
reason to let a player's provider declaration through the scan. Live grading
still validates during `plan`; it does not run an extra `validate`.

The server issues an opaque receipt scoped to the boss, tier, phase and server
process. A whole set must be right before the next receipt is issued. Neither
the public question views nor incorrect responses contain the answer indices.
Do not treat a hint cursor as a phase receipt or send boss files to the generic
submission route. All real fixes use the existing single-job lock, input checks
and L02's unchanged declaration policy. Check the planned bucket, its fixture
binding, local tags and known output; forbid deletes and replacements. Nothing
is applied. Saved completion is still just an ID, not an intermediate receipt:
closing or changing tiers restarts the investigation but preserves that tier's
repair draft. Expert must request the evidence with Plan. All tiers repair the
broken file, not a blank one, after phase 2.

| Phase 3 fixture | Last stage/status | Elapsed s | Peak job committed bytes |
| --- | --- | ---: | ---: |
| `solution` | checks/pass | 5.813 | 206,352,384 |
| `argument` | safety/fail | 1.078 | 29,388,800 |
| `incomplete-repair` | checks/fail | 5.703 | 201,891,840 |
| `output-value` | init/fail | 1.875 | 56,336,384 |
| `provider` | safety/fail | 1.047 | 29,442,048 |
| `reference` | plan/fail | 3.812 | 186,859,520 |
| `tag-type` | plan/fail | 4.172 | 195,276,800 |

| Fresh `play` launch | Preview | Client wall s | Grading job s | Peak job committed bytes |
| --- | --- | ---: | ---: | ---: |
| B01 | First | 6.409 | 6.000 | 204,443,648 |
| B01 | Repeat 1 | 6.425 | 6.062 | 203,898,880 |
| B01 | Repeat 2 | 6.080 | 5.703 | 200,990,720 |
| L02 | First | 6.705 | 6.328 | 197,382,144 |
| L02 | Repeat 1 | 7.358 | 6.953 | 201,564,160 |
| L02 | Repeat 2 | 6.118 | 5.765 | 195,211,264 |

**No warm-up.** Each series started a fresh, exclusive loopback checker and
Godot client; no provider ran before its first submission. Both first grades
were below the 20 s trigger. A speculative job could occupy the one grade slot
without a demonstrated saving. This is launcher-cold, not Windows-cache-cold:
no reboot, cache purge or cross-machine timing. The 25.890 s L02 sample in M4a
and the 19.015 s B01 grade late in the final window run remain reasons not to
promise these timings elsewhere. The 30 s, 512,000,000-byte, eight-process,
one-CPU and 100,000-byte limits and all tool pins are unchanged.

The disposable reload test now records L01, L02 and B01 **only after real
grades**, and a third Godot process verifies the defeat and repair draft from
disk. Screenshots and timing runs never record completions. All 35
[real-window frames](captures/M4b) were visually checked. The first gallery
prompted a shorter Guided introduction and hint, full source context in the log
and a frame showing the actual provider diagnostic. No human boss playthrough
is claimed. See the [M4b hand-off](../Claude%20outputs/report-M4b.md).

## M4c: placement, XP and the Chapter 1 ending (2026-12-07)

The first-run journal offers a six-question quiz or a manual tier choice.
Settings can change the active tier independently of the last recommendation,
retake the quiz, or reopen a completed chapter's summary. Placement never
changes XP or erases a draft. Start in the middle of a 21-question bank,
move one band up for a hit or down for a miss (clamped), and choose an unseen
question with shuffled choices. From six answers, 0-2 hits recommend Guided,
3-4 Standard and 5-6 Expert. Store Chapter 3 as the intended chapter for an
Expert quiz result, but tell the player why every route currently starts in
Chapter 1. Manual selection alone does not claim a Chapter 3 placement.

The two new HTTP routes keep quiz state on the server. An opaque, single-use
receipt identifies the displayed question and its shuffled key. A bad choice
does not consume it. A lock makes advancing atomic; a maximum of 128 pending
receipts bounds abandoned quizzes. On eviction or server restart, the player
can restart the quiz. Only the current public question or final recommendation
crosses the API. Developer drivers read private answer text and HCL fixtures
into throwaway profiles; the normal client does not receive those files.

Store XP as multiples of half a point: a first completion pays 10 per level
or 25 for B01, multiplied by the active tier (1, 1.5 or 2). A Standard repair
pays exactly 37.5. Previewing, failing, changing tiers or replaying a restored
landmark earns nothing. A successful explicit hint costs the quoted 1 XP,
clamped at zero, and counts once even at zero. The initial Guided hint in the
level response is free. Keep successful request count separate from the
historical highest revealed layer; the ending reports requests, not layers.

Save v2 uses the same atomic generation publishing as v1. A valid v1 profile
retains its tier, drafts, completions and hint layers; it starts with zero XP
and zero counted requests, since neither historical completion tiers nor
explicit hint requests can be recovered. The legacy placement marker does not
force an existing player through first-run setup. Reject corrupt and unknown
versions without discarding an older valid generation. Normalize JSON number
types only after validating their values; Godot parses even `1` as a float.

| Fresh scripted run | L01 / L02 / B01 grading wall seconds | Total grading seconds | Final XP | Hint requests |
| --- | --- | ---: | ---: | ---: |
| Guided | 9.797 / 6.015 / 5.953 | 21.765 | 44 | 2 |
| Standard | 6.125 / 7.265 / 8.765 | 22.155 | 66.5 | 2 |
| Expert | 8.359 / 6.781 / 7.203 | 22.343 | 90 | 0 |

These are the sums of three actual plan-only worker jobs per tier, not quiz
or player time. The headless driver interacts at each unlocked keeper; the
separate screenshot driver walks the route and never writes a save. Window
inspection caught an included Guided hint that needed an unnecessary scroll:
keep its original height while giving the casebook the expanding space. No
runner limit, pin, old API route or existing quest content changed. The 93
pre-placement HTTP exchanges compared byte-for-byte; unelevated setup, lint
and all **174 tests** passed. See the [M4c hand-off](../Claude%20outputs/report-M4c.md)
and the [46 inspected game frames](captures/M4c).

## M5a: Wiring

The Road Network grades four direct links, not provider-generated IDs. Match
the submitted HCL traversal to the plan's configuration references and to a
surviving managed target. Separately check the known VPC and subnet CIDRs:
an in-range string does not prove a dependency, and a dependency does not
prove containment. The optional schema-v1 `resource_attributes` maps each
allowed type to exactly the flat attributes it may use. No nested blocks,
modules, extra providers or data sources were added.

The Gatehouse separates ingress from the security group. Grade the *planned*
IAM trust and permission documents, not the spelling or formatting of their
HCL. Only `aws_iam_role.assume_role_policy` and `aws_iam_role_policy.policy`
opt into `jsonencode`; inner calls are still checked. Require one EC2 service
principal and `sts:AssumeRole`, or one `s3:GetObject` on the exact manifest.
The Circular Gate reuses both answer phases and the repair route unchanged.
Its two separate HTTPS rules must connect the two distinct groups in opposite
directions. The credential-free archived inline fixture produced the real
Terraform cycle; the intact broken starter is rejected earlier by the scanner.
The casebook labels these as separate observations.

Scan all submitted file contents before HCL parsing, even unused text and
comments. Reject recognizable `AKIA`/`ASIA` ID tokens and standalone
40-character secret-shaped tokens without echoing them. A shape match is
not proof that a credential is real; unrelated tokens can match. This is
not protection against arbitrary credential types, encoded or assembled
values. Real credentials do not belong in this game. All credential fixtures
use AWS's public documentation examples only.

Save v3 records unlocked chapters and the current district. Migrate v1's
unknown rewards as before; preserve v2's exact XP, hints, placement, drafts
and completions. A B01 defeat or an intended placement chapter of at least
2 opens travel, independent of the current tier. Retakes do not revoke an
unlock. Returning to a district restores its own landmarks and colliders.
Travel is explicit: taking the quiz or pressing Apply never moves the player
out of the current scene. The map, eastern Gatehouse and western Circular
Gate share the original village footprint, Scroll, boss engine and XP rules.

Unqualified `GET /v1/levels` retains the Chapter 1 bytes; `?chapter=2`
discovers Wiring. The compatibility driver can also compare placement with
`--placement`; only its two isolated archive processes get deterministic
choice order and receipts. No production randomness, worker pin, endpoint,
job or input limit changed. Measure each new fixture twice through the API
with `python -m tools.measure_wiring`; the first grade uses a fresh process,
not a flushed Windows cache. Keep full new galleries under the ignored
`docs/captures/full/`; select named key frames without rewriting history.

The 30 first/repeat fixture grades peaked at **14.344 s** and **209,719,296
committed bytes** (not the same observation). No fixture crossed 20 s.
Separate full-client runs ended at **87 XP / 4 requests**, **132 / 4** and
**180 / 0**. Inspection of the first window capture showed dark port numbers
in the repair editor and white keeper labels crossing the light road. Use
light numeric syntax coloring and dark map nameplates. The final gallery
checks the actual quest brief fits, in addition to the control rectangles.
See the [M5a hand-off](../Claude%20outputs/report-M5a.md) for all 15 timing
pairs, six-grade client totals, exact API change and remaining human checks.

## M5b: Scale

The Barracks' map comes from the quest, not a player default. Cap it at four
entries. Only the exact fixture traversal can expand an S3 block; document
`count` is 0-4 or the fixture's length. No `range`, computed collection,
comprehension, nested data or external data source. Bound each declaration
and sum instances across files and module calls **before init**; check the
20-instance ceiling again after plan. Terraform 1.9.8 can omit a data read it
already completed from `planned_values`. Count that declared instance too and
verify its actual JSON using a directly bound `roster` output. The fixed
author probe runs two fresh Windows jobs: endpoint and HTTP(S) proxy traps
received zero connections. This is not a machine-wide network trace or firewall.

The Workshop accepts only the literal `./modules/bucket`. Two root calls at
most; no nested calls or module expansion. The CLI locks each allowed path
component against retargeting as it descends, refuses reparse points and extra
hard links, and charges full relative names and UTF-8 bytes against the original
budget. The API accepts canonical relative keys, never player filesystem paths.
At the Broken Module, reject **every** submitted root file before Terraform;
scan and install the repository's caller at `main.tf` alongside the submitted
child. The two wrong primitive types intentionally reach real Terraform rather
than being rejected as unsafe. Missing descriptions are a structural failure,
not a fabricated Terraform diagnostic. All grade stages remain plan-only.

Save v4 retains existing single-file drafts; module quests additionally retain
editable files by tier, never a copy of the signed caller. Migrate v1-v3
atomically and preserve the active district of returning v3 players. Completing
B02 or recording intended chapter 3 unlocks Scale permanently. A new Expert
quiz result enters Scale immediately; manual selection and lower retakes do not
revoke travel. Preserve the v1 quiz's wire bytes; record the actual starting
district in the client. The eastern Workshop and western inspector use the
existing village collisions, phase receipts, rewards and replay rules.

Every level regression now travels through its real HTTP handler and original
worker. The former duplicate Chapter 1 API grades are asserted there instead
of starting another Terraform job on the identical input. The client runs
Scale on each tier and the full campaign on Standard, with distinct placement,
unlock, replay, disk reload and reward assertions intact. No parallel grades
or higher limits. See the [M5b hand-off](../Claude%20outputs/report-M5b.md)
for measured timings, inspected key frames and outstanding human checks.

## M6: what state can actually prove offline

Terraform 1.9.8 / AWS 3.76.1, a hand-crafted v4 state, fake keys, fixed
loopback endpoints and proxy, separate fresh capped jobs; no apply. The
`tools.probe_state` author probe observed:

| Case | Result | Seconds / peak committed bytes |
| --- | --- | --- |
| State with only bucket and ID | In-place update: `acl` null to private, `force_destroy` null to false | 8.531 / 177,909,760 |
| Seed with both defaults and empty tag maps | `aws_s3_bucket.records` no-op, no diff | 9.437 / 186,036,224 |
| Unbound import with `-refresh=false` | `validate` passes; plan tries `HEAD /quest-archive-records`. Private trap denies it (403); plan fails. | 9.703 / 193,888,256 |
| Import already bound in the seed | No-op; no service request. This is **not** proof of an import. | 11.860 / 188,379,136 |
| Fixed `moved` block | No-op at `.ledger`, `previous_address: aws_s3_bucket.records` | 8.359 / 194,834,432 |
| Fixed `state list` and `state show` | Actual address/attributes; seed unchanged | 4.687 / 138,616,832 |
| S3 backend present | `init -backend=false -lockfile=readonly` and `validate` pass; no service/proxy request | 4.422 / 143,204,352 |
| Mismatched configured name | Real `["delete","create"]`; one to add, one to destroy | 8.657 / 185,954,304 |
| Two Terraform processes on the same disposable local fixture | Real Windows `Error acquiring the state lock`; no remote stale-lock claim | 9.047 / 168,386,560 |

Use the import's structure and explicit `validate` to grade its instructions;
only plan after matching the grader's **existing** binding. The read-only viewer
takes no player arguments or files and shares the one job slot. Vault checks
literal backend fields and a single objective question, never a remote backend.
The boss's stale remote writer is a stated scenario; the real log is local
contention, not evidence that a writer has stopped. No mutating state command,
active unlock, AWS credential or player state file is necessary. A trap is
evidence for the configured endpoints/proxies, not a system-wide firewall.
Save v4 already represents unlocked districts and per-tier drafts; widen its
valid district range instead of rewriting existing profiles. Keep the existing
quiz recommendation. A recorded intended chapter >=4 or B03 defeat opens State.

## M7a: preserving live identities in Production

The fixed, author-only `tools.probe_production` cases ran with Terraform 1.9.8,
AWS 3.76.1, the unchanged Windows job and a fresh disposable synthetic state.
All used backend-disabled init, a read-only lock and `plan -refresh=false`.
Each finished with byte-identical input state and zero connections to the
configured endpoint/proxy trap. This does not claim a machine-wide firewall.

| Fixed case | Result | Seconds / peak committed bytes |
| --- | --- | ---: |
| Name change | The span is `["delete","create"]`; its anchor stays no-op. | 19.000 / 186,064,896 |
| Name change with `prevent_destroy` | Real Terraform `Error: Instance cannot be destroyed`, naming `lifecycle.prevent_destroy`; no successful plan. | 15.734 / 195,137,536 |
| Name change with `ignore_changes = [bucket]` | A real no-op hides the mismatch. The old `quest-bridge-live` ID is present on both sides. | 24.734 / 185,774,080 |
| Four flat declarations rewritten in a child, no moves | Four root deletes and four module creates. | 17.891 / 192,815,104 |
| Same rewrite with four moves | Four exact root `previous_address` values at the new module addresses, unchanged IDs, all `["no-op"]`; 0 add/change/destroy. | 17.781 / 193,298,432 |

`depends_on` is in `configuration.root_module.resources`, not in the span's
change row. Grade the declared dependency and the plan's absence of damage;
neither a no-op nor this offline game demonstrates real execution order.
The Bridge must repair the *declared* name, not merely suppress the difference.
Guild Hall and Monolith require dev/prod inputs, a single local child source
and a one-to-one match to every seeded identity; retaining a flat config,
deleting resources or mapping only some addresses cannot pass.

The Monolith's guild history is staged; the proposed four-create/four-destroy
plan is real fixed evidence for the rewrite **without** moves, not the flat
starter. Teach the difference between declarative `moved` and the older
imperative `state mv` as a scored question. No state-editing command runs.
Save v4 represents Chapter 5 and two-file drafts without a migration. A
recorded intended chapter 5 or a B04 defeat unlocks Production permanently.
Only first completions earn XP; the closing scene reads the current save.

Before adding M7a cases, consolidate 12 duplicate positive Terraform runs
(81.123 s of measured grading on the accepted M6 machine run). Use the same
canonical submitted file checks and stage assertions on the real Standard
campaign responses; preserve all negative registrations, boss receipts, L02's
trusted override, L07's explicit validate/no-op and L08's no-plan path.
The 12-quest baseline with those assertions passed in 313.62 s on the more
heavily loaded host. Per-grade limits did not change.

**Capture correction:** M6 `05-L07-fixture-state.png` shows **Guided**, not
Expert. The capture walks all three tiers and returns to Guided before opening
the viewer. Captures now check every visible tier selector against the active
tier and log the latter per image. Production's gallery uses only the
launcher's disposable profile so its closing scene can show real recorded stats.

### Routine and release test gates

Use `.\tools\tasks.cmd test` for routine edits. It exercises admission, API
contracts, runner limits and fast client checks. On the r4 Windows run it
returned 0: 252 passed, 56 deselected in 81.07 s (90.47 s launcher wall).

Use `.\tools\tasks.cmd test --all` for release verification. The extra 56
items include real Terraform regressions and serial Godot campaigns that the
routine gate cannot prove. With `QUEST_WHOLE_GAME=1`, r3 played all 15 quests
on each tier. Its 308 pass markers took 29 min 32.10 s launcher wall; an
optional XML reporter then made the command exit 1. The reviewer retained
that evidence, not a claim of exit 0. Campaign grades and non-safety negative
fixtures alone took 23 min 9.063 s, already beyond the 12-minute target.
Keep the release coverage and the one-job-at-a-time checker; do not remove
rejections or loosen a product limit to make the routine loop faster.

## M7b: sustained grading latency

Four identical ten-case rounds, serial, used the production job, fresh private
workspaces and all normal checks. `tools.profile_grades` measures elapsed and
aggregate user/kernel job CPU; the companion host samples contain only aggregate
counters. Raw observations are in `docs/measurements/M7b`. All 40 final stages
and messages matched. Four exceeded 20 s; L07 reached **29.156 s**, with no
timeouts. Round medians in seconds (stage medians include only commands run):

| Round | Grade wall | Job CPU | init | plan | show | Available RAM, median | Host CPU, median |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 11.921 | 7.891 | 1.385 | 5.024 | 2.593 | 2.36 GB | 49.9% |
| 2 | 15.633 | 10.367 | 1.597 | 6.887 | 2.540 | 2.32 GB | 51.1% |
| 3 | 11.454 | 7.641 | 1.388 | 5.129 | 2.210 | 2.26 GB | 42.8% |
| 4 | 18.750 | 12.844 | 1.822 | 6.928 | 5.431 | 2.22 GB | 61.9% |

`plan` and `show` grew most. The two Archives cases also validate separately
to guard the offline import; round 1/4 validation medians were 3.986/5.073 s.
The slowest in-process plan check took 1.058 **ms**. The late slowdown was
not monotonic: round 3 was the quickest. The 833/10,000 CPU rate on 12
logical processors was enforced throughout; job CPU/wall ranged 0.606-0.736.
This confirms the cap is active, not that removing it would explain the tail.
Mean host CPU was 71-73% during each of the four slowest jobs.

All 40 jobs resolved their provider to the **same 259,505,152-byte file**
as the unpacked mirror. The repository is on fixed NTFS `D:` and each private
workspace in user-local temp on fixed NTFS `C:`; neither path is network or
OneDrive. C:/D: p95 transfer latencies were 1.26/1.40 ms. Of 270 host samples,
30 showed MsMpEng CPU and 29 read I/O; three of the four >20 s grades had
neither during their sampled intervals. These counters do not identify
scanned files; **no attribution to Defender or proof of per-file scanning**.

**Decision: no worker speed change.** Local temp, reusing the unpacked provider
and skipping `show` after failed `plan` already happen (all four guarded
replacement cases stopped at `plan`). Caching plans, sharing mutable workspaces,
skipping import validation or removing limits would change the safety contract.
There is no worker-only before/after speedup to claim. Prefer a local disk and
retry when the host is less busy; a sandbox timeout is not a wrong answer.
No antivirus setting, exclusion or machine-wide configuration was changed.

**Client-only mitigation:** render the disabled Scroll at at most 12 FPS during
the grading request, then restore the previous limit on every reply (including
errors). Movement, editing and choice pages keep their normal frame rate.
Four serial L02 trial previews in the same window and profile, in 60/12/12/60
order, all passed. Grade walls: **26.078 / 21.313 / 18.157 / 19.766 s**;
Godot process CPU: **5.719 / 2.375 / 2.109 / 3.219 s**. Mean grade wall
was 22.922 vs 19.735 s; Godot used 4.469 vs 2.242 CPU seconds per request.
The host was not controlled (74.3/70.0/59.9/61.8% CPU); this is evidence of
lower client cost and observed grade times, not a guaranteed 14% speedup or
an explanation for the original API-only tail.

The final M7b routine run passed (257 tests, 119.39 s pytest). The release
run at `3e9f683` did **not**: 307 passed, 21 failed, 38 min 40.148 s launcher
wall. Those 21 tests encountered 24 actual grade deadlines (18 at/after `show`,
6 during `plan`), including both old campaign grades and new trials. The
client correctly withheld credit for infrastructure errors. See the per-grade
diagnostics in `docs\measurements\M7b\release-summary.txt`. The release gate
remains open; the client saving CPU does not guarantee a 30 s grade.

### Optional trials and saves

One trial per chapter: the Signpost exports the resource's actual tag map;
the Road Network computes the last /24; the Workshop connects two public
module outputs to the right deliveries; the Archives exposes the already-bound
ID; the Bridge protects both ends without masking drift. These extend each
level's existing lesson, not its provider surface. Only the Archives scanner
needs an exception: one named output with one exact traversal. The ordinary
Archives scanner, seed contract and pre-plan validate remain intact.

Progression stays in the player's save. The Scroll offers a separate trial
only for a completed base level. The local API is still a stateless checker:
calling its new trial routes directly evaluates files but cannot grant XP
or update the village. A passing **Apply**, not Plan, awards **5 XP once**
across tiers. That's half a Guided base level; optional work cannot unlock
districts or change the 15-quest ending count. Version 4 gains optional
`trials`, `trial_drafts` and `trial_hints`; absent fields default empty.
Drafts and purchased hint depths are per trial and tier. On reopening, replay
already-earned layers for fresh checker receipts without charging twice.

## M7b-r1: one 60-second wall-clock budget per grade

The M7b 40-grade profile recorded round medians of 11.921-18.750 s and a
29.156 s maximum. The subsequent release run had 21 failing tests from 24
real grade deadlines: 18 at or after `show`, six during `plan`. A busy PC
could reject a valid solution before the grader produced an answer.
On 2026-12-08 the reviewer recommended 60 s rather than 30 s. The owner
replied **"Go with the next step."** This is approval of that specific
recommendation, not a request to change other limits.

The 60 s applies to the whole submission; preparing its workspace consumes
part of the same budget. No player, API, or environment timeout override.
Allow 70 s for Godot and curl to receive a result, and 65 s for graceful
server shutdown with a grade in flight. Test and gallery watchdogs allow
for their sequential grades; they do not grant any one grade more time.

Unchanged: 512,000,000 bytes aggregate job commit, eight processes, one
CPU's throughput, 100,000 submitted bytes, kill-on-close and fail-closed
assignment. The HCL scan, offline plan-only grading and all pins remain in
force. Earlier reports and measurements retain the limits used at the time.

## W1a: a same-origin browser charter, not another grading engine

The owner retired the Godot delivery and its launcher acceptance gate.
`godot-final` points to `cd5b202`, before the move to `legacy/godot`. The
checker, fifteen quest specs, trials, Job Object limits and provider mirror
remain authoritative. The browser only exposes L01 and L02 so far.

- Use portable Node 24 LTS (24.24.0, Windows x64), Vite 7.3.8 and
  TypeScript 5.9.3. This combination supports the pinned runtime and builds
  ordinary static files without a UI framework or runtime router. Use
  CodeMirror 6's view 6.44.4, state 6.7.6, language 6.13.1 and commands
  6.11.2; load the editor on entering a region. The official language
  catalog and legacy modes did not contain HCL. Our small stream mode adds
  highlighting only; it is not a parser or a safety check.
- Serve the index and built JS/CSS/SVG assets, not the repository or a catch-all
  SPA route. Existing API requests still hit the same handlers and loopback
  Host middleware. There is no CORS or external content. The page policy
  allows same-origin scripts and connections and the inline styles CodeMirror
  needs, but no inline scripts. All map art is original SVG/CSS.
- Plan and Apply use exactly the same submission endpoint. Only an Apply
  with a passing plan and final passing checks can claim a region, once
  across tiers. Plan never changes progress. Wait 70 seconds, leaving the
  checker's 60-second total budget unchanged.
- Browser save v1 uses `terraform-quest.empire.v1`, scoped to the origin.
  Drafts and issued hint receipts are per level/tier. A checker restart can
  invalidate receipts; replay previously purchased layers without charging.
  Validate the whole import before replacing progress. Storage failures
  leave progress in memory with a visible export notice; no Godot migration,
  account, database, analytics or external asset request.
- Edge tests own a fresh loopback socket chosen by Windows and an isolated
  browser context. They run the real FastAPI app and real grader serially,
  never connecting to another process on the normal player port or using
  anyone's browser profile. Responsive and reduced-motion behavior belongs
  in the page, not in a separate mobile product.

## W1b: the five-district charter and crisis ledger

- Use the curriculum order: two sequential regions, then their crisis. A
  cleared crisis opens the next district. B05 is playable without introducing
  an ending, placement or trials. The full atlas shows all five; native
  keyboard-accessible district buttons switch to a three-marker detail map.
  At phone width the full atlas folds into a vertical route rather than
  shrinking fifteen targets onto one chart.
- The same screen handles all five crises. The checker issues the public
  questions, diagnostic log, repair files and opaque receipts. Save the
  player's choices and issued receipts, not an answer key. On reload, fetch
  the current public sheet using the preceding receipt and the player's
  submission. A checker restart requires fresh phases; it does not erase
  choices or edited HCL. Expert must request evidence and receives the
  checker's broken repair file, not a regular level's empty starter.
- Keep the v1 storage key. Validate and migrate v1 before writing v2; preserve
  empty drafts, hints, earned claims and actual XP. File drafts, answer drafts
  and phase receipts are per quest/tier. Claims are shared across tiers and
  must form a curriculum prefix. Validate chapter unlocks against that prefix.
  Support half-XP so the Standard crisis reward is exactly 37.5.
- Submit only files offered for editing; the Broken Module's signed caller
  stays read-only. The Archives can display the checker's disposable fixture;
  the Vault submits the player's lock choice alongside HCL. A Vault claim
  needs its real `validate` and closing `checks` passes, not a fabricated
  plan. Elsewhere a `validate` *diagnostic* can come from the real plan;
  the label does not mean a separate CLI command was run.

## W1c: placement, field records and the closing survey

- Placement uses the existing six-question adaptive service; only the current
  issued question/receipt is in memory. An expired session can be restarted
  without affecting progress. Store its actual result. As in the retired
  client, use `intended_chapter` as the map destination (the historical API
  still returns `starting_chapter: 1`). Keep the highest placement access
  after a later retake, and record no synthetic claims, tier awards or XP.
  The two-level-then-crisis order still applies inside every open district.
- V3 preserves v1/v2 balances, per-file drafts, hints and crisis receipts in
  the original slot. Old saves have no winning-tier or per-claim XP history;
  mark those fields unknown. New first clears record the actual tier and gross
  award. Hint counts are explicit issued layers across tiers (excluding the
  initial free Guided layer); both journal and ending use the same definition.
- The API has placement, trial and quest-content routes, but no journal,
  spellbook or ending route. Render records locally. All fifteen specs already
  carry names of concepts and one explanatory card per teaching quest. Vite
  extracts only the names at build time with the repository's Python/YAML
  reader; explanations for claimed entries come from the Guided public view
  without revealing hints in the save. Do not bundle the YAML or answer bank.
- List optional trials from the checker after their base claim. Keep trial
  files and hints separate from the base level; use the existing trial
  submission and hint routes. A passing Apply pays 5 XP once across tiers;
  failure, preview and repeat clears pay nothing. A first B05 clear opens a
  local recap rather than resetting progress or awarding a completion bonus.
- The full atlas uses an original, status-coloured island per district, a
  compact native button and a marked sailing route. The desktop route turns
  from Scale down to State and then left to Production. Narrow screens stack
  all five in curriculum order; neither layout changes the tab order. The editor leaves Tab to navigation.
  A persistent polite live region and focusable result panels carry display
  changes; reduced-motion users get no claim or spinner animation. The editor
  uses an explicit dark syntax palette from the already pinned highlighter.

## W2: what a static page may claim

The browser is not a second Terraform implementation. It can recognize these
two *sufficient* declaration shapes. No seed, existing state, expansion,
provider overrides or additional resources are involved. A pass records
**structural**, never **Terraform-verified**. An equivalent program outside
the subset may need the real checker.

| Quest | Checks in the current spec | Static? | Reason |
| --- | --- | --- | --- |
| L01 Storehouse | `plan_resource`, `plan_forbid_actions` | Yes, subset | Exactly one new bucket with the public name as a literal. Its Terraform label may change. |
| L02 Signpost Square | `plan_resource` with bindings, `plan_output`, `plan_forbid_actions` | Yes, subset | One supplied string input, a direct bucket binding, a direct local string-tag map and an output pointing at that same bucket's `.bucket`. No arbitrary reference resolution. |
| B01 Phantom Bucket | `plan_resource`, `plan_output`, `plan_forbid_actions` | No | Graded investigation phases and real repair diagnostics. |
| L03 Road Network | `plan_resource`, `subnet_in_vpc`, `plan_reference`, `plan_forbid_actions` | No | Subnet containment and planned VPC/subnet/route dependencies. |
| L04 Gatehouse | `plan_resource`, `plan_reference`, `iam_policy`, `plan_forbid_actions` | No | Security-group rules and IAM documents must agree with the planned attachments. |
| B02 Circular Gate | `plan_resource`, `plan_reference`, `reciprocal_rules`, `plan_forbid_actions` | No | Crisis investigation and a real, cycle-free reciprocal rule graph. |
| L05 Barracks | `guild_roster`, `plan_forbid_actions` | No | Supplied roster, instance expansion and evaluated local data. |
| L06 Workshop | `bucket_module`, `plan_forbid_actions` | No | Module interfaces, call sites and child changes. |
| B03 Broken Module | `bucket_module`, `plan_forbid_actions` | No | Signed caller, multi-file repair and investigation. |
| L07 Archives | `seed_noop` | No | Import and identity must agree with the offline seed and no-op plan. |
| L08 Vault | `locked_backend` | No | Structural on the **real** checker, but needs backend-specific validation and a scored lock explanation. Neither is in this first-level subset. |
| B04 Drifted Vault | `seed_noop` | No | Drift, lock diagnosis and reconciliation with seeded state. |
| L09 Broken Bridge | `protected_bridge` | No | Lifecycle and ordering must preserve seeded resources. |
| L10 Guild Hall | `module_moves` | No | Moved addresses through modules must preserve identity in the plan. |
| B05 Legacy Monolith | `module_moves` | No | Multi-module moves, no-destroy evidence and all three crisis phases. |

- Keep all five optional veteran trials and placement scoring on the real
  checker. Static users may inspect a locked district without unlocking it or
  earning anything. They can skip placement and revisit it with a checker.
- Project public study notes for all regions and **only** the two covered
  starters, goals, hints and supported check shapes. The build checks that
  required literals are already in the public goal. For L02 it validates the
  name/type/shape of the supplied input without including its value. Do not
  embed complete specs, reference solutions, a question bank or a Terraform
  binary. Unknown rule shapes should stop the build, not expand coverage.
- Parse before checking. Restrict size, depth, tokens, file names, declarations
  and value forms. Compare raw input bytes to the worker budget before
  normalizing CRLF. Unknown syntax or unsupported expressions get no claim.
  Checking permitted literal tags and the spelling of a direct traversal is
  not evaluating an expression. The parity driver submits identical files to
  the real API and the exact TypeScript function used in the page; a timeout
  or missing runner is not a semantic oracle.
- Probe same-origin `/health` once per document with a short deadline. HTML
  from a static host is not a checker. A genuine `runner_unavailable` response
  identifies a local checker and cannot authorize a structural grade. A local
  Plan or Apply error keeps that mode until an explicit recheck or reload.
- Keep the v1 storage key and 200 KB transport cap. In v4 each award retains
  its first-clear tier and XP, plus `verified: "structural" | "terraform"`.
  Migrate earlier real claims including unknown historical tier and XP; never
  invent awards. A real passing replay upgrades only that entry, even on a
  different tier; it cannot pay twice. A static hint has no server receipt.
  On returning to the checker, reissue already read layers before charging
  only for a newly requested layer. Separate origins share progress only by
  the player's explicit export/import.

## W3a: keep Linux grading disabled

The Windows job counts processes. The [Linux cgroup v2 PID controller](https://docs.kernel.org/admin-guide/cgroup-v2.html#pid)
counts **threads**, including each process's first thread. With `pids.max=8`,
a normal provider-backed grade does not fit: one Python worker plus at least
four Linux tasks each for Terraform and its AWS plugin is **at least nine**.
Both Go programs register for signals; each needs an ordinary execution
thread, a system monitor, a locked signal-mask thread and a template thread.
`GOMAXPROCS=1` is not a limit on OS threads. This is a lower bound from the
pinned sources, not a Linux measurement.

`RLIMIT_NPROC` also counts threads, across the real user ID rather than the
grade. Polling resident memory can detect an overage after the fact, not
enforce the 512,000,000-byte ceiling at allocation. Neither requested path
can both preserve the contract and run this grade. Stop under W3a step 2;
do not increase a limit, exclude the worker, or enable a partial runner.
The [handoff](../Claude%20outputs/report-W3a.md) records the source trace.

## W3a-r1: Linux isolation and verification

Keep eight **processes** sampled at 25 ms and 256 kernel-accounted **tasks**, as
approved in the W3a review. Each grade uses a fresh root-controlled cgroup; a
readback failure is not permission to run with weaker limits. Use the same
fixed helper in CI and, where supported, in Codespaces: leaving controller
files writable by the worker would make their limits unenforceable. The
guardian can self-migrate only a child it creates. Its privileged path never
consumes a caller's launch request. No sudoers, mount or host-wide controller
changes. See [the boundary and evidence](LINUX.md).

Use passive and small bounded kernel fixtures, not a production-scale
resource-exhaustion payload. Report measured real grades separately from
supervisor unit tests and the low-budget kernel checks. A hosted Linux pass
is not evidence that a Codespace has a writable cgroup mount.

The [first Linux fast gate](https://github.com/Vkrmx3/terraform-quest/actions/runs/51535241159)
passed, including the reference step; the full job correctly skipped without its commit marker.
The [Windows check](https://github.com/Vkrmx3/terraform-quest/actions/runs/51535241148)
passed the full suite in 239 seconds. The Linux job log required sign-in (public API HTTP 403);
the anonymous annotations exposed a checkout runtime warning, not the measurement notice.
For the full gate, copy **only** the fixed fixture labels and three numeric peaks into public
job step names, retain the human-readable step summary, reject any skipped Linux-only test,
and verify a second setup against the cached downloads. Do not fetch logs with credentials.

## W3a-r2: verify the production limits on hosted Linux

Keep the small systemd probes, but test the actual grade leaf separately. On a GitHub-hosted
VM with at least 2 GiB available, each bounded worker goes through `run_limited` with a
15-second deadline. Require the kernel event and the matching supervisor error for memory
and tasks, positive CPU throttling with usage at most 1.3 times wall time, and removal of
each leaf. The runner, guardian and all production limits are unchanged.

The [first run](https://github.com/Vkrmx3/terraform-quest/actions/runs/51547326599) passed,
but its notices were not visible anonymously. Publish eight numeric counters separately from
the reference triples in the last district step. Both measured runs hit 512,000,000 bytes
with one OOM event and 256 tasks with one denial in their respective tests:

| Linux job | CPU usage (us) | Wall time (us) | Throttled periods | Throttled time (us) |
|---|---:|---:|---:|---:|
| [7054cce](https://github.com/Vkrmx3/terraform-quest/actions/runs/51549923812/job/159319187465) | 6,066,459 | 6,029,942 | 60 | 5,991,595 |
| [4883423](https://github.com/Vkrmx3/terraform-quest/actions/runs/51551618435/job/159324813902) | 6,080,091 | 6,049,883 | 61 | 5,968,251 |

Across these first three runs, the 20 ordinary references peaked at 3 processes, 13 tasks
and 181,325,824 bytes. These are not enforcement-test peaks or measurements from a Codespace.

## W3a-r3: give the checker a private, writable cgroup hierarchy

The owner's Codespace could not create `/sys/fs/cgroup/terraform-quest`: the mount was
read-only, even for sudo. Setup stopped before there was a server to preview. The
[stock image reproduction](https://github.com/Vkrmx3/terraform-quest/actions/runs/51577125548/job/159409794428)
required exit 2 and that exact `Errno 30`, after the tools, provider mirror and both
web builds were present. Keep this negative control. Setup and serve now run the same
probe and explain how to rebuild instead of starting an unusable checker.

In the [mount comparison](https://github.com/Vkrmx3/terraform-quest/actions/runs/51579550430/job/159417909259)
a private namespace alone and adding `SYS_ADMIN` both left cgroup v2 read-only. Only
privileged mode made it writable; none of the three distributed controllers. Request
`privileged` and `--cgroupns=private` together. This grants much more than cgroup access,
including capabilities and VM devices. Restrict this configuration to a trusted checkout
on a disposable, single-player VM. Do not bind the host cgroup tree or Docker socket.

The kernel cannot distribute domain controllers from a populated non-root group.
In a verified private Docker domain only, the guardian moves direct members with matching
PID and cgroup namespaces to `terraform-quest/session`, then enables controllers above
it. This is a one-time exception to W3a-r1's self-migration rule, not an interface for
moving selected PIDs. The host path never moves existing tasks or changes root controls.
Each grade remains an unprivileged, independently verified sibling with unchanged limits
and cleanup. There is no fallback. See [Linux isolation and evidence](LINUX.md).

The [first](https://github.com/Vkrmx3/terraform-quest/actions/runs/51584121827/job/159433154116)
and [second](https://github.com/Vkrmx3/terraform-quest/actions/runs/51588002060/job/159446084562)
configured stand-ins each passed 29 cases after an offline repeat setup. Both observed
512,000,000 bytes with one OOM event, 256 tasks with one denial, and 60 throttled CPU
periods in separate production grades. Five real loopback plans passed per run. The
[full host regression](https://github.com/Vkrmx3/terraform-quest/actions/runs/51588002060/job/159446084154)
also passed. Docker on Actions does not verify GitHub's actual Codespace provisioning,
proxy, two-core performance or a player's experience.
