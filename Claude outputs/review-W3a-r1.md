# Review of W3a-r1: ACCEPTED, with one gap handed to W3a-r2

What I did myself (not from the report): read `posixjob.py`, `tools/quest_cgroup.py` (the sudo helper), the Host-guard diff in `api.py`, `linux.yml`, `devcontainer.json`, `tasks.sh`, `versions.toml`, `LICENSE`, `README.md`, `docs/LINUX.md`, `test_linux_integration.py` and the validator diff; read the run and job data through the public GitHub API; confirmed `actions/checkout` v4.2.2 resolves to `11bd71901bbe5b1630ceea73d27597364c9af683` (only one action is used, so only one checked; the API copy I got was a stored copy dated 2026-11-24, which is fine for an old tag); confirmed with a refs listing that `linux-codespaces` is at `0a6945eebefae984d9dde05d81a0ee3433592c1c`, `main` and `archive/windows-godot` still at `cd5b202...`, `web-game` at `39d04ab...`. A different, cached branches page was stale (06:51 UTC) and I did not rely on it.

Passed:
- Limits: 60 s, 512,000,000, swap 0, oom.group 1, cpu.max one CPU, pids.max 256 (not changed; observed peaks 3 processes, 13 tasks, 170 MB), eight processes sampled every 25 ms via `cgroup.procs`, documented as sampled. Readback of every control, refuse to grade otherwise, no RLIMIT_AS, no RSS cap.
- Helper: no arguments, no shell, fixed parent, root-only install, drops groups and uids, no_new_privs before reading the request, migrates only its own child, kills and removes the leaf, ends when the parent pipe closes. Directory ownership check in `tasks.sh` before install.
- Host guard: exact Codespace name, port and domain only when `CODESPACES=true`, duplicate Host rejected, Origin absent or exact, loopback unchanged.
- Workflow: `contents: read`, no secrets, branch push trigger only, checkout pinned by full SHA, `persist-credentials: false`, full gate only with `[full-gate]` in the head commit message, skipped-test guard. Devcontainer: no secrets, port 8765, preview. LICENSE is MIT. README uses the real URL and cites quota facts. Static-page wording unchanged and the doc says why.
- CI: Linux fast, Linux full, and Windows full all succeeded on `0a6945e`; every `District N peaks` step succeeded; the Linux-only gate fails if anything is skipped. My own credential grep over the staged files found only the four approved files.
- Windows: `/v1` comparison is the agent's claim (530 identical); no Windows file in `winjob.py`, `winfiles.py`, `safety.py` changed. The local Windows full run crashed for lack of memory and is not counted; the hosted Windows full run (292 s) is.

Gap (W3a-r2): no fork flood, memory hog or busy-loop was run in the production leaf. The agent said so plainly. Hosted-VM caution was not needed because the leaf itself caps the damage; I asked for the three tests. The deadline test (a sleeper killed at 60 s) did run.

Not verified by anyone: a real Codespace (read-only cgroup mount, passwordless sudo, forwarded Host and Origin in the preview, two-core timings), a human playthrough.
