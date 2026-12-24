# G1-r1 handoff: privacy gate stopped publication

**Nothing was pushed.** The clean-tree and ancestry checks passed for `https://github.com/Vkrmx3/terraform-quest.git`. The scan found two AWS credential-shaped strings: an access-key ID and a secret-access-key example, repeated across four training-fixture/test files. All four blobs are byte-identical to their versions on freshly fetched `origin/main`. The starter labels the ID an AWS documentation example, and both strings contain an example marker. This is **not evidence of an active credential or a new exposure**. Step 1 nevertheless says to stop on anything that looks like a credential; it does not exempt fixtures already on the remote. Neither value was tested against any service.

The only commit made was the authorized local handoff commit `ca1614ce294b30985ae6719efff6a5d5fddd26c0`. No code, local feature branches, tags, remote refs, settings, or other repository were changed. This is `report-G1-r1.md` under the task-ID handoff rule; the original blocked `report-G1.md` was preserved, not replaced. This new report is left untracked so local `main` stays at the authorized commit.

## Preflight and requested refs

Before the commit, `git status --short --branch --untracked-files=all` showed local `main` ahead 34, modified `Claude outputs\terraform-quest-plan.md`, and untracked `Claude outputs\report-G1.md`, `Claude outputs\review-G1.md`, and `Claude outputs\review-W3a.md`. Nothing else was dirty. After committing just those four paths it showed `## main...origin/main [ahead 35]` and no file entries. The fetch succeeded; `git merge-base --is-ancestor` returned 0. Both fetch and push URLs matched the single authorized HTTPS origin. Git 2.29.2.windows.2.

| Ref | SHA | Status |
|---|---|---|
| `main` (remote) | `cd5b20223dfc6057c4cfb9d39a1640758525a307` | Fetched baseline; not pushed. |
| `archive/windows-godot` | `cd5b20223dfc6057c4cfb9d39a1640758525a307` | Requested target; branch not created or pushed. |
| `web-game` | `ca1614ce294b30985ae6719efff6a5d5fddd26c0` | Verified local candidate HEAD; branch not created or pushed. |
| `godot-final` | `cd5b20223dfc6057c4cfb9d39a1640758525a307` | Existing local lightweight tag; not pushed. |
| `w1a` | `60ec867360bd01dc2fb62166437d1a11c25f9d63` | Requested SHA only; not tagged or pushed. |
| `w1b` | `1109d27bf4f8959d86d2368ec916bffefb21ffd2` | Requested SHA only; not tagged or pushed. |
| `w1c` | `cf7c2be8f8821fbe6b0a4a020dec20cf6d192fb0` | Requested SHA only; not tagged or pushed. |
| `w2` | `4cae0c8d34f11f17284e48b1768bba969e54fc49` | Requested SHA only; not tagged or pushed. |

## Credential-shaped findings (values withheld)

| Candidate HEAD location | What matched | Git blob, identical on fetched `main` |
|---|---|---|
| `levels\ch2\circular-gate\starter\main.tf:7` | ID `[REDACTED]` in the old repair-note comment | `41a1dde9fd2f0c8745f1846c420c58124c087c4b` |
| `levels\ch2\circular-gate\bad\key-in-note\crew.txt:1` | 40-character secret-shaped `[REDACTED]` in the known-bad fixture | `7cc491dc4667a4aece104fa84fdc64d327cff317` |
| `validator\tests\test_wiring.py:13` | Both same strings `[REDACTED]`, `[REDACTED]` as test parameters | `0054082ba5df78f47da7f61e9b3d8314c4eab77e` |
| `validator\tests\test_scale.py:103` | Same ID `[REDACTED]` in a module-note rejection test | `80def2ec65672a8e55cad0d1cd8357116934d93c` |

The first pass found three ID locations. A local context check masked the ID but displayed the adjacent documentation example on the test line, so the final scan also checked **unlabelled** 40-character AWS-secret-shaped strings. It found the two secret-shaped locations above. The other three match records were the same false positive: a provider-token regex matched the tail of the word `disk` and the rest of a pytest function name in `Claude outputs\report-M7a.md:101`, historical `validator\tests\test_game.py:79`, and renamed `legacy\godot\tests\retired_game.py:79`. No other candidate survived these checks.

