# W3a-r1: Linux checker, hosted CI and Codespaces handoff

**Linux fast, all 25 Linux-only tests, the explicit `[full-gate]` and hosted Windows CI passed.** The bounded safety-test substitution and a real Codespace remain for reviewer/owner verification. Only [`linux-codespaces`](https://github.com/Vkrmx3/terraform-quest/tree/linux-codespaces) was pushed. Tested feature tip: `0a6945eebefae984d9dde05d81a0ee3433592c1c`. Remote `main` and `archive/windows-godot` stayed at `cd5b20223dfc6057c4cfb9d39a1640758525a307`, `web-game` stayed at `39d04abaf454574665aae7385cbd2f8c3e777096`, and no tags changed. No force, settings, default-branch change, Codespace, release, or deployment.

## What changed

Linux amd64 now runs the same worker and offline Terraform stages through a verified, per-grade cgroup v2. Both CI and the proposed Codespace route use the installed root-owned helper, **not** direct delegation to the player. A private Codespace may still have a read-only cgroup mount even with `sudo`: grading must refuse with the reason. There was no privileged container, no sudoers edit, and no global controller enable. The Windows Job Object, HCL policy, byte budget, content, web save v4 and static-mode wording were not changed.

`tools/tasks.sh` provides setup, lint, fast/full tests, web build and loopback serve. The full mirror, Windows/Linux dependency lock, Linux workflow, private preview config, MIT license, README and `docs/LINUX.md` are on the feature branch. `README.md` uses GitHub's documented branch deep link and cites the billing/idle-time sources. The preview accepts only the configured Codespace Host with the matching HTTPS Origin, if present; no wildcard, CORS or trusted proxy headers. In a real Codespace the owner still needs to confirm the forwarded Host, preview, same-origin POST and runtime.

## GitHub-hosted CI

Anonymous REST observations; the named step durations below are GitHub timestamps, not inferred pytest times. The initial full job was deliberately skipped without `[full-gate]`. A node-runtime deprecation warning for the verified checkout action is not a failing test. The initial run printed per-reference data and a step summary, but the job-log endpoint returned HTTP 403 without login and the aggregate notice was not in public annotations. The follow-up exposes only fixture names and numeric peaks through normal public step names and refuses a skipped Linux-only gate. No credentials were used for observation or to retrieve logs.

| Commit | Workflow run | Job (attempt) | Job conclusion | First failed step |
|---|---|---|---|---|
| `6c542b6` | [Linux checker](https://github.com/Vkrmx3/terraform-quest/actions/runs/51535241159) (success) | [fast](https://github.com/Vkrmx3/terraform-quest/actions/runs/51535241159/job/159270840430) (1) | success | - |
| `6c542b6` | [Linux checker](https://github.com/Vkrmx3/terraform-quest/actions/runs/51535241159) (success) | [full](https://github.com/Vkrmx3/terraform-quest/actions/runs/51535241159/job/159270842908) (1) | skipped | - |
| `6c542b6` | [Windows checker and web](https://github.com/Vkrmx3/terraform-quest/actions/runs/51535241148) (success) | [check](https://github.com/Vkrmx3/terraform-quest/actions/runs/51535241148/job/159270840357) (1) | success | - |
| `0a6945e` | [Linux checker](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066) (success) | [fast](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066/job/159279014945) (1) | success | - |
| `0a6945e` | [Linux checker](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066) (success) | [full](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066/job/159279015336) (1) | success | - |
| `0a6945e` | [Windows checker and web](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749008) (success) | [check](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749008/job/159279014503) (1) | success | - |

| Final hosted command | Result | Step wall time |
|---|---|---:|
| `tools/tasks.sh setup` | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066/job/159279014945) | 37 s |
| `tools/tasks.sh lint` | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066/job/159279014945) | 3 s |
| `tools/tasks.sh test` | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066/job/159279014945) | 11 s |
| `.tools/linux-python/bin/python -m pytest -q -s -m linux_only --maxfail=1 --junitxml="$RUNNER_TEMP/quest-linux.xml"` | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066/job/159279014945) | 109 s |
| `tools/tasks.sh web-build` | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066/job/159279014945) | 3 s |
| `tools/tasks.sh setup (second time, same installation)` | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066/job/159279015336) | 15 s |
| `tools/tasks.sh test --all` | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066/job/159279015336) | 226 s |
| `tools\tasks.cmd test --all` | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749008/job/159279014503) | 292 s |
| `tools\tasks.cmd lint` | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749008/job/159279014503) | 7 s |
| `tools\tasks.cmd web-test` | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749008/job/159279014503) | 163 s |

## Linux peak usage

One measurement per fresh real reference grade at the final measured CI gate, including all five trials. Process count is sampled, not an exact instantaneous high-water mark; tasks come from the kernel `pids.peak` when available (otherwise sampled `pids.current`); memory is the kernel `memory.peak`. These are hosted-runner readings, not a two-core player timing or worst-case guarantees.

