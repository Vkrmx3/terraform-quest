# Terraform Quest: Architecture Plan

Date: 2026-12-04

## Instructions for the coding assistant (start here)

You are my coding assistant for a project called "Terraform Quest". This file is the complete plan. Read all of it, then begin the first task below straight away. Do not wait for another prompt.

**Rules for everything you do**

1. Work on one milestone at a time. Before coding a milestone, restate its exit criterion and list the files you will create or change in a short message, then carry on unless I object.
2. Make small commits. After each change, run the tests and show me the result.
3. Do not invent scope. If the plan is unclear or a choice is mine (level order, which concept a level teaches), ask me. Where the plan says you may propose something, propose it, say so clearly, and continue with it unless I object.
4. You may draft level content (story, starter code, hints, solutions), but I will play and solve each level myself. Never mark a level as finished on my behalf.
5. Treat player-submitted Terraform as untrusted. Never relax a sandbox rule to make a test pass; tell me instead.
6. Use real AWS resource types, always pointed at fake credentials and LocalStack endpoints. Never read my real AWS credentials or config. This is a fully local game: no AWS account, no cloud deployment, no accounts, no network calls during play.
7. Pin versions (Terraform, AWS provider, Python, Godot, LocalStack image) and say which you chose.
8. Keep a `docs/DECISIONS.md` log of any architectural decision you make.

**Your first task: milestones M0 and M1, in lite mode only (no Docker or LocalStack yet)**

- Create the monorepo layout from "Repository, save data and local API".
- Add a `justfile` with `setup`, `test` and `lint` targets.
- Build the validator package with: the static HCL safety scan, the plan stage using a local provider mirror, and the `plan_resource` and `plan_forbid_actions` checks.
- Add level 1 (an S3 bucket named `village-storehouse`) with `level.yaml`, a `starter/`, a passing `solution/` and at least five failing `bad/` cases, including one that uses a `local-exec` provisioner and one that uses an unlisted provider.
- Write `pytest` tests that run every solution and every bad case.
- Propose the `level.yaml` schema in your first message, then continue with it unless I object.

Exit criteria: `just setup && just test` passes on a clean machine, the level 1 solution passes, and every level 1 bad case fails.

**When the first task is done:** stop, summarise what you built and what you decided, and wait for my next milestone prompt. Use the milestone prompt template near the end of this file for later milestones.

## Vision and goals

Terraform Quest is a 2D top-down RPG in Godot that runs entirely on your own machine and teaches Terraform by having you write real HCL for AWS resources. Puzzles run against free local targets, so there is no AWS account, no cloud deployment and no bill.

**Goals for release 1**

- Five chapters of two levels each, plus a debugging boss at the end of every chapter, climbing from `terraform init` to modules, state and refactoring.
- Works for both newcomers and experienced Terraform users: a placement quiz, difficulty tiers, layered hints and optional hard trials.
- Real AWS resource types (S3, IAM, VPC, security groups, EC2) and real error patterns, so the skills transfer to AWS work.
- Every level and boss is checked automatically against a level spec, and CI proves each reference solution passes and each known-bad submission fails.
- Starts with one command and runs offline once the tools are installed.

**Non-goals for release 1**

- Any AWS deployment, accounts, credits or hosted backend. No multiplayer, leaderboards, mobile builds or login.
- Teaching providers other than AWS.

**Done means:** a new player can finish chapter 1 in under 45 minutes with no outside help, an experienced player can skip to chapter 3 after the placement quiz and still find the bosses hard, and nothing in the game costs money to run.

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

Five chapters, two levels each, then a boss that uses only what the chapter taught. All resources are real AWS types that LocalStack can emulate or that a plan can describe. Chapter 1 is the vertical slice.

