# M7a-r2 hand-off: insufficient available memory

**Stopped at step 1.** After checking for leftover processes, Windows reported
2,532,925,440 to 2,534,367,232 bytes available (about **2.53 GB**), below
the required **3 GB**. CPU was below 30% in all six samples. There were no
project tool processes to stop. No grades, suite or gallery were started for r2.

Preflight HEAD: `e92e355eb190ad1cd2dce01a02558f8d3e3048ae`; game/grader
implementation: `af446c85fc803bef9d5b839dbd8ffe8f61780de6`. This was a
non-elevated Windows process. There were no changes to features, tests,
limits, pins, screenshots or saves.

## Idle check, 2026-12-07 UTC

| Sample | Available bytes | MiB | Total CPU |
| --- | ---: | ---: | ---: |
| Before 18:32:12 | 2,528,559,104 | 2,411.4 | 18.3% |
| Before 18:32:16 | 2,538,881,024 | 2,421.3 | 19.5% |
| Before 18:32:20 | 2,533,412,864 | 2,416.1 | 18.5% |
| After 18:32:24 | 2,532,925,440 | 2,415.6 | 19.7% |
| After 18:32:28 | 2,533,437,440 | 2,416.1 | 6.7% |
| After 18:32:32 | 2,534,367,232 | 2,417.0 | 7.9% |

Inventory before/after: **0 / 0** matching Godot, Terraform/provider,
TFLint/plugins, Python, pytest, Uvicorn or uv/uvx. The previous plan watcher
had exited upon detecting r2. **Processes stopped: 0.** The after samples are
a second observation, not the result of a cleanup. An exclusive bind to
`127.0.0.1:8765` succeeded and was immediately disposed; it did not start or
contact a listener.

Commands used for each inventory and sample set, from the repository root:

```powershell
$wanted = '^(Godot.*|terraform(?:-.+)?|tflint(?:-.+)?|uvicorn|python(?:w|[0-9.]*)?|pytest|uv|uvx)$'
$jobs = @(Get-Process | Where-Object { $_.ProcessName -match $wanted })
$jobs.Count
$jobs | Select-Object ProcessName,Id
Get-Counter -Counter '\Memory\Available Bytes','\Processor(_Total)\% Processor Time' -SampleInterval 4 -MaxSamples 3
```

## Earlier owner-requested calibration (not an r2 result)

Before the r2 assignment, the owner requested a separate check. At 18:15 UTC,
3.17-3.22 GB was available and CPU was 6.5-22.8%. The following commands
graded the unchanged M6 reference files in fresh API processes, once cold and
once warm per quest, without retrying:

```powershell
.\.tools\python\python.exe -u -c "from tools.measure_wiring import fixtures,pair; pair(*next(row for row in fixtures('ch1') if row[0]['id']=='L01' and row[1]=='solution'))"
.\.tools\python\python.exe -u -m tools.measure_wiring ch4 L07 solution
```

| Reference | Cold: seconds / peak job bytes | Warm: seconds / peak job bytes | Result |
| --- | ---: | ---: | --- |
| L01 | 6.094 / 200,413,184 | 8.562 / 200,622,080 | checks/pass both |
| L07 | 11.969 / 203,849,728 | 15.485 / 194,424,832 | checks/pass both |

L07 warm was **79.5% slower** than the accepted M6 warm result of 8.625 s.
That earlier attempt stopped at calibration. It is not a substitute for r2
step 1, nor proof of a Chapter 5 regression.

**Remaining unverified:** the complete Chapter 5 cold/warm matrix, a full
non-fail-fast suite and its duration, final ending and replay through the
client, all-tier XP/timings and the ten-frame gallery. No human completion is
claimed. The reviewer can schedule a fresh retry in a sustained idle window
or on another idle, unelevated Windows host; no acceptance limit was waived.
