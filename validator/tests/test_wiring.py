import json

import pytest

from validator.checks import valid_policy
from validator.inputs import Rejected
from validator.levels import find_level
from validator.safety import scan


@pytest.mark.parametrize("filename", ["main.tf", "notes.txt", "story.tftpl"])
@pytest.mark.parametrize(
    "example", ["AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"]
)
def test_documented_aws_examples_are_rejected_without_echo(filename, example):
    files = {"main.tf": "# a comment", filename: "# public AWS example: " + example}
    with pytest.raises(Rejected, match="credential-shaped") as err:
        scan(files, ["aws_s3_bucket"])
    assert example not in str(err.value)


@pytest.mark.parametrize(
    ("level", "text", "reason"),
    [
        ("L03", 'resource "aws_vpc" "v" { cidr_block = jsonencode({}) }', "jsonencode"),
        ("L04", 'resource "aws_security_group" "g" { name = jsonencode({}) }', "jsonencode"),
        (
            "L04",
            'resource "aws_iam_role" "r" { assume_role_policy = jsonencode(file("outside")) }',
            "workspace",
        ),
        ("L04", 'data "aws_iam_policy_document" "p" {}', "data source"),
        ("B02", 'resource "aws_security_group" "g" { ingress {} }', "Nested ingress"),
        ("B02", 'resource "aws_security_group_rule" "r" { cidr_blocks = [] }', "not needed"),
        ("L03", 'resource "aws_route_table" "r" { depends_on = [] }', "not needed"),
        ("L03", 'resource "aws_iam_role" "r" {}', "not allowed"),
    ],
)
def test_level_specific_attribute_and_function_limits(level, text, reason):
    spec = find_level(level)
    with pytest.raises(Rejected, match=reason):
        scan({"main.tf": text}, spec["allowed_resources"], (), spec["resource_attributes"])


def test_permission_policy_is_a_single_exact_allow_not_a_partial_match():
    check = {"action": "s3:GetObject", "resource": "arn:aws:s3:::village-gate/manifest.json"}
    stmt = {"Effect": "Allow", "Action": [check["action"]], "Resource": [check["resource"]]}

    def policy(statement):
        return json.dumps({"Version": "2012-10-17", "Statement": statement})

    assert valid_policy(policy([stmt]), check)
    for statements in (
        [stmt, stmt | {"Action": "*"}],
        [stmt | {"NotResource": "*"}],
        [stmt | {"Action": [check["action"], "s3:PutObject"]}],
        [stmt | {"Resource": check["resource"] + "*"}],
        [stmt | {"Effect": "Deny"}],
    ):
        assert not valid_policy(policy(statements), check)
