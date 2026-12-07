# M4b hand-off: The Phantom Bucket

**Ready for reviewer acceptance.** Tested implementation: `a75e85a7fc6ad39bad460a27b87899275bbf4eb0`.
The well keeper unlocks west of the storehouse after Signpost Square is rebuilt.
Five evidence matches and three objective cause questions unlock a real,
plan-only repair. The reference passed through both the API and Godot. Every
bad repair failed at the intended stage. A third game process restored the
defeated boss from a disposable save. No real player save or AWS configuration
was used, nothing was applied, and M4c has not started.

## What the player sees

The [broken Scroll](../levels/ch1/phantom-bucket/starter/main.tf) misspells a
bucket argument, uses a list for tags, references an undeclared variable name,
and omits the output's required `value`. Page E of the keeper's casebook is
the fifth defect: a previous crew tried adding its own default AWS provider.
There is **no player provider block** in the starter or solution.

The casebook is not a fabricated single Terraform run. For pages A-E I copied
the corresponding checked-in `bad` authoring fixture into a fresh
`sandbox.prepare` workspace and captured the pinned `terraform validate
-no-color` stderr under the usual Job Object. It yielded `Unsupported
argument`, `Incorrect attribute value type`, `Missing required argument`,
`Reference to undeclared input variable`, and `Duplicate provider
configuration`. The casebook includes the source lines and full diagnostic
detail. The provider example never enters the player grading path.

| Tier | Phase 1: match the evidence | Phase 2: name the causes | Phase 3: fix |
| --- | --- | --- | --- |
| Guided | Casebook, story, concept card, first hint | Three checked choices; casebook stays available | Broken starter with teaching preamble; hints |
| Standard | Casebook and optional hint button, no concept card | Same questions, optional hints | Broken starter without the preamble |
| Expert | Symptom only. **Plan** requests the archived evidence and questions | Same questions, no hints | Broken starter to repair, no hints |

Questions and choices are public only for the current phase; answer indices
are not. A wrong set returns one retry message, not the wrong index or the key.
The client clears the log, choices and receipts on a tier change or reopen.
Only the tier's HCL draft persists across investigations. Finding the well
depends on game progress, not on hiding its ID from the public catalog.

## What is actually enforced

`ebdeea5` added the spec, API and regressions. Phase receipts use a per-server
secret, a boss-specific domain separate from hint cursors, the tier and the
phase. Wrong phase, wrong tier, missing/invalid proof or using the ordinary
submission endpoint cannot unlock the repair. An earned phase-3 receipt can
retry repairs on its tier during that server run; it is not an account or
permanent save credential. Answer bodies are bounded to 1,024 wire bytes.
Repair submissions use the same host guard, wire/decoded size checks, readiness
probe and **single nonblocking grade lock** as L01 and L02.

No safety widening, new resource type or seed state was needed. Phase 3
checks the actual planned bucket and trusted variable value, a local map with
`Ward = Well`, the known output bound to the bucket attribute, and no deletes
or replacements. The L02 allowlist remains in force: even the archived typo
is stopped by the live scanner. Tests run the previous rejection matrix
against the actual B01 spec as well as L01 and L02. The 30 s, 512,000,000-byte
aggregate memory, eight-process, one-CPU and 100,000-byte submission limits
and all pins are unchanged.

On the regular endpoints, a compatibility probe compared M4a (`c58608b`) with
M4b using deterministic hint keys and a stubbed grade result. **31 existing HTTP
status/body pairs were byte-identical**; the two existing catalog entries were
unchanged with B01 appended. That probe checked serialization and errors, not
Terraform; the API tests below use the real worker for every repair fixture.

## Reproducible checks and measurements

PowerShell commands from the repository root. Output excerpts omit engine
banners, per-case pytest progress dots and Uvicorn startup/shutdown messages.

