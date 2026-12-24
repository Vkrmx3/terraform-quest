# W3a-r2: Linux production-limit checks

Ready for review at `7deb901afd08773405fc77627b8c6ec0d27aba36` on
[`linux-codespaces`](https://github.com/Vkrmx3/terraform-quest/tree/7deb901afd08773405fc77627b8c6ec0d27aba36).
Linux runs 3 through 6 passed consecutively on attempt 1. **Runs 4, 5 and 6** used
the same test file (Git blob `c7d42e78b2f46fbbebb7506e1377a5ebc75dd5aa`) and have
public numeric results. All four Windows runs passed. No runner, helper, limit,
workflow, setting, application or level changed. A real Codespace was not verified.

## Changes and evidence

- `9550c09` records the incoming plan, prior report and review before the clean-tree gate.
- `bce959e` adds the three production tests in `validator/tests/test_linux_integration.py`.
- `7054cce` adds anonymous numeric reporting to the existing last district step. No worker or assertion changed.
- `4883423` adds the three verified rows and the results key in `docs/LINUX.md`.
- `7deb901` records production measurements and separate reference peaks in `docs/DECISIONS.md`.

The public branch-push history and jobs API show the following. Times are for the
Linux limits/measurement step and Windows `test --all` step, not whole workflows.

| Commit | Linux run | Linux fast job | Windows run | Windows check job |
|---|---|---|---|---|
| `bce959e` | [3: success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51547326599) | [108 s](https://github.com/Vkrmx3/terraform-quest/actions/runs/51547326599/job/159310577478) | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51547326539) | [275 s](https://github.com/Vkrmx3/terraform-quest/actions/runs/51547326539/job/159310577441) |
| `7054cce` | [4: success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51549923812) | [108 s](https://github.com/Vkrmx3/terraform-quest/actions/runs/51549923812/job/159319187465) | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51549923924) | [206 s](https://github.com/Vkrmx3/terraform-quest/actions/runs/51549923924/job/159319188354) |
| `4883423` | [5: success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51551618435) | [103 s](https://github.com/Vkrmx3/terraform-quest/actions/runs/51551618435/job/159324813902) | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51551618455) | [293 s](https://github.com/Vkrmx3/terraform-quest/actions/runs/51551618455/job/159324813687) |
| `7deb901` | [6: success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51567816299) | [116 s](https://github.com/Vkrmx3/terraform-quest/actions/runs/51567816299/job/159378756176) | [success](https://github.com/Vkrmx3/terraform-quest/actions/runs/51567816251) | [279 s](https://github.com/Vkrmx3/terraform-quest/actions/runs/51567816251/job/159378755003) |

## Measurements

Each row gives three separate production leaves, not a single combined workload.
These numbers come from the `production` section of the `District 5 peaks` step
name on the Linux fast job. CPU times are deltas in microseconds.

| Run | Peak bytes | OOM events | Peak tasks | Denials | CPU usage | Wall | Usage/wall | Throttled periods | Throttled time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 512,000,000 | 1 | 256 | 1 | 6,066,459 | 6,029,942 | 1.006056 | 60 | 5,991,595 |
| 5 | 512,000,000 | 1 | 256 | 1 | 6,080,091 | 6,049,883 | 1.004993 | 61 | 5,968,251 |
| 6 | 512,000,000 | 1 | 256 | 1 | 6,046,379 | 6,000,913 | 1.007577 | 60 | 5,951,723 |

Each test calls `posixjob.run_limited` with a 15-second deadline on a GitHub-hosted
Linux VM with at least 2 GiB available. The worker verifies membership and the actual
controls before starting. The test observes the original supervisor counters without
changing their values. Teardown checks that the specific leaf is gone.

- **Memory:** a 512,000,001-byte anonymous mapping is touched page by page, bounded below the requested 800 MB ceiling. The supervisor raised the memory `LimitError` and reported an OOM event; pytest stayed alive. This is a cgroup peak, not a claim that the whole mapping became resident.
- **Tasks:** one worker attempted up to 256 parked threads, not a process flood. The worker itself also counts. The test required the exact 256-task peak, a kernel `pids.events` denial and the task `LimitError`, not just an interpreter error.
- **CPU:** two runnable processes shared the leaf for about six seconds. The worker read `cpu.stat` before and after the interval, before cleanup. Both throttling counters had to increase, with positive CPU usage no greater than 1.3 times wall time.

The separate tiny systemd probes are not evidence for these limits. The 20 ordinary
references per run peaked at 3 processes and 13 tasks; their largest memory peaks for
runs 3, 4, 5 and 6 were 181,325,824, 172,490,752, 179,601,408 and 172,290,048 bytes.

## Commands and outputs

Local Windows, portable Python 3.12.12 / pytest 8.4.2, final test source:

```text
.\.tools\python\python.exe -m ruff check validator\tests\test_linux_integration.py
All checks passed!
.\.tools\python\python.exe -m ruff format --check validator\tests\test_linux_integration.py
1 file already formatted
git diff --check
(exit 0, no output)
.\.tools\python\python.exe -m pytest -v -rs validator\tests\test_linux_integration.py -k test_production_
collected 28 items / 25 deselected / 3 selected
validator/tests/test_linux_integration.py::test_production_memory_enforcement SKIPPED [ 33%]
validator/tests/test_linux_integration.py::test_production_task_enforcement SKIPPED [ 66%]
validator/tests/test_linux_integration.py::test_production_one_cpu_enforcement SKIPPED [100%]
SKIPPED [3] validator\tests\test_linux_integration.py: requires real Linux cgroup v2
3 skipped, 25 deselected in 0.52s
```

Before the reporting-only change the same selection gave `3 skipped, 25 deselected in 0.99s`.
The three worker sources compiled locally without running them. A synthetic check preserved
all 20 public reference triples and put the eight counters in the documented positions.
The local full-repository lint command was deferred at 536,660 KiB free on the shared
Windows machine; hosted lint passed on both platforms.

Hosted Linux fast job, Ubuntu 24.04, all listed steps `success` on all four pushes:

```sh
tools/tasks.sh setup
tools/tasks.sh lint
tools/tasks.sh test
# Linux limits and measured references (step environment: QUEST_PUBLIC_PEAKS=1)
py=.tools/linux-python/bin/python
"$py" -m pytest -q -s -m linux_only --maxfail=1 --junitxml="$RUNNER_TEMP/quest-linux.xml"
"$py" -c 'import sys,xml.etree.ElementTree as ET; cases=ET.parse(sys.argv[1]).findall(".//testcase"); assert cases and not any(c.find("skipped") is not None for c in cases), "A Linux-only gate was skipped"' "$RUNNER_TEMP/quest-linux.xml"
test -n "$PEAKS"  # once per district, five successes per run
tools/tasks.sh web-build
```

The Linux-only step rejects skipped tests. The separate Linux `full` job was `skipped`
on every run because none of these commits requested `[full-gate]`. No Linux full-suite
pass is claimed for W3a-r2. Hosted Windows 2022, all four commands `success` on all four pushes:

```text
tools\tasks.cmd setup
tools\tasks.cmd test --all
tools\tasks.cmd lint
tools\tasks.cmd web-test
```

## Publication and limits of the evidence

The same G1-r3 privacy scan passed before every explicit, additive, single-ref push.
In push order the scans covered 44/614, 45/615, 46/616 and 47/617 commits/distinct blobs,
each with 548 working files and no unapproved credential candidates. Only
`refs/heads/linux-codespaces` moved. No tag, `main`, setting or other remote ref changed.

No enforcement test failed and no assertion was weakened. The public run 3 summary
required sign-in for logs and its annotations did not include the numeric notices, so
there are no claimed run 3 enforcement numbers. Only fixed numeric fields were added to
the existing public results step for runs 4-6. The local observer was interrupted during
run 5; its completed first-attempt results were retrieved by commit, not rerun. Hosted
results above are public step outcomes, not private pytest transcripts. The named
Windows skips are from the local run.

Not verified: a real Codespace, its cgroup mount and privileges, forwarded preview,
two-core timings or a human playthrough. No Codespace was opened. No blocking questions.
