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

## Container permissions

The owner's original Codespace exposed cgroup v2 read-only. The same image failed at
`/sys/fs/cgroup/terraform-quest` with `Errno 30` in [stock Docker][stock]. Neither
`--cgroupns=private` alone nor adding `SYS_ADMIN` made the mount writable in the
[comparison][profiles]. Only the privileged profile did, and even there the container
root held processes and was not distributing controllers to its children.

[GitHub's dev container guide][github-dev] points to the [Dev Container specification][spec].
For an image, `privileged: true` requests Docker's `--privileged`, `capAdd` adds individual
capabilities and `runArgs` passes Docker options. We request privileged mode and
[`--cgroupns=private`][docker-run], not a host cgroup mount or Docker socket. The
[Codespaces limitations][support] exclude most host bind mounts, not those two settings.
This is **not** a guarantee of writable cgroups on GitHub's service. After updating an
existing Codespace, choose **Codespaces: Rebuild Container** to apply the configuration.

**Trust the whole container as you would its VM.** [Privileged Docker][privilege] grants
all capabilities and device access and relaxes confinement. A private cgroup namespace
does not undo that. [Each Codespace has its own disposable VM][security]; use a trusted
checkout without additional secrets, never a shared Docker host. Keep port 8765 private.

[stock]: https://github.com/Vkrmx3/terraform-quest/actions/runs/51577125548/job/159409794428
[profiles]: https://github.com/Vkrmx3/terraform-quest/actions/runs/51579550430/job/159417909259
[github-dev]: https://docs.github.com/en/codespaces/setting-up-your-project-for-codespaces/adding-a-dev-container-configuration/introduction-to-dev-containers
[spec]: https://containers.dev/implementors/json_reference/
[support]: https://containers.dev/supporting#codespaces-specific-limitations
[docker-run]: https://docs.docker.com/reference/cli/docker/container/run/
[privilege]: https://docs.docker.com/engine/containers/run/#runtime-privilege-and-linux-capabilities
[security]: https://docs.github.com/en/codespaces/reference/security-in-github-codespaces

## Privilege boundary

Both environments use `/usr/local/libexec/terraform-quest-cgroup`, a fixed root-owned
helper invoked by non-interactive sudo. It accepts no arguments, caller-chosen paths
or PIDs. On the host VM it never moves existing processes or changes root controllers.

In Docker the helper requires a single [namespace-rooted cgroup v2 mount][namespace],
a non-host domain and expected init and helper membership. To satisfy the kernel's
[top-down and no-internal-process rules][kernel], it checks the delegated controllers,
checks direct members against its own PID and cgroup namespaces and moves them into
`terraform-quest/session`. It enables CPU, memory and PID control at the now-empty
**container** root and in `terraform-quest`, then reuses the initialized hierarchy.
The session group is a sibling of grade groups; the desktop, terminal and server are
not part of a grade. No host remount, sudoers edit or host PID selection is involved.

[namespace]: https://man7.org/linux/man-pages/man7/cgroup_namespaces.7.html
[kernel]: https://docs.kernel.org/admin-guide/cgroup-v2.html

For each grade the helper creates a fresh leaf beneath `/sys/fs/cgroup/terraform-quest`,
verifies the controls and moves only its own new child into the leaf.
The child drops supplementary groups and all root UIDs/GIDs, sets
`no_new_privs`, and **only then** reads the worker launch request. The unprivileged supervisor
verifies the limits independently before releasing it. The worker verifies its own membership
before reading the submission. A read-only mount, missing controller, unavailable guardian or
failed readback stops both `tools/tasks.sh setup` and `tools/tasks.sh serve` with a diagnostic
and a nonzero exit. The latter refuses to start the server.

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
ordinary interpreter startup under a tiny memory ceiling. In the CI container without
systemd, a temporary sibling cgroup uses the same tiny budgets and kernel events.
Neither is production-scale evidence. Reference grades and the sleeping 60-second
deadline test are separate as well.

**Private preview.** The browser loads assets and uses relative `/v1` URLs on the same HTTPS
origin. For a forwarded Host, the checker accepts only the configured Codespace name, port
8765 and exact forwarding domain, with `CODESPACES=true`. An `Origin`, when present, must
match that exact HTTPS origin; a normal same-origin GET can omit it. Loopback behavior is
unchanged. No wildcard, forwarded-header trust or CORS is added. Leave the static page's
"once it launches" wording in place until an owner has tried a real Codespace.
