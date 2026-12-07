# M7a hand-off: Production implemented; acceptance blocked

**Do not accept M7a on this run.** The Broken Bridge reference passed once
through the real API grader. Repeated grades then reached the fixed 30-second
deadline, including an unchanged Chapter 3 quest. Setup, lint, 39 focused
grader/API tests and the prior-chapter wire comparison passed. The full suite,
all-tier campaign, complete cold/warm matrix and ten-frame gallery did not.
There was no human playthrough and no change to the owner's save.

Tested implementation: `af446c85fc803bef9d5b839dbd8ffe8f61780de6`.
Feasibility: `4f902cf`; suite consolidation: `118c5d5`; grader, content and
fixtures: `c0a935c`; game and harness: `1e5399d`. The four inspected partial
frames are committed separately at `2d0dcfc`. Nothing was pushed.

## What is in the implementation

| Quest | Task and grading contract |
| --- | --- |
| L09 Broken Bridge | Restore the live span name, set `prevent_destroy`, and declare that the span depends on the anchor. Inspect the edge in Terraform's **configuration** and both bucket identities and no-ops in `resource_changes`. A masked wrong name does not pass. |
| L10 Guild Hall | Replace two flat buckets with dev/prod calls to the same `./modules/bucket` child. Check distinct original inputs and child bindings, both module addresses and exact root `previous_address` values, `["no-op"]` and unchanged bucket/ID before and after. |
| B05 The Legacy Monolith | Read the four-bucket flat structure and the actual destructive plan from a proposed rewrite **without moves**; diagnose duplication, address changes, `moved` and the older `state mv` approach. Phase- and tier-scoped receipts unlock two editable HCL files. All four originals must move and survive; a flat no-op, empty root or incomplete mapping cannot pass. |

Chapter 5 unlocks after B04 or from a recorded intended chapter of 5. The live
placement quiz still recommends at most Chapter 3. The code adds the three
keepers, travel, tier-specific drafts, first-completion rewards, replay and a
closing journal that reads recorded quests, tier, XP and hints. Save v4 already
represents these fields. The UI migration checks passed; the **real final
ending and replay were not reached** on this host.

The ledger and guild incident are synthetic. The replacement, destruction guard,
hidden mismatch, module fork and module moves below are real Terraform results,
not player completions. No `apply`, CLI `import`, `state mv`, `state rm` or
`force-unlock` is run. `state mv` is taught by a scored question. No state upload,
remote backend or cloud deployment is involved.

## Feasibility, before building the levels

`.\.tools\python\python.exe -m tools.probe_production` used fresh bounded jobs,
private workspaces, Terraform 1.9.8, AWS 3.76.1, backend-disabled init, a
read-only dependency lock and `plan -refresh=false`.

| Fixed case | Observation | Seconds / peak committed bytes |
| --- | --- | ---: |
| `replace` | Anchor no-op; span `["delete","create"]` on the wrong name. | 19.000 / 186,064,896 |
| `prevent` | Real `Error: Instance cannot be destroyed`, naming `lifecycle.prevent_destroy`; plan fails. | 15.734 / 195,137,536 |
| `ignore` | `ignore_changes = [bucket]` hides the wrong name; span no-op with `quest-bridge-live` before and after. | **24.734** / 185,774,080 |
| `module-fork` | Four deletes at old roots and four creates at new module addresses. `Plan: 4 to add, 0 to change, 4 to destroy.` | 17.891 / 192,815,104 |
| `module-move` | All four new addresses have their exact old root `previous_address`, a no-op, and matching IDs. `Plan: 0 to add, 0 to change, 0 to destroy.` | 17.781 / 193,298,432 |

`configuration.root_module.resources[span].depends_on` contained
`["aws_s3_bucket.anchor"]`; `depends_on` was absent from the span's change row.
This proves the dependency was declared, not an actual runtime execution order.
The seed bytes were unchanged in every probe. The configured endpoint/proxy trap
saw zero TCP connections in all five cases, not a machine-wide network trace.
The Job Object is not a network or filesystem sandbox.

## Admission, regression savings and commands

