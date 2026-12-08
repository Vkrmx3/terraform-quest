# M7b-r1: 60-second deadline implemented; release blocked before launch

**The full suite did not run.** Available memory on this shared Windows host
was **1.47-1.57 GB** in five samples, below the required **2.00 GB** in every
sample. CPU averaged 27.59%. I stopped at the idle gate as assigned; I did
not wait, retry, stop other users' processes, or start M7c.

Tested implementation: `e3c25965845a0266686460cd50c74cb0a3dc19e2` on local
`main`. Comparison baseline: `3e9f683922bc2ac0630d31849c021d055d4d912e`.
The change is committed locally, not pushed.

## What changed

- `validator\winjob.py`: `SECONDS` is **60**, not 30. There is still one
  deadline for the whole grade; `sandbox.run_worker` subtracts time already
  spent preparing the workspace. No reset at each Terraform command, no
  environment or API override. The API has no separate per-submission timer.
- Godot and the curl acceptance client wait **70 s** for a reply. Uvicorn
  allows **65 s** for graceful shutdown; the launcher allows **70 s** for
  the initial probe and shutdown. CLI, multi-grade game tests and capture
  watchdogs account for the longer grades without changing their assertions.
  Test diagnostics now expose previously unprinted grade times from the
  restart, CLI and disabled-backend cases for a future release tally.
- The default-deadline test starts a worker and child that would each sleep
  for 90 s, uses **no shortened test timeout**, requires a deadline error
  between 60 and 75 s, and checks the distinct process IDs have both
  terminated. It retains the partial timing record and peak-memory assertions.
  This test passed in the routine suite; no production test switch was added.
- `docs\DECISIONS.md` records the M7b profile (round medians 11.921-18.750 s;
  max 29.156 s) and the old release result (21 tests failed on 24 deadlines).
  The reviewer recorded the owner's words, **"Go with the next step."**, as
  approval of the 30-to-60 s change only. Updated the README and identified
  the M3 plan copy in `docs` as historical; prior reports and measurements
  still describe the limit actually used in those runs.

The only difference in the Windows Job Object code against `3e9f683` is
`SECONDS = 60`. Aggregate memory **512,000,000 bytes**, **eight** processes,
**one CPU**, the **100,000-byte** submission limit, kill-on-close and
fail-closed enforcement are unchanged. No scanner, content, worker, offline
provider or pin changed. No owner save was used.

## Completed gates

Commands ran unelevated from the repository root, serially. Routine `test`
used its normal selection, without `PYTEST_ADDOPTS` or `QUEST_TRIAL_PAIRS`.

| Command | Output | Exit / launcher wall |
|---|---|---|
| `.\tools\tasks.cmd lint` | `All checks passed!`; `35 files already formatted`; `Success: no problems found` | 0 / 49.029 s |
| `.\tools\tasks.cmd test` | `257 passed, 71 deselected in 119.26s (0:01:59)` | 0 / 122.820 s |
| `.\.tools\python\python.exe -m tools.compare_ch1_api 3e9f683 e3c25965845a0266686460cd50c74cb0a3dc19e2 --trials` | `530 identical requests and byte-identical HTTP status/body pairs.` | 0 / 33.210 s |

The 530 exchanges include the original 453 plus 77 covering the M7b trial
catalog, tier views, submissions and hints. No response changed. The wire
comparison fixes nondeterministic receipts, placement choices and worker
replies; it is not evidence that a real campaign passes under the new deadline.

## Release preflight, 2026-12-08 UTC

`Get-Counter -Counter '\Memory\Available Bytes','\Processor(_Total)\% Processor Time' -SampleInterval 4 -MaxSamples 5`

| Time UTC | Available bytes | CPU |
|---|---:|---:|
| 06:33:57 | 1,525,456,896 | 33.16% |
| 06:34:01 | 1,513,398,272 | 29.00% |
| 06:34:05 | 1,574,436,864 | 30.39% |
| 06:34:09 | 1,468,776,448 | 27.54% |
| 06:34:13 | 1,473,703,936 | 17.87% |

Two of five CPU samples exceeded 30%, not consecutively. Even the best
memory sample was **425,563,136 bytes short**. No release process was started.
`test --all` exit code, wall time, pass/fail counts, and numbers of grades
over 30 s and 45 s are **not available**, not zero. The 21 failures from
M7b are not results for this revision.

Raw preflight CSV SHA-256:
`A390C248DB5D1C57679DB72480F9F3AE8399961A1E6F8D9AAE50862BA292525D`.
The CSV, gate decision and routine command logs are the `m7br1-*` files in
`%USERPROFILE%\.copilot\session-state\2a725239-39ae-40aa-9758-77b4edbcc3eb\files`.

**Reviewer decision requested:** schedule the still-outstanding single release
run on an unelevated Windows host meeting the idle gate. It remains unverified
whether 60 s suffices across a full campaign; no other limit change is proposed.
