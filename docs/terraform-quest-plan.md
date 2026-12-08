# Terraform Quest: Architecture Plan

> Historical M3 snapshot. Use the [current reviewer plan](../Claude%20outputs/terraform-quest-plan.md)
> for assignments and limits. Its 60-second grading deadline supersedes the 30 seconds below.

Date: 2026-12-07 (revision 5: Windows only, no admin rights, no WSL, Docker or LocalStack; next task M3)

## Instructions for the coding assistant (start here)

You are my coding assistant for a project called "Terraform Quest". This file is the complete plan and replaces any earlier copy. Read all of it, then begin the next task below straight away. Do not wait for another prompt.

**Where to read from.** Everything is on disk in this repository, and you read it directly. Do not ask me to paste anything. This plan is `Claude outputs\terraform-quest-plan.md`, and `docs\terraform-quest-plan.md` only points to it. Your own decisions and measurements are in `docs\DECISIONS.md`. Any later prompt from me may also arrive as a file in `Claude outputs\`; when I say "read the next task", open the newest `.md` file there that is not this plan. Re-read this file at the start of every milestone.

**Status.** M0, M1, M1b and M2 are built and accepted. M2 serves the local API on `127.0.0.1:8765` (`tools\tasks.cmd serve`) with one grading job at a time; its report is `Claude outputs\report-M2.md`. M1b: M1b closed on unelevated Windows: `tools\tasks.cmd test --all` gave 49 passed, `lint` passed, AWS provider stays at 3.76.1, the CPU cap stays, and the separate `validate` command is removed (plan validates). A typical grade takes about 6 s and peaks near 195 MB of the 512 MB cap. These limits are fixed: 30 s, 512,000,000 bytes, 8 processes, 100,000 submitted bytes. Never change them; if you think one is wrong, show numbers and ask.

**New hard constraints. They override anything else in this file or in the existing code.** Every player and every developer machine runs Windows, has no admin rights, and has no WSL2, Docker or Linux. Everything must install and run from a normal user folder: no installers that need elevation, no registry or PATH edits, no services, no firewall changes.

**Rules for everything you do**

1. Work on one milestone at a time. Before coding a milestone, restate its exit criterion and list the files you will create or change in a short message, then carry on unless I object.
2. Make small commits. After each change, run the tests and show me the result.
3. Do not invent scope. If the plan is unclear or a choice is mine (level order, which concept a level teaches), ask me. Where the plan says you may propose something, propose it, say so clearly, and continue with it unless I object.
4. You may draft level content (story, starter code, hints, solutions), but I will play and solve each level myself. Never mark a level as finished on my behalf.
5. Treat player-submitted Terraform as untrusted. Never relax a safety rule to make a test pass; tell me instead. If a required limit cannot be enforced, refuse to run (fail closed).
6. Use real AWS resource types with fake credentials. Docker and LocalStack are not available, so never depend on them. Never read my real AWS credentials or config. The game is fully local: no AWS account, no cloud deployment, no network calls during play.
7. Pin versions (Terraform, AWS provider, Python, Godot) and say which you chose.
8. Keep `docs/DECISIONS.md` up to date with every architectural decision you make.
9. Read everything from disk in this repository; never ask me to paste anything.

**Task hand-off protocol (so work can run without me typing prompts)**

- This section names exactly one current task with a **Task ID**. Re-read this file now and whenever it changes (check its modified time).
- Before starting, look for `Claude outputs\report-<Task ID>.md`. If it exists, that task is already done: do nothing, say so in one line, and wait for this file to change.
- If it does not exist, do the task. When you finish (or when you are blocked), write `Claude outputs\report-<Task ID>.md` containing: what you built, the commit hash, the exact test commands and their output, measurements, decisions, anything that failed or that you could not verify, and questions for me. Then stop. Do not start the next milestone yourself and do not edit the task section of this file: I review your report and write the next task.
- **Who writes what.** Only the reviewer (the Claude chat) writes the **current task** section of this file. You write only `report-<Task ID>.md`. A review verdict, if one is written, goes in `review-<Task ID>.md` in this folder, never in this file. Before any write to a shared file, re-read it first so you do not overwrite a change made since you last read it.
- A failing or unverified acceptance gate is reported as such. Never report a milestone as accepted unless every exit criterion was shown to pass.

**Your current task. Task ID: M3. Godot vertical slice**

Implement milestone M3 from the plan: a playable slice that a human can finish level 1 in.

- **Engine.** Godot **4.4.1-stable**, Windows x64, portable, installed by `tools\tasks.cmd setup` into `.tools\` with a SHA-512 check against Godot's official checksum file. No installer, no admin, no registry or PATH edits. GitHub's release CDN timed out on this network before, so support the same offline bundle folder as the other tools. Keep the Godot project in `game\`. Use GDScript only. Do not use paid or third-party assets; draw placeholders with Godot shapes and your own simple art.
- **Scenes.** One village scene with a player the keyboard can walk, one NPC (the Storehouse keeper) with a short dialogue explaining quest L01 in story words, and the Scroll: an in-game code editor (TextEdit) showing the level's starter `main.tf` for the chosen tier.
- **Buttons.** Plan and Apply. There is no real apply, ever. Both call `POST /submit` on the local API, which runs the full plan-only grade. Plan shows the stages up to and including the plan as a readable "spell preview" (the planned changes). Apply shows the checks result: on a pass the storehouse is visibly rebuilt (a simple sprite change) and a message appears; on a fail the NPC explains in plain words, with the real Terraform message underneath. Show the exact stage that failed. Show a clear "the checker is busy" message on a `409 busy` and a clear "start the game launcher" message if the API is unreachable. Disable the buttons while a grade runs (it takes about 6 s) and never send two at once.
- **Tiers and hints.** A tier selector (Guided, Standard, Expert) using the API's tier rules, and a Hint button that fetches the next hint layer with the API's receipt. Show the hint XP quote only as text; do not charge or track XP yet.
- **Save file.** A small JSON save in Godot's per-user folder (`user://`) holding the player's tier, which levels they completed, hint layers used, and the last code they wrote per level. Write it atomically, version it, and ignore a corrupt or unknown-version save instead of crashing. Only the player can complete a level; the game, never you, writes completion, and only after a real passing grade from the API.
- **Launcher.** `tools\tasks.cmd play` starts the API (reuse `serve`; refuse to start a second copy if port 8765 is already ours), waits for `/health`, starts Godot, and stops the API it started when the game exits. Never leave an orphan server running.
- **Tests.** Fast tests that run Godot headless (`--headless`) for the save file (round trip, corruption, version), the API client's response handling (pass, each failing stage, busy, unreachable), and tier and hint behaviour using canned responses. One `slow` end-to-end test that starts the real API and submits L01's reference solution and one bad case through the game's own client code in headless mode. `tools\tasks.cmd test` runs the fast set; `test --all` runs everything. Lint GDScript if a pinned linter works without admin; otherwise say so.
- **Limits.** Do not change any validator limit (30 s, 512,000,000 bytes, 8 processes, 100,000 bytes). Do not change the API contract; if you need a new route or field, propose it first and keep existing responses unchanged. Never apply.
- **Honesty about what you cannot check.** You cannot see the game window. Test everything you can headless, then write a short manual checklist in the report of exactly what I should click through to finish level 1 myself, including the expected visible result of each step. Do not claim the slice is playable until I have done that; say "built and headless-tested, awaiting human playthrough".

