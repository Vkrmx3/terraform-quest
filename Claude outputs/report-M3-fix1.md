# M3-fix1: first human playthrough fixes

**The fixes are built, window-captured and tested. M3 is not yet accepted.**
Tested implementation: `ebe8d42decdbda9e6ce0acd8db4bd3ce84818dc3`
(`32c6628` movement, `21d78ba` Scroll layout, `ebe8d42` capture mode and visual
adjustments). The reviewer's first playthrough established the village, keeper,
Scroll, hints, Plan and failing Apply. A human passing Apply, save/reload and
Standard/Expert playthrough are **still unverified**. No player save was used.

## What changed and what the PNGs show

The Scroll now has a solid background. It dims the village and hides its title
and dialogue/footer, including the E prompt, until it closes. The quest brief
and check result can scroll independently. Hint replies and hint errors have
their own labelled pane; asking for a hint no longer replaces a failed check.
The headless test also fills both reading areas with 90 lines and verifies that
their scrollbars have a usable range.

I opened **all ten final PNGs** from the [capture folder](../docs/captures/M3-fix1)
and inspected them. The first capture exposed dark editor punctuation and a
Guided concept card whose last line required scrolling. I brightened the
punctuation and line numbers and gave Guided more brief space, then recaptured
and reopened every frame. The complete current Guided brief fits. In the
960 x 640 failure PNG, the most frequent light text colour in both feedback
panes was `#F5F7EB` on `#0E1919`: **16.54:1** relative-luminance contrast.

| Frames | Observed in the final game pixels |
| --- | --- |
| [Village](../docs/captures/M3-fix1/01-village.png) and [rebuilt](../docs/captures/M3-fix1/10-rebuilt.png) | Before: ruined building and keeper dialogue. After: intact roof, door, lit window and keeper's success line; the village footer is back. |
| [Guided](../docs/captures/M3-fix1/02-guided.png), [Standard](../docs/captures/M3-fix1/03-standard.png), [Expert](../docs/captures/M3-fix1/04-expert.png) | Guided shows story, comments and layer 1. Standard shows the starter without comments and an optional hint. Expert starts empty with no hint area. No village title or dialogue shines through the editor. |
| [Plan](../docs/captures/M3-fix1/05-plan.png) | The actual resource and `Plan: 1 to add, 0 to change, 0 to destroy.` are readable. The hint is still in its own pane. |
| Failed Apply at [971 x 692](../docs/captures/M3-fix1/06-failed-971x692.png), [960 x 640](../docs/captures/M3-fix1/07-failed-960x640.png), [1152 x 648](../docs/captures/M3-fix1/08-failed-1152x648.png) and [maximized](../docs/captures/M3-fix1/09-failed-maximized.png) | At all four sizes the layer-2 hint, keeper's failure, `Failed stage: checks`, raw bucket-name reason and action buttons remain visible and separate. No footer overlap. |

These are real Windows **client sizes**. Godot retains the game's aspect ratio;
the PNGs are the rendered game area, without the OS frame or letterbox bands.
The capture also checked the visible controls for bounds and intersections.

The character now collides with the tree crowns and trunks, the keeper, and the
storehouse walls and roof. The entire character stays within the village. Grass
off the road is walkable as requested; there is no reason to require the road.
The headless game drives movement into the trees, house, keeper and all four
edges, and walks across open grass and into talking range.

## Reproduction and measurements

From the repository root in PowerShell, use a **new or empty folder**, e.g.
`.\tools\tasks.cmd play --screenshots "D:\Quest captures"`. The command below produced
the committed PNGs when its destination was new. It instantiates the village
with a fresh temporary profile before it can load a save, then uses the real
Scroll and loopback API. The passing reference is a developer fixture, not an
answer supplied by the API. The visual rebuild is enabled; **recording L01 is
disabled**. The driver checked that both the in-memory and saved completion lists
were empty. The launcher removed the temporary profile. Nothing ran `terraform apply`.

