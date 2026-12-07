# M7b hand-off: grading latency, veteran trials and readable choices

**Blocked on the release gate.** In targeted API and game runs, all five
trials accepted the reference solution and rejected the bad fixture at the
intended stage. The one full release run
finished with **307 passed, 21 failed**, exit 1 in **38 min 40.148 s** launcher
wall. All 21 failing tests encountered the unchanged 30 s grading deadline.
Tested implementation: `3e9f683922bc2ac0630d31849c021d055d4d912e` on local `main`;
baseline `bf13e572a12f59b589f54b05b1d44a8e71ea9e5d`. No push, no M7c work and no
human or owner save was used. This is a report for review, not a review verdict.

## What changed

| Chapter / level | Why this trial fits | What the actual grader requires |
|---|---|---|
| 1 / L02 Signpost Square | The original sign returns a string; the legend returns a map. | Base input, tags and bucket output still pass. `legend` must be a direct traversal of the planned bucket's tags and return that known map. Copying the equal local map fails. |
| 2 / L03 Road Network | Finding the final /24 tests subnet reasoning without a new HCL construct. | Preserve base VPC/subnet/route-table/association wiring. The plan must contain `10.42.255.0/24`, not just any valid /24. |
| 3 / L06 Workshop | Two root delivery slips test the child's public interface. | `amber_kit` and `moss_kit` must directly reference the appropriate calls' `bucket_name` outputs, resolve in plan configuration and match the actual planned bucket names. Swapping calls or copying strings fails. |
| 4 / L07 Archives | The fixture already contains an ID that can honestly be checked at plan time. | A valid import declaration, unchanged original binding and a `record_id` output directly from `aws_s3_bucket.records.id`. The real validate and pre-plan seed contract remain. No live import or refresh. |
| 5 / L09 Broken Bridge | The base protects the span; a veteran must also protect the anchor. | Both original buckets have `prevent_destroy`; neither hides drift. The dependency, IDs, names and no-op actions are still required. |

Every trial **adds** checks to its base spec. Only the Archives trial widens its
scanner: one named output, one direct traversal. Tests reject other names, a
literal, a function, the wrong attribute and a duplicate; the ordinary archive
still rejects outputs. An unresolved import never reaches `plan`. No player
`apply`, state mutation, remote backend or TFLint-based trial.

The Scroll offers **Veteran trial** only on a completed base level which has
one. Guided keeps teaching comments and a first included hint, Standard a
starter, Expert empty editable files and no hints. **5 XP once across all
tiers** (half a Guided base level), only on a passing trial Apply. A preview,
failed Apply or replay does not pay. Trials do not emit a base rebuild, unlock
a district, or count towards the 15-quest ending. Old v4 saves default the
optional `trials`, `trial_drafts` and `trial_hints` fields to empty; per-tier
drafts and paid layers are separate from base progress. Reload obtains fresh
hint receipts without charging twice. One real bug was fixed: Godot parses
JSON hint depths as numeric floats; exact array membership rejected valid
generations. The disposable-save regression failed before `45be05b` and passed
after it. Neither setup nor tests read the owner's profile.

Implementation commits: `e572ad0` profiling/data; `06c1520` content, scanner,
checks and API; `560262a` client/save/test integration; `45be05b` paid hints
on reload; `56c6b01` measured client wait optimization; `3086bed` six frames;
`c5081bc` independent fixture outcomes; `3e9f683` safe test-scene teardown.

## Sustained real-grade profile

`.\.tools\python\python.exe -u -m tools.profile_grades` ran four serial rounds
of exactly the same ten fixtures using the production Job Object and private
workspace. The diagnostic wrapper observed stages, aggregate job CPU and the
installed provider's file identity before cleanup. A concurrent read-only
`Get-Counter` sampler recorded total host CPU, available bytes, C:/D: seconds
per transfer, and MsMpEng CPU/read bytes per second approximately every 2 s.
No other user's process contents were collected. Raw: `docs\measurements\M7b\grades.jsonl`,
`host.csv`, `render-abba.jsonl`; decision: `docs\DECISIONS.md`.

**40/40 matched their intended final stage, status and message.** Max 29.156 s
(L07 reference); four >20 s, none timed out. Peak aggregate job commit across
the 40: 210,944,000 B. Median seconds below; per-stage medians use only grades
that reached that stage. Checks are timed separately from JSON parsing.