| District | Reference | Peak processes | Peak tasks | Peak memory (bytes) |
|---:|---|---:|---:|---:|
| 1 | `L01` | 3 | 12 | 169,517,056 |
| 1 | `L02` | 3 | 12 | 170,475,520 |
| 1 | `L02-trial` | 3 | 13 | 162,447,360 |
| 1 | `B01` | 3 | 12 | 156,114,944 |
| 2 | `L03` | 3 | 11 | 164,360,192 |
| 2 | `L03-trial` | 3 | 12 | 164,954,112 |
| 2 | `L04` | 3 | 12 | 160,182,272 |
| 2 | `B02` | 3 | 12 | 163,160,064 |
| 3 | `L05` | 3 | 11 | 170,262,528 |
| 3 | `L06` | 3 | 11 | 166,297,600 |
| 3 | `L06-trial` | 3 | 12 | 166,842,368 |
| 3 | `B03` | 3 | 12 | 162,070,528 |
| 4 | `L07` | 3 | 13 | 163,311,616 |
| 4 | `L07-trial` | 3 | 12 | 170,188,800 |
| 4 | `L08` | 3 | 12 | 116,928,512 |
| 4 | `B04` | 3 | 11 | 161,222,656 |
| 5 | `L09` | 3 | 12 | 153,554,944 |
| 5 | `L09-trial` | 3 | 12 | 161,046,528 |
| 5 | `L10` | 3 | 11 | 155,983,872 |
| 5 | `B05` | 3 | 11 | 164,421,632 |

Observed maxima across these 20 grades: 3 processes, 13 tasks, 170,475,520 bytes. Source: [measured job](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749066/job/159279014945), five public `District … peaks` step names in process/task/byte order.

The configured hard ceiling remained **256 tasks**. The separately enforced eight-process rule samples distinct `cgroup.procs` entries every 25 ms while scheduled. CPU is `100000 100000`, memory is **512,000,000 bytes**, swap is **0**, group OOM is **1**, wall time is **60 s**, and submitted names plus UTF-8 bytes remain capped at **100,000**. There is no RSS substitute, `RLIMIT_AS`, network backend or raised production limit.

**Boundary-test distinction:** I did not write or run a fork bomb, consume the production memory budget to provoke OOM, or spin a CPU for a minute. The production leaf is read back before launch and normal grades run inside it. The bounded integration alternatives are one ordinary additional task in a one-task disposable test unit, ordinary Python startup in a separately capped 1 MiB test unit, and a sleeping worker at the actual 60 s deadline. Neither small unit changes the production settings. Fakes inject a ninth process, kernel OOM and task-denial events, a deadline, parent pipe closure, refused verification, and cleanup. The lifecycle test also terminates only its own supervisor and checks that its leaf disappears. The literal production-scale stress scenarios are **not verified**; the reviewer should decide whether the bounded evidence satisfies the gate.

## Windows and compatibility

