# W1c hand-off: from placement to the closing survey

**Ready for review.** In installed Edge, a fresh charter went from the adaptive quiz through all 15 quests, one failed and one successful veteran trial, the ending, replay, export and import. The campaign used the keyboard and the real loopback checker. All six requested commands passed. No owner progress was created; nothing was applied, deployed or pushed.

**Tested code:** `cf7c2be8f8821fbe6b0a4a020dec20cf6d192fb0`. **Captures and measurements:** `9e711c7a2f38d80efa2dd944498afbfbb0fd6822`. Earlier commits: `c21f428` recorded the reviewer's W1b verdict and new assignment unchanged; `e74fdba` implemented W1c and save v3; `afac12d` documented the decisions; `6431810` added Edge journeys and darkened fog labels.

## What changed for players

- **Placement and saves.** Six misses recommended Guided in Foundations; six hits recommended Expert in Scale. An Expert player could still enter the earlier districts with zero claims and zero XP. Retaking for Guided did not relock Scale. Skip starts on Guided in Foundations. The client follows the checker's `intended_chapter` and retains its unchanged historical `starting_chapter: 1`. An unfinished quiz is transient; no answer key is shipped. V1 and v2 migrate in the original slot. An Edge v2 fixture kept all five claims, 85.5 XP, its drafts, hints and partial crisis. Importing 200,001 bytes was rejected without replacing the save.
- **Spellbook and field journal.** Unmet concepts show only their names; learned entries use the existing Guided explanation and link to the quest. Reading does not purchase hints. The journal distinguishes regions, crises and trials and shows the first-clear tier, gross XP and explicit hints requested; the free Guided hint is excluded. Historical tier and award are **Not recorded** when the old save did not contain them. There was no journal, spellbook or ending API to reuse: these screens use existing public content and the local ledger. All 15 concept groups (48 labels) matched the level files, and none of the 21 placement prompts was present in the compiled JavaScript.
- **Trials and ending.** Claiming L02, L03, L06, L07 or L09 exposed its optional trial in the corresponding district. The L02 Guided trial failed at `checks` in 11.516 s without changing XP or base progress, then passed in 11.687 s for +5 XP. Trial files and hints are separate from base quests; rewards are once across tiers. After B05, the ending showed 15/15 claims, one trial and one explicit hint: **315 base XP + 5 trial XP - 1 hint = 319 XP**. Its award mix was Guided 7, Standard 6, Expert 3 (trial included). Harder-tier replay and export/import into another empty browser context preserved progress.

## Commands and outcomes

Run from the repository root on unelevated x64 Windows. Each task below was invoked as `cmd.exe /d /c "tools\tasks.cmd <task>"`. The Python suites and the two real Edge suites ran serially.

| Task | Actual result |
|---|---|
| `setup` | `Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1.` `Windows job limits verified.` Verified the existing Node.js 24.24.0 installation; `added 30 packages in 11s`; production build `built in 2.96s`. |
| `lint` | `All checks passed!` / `35 files already formatted`; exit 0. The new Python projection and test fixture helper also passed Ruff. |
| `test` | `256 passed, 76 deselected in 130.16s` |
| `test --all` | `332 passed in 1039.24s` |
| `web-build` | Final `tsc --noEmit && vite build`: Vite 7.3.8, `23 modules transformed`, `built in 2.47s`. |
| `web-test` | Final: Node `pass 9`, `fail 0`, `duration_ms 602.8685`; Edge `Running 10 tests using 1 worker`, `10 passed (9.7m)`. No retries. The first run also passed, `10 passed (8.9m)`; inspection, not a failing assertion, prompted the atlas correction below. |

**Grading times.** Each Edge run made 38 real grade requests: 20 in the campaign and 18 in the three Chapter 1 tier journeys. In each, 30 passed and eight intentionally failed at the expected stage. All returned HTTP 200; no sandbox timeouts. Every checker `elapsed_s`, including previews and negative cases, is in [the first run](../docs/measurements/W1c/edge-grades-first.csv) and [the final run](../docs/measurements/W1c/edge-grades-final.csv). The ranges were 3.766-13.765 s and 5.406-18.171 s. The final keyboard campaign took **4.7 minutes**; this is a fixture-driven run, not a learning-time estimate.

| Final campaign tier | First level Apply | Second level Apply | Crisis Apply |
|---|---|---|---|
| Guided | L01 11.203 s | L02 11.609 s | B01 9.922 s |
| Standard | L03 15.047 s | L04 12.047 s | B02 10.297 s |
| Expert | L05 9.969 s | L06 8.906 s | B03 11.000 s |
| Guided | L07 14.672 s | L08 7.062 s | B04 8.031 s |
| Standard | L09 9.625 s | L10 10.625 s | B05 10.062 s |

The [Python timing file](../docs/measurements/W1c/python-grade-cases.csv) covers all 13 fast and 88 full one-grade cases, including all five trial positive/negative pairs, the CLI alternative and the disabled-backend check. These are **pytest case wall times, including fixture and HTTP/process overhead**, not checker-only `elapsed_s`: 0.997-2.373 s fast, 1.264-26.443 s full. The exact extra environment option was `$env:PYTEST_ADDOPTS="--junitxml=.tools\w1c-$kind-2a725239.xml -o junit_logging=out -o junit_log_passing_tests=true"` for `fast` and `full`. Pytest emitted case durations but no passing stdout in either XML. The inner checker times for those Python invocations were not retained.

