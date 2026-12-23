# W1a: Foundations in the browser

The Storehouse and Signpost Square run in installed Microsoft Edge against the
real Windows checker. Plan previews; only a passing Apply claims a region and
awards XP. The Phantom Bucket is a locked marker and the four later territories
have names only. All requested W1a automated gates passed on this Windows
host: **332 full-suite tests, 4 save tests, 5 Edge journeys/checks, and 530
byte-identical API exchanges**. No W1b features or Codespace work were started.

**Tested product commit:** `60ec867360bd01dc2fb62166437d1a11c25f9d63`.
The static routes are in `9309bd0`, browser client in `32b2bba`, Godot
archive/tooling in `cea0b40`, final Edge harness/phone fix/eight captures
in `7b2ba28`, and player/architecture docs in `ee6aea2`. `60ec867` adds the
verified repeat-install fix. The reviewer-authored plan and verdict were
recorded unchanged in `28768bb`.

## What changed

- Local tag `godot-final` preserves `cd5b20223dfc6057c4cfb9d39a1640758525a307`.
  The Godot project, launcher, tests and lint inputs are preserved in 26 exact
  Git renames under `legacy\godot`. Current setup, lint, fast and full Python
  tests do not install or launch Godot. The full checker suite retains canonical
  positive solutions for all fifteen quests as well as negative and trial cases.
- Repo-local Node 24.24.0 LTS (official Windows x64 zip, pinned SHA-256);
  npm 11.21.3; Vite 7.3.8; TypeScript 5.9.3. This combination builds static
  files without a framework or router. The npm lock has 80 registry tarballs
  with SHA-512 integrity; the Windows install selected 30 packages. No install
  lifecycle scripts, Playwright browser download, administrator token,
  persistent PATH edits, registry edits or services.
- CodeMirror 6: view 6.44.4, state 6.7.6, language 6.13.1 and commands
  6.11.2. The official language catalog and legacy modes list no HCL;
  `@codemirror/lang-hcl` and `@codemirror/lang-terraform` were also absent.
  The small original stream mode highlights HCL; the real checker still
  parses it. The editor loads when a level opens.
- Same-origin index and built assets, explicit MIME types, loopback Host
  middleware, page CSP, no CORS, external assets or analytics. No changes
  to the existing grader, safety scan, Job Object limits or fifteen level
  specs. All game art is original SVG/CSS. Animation respects reduced motion.
- The page uses the API's actual tier projection: Guided gets story, concept
  and first hint; Standard gets its starter; Expert starts empty without hints.
  The result panel includes the checker diagnostic and full stage output.
  A grade has the unchanged 60 s checker budget and a 70 s browser wait.
- Browser save v1 stores tier, XP, claims, tier/level drafts and hint receipts,
  plus a null quiz placeholder. Paid hints are reissued without duplicate cost
  after a checker restart. Imports validate before replacing the current save;
  the limit is 200,000 bytes. Storage denial or quota failure leaves a visible
  in-memory mode with export. No owner profile or Godot save was used.

## Windows validation

Commands were run from the repository root in an unelevated x64 Windows
session. The standalone `web-build` below is the final phone-layout build.

| Command | Observed output / elapsed |
|---|---|
| `.\tools\tasks.cmd setup` | Exit 0; `Windows job limits verified.` Verified the portable runtime, restored 30 packages and built the page. Final repeat setup: 81.349 s wall with existing downloads (earlier normal install: 138.511 s). |
| `.\tools\tasks.cmd web-setup --offline "<repo>\.tools\downloads"` | Clean scratch bootstrap, system-only PATH and unreachable external proxies: verified 80 tarballs, restored Python 3.12.12/Node/npm and 30 packages; native esbuild worked. 206.42 s; lockfile unchanged. |
| `.\tools\tasks.cmd setup --offline .\.tools\downloads` | Final integrated run, external proxies unreachable, existing Windows checkout: exit 0 in 88.763 s. Job limits verified; existing Node verified and unchanged; npm restored 30 packages; built all six files, byte-identical to the inspected Edge build. |
| `.\tools\tasks.cmd web-build` | Exit 0; `20 modules transformed`, `built in 1.96s`; 10.168 s launcher wall. |
| `.\tools\tasks.cmd lint` | Exit 0; `All checks passed!`, `35 files already formatted`; Terraform fmt, TFLint and level checks passed; 39.081 s wall. |
| `.\tools\tasks.cmd test` | Exit 0; `256 passed, 76 deselected in 123.01s (0:02:03)`; 126.988 s launcher wall. |
| `.\tools\tasks.cmd test --all` | Exit 0; `332 passed in 601.66s (0:10:01)`; 607.725 s launcher wall. No Godot or fixed-port game test. |
| `.\tools\tasks.cmd web-test` | Exit 0; `4` save tests passed; `5 passed (3.6m)` in Edge 159.0.4402.72 using Playwright 1.66.1, one worker, no retries. 217.986 s wall. |
| `.\tools\tasks.cmd serve` | Printed `http://127.0.0.1:8765/`; `/` returned 200 with its same-origin policy, `/health` returned ready with Terraform 1.9.8 and AWS 3.76.1. No browser opened. |
| `.\tools\tasks.cmd web-dev` | Vite announced `http://127.0.0.1:5173/`; its page returned 200; its same-origin proxy returned real L01 Expert content with an empty starter. Both smoke listeners were stopped. |