```text
> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_levels.py -k B01
B01 solution: checks/pass; 5.813 s; peak job 206352384 bytes
B01 argument: safety/fail; 1.078 s; peak job 29388800 bytes
B01 incomplete-repair: checks/fail; 5.703 s; peak job 201891840 bytes
B01 output-value: init/fail; 1.875 s; peak job 56336384 bytes
B01 provider: safety/fail; 1.047 s; peak job 29442048 bytes
B01 reference: plan/fail; 3.812 s; peak job 186859520 bytes
B01 tag-type: plan/fail; 4.172 s; peak job 195276800 bytes
7 passed, 18 deselected in 26.03s

> .\.tools\python\python.exe -m pytest -q validator\tests\test_api.py validator\tests\test_rules.py -k 'boss or B01 or catalog_is_public or signpost_content'
31 passed, 93 deselected in 30.49s

> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_game.py -k 'headless_save or passing_apply_survives'
M3 fast: save integrity, stage feedback, tier drafts, hint receipts and single flight passed.
L01 recorded in disposable profile
L02 reference through game: checks/pass; 10.203 s; peak job 205230080.0 bytes
B01 phase 3 through game: checks/pass; 11.11 s; peak job 211210240.0 bytes
L01 restored from disk
B01 defeated and restored from disk in a third game process
2 passed, 3 deselected in 63.66s (0:01:03)
```

In the fixtures, `solution` means the passing repair; the bad case named
`reference` means a **misspelled variable reference**. Each wrong evidence
match and each wrong cause choice was rejected on all three tiers; those two
phases start no Terraform process. Phase 3 cases check the specific diagnostic
as well as the stage, including the incomplete but valid plan with wrong tags.
The reload test verifies an actual failed repair and a passing Plan do not
record a defeat. Only the real passing Repair does.

```text
> .\tools\tasks.cmd play --grade-timing B01
B01 first: client 6.409 s; job 6.000 s; peak 204443648 bytes
B01 repeat 1: client 6.425 s; job 6.062 s; peak 203898880 bytes
B01 repeat 2: client 6.080 s; job 5.703 s; peak 200990720 bytes
Fresh-launch grade timings complete; no level recorded.

> .\tools\tasks.cmd play --grade-timing L02
L02 first: client 6.705 s; job 6.328 s; peak 197382144 bytes
L02 repeat 1: client 7.358 s; job 6.953 s; peak 201564160 bytes
L02 repeat 2: client 6.118 s; job 5.765 s; peak 195211264 bytes
Fresh-launch grade timings complete; no level recorded.
```

Each timing command started its own checker and headless Godot process; the
first submission had no preceding Terraform job. The boss answered its two
phases over HTTP before timing the repair. The initial jobs had **24.000 s**
and **23.672 s** of headroom respectively. Neither crossed the 20 s warm-up
trigger. No warm-up was added and no background job delays the player. These
are launcher-cold samples, not a reboot or an OS disk-cache flush. M4a's
25.890 s observation still stands; the final windowed B01 reference also
varied to 19.015 s. All fixture and cold/repeat peaks are in the
[decision log](../docs/DECISIONS.md).

## Final acceptance commands

```text
Elevated: False
> .\tools\tasks.cmd setup
Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1, Godot 4.4.1-stable.
Windows job limits verified.

> .\tools\tasks.cmd test --all
........................................................................ [ 43%]
........................................................................ [ 86%]
......................                                                   [100%]
166 passed in 409.42s (0:06:49)

> .\tools\tasks.cmd lint
All checks passed!
24 files already formatted
Success: no problems found
```

Windows reported **515 MiB** of available physical memory at suite start.
The ordinary setup used the verified local cache. No fresh network install or
change to a limit was needed.

## Window inspection

```text
> .\tools\tasks.cmd play --screenshots 'docs\captures\M4b'
L01 Plan starter: checks/fail; 6.672 s; peak job 204562432.0 bytes
L01 Apply starter: checks/fail; 7.578 s; peak job 200597504.0 bytes
L01 Apply reference (display only): checks/pass; 8.296 s; peak job 204783616.0 bytes
L02 Apply starter: checks/fail; 9.109 s; peak job 195919872.0 bytes
L02 Apply reference (display only): checks/pass; 9.203 s; peak job 191463424.0 bytes
B01 Apply starter: safety/fail; 4.266 s; peak job 29392896.0 bytes
B01 Apply reference (display only): checks/pass; 19.015 s; peak job 207953920.0 bytes
Window captures complete; no level recorded.
```