```text
> .\tools\tasks.cmd play --screenshots 'docs\captures\M3-fix1'
INFO:     Started server process [78376]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [78376]
Godot Engine v4.4.1.stable.official.49a5bc7b6 - https://godotengine.org
OpenGL API 3.3.0 - Build 32.0.101.7088 - Compatibility - Using Device: Intel - Intel(R) Iris(R) Xe Graphics

01-village: window (960, 640); PNG (960, 640)
02-guided: window (960, 640); PNG (960, 640)
03-standard: window (971, 692); PNG (971, 647)
04-expert: window (1152, 648); PNG (972, 648)
Plan starter: checks/fail; 7.093 s; peak job 199999488.0 bytes
05-plan: window (1152, 648); PNG (972, 648)
Apply starter: checks/fail; 6.516 s; peak job 202665984.0 bytes
06-failed-971x692: window (971, 692); PNG (971, 647)
07-failed-960x640: window (960, 640); PNG (960, 640)
08-failed-1152x648: window (1152, 648); PNG (972, 648)
09-failed-maximized: window (1920, 991); PNG (1486, 991)
Apply reference (display only): checks/pass; 8.859 s; peak job 199979008.0 bytes
10-rebuilt: window (960, 640); PNG (960, 640)
Window captures complete; no level recorded.
Captured game PNGs: D:\IP\Proof of Concepts\Terraform-Quest\docs\captures\M3-fix1
```

The starter makes a valid Terraform plan but requests the wrong bucket name.
Both buttons receive the full grade: Plan shows the successful preview, and
Apply shows the failed `checks` stage. Times are elapsed grading wall time;
peaks are aggregate committed bytes from the validator Job Object, not GPU or
game memory. No grades timed out. No listener remained on port 8765. The ten
PNGs total 1,392,923 bytes.

```text
> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_game.py -m "not slow"
Godot Engine v4.4.1.stable.official.49a5bc7b6 - https://godotengine.org

M3 fast: save integrity, stage feedback, tier drafts, hint receipts and single flight passed.
..
2 passed, 1 deselected in 7.84s
```

That targeted command passed again after the modal change (`2 passed, 1
deselected in 8.32s`). The final full suite also includes the new test that
an occupied screenshot destination is never overwritten. **1,344 MiB** of
physical memory was available at full-suite start.

```text
> .\tools\tasks.cmd test --all
........................................................................ [ 90%]
........                                                                 [100%]
80 passed in 100.97s (0:01:40)

> .\tools\tasks.cmd lint
All checks passed!
24 files already formatted
Success: no problems found

> .\tools\tasks.cmd play --headless-smoke
INFO:     Started server process [61172]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [61172]
Godot Engine v4.4.1.stable.official.49a5bc7b6 - https://godotengine.org

Village, L01 Scroll and loopback checker ready; no grade submitted.
```

## Why `validator\api.py` grew by 210 bytes in M3

The Git blobs are **8,925** bytes at `917e577` and **9,135** at `c26ded2`.
M3 extracted construction of the Uvicorn server so the play launcher could
give it an already-owned loopback socket and shut it down when Godot exits.
Standalone `serve()` runs that same server. `timeout_graceful_shutdown=35`
limits Uvicorn's grace period during shutdown; it is **not** the per-submission
deadline. No route, body, response, grader, or limit was changed. M3-fix1 made
**no further change** to `validator\api.py`.

Exact patch (`git diff --unified=0 917e577 c26ded2 -- validator/api.py`):

```diff
diff --git a/validator/api.py b/validator/api.py
index 6937957..2c7773d 100644
--- a/validator/api.py
+++ b/validator/api.py
@@ -258 +258 @@ def submission(body: Annotated[Submission, Depends(json_body(Submission, MAX_JSO
-def serve():
+def local_server():
@@ -261,2 +261,11 @@ def serve():
-    uvicorn.run(
-        app, host=HOST, port=PORT, workers=1, proxy_headers=False, ws="none", access_log=False
+    return uvicorn.Server(
+        uvicorn.Config(
+            app,
+            host=HOST,
+            port=PORT,
+            workers=1,
+            proxy_headers=False,
+            ws="none",
+            access_log=False,
+            timeout_graceful_shutdown=35,
+        )
@@ -263,0 +273,4 @@ def serve():
+
+
+def serve():
+    local_server().run()
```

Limits remain **30 s total**, **512,000,000 bytes** aggregate commit, **8
processes**, at most one logical CPU's worth, and **100,000 submitted bytes**.

## Remaining human checklist

1. Run `.\tools\tasks.cmd play` (no developer flags). Walk to the keeper and
   press **E** twice. Try **Standard**, then **Expert**: a fresh Standard draft
   has an uncommented starter and optional hints; fresh Expert has an empty
   file and no hints. A tier you already edited should show your own draft.
2. On your chosen tier, write your own correct answer. **Plan** should preview
   the intended bucket without rebuilding. **Apply to village** should close
   the Scroll, show the keeper's success line and restore the roof, door and
   lit window. Nothing is deployed.
3. Close the game and run normal `play` again. Confirm the building is still
   restored and the Scroll reopens with your tier and draft. Report any mismatch
   with the tier, window size and step. No save reset is needed.

No design decision is outstanding. The remaining review input is the human
result for those three steps; the automated rebuild is not a substitute.