| Round | Grade wall | Job CPU | scan | fmt | init | archive validate | plan | show | Other wall* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 11.921 | 7.891 | .055 | .610 | 1.385 | 3.986 | 5.024 | 2.593 | 1.939 |
| 2 | 15.633 | 10.367 | .071 | .857 | 1.597 | 4.245 | 6.887 | 2.540 | 2.109 |
| 3 | 11.454 | 7.641 | .079 | .714 | 1.388 | 3.175 | 5.129 | 2.210 | 1.587 |
| 4 | 18.750 | 12.844 | .089 | .776 | 1.822 | 5.073 | 6.928 | 5.431 | 2.457 |

*Per-grade elapsed minus measured stage durations, including worker setup and
other uninstrumented work. The slowest in-process plan check was 1.058 ms.
This was not monotonic warming or a monotonic leak: round 3 was fastest.
Round 4 `plan` and `show` grew the most. Of 270 host samples, round-matched
CPU medians were 49.9/51.1/42.8/61.9%; available RAM medians were
2.36/2.32/2.26/2.22 decimal GB. The four >20 s jobs each coincided with
71-73% mean host CPU. Job CPU/wall ranged .606-.736. The one-CPU hard cap
was active throughout (833 ten-thousandths on 12 logical CPUs); this is not
proof that the cap alone caused the tail. It was never removed.

**Copying/unpacking:** ruled out for these jobs: 40/40 installed providers
were the same file as the 259,505,152-byte unpacked mirror executable.
**Storage:** repo on fixed local NTFS `D:\IP\Proof of Concepts\Terraform-Quest`,
private workspaces under fixed local NTFS `C:\Users\vishnukumar.t\AppData\Local\Temp`;
not network/OneDrive paths. C:/D: p95 transfer latencies 1.26/1.40 ms.
**Antivirus:** MsMpEng CPU in 30/270 samples, reads in 29/270; three of the
four >20 s grades had no sampled MsMpEng CPU or reads. Counters do not identify
files and do not prove or disprove scanning the temp folder. No exclusion or
security setting was changed. Player advice: use a local disk and retry when
the host is quieter; treat the sandbox timeout as an infrastructure error.

No worker optimization justified: local temp and provider reuse already exist;
all four deliberately failed Bridge plans already skipped `show`. Do not skip
archive validation, reuse mutable workspaces or cache player plans.

**One client-only improvement.** Four real L02 trial previews in a single
disposable window at revision `45be05b`, with the same files at 60/12/12/60 FPS:
26.078/21.313/18.157/19.766 s grade wall, 5.719/2.375/2.109/3.219 s Godot
process CPU, 74.29/70.02/59.92/61.78% host CPU. All four passed. Mean measured
grade wall dropped from **22.922 to 19.735 s**; client CPU from **4.469 to
2.242 s**. Sample size four on a varying host; not a universal speedup.
Only the disabled Scroll is capped at 12 FPS while awaiting its grade. The
prior frame setting is restored on the reply, including failures. No changes
to the checker, existing wire bodies, checks, pins or limits for this optimization.
This cannot fix API-only timeouts.

## Additive API and real fixture measurements

Exact implementation diff: `git --no-pager diff bf13e57 3e9f683 -- validator\api.py`.
Four added routes, no removed route or field:

| Route | Request / response |
|---|---|
| `GET /v1/trials` | `{levels: [base level IDs with a trial]}`. |
| `GET /v1/trials/{id}?tier=...` | Trial-specific title/goal, `kind: "trial"`, tier-projected starter, hints and appropriate editor/state-view flags. No checks, answers or reference files. |
| `POST /v1/trials/{id}/hints` | Same strict `{tier?, cursor?}` shape and costs as base hints. HMAC namespace is `trial/{id}` plus tier and layer; receipts cannot cross. |
| `POST /v1/trials/{id}/submissions` | `{tier?, files}` through existing input admission, readiness, single-flight slot and bounded worker. Same grade shape, additional trial checks. No progression mutation. |

As before, the local save owns progression, not a server account. Directly
calling the stateless checker can evaluate files but cannot award XP or unlock
anything. `.\.tools\python\python.exe -m tools.compare_ch1_api bf13e57 3e9f683
--production` printed **453 identical requests and byte-identical HTTP
status/body pairs**. Included all chapters/tiers, hints/receipts, bosses and
fixes, multifile requests, placement, state and admission/error paths. The
comparison fixes nondeterministic receipts, worker replies and placement
choices; it is a wire-contract check, not a substitute for real grades.