Exit criterion: a human can finish level 1 in the game. For your acceptance, show: `tools\tasks.cmd setup` installs Godot without admin; `tools\tasks.cmd test --all` and `lint` pass; the headless end-to-end test grades L01's reference solution and a bad case through the game client; the launcher starts and cleanly stops everything.

Record decisions and measurements (Godot version and checksum, game memory use while a grade runs, any API change) in `docs/DECISIONS.md`, write `Claude outputs\report-M3.md` as described above, and stop. If memory is low and tests time out, report exactly which ones and do not call the milestone done.

## Vision and goals

Terraform Quest is a 2D top-down RPG in Godot that runs entirely on your own machine and teaches Terraform by having you write real HCL for AWS resources. Puzzles run against free local targets, so there is no AWS account, no cloud deployment and no bill.

**Goals for release 1**

- Five chapters of two levels each, plus a debugging boss at the end of every chapter, climbing from `terraform init` to modules, state and refactoring.
- Works for both newcomers and experienced Terraform users: a placement quiz, difficulty tiers, layered hints and optional hard trials.
- Real AWS resource types (S3, IAM, VPC, security groups, EC2) and real error patterns, so the skills transfer to AWS work.
- Every level and boss is checked automatically against a level spec, and CI proves each reference solution passes and each known-bad submission fails.
- Installs and runs on Windows from a normal user folder with no admin rights, no WSL, no Docker and no Linux. Works offline once the tools are installed.