Bridge permits only literal lifecycle booleans, a literal list of bare
`bucket`/`tags` names for `ignore_changes`, and direct `depends_on` references to
other declared root resources, including in another file. Tests reject
`replace_triggered_by`, unknown fields, pre/postcondition blocks, wrong types,
`all`, nonliteral lists, nested attributes, undeclared/self/module/indexed
references and policy leakage. Refactors cannot expand or fetch modules.
State, backups, `.terraform`, lock files and equivalent child paths are refused.
Tests also check old addresses, both identity fields on both sides, private
questions and the B05 phase gate. The **30 s**, **512,000,000 bytes** aggregate
job commit, **8 processes**, one CPU's worth and **100,000 submitted bytes**
remain fixed. No tool pin or system setting changed.

Before adding M7a tests, removed **12 duplicate positive Terraform invocations,
81.123 s of measured grading** in the accepted M6 run. The Standard campaign
now supplies the actual submitted files and HTTP result from each canonical
reference. Assertions still cover catalog completeness, exact file contents
and stages, L02's input override, L07's validate/plan/no-op and L08's no-plan
path. All prior negative cases, stages, messages and boss receipts remain
registered. The pre-content 12-quest Standard campaign passed at `118c5d5`
in **313.62 s** (263 XP, 8 hints, 260.158 grading s including a replay).
Grades above 20 s there were L01 23.781, L02 25.485, B01 23.735, L03 20.718,
L06 21.829, B03 23.891 and L07 26.750. These are **not Chapter 5 results**.

Commands were run from the repository root with a non-elevated token:

```text
.\tools\tasks.cmd setup
Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1, Godot 4.4.1-stable.
Windows job limits verified.

.\tools\tasks.cmd lint
All checks passed!
34 files already formatted
Success: no problems found

.\.tools\python\python.exe -m pytest -q validator\tests\test_production.py validator\tests\test_api.py::test_production_exposes_two_editable_files_only_when_the_boss_repair_is_unlocked
39 passed in 12.08s

.\.tools\godot\Godot_v4.4.1-stable_win64.exe --headless --path game --check-only --script res://tests/chapter_run.gd
.\.tools\godot\Godot_v4.4.1-stable_win64.exe --headless --path game --check-only --script res://tests/screenshots.gd
Godot Engine v4.4.1.stable.official.49a5bc7b6 (both scripts compiled)

.\.tools\python\python.exe -m pytest -q validator\tests\test_game.py::test_headless_save_feedback_tiers_hints_and_double_click validator\tests\test_game.py::test_legacy_profiles_migrate_on_disk_and_recover_exact_half_xp
2 passed in 27.85s

$env:PYTEST_ADDOPTS='-s --durations=20 -x'
.\tools\tasks.cmd test --all
guided L05: Keeper: The checker stopped the spell. This is not a wrong answer.
Failed stage: sandbox
Submission exceeded its wall-clock deadline. Last command: terraform plan (interrupted, 16.984 s). Wall 30.203 s; peak job 199237632 bytes.
1 failed, 33 passed in 167.56s (0:02:47)
```

The acceptance launcher took 209.07 s including startup. `-x` stopped at the
first failure; **167.56 s is not a completed full-suite time** and the 12-minute
target was not demonstrated. The 600 s test-driver deadline covers a whole
campaign, not any individual submission. No timeout counts as a correct
rejection. The earlier unmodified L05 failed before the client reached
Production.

## Real API cold/warm measurements: incomplete

Command: `.\.tools\python\python.exe -u -m tools.measure_wiring ch5`.
Cold = first grade in a fresh API process, not a flushed Windows cache.
Warm = repeat, still a new bounded job and private workspace. All recorded
times in this table exceed 20 s. Values are wall seconds / peak job bytes.

| Attempt / case | Cold | Warm |
| --- | --- | --- |
| First L09 solution | **checks/pass**, 24.813 / 208,187,392 | sandbox/error in `show`, 30.062 / 209,821,696 |
| Repeat L09 solution | sandbox/error in `plan`, 30.094 / 198,696,960 | sandbox/error in `plan`, 30.078 / 196,493,312 |
| L09 guarded-replacement | sandbox/error in `plan`, 30.156 / 199,815,168 | sandbox/error in `plan`, 30.078 / 56,868,864 |
| L09 masked-name | sandbox/error in `plan`, 30.110 / 156,893,184 | sandbox/error in `plan`, 30.078 / 155,996,160 |
| L09 no-order | sandbox/error in `plan`, 30.156 / 194,834,432 | No completed measurement |
| L09 unprotected | Not reached | Not reached |
| L10 solution, unmapped, swapped-inputs | Not reached | Not reached |
| B05 solution, delete-all, flat-only, one-missing-move | Not reached | Not reached |

