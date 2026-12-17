# Terraform Quest

Rebuild five village districts with real Terraform on your Windows PC.
Foundations teaches S3, variables and debugging; Wiring adds VPC references,
security groups and least-privilege IAM; Scale teaches bounded expansion, local
data sources and module interfaces. State covers reading a ledger, import
instructions, backend locking and preventing a replacement. Production teaches
lifecycle guards, explicit dependencies and moving existing resources into modules.
Each chapter has two levels and a boss.
The village Scroll, CLI and loopback API share one offline grader. No AWS account,
cloud deployment, emulator or `terraform apply`.

**Release status:** The [last full local run](Claude%20outputs/report-M7b-r3.md)
finished with 318 tests passing and 10 failing. All 10 stopped before grading
because the checker port (`127.0.0.1:8765`) was in use. None of the 73 grades
that ran reached the 60-second limit; a full campaign run is still unverified
on this revision.

## Set up on Windows

Use an ordinary user account on **x64 Windows 10/11**, in a writable local folder.
Clone the repository or extract **Code > Download ZIP** into that folder.
The user's temp volume must support directory junctions (normally NTFS). From the
repository root in Command Prompt:

```bat
tools\tasks.cmd setup
tools\tasks.cmd test
tools\tasks.cmd test --all
tools\tasks.cmd lint
```

`test` runs fast checks, including the headless game, static rejections and Windows job enforcement.
`test --all` plays Scale, State and Production on all three tiers and all fifteen quests in order on
Standard through the real local checker. Set `QUEST_WHOLE_GAME=1` to exercise all fifteen on
each tier. Separate game processes check that a replay
pays no extra XP and the restored landmarks, tier, XP and drafts survive a restart.
These tests never use the player's save.
Use `--all` for acceptance; CI does the same.

