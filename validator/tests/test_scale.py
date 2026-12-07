import _winapi

import pytest

from validator.checks import check_plan
from validator.inputs import CHILD_FILE, MAX_BYTES, Rejected, check_files, read_submission
from validator.levels import find_level
from validator.safety import scan


def assess(files, policy="guilds", guilds=None, caller=None):
    variables = {"guilds": {"amber": "a", "moss": "m"} if guilds is None else guilds}
    return scan(files, ["aws_s3_bucket"], variables, policy=policy, caller=caller)


@pytest.mark.parametrize("expr", ["5", "-1", "1 + 1", "range(5)", "length([1, 2])", "var.n"])
def test_only_small_static_counts_or_the_trusted_map_length(expr):
    with pytest.raises(Rejected, match="count must"):
        assess({"main.tf": f'data "aws_iam_policy_document" "d" {{ count = {expr} }}'})


@pytest.mark.parametrize(
    "expr", ["{}", "local.guilds", "range(3)", "{for k,v in var.guilds : k => v}"]
)
def test_for_each_requires_the_fixture_not_an_arbitrary_collection(expr):
    with pytest.raises(Rejected, match="bounded var.guilds"):
        assess({"main.tf": f'resource "aws_s3_bucket" "kit" {{ for_each = {expr} }}'})


def test_static_and_plan_caps_count_data_and_children():
    files = {"main.tf": 'data "aws_iam_policy_document" "one" { count = 4 }\n' * 6}
    with pytest.raises(Rejected, match="at most 20"):
        assess(files)
    with pytest.raises(Rejected, match="bounded guild map"):
        assess({"main.tf": ""}, guilds={str(k): "x" for k in range(5)})
    calls = 'module "a" { source = "./modules/bucket" }\nmodule "b" { source = "./modules/bucket" }'
    child = "\n".join(f'resource "aws_s3_bucket" "kit{i}" {{}}' for i in range(11))
    with pytest.raises(Rejected, match="at most 20"):
        assess({"main.tf": calls, CHILD_FILE: child}, "module")
    resources = [{"address": f"module.a.data.aws_iam_policy_document.d[{i}]"} for i in range(20)]
    plan = {"planned_values": {"root_module": {"child_modules": [{"resources": resources}]}}}
    assert check_plan(plan, []) == []
    read_at_plan = {"scale": [{"kind": "data", "name": "roster", "count": "", "instances": 2}]}
    assert "at most 20" in check_plan(plan, [], read_at_plan)[0]
    plan["resource_changes"] = [{"address": "aws_s3_bucket.kit"}]
    assert "at most 20" in check_plan(plan, [])[0]
    with pytest.raises(Rejected, match="at most 20"):
        scan(
            {"main.tf": "\n".join(f'resource "aws_s3_bucket" "kit{i}" {{}}' for i in range(21))},
            ["aws_s3_bucket"],
        )


@pytest.mark.parametrize(
    "expr", ["range(2)", "range(length(var.guilds))", "[for k in var.guilds : k]"]
)
def test_inner_computation_cannot_add_another_expansion(expr):
    with pytest.raises(Rejected, match="not allowed|Comprehensions"):
        assess({"main.tf": f'output "extra" {{ value = {expr} }}'})


@pytest.mark.parametrize(
    "source",
    [
        "hashicorp/consul/aws",
        "git::https://example.invalid/repo",
        "https://example.invalid",
        "C:/modules/bucket",
        "../bucket",
        "./modules/bucket/../bucket",
        "${var.source}",
    ],
)
def test_module_source_must_be_the_exact_local_directory(source):
    with pytest.raises(Rejected, match="literal ./modules/bucket"):
        assess({"main.tf": f'module "kit" {{ source = "{source}" }}', CHILD_FILE: ""}, "module")


def test_module_depth_count_and_expansion_are_bounded():
    block = 'module "kit" { source = "./modules/bucket" }\n'
    for files, reason in [
        ({CHILD_FILE: block}, "no nested"),
        ({"main.tf": block * 3, CHILD_FILE: ""}, "at most two"),
        ({"main.tf": block}, "Supply the local"),
        ({"main.tf": block.replace(" }", "\n count = 2 }"), CHILD_FILE: ""}, "not needed"),
    ]:
        with pytest.raises(Rejected, match=reason):
            assess(files, "module")


@pytest.mark.parametrize("kind", ["aws_region", "aws_caller_identity", "external", "http"])
def test_nonlocal_data_types_remain_forbidden(kind):
    with pytest.raises(Rejected, match="data source"):
        assess({"main.tf": f'data "{kind}" "sample" {{}}'})


def test_child_bytes_text_paths_and_signed_caller_are_checked():
    large = {CHILD_FILE: "#" * (MAX_BYTES - len(CHILD_FILE))}
    check_files(large, True)
    with pytest.raises(Rejected, match="100,000"):
        check_files(large | {"x.txt": ""}, True)
    with pytest.raises(Rejected, match="credential-shaped"):
        assess({CHILD_FILE: "", "modules/bucket/notes.txt": "# AKIAIOSFODNN7EXAMPLE"}, "module")
    for path in [
        "modules/bucket/../main.tf",
        "modules\\bucket\\main.tf",
        "modules/bucket/con.tf",
        "modules/bucket/override.tf",
    ]:
        with pytest.raises(Rejected):
            check_files({path: ""}, True)
    with pytest.raises(Rejected, match="read-only"):
        assess(
            {"main.tf": "# replacement", CHILD_FILE: ""},
            "locked_module",
            caller=find_level("B03")["caller_text"],
        )


def test_cli_refuses_junction_inside_module_tree(tmp_path):
    directory = tmp_path / "source"
    (directory / "modules").mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    _winapi.CreateJunction(str(outside), str(directory / "modules" / "bucket"))
    with pytest.raises(Rejected, match="not a link"):
        read_submission(directory, True)