**Decision for the reviewer:** if these intentional teaching fixtures are approved for publication, assign a new task ID permitting only the two exact fixture values at the four unchanged blob IDs above. Keep the stop for new or different credentials. No history rewrite, removal of tests, or broader exception has been made.

## Scope, size and privacy inventory

The offline scan reconstructed **every complete tree in the 35 outgoing commits**, not just the tip or added lines: 565 distinct Git blobs, 554 distinct historical paths, the 35 commit objects (including messages), and all 527 publishable on-disk files at the clean HEAD. It checked the existing `godot-final` object type, project-level `.npmrc`/Git configuration and credential-like filenames. No attempts were made to retrieve credentials, inspect a user's home credential store, or validate a secret against a provider. Ignored build/dependency trees and Git internals are not sent by a ref push.

**Method:** exact provider formats (including AWS `(?:AKIA|ASIA|ABIA|ACCA)[A-Z0-9]{16}`, GitHub PAT/token families, GitLab, Slack, npm and Google); 40 base64-alphabet characters near AWS/key context or with an example-key suffix; private-key headers, JWTs, signed query parameters, user/password URLs, HTTP Basic/Bearer literals, Azure storage keys, service-account JSON, and literal assignments to named credential fields. The named-field check distinguished empty, obvious dummy and variable-reference values from literal material. `.env` variants, cloud credential files, private-key filenames, npm auth and Git extraheaders/credential-bearing configuration were checked separately. Binary bytes and supported PNG metadata chunks were scanned too; this was not OCR, visual inspection or proof that arbitrary encodings contain no secrets.

| Measurement | Result |
|---|---|
| Candidate committed tree, logical blob bytes (one entry per path) | 26,234,771 bytes across 527 files |
| Local Git object store | 1,796 loose objects, 23,068 KiB (22.53 MiB); zero packs |
| Local `.git` directory, sum of logical file lengths | 23,765,861 bytes at preflight; not the checkout plus ignored downloads |
| Files above 5,000,000 bytes | None in any scanned revision or publishable working file. Largest at HEAD: `docs\captures\M4b\17-L02-failed-maximized.png`, 409,637 bytes. |
| Tracked/publishable binaries | 191 PNG game captures; no other detected binary format. All 191 historical binary paths remain in HEAD; full list below. |
| Generated or downloaded paths | Zero tracked `.tools`, `node_modules`, `dist`, `dist-static`, `__pycache__`, browser/test-profile or test-output paths, downloaded archives, or Python wheels. No tracked `.env` or private-key files. |
| Distinct Git authors | `VISHNUKUMAR T <87655534+Vkrmx3@users.noreply.github.com>` |
| Distinct Git committers | `VISHNUKUMAR T <87655534+Vkrmx3@users.noreply.github.com>` |
| Additional commit-message attribution | `Copilot <223556219+Copilot@users.noreply.github.com>` (trailer, not an additional Git author/committer) |

**Personal and host paths in tracked material:** `Claude outputs\report-M7b.md` contains `C:\Users\vishnukumar.t\AppData\Local\Temp` and `C:\Users\vishnukumar.t\.copilot\session-state\2a725239-39ae-40aa-9758-77b4edbcc3eb\files\m7b-full.log`. The project root `D:\IP\Proof of Concepts\Terraform-Quest` appears in the G1 and M7b reports. The M3-fix1, M4a, M5b, M6 and M7a-r4 reports name that root followed respectively by `\docs\captures\M3-fix1`, `\docs\captures\M4a`, `\docs\captures\full\M5b`, `\docs\captures\full\M6` and `\docs\captures\full\M7a-r4`. These disclose a Windows account name, folder layout and a session identifier; they are not authentication material. Additional examples are `D:\Quest captures` (M3-fix1 and historical README), `D:\Transfer\Quest downloads` (README), `C:/modules/bucket` (test input), and the plan's literal `C:\Users\...`. Drive-letter shorthand in the M7b report/decisions and an incidental compressed-PNG byte match are not additional user paths.

