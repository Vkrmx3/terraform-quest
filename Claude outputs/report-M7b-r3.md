# M7b-r3: full release run finished; game tests blocked by the checker port

**Exit 1: 318 passed, 10 failed.** All ten failures occurred when the game
launcher tried to bind `127.0.0.1:8765`, before those scenarios submitted a
grade. **No real submission reached the 60 s deadline**: all 73 grades that
ran produced their intended result; the slowest took 56.719 s. This does
not verify the 60 s deadline across a full campaign. The release gate is
still open.

## What ran

Checkout `5323f263f61ce36c8940618b9f9cbde6d4a605da`; product and tests
unchanged from `e3c25965845a0266686460cd50c74cb0a3dc19e2`. Unelevated,
from the repository root:

```powershell
$env:QUEST_WHOLE_GAME='1'
$env:PYTEST_ADDOPTS='-s --durations=20'
.\tools\tasks.cmd test --all
```

`QUEST_TRIAL_PAIRS` was unset. One invocation to the end; no fail-fast,
parallel grading, retry or changes during the run. The observer redirected
stdout/stderr to a plain log and used a fresh subdirectory of the normal
local temp volume for this invocation only. No owner save was used.

| Clock | Recorded result |
|---|---|
| Launch guard, 2026-12-08 UTC | 10:22:35.632: 183,562,240 B; 10:23:05.633: 255,377,408 B; **10:23:35.634: 802,770,944 B**. Launched on the first reading at or above 600,000,000 B. |
| Launcher | 10:23:35.673 to 10:46:20.266 UTC; process created by 10:23:35.883, **0.249 s after the passing guard**. Wall **1364.592859 s (22 min 44.593 s)**. |
| Pytest | `10 failed, 318 passed in 1356.73s (0:22:36)`; exit **1**. The host and observer did not interrupt the suite. |

## Grade results

`docs\measurements\M7b-r3\grades.csv` is the itemized part of this report:
**every one of the 73 grade times**, in order, with its case, raw log line,
and matched workspace interval. Stage and peak memory are included when the
test printed them. The 73 logged results match 73 observed grade workspaces
one-for-one; the separate readiness probe is not a grade.

| Grades | Median | Slowest | Strictly >30 s | Strictly >45 s | Strictly >60 s |
|---:|---:|---:|---:|---:|---:|
| 73 | 14.953 s | 56.719 s | 3 | 1 | 0 |

Sixty-one base/boss bad fixtures and five trial bad fixtures were correctly
rejected. All five trial references, the alternative L01 CLI solution and
the L08 disabled-backend case passed. The ten game-start failures below
produced no grade times. Separately, the **deliberate** deadline test printed
`Default deadline stopped the worker and child in 60.000 s.` It passed and
is not counted as a submitted grade or a false timeout.

## Host load

The table gives the median and worst **sampled** readings: worst memory is
the minimum available physical bytes; worst CPU is the maximum total CPU.
`docs\measurements\M7b-r3\host.csv` contains the unmodified counter readings.

| Interval (grade time) | Samples | Available B, median | Available B, minimum | CPU %, median | CPU %, maximum |
|---|---:|---:|---:|---:|---:|
| Whole release | 83 | 1,056,022,528 | 151,175,168 | 86.438 | 99.992 |
| Five slowest, pooled | 13 | 1,055,678,464 | 225,865,728 | 98.645 | 99.992 |
| B01 `incomplete-repair` (56.719 s) | 4 | 421,502,976 | 225,865,728 | 99.973 | 99.992 |
| L01 `two-buckets` (43.640 s) | 3 | 660,365,312 | 617,992,192 | 99.888 | 99.888 |
| L05 `wrong-policy` (31.781 s) | 2 | 1,508,825,088 | 1,267,843,072 | 96.216 | 98.645 |
| L02 trial bad (28.188 s) | 2 | 1,105,084,416 | 1,092,317,184 | 94.234 | 94.715 |
| L02 `wrong-tags` (27.843 s) | 2 | 1,318,651,904 | 1,122,701,312 | 90.768 | 97.735 |

One sampler requested a 15 s interval. There were 88 rows: four before the
run, 83 inside, one after. Actual in-run spacing was 16.031-20.243 s
(median 16.366 s). The count of processes outside the launcher tree using
over 10% of total machine CPU was available for 82 of 83 in-run rows:
median 1, maximum 3. A blank is unavailable, not zero. No other user's
process contents were collected.

For the grade-specific rows, samples were selected by timestamp in an
estimated interval: NTFS creation of that grade's workspace plus the
grader's reported elapsed seconds, capped at observed disappearance. This
avoids treating buffered console output as a clock. CPU is a counter over
a sampling interval, not exact per-grade CPU usage. One sample fell about
17 ms before B01's estimated end. Excluding that boundary sample gives B01
medians of 253,423,616 B and 99.970% CPU; the pooled medians become
1,073,997,824 B and 98.190%. The worst values do not change. These
observations describe the host, not the cause of the port conflict.

## Every failing test

All ten failed at the **same stage: launcher socket bind, before grading**.
The underlying and final diagnostics were identical:

```text
OSError: [WinError 10048] Only one usage of each socket address (protocol/network address/port) is normally permitted
RuntimeError: Cannot own 127.0.0.1:8765; close the existing checker first. No process was stopped.
```

| Test in `validator\tests\test_game.py` | Raw log lines (OS error / launcher message) |
|---|---|
| `test_fresh_profile_completes_scale_state_production_and_standard_full_path[guided]` | 91 / 128 |
| `test_fresh_profile_completes_scale_state_production_and_standard_full_path[standard]` | 139 / 176 |
| `test_fresh_profile_completes_scale_state_production_and_standard_full_path[expert]` | 187 / 224 |
| `test_veteran_trials_actual_scroll_and_save[L02]` | 235 / 268 |
| `test_veteran_trials_actual_scroll_and_save[L03]` | 279 / 312 |
| `test_veteran_trials_actual_scroll_and_save[L06]` | 323 / 356 |
| `test_veteran_trials_actual_scroll_and_save[L07]` | 367 / 400 |
| `test_veteran_trials_actual_scroll_and_save[L09]` | 411 / 444 |
| `test_l01_passing_apply_survives_a_game_restart` | 455 / 487 |
| `test_real_grades_from_headless_godot_scroll` | 498 / 534 |

Complete local log:
`%USERPROFILE%\.copilot\session-state\2a725239-39ae-40aa-9758-77b4edbcc3eb\files\m7br3-full.log`
(29,796 bytes; SHA-256 `91E1C836C00CE797243839C7C5B07448B4E4C917EA0F3D1EE2462731B2F2F2B0`).
The port occupant was not identified, contacted, stopped or adopted by this
run. The three campaigns and the seven other live game scenarios remain
unverified on this revision. No product limit or check was changed.

**Reviewer decision requested:** schedule any further release run when the
launcher can exclusively bind `127.0.0.1:8765`. No second run was started;
M7c has not started.