**Compatibility and budget.** These commands targeted the W1b baseline and the final W1c code, not the earlier W1b comparison:

```powershell
.\.tools\python\python.exe -m tools.compare_ch1_api 1109d27bf4f8959d86d2368ec916bffefb21ffd2 cf7c2be8f8821fbe6b0a4a020dec20cf6d192fb0 --trials
# 530 identical requests and byte-identical HTTP status/body pairs.
git --no-pager diff --exit-code 1109d27bf4f8959d86d2368ec916bffefb21ffd2 cf7c2be8f8821fbe6b0a4a020dec20cf6d192fb0 -- ':(glob)validator/*.py'
# No output; exit 0.
```

The comparison uses deterministic HTTP fixtures, not two live Terraform clocks. No validator, quest spec or tool pin changed. Job limits remain 60 s, 512,000,000 bytes, eight processes, one CPU and 100,000 submission bytes. All six dist files together, including CodeMirror: **356,525 bytes raw; 118,761 bytes gzipped** (per-file gzip level 9, `mtime=0`; target 350,000 gzipped). The already locked `@lezer/highlight` 1.2.5 was made direct for the editor palette; no quiz fixtures or test tooling entered `dist`.

## Accessibility and visual evidence

Edge **159.0.4402.72** ran from disposable contexts. The campaign used Tab/Shift+Tab, Enter/Space, arrow keys and text insertion; Tab left CodeMirror for Plan. Assertions checked focus indicators on traversed controls, the destination focus and new polite live-region text for screen and result transitions, English page language, and banner/main/footer landmarks. The application made no off-origin requests in the observed journeys. Keyboard activation opened the native import picker; Playwright supplied the file and accepted the browser's confirmation.

The [contrast evidence](../docs/measurements/W1c/edge-contrast.csv) contains **19 groups, 33 paint-pair observations** from computed colours: linearized sRGB relative luminance, with transparency composited and the worst gradient stop considered. Minimum measured text **4.99:1** (fog pin; AA 4.5), control boundary **4.54:1** (Plan; required 3), Plan focus ring **8.56:1**. The previously marginal fog-strip text measured **5.71:1** after the colour correction. Editor syntax measured at least **7.04:1**.

With reduced motion off, the real busy checker spun and a fresh claim animated; with it on, neither animation ran. The [native zoom and layout measurements](../docs/measurements/W1c/edge-accessibility.json) show 200% Edge zoom, not pinch or CSS scaling: CSS viewport **1256 to 628**, DPR **1 to 2**, outer width **1280 unchanged**, visual viewport scale **1**. At that zoom the quiz skip, full atlas, district, editor and Apply control remained reachable without horizontal page scroll. Only the test's closed disposable Edge profile was configured.

Opened **all 10 final native PNGs** in [docs/captures/W1c](../docs/captures/W1c), as well as the ten preliminary frames before the route correction. The preliminary desktop route reached Production before State. The corrected route now traces the actual island outlines in curriculum order at both desktop sizes; the phone stacks the same five native buttons in that order. The three final atlas frames come from the earned campaign after B02, not an injected save.

| Final frame | What was visible |
|---|---|
| 01 Guided quiz | First question, selected response, visible focus, Submit and Leave. |
| 02 Expert result | Six answers recorded, Scale / District 3, 0 XP and Enter recommended district. |
| 03 Guided spellbook | Storehouse explanation and revisit link; later concepts named without explanations or links. |
| 04 Standard journal | L02's paid hint, B02's +37.5 XP and a separate +5 XP veteran trial entry. |
| 05 Guided veteran trial | Optional/harder L02, shared editable workbench, Plan and Apply at the 19 XP starting balance. |
| 06 Standard ending | Five-island illustration, balance, tier mix, no-cost/no-deployment text and replay/journal actions. |
| 07 Standard atlas, 1152x648 | Two green cleared islands, Scale open and two hatched locked islands; labels covered 7.8-15.5% of the respective coastline bounding boxes. |
| 08 Standard atlas, 960x640 | Same states and corrected route, five labels and footer visible; labels covered 9.1-17.6%. |
| 09 Standard atlas, 390x844 | Five stacked islands with the connecting route, readable status text and no sideways scroll; labels covered 15.4-29.6%. |
| 10 Guided keyboard focus | Distinct ring around Plan after tabbing out of the HCL editor; Apply remained adjacent. |

**Not verified:** no human or owner playthrough, physical phone, screen-reader speech/comprehension, other browser, high-contrast OS theme, or exhaustive accessibility certification. No fresh-machine/offline reinstall, full campaign at 200% zoom, live checker restart mid-quiz, static deployment or Codespace run. All five trial pairs were graded by Python; L02 was the one trial played through the browser. No 45-minute unaided-learning claim. No outstanding decision or known failing automated gate. Awaiting the reviewer's verdict.
