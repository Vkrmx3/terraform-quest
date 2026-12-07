# M7a-r3 hand-off: campaigns finished; full-suite command exited 1

**Stopped at step 4.** All 12 Chapter 5 cold/warm pairs matched their expected outcomes. Fresh Guided, Standard and Expert profiles each completed all 15 quests and reached the final ending; Standard also replayed the final boss without another reward. The suite printed **308 pass markers for 308 collected items**, with no failed-item marker. Nevertheless, `test --all` **did not exit successfully**: an optional XML-report argument I added failed in pytest's session-finish hook. I did not repeat the run, start the gallery, or change permissions. M7a is not signed off.

Tested HEAD: `ff8e8c4e9c6b55fc2d73b8a11dab63a45879504f`. Game/grader implementation: `af446c85fc803bef9d5b839dbd8ffe8f61780de6`; intervening changes are reports, reviewer text and four earlier frames. No feature, test, limit, pin, owner save or screenshot was changed for r3. Commands below ran from the repository root on unelevated Windows, on 2026-12-07.

## Host and calibration

| UTC samples | Available physical bytes, in time order | Total CPU |
| --- | --- | --- |
| Before, 19:03:01 / 05 / 09 | 2,791,600,128 / 2,779,439,104 / 2,788,720,640 | 7.9% / 12.5% / 16.0% |
| After, 19:03:13 / 17 / 21 | 2,788,691,968 / 2,792,198,144 / 2,785,292,288 | 8.6% / 10.5% / 6.3% |

Godot, Terraform/provider, TFLint/plugins, Python, pytest, Uvicorn and uv/uvx inventory: **0 before, 0 stopped, 0 after**. These are two observations, not memory reclaimed by cleanup. The r3 threshold was 2 GB and CPU not persistently above 30%. An exclusive bind to `127.0.0.1:8765` succeeded and was released both before grading and after the suite.

```powershell
$wanted = '^(Godot.*|terraform(?:-.+)?|tflint(?:-.+)?|uvicorn|python(?:w|[0-9.]*)?|pytest|uv|uvx)$'
Get-Process | Where-Object { $_.ProcessName -match $wanted } | Select-Object ProcessName,Id
Get-Counter -Counter '\Memory\Available Bytes','\Processor(_Total)\% Processor Time' -SampleInterval 4 -MaxSamples 3

$evidence = Join-Path $env:USERPROFILE '.copilot\session-state\2a725239-39ae-40aa-9758-77b4edbcc3eb\files'
$measure = Join-Path $evidence 'measure_r3.py'
.\.tools\python\python.exe -I -u $measure ch1 L01 solution
.\.tools\python\python.exe -I -u $measure ch4 L07 solution
.\.tools\python\python.exe -I -u $measure ch5
```

The session-only wrapper calls the repository's `tools.measure_wiring.fixtures` and `pair`; a read-only HTTP response hook records the returned Terraform timings. Cold means the first grade in a fresh API process, not a flushed OS cache; warm is the second call in that process. Every submission still uses a new private workspace and bounded job. No fixture, response or deadline was substituted, and no grade was retried.

| Unchanged M6 reference | Cold: seconds / peak job bytes | Warm: seconds / peak job bytes | Result |
| --- | ---: | ---: | --- |
| L01 | 6.297 / 197,783,552 | 7.000 / 202,493,952 | checks/pass both |
| L07 | 8.609 / 199,536,640 | 7.563 / 198,729,728 | checks/pass both |

## Chapter 5 cold/warm matrix

**24/24 intended outcomes**, including each negative case's terminal stage, status and diagnostic substring. Matrix launcher: **202.50 s, exit 0**. Peak is aggregate committed job memory in bytes, not working set.