**Non-goals for release 1**

- Any AWS deployment, accounts, credits or hosted backend. No multiplayer, leaderboards, mobile builds or login.
- Teaching providers other than AWS.
- Linux or macOS support, Docker, LocalStack or WSL. These may be added later for people who have them, but nothing may depend on them.

**Done means:** a new player can finish chapter 1 in under 45 minutes with no outside help, an experienced player can skip to chapter 3 after the placement quiz and still find the bosses hard, and the whole game installs and runs on a Windows laptop without admin rights and costs nothing to run.

## Game design

The player explores a village whose buildings have crumbled because its "state" was lost, and rebuilds each one by writing Terraform. The loop is: talk to a villager, read the quest, edit the config, run `plan`, then run `apply`.

**Core loop (about 5 to 10 minutes per level)**

1. Walk the village and talk to an NPC who explains the problem in story terms.
2. Open the Scroll, an in-game code editor with the level's starter `main.tf`.
3. Press Plan: the game shows the planned changes as a readable spell preview.
4. Press Apply: the validator runs the checks; passing rebuilds the building and opens the next area.
5. Fail: the NPC explains what is wrong in plain words, with the real Terraform message underneath.

**Built for newcomers and experts alike**

- **Placement quiz.** A short adaptive quiz of five to eight questions chooses the first chapter, easier after a miss and harder after a hit. Experienced players can skip ahead; anyone can change this later.
- **Difficulty tiers.** Guided shows the story hint, starter code with comments and a short concept card. Standard shows starter code only. Expert shows only the goal and an empty file.
- **Layered hints.** Three steps per level: a nudge, the concept, then the near-answer. Each costs XP, and Expert tier hides the hint button.
- **Veteran trials.** An optional harder version of each level, such as using `for_each` instead of `count`, adding `validation` blocks, passing `tflint`, or solving it in fewer lines.
- **Boss difficulty.** On Guided the boss gives the error log. On Expert it gives only the symptom and the player has to find the evidence.

**Player-facing pieces**

- World: one tile-based village hub plus one small area per level, loaded as separate scenes.
- Scroll UI: Godot `CodeEdit` with HCL syntax colouring, a read-only plan panel, and a hint button.
- Progression: XP, a spellbook of learned concepts, unlocked buildings and a boss tracker.
- Reset: the player can always restore the starter code for a level.

**Design rules**

- Never teach a concept without a task that needs it in the same level.
- One new idea per level; earlier ideas return inside later puzzles and bosses.
- Every check message names what is wrong, not just that something is.

## Curriculum

Five chapters, two levels each, then a boss that uses only what the chapter taught. All resources are real AWS types, graded from offline plans and seeded state files. Nothing is ever applied and no emulator is needed. Chapter 1 is the vertical slice.

