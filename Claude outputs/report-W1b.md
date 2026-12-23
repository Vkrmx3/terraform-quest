# W1b hand-off: five districts and their crises

**Ready for review, not self-accepted.** All fifteen reference solutions passed through the built page in installed Edge. The final fast, full, browser and build gates passed on unelevated x64 Windows. Nothing was run against the owner's browser profile. No push, checker change, `terraform apply`, cloud call, ending or W1c work.

Tested local commit: `1109d27bf4f8959d86d2368ec916bffefb21ffd2`. `739c1e6` recorded the reviewer's W1a verdict and W1b assignment unchanged; `a1e468a` implemented the map, crises and migration; `00a641b` recorded the Vault contract and decisions; `eb722f9` added the campaign journeys; `d59d414` archived the ten inspected frames; `1109d27` corrected a test-only claim-label assertion.

## What changed for a player

- **Map:** the curriculum specifies two levels followed by one crisis; the W1b task explicitly makes the preceding boss the next district's gate. Implemented the strict sequence L01, L02, B01 through L09, L10, B05. Both regions going green makes the local crisis parcel amber; clearing it turns the parcel green and enables the next district. B05 is playable and ends in an ordinary cleared marker. The full atlas shows all five named districts. Native district buttons open three-marker detail maps; the phone atlas stacks districts rather than making fifteen tiny targets or requiring pointer-only panning.
- **Crises:** one screen and one engine for all five. Guided gets story, concept, log and first hint; Standard gets its log but no hint until asked. Expert gets the symptom and requests the log explicitly. Evidence and diagnosis submit *the player's* choices and the issued tier/phase receipt. On rejection the real message appears above plain-language guidance, with choices still editable. Phase 3 uses the same CodeMirror workbench as a level, with Plan, Apply, per-file starter restore and full checker output. Plan never claims. Only a passing final Apply awards 25/37.5/50 XP, once across tiers. Normal levels award 10/15/20.
- **Save v2:** migrate v1 under the original localStorage key without losing tier, the actual XP balance after hints, claims, hints or empty drafts; no new claim is inferred. V2 supports half-XP and stores a checked chapter unlock, per-tier/file drafts, player selections by phase, and the receipts the checker issued. A bookmarked crisis reopens its last sheet using the preceding receipt and player submission. Old server receipts require re-entry, not a local override; drafts stay intact. Restarting a crisis keeps the player's drafts. Export/import remains capped at 200,000 bytes; denied browser storage is visibly in-memory only.
- **Only the missing workbench pieces were added:** editable root/child file selector for L06, L10 and B05; child-only editor and read-only signed root caller for B03; disposable state list/show for L07; lock-choice selector submitted as `lock-answer.txt` for L08. The Vault preview is labelled structural, and a claim requires a real passing `validate` and final `checks`, not a pretend plan. For ordinary levels a Terraform configuration error is labelled **Terraform diagnostic**, not presented as evidence that a separate `terraform validate` CLI command ran.
- No question answer keys, reference fixtures or Terraform interpreter in the browser bundle. Only the test driver reads the existing reference content. Architecture decisions are in `docs\DECISIONS.md`.

## Commands and outcomes

From the repository root using the portable tools. Native task commands were run through `cmd.exe /d /c`; the equivalents below work directly in PowerShell. Output excerpts are the actual result lines.

| Command | Output |
|---|---|
| `.\tools\tasks.cmd setup` | `Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1.` `Windows job limits verified.` Reused verified Node.js 24.24.0, `added 30 packages in 12s`, Vite `built in 2.33s`; exit 0. |
| `.\tools\tasks.cmd lint` | `All checks passed!` / `35 files already formatted`; formatting, TFLint and content checks exited 0. |
| `.\tools\tasks.cmd test` | `256 passed, 76 deselected in 124.27s (0:02:04)` |
| `.\tools\tasks.cmd test --all` | `332 passed in 641.05s (0:10:41)` |
| `.\tools\tasks.cmd web-build` | `tsc --noEmit && vite build`, Vite 7.3.8, `21 modules transformed`, `built in 3.13s`; exit 0. |
| `.\tools\tasks.cmd web-test` | Node save tests `pass 6`, `fail 0`, `duration_ms 535.9023`; Edge `Running 7 tests using 1 worker`, `7 passed (7.9m)`. No retries. |

Final browser run: Edge **159.0.4402.72**, isolated contexts, ephemeral loopback checker, no external application requests. The fresh campaign took **4.1 minutes** and finished at **315 XP**; the whole save then survived export and import into a second empty context. Chapter 1 ran end to end on Guided, Chapter 2 on Standard, Chapter 3 on Expert, Chapter 4 on Guided and Chapter 5 on Standard. Three additional tier journeys each graded both Foundations levels on all of bad Apply, good Plan and good Apply. Standard initially received neither an API hint nor a revealed UI hint; explicitly asking revealed layer 1. Expert had no hint control.

**Recovery and negatives:** deliberately wrong B01 evidence and diagnosis stayed on their sheets with zero XP/claim changes. A phase-2 reload kept a partial selection and the blank selections; a phase-3 reload kept an edited HCL note. A nonpassing B01 repair failed at `checks` in 11.344 s and remained editable. A valid B01 preview (12.360 s) and L08 structure preview (5.328 s) did not claim. B04 was restarted from diagnosis; its previous selections survived and the server still required both phases. B05's two files survived a reload and the actual `/fix` payload was checked. The B03 repair payload contained only its editable child file.

