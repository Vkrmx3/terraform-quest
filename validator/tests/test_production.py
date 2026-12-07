import pytest

from validator.checks import check_plan
from validator.inputs import CHILD_FILE, Rejected, read_submission
from validator.levels import LEVELS, find_level
from validator.safety import scan

BUCKET = 'resource "aws_s3_bucket" "span" {\n%s\n}'
ANCHOR = 'resource "aws_s3_bucket" "anchor" {}'


@pytest.mark.parametrize(
    "field",
    [
        "replace_triggered_by = [aws_s3_bucket.anchor]",
        "arbitrary_rule = true",
        "precondition { condition = true }",
        "postcondition { condition = true }",
        'prevent_destroy = "true"',
        "create_before_destroy = var.flag",
        "ignore_changes = all",
        'ignore_changes = ["bucket"]',
        "ignore_changes = [tags.Owner]",
        "ignore_changes = [unknown_attribute]",
        "ignore_changes = [var.names]",
        "ignore_changes = [for k in [] : k]",
    ],
)
def test_bridge_lifecycle_is_a_closed_typed_allowlist(field):
    with pytest.raises(Rejected):
        scan(
            {"main.tf": BUCKET % ("lifecycle {\n" + field + "\n}")},
            ["aws_s3_bucket"],
            policy="bridge",
        )


def test_bridge_binds_direct_dependencies_across_files_in_either_order():
    fields = (
        "depends_on = [aws_s3_bucket.anchor]\n"
        "lifecycle {\n prevent_destroy = true\n create_before_destroy = false\n"
        " ignore_changes = [tags]\n}"
    )
    for files in (
        {"span.tf": BUCKET % fields, "anchor.tf": ANCHOR},
        {"anchor.tf": ANCHOR, "span.tf": BUCKET % fields},
    ):
        records = scan(files, ["aws_s3_bucket"], policy="bridge")["state"]
        row = next(r for r in records if r["name"] == "aws_s3_bucket.span")
        assert row["depends_on"] == ["aws_s3_bucket.anchor"]
        assert row["ignore_changes"] == ["tags"] and row["create_before_destroy"] == "false"


def test_bridge_trial_disallows_masked_drift_even_with_both_guards():
    spec = find_level("L09")
    files = read_submission(LEVELS / "ch5/broken-bridge/trial/solution")
    files["main.tf"] = files["main.tf"].replace(
        "prevent_destroy = true", "prevent_destroy = true\n    ignore_changes = [tags]", 1
    )
    bindings = scan(files, spec["allowed_resources"], policy="bridge")
    assert "do not mask drift" in check_plan({}, spec["trial"]["checks"], bindings)[0]


@pytest.mark.parametrize(
    "target",
    [
        "[aws_s3_bucket.undeclared]",
        "[aws_s3_bucket.span]",
        "[module.anchor]",
        "[aws_s3_bucket.anchor.id]",
        '["aws_s3_bucket.anchor"]',
        "[aws_s3_bucket.anchor[0]]",
        "var.order",
        "[for k in [] : k]",
    ],
)
def test_bridge_ordering_requires_other_declared_whole_resources(target):
    with pytest.raises(Rejected, match="depends_on"):
        scan(
            {"main.tf": BUCKET % ("depends_on = " + target), "anchor.tf": ANCHOR},
            ["aws_s3_bucket"],
            policy="bridge",
        )


def test_refactor_does_not_inherit_bridge_or_scale_meta_arguments():
    for policy in ("hall", "monolith", "drift"):
        for field in (
            "lifecycle { prevent_destroy = true }",
            "depends_on = [aws_s3_bucket.anchor]",
        ):
            with pytest.raises(Rejected):
                scan({"main.tf": BUCKET % field}, ["aws_s3_bucket"], policy=policy)
    for policy in (None, "archive", "module"):
        with pytest.raises(Rejected):
            scan(
                {
                    "main.tf": "moved {\n from = aws_s3_bucket.a\n to = module.dev.aws_s3_bucket.hall\n}"
                },
                ["aws_s3_bucket"],
                policy=policy,
            )


@pytest.mark.parametrize(
    "root,child",
    [
        ('module "dev" { source = "../bucket" }', ""),
        ('module "dev" { source = var.path }', ""),
        ('module "dev" {\n source = "./modules/bucket"\n count = 2\n}', ""),
        ('module "dev" {\n source = "./modules/bucket"\n hall = var.name\n}', ""),
        ("", 'module "nested" { source = "./modules/bucket" }'),
        ("", 'variable "hall" { type = number }'),
        ("", 'resource "aws_s3_bucket" "hall" { for_each = var.hall }'),
        ("moved {\n from = aws_s3_bucket.a[0]\n to = module.dev.aws_s3_bucket.hall\n}", ""),
    ],
)
def test_environment_refactor_permits_only_local_unexpanded_calls(root, child):
    with pytest.raises(Rejected):
        scan({"main.tf": root, CHILD_FILE: child}, ["aws_s3_bucket"], policy="hall")


@pytest.mark.parametrize(
    "name",
    [
        "terraform.tfstate",
        "terraform.tfstate.backup",
        ".terraform/main.tf",
        ".terraform.lock.hcl",
        "modules/bucket/terraform.tfstate",
        "modules/bucket/.terraform.tfstate.lock.info",
        "modules/bucket/.terraform/main.tf",
    ],
)
def test_production_cannot_supply_state_or_locks_even_in_the_shared_child(name):
    for policy in ("bridge", "hall", "monolith"):
        with pytest.raises(Rejected):
            scan({"main.tf": "", name: ""}, ["aws_s3_bucket"], policy=policy)


def test_moved_noop_requires_the_correct_previous_address_and_both_identities():
    spec = find_level("L10")
    bindings = scan(
        read_submission(LEVELS / "ch5/guild-hall/solution", True),
        spec["allowed_resources"],
        policy="hall",
    )
    rows = []
    for env in ("dev", "prod"):
        identity = {"bucket": "quest-hall-" + env, "id": "quest-hall-" + env}
        rows.append(
            {
                "address": f"module.{env}.aws_s3_bucket.hall",
                "previous_address": f"aws_s3_bucket.{env}_hall",
                "change": {
                    "actions": ["no-op"],
                    "before": identity.copy(),
                    "after": identity.copy(),
                },
            }
        )
    plan = {
        "configuration": {
            "root_module": {
                "module_calls": {env: {"source": "./modules/bucket"} for env in ("dev", "prod")}
            }
        },
        "resource_changes": rows,
    }

    def errors():
        return check_plan(plan, spec["checks"], bindings, seed=spec["seed"])

    assert not errors()
    rows[0]["previous_address"] = rows[1]["previous_address"]
    assert errors()
    rows[0]["previous_address"] = "aws_s3_bucket.dev_hall"
    for side in ("before", "after"):
        for key in ("id", "bucket"):
            rows[0]["change"][side][key] = "different"
            assert errors()
            rows[0]["change"][side][key] = "quest-hall-dev"
