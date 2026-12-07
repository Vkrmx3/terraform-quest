# M4a hand-off: Signpost Square

**Ready for review.** Tested code: `f4ba4a17ad85b900000e1cbe359cfe759278c88f`.
The L02 reference passed through the HTTP API and Godot. All seven bad cases
failed at their intended stage, the L01 two-process reload passed, and all 18
final [real-window PNGs](../docs/captures/M4a) were opened and inspected.
Unelevated setup, full tests and lint passed. No real save was used or changed,
no infrastructure was applied, and M4b has not started.

## What changed

`1fcc24e` first closed the M3 gap on the previous single-level game. A new slow
test starts with a fresh temporary profile, checks the Standard starter and
empty Expert editor, edits an identifiable Standard draft, grades the real L01
reference through the Scroll and lets the game record it. It **closes Godot**.
A second process loads the same profile from disk and verifies the storehouse,
tier and exact draft. This is the only automation that records a real level
ID; its profile is deleted. The extended test also visits the second keeper
and previews the L02 reference without recording L02.

`5577893` adds the [level](../levels/ch1/signpost-square/level.yaml), starter,
three tiers and hints, fixture, reference and seven regression cases. L02
asks for one S3 bucket named by `var.bucket_name`, its two required tags
from a local map, and `output "bucket_name"` taken from the resource. The
keeper supplies the input: a player's fallback default is never the value the
runner uses. Schema v1 has optional fixture, binding and output-check fields;
the original L01 spec and response fields did not change.

`f4ba4a1` makes the east road keeper appear only after the storehouse is
rebuilt. The same Scroll fetches, hints and grades for the chosen keeper;
drafts and hint counts do not cross levels. The village header reads `0/2`,
`1/2` with directions east, then `2/2`. A failed Apply or successful Plan
cannot rebuild a landmark. `32df771` fixes the repeat-setup failure below.

## What the validator checks

`resource_changes` supplies the actual bucket name and known tags. Rather than
grading exact source text, the existing HCL parse identifies a direct
`var.bucket_name` and a direct `local.<chosen_name>`: hardcoding the right
literal or declaring an unused local does not pass. Local and resource labels
can differ from the reference. For the output, `output_changes.after` must be
known and equal the planned bucket name; the output's configuration references
must also include the bucket attribute. The value alone cannot distinguish a
coincidentally matching constant. No apply-time value is needed.

| Rejection coverage | What it prevents |
| --- | --- |
| `provider`, resource provider selection, `terraform`/backend | Replacing the trusted AWS settings, endpoint, provider or local-state policy. |
| `data` (including HTTP and external), `module` | Fetches, external programs, and evaluating unreviewed module code. |
| Provisioners and other nested blocks, including lifecycle, variable validation and output preconditions | Host command hooks or extra evaluation and lifecycle behavior outside this level. No nested block was needed. |
| Unlisted resources, `import`, `moved`, unnecessary resource/output attributes | Different provider operations, state changes or unintended instance expansion. A tags map is an attribute value, not a nested block. |
| Extra variable names, unsupported input types, `.tfvars`, auto-var JSON and override files | Untrusted input values, hidden defaults for extra variables or overrides of runner-controlled configuration. Allowed defaults on fixture-backed variables lose to the explicit trusted file. |
| Outside/nonliteral file reads, nonallowlisted functions, advanced templates and heredocs | Host file disclosure or indirect evaluation outside the submission. Both old and new declaration contexts are covered. |
| `variable`, `locals` and `output` in L01 | Accidentally granting the first quest L02's wider input policy. `test_l01_does_not_inherit_signpost_blocks` rejects each declaration separately. |

The 30 s total, 512,000,000-byte aggregate job memory, eight-process, one
logical CPU's worth and 100,000-byte submission limits remain in force. Pins
are unchanged: Terraform 1.9.8, AWS 3.76.1, Python 3.12.12, Godot 4.4.1.
The [decision log](../docs/DECISIONS.md) records all eight L02 time/memory pairs.

## Commands and results

From the repository root in PowerShell; Windows reported `Elevated: False`.
The transcripts below show the result lines, omitting routine startup and shutdown output.

```text
> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_game.py::test_l01_passing_apply_survives_a_game_restart
L01 recorded in disposable profile
L01 restored from disk
1 passed in 19.60s

> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_rules.py validator\tests\test_levels.py validator\tests\test_api.py -k 'L02 or signpost or test_unsafe_or_unsupported or test_output_requires or test_submission_cannot_supply_control_files'
L02 solution: checks/pass; 25.89 s; peak job 201019392 bytes
L02 forbidden-module: safety/fail; 1.735 s; peak job 29433856 bytes
L02 hardcoded-name: checks/fail; 10.531 s; peak job 207417344 bytes
L02 missing-output: checks/fail; 11.375 s; peak job 201658368 bytes
L02 unused-local: checks/fail; 8.531 s; peak job 207679488 bytes
L02 unused-variable: checks/fail; 8.531 s; peak job 194805760 bytes
L02 wrong-output: checks/fail; 8.687 s; peak job 194760704 bytes
L02 wrong-tags: checks/fail; 6.797 s; peak job 198529024 bytes
70 passed, 43 deselected in 98.37s (0:01:38)

> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_game.py -k 'headless_save or passing_apply_survives'
M3 fast: save integrity, stage feedback, tier drafts, hint receipts and single flight passed.
L01 recorded in disposable profile
L02 reference through game: checks/pass; 6.766 s; peak job 199053312.0 bytes
L01 restored from disk
2 passed, 3 deselected in 25.94s
```