In PowerShell, prefix the commands with `.\`. Setup uses Windows' built-in `curl.exe`,
`tar.exe` and a PowerShell SHA-256 calculation. It installs a portable Python, locked
wheels, Terraform, the AWS provider mirror, TFLint and portable Godot 4.4.1
(official SHA-512) under `.tools`. GDScript lint has its own locked dependencies.
On a repeat setup, pip verifies the cached wheels against their locks before
trying a package index; an already complete cache needs no network.
No installed
Python, `just`, WSL, Docker, elevation, PATH/registry changes, services, firewall
rules or execution-policy changes are needed. Setup ends with a real Job Object probe.

**Offline installation:** after a successful online setup, copy the **entire**
`.tools\downloads` directory to the offline machine, alongside a matching checkout.
It contains the CPython archive, Windows wheels and four tool archives. Use the
directory itself (spaces are fine):

```bat
tools\tasks.cmd setup --offline "D:\Transfer\Quest downloads"
```

This mode does not contact a package index, GitHub or HashiCorp. Missing files and
checksum mismatches are errors, never a reason to fall back to downloading. Tests,
lint and submissions do not perform installation.

## Play the village

Close any standalone `serve`, then run `.\tools\tasks.cmd play` in PowerShell.
The launcher owns the loopback socket, waits for a healthy checker, and opens
the village. Closing the game stops its checker. An occupied port is an error;
the launcher never takes over or stops an existing server.

On first visit, take the six-question placement quiz or pick a tier yourself.
Expert quiz placement starts you in **Chapter 3: Scale**, even if you choose
to play Guided. Otherwise, start in Foundations: defeating the Phantom Bucket
opens Wiring, defeating the Circular Gate opens Scale, and defeating the Broken
Module opens State. Defeating the Drifted Vault opens Production. A previously recorded
intended chapter of four or five unlocks districts through that chapter. **Travel** cycles
through your unlocked districts. **Settings** lets you
retake placement or change tier without losing XP, drafts or unlocked chapters.

Walk with arrows or WASD to the gold-coated keeper. Press **E** to talk, then
**E** again to open the Scroll. Choose a tier, edit `main.tf`, and **Plan** to
preview the actual planned changes. **Apply to village** grades the same plan;
only a passing Apply rebuilds the on-screen storehouse. Nothing is deployed.
Your first passing completion earns 10 XP per level or 25 XP for the boss,
multiplied by 1 for Guided, 1.5 for Standard or 2 for Expert. The first Guided
hint is included; each hint you ask for costs 1 XP, down to zero. You can
always continue at zero. Escape returns to the village.

After the Storehouse is rebuilt, follow the road east to the purple-coated
keeper at **Signpost Square**. Press **E** twice to open L02. The keeper supplies
the input value; declare the variable in HCL rather than uploading a `.tfvars`
file. Your Scroll keeps separate drafts and hint progress for each level.

Once the signpost is upright, walk west to the teal-coated keeper at the
**Phantom Well**. Match five Terraform diagnostics, choose their causes, then
repair the broken file. Use Previous/Next to review your choices before submitting
the set. Guided has a concept card and the casebook; Standard has the casebook;
Expert must press **Plan: collect evidence** and has no hints. Changing tiers or
reopening the boss restarts the investigation but preserves that tier's repair
draft. Only **Repair the well** with a passing plan records the defeat. The
chapter summary shows what you learned, remaining XP and hints requested.
You can reopen the current district's summary from Settings.

In **Chapter 2: Wiring**, meet the Roadwright at the central junction map.
Wire a VPC, subnet and route table by reference. The eastern Gatekeeper then
needs a single HTTPS entrance and a role that can read exactly one manifest.
Finally, meet the West warden at the **Circular Gate**. Diagnose the two
security groups' dependency cycle and the credential in the repair notes;
separate the rules and remove the credential before choosing **Repair the gate**.
Never paste real credentials into the Scroll.

In **Scale**, the quartermaster at the Barracks supplies a small guild map.
Plan a kit and a local listing policy per guild. At the eastern Workshop, use
the Scroll's file selector to edit the root order and its reusable bucket
module. At the western Broken Module, inspect the signed callers and repair
only the child file. The inspector checks types and outputs with Terraform,
and descriptions against the workshop's own rules.

In **State**, visit the central Archives and choose **Read state** for real
`terraform state list` and `state show` output from a disposable ledger. Match
the import block to that entry. Terraform validates the instructions; the
no-change plan is for an **already-bound** fixture, not a successful live import.
At the eastern Vault, write the encrypted S3 backend with a DynamoDB locking
table and answer how it works. **Check config** never enables a remote backend.
At the western Drifted Vault, distinguish a real replacement plan and local
lock error from the story's crashed remote writer. Repair the blueprint, not
the state. There is no shell, state upload or unlock command in the game.

In **Production**, read the Broken Bridge replacement plan. Fix the span's
name rather than hiding the difference, protect it with `prevent_destroy`, and
declare its dependency on the anchor. At the Guild Hall, use the file selector
to split two existing buckets into environment calls of one shared module.
The western Legacy Monolith asks you to explain the four proposed destroys,
then refactor its four bindings without changing their IDs. `moved` blocks
are planned against a private fixture; `terraform state mv` is explained,
never run. The closing journal shows your actual tier, recorded quests,
XP and hints. Travel and replay remain available.

Godot saves unlocked chapters, current district, placement, tier, XP, hints, drafts and completions under
`user://saves` (normally the game's folder under `%APPDATA%\Godot\app_userdata`).
Version 4 preserves prior completions, drafts, hints, placement and earned
districts. A v3 save reopens its previous district even if it now unlocks
Scale; v1 profiles without reward history start at zero XP.
**Restore starter** resets only the selected editable file and tier. For a headless launcher
check without your save, use `.\tools\tasks.cmd play --headless-smoke`.

For developer screenshots, run `.\tools\tasks.cmd play --screenshots "D:\Quest captures"`
with a **new or empty** output folder. This opens a real Godot window and captures
only the game: placement, XP, all three keepers, boss casebooks and failures at
four window sizes, rebuilt landmarks and the chapter ending. Progress is
displayed in memory in Chapters 1-4. Add `--chapter 2` for Wiring, `--chapter 3`
for Scale, `--chapter 4` for State or `--chapter 5` for Production. The last uses
a throwaway save so its closing journal reports recorded progress; it never
opens the player profile. Use `docs\captures\full\M7a` for the ignored full gallery; only
named key frames belong in Git.
For first-grade timing, run `.\tools\tasks.cmd play --grade-timing B01` or
`L02`. Each fresh launcher measures three previews and records no completions.

## Local API

Run `tools\tasks.cmd serve` in a terminal after setup. It listens only on
`127.0.0.1:8765`. Stop it with Ctrl+C. There is no service installation, login
or player progress. In a second terminal:

```bat
curl.exe --noproxy "*" http://127.0.0.1:8765/health
curl.exe --noproxy "*" http://127.0.0.1:8765/v1/levels
curl.exe --noproxy "*" "http://127.0.0.1:8765/v1/levels?chapter=2"
curl.exe --noproxy "*" "http://127.0.0.1:8765/v1/levels/L01?tier=guided"
```