| Chapter | Level | Place | Concept taught | Player task | Check type |
| --- | --- | --- | --- | --- | --- |
| 1 Foundations | 1 | Storehouse | Provider, resource, init/plan/apply | Create an S3 bucket with the required name | Plan JSON |
| 1 Foundations | 2 | Signpost Square | Variables, outputs, locals, tags | Parameterise the bucket and expose its name | Plan JSON + variables |
| 2 Wiring | 3 | Road Network | References and implicit dependencies | Build a VPC, subnet and route table wired together | Plan JSON |
| 2 Wiring | 4 | Gatehouse | Security groups, IAM role and policy | Open only port 443 and attach a least-privilege role | Plan JSON + policy rules |
| 3 Scale | 5 | Barracks | `count`, `for_each`, data sources | Create one bucket per guild from a map | Plan JSON |
| 3 Scale | 6 | Workshop | Modules | Extract the bucket into a module and call it twice | Plan JSON + structure |
| 4 State | 7 | Archives | State, `terraform state`, `import` | Import an existing bucket without recreating it | Apply on LocalStack |
| 4 State | 8 | Vault | Remote backend and locking | Move local state into an S3 backend on LocalStack | Apply on LocalStack |
| 5 Production | 9 | Broken Bridge | `lifecycle`, `depends_on`, reading plans | Stop a config from replacing a resource it should keep | Plan JSON |
| 5 Production | 10 | Guild Hall | Environments, refactor, `moved` blocks | Split a flat config into dev and prod modules | Apply + structure |

**Bosses: real debugging, one per chapter**

Each boss ships a broken config, a seeded state file where needed, and error output, and has three phases: read the evidence, name the cause, then fix it without breaking anything else. The fix is checked for the right result and for no unwanted destroys.

| Boss | After chapter | Scenario | What the player must do |
| --- | --- | --- | --- |
| The Phantom Bucket | 1 | Misspelled attribute, wrong type, missing required argument, provider config error | Decode the errors and make the config valid |
| The Circular Gate | 2 | Two security groups reference each other and nothing will apply | Break the cycle with separate rules, and remove a hardcoded access key |
| The Broken Module | 3 | Module with wrong variable types, a missing output and an undocumented variable | Repair the module interface without changing callers |
| The Drifted Vault | 4 | A resource was changed by hand, the plan wants to destroy it, and a stale state lock blocks the way | Reconcile the drift, clear the lock safely, keep the resource |
| The Legacy Monolith (final) | 5 | A messy flat config with copy-pasted resources | Refactor into modules using `moved` blocks and `state mv` with zero destroys in the plan |

**Optional side bosses** for later: a failed apply that left resources half-built, and a config that leaks secrets into state and output.

**Level spec fields** (one YAML file per level or boss, see Repository layout): `id`, `title`, `story`, `chapter`, `concepts`, `starter_code`, `fixtures`, `allowed_resources`, `checks`, `hints`, `tiers`, `trial`, `reference_solution`.

**Check types**

- Plan JSON: run `terraform plan`, export with `terraform show -json`, then assert on `resource_changes` (type, count, attribute values, absence of destroys).
- Apply on LocalStack: apply against the emulator, then query it with boto3 to confirm the result.
- Structure: parse the HCL and assert on things like module calls and variable declarations.
- Scenario fixtures: a level can start from a seeded `terraform.tfstate` and a LocalStack seed script, which is how drift, import and lock bosses are staged.

## System architecture

Everything runs on the player's machine. A Godot client talks to a small local validator service over `127.0.0.1`, and the validator runs Terraform in a temporary folder, with LocalStack as the optional fake AWS.

| Component | Tech | Responsibility |
| --- | --- | --- |
| Game client | Godot 4, GDScript | World, dialogue, Scroll editor, local save file, calls the validator, shows results |
| Validator service | Python 3.12, FastAPI, `python-hcl2`, Terraform CLI | Loads levels, runs the staged checks in a sandbox, returns structured results |
| Emulator (optional) | LocalStack in Docker | Fake AWS endpoint for apply-based levels and boss scenarios |
| Level content | YAML, starter files, fixtures in `levels/` | Single source of truth for levels and bosses |
| Save data | One JSON file in the user's data folder | XP, completed levels, hints used, tier, placement result |

**Two run modes**

- **Lite mode (default).** Needs only the Godot app, Python and the Terraform binary. Runs every plan-based level and boss with no Docker.
- **Full mode.** Adds Docker Compose with LocalStack, which unlocks apply-based levels (7, 8, 10) and the state bosses. The game checks for Docker at start and marks those levels as unavailable if it is missing.

**Request flow for one submission**