Use a new or empty destination to reproduce. I opened the 35 game-window PNGs,
then shortened the Guided introduction and first hint and included source
context in every casebook page. After recapture I opened all eight changed
frames again; the other 27 were SHA-256 identical. The [final gallery](../docs/captures/M4b)
is 4,996,055 bytes. It contains only the rendered game, not the desktop.

| Frames | What the images show |
| --- | --- |
| 01-18 | L01 and L02 tiers, previews, failures and real rebuilds. The well is absent after L01 and present after L02. |
| 19-25 | Well keeper, all three Guided and Standard phases; distinct question, hint and result panes. |
| 26-29 | [Expert before Plan](../docs/captures/M4b/26-B01-expert-symptom.png), then evidence, causes and editable repair; no hint pane. |
| 30 | [Incorrect match](../docs/captures/M4b/30-B01-incorrect-match.png): the raw provider diagnostic is still readable while the separate result requests a retry. |
| 31-34 | Failed repair plus layer-2 hint and visible actions at all four sizes. |
| 35 | [Defeated](../docs/captures/M4b/35-B01-defeated.png): water replaces the dark well, the pail turns gold and the HUD names the boss defeat. |

Client size / actual game pixels: `960x640 / 960x640`, `971x692 / 971x647`,
`1152x648 / 972x648`, maximized `1920x991 / 1486x991`. The casebook and editor
scroll within their opaque panes; footer controls, hints and results do not
overlap. Screenshot mode suppresses completion recording, including in its
temporary save. Only the disposable reload test records real IDs.

## Exact API diff

`git diff --unified=0 c58608b a75e85a -- validator/api.py`:

