# M5a hand-off: Chapter 2, Wiring

**Ready for review.** Tested implementation: `737f635743496ecc197c7bde79c588ff20c6e5ae`.
Unelevated setup, lint and **205 tests** passed.
The real Godot client completed **both chapters** on Guided, Standard and
Expert in three fresh disposable profiles. End balances were **87, 132 and
180 XP**. The three Wiring references passed and all twelve bad cases failed
at their intended stages. These are scripted results, not a human playthrough
or a reviewer verdict. No player's save or real AWS configuration was used.
Nothing was deployed.

## What the player can do

| Place | Task | What the grader proves |
| --- | --- | --- |
| Road Network (L03, central junction map) | Connect the VPC, subnet, route table and association. | The known `/24` is inside `10.42.0.0/16`. Each of four direct HCL links matches a plan configuration reference to the correct managed resource; no guessed ID is accepted. |
| Gatehouse (L04, east) | Open one HTTPS entrance and grant access to one manifest. | One separate TCP 443 ingress rule from `10.42.1.0/24`; one EC2 trust principal and one attached role policy, allowing only `s3:GetObject` on `arn:aws:s3:::village-gate/manifest.json`. The grader reads the planned policy JSON. |
| The Circular Gate (B02, west) | Read the casebook, identify the causes, then repair the configuration. | Two distinct groups in the VPC, with two opposing standalone HTTPS rules, no cycle, no visible credential and no deletes/replacements. Generic submissions, another boss's receipt and a wrong-phase receipt do not unlock repair. Expert must collect the evidence. |

Chapter 2 opens after the Phantom Bucket or a recorded intended chapter of
2 or higher. Travel is explicit in the chapter header. Tier overrides and
later lower-scoring retakes do not revoke access. A skip does not mark any
Chapter 1 level complete, or unlock the two later Wiring keepers. The same
scene, Scroll, boss engine and reward path serve both districts. Settings
reopens the active district's ending. Save v3 preserves v2 XP (including
half points), hints, placement, completions and per-tier drafts. V1 still
migrates with zero historical XP. Both migration routes are tested from disk,
including invalid newer generations.

Schema v1 gains an optional, exact per-resource attribute allowlist and four
checks: `plan_reference`, `subnet_in_vpc`, `iam_policy`, `reciprocal_rules`.
Only the two IAM policy fields admit `jsonencode`; calls nested inside are
still scanned. There is no new nested block, data source, provider, network
endpoint, environment inheritance, runner exemption or `terraform apply`.
See [authoring guidance](../docs/level-authoring.md) and [decisions](../docs/DECISIONS.md).

## Two different observations in the boss casebook

- **A, authoring capture:** the pinned `terraform validate -no-color` on the
  checked-in, credential-free `bad/inline-rules/main.tf` in a private prepared
  workspace and bounded Windows job exited 1. Its diagnostic was
  `Error: Cycle: aws_security_group.west, aws_security_group.east`; peak job
  commit was **137,617,408 bytes**. This is not a normal submission. The
  normal scanner rejects inline ingress, and the legal-flat `still-cycle`
  regression independently reaches a real Terraform `plan` cycle.
- **B, live player path:** `.\.tools\python\python.exe -m validator B02
  levels\ch2\circular-gate\starter` exited 1, **safety/fail**, 1.234 s,
  21,012,480 bytes, no Terraform commands. Message: `Remove the AWS
  credential-shaped string. The quest supplies its provider.` The windowed
  repair reproduced it. An unrelated `.txt` beside otherwise valid HCL also
  fails. The ID and secret in fixtures/tests are only AWS's published examples.

The scanner checks *contents* of every submitted `.tf`, `.txt` and `.tftpl`,
including comments, before HCL parsing; it does not echo the match. Shapes are
not proof a credential is real: unrelated 40-character strings can match,
and other formats, encoded, computed or split credentials are not reliably
detected. This is not a general secret detector or a network firewall.

## First and repeat grades: every new fixture

Command: `.\.tools\python\python.exe -m tools.measure_wiring`. Each row is
the first and second submission in a fresh API process, through the real
FastAPI handlers and bounded grader (including both boss answer receipts).
Each grade gets a fresh workspace. Seconds are worker wall time, bytes are
peak aggregate Windows job **commit**, not RSS or game memory. Windows and
antivirus caches were not flushed. No extra warm-up job was introduced.

