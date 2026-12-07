import pytest

from validator.checks import check_plan
from validator.inputs import Rejected, check_files
from validator.levels import LEVELS, load_level
from validator.safety import scan
from validator.worker import schema_errors

ALLOWED = ["aws_s3_bucket"]


def test_plan_failure_is_not_mislabeled_as_schema_validation():
    assert not schema_errors('  2: bucket = "Error: Unsupported argument"')
    assert not schema_errors("Error: Unsupported argument\n\nError: Plugin did not respond")


def bucket(expr):
    return f'resource "aws_s3_bucket" "sample" {{ bucket = {expr} }}'


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ('data "http" "unused" {}', "data source"),
        ('data "external" "unused" {}', "data source"),
        ('module "part" { source = "./part" }', "module sources"),
        ('terraform { backend "local" {} }', "locked"),
        ('provider "aws" { region = "us-west-2" }', "locked"),
        ('resource "aws_s3_bucket" "hut" { provider = random }', "provider selection"),
        ('resource "aws_iam_user" "wrong" {}', "not allowed"),
        ('resource "aws_s3_bucket" "hut" { provisioner "local-exec" {} }', "Nested provisioner"),
        ('resource "aws_s3_bucket" "hut" { lifecycle {} }', "Nested lifecycle"),
        ("import {}", "import block"),
        ("moved {}", "moved block"),
        (bucket('file("../note.txt")'), "workspace"),
        (bucket('file(lower("note.txt"))'), "literal filename"),
        (bucket('"${filebase64("note.txt")}"'), "filebase64"),
        (bucket('templatefile("note.tftpl", {})'), "variable names only"),
        (bucket('"hello %{ if true }there%{ endif }"'), "directives"),
        (bucket("<<END\nhello\nEND\n"), "Heredocs"),
        ('resource "broken" {', "invalid"),
    ],
)
@pytest.mark.parametrize(
    "quest", ["storehouse", "signpost-square", "phantom-bucket"], ids=["L01", "L02", "B01"]
)
def test_unsafe_or_unsupported_hcl_stops_at_scan(text, reason, quest):
    spec = load_level(LEVELS / "ch1" / quest / "level.yaml")
    with pytest.raises(Rejected, match=reason):
        scan(
            {"main.tf": text, "note.tftpl": "${upper(name)}"},
            spec["allowed_resources"],
            spec.get("variable_values", ()),
        )


@pytest.mark.parametrize(
    "block", ['variable "bucket_name" {}', "locals {}", 'output "bucket_name" {}']
)
def test_l01_does_not_inherit_signpost_blocks(block):
    with pytest.raises(Rejected, match="not allowed"):
        scan({"main.tf": block}, ALLOWED)


@pytest.mark.parametrize(
    ("block", "reason"),
    [
        ('variable "other" { default = "mine" }', "supplied by this quest"),
        ('variable "bucket_name" { validation {} }', "Nested validation"),
        ('variable "bucket_name" { type = number }', "string type"),
        ('output "bucket_name" { precondition {} }', "Nested precondition"),
        ('output "bucket_name" { depends_on = [] }', "not needed"),
        ("locals { invalid {} }", "Nested invalid"),
        ('resource "aws_s3_bucket" "sign" { count = 0 }', "not needed"),
        ('output "name" { value = file("not-submitted.txt") }', "workspace"),
        ('locals { label = file("not-submitted.txt") }', "workspace"),
    ],
)
def test_signpost_policy_remains_narrow(block, reason):
    with pytest.raises(Rejected, match=reason):
        scan({"main.tf": block}, ALLOWED, {"bucket_name": "quest"})


def test_safe_reads_are_limited_to_submitted_literals_and_comments_are_not_commands():
    files = {
        "main.tf": "# provisioner local-exec\n" + bucket('trimspace(file("name.txt"))'),
        "name.txt": "village-storehouse",
        "other.tf": bucket('templatefile("note.tftpl", { name = "quest" })'),
        "note.tftpl": "hello ${name}",
    }
    scan(files, ALLOWED)


