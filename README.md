# Terraform Quest

Claim regions on a browser map by writing real Terraform. Five districts each
have two regions and a three-phase crisis. Clear the crisis to reveal the next
district. Play on Guided, Standard or Expert with the local checker: no AWS
account, cloud deployment or `terraform apply`.

See the five-district map on [desktop](docs/captures/W1b/09-standard-full-five-chapter-atlas-1152x648.png)
and [at phone width](docs/captures/W1b/10-standard-full-five-chapter-atlas-390x844.png).

## Set up on Windows

Use an ordinary user account on **x64 Windows 10/11**, in a writable local folder.
Clone the repository or extract **Code > Download ZIP** into that folder.
The user's temp volume must support directory junctions (normally NTFS). From the
repository root in Command Prompt:

```bat
tools\tasks.cmd setup
tools\tasks.cmd serve
```

Open **http://127.0.0.1:8765/** in Edge. The checker prints its URL but
does not launch a browser or stop another service. Ctrl+C stops it.
In PowerShell, prefix each command with `.\`.

Setup installs portable Python, locked wheels, Terraform, its AWS provider
mirror, TFLint, and Node under `.tools`, then builds the browser page. No
installed Node or Python, browser download, administrator access, PATH or
registry edit, WSL or Docker is required. Play uses only the local checker.
Use installed Microsoft Edge for browser tests.

**Offline installation:** after a successful online setup, copy the **entire**
`.tools\downloads` directory to the offline machine, alongside a matching checkout.
Keep all subdirectories, including the browser dependencies. Use the directory
itself (spaces are fine):

```bat
tools\tasks.cmd setup --offline "D:\Transfer\Quest downloads"
```

This mode does not contact a package index, GitHub or HashiCorp. Missing files and
checksum mismatches are errors, never a reason to fall back to downloading. Tests,
lint and submissions do not perform installation.

## Play the charter map

Start with six optional placement questions, or skip to the Storehouse on
Guided. An Expert recommendation opens District 3 without claiming anything;
you can still play earlier districts. Retaking placement never removes access.
Change difficulty with the Tier selector. **Plan** previews the offline result;
it never claims a region. A passing **Apply to map** awards 10/15/20 XP once.
The Vault checks backend structure and your lock choice without opening a
remote backend or running a plan. At each crisis, read the incident record,
identify the cause, then repair the blueprint. Only a passing final Apply
clears the crisis and awards 25/37.5/50 XP. **Full empire map** shows all
five districts, including those still in fog.

Guided includes the first hint; Standard reveals none until asked. Each
explicit hint request costs 1 XP, never below zero. Expert has no hints
and must request the incident record. Files, selections, phase receipts and
hints are kept separately by quest and tier. Reload a crisis to resume it.
If the checker restarts, re-enter the evidence phases; your drafts stay intact.

Claim L02, L03, L06, L07 or L09 to open its optional veteran trial. Each trial
uses the local checker and pays 5 XP once. A failed trial costs nothing.
The **Spellbook** links learned concepts back to their quests; the **Field
journal** records first-clear tiers, awards and requested hints. Clearing the
Legacy Monolith opens the closing survey. Replaying keeps the same save.
Use Tab and Shift+Tab to move between controls, including out of the editor.

Browser save v3 upgrades v1 and v2 in the same local storage slot without awarding
new claims. For old claims the journal says **Not recorded** rather than
guessing a historical tier or reward. Progress stays in this origin and
profile; it does not read Godot saves. **Export
save** writes JSON and **Import save** validates it before asking to replace
current progress (200 KB maximum). If browser storage is unavailable, the page
shows a warning: export before leaving.

## Developer checks

```bat
tools\tasks.cmd lint
tools\tasks.cmd test
tools\tasks.cmd test --all
tools\tasks.cmd web-build
tools\tasks.cmd web-test
```

The fast and full Python suites check the grader independently of the browser.
`web-test` exercises browser-save rules and the built app in installed Edge,
using isolated profiles and a real checker on an ephemeral loopback port. To
iterate on TypeScript, run `serve` and `web-dev` in separate terminals; the
Vite development page proxies API requests to the local checker.
`web-setup` restores the locked browser dependencies separately.

The retired Godot project is preserved under `legacy\godot`; `godot-final`
marks the original checkout, including its README and developer commands.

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
