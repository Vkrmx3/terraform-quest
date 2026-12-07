# M2 hand-off: Local API

**Accepted on unelevated Windows, 2026-12-07.** Tested implementation:
`9e122f85be98f21c11aa60a233a384877121c874` on local `main`. The API and its tests
are in `1b29a83`, dependency pins in `d37a7c0`, and the repeatable curl check and
usage docs in `9e122f8`. This report and the decision log follow the tested commit.

## Delivered

`tools\tasks.cmd serve` starts a single FastAPI/Uvicorn process listening only on
`127.0.0.1:8765`. It serves health, the level list, tier-specific L01 content,
ordered hints, and submissions. Grades use the existing Windows runner unchanged:
one at a time; no apply, external service, save file or XP update. M3 was not started.

The API rejects malformed and oversized input before the runner and returns
`409 busy` rather than queuing a second job. A finished grade is the validator's
own JSON, including raw diagnostics and timing/peak fields. Only public level
fields are returned: no solution, grader checks or private paths. Hint receipts
let the client advance exactly one layer without storing player progress.

## Commands and output

Run from the repository root in PowerShell. Tests and live grades were serial on
this machine; the service was stopped before the final test suite.

```text
> .\tools\tasks.cmd setup
Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1.
Windows job limits verified.

> .\.tools\python\python.exe -m pip --disable-pip-version-check check
No broken requirements found.

> .\.tools\python\python.exe -m pytest -q validator\tests\test_api.py -m 'not slow'
...................                                                      [100%]
19 passed, 7 deselected in 2.46s

> .\.tools\python\python.exe -m pytest -q validator\tests\test_api.py
..........................                                               [100%]
26 passed in 47.57s
```

In the first terminal, run `.\tools\tasks.cmd serve`. In the second:

```text
> curl.exe --disable --noproxy '*' --fail --silent --show-error --retry 10 --retry-connrefused --retry-delay 1 --max-time 8 'http://127.0.0.1:8765/health'
{"versions":{"terraform":"1.9.8","aws":"3.76.1","python":"3.12.12"},"runner":"ready"}

> .\.tools\python\python.exe -m tools.curl_l01
GET L01: The Village Storehouse (standard)
solution: checks/pass; 6.672 s; peak 203472896 bytes
local-exec: safety/fail; 1.063 s; peak 29466624 bytes
misspelled-argument: validate/fail; 4.188 s; peak 194740224 bytes
outside-file: safety/fail; 1.141 s; peak 29470720 bytes
two-buckets: checks/fail; 6.593 s; peak 203497472 bytes
unlisted-provider: safety/fail; 1.109 s; peak 29470720 bytes
wrong-name: checks/fail; 7.328 s; peak 199004160 bytes
```

Windows reported exactly one listener on port 8765, at `127.0.0.1`. The helper
uses the Windows `curl.exe` for the GET and all seven POSTs; it verifies both
the expected stage and the diagnostic substring in `bad\expected.yaml`, exiting
nonzero on a mismatch. All seven matched. There were **962 MiB** available at
curl start. Times and bytes above are the runner's wall times and job commit
peaks, not HTTP round trips or process working sets.

```text
> .\tools\tasks.cmd test
..............................................................           [100%]
62 passed, 13 deselected in 18.29s

> .\tools\tasks.cmd test --all
........................................................................ [ 96%]
...                                                                      [100%]
75 passed in 116.55s (0:01:56)

> .\tools\tasks.cmd lint
All checks passed!
22 files already formatted
```

All three commands exited **0**. Available physical memory at `test --all`
start was **709 MiB**. No grading case timed out. The fast tests cover tier
visibility, error shapes, hint order/replay, both body limits, startup failure,
unchanged grading responses and overlapping submissions.

## Decisions, limitations and questions

- FastAPI and an ASGI server were absent from the lock. Additions were announced
  first: FastAPI 0.165.2 and Uvicorn 0.55.0, with httpx2 2.18.0 for TestClient.
  All 18 existing version entries stayed fixed. The new Windows wheel bundle
  installed into an empty package target with `--no-index --require-hashes`;
  the isolated import/transport smoke printed `Offline wheels: 0.165.2 0.55.0 404`
  (the empty smoke app intentionally had no route).
- Keep all M1b limits and provider pins. Guided shows only the first hint on
  fetch, Standard starts with none shown, and Expert has no hints. Receipts
  expire when the process restarts. The 1 XP hint cost is a provisional quote;
  no player is charged.
- During test cleanup, stopping the shell wrapper initially left its server
  child listening. The preflight caught it **before** the final suite ran. Only
  the verified test child was stopped by PID, and the port was confirmed closed.
  No M2 acceptance gate remains failed or unverified. Hosted CI was not run or
  claimed; these are local Windows results.
- **Questions for review:** none blocking. The task section was not edited and
  no next milestone was selected.
