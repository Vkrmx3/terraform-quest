# G1-r3 handoff: the web game and the Godot archive are public

**Published to [Vkrmx3/terraform-quest](https://github.com/Vkrmx3/terraform-quest).** One atomic push created two branches and five lightweight milestone tags. A fresh remote advertisement matched all seven exact SHAs. Remote `main`, remote `HEAD` and the default branch were unchanged. The `web-game` Windows check was **completed / success**.

| Published ref | Verified remote commit |
|---|---|
| [`archive/windows-godot`](https://github.com/Vkrmx3/terraform-quest/tree/archive/windows-godot) | `cd5b20223dfc6057c4cfb9d39a1640758525a307` |
| [`web-game`](https://github.com/Vkrmx3/terraform-quest/tree/web-game) | `39d04abaf454574665aae7385cbd2f8c3e777096` |
| `godot-final` | `cd5b20223dfc6057c4cfb9d39a1640758525a307` |
| `w1a` | `60ec867360bd01dc2fb62166437d1a11c25f9d63` |
| `w1b` | `1109d27bf4f8959d86d2368ec916bffefb21ffd2` |
| `w1c` | `cf7c2be8f8821fbe6b0a4a020dec20cf6d192fb0` |
| `w2` | `4cae0c8d34f11f17284e48b1768bba969e54fc49` |

`git ls-remote origin` returned two entries before and nine after (including `HEAD` in both). All seven requested names were absent before the push. `refs/heads/main` and `HEAD` both remained at `cd5b20223dfc6057c4cfb9d39a1640758525a307`; no unrelated advertised ref differed. Every tag target existed as a commit and was an ancestor of `web-game`. No release object, `linux-codespaces` branch, repository, Codespace, or Pages deployment was created.

## Windows CI and visibility

Unauthenticated GitHub REST GETs before and after the push identified the same public repository, with default branch `main`. One older run was already present before publication. The table distinguishes it from this push. Statuses are observations, not local test results. No job was fixed, dispatched or retried.

| Scope | Ref (head) | Run / attempt | Run status / conclusion | Job | Job status / conclusion | First failed step |
|---|---|---|---|---|---|---|
| this push | `web-game` (`39d04ab`) | [51527192898](https://github.com/Vkrmx3/terraform-quest/actions/runs/51527192898) / 1 | completed / success | [check](https://github.com/Vkrmx3/terraform-quest/actions/runs/51527192898/job/159244659540) | completed / success | None reported |
| this push | `archive/windows-godot` (`cd5b202`) | [51527193326](https://github.com/Vkrmx3/terraform-quest/actions/runs/51527193326) / 1 | completed / success | [check](https://github.com/Vkrmx3/terraform-quest/actions/runs/51527193326/job/159244660463) | completed / success | None reported |
| pre-existing | `main` (`cd5b202`) | [50045897716](https://github.com/Vkrmx3/terraform-quest/actions/runs/50045897716) / 1 | completed / success | [check](https://github.com/Vkrmx3/terraform-quest/actions/runs/50045897716/job/154279725213) | completed / success | None reported |

Observed at 2026-12-24T06:40:14.111701+00:00 UTC: 2 new matching push run(s). All observed relevant runs terminal. The repository API's `size` field was 18,517 KB at observation time. No separate run for any of the five tags was observed.

## Privacy gate

Before staging, all five proposed handoff files passed the credential scan; neither literal from the approved example pair was present. The whole scan then ran again against the actual candidate commit and its clean working tree: **36 outgoing commits, 570 distinct snapshot blobs, 558 historical paths, and all 531 current files**. It scanned complete trees, including subsequently deleted or renamed files, commit metadata, text, binary bytes and supported PNG metadata. It checked credential-like filenames, project-level npm/Git auth configuration, and publishable working files; it did not read a home credential store or send findings to an external scanner.

The only credential-shaped candidates were **five occurrences of the approved example pair in the four approved file/blob pairs**:

| Location | Approved blob |
|---|---|
| `levels\ch2\circular-gate\starter\main.tf:7` | `41a1dde9fd2f0c8745f1846c420c58124c087c4b` |
| `levels\ch2\circular-gate\bad\key-in-note\crew.txt:1` | `7cc491dc4667a4aece104fa84fdc64d327cff317` |
| `validator\tests\test_wiring.py:13` (both) | `0054082ba5df78f47da7f61e9b3d8314c4eab77e` |
| `validator\tests\test_scale.py:103` | `80def2ec65672a8e55cad0d1cd8357116934d93c` |

The scanner also matched the same pytest function name in three historical/report locations, exactly as classified in [G1-r1](report-G1-r1.md#credential-shaped-findings-values-withheld); these were not credentials. The release gate compared the exact pair in memory, required the approved path and blob together, and rejected any unreviewed match. No blanket exception for test files or reviewer documents.

The regex categories were unchanged from the [documented G1-r1 scan](report-G1-r1.md#scope-size-and-privacy-inventory): provider token families; AWS ID and 40-character secret-shaped material; private-key headers, JWTs, signed query parameters, credential-bearing URLs, HTTP auth, service-account records, storage keys, named credential assignments, and auth-bearing config. This is not OCR of screenshots or a proof against arbitrary encoding.

| Inventory | Finding |
|---|---|
| Repository size | Committed HEAD: **26,263,842 logical file bytes**. Local Git store before publication: 1,804 loose objects, 23,099 KiB (22.56 MiB), no packs. Local `.git` logical size: 23,798,559 bytes at that measurement. |
| Files above 5,000,000 bytes | None in the scanned history or working tree. |
| Tracked binaries | 191 PNG game captures; no other detected binary format. All 191 names match the previous inventory; each is listed below. |
| Tracked generated/downloaded paths | None under `.tools`, `node_modules`, `dist`, `dist-static`, `__pycache__`, browser/test-profile or test-output directories. No tracked downloaded archive, wheel, `.env`, or private-key file. |
| Distinct Git authors | `VISHNUKUMAR T <87655534+Vkrmx3@users.noreply.github.com>` |
| Distinct Git committers | `VISHNUKUMAR T <87655534+Vkrmx3@users.noreply.github.com>` |
| Additional commit-message attribution | `Copilot <223556219+Copilot@users.noreply.github.com>` (co-author trailer) |

**Previously disclosed paths kept with reviewer approval:** `C:\Users\vishnukumar.t\AppData\Local\Temp` and the two files `m7b-full.log` and `g1r1-audit.py` under `C:\Users\vishnukumar.t\.copilot\session-state\2a725239-39ae-40aa-9758-77b4edbcc3eb\files\`. The project root was `D:\IP\Proof of Concepts\Terraform-Quest`, including `docs\captures\M3-fix1`, `docs\captures\M4a`, `docs\captures\full\M5b`, `docs\captures\full\M6` and `docs\captures\full\M7a-r4` beneath it. The additional documentation examples were `D:\Quest captures`, `D:\Transfer\Quest downloads`, and the literal `C:\Users\...`; the path `C:/modules/bucket` was a test input. The drive-letter shorthand and incidental compressed-byte match described in G1-r1 did not identify additional personal paths. The audited path-literal set was unchanged from G1-r2.

## Commands and preflight evidence

All commands ran from the existing repository. `$sessionFiles` denotes this session's private `files` directory, `$py` is `.\.tools\python\python.exe`, `$prior` is `ca1614ce294b30985ae6719efff6a5d5fddd26c0`, `$base` is `cd5b20223dfc6057c4cfb9d39a1640758525a307`, and `$tip` is `39d04abaf454574665aae7385cbd2f8c3e777096`.

Before the local commit, `git status --short --branch --untracked-files=all` showed local `main` ahead 35, the modified plan and exactly four untracked files: `report-G1-r1.md`, `report-G1-r2.md`, `review-G1-r1.md`, and `review-G1-r2.md` under `Claude outputs`. The index delta was empty. After the single authorized commit it showed `## main...origin/main [ahead 36]` with no file entries. The committed files' blob IDs matched the precommit scan. The public branch points at that commit, including the accepted work and these handoffs; no application code was changed by G1-r3.

```powershell
git --no-pager status --short --branch --untracked-files=all
git branch --show-current
git rev-parse HEAD
git --no-pager diff --cached --name-status
git remote -v
& $py -I "$sessionFiles\g1r3-audit.py" $base $prior --handoffs-only
$files = 'Claude outputs\terraform-quest-plan.md','Claude outputs\report-G1-r1.md','Claude outputs\report-G1-r2.md','Claude outputs\review-G1-r1.md','Claude outputs\review-G1-r2.md'
git add -- $files
git -c core.pager=cat commit --only -m 'Record redacted publication approvals and previous gate results' -m 'Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>' -- $files
git --no-pager status --short --branch --untracked-files=all
git -c credential.interactive=false -c http.followRedirects=false fetch --no-prune --no-recurse-submodules origin
git rev-parse --verify 'refs/remotes/origin/main^{commit}'
git rev-parse --verify HEAD
git merge-base --is-ancestor $base $tip
git rev-list --count "$base..$tip"
& $py -I "$sessionFiles\g1r3-audit.py" $base $tip
& $py -I "$sessionFiles\g1r3-ci.py" before
& $py -I "$sessionFiles\g1r3-publish.py"
& $py -I -u "$sessionFiles\g1r3-ci.py" observe
```

`origin` fetch and push both resolved to `https://github.com/Vkrmx3/terraform-quest.git`. Fetch and ancestry succeeded; `rev-list --count` returned `36`. The audit used `git rev-list --reverse --topo-order <base>..<tip>`, `git ls-tree -rlz --full-tree <commit>`, `git cat-file commit <commit>`, `git cat-file --batch`, `git ls-files -z --cached --others --exclude-standard`, `git hash-object -- <handoff>`, and the author/committer `git log` queries from G1-r1. The published ref check used `git cat-file -t <sha>`, `git merge-base --is-ancestor <sha> <tip>`, `git show-ref --verify`, `git for-each-ref`, and `git ls-remote origin`. Other read-only checks covered `git count-objects -v`/`-vH`, `git rev-parse --is-shallow-repository` (`false`), object IDs, hook configuration, and the five-file diff from `$prior`.

The publication helper verified the public-repository and audit snapshots, clean tree, branch, remote URL, plan generation, and absence of conflicting remote refs. `git update-ref -m 'Prepare G1-r3 publication refs' --stdin` used **create** for the six missing local refs and **verify** for the pre-existing `godot-final`, local `main`, and local tracking `origin/main`. The existing repository had no custom hooks path or active pre-push hook. The invocation-only guard rejected a nonzero different old remote OID, `main`, unexpected names/targets and a different URL; it was exercised with both allowed and denied input before use. It did not replace an installed hook or change Git configuration. The actual push was:

```powershell
git --no-pager -c credential.interactive=false -c http.followRedirects=false -c "core.hooksPath=$sessionFiles\g1r3-hooks" -c push.followTags=false -c push.gpgSign=false push --atomic --porcelain --no-follow-tags --recurse-submodules=no origin `
  refs/heads/archive/windows-godot:refs/heads/archive/windows-godot `
  refs/heads/web-game:refs/heads/web-game `
  refs/tags/godot-final:refs/tags/godot-final refs/tags/w1a:refs/tags/w1a `
  refs/tags/w1b:refs/tags/w1b refs/tags/w1c:refs/tags/w1c refs/tags/w2:refs/tags/w2
git --no-pager -c credential.interactive=false -c http.followRedirects=false ls-remote origin
```

Push output: two `[new branch]` and five `[new tag]`, `Done`, exit 0. Only the already-configured noninteractive Git authentication path was used. No token was requested from the owner, printed or stored by the helper. No force, mirror, deletion, default-branch update, or push of `main`.

For CI evidence the observer used anonymous GETs at `https://api.github.com/repos/Vkrmx3/terraform-quest`, `/actions/runs?per_page=100&page=1`, and `/actions/runs/<run-id>/attempts/<attempt>/jobs?per_page=100&page=1` relative to the repository endpoint. It correlated new run IDs, push events, ref names and exact head SHAs with the pre-push snapshot. Reported run and job links are the API's actual `html_url` fields. The private audit, publish, and CI recipes had SHA-256 `d027a740cfe350dcdf8f7f82a93c45c8f3705b53558e271a3a75c98b4c93c627`, `ac751f384feaf7c8060c1cbe948bcf2d523b9aec650ae158fa95e33194ac78bc`, and `71083b3a568e90f017df2742bbee2c1b147b3ff2879ee633912af34e1725c88d`, respectively.

**Not verified:** no owner playthrough, fresh install, Linux grading, Codespace, live page, or claim about code in another repository. No local application tests were rerun for this refs-only publication. This revision-specific report is delivered locally as `report-G1-r3.md`; earlier reports were not overwritten, and the verified `web-game` tip was not advanced to add this report.

## Full binary inventory

Each filename is relative to the directory in its row.

| Directory | Count | Files |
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
