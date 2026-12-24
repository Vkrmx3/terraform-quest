# Linux checker

The checker is for one player, not a public grading service. It runs offline Terraform plans,
never applies them, and keeps the same HCL allowlist, provider configuration, 100,000-byte
submission limit and API as Windows. Cgroups bound resources; they are not a filesystem sandbox
or a firewall.

| Behavior | Evidence |
|---|---|
| Refuse an unverified leaf before releasing the worker; on failure or parent disconnect close the guardian lifeline | unit-tested with fakes |
| Poll at 25 ms for excess processes, kernel task denials and OOM events; stop on the 60-second deadline | unit-tested with fakes |
| No inherited player AWS, Terraform, proxy, GitHub or loader settings; private profile, temp and CLI config | unit-tested with fakes |
| Linux setup, root-owned guardian, fixed controls, reference grades using the offline mirror, wall deadline, cleanup after parent death, and web build | [verified in CI](https://github.com/Vkrmx3/terraform-quest/actions/runs/51535241159/job/159270840430) |
| Exact forwarded Host and same-origin requests, with missing flags and look-alikes rejected by the test client | [verified in CI](https://github.com/Vkrmx3/terraform-quest/actions/runs/51535241159/job/159270840430) |
| Production memory: touching pages in a mapping one byte larger than the cap triggers a cgroup OOM and a memory `LimitError`; the leaf is removed | [verified in CI][limits-ci] |
| Production tasks: one process starts parked threads; the kernel reports a denial at 256 tasks, the supervisor raises a task `LimitError`, and the leaf is removed | [verified in CI][limits-ci] |
| Production CPU: two runnable processes for six seconds produce positive throttling events and time; `usage_usec` is at most 1.3 times elapsed microseconds, and the leaf is removed | [verified in CI][limits-ci] |
| Container setup and privilege boundary, preview's Host/Origin, real two-core latency and player experience | not verified (needs a real Codespace) |

[limits-ci]: https://github.com/Vkrmx3/terraform-quest/actions/runs/51549923812/job/159319187465

`tools/tasks.sh setup` uses system Python 3.12 to create `.tools/linux-python`. Tool archives
and Python/npm packages are pinned; Terraform 1.9.8 uses the unpacked AWS 3.76.1
`linux_amd64` mirror with a matching read-only lock. Setup is the only time downloads or
installation happen. Start with `tools/tasks.sh serve`. Developer gates are `lint`, `test`,
`test --all` and `web-build`.

**Privilege boundary.** CI and Codespaces use the same fixed, root-owned helper, installed at
`/usr/local/libexec/terraform-quest-cgroup`. There is no password prompt, root application
server, sudoers modification, shell command input, arbitrary target PID or privileged
container setting. The helper creates only a new leaf beneath `/sys/fs/cgroup/terraform-quest`.
It enables controllers only in that subtree, verifies the values, and moves only its own new
child into the leaf. The child drops supplementary groups and all root UIDs/GIDs, sets
`no_new_privs`, and **only then** reads the worker launch request. The unprivileged supervisor
verifies the limits independently before releasing it. The worker verifies its own membership
before reading the submission. A read-only mount, missing controller, unavailable guardian or
failed readback disables grading; `sudo` cannot make a read-only container mount writable.

Each grade has `memory.max=512000000`, `memory.swap.max=0`, `memory.oom.group=1`,
`cpu.max=100000 100000` and `pids.max=256`. **Eight processes is a sampled limit, not a
kernel-hard limit.** The supervisor counts distinct `cgroup.procs` entries every 25 ms while
scheduled. A ninth observed process ends the grade. Threads count against the separate hard
256-task ceiling. Memory peak comes from `memory.peak`; task peak from `pids.peak` when
available, otherwise sampled `pids.current`. Process peak is sampled. The guardian watches the
supervisor pipe, its own independent deadline and its child's pidfd. It kills the entire leaf,
waits for it to empty and removes it. No RSS polling or `RLIMIT_AS` fallback.

The three production tests use the same `run_limited` path as a real grade. Each runs in a
fresh leaf with a 15-second supervisor deadline, on a GitHub-hosted Linux VM with at least
2 GiB available. They are skipped on Windows. The CPU test reads `cpu.stat` inside the leaf
before cleanup; the memory and task tests require the kernel event, not just a worker exit.
The last district step in the public CI job retains the reference peaks and appends a separate
`production` section: `memory=peak_bytes/oom_events`, `tasks=peak_tasks/denials`, and
`cpu=usage_usec/wall_usec/nr_throttled/throttled_usec`.

The small disposable systemd units are separate kernel probes: one denied task and an
ordinary interpreter startup under a tiny memory ceiling. They are not production-scale
evidence. The reference grades and the sleeping 60-second deadline test are separate as well.

**Private preview.** The browser loads assets and uses relative `/v1` URLs on the same HTTPS
origin. For a forwarded Host, the checker accepts only the configured Codespace name, port
8765 and exact forwarding domain, with `CODESPACES=true`. An `Origin`, when present, must
match that exact HTTPS origin; a normal same-origin GET can omit it. Loopback behavior is
unchanged. No wildcard, forwarded-header trust or CORS is added. Leave the static page's
"once it launches" wording in place until an owner has tried a real Codespace.
