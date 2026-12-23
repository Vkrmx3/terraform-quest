# W3a handoff: blocked at the eight-process limit

**Decision needed; W3a is not complete.** The two Linux mechanisms in step 2 count threads, not the processes counted by the Windows Job Object. Setting `pids.max=8` would prevent an ordinary AWS-backed plan from running. The proposed fallback cannot enforce the hard aggregate memory limit either. I stopped at the explicit step-2 gate before changing the runner, toolchain, CI, or user-facing routes. Linux grading remains disabled.

**Revisions:** W2 executable baseline `4cae0c8d34f11f17284e48b1768bba969e54fc49`; unchanged executable tree checked at `7af42e58bafa050fb900a98a9d27efa37d4c4773` (Claude's assignment and W2 verdict); [decision log](../docs/DECISIONS.md#w3a-keep-linux-grading-disabled) at `ebe5f0e2ca48f508d0fedc0d5e4dc6ba37379477`. No push, repository creation, Actions dispatch, Codespace, or deployment.

## Why a normal answer would not grade

The [kernel's cgroup v2 PID documentation](https://docs.kernel.org/admin-guide/cgroup-v2.html#pid) defines the charged unit as a thread ID. A Python worker remains alive in `validator.worker.terraform_step` while waiting for Terraform. [Terraform runs its AWS provider as a separate process and talks to it over RPC](https://developer.hashicorp.com/terraform/plugin/how-terraform-works#terraform-plugins). All three belong inside the same grade budget.

| Concurrent program | Minimum Linux tasks during a provider-backed plan | Basis |
|---|---:|---|
| Python grade worker | 1 | Waits for the subprocess to return before it reads the result and runs the next stage. |
| Terraform 1.9.8 | 4 | An ordinary Go execution thread, the runtime system monitor, a locked OS-signal-mask thread, and the runtime's template thread. |
| hashicorp/aws 3.76.1 | 4 | The normal plugin server also registers for interrupts and needs the same four kinds of OS thread. |
| **Minimum** | **9** | Just **three processes**. This excludes the API, outer supervisor, and any extra threads for RPC, I/O or garbage collection. |

This is a **source-derived lower bound, not a Linux measurement**. `GOMAXPROCS=1` limits simultaneous execution of user Go code, not the number of live OS threads. A controller rejecting the ninth task is enforcing its setting correctly; the valid player answer never gets a working provider. Merely reading back `pids.max=8` or running a one-thread startup probe would not establish a usable checker.

Sources checked via public HTTPS, at the upstream release tags:

- Terraform's [Go version](https://github.com/hashicorp/terraform/blob/v1.9.8/.go-version), [command initialization and `makeShutdownCh`](https://github.com/hashicorp/terraform/blob/v1.9.8/commands.go#L455-L464), and [Unix SIGINT/SIGTERM selection](https://github.com/hashicorp/terraform/blob/v1.9.8/signal_unix.go).
- The AWS provider's [Go version](https://github.com/hashicorp/terraform-provider-aws/blob/v3.76.1/.go-version), [normal `plugin.Serve` entry](https://github.com/hashicorp/terraform-provider-aws/blob/v3.76.1/main.go), and [module versions](https://github.com/hashicorp/terraform-provider-aws/blob/v3.76.1/go.mod). [SDK v2.10.1](https://github.com/hashicorp/terraform-plugin-sdk/blob/v2.10.1/plugin/serve.go#L71-L147) passes the nil test config to [go-plugin v1.4.1](https://github.com/hashicorp/go-plugin/blob/v1.4.1/server.go#L426-L436), which enables `os.Interrupt` in normal operation.
- In both [Go 1.22.7](https://github.com/golang/go/blob/go1.22.7/src/runtime/signal_unix.go#L1010-L1045) and [Go 1.19.3](https://github.com/golang/go/blob/go1.19.3/src/runtime/signal_unix.go#L967-L1003), enabling a notify signal starts the dedicated mask thread and locks it. In the corresponding scheduler sources ([1.22.7](https://github.com/golang/go/blob/go1.22.7/src/runtime/proc.go), [1.19.3](https://github.com/golang/go/blob/go1.19.3/src/runtime/proc.go)), `runtime.main` starts `sysmon`; `LockOSThread` ensures `startTemplateThread` has started another dedicated thread. Neither background thread runs the ordinary application goroutines. The signal thread remains locked; an idle ordinary thread parks, not exits.

The fallback is not equivalent. [`RLIMIT_NPROC`](https://man7.org/linux/man-pages/man2/getrlimit.2.html) counts Linux threads for the **real UID**, not this grade's process tree, and does not apply to UID 0 or certain capabilities. Polling group RSS measures consumption **after** allocation and can miss peaks between samples; it cannot guarantee 512,000,000 bytes. `RLIMIT_CPU` limits per-process CPU time, not aggregate CPU throughput. No `RLIMIT_AS`, sampled approximation, higher task budget, or exclusion of the Python worker was substituted.

## Checks on this Windows host

Commands ran in the repository root, without elevation. These are new observations, not results carried over from W2.

| Command | Result |
|---|---|
| `git diff --exit-code 4cae0c8d34f11f17284e48b1768bba969e54fc49 7af42e58bafa050fb900a98a9d27efa37d4c4773 -- ':(glob)validator/*.py'` | Exit 0, no output. **The entire requested validator diff is empty.** There are no changed lines to justify. `validator`, `tools`, `web`, `levels` and `.github` also had no tracked differences across these revisions. |
| `.\.tools\python\python.exe -m tools.compare_ch1_api 4cae0c8d34f11f17284e48b1768bba969e54fc49 7af42e58bafa050fb900a98a9d27efa37d4c4773 --trials` | `530 identical requests and byte-identical HTTP status/body pairs.` Deterministic fixtures; no Terraform timings are compared. |
| `.\.tools\python\python.exe -m pytest -q -s 'validator\tests\test_levels.py::test_submission[L01-positive-reference]'` | `L01 solution: checks/pass; 6.75 s; peak job 187719680 bytes` / `1 passed in 11.58s`. This was the only real grade for this blocked handoff. No `terraform apply`. |
| `git diff --check -- docs\DECISIONS.md` | Exit 0, no output. |

The existing refusal branch was exercised with this inline check, not by pretending to run a Linux kernel:

```powershell
@'
from types import SimpleNamespace
from unittest.mock import patch
from validator import sandbox
with patch.object(sandbox, 'sys', SimpleNamespace(platform='linux')), patch.object(sandbox, 'workspace', side_effect=AssertionError('worker reached')) as work:
    result = sandbox.run_worker({'probe': True})
    assert result['passed'] is False and result['stages'][-1]['status'] == 'error'
    work.assert_not_called()
    print(result, '; no workspace or subprocess')
'@ | .\.tools\python\python.exe -
```

Exit 0: `{'passed': False, 'stages': [{'name': 'sandbox', 'status': 'error', 'message': 'A Windows Job Object is required. See README.md.'}]} ; no workspace or subprocess`.

Existing bundle measurements, **not fresh builds**:

```powershell
.\.tools\python\python.exe -c "import gzip,pathlib; [(lambda rows: print(name, len(rows), sum(map(len,rows)), sum(len(gzip.compress(data, compresslevel=9, mtime=0)) for data in rows)))([p.read_bytes() for p in (pathlib.Path('web') / name).rglob('*') if p.is_file()]) for name in ('dist','dist-static')]"
```

`dist 6 372142 124368` and `dist-static 7 372832 124814` (files, raw bytes, gzipped bytes). Both match [W2](../docs/measurements/W2/bundle-sizes.csv) and remain under the 350,000-byte gzipped budget. No UI change or new frames.

**Unrun gates:** `tools\tasks.cmd setup`, `lint`, `test`, `test --all`, `web-build`, and `web-test` were not rerun past the stop condition. There are no W3a fast/full suite times or all-grades result. No `linux_only` tests were added, run or counted as passed; the targeted Windows pytest invocation reported no skips. For comparison only, [W2's own report](report-W2.md) records 132.06 s fast and 786.32 s full on the unchanged executable tree.

## Linux verification matrix

| Behavior or artifact | Status | What this handoff establishes |
|---|---|---|
| Kernel accounting units and pinned programs' signal paths | verified | Documentation/source inspection only; no observed Linux count or enforcement. |
| Existing non-Windows refusal before workspace/worker launch | unit-tested here with fakes | Only the platform selector was faked; no POSIX supervisor exists. |
| Writable cgroup delegation; memory, PID and CPU enforcement on CI or Codespaces | not verifiable here | No Linux host used. The unit mismatch blocks the requested usable configuration even if delegation is available. |
| 60 s deadline, group cleanup after timeout/parent death, peak accounting | not verifiable here | No new runner or fake-backed supervisor tests shipped. |
| Scrubbed environment, private temp directory and cleanup, filesystem/network isolation | not verifiable here | No POSIX launch, namespace or OS-level isolation claim. The existing 100,000-byte admission rule was not changed. |
| Linux execution of the pinned tools, offline mirror `init` and POSIX tasks | not verifiable here | No Linux execution. Archive digests and signatures could be checked on Windows but were not attempted after the stop gate. |
| Codespace Host/Origin checks, private port, devcontainer and actual two-core play | not verifiable here | Not implemented or opened. Existing loopback behavior unchanged. |
| Linux push/PR and manual full CI | not verifiable here | No workflow edits or run. `LICENSE`, README changes and `docs\LINUX.md` were also deferred at the stop gate. |

**Reviewer action now:** issue a revised assignment for an enforceable per-grade process-accounting design, or keep Linux grading unavailable. An owner-authorized Linux measurement should record both processes and threads for a known-good reference, as well as a capability probe; it cannot turn sampled limits into hard ones. No numeric or scope change is assumed.

**Owner actions only if W3b is later approved:** confirm employer/publication clearance and the MIT licence/holder; confirm the destination URL (local `origin` already names `https://github.com/Vkrmx3/terraform-quest`; do not create a duplicate; create an empty public repo only if the owner chooses a different destination); explicitly decide whether this host may push. Linux CI and a private Codespace still need separate real verification. No GitHub account was accessed for this handoff.