Real API measurements below: `seconds / peak aggregate job bytes`, **bold =
over 20 s**. Cold/warm means first/second consecutive submission of the
fixture, each in a fresh private workspace; no OS cache was flushed. Each
reference passed `checks`, each bad case failed `checks` with its expected
diagnostic, after real `plan` and `show`. The measured mix is one positive and
one negative per trial.

| Trial | Reference cold | Reference warm | Bad cold | Bad warm |
|---|---:|---:|---:|---:|
| L02 | 11.421 / 205705216 | 11.484 / 201777152 | 19.031 / 198426624 | 17.125 / 205107200 |
| L03 | 13.765 / 202117120 | 11.938 / 204517376 | 10.688 / 199544832 | 11.140 / 201699328 |
| L06 | 19.781 / 210182144 | 18.422 / 210763776 | 15.516 / 202985472 | 14.343 / 208535552 |
| L07 | **27.797 / 204046336** | **24.172 / 200249344** | **20.937 / 207400960** | **23.375 / 206323712** |
| L09 | 19.797 / 207028224 | **21.906 / 200179712** | 16.485 / 202358784 | **20.390 / 196694016** |

Paired command: `$env:QUEST_TRIAL_PAIRS='1'; .\.tools\python\python.exe -u -m
pytest -q -s validator\tests\test_levels.py -k veteran_trial_through_real_api`.
The original invocation exited 1 (4 passed, 1 failed, 64 deselected, 350.21 s):
L07 reference cold stopped during `show` at 30.047 s / 202739712 B. A targeted
`-k "veteran_trial_through_real_api and L07"` retry had a correct bad cold
27.375 s / 197160960 B, then a bad warm `sandbox/error` in `show` at 30.062 s /
201695232 B (1 failed, 68 deselected, 70.17 s). Those are **not** intended
rejections. The two successful L07 reference numbers above are from a later
reference-only pair through the same HTTP handler, not substituted run exits.
The source is `tools.play.trial_cases()['L07']['reference']`; post it twice to
`/v1/trials/L07/submissions` in `TestClient(app, base_url="http://127.0.0.1:8765")`.
The final tests collect each reference/bad case separately so an infrastructure
failure cannot prevent its sibling from being attempted.

## Game, images and gates

Real headless `validator\tests\test_game.py::test_veteran_trials_actual_scroll_and_save`
grades (bad/reference seconds): L02 14.015/13.734, L03 17.000/13.735,
L06 16.125/13.563, L07 **23.922/22.734**, L09 **20.297/25.563**.
L02 started locked, earned the ordinary Guided base through real Apply, then
used a separate trial draft and paid hint. A passing Plan (14.562 s) paid
nothing. A passing Apply paid five; switching tiers, reloading the save in a
new village and replaying (12.875 s) did not pay again. Other chapters used
explicit disposable completed-base fixtures, not a claim of a human playthrough.

The first headless attempt stopped at a genuine L02 bad-case timeout (30.063 s).
The independent run got all intended grade results but exited 1 (4 passed,
1 failed in 297.40 s): its L02 harness freed the old scene while the HTTP
completion signal was still unwinding. Kept the engine-error check. Queued
scene destruction, waited for exit and the next frame, then reran only
`.\.tools\python\python.exe -u -m pytest -q -s
"validator\tests\test_game.py::test_veteran_trials_actual_scroll_and_save[L02]"`:
**1 passed in 95.19 s**, no engine error. No passing trial grade was fabricated.

`.\tools\tasks.cmd play --trial-screenshots <new-session-folder>`: final exit 0,
141.769 s launcher wall. The layout audit checked actual shaped text size and
available control space/adjacent controls, not just enclosing panel bounds.
**600 choice displays** across all boss evidence and causes, the Vault lock
and every placement question at 960x640, 971x692, 1152x648 and maximized.
Native word-smart wrapping retains original answer strings and indices.

Opened each final PNG in full; six byte-identical copies in `docs\captures\M7b`:

| Frame | Window / PNG | Visible tier and finding |
|---|---|---|
| `01-scroll-trial-button` | 960x640 / 960x640 | Guided. Separate Veteran trial action; normal base Apply still present. |
| `02-trial-guided` | 971x692 / 971x647 | Guided. Comments, included trial hint and 5 XP condition readable. |
| `03-trial-expert` | 1152x648 / 972x648 | Expert. No hint; blank editable file and explicit trial brief. |
| `04-trial-failed` | 960x640 / 960x640 | Standard. Real `checks` message names the missing resource binding; no reward. |
| `05-trial-passed` | 971x692 / 971x647 | Standard. Actual Apply, `+5 XP`, already-earned state; no base rebuild. |
| `06-B05-full-selection` | 960x640 / 960x640 | Guided. The entire closed answer is visible, including `proposed` on the second line, above the pager. |

