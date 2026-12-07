# M5b hand-off: Chapter 3, Scale

**Ready for review; not a reviewer verdict.** Tested implementation:
`17166375107cafda2123e695fa09cdc70b48fbc1` (grader/content: `0276b48`).
Unelevated setup and lint passed. **233 tests passed in 602.30 s**, down
**301.71 s (33.4%)** from M5a's 904.01 s. All three new references passed
through the API and the real Godot client; all eleven known-bad fixtures
failed at their intended stage. No individually observed Scale grade exceeded
20 s. These were scripted runs, not a human playthrough.

## What changed

| Place | Player task | What a passing grade proves |
| --- | --- | --- |
| Barracks (L05, central quartermaster) | Expand one bucket declaration over the quest's `amber`/`moss` guild map. Count local policy documents and export their JSON as `roster`. | Both keyed bucket instances have their assigned names. The directly bound output contains one policy per guild in key order, each allowing only `s3:ListBucket` on its own bucket ARN. |
| Workshop (L06, eastern patternmaker) | Use the Scroll's file selector to write the root orders and one reusable child module. | Two root calls use `./modules/bucket`; `name` and `guild` are string inputs, and child output `bucket_name` returns the bucket attribute. The plan has one bucket under each call, with the two required name/tag pairs. |
| The Broken Module (B03, western inspector) | Read the evidence, diagnose three interface defects, then repair the child without editing its callers. | Both original callers work, both inputs have nonblank descriptions, the output contract is restored, the two buckets are correct, and there are no deletes or replacements. |

Chapter 3 opens on B02 defeat or recorded intended chapter >=3. A new Expert
placement starts in Scale; it does not mark earlier quests complete. Returning
v3 players keep their active district. Lower-scoring retakes and tier changes
do not revoke access. Save v4 preserves XP (including half points), progress,
hints and drafts; Workshop drafts retain both files per tier, while boss
drafts retain only the editable child. Disk tests cover v1/v2/v3 migrations
and fallback from a corrupt newer generation. The game now has a Scale
header, travel, keeper interactions, landmark restoration and an ending.

## Grading bounds and offline proof

Only Barracks admits `for_each = var.guilds` on a bucket and `count` on
`aws_iam_policy_document`. The map is supplied by the quest, not a player
default; it must contain 1-4 entries. `count` must be a literal 0-4 or
`length(var.guilds)`. The schema and scanner admit the needed `map(string)`
and `values(var.guilds)` expressions, not arbitrary calls or comprehensions.
Every other data type stays forbidden. No previous chapter gains expansion.

Workshop and B03 allow at most two root calls to one literal local source,
no nested calls and no expansion of a module. Nested files undergo the same
Windows name/link, credential-shape and UTF-8 byte checks as root files;
their complete relative names count against the 100,000-byte budget. At B03
the grader rejects **any submitted root file before Terraform**, scans the
repository's `fixtures\caller.tf` with the child, then installs that caller
as `main.tf`. The read-only editor is for the player, not the enforcement
mechanism.

All levels have a **20-instance ceiling** before init and after plan, including
data reads and each copy of a module's resources. Focused rejection tests cover
oversized or computed expansions, other data types, registry/git/URL/absolute
and escaping sources, module depth, a third call, nested paths and byte
charges, a Windows junction, a replaced caller, and the 20/21 boundary.
B03 rejects generic submissions, wrong answers, out-of-order repairs and
receipts for a different boss or tier. Expert must obtain the evidence first.

Fixed authoring probes used two fresh Windows jobs, the local provider mirror,
`init -backend=false -lockfile=readonly`, `plan -refresh=false` and `show -json`:

```text
> .\.tools\python\python.exe -m tools.probe_scale
barracks: init -lockfile=readonly; plan -refresh=false; ['aws_s3_bucket.kit["amber"]', 'aws_s3_bucket.kit["moss"]']; 0 service/proxy connections; 9.157 s, peak 178094080 bytes.
Two local policy documents: ['arn:aws:s3:::quest-amber-kit', 'arn:aws:s3:::quest-moss-kit']
workshop: init -lockfile=readonly; plan -refresh=false; ['module.amber.aws_s3_bucket.kit', 'module.moss.aws_s3_bucket.kit']; 0 service/proxy connections; 10.265 s, peak 231645184 bytes.
```

The private loopback trap monitored the configured service endpoints and
HTTP(S) proxies. It saw **zero connections**; this is not a machine-wide
packet trace. Local Terraform/provider RPC is expected. The Job Object is
not a filesystem sandbox or a network firewall. The fail-closed limits stay
at 30 s, 512,000,000 bytes aggregate job commit, eight processes, one logical
CPU's worth and 100,000 submitted bytes. Nothing ran `terraform apply`.

**What failed during authoring:** already evaluated data reads did not appear
in Terraform 1.9.8's `planned_values`. The grader now checks the actual
`roster` JSON and accounts for those declared data addresses when enforcing
the cap. An output block initially placed inside another block produced an
unsupported-block error; it was moved to the correct scope. Neither fix
relaxes the checks.

## B03 casebook: two Terraform failures, one quest rule