| Command | Result |
|---|---|
| `tools\tasks.cmd test` | `265 passed, 25 skipped, 76 deselected in 180.94s`; wall 186.68 s on the local Windows host. |
| `tools\tasks.cmd test --all` | The [hosted Windows full suite](https://github.com/Vkrmx3/terraform-quest/actions/runs/51537749008/job/159279014503) passed in **292 s** on `0a6945e`. The local native process crashed before producing a pytest result; a retry was withheld with only 457 MiB free. No local full pass is claimed. |
| `tools\tasks.cmd lint` | Local exit 0 in 42.98 s; `All checks passed!`, `45 files already formatted`. Hosted Windows lint also reported separately above. |
| `.\.tools\python\python.exe -m tools.compare_ch1_api 7af42e58bafa050fb900a98a9d27efa37d4c4773 0a6945eebefae984d9dde05d81a0ee3433592c1c --trials` | `530 identical requests and byte-identical HTTP status/body pairs.` This fixed-input comparison stabilizes receipts and grader results; actual Terraform results are covered by the real-grade suites. |
| `.\.tools\python\python.exe -m pytest -q validator\tests\test_posix_runner.py validator\tests\test_linux_integration.py` | `8 passed, 25 skipped in 1.65s` on Windows. The skipped tests are below. |
| `.\.tools\python\python.exe -m validator.sandbox` | `Windows job limits verified.` |

Two local command failures are not CI failures: an initial diagnostic PowerShell wrapper splatted a scalar (`tasks.py` rejected task `t`); the corrected argument array ran the fast suite. The first corrected local full invocation exited after 10.15 s before pytest printed anything. Windows Event ID 1000 identified the project's Python, `ntdll.dll`, exception `0xc000070a`. A subsequent memory snapshot showed 227 MiB available; this is **not proof** of the crash cause. No unrelated process was inspected for credentials, stopped, or modified to make room.

**Every Windows skip** is `validator\tests\test_linux_integration.py`: `test_real_reference_with_peak_usage` for `L01`, `L02`, `L02-trial`, `L03`, `L03-trial`, `L04`, `L05`, `L06`, `L06-trial`, `L07`, `L07-trial`, `L08`, `L09`, `L09-trial`, `L10`, `B01`, `B02`, `B03`, `B04`, `B05`; `test_limit_readback_private_worker_and_cleanup`; `test_default_deadline_stops_a_passive_worker_at_sixty_seconds`; `test_supervisor_death_removes_only_its_grade`; and `test_kernel_enforcement_with_small_disposable_service[task]` and `[memory]`. On Linux, the Windows-importing `test_windows_runner.py`, `test_toolchain.py`, and `test_scale.py` are not collected. The Windows Node ZIP/held-executable test is also Windows-specific. This is not a claim that every OS-specific unit test ran on both platforms. Generic fixture regressions still include every district on Linux. No existing Windows assertion was removed; the CLI-timeout test now reads the same 60 s value through the runner selector.

## Toolchain verification and publication

| Linux amd64 release | Official archive SHA-256 | Verification on this Windows host |
|---|---|---|
| Terraform 1.9.8 | `186e0145f5e5f2eb97cbd785bc78f21bae4ef15119349f6ad4fa535b83b10df8` | `terraform_1.9.8_SHA256SUMS.72D7468F.sig` verified by GnuPG `gpgv` with the official HashiCorp public key. |
| AWS provider 3.76.1 | `5cdac7afea68bbd89d3bdb345d99470226482eff41f375f220fe338d2e5808da` | Signed manifest verified with the provider registry's key. Verified the actual ZIP bytes and calculated the unpacked `h1:5WSHHV9CgBvZ0rDDDxLnNHsjDfm4knb7ihJ2AIGB58A=`. Added both Linux hashes to the mirror lock, retaining both Windows hashes. |
| TFLint 0.59.1 | `6108d84282292f11d793dc8038ce08fbc629dcd25324d6f13c63d8100b52e01f` | Obtained `checksums.txt`, the release certificate and detached signature; checked all three against the official GitHub release asset digests. OpenSSL returned `Verified OK` against the release certificate, whose SAN identified `terraform-linters/tflint`'s `release.yml@refs/tags/v0.59.1`. This was **not** an independent Fulcio chain or Rekor inclusion verification. |
| Node 24.24.0 (`linux-x64.tar.xz`) | `e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17` | Verified `SHASUMS256.txt.sig` against the official `nodejs/release-keys` keyring. |

HashiCorp signature subkey `374EC75B485913604A831CC7C820C6D5CD27AB87`, primary `C874011F0AB405110D02105534365D9472D7468F`; Node signature `5BE8A3F6C8A5C01D106C0AD820B1A390B168D356`. No signing keys were imported into the developer's key store. For Python, `uv lock --python .\.tools\python\python.exe --no-python-downloads --cache-dir .\.tools\uv-cache --default-index https://pypi.org/simple` preserved all **33** existing package versions and every Windows wheel hash and included a Linux-compatible wheel for each. The Windows launcher still pins Python 3.12.12. The only Linux workflow action, [`actions/checkout` v4.2.2](https://api.github.com/repos/actions/checkout/git/ref/tags/v4.2.2), was verified directly at `11bd71901bbe5b1630ceea73d27597364c9af683`. Contents read-only, no saved checkout credential, no secret inputs, no self-hosted runner or PR event.

Before each push the G1-r3 scanner rechecked **all commits and complete snapshots from `origin/main` through the candidate**, a superset of each outgoing delta, plus the clean working tree. Only the approved example pair at the four previously approved path/blob combinations and the previously classified non-credential matches remained. No extra exceptions. Each `git push --atomic --no-follow-tags --recurse-submodules=no origin refs/heads/linux-codespaces:refs/heads/linux-codespaces` used a guard for the exact old and new SHA; a fresh advertisement verified every other ref unchanged. No force or deletion.

| Candidate | Commits scanned | Distinct blobs | Working files | Result |
|---|---:|---:|---:|---|
| `6c542b6` | 41 | 605 | 546 | clear |
| `0a6945e` | 42 | 610 | 546 | clear |

## Validator diff and rationale

`git diff --no-color --no-ext-diff 7af42e58bafa050fb900a98a9d27efa37d4c4773 0a6945eebefae984d9dde05d81a0ee3433592c1c -- ':(top,glob)validator/*.py'` is reproduced below. It excludes tests and includes all eight changed top-level modules. The helper is `tools\quest_cgroup.py`, outside that path. `validator\winjob.py`, `validator\winfiles.py`, `validator\safety.py`, the level checks and the Windows workflow have no diff.

| File and resulting logical lines | Why those additions, removals or replacements are necessary |
|---|---|
| `__main__.py` 12, 21-22 | Dispatch server/CLI on Linux as well as Windows; adjust only the unsupported-OS diagnostic. |
| `api.py` 5, 7, 146-162, 165-170 | Environment and regex imports support the gated, exact DNS name. Validate the Codespace flag/name/domain, label and total lengths; outside that environment there is no alternate host. Inspect Host multiplicity, retain loopback, and require an absent or exact HTTPS Origin on the forwarded Host. The old 400 JSON is retained. Ambiguous duplicate Host headers are rejected. |
| `api.py` 470, 481 | Get the unchanged shutdown grace from the selected runner, not an unconditional Windows import. |
| `inputs.py` 2, 55-58 | Platform switch only for directory admission. Existing name, UTF-8 and size policies are shared unchanged. |
| `posixfiles.py` 1-9, 10-19, 20-50, 51-56 | Import descriptor/stat primitives and existing policy; reject parent traversal, open directories without following symbolic links and register closes; walk only permitted module paths, verify file identity/type/link count, charge names and bounded bytes, and decode UTF-8. Recheck the common submission rules before returning. |
| `posixjob.py` 1-28, 29-59 | Declare the fixed resource contract, installed helper and error type. Restrict leaf names, read back each non-writable control and whole-leaf kill, verify non-root work in the expected leaf, and expose its peak memory. |
| `posixjob.py` 60-72, 73-95 | Read cgroup process/task, memory-peak and enforcement counters; count distinct processes. Preserve individual maxima, reject OOM, ninth process, denied task or expired deadline even on the last sample, otherwise wait at most 25 ms. |
| `posixjob.py` 96-151 | Start only the fixed noninteractive helper with an empty inherited environment apart from fixed PATH/locale. Wait for a bounded control reply, verify controls and readable counters before sending argv/cwd/environment to the unprivileged bootstrap, then supervise. Close the parent lifeline and require the helper to finish cleaning up; no arbitrary-PID kill. |
| `runner.py` 1-11 | Lazy platform dispatch keeps `_winapi` off Linux; unsupported platforms do not acquire a runner. |
| `sandbox.py` 13, 17-18, 28-31, 53-56 | Import the selector, select the executable suffix and private Linux temp root, and preserve the original Windows-local path checks. |
| `sandbox.py` 75-107, former return at 110 | Replace the unconditional `_winapi` import and Windows-only mirror suffix with a verified per-platform provider path; keep the Windows junction and add a Linux symlink. Factor out the environment construction so platform-only PATH/temp settings precede the same private profile, fake credentials and offline flags. |
| `sandbox.py` 153-156, 174, 178, 182, 184, 190, 202-203 | Dispatch the worker/timeout and error type through the backend; label Windows errors as before and Linux errors honestly. Only interpolate peak statistics when actually available after startup. |
| `worker.py` 1, 10, 12, 45-47, 182, 190-196 | Make the module description platform-neutral, use the backend for per-command peak accounting and verify membership before reading input. Only the positive Linux probe wording is new. No Terraform stage or check changed. |

```diff
diff --git a/validator/__main__.py b/validator/__main__.py
index 983959d..a07bc60 100644
--- a/validator/__main__.py
+++ b/validator/__main__.py
@@ -9,7 +9,7 @@ from .sandbox import failure, submit
 
 
 def main() -> int:
-    if sys.platform == "win32" and len(sys.argv) == 1:
+    if sys.platform in {"win32", "linux"} and len(sys.argv) == 1:
         from .api import serve
 
         serve()
@@ -18,8 +18,8 @@ def main() -> int:
     parser.add_argument("level", help="Level ID, for example L01")
     parser.add_argument("directory", type=Path, help="Directory containing the submission files")
     args = parser.parse_args()
-    if sys.platform != "win32":
-        parser.exit(2, "Run the validator on x64 Windows.\n")
+    if sys.platform not in {"win32", "linux"}:
+        parser.exit(2, "Run the validator on x64 Windows or supported Linux.\n")
     try:
         spec = find_level(args.level)
     except ValueError as exc:
diff --git a/validator/api.py b/validator/api.py
index 50cd010..b6a656b 100644
--- a/validator/api.py
+++ b/validator/api.py
@@ -2,7 +2,9 @@
 
 import hmac
 import json
+import os
 import platform
+import re
 import secrets
 import tomllib
 from contextlib import asynccontextmanager, contextmanager
@@ -141,9 +143,31 @@ app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None
 mount_web(app)
 
 
+def forwarded_host():
+    if os.environ.get("CODESPACES") != "true":
+        return None
+    name = os.environ.get("CODESPACE_NAME", "")
+    domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "")
+    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
+    host = f"{name}-{PORT}.{domain}"
+    if (
+        re.fullmatch(label, name)
+        and len(f"{name}-{PORT}") <= 63
+        and len(host) <= 253
+        and re.fullmatch(rf"{label}(?:\.{label})+", domain)
+    ):
+        return host
+    return None
+
+
 @app.middleware("http")
 async def local_host(request: Request, call_next):
-    if request.headers.get("host", "").partition(":")[0].lower() not in {HOST, "localhost"}:
+    hosts = request.headers.getlist("host")
+    host = hosts[0].lower() if len(hosts) == 1 else ""
+    if host.partition(":")[0] not in {HOST, "localhost"} and (
+        host != forwarded_host()
+        or request.headers.getlist("origin") not in ([], [f"https://{host}"])
+    ):
         return JSONResponse({"code": "invalid_host", "message": "Use the loopback host."}, 400)
     return await call_next(request)
 
@@ -443,7 +467,7 @@ def job_slot():
 def local_server():
     import uvicorn
 
-    from .winjob import SECONDS
+    from .runner import backend
 
     return uvicorn.Server(
         uvicorn.Config(
@@ -454,7 +478,7 @@ def local_server():
             proxy_headers=False,
             ws="none",
             access_log=False,
-            timeout_graceful_shutdown=SECONDS + 5,
+            timeout_graceful_shutdown=backend().SECONDS + 5,
         )
     )
 
diff --git a/validator/inputs.py b/validator/inputs.py
index f00384d..49fae47 100644
--- a/validator/inputs.py
+++ b/validator/inputs.py
@@ -1,4 +1,5 @@
 import re
+import sys
 from pathlib import Path
 
 MAX_BYTES = 100_000
@@ -51,6 +52,9 @@ def check_files(files: dict[str, str], modules=False) -> None:
 
 
 def read_submission(directory: Path, modules=False) -> dict[str, str]:
-    from .winfiles import read_directory
+    if sys.platform == "linux":
+        from .posixfiles import read_directory
+    else:
+        from .winfiles import read_directory
 
     return read_directory(directory, modules)
diff --git a/validator/posixfiles.py b/validator/posixfiles.py
new file mode 100644
index 0000000..c6f37ab
--- /dev/null
+++ b/validator/posixfiles.py
@@ -0,0 +1,56 @@
+"""Read a bounded submission relative to directory handles without following links."""
+
+import os
+import stat
+from contextlib import ExitStack
+
+from .inputs import MAX_BYTES, MODULE_DIR, Rejected, check_files, check_name
+
+
+def read_directory(directory, modules=False):
+    directory = directory.absolute()
+    if ".." in directory.parts:
+        raise Rejected("Parent traversal is not a submission directory.")
+    files = {}
+    remaining = MAX_BYTES
+    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
+    with ExitStack() as stack:
+
+        def subdir(name, parent=None):
+            fd = os.open(name, flags, dir_fd=parent)
+            stack.callback(os.close, fd)
+            return fd
+
+        def visit(fd, prefix):
+            nonlocal remaining
+            for entry in os.listdir(fd):
+                name = prefix + entry
+                if modules and name in {"modules", MODULE_DIR}:
+                    visit(subdir(entry, fd), name + "/")
+                    continue
+                check_name(name, modules)
+                if prefix == "modules/":
+                    raise Rejected("Only the quest's bucket module directory is allowed.")
+                info = os.stat(entry, dir_fd=fd, follow_symlinks=False)
+                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
+                    raise Rejected(f"{name} must be a regular file without additional hard links.")
+                handle = os.open(entry, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
+                with os.fdopen(handle, "rb") as src:
+                    opened = os.fstat(handle)
+                    if not os.path.samestat(info, opened) or opened.st_nlink != 1:
+                        raise Rejected(f"{name} changed while opening a regular file.")
+                    remaining -= len(name)
+                    if opened.st_size > remaining:
+                        raise Rejected(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
+                    data = src.read(remaining + 1)
+                    remaining -= len(data)
+                    if remaining < 0:
+                        raise Rejected(f"Submission exceeds {MAX_BYTES:,} bytes in total.")
+                    files[name] = data.decode("utf-8")
+
+        fd = subdir(directory.anchor)
+        for component in directory.parts[1:]:
+            fd = subdir(component, fd)
+        visit(fd, "")
+    check_files(files, modules)
+    return files
diff --git a/validator/posixjob.py b/validator/posixjob.py
new file mode 100644
index 0000000..5e7334f
--- /dev/null
+++ b/validator/posixjob.py
@@ -0,0 +1,151 @@
+"""Supervise a Linux grade; only the fixed, installed helper can change its cgroup."""
+
+import json
+import os
+import re
+import select
+import subprocess
+import sys
+import tempfile
+import time
+from pathlib import Path
+
+SECONDS, MEMORY, PROCESSES, TASKS = 60, 512_000_000, 8, 256
+PARENT = Path("/sys/fs/cgroup/terraform-quest")
+HELPER = "/usr/local/libexec/terraform-quest-cgroup"
+LIMITS = {
+    "memory.max": str(MEMORY),
+    "memory.swap.max": "0",
+    "memory.oom.group": "1",
+    "cpu.max": "100000 100000",
+    "pids.max": str(TASKS),
+}
+
+
+class LimitError(RuntimeError):
+    """A required cgroup control is missing or the grade exceeded its budget."""
+
+
+def leaf_path(name):
+    if not re.fullmatch(r"grade-[a-z0-9_]{8}", name):
+        raise LimitError("Invalid grade cgroup from helper.")
+    return PARENT / name
+
+
+def verify_leaf(leaf):
+    for name, expected in LIMITS.items():
+        control = leaf / name
+        if control.read_text().strip() != expected or os.access(control, os.W_OK):
+            raise LimitError(f"Missing, mismatched or writable Linux limit: {name}.")
+    if not (leaf / "cgroup.kill").is_file():
+        raise LimitError("Whole-cgroup kill is unavailable.")
+
+
+def own_leaf():
+    path = Path("/proc/self/cgroup").read_text().strip().removeprefix("0::")
+    leaf = leaf_path(path.rsplit("/", 1)[-1])
+    if os.geteuid() == 0 or str(os.getpid()) not in (leaf / "cgroup.procs").read_text().split():
+        raise LimitError("Worker is not unprivileged in the expected cgroup.")
+    return leaf
+
+
+def verify():
+    verify_leaf(own_leaf())
+
+
+def peak_job_bytes():
+    return int((own_leaf() / "memory.peak").read_text())
+
+
+def counters(leaf):
+    memory = dict(line.split() for line in (leaf / "memory.events").read_text().splitlines())
+    pids = dict(line.split() for line in (leaf / "pids.events").read_text().splitlines())
+    peak = leaf / "pids.peak"
+    return (
+        len(set((leaf / "cgroup.procs").read_text().split())),
+        int((peak if peak.is_file() else leaf / "pids.current").read_text()),
+        int((leaf / "memory.peak").read_text()),
+        int(memory["oom"]) or int(memory["oom_kill"]),
+        int(pids["max"]),
+    )
+
+
+def supervise(sample, wait, deadline, usage, clock=time.monotonic):
+    code = None
+    while True:
+        procs, tasks, memory, oom, denied = sample()
+        for key, value in (
+            ("peak_processes", procs),
+            ("peak_tasks", tasks),
+            ("peak_job_bytes", memory),
+        ):
+            usage[key] = max(usage.get(key, 0), value)
+        if oom:
+            raise LimitError("Submission exceeded the cgroup memory limit.")
+        if denied or procs > PROCESSES:
+            kind = "task" if denied else "process"
+            raise LimitError(f"Submission exceeded the cgroup {kind} limit.")
+        remaining = deadline - clock()
+        if remaining <= 0:
+            raise LimitError("Submission exceeded its wall-clock deadline.")
+        if code is not None:
+            return code
+        code = wait(min(0.025, remaining))
+
+
+def run_limited(args, cwd, env, *, timeout=SECONDS, usage=None):
+    if not 0 < timeout <= SECONDS or os.geteuid() == 0:
+        raise LimitError("A non-root user and valid wall-clock budget are required.")
+    deadline = time.monotonic() + timeout
+    stats = {} if usage is None else usage
+    with tempfile.TemporaryFile() as errors:
+        broker = subprocess.Popen(
+            ["/usr/bin/sudo", "-n", "--", HELPER],
+            stdin=subprocess.PIPE,
+            stdout=subprocess.PIPE,
+            stderr=errors,
+            bufsize=0,
+            cwd="/",
+            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
+            start_new_session=True,
+        )
+
+        def line(wait):
+            if not select.select([broker.stdout], [], [], max(0, wait))[0]:
+                return None
+            raw = broker.stdout.readline(128)
+            if not raw.endswith(b"\n"):
+                errors.seek(0)
+                reason = errors.read(1200).decode(errors="replace").strip()
+                raise LimitError(
+                    reason or "Linux cgroup helper exited before completing the grade."
+                )
+            return raw.decode("ascii").strip()
+
+        try:
+            name = line(deadline - time.monotonic())
+            if name is None:
+                raise LimitError("Submission exceeded its wall-clock deadline during startup.")
+            leaf = leaf_path(name)
+            verify_leaf(leaf)
+            counters(leaf)  # Require readable measurement and enforcement events before release.
+            request = json.dumps([[os.fspath(a) for a in args], os.fspath(cwd), env]).encode()
+            if len(request) >= 65536:
+                raise LimitError("Worker bootstrap request is too large.")
+            broker.stdin.write(request + b"\n")
+
+            def wait(seconds):
+                result = line(seconds)
+                return None if result is None else int(result)
+
+            return supervise(lambda: counters(leaf), wait, deadline, stats)
+        finally:
+            stats["stopped_at"] = time.monotonic()
+            broker.stdin.close()  # EOF also reaches the privileged guardian if this parent dies.
+            broker.stdout.close()
+            try:
+                status = broker.wait(timeout=5)
+            except subprocess.TimeoutExpired as exc:
+                raise LimitError("Could not confirm cgroup cleanup.") from exc
+            if status and sys.exception() is None:
+                raise LimitError("The cgroup guardian reported a cleanup failure.")
diff --git a/validator/runner.py b/validator/runner.py
new file mode 100644
index 0000000..4c209d9
--- /dev/null
+++ b/validator/runner.py
@@ -0,0 +1,11 @@
+import sys
+
+
+def backend():
+    if sys.platform == "win32":
+        from . import winjob as job
+    elif sys.platform == "linux":
+        from . import posixjob as job
+    else:
+        raise ValueError("A Windows Job Object or verified Linux cgroup v2 is required.")
+    return job
diff --git a/validator/sandbox.py b/validator/sandbox.py
index ff25799..b4e0698 100644
--- a/validator/sandbox.py
+++ b/validator/sandbox.py
@@ -10,10 +10,12 @@ from contextlib import contextmanager
 from pathlib import Path
 
 from .inputs import Rejected, check_files, uses_modules
+from .runner import backend
 
 ROOT = Path(__file__).resolve().parents[1]
 POLICY = ROOT / "tools" / "policy"
-TERRAFORM = ROOT / ".tools" / "bin" / "terraform.exe"
+WINDOWS = sys.platform == "win32"
+TERRAFORM = ROOT / ".tools" / "bin" / ("terraform.exe" if WINDOWS else "terraform")
 START = "import sys; sys.path[:0]=sys.argv[1:3]; from validator.worker import main; main()"
 
 
@@ -23,6 +25,10 @@ def failure(stage: str, message: str, status: str = "error") -> dict:
 
 @contextmanager
 def workspace():
+    if not WINDOWS:
+        with tempfile.TemporaryDirectory(prefix="terraform-quest-", dir="/tmp") as name:
+            yield Path(name)
+        return
     from .winfiles import local_path
 
     temp = os.environ.get("TEMP") or os.environ.get("TMP")
@@ -44,7 +50,10 @@ def workspace():
 
 
 def prepare(base: Path) -> tuple[Path, dict[str, str]]:
-    from .winfiles import local_path
+    if WINDOWS:
+        from .winfiles import local_path
+    else:
+        local_path = Path.resolve
 
     work, home, temp = (base / name for name in ("work", "profile", "tmp"))
     for folder in (work, home, temp):
@@ -64,30 +73,38 @@ def prepare(base: Path) -> tuple[Path, dict[str, str]]:
     )
     empty = home / "empty-config"
     empty.touch()
-    # The per-run Terraform *data* is private. Only the setup-installed provider entry
-    # points at the verified mirror (an NTFS junction doesn't need symlink privileges).
-    import _winapi
-
     cache = base / "tfdata"
     with (ROOT / "tools" / "versions.toml").open("rb") as file:
         version = tomllib.load(file)["aws"]["version"]
-    package = Path("registry.terraform.io/hashicorp/aws") / version / "windows_amd64"
+    package = (
+        Path("registry.terraform.io/hashicorp/aws")
+        / version
+        / ("windows_amd64" if WINDOWS else "linux_amd64")
+    )
     source = local_path(ROOT / ".tools" / "mirror" / package)
-    if (
-        not TERRAFORM.is_file()
-        or not (source / f"terraform-provider-aws_v{version}_x5.exe").is_file()
-    ):
-        raise FileNotFoundError(
-            "Pinned Terraform or AWS mirror is missing; run tools\\tasks.cmd setup."
-        )
+    provider = f"terraform-provider-aws_v{version}_x5" + (".exe" if WINDOWS else "")
+    if not TERRAFORM.is_file() or not (source / provider).is_file():
+        setup = "tools\\tasks.cmd" if WINDOWS else "tools/tasks.sh"
+        raise FileNotFoundError(f"Pinned Terraform or AWS mirror is missing; run {setup} setup.")
     installed = cache / "providers" / package
     installed.parent.mkdir(parents=True)
-    _winapi.CreateJunction(str(source), str(installed))
-    windows = os.environ["SystemRoot"]
-    env = {
-        "SystemRoot": windows,
-        "WINDIR": windows,
-        "PATH": str(Path(windows) / "System32"),
+    if WINDOWS:
+        import _winapi
+
+        _winapi.CreateJunction(str(source), str(installed))
+    else:
+        installed.symlink_to(source, target_is_directory=True)
+    return work, worker_environment(home, temp, rc, cache, empty)
+
+
+def worker_environment(home, temp, rc, cache, empty):
+    if WINDOWS:
+        windows = os.environ["SystemRoot"]
+        system = {"SystemRoot": windows, "WINDIR": windows, "PATH": str(Path(windows) / "System32")}
+    else:
+        system = {"PATH": "/usr/bin:/bin", "TMPDIR": str(temp)}
+    return {
+        **system,
         "HOME": str(home),
         "USERPROFILE": str(home),
         "APPDATA": str(home),
@@ -107,7 +124,6 @@ def prepare(base: Path) -> tuple[Path, dict[str, str]]:
         "AWS_SHARED_CREDENTIALS_FILE": str(empty),
         "AWS_CONFIG_FILE": str(empty),
     }
-    return work, env
 
 
 def read_timings(base: Path, usage: dict) -> list[dict]:
@@ -134,10 +150,10 @@ def read_timings(base: Path, usage: dict) -> list[dict]:
 
 
 def run_worker(request: dict) -> dict:
-    if sys.platform != "win32":
+    if sys.platform not in {"win32", "linux"}:
         return failure("sandbox", "A Windows Job Object is required. See README.md.")
-    from . import winjob
-
+    job = backend()
+    platform = "Windows" if WINDOWS else "Linux"
     start = time.monotonic()
     try:
         with workspace() as base:
@@ -155,23 +171,23 @@ def run_worker(request: dict) -> dict:
             ]
             usage = {}
             try:
-                code = winjob.run_limited(
+                code = job.run_limited(
                     args,
                     work,
                     env,
-                    timeout=winjob.SECONDS - (time.monotonic() - start),
+                    timeout=job.SECONDS - (time.monotonic() - start),
                     usage=usage,
                 )
                 if code:
-                    raise winjob.LimitError(f"Worker exited with Windows status {code:#x}.")
+                    raise job.LimitError(f"Worker exited with {platform} status {code:#x}.")
                 result = json.loads((base / "result.json").read_text(encoding="utf-8"))
-            except winjob.LimitError as exc:
+            except job.LimitError as exc:
                 result = failure("sandbox", str(exc))
             result["timings"] = rows = read_timings(base, usage)
             result["peak_job_bytes"] = usage.get("peak_job_bytes")
             result["elapsed_s"] = round(time.monotonic() - start, 3)
             final = result["stages"][-1]
-            if final["status"] == "error" and usage:
+            if final["status"] == "error" and "peak_job_bytes" in usage:
                 where = "No Terraform command started."
                 if rows:
                     last = rows[-1]
@@ -183,8 +199,8 @@ def run_worker(request: dict) -> dict:
                     f" {where} Wall {result['elapsed_s']} s; peak job {usage['peak_job_bytes']} bytes."
                 )
             return result
-    except (OSError, ValueError, winjob.LimitError) as exc:
-        return failure("sandbox", f"Cannot run the limited Windows worker: {exc}")
+    except (OSError, ValueError, job.LimitError) as exc:
+        return failure("sandbox", f"Cannot run the limited {platform} worker: {exc}")
 
 
 def submit(spec: dict, files: dict[str, str]) -> dict:
diff --git a/validator/worker.py b/validator/worker.py
index 62dc91e..5517911 100644
--- a/validator/worker.py
+++ b/validator/worker.py
@@ -1,4 +1,4 @@
-"""Plan-only worker; require the enforcing Job Object before reading any submission."""
+"""Plan-only worker; verify isolation before reading any submission."""
 
 import json
 import subprocess
@@ -7,9 +7,9 @@ from pathlib import Path
 
 from .checks import check_plan, seed_identity, state_contract
 from .inputs import Rejected, uses_modules
+from .runner import backend
 from .safety import scan
-from .sandbox import TERRAFORM, failure
-from .winjob import peak_job_bytes, verify
+from .sandbox import TERRAFORM, WINDOWS, failure
 
 STEPS = [
     ("fmt", ["fmt", "-check", "-no-color"]),
@@ -42,7 +42,9 @@ def terraform_step(name, args):
         [TERRAFORM, *args], capture_output=True, encoding="utf-8", errors="replace"
     )
     timing(
-        stage=name, elapsed_s=round(time.monotonic() - start, 3), peak_job_bytes=peak_job_bytes()
+        stage=name,
+        elapsed_s=round(time.monotonic() - start, 3),
+        peak_job_bytes=backend().peak_job_bytes(),
     )
     return run
 
@@ -177,7 +179,7 @@ def _validate(request: dict) -> dict:
 
 
 def main() -> None:
-    verify()
+    backend().verify()
     base = Path.cwd().parent
     try:
         request = json.loads((base / "request.json").read_text(encoding="utf-8"))
@@ -185,7 +187,13 @@ def main() -> None:
             result = {
                 "passed": True,
                 "stages": [
-                    {"name": "sandbox", "status": "pass", "message": "Windows job limits verified."}
+                    {
+                        "name": "sandbox",
+                        "status": "pass",
+                        "message": "Windows job limits verified."
+                        if WINDOWS
+                        else "Linux cgroup limits verified.",
+                    }
                 ],
             }
         elif "view_seed" in request:
```

Reviewer handoff: a real Codespace, private browser preview, owner's playthrough and two-core timings remain unverified. Keep the static promise unchanged until that separate verification. No next milestone was started.
