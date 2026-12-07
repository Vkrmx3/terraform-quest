# M7a-r4 hand-off: windowed gallery and fast-suite timing

**The gallery exited 0, all 30 emitted PNGs were opened and inspected, and ten key frames are committed. The fast suite exited 0: 252 passed in 81.07 s, 90.47 s launcher wall.** All 24 visible tier selectors matched the active tier. One readability issue is visible in the committed gallery: at 960x640 the closed B05 answer selector cuts off the end of a long answer. No fixed controls overlapped in the tested layouts.

The reviewer accepted the Chapter 5 functional work in `review-M7a-r3.md`. The gallery ran at `22759606162ba522d2044238a48447ceae017314`; the fast suite ran at gallery commit `aa5997206ed24911a0d89c62b22ba3349d21b346`. Gate decision: `6f4bbf229d2e562b5d5efaf9ccd3a1adf5f5a5cc` (`docs\DECISIONS.md`). The game/grader is unchanged from `af446c85fc803bef9d5b839dbd8ffe8f61780de6`. No feature, dependency, product limit or owner save changed. No B05 early rejection was implemented.

## Windowed run

Unelevated Windows, 2026-12-07 UTC. Initial samples at 20:05:32/36/40: 2,132,496,384 / 2,115,743,744 / 2,147,688,448 available bytes, 11.2% / 34.1% / 28.6% total CPU. The spike did not persist. Immediately before launch, at 20:06:47/51/55: **2,134,052,864 / 2,127,802,368 / 2,133,049,344 bytes**, **8.6% / 7.0% / 10.9% CPU**. The 2 GB/under-30% gate passed. No matching Godot, Terraform/provider, TFLint, Python, pytest, Uvicorn or uv workers were found or stopped. Port 8765 passed an exclusive loopback bind before launch and after testing; no worker was left running.

From the repository root, with a previously nonexistent destination:

```text
.\tools\tasks.cmd play --chapter 5 --screenshots "D:\IP\Proof of Concepts\Terraform-Quest\docs\captures\full\M7a-r4"
L09 Preview replacement: checks/fail; 11.641 s; peak job 200650752.0 bytes
L09 Apply starter: checks/fail; 12.282 s; peak job 204505088.0 bytes
L09 Apply reference (capture profile): checks/pass; 11.547 s; peak job 201314304.0 bytes
L10 Apply starter: checks/fail; 10.453 s; peak job 201506816.0 bytes
L10 Preview moves: checks/pass; 11.594 s; peak job 197472256.0 bytes
L10 Apply reference (capture profile): checks/pass; 10.766 s; peak job 202887168.0 bytes
B05 Apply starter: checks/fail; 11.234 s; peak job 201224192.0 bytes
B05 Apply reference (capture profile): checks/pass; 12.547 s; peak job 195772416.0 bytes
Window captures complete; disposable profile only.
Captured game PNGs: D:\IP\Proof of Concepts\Terraform-Quest\docs\captures\full\M7a-r4
```

Launcher wall **165.89 s**, exit **0**. Each expected failed grade above is an actual grader verdict, not a harness failure. Only the Godot viewport was captured. A recorded placement fixture opened Production; the three passing repairs, three requested hints and final **43 XP / 3 of 15 quests / Guided** came from that disposable save. This is different from the three 15/15 campaign saves and Standard replay in r3.

## Inspection of every PNG

Window/PNG sizes: **A** = 960x640 / 960x640; **B** = 971x692 / 971x647; **C** = 1152x648 / 972x648; **M** = maximized 1920x991 / 1486x991. Godot preserves the viewport aspect ratio. Each state underwent geometry checks at all four sizes before saving one PNG at the indicated size. The second tier entry below is what was visible in the pixels, compared with the harness's logged active tier, not inferred from the filename. The five village HUD frames have no selector; the closing journal prints the tier as text.

Source basenames are in `docs\captures\full\M7a-r4`, which stays ignored. The last column names the ten committed copies in `docs\captures\M7a` (all basenames omit `.png`). Every copy's SHA-256 matched the opened original. The four partial filenames were replaced; Git recognizes the freshly captured, byte-identical Standard starter as a rename.