| Quest / fixture | Terminal stage and expected evidence | Cold: s / bytes | Warm: s / bytes |
| --- | --- | ---: | ---: |
| L09 solution | checks/pass | 5.829 / 200,523,776 | 6.047 / 198,746,112 |
| L09 guarded-replacement | plan/fail: `Instance cannot be destroyed` | 4.828 / 199,770,112 | 4.765 / 204,484,608 |
| L09 masked-name | checks/fail: `hiding a wrong name` | 5.954 / 206,745,600 | 6.016 / 205,418,496 |
| L09 no-order | checks/fail: `explicitly depend` | 5.860 / 204,644,352 | 7.203 / 196,300,800 |
| L09 unprotected | checks/fail: `prevent_destroy` | 6.625 / 201,535,488 | 6.140 / 201,326,592 |
| L10 solution | checks/pass | 6.437 / 207,863,808 | 7.922 / 204,165,120 |
| L10 unmapped | checks/fail: `Preserve every original bucket` | 7.313 / 199,311,360 | 6.562 / 194,699,264 |
| L10 swapped-inputs | checks/fail: `distinct module inputs` | 6.344 / 205,705,216 | 6.172 / 195,809,280 |
| B05 solution | checks/pass | 6.313 / 206,684,160 | 6.266 / 195,944,448 |
| B05 delete-all | checks/fail: `Replace the flat declarations` | 5.578 / 189,177,856 | 5.813 / 198,135,808 |
| B05 flat-only | checks/fail: `Replace the flat declarations` | 6.328 / 205,205,504 | 6.187 / 208,605,184 |
| B05 one-missing-move | checks/fail: `Preserve every original bucket` | 6.781 / 201,453,568 | 6.625 / 197,582,848 |

No matrix grade crossed 20 s. On the slowest (L10 solution warm, 7.922 s), `plan` was the longest timed command at 3.437 s, followed by `show` at 1.640 s. The largest observed peak was 208,605,184 bytes.

## Full suite: one run, no fail-fast

```powershell
$env:QUEST_WHOLE_GAME = '1'
$xml = Join-Path $evidence 'r3-full.xml'
$log = Join-Path $evidence 'r3-full.log'
$env:PYTEST_ADDOPTS = "-s --durations=20 --junitxml=$xml"
.\tools\tasks.cmd test --all *> $log
```

**Launcher wall: 1,772.10 s (29 min 32.10 s); exit 1.** There was no `-x` or `--maxfail`. After the test items, `_pytest\junitxml.py:644`, `open(self.logfile, "w", encoding="utf-8")`, raised `PermissionError: [Errno 13] Permission denied`. The path inside `PYTEST_ADDOPTS` was not quoted for pytest's argument parser: it stripped the Windows backslashes and attempted a filename at the root of `C:` instead of the session folder. This is my invocation error, not a Terraform deadline, a failed game assertion or a reason to grant access. No XML, official pytest pass/time summary or durations table was emitted.

The preserved terminal output contains 308 pass dots, no failure/error item markers, and all three `Disposable chapter run complete.` lines. A subsequent **collection only**, not a second test run, independently confirmed the item count and the fast/full split:

```powershell
Remove-Item Env:\PYTEST_ADDOPTS -ErrorAction SilentlyContinue
.\.tools\python\python.exe -m pytest --collect-only -q -p no:cacheprovider -m 'not slow'
# 252/308 tests collected (56 deselected) in 2.38s
```

**Time budget:** use `.\tools\tasks.cmd test` (252 items) on routine edits and keep `.\tools\tasks.cmd test --all` (all 308, including the 56 slow items) as the serial acceptance gate. On this run the 47 campaign grades alone took 673.612 s; 48 non-safety negative fixture grades took a further 715.451 s. Those two disjoint groups already total **23 min 9.063 s**, before client work or other tests. The 12-minute target was not met. The fast suite's standalone wall time was not measured. No rejection tests should be removed and grades should not be parallelized against the shared checker.

