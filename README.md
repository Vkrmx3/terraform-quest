# Terraform Quest

Rebuild the village Storehouse by planning a real AWS S3 bucket on your Windows PC.
There is no AWS account, cloud deployment, emulator or `apply`. M1b ships a command-line
validator and one quest, not an HTTP server or playable Godot client.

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
`test --all` also runs real Terraform against the reference, bad cases, alternative
CLI solution and fresh mirror. Use `--all` for acceptance; CI does the same.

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