| Source frame | Size | Active / visible selector | What the image shows | Committed as |
| --- | --- | --- | --- | --- |
| `01-production-header` | A | Guided / none | Broken span, Bridgewright, 0 XP and 0/2 rebuilt; dialogue fits. | |
| `02-L09-guided` | A | Guided / Guided | Story, commented starter and included identity hint. | |
| `03-L09-standard` | B | Standard / Standard | Two bucket declarations, optional hint; both controls and goal fit. | `01-L09-standard` |
| `04-L09-expert` | C | Expert / Expert | Empty editor; no hint panel. | |
| `05-L09-replacement-plan` | C | Guided / Guided | Output names the span and shows 1 to add, 1 to destroy. | `02-L09-replacement-plan` |
| `06-L09-failed-971x692` | B | Guided / Guided | The failed Apply explains the wrong name; the second hint does not cover it. | |
| `10-L09-rebuilt` | A | Guided / none | Straight span, 10 XP, 1/2 rebuilt; next keeper visible. | |
| `11-L10-guided` | A | Guided / Guided | Root file selector, two old declarations and included hint. | |
| `12-L10-standard` | B | Standard / Standard | Dev/prod names wrap in the editor; neither line disappears. | |
| `13-L10-expert` | C | Expert / Expert | Empty root editor with file selector; no hints. | `03-L10-expert` |
| `13b-L10-child-blueprint` | C | Guided / Guided | Child path and starter comment visible. | |
| `14-L10-failed-971x692` | B | Guided / Guided | Second hint and `Failed stage: checks` visible together. | |
| `16-L10-move-preview` | C | Guided / Guided | Child code, both old-to-new addresses and 0 add/change/destroy. Top stage line is partial inside scrolled output. | `04-L10-move-preview` |
| `18-L10-rebuilt` | A | Guided / none | 19 XP, 2/2 rebuilt, boss to the west. | |
| `19-B05-ledger-keeper` | A | Guided / none | Ledger keeper's dialogue distinguishes names from addresses. | |
| `20-B05-guided-evidence` | A | Guided / Guided | Phase 1, flat structure, real four-destroy plan, hint and pager. Casebook paragraph C continues below the scroll edge. | |
| `21-B05-guided-causes` | B | Guided / Guided | Phase 2, first cause question; paragraph C again needs scrolling. | |
| `22-B05-guided-fix` | C | Guided / Guided | Phase 3, four starter declarations, included hint and repair action. | |
| `23-B05-standard-evidence` | B | Standard / Standard | Phase 1 shows all three evidence sections, including the synthetic-ledger disclosure. | `05-B05-evidence` |
| `24-B05-standard-causes` | C | Standard / Standard | First cause question and evidence fit; optional hint stays separate. | |
| `25-B05-standard-fix` | A | Standard / Standard | Phase 3 editor and repair button visible; both investigations passed. | |
| `26-B05-expert-symptom` | A | Expert / Expert | Symptom only, no evidence or hints; collect-evidence action visible. | |
| `27-B05-expert-evidence` | C | Expert / Expert | Collected structure and destructive plan now visible; no hints. | |
| `28-B05-expert-causes` | M | Expert / Expert | Phase 2, question 1/3; casebook, question, pager and result do not collide. | |
| `28b-B05-state-mv-question` | M | Expert / Expert | Phase 2, question 3/3 asks how the older `state mv` approach differs. | `07-B05-state-mv-question` |
| `29-B05-expert-fix` | B | Expert / Expert | Four starter bindings, file selector and refactor action; no hints. | |
| `30-B05-incorrect-match` | A | Guided / Guided | Recheck feedback is readable. The long selected answer loses its ending in the closed dropdown. | `06-B05-incorrect-match` |
| `31-B05-failed-971x692` | B | Guided / Guided | Phase 3 failed Apply: starter, second hint and the diagnostic requiring module calls. | `08-B05-failed-apply` |
| `35-B05-defeated` | A | Guided / none | 43 XP, defeated banner, three named places and keeper confirmation. | `09-B05-defeated` |
| `36-chapter-ending` | A | Guided / none; text `Tier: Guided` | Closing journal: 43 XP, 3 hints, 3/15 quests and one-time rewards. | `10-closing-journal` |

