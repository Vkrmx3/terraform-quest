#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ "$(uname -s):$(uname -m)" != Linux:x86_64 ] || [ "$(id -u)" = 0 ]; then
    echo "Use a non-root account on x86_64 Linux." >&2; exit 2
fi
unset PYTHONPATH PYTHONHOME
export PYTHONNOUSERSITE=1
py="$PWD/.tools/linux-python/bin/python"
if [ "${1-}" = setup ] && [ "$#" = 1 ]; then
    if [ ! -x "$py" ]; then python3.12 -I -m venv "$PWD/.tools/linux-python"; fi
fi
if [ ! -x "$py" ]; then echo "Run tools/tasks.sh setup first." >&2; exit 2; fi
"$py" -I -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else "Python 3.12 is required.")'
task=${1-}
if [ "$#" -gt 0 ]; then shift; fi
if [ "$task" != test ] && [ "$#" != 0 ]; then echo "Unexpected arguments." >&2; exit 2; fi

isolation_error() {
    echo "Grading disabled: $1" >&2
    exit 2
}

verify_isolation() {
    if result=$("$py" -m validator.sandbox); then
        printf '%s\n' "$result"
        return
    fi
    printf '%s\n' "$result" >&2
    case "$result" in
        *"Read-only file system"*)
            isolation_error "Linux resource controls are read-only. Update linux-codespaces and choose Codespaces: Rebuild Container, or use the Windows checker." ;;
        *sudo*)
            isolation_error "The isolation helper is unavailable. Run tools/tasks.sh setup with passwordless sudo in the project container." ;;
        *)
            isolation_error "Linux could not verify the grading limits. Rebuild the project container or run tools/tasks.sh setup on a host with writable cgroup v2." ;;
    esac
}

case "$task" in
    setup)
        "$py" -m tools.linux_setup
        helper=/usr/local/libexec/terraform-quest-cgroup
        install_error="Cannot install the isolation helper. Use the project container with passwordless sudo."
        if [ ! -d /usr/local/libexec ]; then
            /usr/bin/sudo -n -- /usr/bin/install -d -o root -g root -m 0755 /usr/local/libexec ||
                isolation_error "$install_error"
        fi
        "$py" -I -c 'import os, stat; from pathlib import Path
for p in (Path("/usr"), Path("/usr/local"), Path("/usr/local/libexec")):
 s=p.lstat()
 if not stat.S_ISDIR(s.st_mode) or s.st_uid or s.st_mode & 0o022 or os.access(p,os.W_OK): raise SystemExit("Unsafe helper directory: "+str(p))' ||
            isolation_error "The helper needs a root-owned, protected directory. Rebuild the project container."
        /usr/bin/sudo -n -- /usr/bin/install -C -o root -g root -m 0755 tools/quest_cgroup.py "$helper" ||
            isolation_error "$install_error"
        "$py" -c 'from tools.web_tooling import npm; npm("run","build"); npm("run","build-static")'
        verify_isolation ;;
    lint)
        "$py" -m ruff check validator tools web/public_content.py
        "$py" -m ruff format --check validator tools web/public_content.py
        .tools/bin/terraform fmt -check -recursive tools
        .tools/bin/terraform fmt -check -recursive levels
        .tools/bin/tflint --chdir=tools/policy --config="$PWD/tools/tflint.hcl"
        exec "$py" -m tools.lint_levels ;;
    test)
        if [ "$#" = 0 ]; then exec "$py" -m pytest -q -m 'not slow and not linux_only'; fi
        if [ "$#" = 1 ] && [ "$1" = --all ]; then exec "$py" -m pytest -q; fi
        echo "Usage: tools/tasks.sh test [--all]" >&2; exit 2 ;;
    serve)
        verify_isolation
        exec "$py" -m validator ;;
    web-build) exec "$py" -c 'from tools.web_tooling import npm; npm("run","build")' ;;
    *) echo "Usage: tools/tasks.sh {setup|lint|test [--all]|serve|web-build}" >&2; exit 2 ;;
esac
