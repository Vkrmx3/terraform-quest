# M4c hand-off: placement, XP and the Chapter 1 ending

**Ready for reviewer acceptance.** Tested implementation:
`eb9e6a2a16ff07a6d6668196a363660248c86d06`. The game takes a fresh player
from placement to the chapter ending on Guided, Standard or Expert. In three
disposable profiles, the real Scroll rebuilt both levels and defeated the
Phantom Bucket. The final balances read back from disk were **44, 66.5 and 90
XP**. These were scripted runs, not human playthroughs. No player's save or
AWS configuration was used, and `terraform apply` was never run.

## What changed

- **Placement:** the [21-question bank](../levels/placement.yaml) has seven
  questions per difficulty band. The server starts in the middle, takes one
  step up after a hit or down after a miss, clamps at the limits, and draws
  six distinct questions with shuffled choices. Scores of 0-2, 3-4 and 5-6
  recommend Guided, Standard and Expert respectively. Only the server knows
  the key; a receipt advances one displayed question once. A bad choice does
  not consume it. At most 128 pending receipts are retained. The client sees
  its submitted choice, not which answer was correct.
- **Starting chapter:** a quiz that recommends Expert stores intended Chapter
  3 and playable Chapter 1, with a plain explanation. First-run players can
  skip placement. Settings offers retakes and tier overrides. Overriding a
  recommendation changes the playing tier, not the intended chapter, drafts,
  XP or completed landmarks.
- **XP:** a first passing level pays 10 XP, a first passing boss repair 25 XP,
  times the playing tier's 1/1.5/2 multiplier. The Standard boss pays exactly
  37.5. A replay, passing preview, failed grade or quiz pays nothing. A
  successful explicit hint request counts once and costs 1 XP down to zero;
  XP never gates a hint or level. The Guided hint bundled with a level is
  free. The header shows the available balance.
- **Save and ending:** v2 preserves v1 tier, completion IDs, per-tier drafts
  and highest revealed hint layers. v1 did not record historical reward tiers
  or explicit requests: migrated XP and request count start at zero. A valid
  migration is published atomically under a new generation name. The first
  passing B01 repair after L01 and L02 opens the learning recap, balance,
  hint-request count and Chapter 2 notice. Settings can reopen the summary.

Implementation history: `23558e1` (placement API), `478a104` (journal, XP and
save), `edb5069` (chapter drivers and compatibility probe). The final visual
adjustment retains the full Guided hint while expanding the casebook. The
[decision log](../docs/DECISIONS.md) explains the choices.

## Real game runs

The regular Godot client answered six questions over loopback, opened each
unlocked keeper's Scroll through the village interaction, submitted the
reference HCL, matched the five diagnostics, answered the three causes and
submitted the repair. Expert first had to collect its casebook. Only the
developer harness had the private fixtures. Each run checked the ending text,
header and on-disk completions, XP and hint count.

| Tier | L01 s | L02 s | B01 s | Total grading s | Ending XP | Requests |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Guided | 9.797 | 6.015 | 5.953 | **21.765** | **44** | 2 |
| Standard | 6.125 | 7.265 | 8.765 | **22.155** | **66.5** | 2 |
| Expert | 8.359 | 6.781 | 7.203 | **22.343** | **90** | 0 |

These are sums of the three workers' reported elapsed times, not time spent
solving, walking, reading or answering. Guided and Standard requested one hint
at zero before L01 and another after earning XP. Expert requested none. After
the Standard ending the driver retook the quiz, earned an Expert result, then
overrode the playing tier back to Standard. Disk still showed intended Chapter
3, actual Chapter 1, the same drafts, completions, XP and request count.

Commands from the repository root; focused output below omits process banners
and Uvicorn startup/shutdown lines.

```text
> .\.tools\python\python.exe -m pytest -q validator\tests\test_api.py -k placement
4 passed, 39 deselected in 3.24s

> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_game.py -k 'headless_save or v1_save'
M3 fast: save integrity, stage feedback, tier drafts, hint receipts and single flight passed.
Saved v1 migrated to v2; exact half XP and original progress survived corrupt newer generations.
2 passed, 4 deselected in 6.00s

> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_game.py -k passing_apply_survives
L01 recorded in disposable profile
L02 reference through game: checks/pass; 8.328 s; peak job 202022912.0 bytes
B01 phase 3 through game: checks/pass; 5.531 s; peak job 211832832.0 bytes
L01 restored from disk
B01 defeated and restored from disk in a third game process
1 passed, 5 deselected in 48.22s

> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_game.py -k fresh_profile_completes
Chapter 1 guided: 44 XP; 2 hints; 21.765 total grading s
Chapter 1 standard: 66.5 XP; 2 hints; 22.155 total grading s
Chapter 1 expert: 90 XP; 0 hints; 22.343 total grading s
3 passed, 6 deselected in 85.88s (0:01:25)
```

The separate restart test made a real second passing L01 submission: the
balance remained 15. With no explicit hints on that Standard route, the third
process found 67.5 XP. The migration test starts from serialized **v1** on
disk, verifies a new v2 generation, saves 37.5, then reads past newer invalid
negative/quarter-point XP and unsupported version 3/2.5 generations.

## Unelevated acceptance

```text
Elevated: False
> .\tools\tasks.cmd setup
Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1, Godot 4.4.1-stable.
Windows job limits verified.

> .\tools\tasks.cmd test --all
........................................................................ [ 41%]
........................................................................ [ 82%]
..............................                                           [100%]
174 passed in 389.68s (0:06:29)

> .\tools\tasks.cmd lint
All checks passed!
26 files already formatted
Success: no problems found
```

Windows reported 1,816 MiB of available physical memory at final suite start.
The checker was no longer listening on port 8765 afterwards.

