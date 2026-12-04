set windows-shell := ["powershell.exe", "-NoProfile", "-Command"]
export UV_PYTHON_INSTALL_MIRROR := env("UV_PYTHON_INSTALL_MIRROR", "https://releases.astral.sh/github/python-build-standalone/releases/download")

[linux]
setup:
    uv sync --frozen
    uv run --no-sync python tools/setup.py

[linux]
test:
    uv run --offline --no-sync pytest -q

[linux]
lint:
    uv run --offline --no-sync ruff check validator tools
    uv run --offline --no-sync ruff format --check validator tools
    .tools/bin/terraform fmt -check -recursive tools
    .tools/bin/terraform fmt -check -recursive levels
    .tools/bin/tflint --chdir=tools/policy --config="$(pwd)/tools/tflint.hcl"

[windows]
setup:
    wsl.exe --exec just setup; exit $LASTEXITCODE

[windows]
test:
    wsl.exe --exec just test; exit $LASTEXITCODE

[windows]
lint:
    wsl.exe --exec just lint; exit $LASTEXITCODE
