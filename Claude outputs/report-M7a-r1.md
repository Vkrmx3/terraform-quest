# M7a-r1 hand-off: stopped at the idle-host gate

**M7a remains unverified.** After checking for leftover processes, Windows
reported **192.9-224.8 MiB available** and **91.0-99.1% total CPU** over three
samples. Both fail the reviewer's gate (at least 3 GB available; CPU not
persistently above 30%). No calibration, fixture run, suite or gallery started.

Repository HEAD at preflight: `eca54e27fc3640533432bc8566acbd1a944e2731`.
The implementation is still `af446c85fc803bef9d5b839dbd8ffe8f61780de6`.
No feature, limit, pin, screenshot or save changed in this retry.

## Step 1: before and after

| Sample (UTC, 2026-12-07) | Available physical bytes | MiB | Total CPU |
| --- | ---: | ---: | ---: |
| Before 16:34:05 | 407,638,016 | 388.8 | 90.7% |
| Before 16:34:09 | 364,040,192 | 347.2 | 99.2% |
| Before 16:34:13 | 309,403,648 | 295.1 | 95.6% |
| After 16:35:31 | 227,250,176 | 216.7 | 91.0% |
| After 16:35:35 | 235,679,744 | 224.8 | 94.7% |
| After 16:35:39 | 202,305,536 | 192.9 | 99.1% |

Process inventory **before: 0; after: 0** for Godot, Terraform (including its
provider), TFLint (including its plugins), Python, Uvicorn, pytest and uv/uvx.
The session inventory showed no outstanding earlier job; its previous
plan watcher had exited on this assignment. **Processes stopped: 0.**
The second set is an independent observation, not the result of a cleanup.
An exclusive bind to `127.0.0.1:8765` succeeded and was immediately disposed;
no server was started and no running service was contacted.

PowerShell commands for both snapshots (the counter query was repeated
after establishing there was nothing of ours to stop):

```powershell
$wanted = '^(Godot.*|terraform(?:-.+)?|tflint(?:-.+)?|uvicorn|python(?:w|[0-9.]*)?|pytest|uv|uvx)$'
$list = @(Get-Process | Where-Object { $_.ProcessName -match $wanted })
$list | Select-Object ProcessName,Id | Sort-Object ProcessName,Id
Get-Counter -Counter '\Memory\Available Bytes','\Processor(_Total)\% Processor Time' -SampleInterval 4 -MaxSamples 3
```

Only aggregate counters and matching process names/IDs were requested;
the readings do not establish which other workload caused the pressure.
There are **no new** L01/L07 timings, Chapter 5 cold/warm pairs, full-suite
duration, ending/replay observations, campaign XP or gallery frames.

**Next reviewer action:** arrange an idle Windows testing window with the
owner, then issue a new retry Task ID. Do not waive calibration or the
30-second per-grade limit. No M7b work started.
