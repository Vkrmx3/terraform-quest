# G1-r2 handoff: the approval text repeats the examples outside the four approved files

**No commit and no push.** Both newly supplied reviewer documents quote both AWS documentation examples. These are the same inert examples, not newly discovered live credentials. The G1-r2 exception is for exact values **and** four exact file/blob pairs; it explicitly stops on a new location. Committing these two documents as written would make the unapproved copies part of the outgoing history even if a later commit redacted them. I checked the proposed blobs before staging so the reviewer can correct this without a history rewrite.

| Proposed handoff file | Git blob if staged as written | Exact matches, values withheld |
|---|---|---|
| `Claude outputs\terraform-quest-plan.md:47` | `f060a23648a6751832b6347c2e3e4208a55da2b0` | Both examples; outside the exception |
| `Claude outputs\review-G1-r1.md:3` | `d66e196a771b57dd684dfb0044d0d7b9c9508ed9` | Both examples; outside the exception |
| `Claude outputs\report-G1-r1.md` | `6d3c38a6697ae57aa0805a61c652706375aa3f6e` | Neither example |

`git hash-object` was read-only (no `-w`). The check read the two literals from the approved fixture blobs in memory, matched their exact bytes in the three handoffs, and emitted only file, line, type and blob ID. The four approved fixtures still match the approved Git IDs in both HEAD and the checkout.

**Reviewer action:** redact the literals on the two lines above in the still-uncommitted plan and verdict. Refer to the fixtures by their four blob IDs only. Reissue the task under a new ID without quoting either literal in the assignment, review, or commit message. No fixture, history, remote setting or broader exception needs to change. The original reports and reviewer-owned documents have not been edited by the coding assistant.

## Local state and requested refs

The configured fetch and push URL is `https://github.com/Vkrmx3/terraform-quest.git`. Before the gate, local `main` was at `ca1614ce294b30985ae6719efff6a5d5fddd26c0`, 35 commits ahead of the **cached** `origin/main`, with an empty index delta. `git status --short --branch --untracked-files=all` showed just the modified plan and untracked G1-r1 review and report. Those three files and the index were unchanged after the check; delivering this report adds one untracked file. There was no post-commit HEAD to audit.

| Ref | SHA | Status for this task |
|---|---|---|
| Remote `main` / proposed `archive/windows-godot` | `cd5b20223dfc6057c4cfb9d39a1640758525a307` | Last fetched in G1-r1; not re-fetched, changed, or published here. |
| Proposed `web-game` | No post-handoff SHA | Current local HEAD is shown above; no branch created. |
| `godot-final` | `cd5b20223dfc6057c4cfb9d39a1640758525a307` | Existing local lightweight tag; unchanged. |
| `w1a` | `60ec867360bd01dc2fb62166437d1a11c25f9d63` | Requested only. |
| `w1b` | `1109d27bf4f8959d86d2368ec916bffefb21ffd2` | Requested only. |
| `w1c` | `cf7c2be8f8821fbe6b0a4a020dec20cf6d192fb0` | Requested only. |
| `w2` | `4cae0c8d34f11f17284e48b1768bba969e54fc49` | Requested only. |

## Precommit scan

A fresh read-only scan covered **all 35 committed snapshots** between the cached baseline and actual HEAD (565 distinct blobs, 554 historical paths), commit messages, and **529 working files**: 527 tracked paths plus the two untracked handoff documents. It used the G1-r1 credential patterns, named-field rules, filename checks and PNG metadata inspection. Its precommit guards required an unchanged index and exactly the three handoff paths and content IDs above both before and after the scan. A successful scanner exit means the inventory was collected, not that publication was cleared.

There were **12 redacted match records**: five occurrences of the two approved examples in the four approved fixture blobs, three previously identified false positives inside a pytest function name, and four new occurrences in the two unapproved reviewer blobs. The two examples in the working files were byte-compared with the fixture values. No additional candidate value was identified. Nothing was tested against AWS; this is a location/approval conflict, not a credential incident.

The committed tree remains 26,234,771 bytes. The local object store is 22.53 MiB (1,796 loose objects); the `.git` directory totals 23,765,861 logical bytes. No scanned file exceeded 5,000,000 bytes. No tracked `.tools`, `node_modules`, `dist`, `dist-static`, test profiles, caches, downloaded archives or wheels were found. The **entire 191-PNG filename list** was compared for equality with the [G1-r1 inventory](report-G1-r1.md#full-tracked-binary-list); there were no additions, removals, or other detected binary types. The scan does not OCR screenshots or prove the absence of arbitrary encoded material.

The only Git author and committer was `VISHNUKUMAR T <87655534+Vkrmx3@users.noreply.github.com>`; the previously reported Copilot trailer is not a second Git identity. The [G1-r1 path inventory](report-G1-r1.md#scope-size-and-privacy-inventory) still applies. The only additional absolute path literal, in the untracked G1-r1 report's reproduction command, was `C:\Users\vishnukumar.t\.copilot\session-state\2a725239-39ae-40aa-9758-77b4edbcc3eb\files\g1r1-audit.py`, in the same previously reported session directory. This was not the stop condition.

The private session scan was invoked from the project root (where `$sessionFiles` denotes this session's `files` directory):

```powershell
.\.tools\python\python.exe -I "$sessionFiles\g1r2-precommit-audit.py" cd5b20223dfc6057c4cfb9d39a1640758525a307 ca1614ce294b30985ae6719efff6a5d5fddd26c0
```

Audit recipe SHA-256: `91D483F479B9B1B7C94574B873EDB65D22C04477AB5B4EF8648DA8BFF7D68B18`. The prior recipe was preserved. The audit used the `rev-list`, `ls-tree`, `cat-file --batch`, `ls-files` and attribution queries documented in [G1-r1](report-G1-r1.md#commands-and-what-was-not-verified); the two inventories were compared locally. No repository code or release checks were modified.

## Commands and limits

From the repository root, the local state and fixture comparisons used:

```powershell
git --no-pager status --short --branch --untracked-files=all
git branch --show-current
git rev-parse --verify HEAD
git rev-parse --verify refs/remotes/origin/main
git --no-pager diff --cached --name-status
git --no-pager diff --cached --exit-code --quiet
git remote -v
git ls-files --modified --others --exclude-standard
git count-objects -vH
git for-each-ref --format='%(refname) %(objectname) %(objecttype)' refs/heads refs/tags
git ls-tree -r --name-only HEAD -- .github\workflows
```

For each approved path the helper used `git rev-parse HEAD:<path>` and `git hash-object -- <path>`; it used `git cat-file blob <approved-oid>` for the exact comparison and `git hash-object -- <path>` for the three handoff candidates. It returned `Approved fixture blobs verified: 4; proposed handoff blobs outside the exception: 2` and `PRE-COMMIT GATE: BLOCKED`. `Get-Item` and `Get-FileHash` pinned the reviewer generation. This report is `report-G1-r2.md` under the one-report-per-task rule; neither earlier G1 report was replaced.

No `git add`, `commit`, `fetch`, `push`, `ls-remote`, authentication attempt, public-visibility GET, Actions query, or test run. No CI run was triggered here; no current CI result or URL was verified. The Windows workflow is still tracked. The three-minute watcher remains active for the reviewer.