Stopped the repeat after consecutive infrastructure errors rather than keep
running every job to its deadline. Shared-host samples included **400 MiB
available of 16,069 MiB, 85% aggregate CPU load**; 594 MiB was available
during the repeat. This is consistent with contention, not proof of one
particular cause. Only the project's own timing command was stopped. The local
checker shut down and an exclusive bind verified `127.0.0.1:8765` was free.

## Earlier API comparison

```text
.\.tools\python\python.exe -m tools.compare_ch1_api be10b8e af446c8 --state
370 identical requests and byte-identical HTTP status/body pairs.
```

This compares isolated Git archives using deterministic receipts/quiz
randomness and fixed worker responses for **wire compatibility**, not gameplay
or timing. It includes Chapters 1-4, placement, all tiers, the L07 viewer,
L08 lock choice, B04 phases and negative/error paths. The actual API source
diff from `git diff --unified=0 be10b8e af446c8 -- validator/api.py` is:

```diff
diff --git a/validator/api.py b/validator/api.py
index df73c68..0d926bc 100644
--- a/validator/api.py
+++ b/validator/api.py
@@ -20 +20 @@ from . import sandbox
-from .inputs import CHILD_FILE, MAX_BYTES, Rejected, TooLarge, check_files
+from .inputs import CHILD_FILE, MAX_BYTES, Rejected, TooLarge, check_files, uses_modules
@@ -251,0 +252,2 @@ def boss_phase(root, spec, tier, phase):
+        elif spec.get("state_policy") == "monolith":
+            view["extra_files"] = {CHILD_FILE: starter(root, spec, tier, "starter/" + CHILD_FILE)}
@@ -297 +299 @@ def level(level_id: str, tier: Tier = "standard"):
-    if spec.get("scale_policy") == "module":
+    if spec.get("scale_policy") == "module" or spec.get("state_policy") == "hall":
@@ -378 +380 @@ def grade_files(spec, files):
-        check_files(files, spec.get("scale_policy") in {"module", "locked_module"})
+        check_files(files, uses_modules(spec))
```

## Actual game frames and what remains

The real Godot window ran `--path game --script res://tests/screenshots.gd
-- <fresh-disposable-folder> 5` with `tools.play.checker()` and its canonical
`chapter_cases()` data. An author wrapper retained the actual viewport PNGs
on failure; the normal complete-gallery command is
`.\tools\tasks.cmd play --chapter 5 --screenshots "<new folder>"`.
The recorded intended-chapter-5 placement is a display fixture, not a live
quiz result. No desktop or other application was captured.

Opened **every one of the four PNGs produced**. The first four screens passed
the layout checks at 960x640, 971x692, 1152x648 and maximized. The PNG is
Godot's aspect-preserved viewport, not necessarily the outer window size.
Verified the committed copies against the originals by SHA-256:

| Frame in `docs\captures\M7a` | Observed |
| --- | --- |
| `01-production-header.png` | Guided active, selector not displayed. Chapter 5 header, Bridgewright, broken span, 0 XP and 0/2 rebuilt; 960x640. |
| `02-L09-guided.png` | **Guided** selector, story, included hint and commented starter; 960x640. |
| `03-L09-standard.png` | **Standard** selector, uncommented starter and optional hint; window 971x692, viewport 971x647. |
| `04-L09-expert.png` | **Expert** selector, empty editor and no hint; window 1152x648, viewport 972x648. |

M6 `05-L07-fixture-state.png` shows **Guided**, not Expert. The new capture
code compares the visible selector text with the active tier before each PNG.
This window run returned to Guided for its first preview. That real L09
starter grade reached `sandbox/error` in **30.078 s**, peak **80,371,712
bytes**. No quest was completed and no requested hint was charged. There are
**four frames, not ten**; no screenshots, final-tier XP or campaign timings
are claimed for states the client did not reach.

**Requested reviewer action:** keep M7a open and assign an acceptance retry on
an idle, unelevated Windows host, with the original limits and pins. Finish the
12 cold/warm pairs, run `test --all`, inspect the full gallery and select ten
representative frames. Use the existing fast `test` on routine edits and the
real `--all` suite as the release gate; `QUEST_WHOLE_GAME=1` exercises all
15 quests on every tier when capacity allows. Measure the complete suite
before drawing a conclusion about its 12-minute budget. No M7b work started.