Two preliminary galleries exited 1. The first reached an L02 Plan timeout
(30.109 s); its five temporary frames were discarded by the original launcher
before inspection and are **not** presented as inspected evidence. The second
preserved five partial frames (all five opened); it exposed the paid-hint
save defect and an L02 Apply timeout (30.062 s). The final six are all from
the successful run, not pieced together. In that run the base/bad/trial Apply
grades took **28.875** / 16.375 / 16.171 s.

| Command (unelevated, from repository root) | Result |
|---|---|
| `.\tools\tasks.cmd setup` | Exit 0; 111.18 s. Installed Terraform 1.9.8, AWS 3.76.1 (offline mirror), TFLint 0.59.1 and Godot 4.4.1-stable. `Windows job limits verified.` Python 3.12.12. |
| `.\tools\tasks.cmd lint` | Exit 0; 69.469 s launcher. `All checks passed!` / `35 files already formatted` / `Success: no problems found`. Includes trial reference HCL. |
| `.\tools\tasks.cmd test` | Exit 0; **257 passed, 71 deselected in 119.39 s**; 126.162 s launcher. Routine gate. |
| `$env:QUEST_WHOLE_GAME='1'; $env:PYTEST_ADDOPTS='-s --durations=20'; .\tools\tasks.cmd test --all` | **Exit 1: `21 failed, 307 passed in 2314.98s (0:38:34)`**. Launcher 2320.148 s. Ran once, to completion. |

Release used a plain redirected log, no XML, no `-x`, no retry or parallel
grades. Preflight: 11.1% average CPU, minimum 3070 MiB available. The process
was not elevated. Verified `tools\versions.toml`, `validator\winjob.py`,
`validator\inputs.py`, `.python-version` and `uv.lock` unchanged at the tested
revision. Hard limits remain 30 seconds, 512,000,000 bytes aggregate job memory,
8 processes, one CPU's worth, 100,000 submitted bytes.

**Final failures, not waived.** The 21 failing tests contained 24 unexpected
grade deadlines (30.031-30.125 s); 18 last reported `show`, 6 `plan`. One
`show` had finished but the job missed the total deadline before publishing.
Peak job commit for these failures was at most 212,525,056 B. All 13 failing
direct API assertions contain the deadline diagnostic instead of the expected
pass or content-check rejection. The other eight failing tests used the real client:

| Release group | Failing tests / first cause |
|---|---|
| Campaigns (3) | Guided B03 `show`, Standard L02 `plan`, Expert L01 `plan`. No full campaign reached the ending in this invocation. |
| Other real client (5) | L02 trial scenario's **base Apply**; L06, L07 and L09 trial bad/reference scenarios; existing L01 save/restart setup's Apply. The XP/progress checks after a timed-out reference correctly found no reward. L03 trial bad and reference both reached `checks`. |
| Existing negative fixtures (8) | L03 `outside-vpc`; B03 `no-description`; L06 `missing-output`; B04 `delete-only`, `new-address`, `replace`; L10 `swapped-inputs`, `unmapped`. |
| Trial API fixtures (5) | Bad L02, L07, L09; reference L06, L07. L03 reference passed at **29.906 s**. |

`docs\measurements\M7b\release-summary.txt` records the last command, timing,
peak job memory and raw log line for each deadline, plus the pytest summary.
Complete raw local log:
`C:\Users\vishnukumar.t\.copilot\session-state\2a725239-39ae-40aa-9758-77b4edbcc3eb\files\m7b-full.log`,
SHA-256 `4F5F19C0AB5E67E7FA2E196661021380E1E5E94F3D36ED6FC114D222591D3E3A`.
There was no second release invocation and no limits were relaxed. The 40-grade
profile measured host counters; the release preflight did not establish the
host load at each later timeout. A pass on a quieter/faster, unelevated Windows
host remains unverified. Reviewer decision requested on scheduling that gate.

No claimed human playthrough, lower-spec machine benchmark, antivirus causality
or guarantee against a timeout on a busy machine. No change requested to any
limit. Awaiting the reviewer's verdict; M7c has not started.