## Commands and what was not verified

Repository root: `D:\IP\Proof of Concepts\Terraform-Quest`. In the commands below `$base` and `$tip` are the full `main` and `web-game` SHAs in the table. The status/remote check was made before any network request. The **only** network Git operation was the fetch; no Git config or credentials were created or changed.

```powershell
git --no-pager status --short --branch --untracked-files=all
git branch --show-current
git rev-parse HEAD
$files = 'Claude outputs\terraform-quest-plan.md','Claude outputs\review-W3a.md','Claude outputs\report-G1.md','Claude outputs\review-G1.md'
git add -- $files
git -c core.pager=cat commit --only -m 'Record G1 publication preflight and the revised handoff' -m 'Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>' -- $files
git --no-pager status --short --branch --untracked-files=all
git status --porcelain --untracked-files=all
git remote -v
$env:GIT_TERMINAL_PROMPT='0'; $env:GCM_INTERACTIVE='never'
git -c credential.interactive=false fetch --no-prune --no-recurse-submodules origin
$base = git rev-parse --verify 'refs/remotes/origin/main^{commit}'
$tip = git rev-parse --verify HEAD
git merge-base --is-ancestor $base $tip
git rev-list --count "$base..$tip"
git ls-files
git count-objects -vH
git count-objects -v
git for-each-ref --format='%(refname) %(objectname) %(objecttype)' refs/heads refs/tags
git ls-tree -r --name-only HEAD -- .github\workflows
git ls-tree -r --name-only $base -- .github\workflows
git --no-pager diff --stat $base $tip -- .github\workflows
git --version
$audit = 'C:\Users\vishnukumar.t\.copilot\session-state\2a725239-39ae-40aa-9758-77b4edbcc3eb\files\g1r1-audit.py'
.\.tools\python\python.exe -I $audit $base $tip
```

The last command was run twice, the second time with the unlabelled-secret check described above. Final audit-script SHA-256: `86865984636C61E74EF5E0C4A4346AC88E2B059F5E60B944171EB28E706E740D`. The script and redacted machine inventory are private session artifacts, not added project files. No scanner was installed.

Read-only Git operations in the audit/evidence helpers: `git rev-list --reverse --topo-order <base>..<tip>`; `git ls-tree -rlz --full-tree <commit>`; `git cat-file commit <commit>`; `git cat-file --batch` for all blobs; `git cat-file -t <godot-final-object>`; `git ls-files -z --cached --others --exclude-standard`; `git status --porcelain -z --untracked-files=all`; `git log --format='%an <%ae>' <base>..<tip>` and the corresponding `%cn <%ce>` and `%(trailers:key=Co-authored-by,valueonly)` queries. Findings were compared locally using `git cat-file blob <oid>` and `git cat-file blob <base-or-tip>:<path>`, plus `git rev-parse <base-or-tip>:<path>`; `git grep -h -I -E` over the revision list and `rg` checked spaced documentation-path literals. The HEAD maximum came from `git ls-tree -rlz <tip>`; `Get-ChildItem .git -Recurse -File -Force` and `Measure-Object -Property Length -Sum` measured the Git directory. Handoff guards used `Test-Path`, `Get-Item` and `Get-FileHash` before writing the new report without replacement.

**No CI URLs or results from this task.** Publication stopped before `git push`, `git ls-remote`, the public-visibility GET or the Actions runs/jobs GETs. No new run was triggered by this task, and existing runs were not queried. Contrary to the expectation in the assignment, `.github\workflows\ci.yml` exists at both fetched `main` and candidate HEAD; the candidate workflow is Windows CI on `push`/`pull_request`, not a Linux workflow. A later permitted push may trigger it. No tests, application builds, or fixes were needed or performed.

## Full tracked binary list