**Readability:** at 960x640 the closed answer in frame 30 shows `...four creates propose` rather than the full `...four creates proposed`. This is a real label truncation, not another control covering it. The Guided casebook is marked "scroll to read"; in 20/21 its last paragraph is partly below the edge, and in 30 it is visible after scrolling. At 1152x648 frame 16 deliberately scrolls the output to the moves; the two bindings and zero-change total fit, but the first stage line at the top is cut. Wrapped HCL identifiers and slightly softer text at the two scaled window sizes are less easy to scan than the native image. The maximized cause questions and the closing journal remain legible. Apart from the selected answer, no fixed control or journal text was obscured at the tested sizes. No UI change was made.

## Fast suite and release decision

```powershell
$env:PYTEST_ADDOPTS = '-s --durations=20'
.\tools\tasks.cmd test
# 252 passed, 56 deselected in 81.07s (0:01:21)
```

One invocation, **exit 0; 90.47 s launcher wall**. The three longest calls were offline cached setup (12.99 s), the worker-and-child deadline check (8.02 s), and fast headless save/feedback (5.27 s). `test` is the routine gate. `test --all` remains the serial release gate because the additional real negatives and client campaigns cannot be established by the fast checks. **It was not rerun.** The accepted r3 functional evidence remains 308 pass markers in **29 min 32.10 s** launcher wall, over the 12-minute target, with exit 1 from the optional XML reporter, not a failed test item.

## What was running during the seven slow r3 rejections?

**No project Godot client was running for any of the seven. Other heavy processes: unknown for each.** They are `test_levels.py::test_submission` cases, driven serially by pytest's in-process API client and a bounded Terraform job, not by the game. The last Godot test waited for its child and printed its measurements at `r3-full.log` lines 128-129; the seven rows appear later at lines 164-189. No gallery or second suite ran alongside them. The 96,747,520-byte Godot working-set sample at line 129 belongs to the earlier client test, not to these fixtures. By contrast, the two additional slow *passing* grades (Expert L02 21.734 s and Expert L06 20.390 s) really did have headless Godot as their submitting client.

| Rejection | r3 full s | Isolated cold / warm s | Isolated evidence |
| --- | ---: | ---: | --- |
| L05 wrong-policy | 24.656 | 7.406 / 7.203 | M5b |
| B03 no-description | 21.906 | 7.250 / 7.078 | M5b |
| L06 one-call | 20.625 | 7.063 / 8.406 | M5b |
| L07 would-replace | 25.094 | 8.625 / 8.296 | M6 |
| B04 delete-only | 21.328 | 5.437 / 5.203 | M6 |
| B04 new-address | 21.750 | 6.031 / 5.907 | M6 |
| B05 flat-only | 20.672 | 6.328 / 6.187 | M7a-r3 |

**Hypothesis, not a diagnosis:** the slowdown across unrelated fixtures, compared with their isolated results and the faster M6 full run for the six older cases, is consistent with varying CPU or I/O availability during sustained serial grading on the shared machine. All seven gave the intended `checks/fail`; their job peaks were 190,865,408 to 209,334,272 bytes, well below the 512,000,000-byte cap. This does not identify a competing program or rule out runner overhead. There are no per-grade host/process, paging or disk samples from those moments, nor per-command timings for those seven full-run calls. Idle samples before a run cannot establish what else was running later. Grader optimization remains deferred pending profiling.

The full gallery remains locally available at `docs\captures\full\M7a-r4`. Raw `r4-window.log`, `r4-fast.log` and the earlier `r3-full.log` are in the session evidence folder named in `report-M7a-r3.md`. No human playthrough, accessibility certification or M7b work is claimed. The two requested checks are complete for reviewer disposition; the clipped answer is documented rather than silently fixed.