The starter's number/bool input declarations reject the text passed by both
signed orders: `Error: Invalid value for input variable` (`a number is
required` / `a bool is required`). Fixing just the input types exposes the
second real plan failure in `output "dispatch"`: `Error: Unsupported
attribute` / `This object does not have an attribute named "bucket_name".`
Once the plan is valid, an undocumented input fails **checks**, not Terraform:
`Give each module variable a nonempty description.` The casebook labels that
third observation as the workshop's rule. No diagnostic was invented.

## First and repeat measurements

Command: `.\.tools\python\python.exe -m tools.measure_wiring ch3`. A single
pair can be reproduced by appending the quest ID and fixture name. Each pair
starts a fresh API process; both submissions use the real worker and separate
workspaces. Boss repairs traverse the answer receipts. "Cold" means first in
that process, not a flushed Windows or antivirus cache. Bytes are peak
aggregate **job commit**, not RSS. Three reference passes, eleven intended
fixture failures and three intentionally failing starters:

| Quest / input | Final stage | Cold s | Cold bytes | Warm s | Warm bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| L05 solution | checks/pass | 8.797 | 202,063,872 | 8.688 | 202,571,776 |
| L05 starter | checks/fail | 7.156 | 200,232,960 | 8.656 | 193,290,240 |
| L05 no-roster | checks/fail | 17.625 | 193,695,744 | 10.531 | 206,725,120 |
| L05 wrong-policy | checks/fail | 7.406 | 210,006,016 | 7.203 | 194,043,904 |
| L05 too-many | safety/fail | 1.297 | 30,318,592 | 1.078 | 30,142,464 |
| L05 other-data | safety/fail | 1.312 | 29,286,400 | 1.078 | 29,564,928 |
| L06 solution | checks/pass | 8.625 | 204,124,160 | 7.953 | 205,430,784 |
| L06 starter | checks/fail | 7.719 | 191,557,632 | 8.141 | 196,960,256 |
| L06 one-call | checks/fail | 7.063 | 199,737,344 | 8.406 | 199,204,864 |
| L06 missing-output | checks/fail | 7.156 | 202,305,536 | 6.687 | 204,341,248 |
| L06 remote-source | safety/fail | 1.094 | 29,515,776 | 1.062 | 29,577,216 |
| B03 solution | checks/pass | 8.640 | 205,762,560 | 8.016 | 198,021,120 |
| B03 starter | plan/fail | 4.703 | 191,098,880 | 4.797 | 191,012,864 |
| B03 wrong-types | plan/fail | 5.172 | 196,628,480 | 4.922 | 184,737,792 |
| B03 missing-output | plan/fail | 4.219 | 198,926,336 | 5.157 | 201,048,064 |
| B03 no-description | checks/fail | 7.250 | 197,111,808 | 7.078 | 198,733,824 |
| B03 caller-edit | safety/fail | 0.891 | 21,245,952 | 0.907 | 20,762,624 |

**20-second flags: none.** Across the 34 paired grades the slowest was L05
`no-roster` (17.625 s); the highest commit was L05 `wrong-policy`
(210,006,016 bytes). Including the game and window runs, the slowest
observed Scale grade was the L05 starter at **17.828 s / 202,964,992 bytes**.
No single new grade approached 25 s. The first timing batch stopped while
printing Terraform's tree glyphs to a redirected Windows stream; the timing
driver now uses `backslashreplace`, and the remaining pairs were rerun.

## Real-client runs and suite time

Each run used a fresh throwaway profile and the actual Godot village, editor,
boss choices, grade handler and save file. Standard played all nine quests,
including the B02 unlock and a separate reward-free L03 replay. Guided and
Expert played the three Scale quests. Expert checked its direct placement,
sealed casebook and retained access after a lower retake. Guided used an Expert
placement retake and kept Guided as its playing tier. Scripted grading time
excludes solving, walking and reading; the full-path total includes the replay.

| Tier | L05 / L06 / B03 s (final suite) | Scale s | Whole run s | Ending XP / hint requests |
| --- | --- | ---: | ---: | ---: |
| Guided | 7.406 / 7.594 / 6.672 | 21.672 | 21.672 | 44 / 2 |
| Standard | 10.046 / 6.891 / 6.578 | 23.515 | 98.202 | 197.5 / 6 |
| Expert | 8.359 / 8.579 / 8.484 | 25.422 | 25.422 | 90 / 0 |

Standard reached the preceding endings at 66.5 and 132 XP; replay took
6.969 s and gave no additional XP. The independent focused run ended at the
same balances: Guided 30.171 s, Standard 26.876 s for Scale / 86.002 s
overall, Expert 31.126 s. These multi-grade totals are not per-job times.

The suite now grades each discovered old and new fixture **once** through its
real HTTP handler and original worker. This combines the former duplicate L01,
L02-reference and B01 API runs with their worker assertions; status, error
stage/message, fixture-over-default and hostile ambient-setting checks remain.
Only Standard repeats the earlier chapters in the campaign script, rather than
replaying them on every tier. Separate tier projections, placement, hints,
receipts, preview/failed Apply, three-process reload and migration checks
remain. No parallel grading or higher limits. Measured suite time:
**15:04.01 -> 10:02.30**.