Each filename below is relative to the directory in its row. There are no historical-only binary paths.

| Directory | Files | Filenames |
|---|---:|---|
| `docs\captures\M3-fix1` | 10 | `01-village.png`, `02-guided.png`, `03-standard.png`, `04-expert.png`, `05-plan.png`, `06-failed-971x692.png`, `07-failed-960x640.png`, `08-failed-1152x648.png`, `09-failed-maximized.png`, `10-rebuilt.png` |
| `docs\captures\M4a` | 18 | `01-village.png`, `02-guided.png`, `03-standard.png`, `04-expert.png`, `05-plan.png`, `06-failed-971x692.png`, `07-failed-960x640.png`, `08-failed-1152x648.png`, `09-failed-maximized.png`, `10-rebuilt.png`, `11-L02-guided.png`, `12-L02-standard.png`, `13-L02-expert.png`, `14-L02-failed-971x692.png`, `15-L02-failed-960x640.png`, `16-L02-failed-1152x648.png`, `17-L02-failed-maximized.png`, `18-L02-rebuilt.png` |
| `docs\captures\M4b` | 35 | `01-village.png`, `02-guided.png`, `03-standard.png`, `04-expert.png`, `05-plan.png`, `06-failed-971x692.png`, `07-failed-960x640.png`, `08-failed-1152x648.png`, `09-failed-maximized.png`, `10-rebuilt.png`, `11-L02-guided.png`, `12-L02-standard.png`, `13-L02-expert.png`, `14-L02-failed-971x692.png`, `15-L02-failed-960x640.png`, `16-L02-failed-1152x648.png`, `17-L02-failed-maximized.png`, `18-L02-rebuilt.png`, `19-B01-well.png`, `20-B01-guided-evidence.png`, `21-B01-guided-causes.png`, `22-B01-guided-fix.png`, `23-B01-standard-evidence.png`, `24-B01-standard-causes.png`, `25-B01-standard-fix.png`, `26-B01-expert-symptom.png`, `27-B01-expert-evidence.png`, `28-B01-expert-causes.png`, `29-B01-expert-fix.png`, `30-B01-incorrect-match.png`, `31-B01-failed-971x692.png`, `32-B01-failed-960x640.png`, `33-B01-failed-1152x648.png`, `34-B01-failed-maximized.png`, `35-B01-defeated.png` |
| `docs\captures\M4c` | 46 | `00a-welcome.png`, `00b-first-question.png`, `00c-answer-recorded.png`, `00d-placement-result.png`, `01-village.png`, `02-guided.png`, `03-standard.png`, `04-expert.png`, `05-plan.png`, `06-failed-971x692.png`, `07-failed-960x640.png`, `08-failed-1152x648.png`, `09-failed-maximized.png`, `10-rebuilt.png`, `11-L02-guided.png`, `12-L02-standard.png`, `13-L02-expert.png`, `14-L02-failed-971x692.png`, `15-L02-failed-960x640.png`, `16-L02-failed-1152x648.png`, `17-L02-failed-maximized.png`, `18-L02-rebuilt.png`, `19-B01-well.png`, `20-B01-guided-evidence-1152x648.png`, `20-B01-guided-evidence-971x692.png`, `20-B01-guided-evidence-maximized.png`, `20-B01-guided-evidence.png`, `21-B01-guided-causes.png`, `22-B01-guided-fix.png`, `23-B01-standard-evidence-1152x648.png`, `23-B01-standard-evidence-960x640.png`, `23-B01-standard-evidence-maximized.png`, `23-B01-standard-evidence.png`, `24-B01-standard-causes.png`, `25-B01-standard-fix.png`, `26-B01-expert-symptom.png`, `27-B01-expert-evidence.png`, `28-B01-expert-causes.png`, `29-B01-expert-fix.png`, `30-B01-incorrect-match.png`, `31-B01-failed-971x692.png`, `32-B01-failed-960x640.png`, `33-B01-failed-1152x648.png`, `34-B01-failed-maximized.png`, `35-B01-defeated.png`, `36-chapter-ending.png` |
| `docs\captures\M5a` | 10 | `01-wiring-header.png`, `02-L03-guided.png`, `12-L04-standard.png`, `20-B02-guided-evidence.png`, `26-B02-expert-symptom.png`, `28-B02-expert-causes.png`, `29-B02-expert-fix.png`, `32-B02-failed-960x640.png`, `35-B02-defeated.png`, `36-chapter-ending.png` |
| `docs\captures\M5b` | 10 | `00d-placement-result.png`, `01-scale-header.png`, `02-L05-guided.png`, `12-L06-standard.png`, `13b-L06-child-blueprint.png`, `20-B03-guided-evidence.png`, `22b-B03-signed-callers.png`, `28-B03-expert-causes.png`, `31-B03-failed-971x692.png`, `36-chapter-ending.png` |
| `docs\captures\M6` | 10 | `01-state-header.png`, `05-L07-fixture-state.png`, `16-L08-backend-and-lock.png`, `18-L08-rebuilt.png`, `23-B04-standard-evidence.png`, `26-B04-expert-symptom.png`, `28-B04-expert-causes.png`, `28b-B04-lock-recovery.png`, `31-B04-failed-971x692.png`, `36-chapter-ending.png` |
| `docs\captures\M7a` | 10 | `01-L09-standard.png`, `02-L09-replacement-plan.png`, `03-L10-expert.png`, `04-L10-move-preview.png`, `05-B05-evidence.png`, `06-B05-incorrect-match.png`, `07-B05-state-mv-question.png`, `08-B05-failed-apply.png`, `09-B05-defeated.png`, `10-closing-journal.png` |
| `docs\captures\M7b` | 6 | `01-scroll-trial-button.png`, `02-trial-guided.png`, `03-trial-expert.png`, `04-trial-failed.png`, `05-trial-passed.png`, `06-B05-full-selection.png` |
| `docs\captures\W1a` | 8 | `01-guided-map-960x640.png`, `02-guided-L01-960x640.png`, `03-guided-claimed-960x640.png`, `04-standard-L01-diagnostic-1152x648.png`, `05-standard-L02-plan-1152x648.png`, `06-expert-map-390x844.png`, `07-expert-L01-editor-390x844.png`, `08-expert-claimed-390x844.png` |
| `docs\captures\W1b` | 10 | `01-guided-B01-phase1-evidence-1152x648.png`, `02-guided-B01-phase2-retry-1152x648.png`, `03-guided-B01-phase3-repair-1152x648.png`, `04-guided-foundations-boss-cleared-1152x648.png`, `05-standard-B02-crisis-cleared-37.5XP-1152x648.png`, `06-expert-B03-readonly-callers-1152x648.png`, `07-guided-L07-fixture-state-1152x648.png`, `08-standard-L10-multifile-refactor-1152x648.png`, `09-standard-full-five-chapter-atlas-1152x648.png`, `10-standard-full-five-chapter-atlas-390x844.png` |
| `docs\captures\W1c` | 10 | `01-guided-placement-quiz-1152x648.png`, `02-expert-placement-result-1152x648.png`, `03-guided-spellbook-1152x648.png`, `04-standard-field-journal-1152x648.png`, `05-guided-veteran-trial-L02-1152x648.png`, `06-standard-ending-1152x648.png`, `07-standard-five-district-atlas-1152x648.png`, `08-standard-five-district-atlas-960x640.png`, `09-standard-five-district-atlas-390x844.png`, `10-guided-keyboard-focus-1152x648.png` |
| `docs\captures\W2` | 8 | `01-guided-static-mode-960x640.png`, `02-guided-static-charter-960x640.png`, `03-standard-spelling-diagnostic-1152x648.png`, `04-standard-structural-claim-1152x648.png`, `05-standard-road-needs-checker-1152x648.png`, `06-standard-structural-journal-1152x648.png`, `07-expert-structural-preview-390x844.png`, `08-expert-crisis-needs-checker-390x844.png` |