```diff
diff --git a/validator/api.py b/validator/api.py
index 1cc60c1..36f9961 100644
--- a/validator/api.py
+++ b/validator/api.py
@@ -45,0 +46,11 @@ class Hint(Body):
+class Answers(Body):
+    phase: Literal[1, 2]
+    receipt: str
+    answers: list[int]
+
+
+class Repair(Body):
+    receipt: str
+    files: dict[str, str]
+
+
@@ -164 +175,3 @@ def summary(spec):
-    return {k: spec[k] for k in ("id", "chapter", "title")} | {"kind": "level"}
+    return {k: spec[k] for k in ("id", "chapter", "title")} | {
+        "kind": "boss" if "boss" in spec else "level"
+    }
@@ -169 +182,2 @@ def levels():
-    return [summary(app.state.catalog[key][1]) for key in sorted(app.state.catalog)]
+    entries = [summary(spec) for _, spec in app.state.catalog.values()]
+    return sorted(entries, key=lambda e: (e["chapter"], e["kind"] == "boss", e["id"]))
@@ -186,0 +201,33 @@ def reveal(spec, tier, index):
+def boss_entry(level_id):
+    root, spec = level_entry(level_id)
+    if "boss" not in spec:
+        raise problem(404, "not_a_boss", "This quest does not have boss phases.")
+    return root, spec
+
+
+def starter(root, spec, tier):
+    source = (root / spec["starter_code"]).read_text(encoding="utf-8")
+    if tier == "guided":
+        return source
+    return "".join(dropwhile(lambda line: line.startswith("#"), source.splitlines(keepends=True)))
+
+
+def boss_phase(root, spec, tier, phase):
+    view = {"phase": phase, "receipt": receipt("boss/" + spec["id"], tier, phase)}
+    if phase == 3:
+        view["starter_code"] = starter(root, spec, tier)
+        view["goal"] = spec["goal"]
+    else:
+        questions = spec["boss"]["evidence" if phase == 1 else "causes"]
+        view["questions"] = [{k: q[k] for k in ("prompt", "choices")} for q in questions]
+        if phase == 1:
+            view["log"] = spec["boss"]["log"]
+    return view
+
+
+def require_phase(level_id, body, phase):
+    expected = receipt("boss/" + level_id, body.tier, phase)
+    if not body.receipt.isascii() or not hmac.compare_digest(body.receipt, expected):
+        raise problem(403, "phase_locked", "Complete the preceding phase on this tier first.")
+
+
@@ -200,0 +248,9 @@ def level(level_id: str, tier: Tier = "standard"):
+    if "boss" in spec:
+        view.update(goal=spec["boss"]["symptom"], phase=1, fixtures=[])
+        if tier != "expert":
+            view.update(boss_phase(root, spec, tier, 1))
+        if tier == "guided":
+            view.update(
+                story=spec["story"], concept_card=spec["concept_card"], hint=reveal(spec, tier, 0)
+            )
+        return view
@@ -202 +258 @@ def level(level_id: str, tier: Tier = "standard"):
-        starter = (root / spec["starter_code"]).read_text(encoding="utf-8")
+        view["starter_code"] = starter(root, spec, tier)
@@ -208,5 +263,0 @@ def level(level_id: str, tier: Tier = "standard"):
-                starter_code=starter,
-            )
-        else:
-            view["starter_code"] = "".join(
-                dropwhile(lambda line: line.startswith("#"), starter.splitlines(keepends=True))
@@ -240,0 +292,29 @@ def submission(body: Annotated[Submission, Depends(json_body(Submission, MAX_JSO
+    if "boss" in spec:
+        raise problem(403, "phase_locked", "Use the boss repair route after both answer phases.")
+    return grade_files(spec, body.files)
+
+
+@app.post("/v1/bosses/{level_id}/evidence")
+def evidence(level_id: str, body: Annotated[Body, Depends(json_body(Body, 1024))]):
+    root, spec = boss_entry(level_id)
+    return boss_phase(root, spec, body.tier, 1)
+
+
+@app.post("/v1/bosses/{level_id}/answers")
+def answers(level_id: str, body: Annotated[Answers, Depends(json_body(Answers, 1024))]):
+    root, spec = boss_entry(level_id)
+    require_phase(level_id, body, body.phase)
+    questions = spec["boss"]["evidence" if body.phase == 1 else "causes"]
+    if body.answers != [q["answer"] for q in questions]:
+        return {"passed": False, "message": "Recheck the evidence and try your choices again."}
+    return {"passed": True, **boss_phase(root, spec, body.tier, body.phase + 1)}
+
+
+@app.post("/v1/bosses/{level_id}/fix")
+def fix(level_id: str, body: Annotated[Repair, Depends(json_body(Repair, MAX_JSON_BYTES))]):
+    _, spec = boss_entry(level_id)
+    require_phase(level_id, body, 3)
+    return grade_files(spec, body.files)
+
+
+def grade_files(spec, files):
@@ -242 +322 @@ def submission(body: Annotated[Submission, Depends(json_body(Submission, MAX_JSO
-        check_files(body.files)
+        check_files(files)
@@ -253 +333 @@ def submission(body: Annotated[Submission, Depends(json_body(Submission, MAX_JSO
-        return sandbox.submit(spec, body.files)
+        return sandbox.submit(spec, files)
```

## Failures and limits of this review

The original broken draft left the correctly spelled input entirely unused;
TFLint correctly flagged it. The draft now uses the declared name in the
misspelled bucket argument, and the undeclared reference in the malformed tag
list. The authoring lint passed without disabling any rule. GDScript lint also
flagged an overlong reload-test function; the signpost and boss steps are now
separate functions.

No human boss playthrough or 45-minute chapter playthrough was performed.
Performance on a slower teammate's machine or after a cold Windows boot was not
verified. There is no outstanding design decision for M4b. Reviewer acceptance
and the next Task ID remain with Claude.