| Chapter | Level | Place | Concept taught | Player task | Check type |
| --- | --- | --- | --- | --- | --- |
| 1 Foundations | 1 | Storehouse | Provider, resource, init/plan/apply | Create an S3 bucket with the required name | Plan JSON |
| 1 Foundations | 2 | Signpost Square | Variables, outputs, locals, tags | Parameterise the bucket and expose its name | Plan JSON + variables |
| 2 Wiring | 3 | Road Network | References and implicit dependencies | Build a VPC, subnet and route table wired together | Plan JSON |
| 2 Wiring | 4 | Gatehouse | Security groups, IAM role and policy | Open only port 443 and attach a least-privilege role | Plan JSON + policy rules |
| 3 Scale | 5 | Barracks | `count`, `for_each`, data sources | Create one bucket per guild from a map | Plan JSON |
| 3 Scale | 6 | Workshop | Modules | Extract the bucket into a module and call it twice | Plan JSON + structure |
| 4 State | 7 | Archives | State, `terraform state`, `import` | Import an existing bucket without recreating it | Plan JSON + seeded state |
| 4 State | 8 | Vault | Remote backends and state locking | Write a correct S3 backend block with locking and explain how the lock works | Structure |
| 5 Production | 9 | Broken Bridge | `lifecycle`, `depends_on`, reading plans | Stop a config from replacing a resource it should keep | Plan JSON |
| 5 Production | 10 | Guild Hall | Environments, refactor, `moved` blocks | Split a flat config into dev and prod modules | Plan JSON + structure |

**Bosses: real debugging, one per chapter**

Each boss ships a broken config, a seeded state file where needed, and error output, and has three phases: read the evidence, name the cause, then fix it without breaking anything else. The fix is checked for the right result and for no unwanted destroys.

| Boss | After chapter | Scenario | What the player must do |
| --- | --- | --- | --- |
| The Phantom Bucket | 1 | Misspelled attribute, wrong type, missing required argument, provider config error | Decode the errors and make the config valid |
| The Circular Gate | 2 | Two security groups reference each other and nothing will apply | Break the cycle with separate rules, and remove a hardcoded access key |
| The Broken Module | 3 | Module with wrong variable types, a missing output and an undocumented variable | Repair the module interface without changing callers |
| The Drifted Vault | 4 | The state file disagrees with the config as if someone changed a resource by hand, the plan wants to replace it, and the error log shows a stale lock from a crashed run | Reconcile the drift and keep the resource; in the answer phases, diagnose the lock and name the safe way to clear it |
| The Legacy Monolith (final) | 5 | A messy flat config with copy-pasted resources | Refactor into modules using `moved` blocks and `state mv` with zero destroys in the plan |

**Optional side bosses** for later: a failed apply that left resources half-built, and a config that leaks secrets into state and output.

**Offline rule.** Every level must be gradable with no network and no emulator. Data sources are limited to ones that compute locally (for example `aws_iam_policy_document`), and each level allowlists exactly what it permits.

**Level spec fields** (one YAML file per level or boss, see Repository layout): `id`, `title`, `story`, `chapter`, `concepts`, `starter_code`, `fixtures`, `allowed_resources`, `checks`, `hints`, `tiers`, `trial`, `reference_solution`.

**Check types**

- Plan JSON: run `terraform plan`, export with `terraform show -json`, then assert on `resource_changes` (type, count, attribute values, absence of destroys).
- Seeded state: the level ships a `terraform.tfstate`; the validator plans against it offline and asserts on the plan JSON, including `import` and `moved` blocks. Nothing is ever applied.
- Structure: parse the HCL and assert on things like module calls and variable declarations.
- Scenario fixtures: a level can start from a seeded `terraform.tfstate` that disagrees with the config, which is how drift and import bosses are staged with no cloud and no emulator.

## System architecture

Everything runs on the player's Windows machine, in a normal user folder, with no admin rights. A Godot client talks to a small local validator service over `127.0.0.1`, and the validator runs Terraform in a temporary folder. There is no emulator and no Docker.

| Component | Tech | Responsibility |
| --- | --- | --- |
| Game client | Godot 4 (portable zip), GDScript | World, dialogue, Scroll editor, local save file, calls the validator, shows results |
| Validator service | Python 3.12 (per-user, no installer), `python-hcl2`, FastAPI from M2, Terraform CLI for Windows | Loads levels, runs the staged checks in a Windows Job Object, returns structured results |
| Level content | YAML, starter files, seeded state fixtures in `levels/` | Single source of truth for levels and bosses |
| Save data | One JSON file in the user's app data folder | XP, completed levels, hints used, tier, placement result |

**One mode.** The earlier lite and full split is dropped. Every level and boss is graded offline from plan JSON, seeded state fixtures and structure checks, so every player gets the whole game.

**Request flow for one submission**