1. Player presses Apply in the Scroll; the client sends the level id, tier and file contents to `POST /v1/submissions` on localhost.
2. The validator loads the level spec and runs the staged checks (next section).
3. It returns a result per stage, plus feedback text and the raw Terraform output.
4. The client shows the feedback, updates the save file, and unlocks the next area on a pass.

**Decisions to keep stable**

- The client never runs Terraform itself. It only calls the local validator, so the check logic lives in one place and is easy to test.
- The level spec format is the contract between content, validator and client; change it deliberately and version it.
- No accounts, no network calls to the internet during play, no telemetry.
- Keep it light: one process for the validator, one optional container for LocalStack, one JSON save file.

## Answer validation

Player HCL is untrusted code, so the validator rejects dangerous constructs first, then runs Terraform in a locked-down container and judges the output against the level spec. Every stage returns a pass or fail with a message, and later stages run only if earlier ones pass.

**Stages**

1. **Static safety scan.** Parse with `python-hcl2` and reject `provisioner` blocks, `local-exec`, the `external` and `http` data sources, `file()` or `templatefile()` outside the workspace, any `module` source that is not on the allowlist, and any provider other than `aws`.
2. **Format and syntax.** `terraform fmt -check` (warn only) and `terraform validate`.
3. **Plan.** `terraform init` using a pre-baked provider mirror (no registry access), then `terraform plan -out=plan.bin` and `terraform show -json plan.bin`.
4. **Spec checks.** Run the level's `checks` against the plan JSON: resource types and counts, attribute values, tags, no unexpected `delete` or `replace` actions.
5. **Apply check (full mode: levels 7, 8, 10 and the state bosses).** `terraform apply` against LocalStack, then query it with boto3 and compare with the expected result.
6. **Structure check.** Parse the HCL for module calls, variable and output declarations where the level asks for them.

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

**Sandbox rules for the validator**

- Non-root user, read-only root filesystem where possible, a temp workspace per submission that is deleted afterwards.
- No outbound network except to the LocalStack endpoint; providers come from a local mirror.
- Hard limits: 30 seconds wall time, 512 MB memory, 1 CPU, 100 KB total submission size.
- Fake AWS credentials and `skip_credentials_validation`, `skip_requesting_account_id` and custom endpoints pointing at LocalStack.
- Terraform and provider versions pinned; the lock file is part of the installed tools, not the submission.

**Known limits to plan for**

- LocalStack's free edition does not emulate every AWS service or behaviour. Before building a level, confirm its resources work there; if not, make it a plan-only level.
- Plan-only checks cannot see values computed at apply time, so avoid asserting on them.

## Local runtime and packaging

There is no cloud deployment. The game ships as a Godot desktop export plus a small local validator, and Terraform is practised by the player inside the game, not by deploying the game.

| Piece | How it runs locally | Notes |
| --- | --- | --- |
| Godot client | Exported desktop app, or run from the editor during development | Windows, macOS and Linux exports from one project |
| Validator service | `python -m validator` on `127.0.0.1:8765`, started by the game or by a launch script | Pinned Python dependencies in a virtual environment |
| Terraform CLI | Installed binary at a pinned version, found on `PATH` or in a `tools/` folder | Provider mirror stored locally so `init` works offline |
| LocalStack | `docker compose up localstack`, started only in full mode | Pin the image version; check which services the free edition supports |
| Save file | `save.json` in the OS user data folder | Versioned schema so updates do not break old saves |

**Conventions**

- A `make` or `just` target for each job: `setup`, `dev` (validator plus Godot), `test`, `lint`, `export`.
- A first-run check screen that tells the player what is missing (Terraform, Python, Docker) and how to install it, instead of failing silently.
- A pre-fetched provider bundle so the first `terraform init` never needs the internet.
- Everything the validator writes goes into a temporary folder that is deleted after each run.
- Pin the versions of Terraform, the AWS provider, Python packages and the LocalStack image, and commit the lock file.

**Optional later:** a single-file installer, or a Docker image that bundles the validator and Terraform for people who do not want to install them separately.

## Repository, save data and local API

One monorepo keeps content, code and tooling together.