## Additive HTTP contract

No endpoint was added or removed. `GET /v1/levels?chapter=3` now discovers
L05, L06 and B03. L06 adds `extra_files` for the editable child, empty on
Expert; B03 phase 3 adds `edit_file` for the child and `readonly_files` for
the caller. File keys on the wire use canonical `modules/bucket/main.tf`.
Existing routes, response fields, receipts and the single-job lock still
apply. The old quiz response retains `starting_chapter: 1`; the client now
resolves and saves the real starting district. Full implementation diff:

```diff
diff --git a/validator/api.py b/validator/api.py
index bf03d08..06da1e6 100644
--- a/validator/api.py
+++ b/validator/api.py
@@ -20 +20 @@ from . import sandbox
-from .inputs import MAX_BYTES, Rejected, TooLarge, check_files
+from .inputs import CHILD_FILE, MAX_BYTES, Rejected, TooLarge, check_files
@@ -238,2 +238,2 @@ def boss_entry(level_id):
-def starter(root, spec, tier):
-    source = (root / spec["starter_code"]).read_text(encoding="utf-8")
+def starter(root, spec, tier, path=None):
+    source = (root / (path or spec["starter_code"])).read_text(encoding="utf-8")
@@ -249,0 +250,2 @@ def boss_phase(root, spec, tier, phase):
+        if spec.get("scale_policy") == "locked_module":
+            view.update(edit_file=CHILD_FILE, readonly_files={"main.tf": spec["caller_text"]})
@@ -294,0 +297,6 @@ def level(level_id: str, tier: Tier = "standard"):
+    if spec.get("scale_policy") == "module":
+        view["extra_files"] = {
+            CHILD_FILE: starter(root, spec, tier, "starter/" + CHILD_FILE)
+            if tier != "expert"
+            else ""
+        }
@@ -352 +360 @@ def grade_files(spec, files):
-        check_files(files)
+        check_files(files, spec.get("scale_policy") in {"module", "locked_module"})
```

```text
> .\.tools\python\python.exe -m tools.compare_ch1_api 2fe6327 1716637 --wiring
203 identical requests and byte-identical HTTP status/body pairs.
```

The two revision snapshots fix nondeterministic worker results, choice order
and receipts for this comparison only. The exchanges include both earlier
chapters, placement and busy responses. This does not claim that arbitrary
inputs are identical: the global instance ceiling is intentional. Real grade
results are reported separately above.

## Verification and visual evidence

Commands ran from the repository root on x64 Windows with a normal user
token (administrator role: `False`). Portable Python **3.12.12**. Selected
terminal output below omits banners and repeated per-grade rows:

```text
> .\tools\tasks.cmd setup
Installed Terraform 1.9.8, hashicorp/aws 3.76.1 (offline mirror), TFLint 0.59.1, Godot 4.4.1-stable.
Windows job limits verified.

> .\.tools\python\python.exe -m pytest -q validator\tests\test_scale.py validator\tests\test_rules.py validator\tests\test_api.py validator\tests\test_wiring.py
158 passed in 16.26s
> .\.tools\python\python.exe -m pytest -q validator\tests\test_scale.py
28 passed in 0.88s
> .\.tools\python\python.exe -m pytest -q -s validator\tests\test_game.py -k 'legacy_profiles or fresh_profile'
4 passed, 5 deselected in 181.13s (0:03:01)

> .\tools\tasks.cmd lint
All checks passed!
30 files already formatted
Success: no problems found
> $env:PYTEST_ADDOPTS='-s'
> .\tools\tasks.cmd test --all
233 passed in 602.30s (0:10:02)

> .\tools\tasks.cmd play --screenshots 'D:\IP\Proof of Concepts\Terraform-Quest\docs\captures\full\M5b' --chapter 3
Window captures complete; no level recorded.
```

I opened and inspected **all 29 final viewport PNGs**: both levels on all
three tiers, root/child editing, all boss phases, the signed caller, failure
feedback, placement, chapter header, restored landmarks and ending. The first
pass led to clearer Workshop instructions, legible read-only caller text and
a Guided hint explaining when file selection opens. No overlap was seen on
the final pass. Each state was checked at **960x640**, **971x692**,
**1152x648**, and maximized (**1920x991** here). Aspect-preserving stretching
accounts for the viewport PNGs having different dimensions from some windows.
The independent display-only ending (43 XP / 3 hints) is not the scripted
Guided run and did not update a player save.

The full local gallery, `docs\captures\full\M5b`, stays ignored (29 PNGs,
3,641,351 bytes). The [ten key frames](../docs/captures/M5b) are byte-identical
copies, 1,294,956 bytes total. The launcher left **zero TCP listeners on
port 8765** after the suite.

**Not verified:** a person solving the levels unaided, human difficulty or
completion time, other Windows display scales and lower-memory hardware.
No real player save, AWS credentials, cloud account or remote CI run was
used. No decision is needed from the owner to review this hand-off. Chapter 4
was not started.