1. Player presses Apply in the Scroll; the client sends the level id, tier and file contents to `POST /v1/submissions` on localhost.
2. The validator loads the level spec and runs the staged checks (next section).
3. It returns a result per stage, plus feedback text and the raw Terraform output.
4. The client shows the feedback, updates the save file, and unlocks the next area on a pass.

**Decisions to keep stable**

- The client never runs Terraform itself. It only calls the local validator, so the check logic lives in one place and is easy to test.
- The level spec format is the contract between content, validator and client; change it deliberately and version it.
- No accounts, no network calls to the internet during play, no telemetry.
- Keep it light: one validator process, one JSON save file, no containers, no services.

## Answer validation

Player HCL is untrusted code. The validator rejects dangerous constructs first, then runs Terraform in a limited Windows process and judges the output against the level spec. Every stage returns a pass or fail with a message, and later stages run only if earlier ones pass. Nothing is ever applied.

**Stages**

1. **Static safety scan.** Parse with `python-hcl2` and allow only what the level permits. Reject `provisioner` blocks, `local-exec`, the `external` and `http` data sources, `file()` or `templatefile()` outside the workspace, any `module` source that is not on the allowlist, and any provider other than `aws`. Widen the allowlist level by level, deliberately (variables, outputs, locals and nested blocks arrive with the levels that teach them).
2. **Format and syntax.** `terraform fmt -check` (warn only) and `terraform validate`.
3. **Plan.** `terraform init` using a local provider mirror (no registry access), then `terraform plan -refresh=false -out=plan.bin` and `terraform show -json plan.bin`.
4. **Spec checks.** Run the level's `checks` against the plan JSON: resource types and counts, attribute values, tags, no unexpected `delete` or `replace` actions.
5. **Seeded state check (state levels and the state boss).** Copy the level's `terraform.tfstate` fixture into the workspace and plan against it offline. Assert on the plan JSON, including `import` and `moved` blocks. Offline `terraform state list`, `mv` and `rm` on a local state file may also be used for grading.
6. **Structure check.** Parse the HCL for module calls, variable, output and backend declarations where the level asks for them.

**Boss scoring.** Each boss has three phases. Phases 1 and 2 are multiple-choice or short answers checked against the spec (which resource is failing, what caused it). Phase 3 is a normal submission and passes only if the fix works and the plan shows no unexpected destroys.

**Check spec example** (shape only; the assistant fills in the schema):

```yaml
id: L01
checks:
  - type: plan_resource
    resource_type: aws_s3_bucket
    count: 1
    attributes:
      bucket: village-storehouse
  - type: plan_forbid_actions
    actions: [delete, replace]
```

**Runner rules (Windows, no admin)**

- Limits: 30 seconds wall time, 512 MB memory, one CPU's worth, a cap on child processes, 100 KB total submission size.
- Enforce them with a Windows Job Object created from user mode (memory limit, CPU rate cap, active process limit, kill on close), which needs no admin rights. If the limits cannot be applied, refuse to run.
- A temporary workspace per run in the user's temp folder, deleted afterwards. A cleared environment: fake AWS credentials, `HOME` and temp variables pointing at the workspace, and no `AWS_*` or `TF_*` settings inherited from the player.
- Terraform and the AWS provider come from a local mirror with a committed lock file, and a private CLI config file. No registry access, no checkpoint calls.
- Windows cannot block a process's network access without admin rights. The runner relies on the scan (no data sources that reach out, no provisioners, no modules, no unlisted providers), plan-only operation with `-refresh=false`, and provider endpoints pointed at `127.0.0.1`. Record this as an accepted residual risk in `docs/DECISIONS.md`.
- Later, optionally: look at a restricted token, low integrity level or AppContainer if they work without admin rights.
- Terraform and provider versions are pinned and checksummed. Prefer the newest AWS provider 5.x that fits the budget. Measure cold and warm runs, because antivirus scanning of a large provider binary may slow the first run.

**Known limits to plan for**

- Plan-only checks cannot see values computed at apply time, so avoid asserting on them.
- Plan against seeded state cannot reproduce every real-world failure. Where a scenario cannot be staged honestly, make it a question-and-answer phase instead.

## Local runtime and packaging

