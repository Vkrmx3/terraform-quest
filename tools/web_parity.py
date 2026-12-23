"""Compare the shipped TypeScript decision function and the real offline checker, one grade at a time."""

import csv
import json
import re
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from validator.api import app
from validator.inputs import read_submission
from web.public_content import project

ROOT = Path(__file__).resolve().parents[1]


def mutations(level, src):
    def replace(old, new):
        assert old in src, old
        return src.replace(old, new)

    r = re.search(r'resource "([^"]+)" "([^"]+)"', src)
    kind, name = r.groups()
    yield "renamed-resource", replace(f'"{name}"', '"harbor"').replace(f".{name}.", ".harbor.")
    yield "wrong-resource-type", replace(kind, "aws_s3_bucket_policy")
    yield "extra-resource", src + f'\nresource "{kind}" "second" {{ bucket = "another-store" }}\n'
    yield "invalid-local-name", replace(f'"{name}"', '"not a valid name"')
    yield "typo-buckte", re.sub(r"\bbucket\s*=", "buckte =", src, count=1)
    yield "missing-argument", re.sub(r"(?m)^\s*bucket\s*=.*\n", "\n", src, count=1)
    yield "missing-last-brace", src.rstrip()[:-1] + "\n"
    yield "extra-closing-brace", src + "}\n"
    yield "leading-line-comment", "# Notes on the district.\n" + src
    yield "trailing-slash-comment", src + "// End of field notes.\n"
    yield "whole-line-block-comment", "/* Reviewed in the field */\n" + src
    yield "crlf", src.replace("\n", "\r\n")
    yield "no-final-newline", src.rstrip()
    yield "extra-blank-lines", "\n\n" + src.replace("\n", "\n\n")
    yield "tabs", src.replace("  ", "\t")
    yield "inline-comment", re.sub(r"(?m)^(\s*bucket\s*=.*)$", r"\1 # Field name", src, count=1)
    yield "unfinished-string", replace(f'"{name}"', f'"{name}')
    yield "quoted-extra-text", src + '"This is not a declaration"\n'
    if level == "L01":
        value = re.search(r'bucket\s*=\s*"([^"]+)"', src)[1]
        yield "wrong-bucket", replace(value, "not-the-village-store")
        yield "compact-block", f'resource "{kind}" "{name}" {{ bucket = "{value}" }}\n'
        yield "bad-compact-block", src.replace("{\n", "{ ", 1)
        yield "duplicate-argument", replace(f'"{value}"', f'"{value}"\n  bucket = "{value}"')
        yield "numeric-bucket", replace(f'"{value}"', "17")
        yield "literal-tags", src.replace("\n}", '\n  tags = { Place = "Square" }\n}')
        yield (
            "reordered-attributes",
            src.replace("  bucket", '  tags = { Place = "Square" }\n  bucket'),
        )
        yield "computed-string", replace(f'"{value}"', f'trimspace(" {value} ")')
    else:
        blocks = src.strip().split("\n\n")
        assert len(blocks) == 4
        yield "reordered-blocks", "\n\n".join(reversed(blocks)) + "\n"
        yield "renamed-local", replace("markers", "sign_labels")
        yield "unbound-local", replace("local.markers", "local.other")
        yield "wrong-tag-value", replace('"Wayfinders"', '"Wrong guild"')
        yield "missing-tag", re.sub(r'(?m)^ +Place = "Square"\n', "", src)
        yield "extra-tag", replace('Place = "Square"', 'Place = "Square"\n    Road = "North"')
        yield (
            "reordered-tags",
            replace(
                'Guild = "Wayfinders"\n    Place = "Square"',
                'Place = "Square"\n    Guild = "Wayfinders"',
            ),
        )
        yield (
            "compact-map",
            replace(
                '{\n    Guild = "Wayfinders"\n    Place = "Square"\n  }',
                '{ "Guild" = "Wayfinders", "Place" = "Square" }',
            ),
        )
        yield "wrong-input-type", replace("= string", "= number")
        yield "no-default", re.sub(r"(?m)^ +default\s*=.*\n", "", src)
        yield "no-input-type", re.sub(r"(?m)^ +type\s*=.*\n", "", src)
        yield "wrong-output-reference", replace(f"{kind}.{name}.bucket", f"{kind}.{name}.id")
        yield "renamed-output", replace('output "bucket_name"', 'output "other"')
        yield (
            "computed-output",
            replace(f"{kind}.{name}.bucket", f"trimspace({kind}.{name}.bucket)"),
        )