| Quest / fixture | Final stage | First s | First bytes | Repeat s | Repeat bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| L03 solution | checks/pass | 9.453 | 195,596,288 | 10.016 | 202,166,272 |
| L03 typed-id | checks/fail | 10.015 | 197,693,440 | 12.156 | 194,924,544 |
| L03 outside-vpc | checks/fail | 11.969 | 205,668,352 | 11.140 | 196,747,264 |
| L03 missing-junction | checks/fail | 14.344 | 204,947,456 | 9.860 | 209,719,296 |
| L04 solution | checks/pass | 7.875 | 194,580,480 | 7.344 | 198,770,688 |
| L04 open-port | checks/fail | 8.688 | 200,667,136 | 9.032 | 198,418,432 |
| L04 wildcard-action | checks/fail | 7.203 | 209,043,456 | 7.297 | 203,227,136 |
| L04 wildcard-resource | checks/fail | 7.735 | 206,766,080 | 7.265 | 200,429,568 |
| L04 wrong-trust | checks/fail | 7.187 | 199,716,864 | 8.703 | 202,072,064 |
| L04 unattached | checks/fail | 7.516 | 201,375,744 | 8.343 | 200,929,280 |
| B02 solution | checks/pass | 7.406 | 200,663,040 | 8.969 | 198,901,760 |
| B02 inline-rules | safety/fail | 1.078 | 30,097,408 | 1.078 | 30,097,408 |
| B02 key-in-note | safety/fail | 1.015 | 21,057,536 | 0.968 | 21,024,768 |
| B02 one-way | checks/fail | 7.391 | 200,699,904 | 9.578 | 195,858,432 |
| B02 still-cycle | plan/fail | 6.516 | 151,158,784 | 4.578 | 158,539,776 |

**20-second flag: none in these 30 grades.** The fixed limits remain 30 s,
512,000,000 bytes, eight processes, one logical CPU's worth, and 100,000
submitted bytes including filenames. No timeout or runner error was counted
as an intended rejection.

## Two-chapter client runs

`.\.tools\python\python.exe -m pytest -q -s validator\tests\test_game.py -k fresh_profile_completes_both_chapters`
reported `3 passed, 6 deselected in 207.49s`. The test uses the real local
checker and Godot UI, not direct writes of level completions. A test-only
driver stands at the unlocked keepers, opens their Scrolls, selects answers
and submits the checked-in references. Timings below are the workers' six
grades per tier, not time spent solving, walking or answering.

| Tier | L01 s | L02 s | B01 s | L03 s | L04 s | B02 s | Total grading s | Ending XP / hint requests |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Guided | 10.703 | 10.063 | 8.328 | 11.938 | 11.641 | 10.000 | **62.673** | **87 / 4** |
| Standard | 7.610 | 7.906 | 8.265 | 7.203 | 10.234 | 10.422 | **51.640** | **132 / 4** |
| Expert | 7.281 | 8.031 | 10.109 | 7.406 | 7.391 | 8.844 | **49.062** | **180 / 0** |

The first explicit hint at zero is counted but cannot make XP negative.
At the first ending the balances were 44, 66.5 and 90. Standard's separate
post-ending replay of L03 (10.500 s, not in the six-grade total) left 132 XP.
Expert traveled to Wiring *before* B01, returned to Foundations, retook
placement with a Guided result and still retained travel after overriding
the playing tier back to Expert. All three profiles were read back from disk.

## Existing HTTP contract

`.\.tools\python\python.exe -m tools.compare_ch1_api 9332036 737f635 --placement`
reported `122 identical requests and byte-identical HTTP status/body pairs.`
This is the 93 old exchanges plus 29 placement exchanges, including the three
recommendations, invalid choice and receipt reuse. The two isolated revision
snapshots fix the probe/grade payload, signing key, question/choice order and
quiz receipts **only for byte comparison**. Real plan timing and memory are
not deterministic; the real grades are measured separately above. The
credential rejection on previously acceptable credential-shaped text is the
intentional new safety behavior, not a claim that arbitrary inputs are identical.

`git diff --unified=0 9332036 737f635 -- validator/api.py` (complete change):