There is no cloud deployment. The game ships as a portable Godot export plus a small local validator, and Terraform is practised by the player inside the game. Everything installs into one user folder.

| Piece | How it runs locally | Notes |
| --- | --- | --- |
| Godot client | Portable zip (4.4.1-stable), unzipped into the tools folder, or an exported Windows build | No installer |
| Python | Per-user: a single `uv` executable or Python's embeddable zip | Pinned version, no admin |
| Validator service | `python -m validator`, on `127.0.0.1:8765` from M2, started by a script | Pinned dependencies |
| Terraform CLI | Windows amd64 zip unzipped to `.tools\bin`, checksum verified | Provider mirror stored locally so `init` works offline |
| Save file | `save.json` under the user's app data folder | Versioned schema |

**Conventions**

- A `tools/tasks.py` task runner with `setup`, `test`, `lint` and later `dev` and `export`, plus `.cmd` wrappers. No `just`, no PowerShell execution policy changes, no admin.
- Setup writes only inside the repository folder and the user's own app data folder. It never edits PATH, the registry or system settings.
- Downloads come from `releases.hashicorp.com` and GitHub, with checksum verification. If a corporate proxy blocks them, provide an offline bundle (a folder or zip that can be copied in by hand) and say so clearly.
- Handle folder names with spaces and Windows path rules everywhere.
- A first-run check screen in the game that says what is missing and how to fix it.
- Everything the validator writes goes into a temporary folder that is deleted after each run.
- Pin the versions of Terraform, the AWS provider and Python packages, and commit the lock files.

## Repository, save data and local API

One monorepo keeps content, code and tooling together.

```text
terraform-quest/
  client/            Godot 4 project (scenes, scripts, ui, assets)
  validator/         FastAPI app, check engine, sandbox runner, tests
  levels/            ch1/ ... ch5/ each level and boss has:
                       level.yaml, starter/, fixtures/, solution/, bad/
  tools/             provider mirror script, Terraform and tflint pins
  tools/tasks.py     setup, test, lint, export (with .cmd wrappers; no just, no admin)
  .github/workflows/ ci.yml (tests and level regression on a Windows runner)
  docs/              this plan, decisions log, level authoring guide
```

Each level and boss folder holds a `solution/` that must pass and a `bad/` folder of submissions that must fail. They become the validator's regression tests.

**Save file (`save.json`)**

| Field | Meaning |
| --- | --- |
| `version` | Schema version for migrations |
| `tier` | `guided`, `standard` or `expert` |
| `placement` | Placement quiz result and starting chapter |
| `levels` | Per level: `status`, `attempts`, `hints_used`, `trial_done`, `completed_at` |
| `bosses` | Per boss: `status`, `phase`, `attempts` |
| `xp` | Total experience points |

**Local API contract (version 1, localhost only)**

| Method and path | Purpose | Returns |
| --- | --- | --- |
| `GET /health` | Check the validator and Terraform | Versions and runner status |
| `GET /v1/levels` | List levels and bosses with chapter | id, title, chapter, kind |
| `GET /v1/levels/{id}` | Content for play, for the chosen tier | story, starter code, hint count, fixtures info |
| `POST /v1/submissions` | Check a submission | Per-stage results, overall pass, feedback text, raw output |
| `POST /v1/hints/{id}` | Next hint for a level | Hint text, XP cost |

The validator binds to `127.0.0.1` only, needs no login, and returns errors as `{code, message}` JSON. It never returns reference solutions to the client.

## Safety, cost and testing

The player's HCL is code that runs on their own computer, so the runner's limits and the safety scan still matter. Cost is zero by design.

**Safety**

- Treat every submission as untrusted: static scan, a temporary workspace, a Job Object with time, memory and process limits, and size limits.
- The validator listens on `127.0.0.1` only, so nothing else on the network can reach it.
- Block the dangerous constructs listed under Answer validation (`local-exec`, `external`, outside file reads, unknown providers).
- Use fake AWS credentials, clear every inherited `AWS_*` and `TF_*` variable, and never read the player's real AWS config or credentials files.
- Fail closed: if a limit cannot be applied, the validator refuses to run rather than running without it.
- Never run `terraform apply`.

