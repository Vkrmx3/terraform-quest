# M3 hand-off: Godot vertical slice

**Built and headless-tested, awaiting human playthrough.** Tested commit:
`c26ded222e6a2e2b98c05bc141915bf22f81c88c` on local `main`. The engine pin
is `117db28`, the village/Scroll/save is `535e580`, and the launcher, linter
and usage docs are `8a785c0`. This report follows the tested implementation.
No player level was completed by automation. M4 has not started.

## What changed

`.\tools\tasks.cmd play` opens Harvest Village with a keyboard-controlled
character, the Storehouse keeper, and a Scroll with a tier-specific `main.tf`.
Both buttons do the full **plan-only** grade through `/v1/submissions`; no API
contract or validator limit changed. Plan previews actual Terraform changes.
Apply displays the failing stage, keeper feedback and raw diagnostic, or rebuilds
the on-screen storehouse on a real passing grade. Busy and unreachable checkers
have distinct messages, and the Scroll accepts only one request at a time.

The versioned, atomic local save remembers the tier, drafts, hints seen and
completed levels. Hints use API receipts; XP is a quote only. All illustrations
are project-drawn shapes. There are no downloaded assets or game plugins.

## Automated evidence

Run in PowerShell from the repository root. The account was not elevated.

```text
> .\tools\tasks.cmd setup
Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1, Godot 4.4.1-stable.
Windows job limits verified.

> .\tools\tasks.cmd setup --offline '.tools\downloads'
Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1, Godot 4.4.1-stable.
Windows job limits verified.

> .\.tools\python\python.exe -m pytest -q validator\tests\test_offline_setup.py
..                                                                       [100%]
2 passed in 0.53s

> .\tools\tasks.cmd play --headless-smoke
INFO:     Started server process [24488]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [24488]
Godot Engine v4.4.1.stable.official.49a5bc7b6 - https://godotengine.org

Village, L01 Scroll and loopback checker ready; no grade submitted.
```

Port 8765 had **zero listeners** after the launcher exited. A separate test held
an occupied local port, confirmed a second launcher refused it, and connected
to the original listener afterward. `play` hosts the API in its own process;
there is no independently orphanable server subprocess.

```text
> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_game.py -m slow
INFO:     Started server process [73744]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [73744]
Godot Engine v4.4.1.stable.official.49a5bc7b6 - https://godotengine.org

solution: checks/pass; 9.438 s; peak job 197373952.0 bytes
misspelled-argument: validate/fail; 5.25 s; peak job 194490368.0 bytes
M3 E2E: real Scroll preview and failed Apply matched; no level completed.
Godot during grades: max working set 91758592 bytes; private commit 40382464 bytes (152 samples).
.
1 passed, 2 deselected in 20.62s

> .\tools\tasks.cmd test
.................................................................        [100%]
65 passed, 14 deselected in 20.86s

> .\tools\tasks.cmd test --all
........................................................................ [ 91%]
.......                                                                  [100%]
79 passed in 126.64s (0:02:06)

> .\tools\tasks.cmd lint
All checks passed!
24 files already formatted
Success: no problems found
```

All commands exited 0. **660 MiB available** at full-suite start; no timeout.
The headless game itself peaked at **87.5 MiB sampled working set** and **38.5
MiB sampled private commit** during those two grades. The validator numbers
are separate Job Object peaks. The targeted measurements are from the headless
client, not estimates of windowed rendering or GPU use.

The Windows x64 Godot archive matched the official SHA-512:
`266978b803f7532edc69bdd5d8c4fdced0ea97aef1224a8879616398a2559e135520e186add06b532aa92bdfeecf6ac024634024de4b3abd69f6c34e6d6d0563`.
Offline extraction also produced the 156,348,024-byte executable in an empty
target. The pinned **gdlint 4.5.0** runs without elevation and without replacing
the validator's parser. The decision log links the upstream checksum and records
why saves publish to a new filename before removing the prior generation.

## Human playthrough checklist

1. Close any standalone checker you started. Run `.\tools\tasks.cmd play`.
   Expect a village window with a blue-clad player, a gold-coated keeper and,
   on a fresh save, a ruined storehouse.
2. Walk toward the keeper with the arrows or WASD. When the prompt changes,
   press **E** for the harvest dialogue, then **E** again. Expect the Scroll
   with `main.tf`. On a fresh save Guided has teaching comments and a first
   hint; **Next hint** reveals one more layer and quotes XP without charging it.
3. Switch to **Standard**, then **Expert**. On a fresh save expect a starter
   without the teaching preamble, then an empty editor with no Hint button.
   Go back to your preferred tier. **Restore starter** resets that tier only.
4. On Guided or Standard, try the unchanged starter. **Plan** should briefly
   disable the buttons and show the planned bucket/change summary, without
   rebuilding anything. **Apply to village** should fail at `checks` and show
   the keeper's explanation followed by the checker detail.
5. Edit the HCL yourself to meet the goal shown in the Scroll. **Plan** again;
   verify the intended change. Then choose **Apply to village**. On a pass the
   Scroll should close, the keeper should announce the harvest has a home, and
   the storehouse should gain an intact roof, door and lit window. Nothing is
   applied to AWS.
6. Close the window and relaunch `play`. Expect the restored storehouse, your
   selected tier and your own draft to remain. After closing again, no checker
   should be listening on port 8765.

## Failures, limitations and review

The first fast save test caught JSON numbers reloading as floats. The loader
now validates and normalizes integer fields; round trip, partial write, stale
generation, corruption and unknown-version checks pass. An overlong dialogue
line initially failed GDScript lint; it was split and lint passed.

**Still unverified:** what the window looks and feels like, including whether
a human can finish L01 unaided. No actual player save was used to exercise the
passing Apply. The only outstanding review input is the human playthrough result;
this is not an M3 acceptance verdict.