The API regression inspects the actual plan from `POST /v1/submissions`: it
contains the fixture value and not the reference's deliberately different
default. The Godot test above also uses a real loopback socket. For each
negative fixture the suite asserts both stage/status and the diagnostic from
`bad\expected.yaml`, not merely a nonzero exit.

```text
> .\.tools\python\python.exe -m pytest -q validator\tests\test_offline_setup.py
3 passed in 8.28s

> .\tools\tasks.cmd setup
Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1, Godot 4.4.1-stable.
Windows job limits verified.

> .\tools\tasks.cmd test --all
........................................................................ [ 55%]
..........................................................               [100%]
130 passed in 187.81s (0:03:07)

> .\tools\tasks.cmd lint
All checks passed!
24 files already formatted
Success: no problems found
```

Available physical memory at final suite start: **1,850 MiB**. No grading
timeouts. The first measured reference took 25.890 s, so the faster repeat
grades should not be read as a guaranteed upper bound.

## Visual inspection

```text
> .\tools\tasks.cmd play --screenshots 'docs\captures\M4a'
01-village: window (960, 640); PNG (960, 640)
02-guided: window (960, 640); PNG (960, 640)
03-standard: window (971, 692); PNG (971, 647)
04-expert: window (1152, 648); PNG (972, 648)
L01 Plan starter: checks/fail; 6.641 s; peak job 202129408.0 bytes
05-plan: window (1152, 648); PNG (972, 648)
L01 Apply starter: checks/fail; 6.844 s; peak job 199348224.0 bytes
06-failed-971x692: window (971, 692); PNG (971, 647)
07-failed-960x640: window (960, 640); PNG (960, 640)
08-failed-1152x648: window (1152, 648); PNG (972, 648)
09-failed-maximized: window (1920, 991); PNG (1486, 991)
L01 Apply reference (display only): checks/pass; 7.172 s; peak job 190820352.0 bytes
10-rebuilt: window (960, 640); PNG (960, 640)
11-L02-guided: window (960, 640); PNG (960, 640)
12-L02-standard: window (971, 692); PNG (971, 647)
13-L02-expert: window (1152, 648); PNG (972, 648)
L02 Apply starter: checks/fail; 6.688 s; peak job 199938048.0 bytes
14-L02-failed-971x692: window (971, 692); PNG (971, 647)
15-L02-failed-960x640: window (960, 640); PNG (960, 640)
16-L02-failed-1152x648: window (1152, 648); PNG (972, 648)
17-L02-failed-maximized: window (1920, 991); PNG (1486, 991)
L02 Apply reference (display only): checks/pass; 6.797 s; peak job 204484608.0 bytes
18-L02-rebuilt: window (960, 640); PNG (960, 640)
Window captures complete; no level recorded.
Captured game PNGs: D:\IP\Proof of Concepts\Terraform-Quest\docs\captures\M4a
```

Use a **new or empty folder** to reproduce. No listeners on port 8765 remained.
Godot captures its game viewport, not letterboxing, OS chrome or other windows.
All 18 published frames total 2,821,479 bytes. The capture uses an isolated
profile and disables completion recording, but not actual grading or redraws.

In frames 01-10 the east keeper is absent before the first rebuild and present
after it. Guided, Standard, Expert and the Plan summary remain distinct. In
[L02 Guided](../docs/captures/M4a/11-L02-guided.png) the full brief, code,
layer-1 hint and buttons fit. Standard omits the preamble; Expert has an empty
editor and no hint pane. The initial L02 frames exposed black-on-dark member
names after `var.`; I set their syntax color explicitly and regenerated the
gallery. In the final frames `var.bucket_name` reads clearly. In all four
failed-Apply sizes the separate hint and result show layer 2, `Failed stage:
checks`, and the missing tags/local/output without footer overlap. In
[frame 18](../docs/captures/M4a/18-L02-rebuilt.png) the broken post becomes an
upright gold arrow, the header reads `2/2 rebuilt`, and the road keeper's
success message is visible.

## Exact API diff

`git diff --unified=0 2fb86b1 f4ba4a1 -- validator/api.py`:

```diff
diff --git a/validator/api.py b/validator/api.py
index 2c7773d..1cc60c1 100644
--- a/validator/api.py
+++ b/validator/api.py
@@ -169 +169 @@ def levels():
-    return [summary(spec) for _, spec in app.state.catalog.values()]
+    return [summary(app.state.catalog[key][1]) for key in sorted(app.state.catalog)]
```

The catalog formerly followed directory names; `signpost-square` would sort
before `storehouse`. Ordering by ID keeps the existing L01 entry first and
appends L02. The same detail, hint and submission routes handle both levels.
No new field or different response for an existing L01 request.

## Failures, unverified paths and review

The first plain `setup` retried PyPI, then failed with `No matching distribution
found for annotated-doc==0.0.7` after repeated HTTPS read timeouts. Its verified
wheel was already on disk. Plain setup now checks the entire wheel lock locally
with pip before trying an index. A real no-index cache test and the unchanged
plain `setup` invocation passed. **Fresh online downloads on this network were
not verified.** No dependency was unpinned and no check was disabled.

The owner accepted the M3 human-playthrough risk; automated reload and image
inspection are not a human playthrough of either level. No L02 completion was
written to disk by automation, even in the screenshot profile. No outstanding
design question; the next assignment remains the reviewer's decision.