**Slow individual grades in the full run:** Expert L02 21.734 s and L06 20.390 s both passed. The following expected `checks/fail` rejections also took over 20 s: L05 `wrong-policy` 24.656; B03 `no-description` 21.906; L06 `one-call` 20.625; L07 `would-replace` 25.094; B04 `delete-only` 21.328 and `new-address` 21.750; B05 `flat-only` **20.672 s / 196,636,672 bytes**. The suite logged totals, not per-command timings for those individual runs. `checks` is the verdict stage, not evidence that checks took the most time. In the separately traced cold/warm B05 `flat-only` pair, `plan` was the longest Terraform command (2.797 / 2.641 s); that does not establish where the later 20.672 s went. No timeout or retry is counted as a correct rejection. If profiling confirms that cost persists, a candidate for reviewer consideration is an early structure rejection on **Apply** for a B05 repair with no module calls, after admission and receipt validation, preserving the diagnostic and real plan previews; every eligible repair must still prove the four moves and identities. No grading change was made.

## All-tier campaign and replay

These are actual HTTP grades from the Godot client using three fresh disposable saves. Each recorded **15/15 quests**, reached the Chapter 5 closing journal, verified its stats against the save, and reopened it from settings.

| Tier | Final XP / hints | Grading s by chapter, 1 through 5 | Cumulative grading s at ending | Including post-ending replay |
| --- | ---: | --- | ---: | ---: |
| Guided | 216 / 10 | 25.423 / 41.423 / 36.376 / 32.328 / 34.985 | 170.535 | 170.535 |
| Standard | 328.5 / 10 | 39.422 / 48.797 / 50.203 / 39.218 / 42.468 | 236.530 | 253.592 |
| Expert | 450 / 0 | 59.562 / 51.376 / 57.062 / 38.360 / 43.125 | 249.485 | 249.485 |

L09 / L10 / B05 grades in seconds: Guided **11.032 / 11.906 / 12.047**; Standard **12.984 / 14.531 / 14.953**; Expert **15.219 / 13.484 / 14.422**, all `checks/pass`. Standard's cumulative time at the ending also includes an earlier L03 replay (16.422 s), which is excluded from the per-chapter numbers. After the ending, the Standard B05 replay passed in **17.062 s** with unchanged XP and completed list and no second automatic ending. Both two-file drafts were checked on disk. This was not a human playthrough.

## Inherited evidence and remaining gate

On the unchanged implementation, `.\tools\tasks.cmd setup` verified the Windows job limits and portable tools, and `.\tools\tasks.cmd lint` reported `All checks passed!`, `34 files already formatted`, `Success: no problems found`. The prior `.\.tools\python\python.exe -m tools.compare_ch1_api be10b8e af446c8 --state` reported **370 identical requests and byte-identical HTTP status/body pairs**, using deterministic worker fixtures for wire compatibility, not real grades. The exact API diff, original five measured probes and focused tests are in `report-M7a.md` and the feasibility decisions in `docs\DECISIONS.md`; these were **not** rerun for r3. The probes showed real replacement, a real destruction-guard failure, a masked wrong name, an explicit dependency in configuration (not proof of execution order), and four identity-preserving module moves. The guild incident and seed are staged; no player-influenced `apply`, CLI import or state mutation was run. Pins and the 30 s, 512,000,000-byte, 8-process and 100,000-byte limits are unchanged.

**Gallery not run for r3.** The four previously inspected partial frames remain at `docs\captures\M7a`; there is no new r3 gallery and the ten inspected key frames have not been delivered. M6 frame `05-L07-fixture-state.png` shows Guided, not Expert. The successful headless campaigns do not verify the windowed layout or visible tier captions.

The raw `r3-calibration.log`, `r3-pairs.log` and `r3-full.log` are in `$evidence`; the full log SHA-256 is `5f654c0a4124e67409a3d52ef451e03ca87e745a7879f5fce020920a290ea921`. **Reviewer action:** authorize a fresh task for one full invocation with just `PYTEST_ADDOPTS='-s --durations=20'` (no optional XML argument), then the windowed gallery if it exits zero. No permission change, timeout increase or product fix is indicated by the reporter error. No M7b work started.