```text
terraform-quest/
  client/            Godot 4 project (scenes, scripts, ui, assets)
  validator/         FastAPI app, check engine, sandbox runner, tests
  levels/            ch1/ ... ch5/ each level and boss has:
                       level.yaml, starter/, fixtures/, solution/, bad/
  tools/             provider mirror script, Terraform and tflint pins
  docker-compose.yml LocalStack only (full mode)
  justfile           setup, dev, test, lint, export
  .github/workflows/ ci.yml (tests and level regression)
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
| `GET /health` | Check the validator, Terraform and Docker status | Versions and which modes are available |
| `GET /v1/levels` | List levels and bosses with chapter and required mode | id, title, chapter, kind, needs_full_mode |
| `GET /v1/levels/{id}` | Content for play, for the chosen tier | story, starter code, hint count, fixtures info |
| `POST /v1/submissions` | Check a submission | Per-stage results, overall pass, feedback text, raw output |
| `POST /v1/hints/{id}` | Next hint for a level | Hint text, XP cost |

The validator binds to `127.0.0.1` only, needs no login, and returns errors as `{code, message}` JSON. It never returns reference solutions to the client.

## Safety, cost and testing

Even on one machine the player's HCL is code that runs on their computer, so the sandbox rules still matter. Cost is zero by design.

**Safety**

- Treat every submission as untrusted: static scan, a temporary workspace, timeouts and size limits.
- The validator listens on `127.0.0.1` only, so nothing else on the network can reach it.
- Block the dangerous constructs listed under Answer validation (`local-exec`, `external`, outside file reads, unknown providers).
- Use fake AWS credentials and point every provider endpoint at LocalStack, so a mistake can never touch a real account.
- Never read or use the player's real AWS credentials or config files; clear `AWS_*` environment variables before running Terraform.

**Cost**

- No AWS account, no hosting, no paid services. Everything is free and open source: Godot, Python, Terraform, LocalStack's free edition.
- Idle cost is nothing: LocalStack starts only in full mode and stops when the game closes.

**Testing**

| Layer | What | Tool |
| --- | --- | --- |
| Validator unit | Static scan rules, spec check functions, save-file handling | `pytest` |
| Level regression | Every `solution/` passes, every `bad/` fails, per level and boss | `pytest` driving the validator, with LocalStack for full-mode levels |
| API | Routes, error shapes, tier handling | `pytest` with FastAPI's test client |
| Client | Scroll UI scripts, API client, save migration | GUT or GdUnit4 |
| Lint | Python style, HCL in `levels/` formatted | `ruff`, `terraform fmt`, `tflint` |
| End to end | Boot the validator, submit chapter 1 solutions, assert the save file updates | Script in CI |

## Build order

Build a playable vertical slice first, in lite mode, before adding LocalStack. Each milestone ends with something that runs and a test that proves it.

1. **M0, Repo and tooling.** Monorepo skeleton, `justfile`, pinned Terraform and Python, CI running `pytest` and linters. Exit: `just setup && just test` passes on a clean machine.
2. **M1, Validator core.** Static scan, plan stage and plan-based checks, with the level 1 spec, solution and bad examples. Exit: the level 1 solution passes and all its bad cases fail.
3. **M2, Local API.** FastAPI routes for levels, submissions and hints, serving tiers. Exit: `curl` can fetch level 1 and submit a solution.
4. **M3, Godot slice.** One village scene, one NPC, the Scroll editor, plan and apply buttons, result panel and a save file, wired to the local API. Exit: a human can finish level 1 in the game.
5. **M4, Chapter 1 complete.** Level 2, the Phantom Bucket boss, placement quiz, tiers and the hint system. Exit: the 45-minute chapter 1 playthrough works on all three tiers.
6. **M5, Chapters 2 and 3.** Levels 3 to 6 and the Circular Gate and Broken Module bosses, all plan-based. Exit: every solution passes and every bad case fails in CI.
7. **M6, Full mode.** Add LocalStack, first-run checks, fixtures and seeded state; build levels 7 and 8 and the Drifted Vault boss. Exit: state levels pass in full mode and are cleanly disabled without Docker.
8. **M7, Chapter 5 and polish.** Levels 9 and 10, the Legacy Monolith final boss, veteran trials, art, sound and a desktop export. Exit: a friend plays chapter 1 unaided, and an experienced Terraform user finds the final boss hard.

**Order of risk:** the validator sandbox (M1) and how well LocalStack covers the services used in the state levels (M6) are the likeliest sources of surprises, so test them early and hardest.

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