@pytest.mark.parametrize(
    "name",
    [
        "../main.tf",
        "aws_override.tf",
        "override.tf",
        ".terraform.lock.hcl",
        "main.tf.json",
        "terraform.tfvars",
        "quest.tfvars.json",
        "inputs.auto.tfvars.json",
        "con.tf",
        "lpt1.txt",
        "name.txt:alternate",
    ],
)
def test_submission_cannot_supply_control_files(name):
    with pytest.raises(Rejected):
        check_files({name: ""})


def test_byte_budget_is_total_utf8_size_including_filenames():
    with pytest.raises(Rejected, match="100,000"):
        check_files({"main.tf": "#" * 49_999, "note.txt": "\u00e9" * 25_001})


def change(actions, after, unknown=None):
    return {
        "address": "aws_s3_bucket.hut",
        "type": "aws_s3_bucket",
        "mode": "managed",
        "change": {"actions": actions, "after": after, "after_unknown": unknown or {}},
    }


@pytest.mark.parametrize("actions", [["create", "delete"], ["delete", "create"]])
def test_replacement_is_detected_in_either_order(actions):
    plan = {"resource_changes": [change(actions, {})]}
    assert (
        "replace" in check_plan(plan, [{"type": "plan_forbid_actions", "actions": ["replace"]}])[0]
    )


def test_trial_legend_needs_a_direct_binding_even_when_plan_value_and_references_match():
    ref = "aws_s3_bucket.hut.tags"
    tags = {"Guild": "Wayfinders"}
    plan = {
        "resource_changes": [change(["create"], {"tags": tags})],
        "configuration": {
            "root_module": {"outputs": {"legend": {"expression": {"references": [ref]}}}}
        },
        "output_changes": {"legend": {"after": tags}},
    }
    spec = load_level(LEVELS / "ch1/signpost-square/level.yaml")
    for expr, accepted in [(ref, True), (f"true ? {ref} : {ref}", False)]:
        bindings = scan(
            {"main.tf": 'output "legend" { value = ' + expr + " }"},
            ALLOWED,
            spec["variable_values"],
        )
        assert (not check_plan(plan, spec["trial"]["checks"], bindings)) == accepted


def test_deleted_resources_do_not_satisfy_count_and_destroys_are_reported():
    checks = [
        {"type": "plan_resource", "resource_type": "aws_s3_bucket", "count": 1},
        {"type": "plan_forbid_actions", "actions": ["delete"]},
    ]
    errors = check_plan({"resource_changes": [change(["delete"], None)]}, checks)
    assert "found 0" in errors[0]
    assert "delete" in errors[1]


def test_required_tag_is_checked_on_every_instance_and_unknown_is_not_null():
    check = {
        "type": "plan_resource",
        "resource_type": "aws_s3_bucket",
        "count": 2,
        "attributes": {"tags": {"Guild": None}},
    }
    first = change(["create"], {"tags": {"Guild": None, "Other": "ok"}})
    second = change(["create"], {"tags": {"Guild": None}}, {"tags": {"Guild": True}})
    errors = check_plan({"resource_changes": [first, second]}, [check])
    assert len(errors) == 1 and "tags" in errors[0]


def test_output_requires_known_value_and_resource_reference_not_just_a_matching_literal():
    check = {
        "type": "plan_output",
        "name": "destination",
        "resource_type": "aws_s3_bucket",
        "attribute": "bucket",
    }
    expr = {"references": ["aws_s3_bucket.hut.bucket", "aws_s3_bucket.hut"]}
    out = {"after": "signed", "after_unknown": False}
    plan = {
        "resource_changes": [change(["create"], {"bucket": "signed"})],
        "configuration": {"root_module": {"outputs": {"destination": {"expression": expr}}}},
        "output_changes": {"destination": out},
    }
    assert check_plan(plan, [check]) == []
    out["after_unknown"] = True
    assert check_plan(plan, [check])
    out["after_unknown"] = False
    expr.clear()
    assert check_plan(plan, [check])