def corpus():
    cases = []
    for level, folder in (("L01", "storehouse"), ("L02", "signpost-square")):
        root = ROOT / "levels" / "ch1" / folder
        reference = read_submission(root / "solution")
        cases.append(dict(level=level, case="reference", files=reference, expected="pass"))
        negative = yaml.safe_load((root / "bad" / "expected.yaml").read_text())
        assert set(negative) == {p.name for p in (root / "bad").iterdir() if p.is_dir()}
        for name, (stage, _) in sorted(negative.items()):
            cases.append(
                dict(
                    level=level,
                    case="bad/" + name,
                    files=read_submission(root / "bad" / name),
                    expected=stage,
                )
            )
        source = reference["main.tf"].replace("\r\n", "\n")
        generated = list(mutations(level, source))
        assert len(generated) >= 20 and len({text for _, text in generated}) == len(generated)
        for name, text in generated:
            assert source != text
            cases.append(
                dict(level=level, case="mutation/" + name, files={"main.tf": text}, expected=None)
            )
    return cases


def browser_verdicts(cases):
    payload = {"rules": project()["rules"], "cases": cases}
    run = subprocess.run(
        [ROOT / ".tools" / "node" / "node.exe", ROOT / "web" / "tests" / "parity-driver.mjs"],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
        cwd=ROOT,
    )
    grades = json.loads(run.stdout)
    assert len(grades) == len(cases) and all(type(g["passed"]) is bool for g in grades)
    return grades


def oracle(grade):
    last = grade["stages"][-1]
    real, stage, status = grade["passed"], last["name"], last["status"]
    raw = last.get("output", "")
    titles = re.findall(r"^Error: (.+)$", raw, re.MULTILINE)
    if type(real) is not bool:
        return False, "Unknown verdict"
    if real:
        return (stage, status) == ("checks", "pass"), ""
    if status != "fail":
        return False, last["message"]
    if stage in {"safety", "checks", "validate"}:
        # On these two levels the worker uses "validate" only for unambiguous schema errors.
        return True, "; ".join(titles)
    native = [s for s in titles if not s.startswith("Terraform encountered problems during init")]
    syntax = {
        "Attribute redefined",
        "Invalid resource name",
        "Invalid single-argument block definition",
        "Invalid multi-line string",
        "Reference to undeclared local value",
        "Reference to undeclared resource",
        "Unsupported attribute",
    }
    known = native and all(
        s in syntax or s.startswith("expected length of bucket to be in the range") for s in native
    )
    # Fmt and init also parse player files. A bad declaration in main.tf is a rejection;
    # a missing plugin, timeout or unknown diagnostic is not evidence about the HCL.
    authoritative = (
        stage in {"fmt", "init", "plan"} and known and re.search(r"\bon main\.tf line \d+", raw)
    )
    return bool(authoritative), "; ".join(titles) or last["message"][:200]


def main():
    start = time.monotonic()
    cases = corpus()
    structural = browser_verdicts(cases)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    output = ROOT / ".tools" / f"web-parity-{stamp}.csv"
    dangerous = safe = invalid = 0
    print(f"Comparing {len(cases)} submissions serially; measurements: {output}", flush=True)
    with (
        output.open("x", encoding="utf-8", newline="") as log,
        TestClient(app, base_url="http://127.0.0.1:8765") as http,
    ):
        table = csv.writer(log, lineterminator="\n")
        table.writerow(
            [
                "level",
                "case",
                "browser_pass",
                "real_pass",
                "stage",
                "checker_elapsed_s",
                "comparison",
                "browser_message",
                "real_diagnostic",
            ]
        )
        for c, quick in zip(cases, structural, strict=True):
            reply = http.post(
                "/v1/submissions",
                json={"level_id": c["level"], "tier": "standard", "files": c["files"]},
            )
            reply.raise_for_status()
            grade = reply.json()
            last = grade["stages"][-1]
            real, browser, stage = grade["passed"], quick["passed"], last["name"]
            authoritative, diagnostic = oracle(grade)
            problem = (
                not authoritative
                or not isinstance(grade.get("elapsed_s"), (int, float))
                or (c["expected"] == "pass" and not (real and browser))
                or (c["expected"] not in (None, "pass") and (real or stage != c["expected"]))
            )
            comparison = (
                "invalid run"
                if problem
                else "match"
                if real == browser
                else "unsafe pass"
                if browser
                else "safe rejection"
            )
            dangerous += int(authoritative and browser and not real)
            safe += int(authoritative and real and not browser)
            invalid += int(problem)
            table.writerow(
                [
                    c["level"],
                    c["case"],
                    browser,
                    real,
                    stage,
                    grade.get("elapsed_s"),
                    comparison,
                    quick["message"],
                    diagnostic,
                ]
            )
            log.flush()
            print(
                f"{c['level']} {c['case']}: {comparison}; {stage}; {grade.get('elapsed_s')} s",
                flush=True,
            )
    print(
        f"{len(cases)} grades in {time.monotonic() - start:.2f} s; browser pass / real fail: {dangerous}; safe rejections: {safe}; invalid or failed fixture gates: {invalid}."
    )
    return int(bool(dangerous or invalid))


if __name__ == "__main__":
    raise SystemExit(main())