`guided` includes the commented starter, story, concept card and first hint.
`standard` (default) includes the starter without the teaching preamble; `expert`
gets the goal and an empty starter, with hints disabled.

POST UTF-8 `application/json`. For `POST /v1/submissions`, send
`{"level_id":"L01","tier":"standard","files":{"main.tf":"...your HCL..."}}`.
For example, `curl.exe --noproxy "*" -H "Content-Type: application/json" --data-binary "@submission.json" http://127.0.0.1:8765/v1/submissions`.
A completed grade returns the CLI grader's JSON unchanged, including rejections.
HTTP errors have `code` and `message`: `409 busy` means retry after the current
grade, `413` means too large, and `503` means the startup job probe failed.

For `POST /v1/hints/L01`, send `{"tier":"standard"}` to get the first hint.
Send the same tier and the returned `cursor` to get exactly the next layer.
The third cursor reports exhaustion. Omitting the cursor starts again; a server
restart invalidates old cursors. The game deducts the quoted cost on a successful
explicit request; the API does not keep a player ledger.

For placement, POST `{}` to `/v1/placement/start`. POST the returned `receipt`
and a zero-based `choice` to `/v1/placement/answer`. Each receipt advances
once. After six answers the response contains the recommendation, intended
chapter and legacy `starting_chapter: 1`. The client uses the intended chapter
to start Expert in Scale. Neither route returns the answer key.

The default catalog remains Chapter 1; `?chapter=2` lists Wiring and `?chapter=3`
lists Scale; `?chapter=4` lists State and `?chapter=5` lists Production. `GET /v1/levels/L07/state` takes no
arguments and returns fixed `list`/`show` output and the fixture address.
L08 supplies a `lock_question`; submit its zero-based choice as `lock-answer.txt`
alongside the HCL. For a boss, the ordinary level route returns the tier's starting view. Expert
collects the archived log with `POST /v1/bosses/B01/evidence` and its `tier`.
Send the phase's `receipt`, `tier`, `phase` and zero-based `answers` array to
`POST /v1/bosses/B01/answers`. A correct set unlocks only the next phase; an
incorrect set returns no answer key. With the phase-3 receipt, post `tier`,
`receipt` and `files` to `/v1/bosses/B01/fix` for the regular plan-only grade.
The same routes accept `B02` through `B05` in place of `B01`. Receipts are not interchangeable
between bosses, phases or tiers. The general submission route cannot skip the investigation.
L06, L10 and phase 3 of B05 add `extra_files` for the editable
`modules/bucket/main.tf`; send both files in `files`.
B03 repair adds `edit_file` and `readonly_files`. Submit only
module files: the grader supplies its own root and rejects caller replacements.

To reproduce the live acceptance check against the running server, execute
`.\.tools\python\python.exe -m tools.curl_l01`. It uses Windows `curl.exe` for
the public level view and each of the seven grading fixtures; it never applies.

## Try your own Storehouse submission

```bat
mkdir "%USERPROFILE%\my-storehouse"
copy "levels\ch1\storehouse\starter\main.tf" "%USERPROFILE%\my-storehouse\main.tf"
notepad "%USERPROFILE%\my-storehouse\main.tf"
".tools\python\python.exe" -m validator L01 "%USERPROFILE%\my-storehouse"
```

The JSON response shows the stages reached, feedback, and bounded Terraform output.
A formatting warning does not fail a valid plan. Exit codes: `0` pass, `1` rejected
submission, `2` unavailable runner or invalid invocation. The CLI has no player
progress or save file.

**Isolation boundary:** a Windows Job Object limits the parser, Terraform and all
provider children together. It is not a filesystem sandbox or a network firewall.
Offline operation relies on the HCL allowlist, fixed provider configuration,
fake credentials, local mirror and plan-only execution. Run the game as a normal
user; do not use it as a service for strangers' submissions. If Windows cannot
apply or verify the required limits, the worker does not process a submission.
A `sandbox` timeout is a runner error, not an incorrect answer. Its diagnostic
names the last Terraform command when available. `validate` is a logical step
performed by `plan` except in Archives and Vault: those run an explicit
`terraform validate` and Vault never plans. The `timings` array contains
only commands that started, their seconds and the cumulative job peak in bytes.
Each submission has one **60-second wall-clock limit** for all stages together.
If a grade times out, retry when the PC is less busy; the game waits up to
70 seconds so it can display the checker's result.

See the [current plan](Claude%20outputs/terraform-quest-plan.md), [pins, measurements and decisions](docs/DECISIONS.md)
and [level authoring guide](docs/level-authoring.md).