### Real reference Apply times

`elapsed_s` from the last successful run's checker response, not total browser interaction time. All fifteen returned `passed: true` and a final passing `checks`. There were 18 real grade requests in this campaign and another 18 in the three two-level regression journeys. Multiple-choice replies are not counted as grades.

| Chapter | Tier | First level | Second level | Crisis |
|---|---|---|---|---|
| Foundations | Guided | L01 Storehouse: 9.359 s | L02 Signpost Square: 10.547 s | B01 Phantom Bucket: 13.579 s |
| Wiring | Standard | L03 Road Network: 12.047 s | L04 Gatehouse: 15.437 s | B02 Circular Gate: 16.250 s |
| Scale | Expert | L05 Barracks: 15.594 s | L06 Workshop: 14.609 s | B03 Broken Module: 14.531 s |
| State | Guided | L07 Archives: 17.047 s | L08 Vault: 4.641 s | B04 Drifted Vault: 6.391 s |
| Production | Standard | L09 Broken Bridge: 13.172 s | L10 Guild Hall: 7.110 s | B05 Legacy Monolith: 7.188 s |

**Entire `web\dist`: 336,893 bytes raw; 112,257 bytes gzipped** (sum of all six files, compressed separately with Python gzip level 9 and `mtime=0`; target under 350,000). Includes the editor and CodeMirror, not just the entry chunk. The three regression journeys measured navigation start to interactive map at 138.6, 102.1 and 83.0 ms; these are three local samples, not a device benchmark.

```powershell
.\.tools\python\python.exe -m tools.compare_ch1_api 60ec867360bd01dc2fb62166437d1a11c25f9d63 1109d27bf4f8959d86d2368ec916bffefb21ffd2 --trials
# 530 identical requests and byte-identical HTTP status/body pairs.
git --no-pager diff --exit-code 60ec867360bd01dc2fb62166437d1a11c25f9d63 1109d27bf4f8959d86d2368ec916bffefb21ffd2 -- ':(glob)validator/*.py'
# No output; exit 0.
```

The comparison uses the existing deterministic HTTP fixtures, not a claim that two live runs have identical timing fields. Real grading was verified separately above. Spot-check: `validator\winjob.py` still sets `SECONDS = 60`, `MEMORY = 512_000_000`, `PROCESSES = 8`; `validator\inputs.py` still sets `MAX_BYTES = 100_000`. AWS 3.76.1 and Terraform 1.9.8 remain pinned. No changes to the CPU limit, runner, API or quest specs.

## Visual inspection

Opened **all ten** native PNGs in `docs\captures\W1b`. The second campaign produced byte-identical copies of all ten.

| Frame (tier in filename) | What was visible |
|---|---|
| `01-guided-B01-phase1-evidence-1152x648.png` | Symptom, phase banner, real incident log and unanswered findings. Longer evidence scrolls. |
| `02-guided-B01-phase2-retry-1152x648.png` | Player choices and the checker's rejection above the plain-language retry instruction. |
| `03-guided-B01-phase3-repair-1152x648.png` | Phase 3 with the repair goal, HCL editor and restore control. |
| `04-guided-foundations-boss-cleared-1152x648.png` | Three green markers, Wiring available, three later districts still hatched. |
| `05-standard-B02-crisis-cleared-37.5XP-1152x648.png` | Passing Apply, +37.5 XP and a Standard hint still unrevealed. |
| `06-expert-B03-readonly-callers-1152x648.png` | Signed root caller readable separately from the editable child. |
| `07-guided-L07-fixture-state-1152x648.png` | Actual fixture address, state list and show, alongside the archive instructions. |
| `08-standard-L10-multifile-refactor-1152x648.png` | Guild Hall, active root file selector, module calls and moved block. |
| `09-standard-full-five-chapter-atlas-1152x648.png` | All five named districts, their places and cleared statuses on one desktop atlas. |
| `10-standard-full-five-chapter-atlas-390x844.png` | All five cards and their status text fit the phone viewport without horizontal clipping. |

## Failures and limits of verification

An intermediate TypeScript build rejected an imprecise migration cast; the migration now constructs typed fields and the production build passed. An initial piped fast-suite invocation exited `0xC000070A` before emitting pytest output; the native wrapper subsequently completed both suites. The first `web-test` passed the entire campaign but failed three regression assertions: raw DOM text joined `Storehouse` and `Claimed`, although the accessible button name was `Storehouse Claimed`. The fix asserts the two actual accessible button names and enabled state, without changing the product or weakening the unlock checks. The complete final rerun passed.

No human playthrough, physical phone, screen reader, other browser, static deployment, clean-machine install or Codespace was verified in W1b. Tested same-checker boss reloads, explicit restart, and stale *hint* recovery; did not terminate/restart a live checker midway through a boss. No 45-minute unaided learning claim. The owner has no synthetic progress. No outstanding decision or known failing W1b gate; awaiting the reviewer's verdict.
