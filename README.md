# Terraform Quest

Rebuild the village Storehouse by planning a real AWS S3 bucket on your Windows PC.
There is no AWS account, cloud deployment, emulator or `apply`. The same plan-only
grader is available from the command line and a local HTTP API. There is one quest;
there is no Godot client or player save yet.

## Set up on Windows

Use an ordinary user account on **x64 Windows 10/11**, in a writable local folder.
The user's temp volume must support directory junctions (normally NTFS). From the
repository root in Command Prompt:

```bat
tools\tasks.cmd setup
tools\tasks.cmd test
tools\tasks.cmd test --all
tools\tasks.cmd lint
```

`test` runs fast checks, including static rejections and Windows job enforcement.
`test --all` also runs real Terraform, including L01's reference and all six bad
cases through the API. Use `--all` for acceptance; CI does the same.

In PowerShell, prefix the commands with `.\`. Setup uses Windows' built-in `curl.exe`,
`tar.exe` and a PowerShell SHA-256 calculation. It installs a portable Python, locked
wheels, Terraform, the AWS provider mirror and TFLint under `.tools`. No installed
Python, `just`, WSL, Docker, elevation, PATH/registry changes, services, firewall
rules or execution-policy changes are needed. Setup ends with a real Job Object probe.

**Offline installation:** after a successful online setup, copy the **entire**
`.tools\downloads` directory to the offline machine, alongside a matching checkout.
It contains the CPython archive, Windows wheels and three tool archives. Use the
directory itself (spaces are fine):

```bat
tools\tasks.cmd setup --offline "D:\Transfer\Quest downloads"
```

This mode does not contact a package index, GitHub or HashiCorp. Missing files and
checksum mismatches are errors, never a reason to fall back to downloading. Tests,
lint and submissions do not perform installation.

## Local API

Run `tools\tasks.cmd serve` in a terminal after setup. It listens only on
`127.0.0.1:8765`. Stop it with Ctrl+C. There is no service installation, login
or player progress. In a second terminal:

```bat
curl.exe --noproxy "*" http://127.0.0.1:8765/health
curl.exe --noproxy "*" http://127.0.0.1:8765/v1/levels
curl.exe --noproxy "*" "http://127.0.0.1:8765/v1/levels/L01?tier=guided"
```

`guided` includes the commented starter, story, concept card and first hint.
`standard` (default) includes the starter without the teaching preamble; `expert`
gets the goal and an empty starter, with hints disabled.

POST UTF-8 `application/json`. For `POST /v1/submissions`, send
`{"level_id":"L01","tier":"standard","files":{"main.tf":"...your HCL..."}}`.
For example, `curl.exe --noproxy "*" -H "Content-Type: application/json" --data-binary "@submission.json" http://127.0.0.1:8765/v1/submissions`.
A completed grade returns the CLI grader's JSON unchanged, including rejections.
HTTP errors have `code` and `message`: `409 busy` means retry after the current
grade, `413` means too large, and `503` means the startup job probe failed.

For `POST /v1/hints/L01`, send `{"tier":"standard"}` to get the first hint.
Send the same tier and the returned `cursor` to get exactly the next layer.
The third cursor reports exhaustion. Omitting the cursor starts again; a server
restart invalidates old cursors. The XP cost is informational only.

To reproduce the live acceptance check against the running server, execute
`.\.tools\python\python.exe -m tools.curl_l01`. It uses Windows `curl.exe` for
the public level view and each of the seven grading fixtures; it never applies.

## Try your own Storehouse submission

```bat
mkdir "%USERPROFILE%\my-storehouse"
copy "levels\ch1\storehouse\starter\main.tf" "%USERPROFILE%\my-storehouse\main.tf"
notepad "%USERPROFILE%\my-storehouse\main.tf"
".tools\python\python.exe" -m validator L01 "%USERPROFILE%\my-storehouse"
```

The JSON response shows the stages reached, feedback, and bounded Terraform output.
A formatting warning does not fail a valid plan. Exit codes: `0` pass, `1` rejected
submission, `2` unavailable runner or invalid invocation. Running the reference
regressions never marks a quest complete.

**Isolation boundary:** a Windows Job Object limits the parser, Terraform and all
provider children together. It is not a filesystem sandbox or a network firewall.
Offline operation relies on the HCL allowlist, fixed provider configuration,
fake credentials, local mirror and plan-only execution. Run the game as a normal
user; do not use it as a service for strangers' submissions. If Windows cannot
apply or verify the required limits, the worker does not process a submission.
A `sandbox` timeout is a runner error, not an incorrect answer. Its diagnostic
names the last Terraform command when available. `validate` is a logical step
performed by `plan`, not an extra provider launch. The `timings` array contains
only commands that started, their seconds and the cumulative job peak in bytes.
On a PC under memory or disk
pressure, retry with spare capacity rather than extending the 30-second limit.

See the [current plan](docs/terraform-quest-plan.md), [pins, measurements and decisions](docs/DECISIONS.md)
and [level authoring guide](docs/level-authoring.md).