The tool pins and the runner's 30 s wall time, 512,000,000-byte aggregate
commit, eight-process, one-CPU and 100,000-byte submission limits did not
change. No new dependency or validator permission was needed.

## Game viewport inspection

```text
> .\tools\tasks.cmd play --screenshots 'docs\captures\M4c'
L01 Plan starter: checks/fail; 8.125 s; peak job 192454656.0 bytes
L01 Apply starter: checks/fail; 7.969 s; peak job 203718656.0 bytes
L01 Apply reference (display only): checks/pass; 9.375 s; peak job 200171520.0 bytes
L02 Apply starter: checks/fail; 8.25 s; peak job 203304960.0 bytes
L02 Apply reference (display only): checks/pass; 7.641 s; peak job 194854912.0 bytes
B01 Apply starter: safety/fail; 1.078 s; peak job 29376512.0 bytes
B01 Apply reference (display only): checks/pass; 7.266 s; peak job 205037568.0 bytes
Window captures complete; no level recorded.
```

I opened and checked **all 46 final PNGs** (6,693,470 bytes). After the first
capture I restored the full Guided hint height and clarified the welcome and
answer-recorded text. Fourteen recaptured PNGs changed; 32 matched the first
set by SHA-256. The Guided and Standard evidence pane now shows **13 lines**:
298 logical pixels for the casebook versus 204 for the controls below at each
windowed size, and 301 versus 203 maximized. Page A and the next diagnostic's
heading are visible together, with the whole included Guided hint and the
separate check result still visible. The Expert symptom-only frame has no log
or hints; collecting evidence reveals the casebook. The four sizes retain the
editor controls and distinct hint/diagnostic panes on a failed repair.

The [gallery](../docs/captures/M4c) includes the
[welcome](../docs/captures/M4c/00a-welcome.png),
[first question](../docs/captures/M4c/00b-first-question.png),
[recorded answer](../docs/captures/M4c/00c-answer-recorded.png),
[Expert result](../docs/captures/M4c/00d-placement-result.png),
[10 XP header](../docs/captures/M4c/10-rebuilt.png),
[Guided casebook](../docs/captures/M4c/20-B01-guided-evidence.png),
[Standard casebook](../docs/captures/M4c/23-B01-standard-evidence.png),
[defeated village](../docs/captures/M4c/35-B01-defeated.png) and
[chapter ending](../docs/captures/M4c/36-chapter-ending.png).

The windowed route also requested a B01 hint. Its ending correctly shows
**43 XP and three requests**, rather than the two-request headless Guided
result. The gallery shows awards from real passing grades but records no
completion IDs; it verified that no save directory was created. Captures contain
Godot's own viewport only, not the desktop. Client size / captured game area:
960x640 / 960x640, 971x692 / 971x647, 1152x648 / 972x648, maximized
1920x991 / 1486x991.

## Compatibility and exact API diff

```text
> .\.tools\python\python.exe -m tools.compare_ch1_api fabaa86 eb9e6a2
93 identical requests and byte-identical HTTP status/body pairs.
```

The [probe](../tools/compare_ch1_api.py) loads separate local Git archives
of the accepted M4b revision and the tested revision. It uses identical
receipt keys and a fixed runner response in each, compares request method,
path and body digest, then compares expected status and exact response bytes.
Coverage includes health, the entire catalog, all three level IDs and tiers,
hint layers and exhaustion, submissions, all B01 phases and fixes, invalid
bodies/receipts/host, busy and unavailable. It is a wire-compatibility check,
**not** the real Terraform test shown above.

`git diff --unified=0 fabaa86 eb9e6a2 -- validator\api.py`:

```diff
diff --git a/validator/api.py b/validator/api.py
index 36f9961..9d1d43a 100644
--- a/validator/api.py
+++ b/validator/api.py
@@ -21,0 +22 @@ from .levels import LEVELS, load_level
+from .placement import Placement
@@ -56,0 +58,9 @@ class Repair(Body):
+class QuizStart(BaseModel):
+    model_config = ConfigDict(extra="forbid", strict=True)
+
+
+class QuizAnswer(QuizStart):
+    receipt: str
+    choice: int
+
+
@@ -116,0 +127 @@ async def lifespan(app):
+    app.state.placement = Placement()
@@ -166,0 +178,17 @@ def health():
+@app.post("/v1/placement/start")
+def quiz_start(_: Annotated[QuizStart, Depends(json_body(QuizStart, 1024))]):
+    return app.state.placement.start()
+
+
+@app.post("/v1/placement/answer")
+def quiz_answer(body: Annotated[QuizAnswer, Depends(json_body(QuizAnswer, 1024))]):
+    try:
+        return app.state.placement.answer(body.receipt, body.choice)
+    except KeyError as exc:
+        raise problem(
+            409, "quiz_expired", "This question is no longer active. Restart the quiz."
+        ) from exc
+    except ValueError as exc:
+        raise problem(422, "invalid_choice", str(exc)) from exc
+
+
```

## Failures found and remaining limits

The first focused save run failed both round-trip and migration tests. Godot
decodes JSON numbers as floats; membership in an integer array rejected valid
versions and chapter numbers. The fix validates numeric equality first, then
normalizes accepted fields. Lint caught an overlong welcome line and, after
the first `test --all` passed (174 tests in 566.05 s), a missing explicit
`strict=` on the compatibility probe's mismatch-reporting `zip`. Both were
corrected. The first gallery caught the clipped third line of the included
Guided hint; its height is now checked in the screenshot run.

**Not verified:** a person finishing Chapter 1 unaided in 45 minutes, placement
calibration with real learners, and performance on a slower machine. No
owner completion or review verdict is claimed. No Chapter 2 work was started.
No implementation decision is waiting on the reviewer; the next assignment
belongs in the shared plan after review.