```diff
diff --git a/validator/api.py b/validator/api.py
index 9d1d43a..bf03d08 100644
--- a/validator/api.py
+++ b/validator/api.py
@@ -209,2 +209,4 @@ def summary(spec):
-def levels():
-    entries = [summary(spec) for _, spec in app.state.catalog.values()]
+def levels(chapter: int = 1):
+    entries = [
+        summary(spec) for _, spec in app.state.catalog.values() if spec["chapter"] == chapter
+    ]
```

Default discovery remains Chapter 1; `GET /v1/levels?chapter=2` returns
L03, L04 and B02. The quiz's `starting_chapter: 1` is unchanged. The client
uses the recorded intended chapter for travel.

## Window and repository evidence

`.\tools\tasks.cmd play --screenshots 'docs\captures\full\M5a' --chapter 2`
ended with `Window captures complete; no level recorded.` I opened and
visually inspected **all 35 final PNGs**, not just the committed selection.
The first pass exposed dark numeric port values and low-contrast labels on
the road. Numbers now have a light color, labels have a dark backing, the
brief fits the Gatehouse ARN, and both boss diagnostics fit together. The
final captures show distinct Guided/Standard/Expert workspaces, the sealed
Expert symptom, all three investigation/repair phases, failed checks beside
hints, restored places, the header and the ending. Long error lists scroll
inside their own result panel rather than covering the actions.

For each captured state the driver checked containment and non-overlap at
**960x640**, **971x692**, **1152x648**, and maximized (**1920x991** here).
Aspect-preserving viewport PNG sizes were 960x640, 971x647, 972x648 and
1486x991. Only the game viewport was captured. The independent, display-only
chapter-skip route ended at **43 XP / 3 hints**, not the two-chapter totals.
Its temporary save directory was never created.

The complete 35-frame gallery is local and ignored (**5,653,513 bytes**).
Only [ten named key frames](../docs/captures/M5a) are committed (**1,081,537
bytes**): header, L03 Guided, L04 Standard, B02 Guided evidence, Expert
symptom/causes/fix, the safety rejection, restored district, and ending.
No earlier gallery or Git history was rewritten.

## Unelevated verification

Commands were run from the repository root on x64 Windows. Shell elevation
check: `False`. Banners and repeated worker rows are omitted below.

```text
> .\tools\tasks.cmd setup
Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1, Godot 4.4.1-stable.
Windows job limits verified.

> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_levels.py -k 'L03 or L04 or B02'
15 passed, 25 deselected in 144.74s

> .\.tools\python\python.exe -m pytest -q validator\tests\test_api.py -k 'second_district or boss_receipts'
2 passed, 42 deselected in 2.51s

> .\.tools\python\python.exe -m pytest -q validator\tests\test_game.py -k 'save_feedback or migrate'
2 passed, 7 deselected in 8.54s

> .\tools\tasks.cmd lint
All checks passed!
28 files already formatted
Success: no problems found

> $env:PYTEST_ADDOPTS='-s'
> .\tools\tasks.cmd test --all
Through Chapter 2 guided: 87 XP; 4 hints; 71.017 total grading s
Through Chapter 2 standard: 132 XP; 4 hints; 72.093 total grading s
Through Chapter 2 expert: 180 XP; 0 hints; 69.422 total grading s
205 passed in 904.01s (0:15:04)
```

`-s` made worker observations visible; it did not alter test selection or
limits. No individually reported Wiring grade exceeded 20 s in the full
suite either. The closest was L04 `open-port`, **19.328 s / 198,062,080
bytes**, at its intended `checks/fail`. The launcher left no listener on
`127.0.0.1:8765`. Python was the pinned portable **3.12.12**.

**During development:** a migration test initially wrote its second legacy
fixture below a newer valid generation and correctly loaded the newer one.
The regression now isolates the two old profiles and checks each new
generation on disk. GDScript lint also caught complex branching, which was
split into district-specific paths. Neither fix relaxed validation.

**Not verified:** a human solving either chapter without help, the 45-minute
human goal, other display scaling or slower/low-memory PCs. No cloud run,
live AWS credentials, real player save or CI push was used. No Chapter 3
work was started. No design decision is required to review this hand-off.
