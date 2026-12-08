# M7b-r2: release not launched

**Zero release-suite invocations.** The five-sample preflight passed. My first
launch then failed in the measurement wrapper before it started `cmd.exe`.
After I corrected the wrapper, Windows reported **1,092,149,248 available
bytes**, below the **1,200,000,000-byte** launch gate. I stopped without
waiting for more memory. CPU was recorded, not used as a gate.

Checkout: `2d1efbf79b919d78302f1ae6c1ec3777535d0f2f` (same game, tests and
limits as the accepted change `e3c25965845a0266686460cd50c74cb0a3dc19e2`).
No product or test changes, no limit changes, no M7c work.

| UTC, 2026-12-08 | Observation | Available bytes | Total CPU |
|---|---|---:|---:|
| 06:57:44 | Preflight 1 | 2,221,375,488 | 32.52% |
| 06:57:48 | Preflight 2 | 2,222,010,368 | 29.85% |
| 06:57:52 | Preflight 3 | 2,194,440,192 | 25.10% |
| 06:57:56 | Preflight 4 | 2,167,398,400 | 20.80% |
| 06:58:00 | Preflight 5 | 2,166,267,904 | 20.34% |
| 07:00:05 | First sampler ready | 1,947,275,264 | 37.37% |
| 07:00:38 | First sampler shutting down | 1,284,829,184 | 69.88% |
| 07:02:06 | Corrected wrapper ready; launch blocked | 1,092,149,248 | 42.48% |
| 07:02:22 | Sampler shutting down, not a retry | 949,366,784 | 35.33% |

Preflight command: `Get-Counter -Counter '\Memory\Available Bytes','\Processor(_Total)\% Processor Time' -SampleInterval 4 -MaxSamples 5`.
Minimum **2,166,267,904 B**, mean CPU **25.72%**. The project-tool process
count was zero before and after the samples and again before the final
launch check. This session had no other test or build running.

The separate host sampler used the same two counters at a requested 15 s
interval. The table shows actual timestamps, not interpolated samples. Its
optional column counts processes outside our launcher tree using numeric
performance counters and a threshold of 10% of total machine CPU. It was
zero in all four sampler readings; that says nothing about which user owned
the load. No process contents were read, no unrelated process was stopped,
and the two short-lived samplers did not overlap.
All readings: `docs\measurements\M7b-r2\prelaunch.csv`.

**Launch error.** The private observer looked up `ComSpec` in a copied
environment dictionary whose Windows keys were uppercase. It raised
`KeyError: 'ComSpec'` while constructing the argument list, before calling
`subprocess.Popen`. The redirected log and run metadata are both zero bytes;
the workspace-event CSV contains only its header. The correction uses
`os.environ["COMSPEC"]`; the interpreter path was checked without running
any tests. At the next launch check the host was **107,850,752 bytes short**,
so no command interpreter, pytest or grade was started for the release.
No release test failed or was retried.

**Not executed:** `$env:QUEST_WHOLE_GAME='1'; $env:PYTEST_ADDOPTS='-s --durations=20'; .\tools\tasks.cmd test --all`.
The observer error and the memory guard are **not** release exit codes.
Release wall time, pass/fail counts, grade times, counts over 30/45/60 s,
and host statistics for the slowest five grades are **unavailable**.
There are no grading failures or messages to diagnose from this assignment.
Whether the 60 s deadline holds over a full release remains unverified.

The reviewer's decision is whether to schedule another run with at least
1.2 GB available at launch. No change to a product limit is proposed.
