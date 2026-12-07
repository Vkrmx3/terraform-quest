"""Lint the checked-in starter and solution with the provider declarations players receive."""

import shutil
import subprocess
import tempfile
from pathlib import Path

from validator.levels import LEVELS, load_level

ROOT = LEVELS.parent


def main() -> None:
    for path in sorted(LEVELS.glob("ch*/*/level.yaml")):
        level = load_level(path)
        folders = [path.parent / "starter", path.parent / level["reference_solution"]]
        if level.get("trial"):
            folders.append(path.parent / "trial" / "solution")
        for folder in folders:
            with tempfile.TemporaryDirectory() as work:
                shutil.copyfile(ROOT / "tools/policy/runtime.tf", Path(work) / "quest_runtime.tf")
                shutil.copytree(folder, work, dirs_exist_ok=True)
                if level.get("scale_policy") == "locked_module":
                    (Path(work) / "main.tf").write_text(level["caller_text"], encoding="utf-8")
                subprocess.run(
                    [ROOT / ".tools/bin/tflint.exe", f"--config={ROOT / 'tools/tflint.hcl'}"],
                    cwd=work,
                    check=True,
                )


if __name__ == "__main__":
    main()