**Cost**

- No AWS account, no hosting, no paid services. Everything is free: Godot, Python, Terraform.

**Testing**

| Layer | What | Tool |
| --- | --- | --- |
| Validator unit | Static scan rules, spec check functions, save-file handling | `pytest` |
| Level regression | Every `solution/` passes, every `bad/` fails at its intended stage, per level and boss | `pytest` driving the validator |
| Runner | Time, memory and process limits actually kill a runaway process; refuses to start without limits | `pytest` on Windows |
| API | Routes, error shapes, tier handling | `pytest` with FastAPI's test client |
| Client | Scroll UI scripts, API client, save migration | GUT or GdUnit4 |
| Lint | Python style, HCL in `levels/` formatted | `ruff`, `terraform fmt`, `tflint` |
| CI | The whole suite on a Windows runner (and optionally Linux) | GitHub Actions |
| End to end | Boot the validator, submit chapter 1 solutions, assert the save file updates | Script in CI |

## Build order

Build a playable vertical slice first. Each milestone ends with something that runs and a test that proves it. Everything runs on Windows with no admin rights.

1. **M0, Repo and tooling. Done** (Linux and WSL2 version; replaced in M1b by the Windows task runner).
2. **M1, Validator core. Done** (safety scan, plan stage, plan checks, level 1 with six bad cases). Its Linux sandbox is superseded by M1b.
3. **M1b, Windows-native validator. Done and accepted** (49 tests pass, AWS 3.76.1, about 6 s per grade). Job Object runner, Windows tool setup without `just` or admin, provider version measurement, offline bundle option.
4. **M2, Local API. Done and accepted.** FastAPI routes for levels, submissions and hints, serving tiers. Exit: `curl` can fetch level 1 and submit a solution.
5. **M3, Godot slice. Next.** One village scene, one NPC, the Scroll editor, plan and apply buttons, result panel and a save file, wired to the local API. Exit: a human can finish level 1 in the game.
6. **M4, Chapter 1 complete.** Level 2 (widen the scan for variables, outputs and locals), the Phantom Bucket boss, placement quiz, tiers and the hint system. Exit: the 45-minute chapter 1 playthrough works on all three tiers.
7. **M5, Chapters 2 and 3.** Levels 3 to 6 (widen the scan for nested blocks, local-only data sources and modules) and the Circular Gate and Broken Module bosses. Exit: every solution passes and every bad case fails in CI.
8. **M6, State levels with no emulator.** Levels 7 and 8 and the Drifted Vault boss using seeded state fixtures, `import` and `moved` blocks in plan JSON, and structure checks for backend blocks. Exit: all state levels pass and fail correctly offline.
9. **M7, Chapter 5 and polish.** Levels 9 and 10, the Legacy Monolith final boss, veteran trials, art, sound and a Windows export. Exit: a friend plays chapter 1 unaided, and an experienced Terraform user finds the final boss hard.

**Order of risk:** the Windows runner and the AWS provider speed (M1b), and how honestly seeded state can stage the drift, import and lock scenarios (M6), are the likeliest sources of surprises, so test them early and hardest.

## Milestone prompt template

For milestones after the first task, I will use this prompt. The rules at the top of this file still apply.

```text
Implement milestone M<N> from the plan: <name>.
Exit criterion: <copy from Build order>.
Constraints: <anything specific, e.g. Python 3.12, no new dependencies>.
First reply with your step list and the files you will touch, then continue unless I object.
```

**Decisions made**

- Use Terraform (not OpenTofu) in the validator. Revisit OpenTofu support later if wanted.
- Run the validator from a launch script at first; have the game start it automatically once everything works.
- Placement quiz: adaptive, five to eight questions.
- Optional veteran trials start in chapter 2.
- Windows only, no admin rights, no WSL, Docker, Linux or LocalStack. Every level is graded offline from plans, seeded state fixtures and structure checks, and nothing is ever applied.
- Isolation on Windows is a Job Object plus the static safety scan. This is weaker than the earlier Linux sandbox and is accepted for a single-player game on the player's own machine.
- No `just`: a Python task runner with `.cmd` wrappers.