**Installer findings:** An initial cold web restore hit Windows `Access is
denied`; a fresh traced bootstrap succeeded unelevated. Cache filenames were
shortened while retaining full package integrity checks. Later the combined
repeat setup reproduced `[WinError 5]` when rotating a `node.exe` still held
by the development smoke process. The installer now verifies the pinned ZIP
and compares the installed files to it; an exact match is not moved, and a
mismatch is reported without deleting the installation.
`pytest -q validator\tests\test_offline_setup.py` gave `5 passed in 33.46s`;
`web-setup --offline .\.tools\downloads`
also passed with the Node executable deliberately held open (88.74 s, same
file identity and timestamp). No unrelated process was stopped.

### Real browser grades

Seconds reported by the checker, not click-to-paint measurements. There were
18 submissions: six intended rejections, six valid previews and six passing
Applies. Maximum 17.344 s. The two levels were played in order on fresh
profiles for each tier. L01's bad case produced Terraform's unsupported
argument diagnostic; L02's failed at the required tag check.

| Tier | Region | Bad Apply | Valid Plan | Valid Apply |
|---|---|---:|---:|---:|
| Guided | L01 | 4.500 | 7.188 | 8.812 |
| Guided | L02 | 9.703 | 9.594 | 13.000 |
| Standard | L01 | 6.422 | 9.454 | 9.828 |
| Standard | L02 | 10.516 | 17.344 | 10.532 |
| Expert | L01 | 5.687 | 9.250 | 8.969 |
| Expert | L02 | 9.953 | 10.688 | 11.000 |

The journeys checked starter-code equality against the real GET, failure
without XP, preview without a claim, the tier awards (final XP 20/30/40),
separate drafts across tier switches, restore, reload, export, rejected import
and re-import. The page made no cross-origin requests during those journeys.
Separate cases exercised stale receipts and blocked localStorage; the save
unit test also verified that a replay on another tier gives no duplicate XP.

### Delivery size and time to interact

Exact bytes. Gzip is level 9 on each emitted file before summing; these are
transfer-size comparisons, not a claim that the local server compresses responses.

| Built files | Raw bytes | Gzip bytes |
|---|---:|---:|
| App HTML, CSS, SVG, application and editor-adapter JS | 27,791 | 11,656 |
| CodeMirror plus its runtime dependencies | 292,337 | 94,734 |
| Entire `web\dist` | **320,128** | **106,390** |

Below the 350 KB gzipped target. In three fresh Edge contexts against the
already-running local server, navigation start to the mark after initial map
controls were wired was 154.2 ms (960x640), 75.7 ms (1152x648) and 92.5 ms
(390x844): median **92.5 ms**. This excludes starting the browser/server and
does not pretend the editor or a Terraform result was ready at that mark.

### Eight inspected frames

All eight are original PNGs from the final Edge run in `docs\captures\W1a`,
opened individually and checked at their native viewport dimensions.

| Frame | What is visible |
|---|---|
| `01-guided-map-960x640.png` | Claimable Storehouse, fog, locked crisis and four later territory names. |
| `02-guided-L01-960x640.png` | Guided field orders and commented HCL beside Plan and Apply. |
| `03-guided-claimed-960x640.png` | Both map regions green and marked claimed; 20 XP; crisis still locked. |
| `04-standard-L01-diagnostic-1152x648.png` | Plain-language rejection above Terraform's `Unsupported argument` and suggested spelling. |
| `05-standard-L02-plan-1152x648.png` | Edited HCL and real `1 to add, 0 to change, 0 to destroy` preview, no claim. |
| `06-expert-map-390x844.png` | All three map markers, including the complete crisis label, dispatch and archive controls. |
| `07-expert-L01-editor-390x844.png` | Empty Expert editor, goal and usable stacked controls; no hints. |
| `08-expert-claimed-390x844.png` | Both claimed labels, 40 XP, still-locked crisis and reachable save controls. |

The first Edge invocation was stopped at a test selector before grading. The
selector now uses the combobox's accessible role/name and has a bounded action
wait. The next complete run passed but visual inspection caught a clipped crisis
label at 390 px. The chart width is now explicit, and the final run checks each
marker is fully inside its card rather than just checking for page overflow.

## Existing API: exact `validator\api.py` diff

```powershell
.\.tools\python\python.exe -m tools.compare_ch1_api e3c25965845a0266686460cd50c74cb0a3dc19e2 60ec867360bd01dc2fb62166437d1a11c25f9d63 --trials
```

Exit 0: `530 identical requests and byte-identical HTTP status/body pairs.`
This is the deterministic HTTP regression corpus, including placement,
districts and trials, with fixed receipts and grader fixtures. It is not a
claim that two live Terraform runs have identical timings; the real grades
were exercised separately above.

The separate `validator\web.py` contains the new fixed index and asset routes;
the existing JSON handlers were not edited. Verbatim `git diff --unified=0`
against `e3c25965845a0266686460cd50c74cb0a3dc19e2`:

```diff
diff --git a/validator/api.py b/validator/api.py
index d48462e..50cd010 100644
--- a/validator/api.py
+++ b/validator/api.py
@@ -22,0 +23 @@ from .placement import Placement
+from .web import mount_web
@@ -139,0 +141 @@ app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None
+mount_web(app)
@@ -460,0 +463 @@ def serve():
+    print(f"Terraform Quest: http://{HOST}:{PORT}/", flush=True)
```

## Verification boundaries

The browser journeys used disposable Edge profiles on one shared Windows host.
No human playthrough, physical phone, other browser, static host or Codespace
was tested. The browser does not implement placement, crises, later levels,
trials or the journal yet; those existing checker routes remain available.
There was no cloud deployment, owner-save change or push. Please review W1a;
W1b has not started.
