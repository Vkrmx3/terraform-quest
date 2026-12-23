# W2 hand-off: the first two regions without Terraform

**Ready for review.** Storehouse and Signpost Square played from a plain static file server on all three tiers. The final differential run had **zero browser passes on real-checker failures**, two conservative rejections, and no inconclusive grades. All requested commands passed. The other eight teaching regions, all five crises and all five veteran trials still require the real checker.

**Tested code:** `4cae0c8d34f11f17284e48b1768bba969e54fc49`. **Documentation:** `7e43229`. **Captures and timings:** `8ea289852d02f1115f20ddc9af206814cc968614`. Everything is local. No owner progress, push, deployment, repository creation or W3 work.

## What is and is not certified

The [fifteen-quest coverage table](../docs/DECISIONS.md#w2-what-a-static-page-may-claim) names the actual check types. L01 accepts one new bucket with the public literal name, regardless of its Terraform label. L02 recognizes the declared input, direct bucket binding, local literal tag map and output referencing the same bucket. It does not evaluate arbitrary HCL. L08 is also intentionally excluded: backend validation and a scored lock answer are not covered by this grammar.

The Vite build projects public notes for the spellbook, and public starters, goals, hints and certified rule shapes for L01/L02. The required bucket name and tag values are already in the public goals. The build checks the L02 server input's shape without exporting its value. Neither final bundle contained the private input, any of the 21 placement prompts or any of the 24 complete base/trial reference HCL files checked. No solutions, answer bank, Terraform binary or parser service are loaded by the static client.

| Final corpus | Reference | Existing bad | Generated mutations | Both pass | Both reject | Browser rejects, real passes | Browser passes, real rejects |
|---|---:|---:|---:|---:|---:|---:|---:|
| L01 | 1 | 6 | 26 | 13 | 19 | 1 | 0 |
| L02 | 1 | 7 | 32 | 17 | 22 | 1 | 0 |

Both references passed; all 13 bad fixtures failed at their expected real stage. Renamed labels, reordered blocks and attributes, CRLF, comments, whitespace and equivalent literal maps passed where appropriate. The two remaining differences are intentional and reproducible:

- **L01:** `bucket = trimspace(" village-storehouse ")` passed Terraform in 16.484 s. Static mode requires a literal, not a call.
- **L02:** `value = trimspace(aws_s3_bucket.sign.bucket)` passed Terraform in 11.968 s. Static mode requires a direct output reference, not a computed value.

The [final parity CSV](../docs/measurements/W2/parity-final.csv) records both verdicts, real stage, checker seconds and diagnostics for every submission. The initial gate exited 1 after [73 grades in 791.02 s](../docs/measurements/W2/parity-first.csv): it treated four real syntax/name rejections at `fmt` or `init` as inconclusive. The browser rejected all four. The fix was in the **test harness**, not the validator: recognize known Terraform diagnostics attributed to the player's `main.tf`, but not an unknown diagnostic, missing provider or timeout. [Five diagnostic replays](../docs/measurements/W2/parity-diagnostic-replay.csv) confirmed the distinction, followed by the complete successful rerun.

## Player and save behavior

The page probes same-origin `/health` once at startup and again only on request. The static tier journeys made no `/v1` requests. On each tier both quests rejected an incorrect blueprint, previewed a correct one without a claim, awarded 10/15/20 XP on first claim, and paid nothing for a repeat. Export/import preserved both `verified: "structural"` entries. Uncovered regions, crises and trials had an explanation and no grading control. Spellbook and journal worked; placement explained why it needs the checker instead of shipping answers.

In the cross-mode journey a real static export was imported into a fresh local origin. Import, reload and a passing Plan did **not** upgrade it. Taking the browser connection offline during Apply produced an error with no reward or silent fallback. Explicit rechecks switched to static and back; a simulated genuine `runner_unavailable` response kept local mode. A real Expert Apply upgraded L01 only, keeping its original Guided +10 award and the 18 XP balance; L02 remained structural. Reissuing the static hint history charged only for the new layer. The v3 migration retained an unknown historical tier/award, known awards, a trial, drafts and balance. A mixed imported charter's ending named only the still-structural region.

## Commands and measurements

From the repository root on unelevated x64 Windows. Real grading suites were not run concurrently. For the Python commands, `$env:PYTEST_ADDOPTS='-s'` retained the real checker timings.

| Command | Observed output/result |
|---|---|
| `tools\tasks.cmd setup` | Exit 0 in 108.33 s. Terraform 1.9.8, hashicorp/aws 3.76.1, TFLint 0.59.1; `Windows job limits verified.` Verified existing Node.js 24.24.0; `added 30 packages in 12s`; both builds passed. |
| `tools\tasks.cmd lint` | `All checks passed!` / `37 files already formatted`; exit 0. |
| `tools\tasks.cmd test` | `256 passed, 76 deselected in 132.06s (0:02:12)` |
| `tools\tasks.cmd test --all` | `332 passed in 786.32s (0:13:06)` |
| `tools\tasks.cmd web-build` | `tsc --noEmit && vite build`; Vite 7.3.8, `25 modules transformed`, `built in 6.52s`. |
| `tools\tasks.cmd web-build-static` | `tsc --noEmit && vite build --mode static`; `25 modules transformed`, `built in 6.75s`. |
| `tools\tasks.cmd web-test` | Final: Node `tests 14`, `pass 14`, `fail 0`, `duration_ms 1103.7495`; installed Edge 159.0.4402.72, `16 passed (10.1m)`, one worker, no retries. Command wall 613.57 s. The W1c keyboard campaign still completed all 15 quests and finished at 319 XP in 4.6 min. |
| `tools\tasks.cmd web-parity` | `73 grades in 740.97 s; browser pass / real fail: 0; safe rejections: 2; invalid or failed fixture gates: 0.` Command wall 745.48 s. The final copy edit did not change the parity driver, structural checker or rule projection. |
| `tools\tasks.cmd web-serve-static --port 0` | Plain server on its own loopback socket: project root 200 with app marker; `/health` 404; `/404.html` 200. Stopped the test server. |

All **332 checker-returned grade times** from these W2 runs are archived: [13 fast + 88 full Python](../docs/measurements/W2/python-grades.csv), 73 initial + 5 diagnostic + 73 final parity (above), and [40 preceding](../docs/measurements/W2/edge-grades-before-copy.csv) + [40 final Edge](../docs/measurements/W2/edge-grades-final.csv). These are actual `elapsed_s`, not pytest or browser case durations. Final parity range 1.063-29.375 s. Both Edge runs had 32 passing and eight deliberately failing real submissions. Final Edge range 4.766-15.312 s; L01's real upgrade Plan and Apply took 7.062 and 8.328 s respectively. The simulated connection loss returned no grade. The Python runner's separate deliberate 60 s kill test is not a player grade.

| Final build | Files | Raw bytes | Per-file gzip, level 9, `mtime=0` |
|---|---:|---:|---:|
| `web\dist` | 6 | 372,142 | 124,368 |
| `web\dist-static` | 7 | 372,832 | 124,814 |

[Every file measured](../docs/measurements/W2/bundle-sizes.csv); both totals are below 350,000 bytes gzipped, including CodeMirror. Edge loaded the static assets under `/Terraform-Quest/`. A real build with `QUEST_WEB_BASE=/districts/charter/` emitted that same-origin prefix in its assets and recovery page. For nested-path recovery, the test supplied the build's actual `404.html` at a missing URL, matching Pages' convention; unmodified Python `http.server` does not install a custom error document.

```
.\.tools\python\python.exe -m tools.compare_ch1_api cf7c2be8f8821fbe6b0a4a020dec20cf6d192fb0 4cae0c8d34f11f17284e48b1768bba969e54fc49 --trials
530 identical requests and byte-identical HTTP status/body pairs.

git --no-pager diff --exit-code cf7c2be8f8821fbe6b0a4a020dec20cf6d192fb0 4cae0c8d34f11f17284e48b1768bba969e54fc49 -- ':(glob)validator/*.py'
# No output; exit 0.
```

The wire comparison uses deterministic HTTP fixtures, not two live Terraform clocks. No validator, curriculum, pin or lockfile changed. Limits remain 60 s, 512,000,000 bytes, eight processes, one CPU and 100,000 submission bytes.

**Visual inspection and limitations.** Opened all [eight final native PNGs](../docs/captures/W2): Guided banner/placement and map; Standard spelling suggestion, +15 structural claim, Road Network unavailability and two-entry structural journal; Expert 390 px preview and unavailable crisis. Every frame names its tier. Two early spot checks and the eight preceding full-run frames were also opened. Inspection prompted a visible tier on scrolled results and a correction to the offline welcome text. Only frame 01 changed between the two full Edge runs. Three earlier static-only journeys initially failed because a test locator matched both the visible message and its screen-reader announcement; scoping it to the visible screen fixed the tests without removing the announcement.

No human or owner playthrough, physical phone, live Pages deployment, Codespace, fresh-machine install or exhaustive HCL equivalence proof. The network-loss test disconnected an isolated browser context, not another user's checker. No pending question or known failing acceptance gate. Awaiting the reviewer's verdict.
