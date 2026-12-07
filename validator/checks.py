import ipaddress
import json

from .inputs import MAX_INSTANCES


def matches(actual, required, unknown) -> bool:
    if unknown is True:
        return False
    if isinstance(required, dict):
        return isinstance(actual, dict) and all(
            key in actual
            and matches(actual[key], value, unknown.get(key) if isinstance(unknown, dict) else None)
            for key, value in required.items()
        )
    if isinstance(required, list):
        return (
            isinstance(actual, list)
            and len(actual) == len(required)
            and all(
                matches(
                    v,
                    expected,
                    unknown[i] if isinstance(unknown, list) and i < len(unknown) else None,
                )
                for i, (v, expected) in enumerate(zip(actual, required, strict=True))
            )
        )
    return actual == required and isinstance(actual, bool) == isinstance(required, bool)


def output_error(plan, changes, check, bindings=None):
    name, attr = check["name"], check["attribute"]
    output = plan.get("output_changes", {}).get(name)
    if not output:
        target = "bucket name" if attr == "bucket" else f"bucket's {attr}"
        return f"Add output {name!r} for the {target}."
    resources = [
        r
        for r in changes
        if r["mode"] == "managed"
        and r["type"] == check["resource_type"]
        and r["change"]["after"] is not None
    ]
    definitions = plan.get("configuration", {}).get("root_module", {}).get("outputs", {})
    refs = definitions.get(name, {}).get("expression", {}).get("references", [])
    for r in resources:
        value = r["change"]["after"].get(attr)
        ref = f"{r['address']}.{attr}"
        if (
            value is not None
            and "after" in output
            and ref in refs
            and (
                not check.get("direct")
                or (bindings or {}).get("output." + name, {}).get("value") == ref
            )
            and matches(output["after"], value, output.get("after_unknown"))
        ):
            return None
    return f"Output {name!r} must return the planned {check['resource_type']}.{attr} attribute."


def managed(changes, kind):
    return [
        r
        for r in changes
        if r["mode"] == "managed" and r["type"] == kind and r["change"]["after"] is not None
    ]


def direct_target(plan, bindings, resource, attr, targets, target_attr):
    reference = (bindings or {}).get(resource["address"], {}).get(attr)
    configs = plan.get("configuration", {}).get("root_module", {}).get("resources", [])
    for config in configs:
        if config["address"] == resource["address"]:
            refs = config.get("expressions", {}).get(attr, {}).get("references", [])
            if reference in refs:
                return next(
                    (t["address"] for t in targets if reference == f"{t['address']}.{target_attr}"),
                    None,
                )
    return None


def known(resource, attr):
    change = resource["change"]
    unknown = change.get("after_unknown", {})
    if unknown is True or (isinstance(unknown, dict) and unknown.get(attr)):
        return None
    return change["after"].get(attr)


def one(value, expected):
    return value == expected or value == [expected]


def valid_policy(raw, check):
    if not isinstance(raw, str):
        return False
    try:
        doc = json.loads(raw)
    except ValueError:
        return False
    if not isinstance(doc, dict) or doc.get("Version") != "2012-10-17":
        return False
    statement = doc.get("Statement")
    if isinstance(statement, list) and len(statement) == 1:
        statement = statement[0]
    if (
        not isinstance(statement, dict)
        or statement.get("Effect") != "Allow"
        or not one(statement.get("Action"), check["action"])
    ):
        return False
    extra = set(statement) - {"Sid", "Effect", "Action"}
    if "service" in check:
        who = statement.get("Principal")
        return (
            extra == {"Principal"}
            and isinstance(who, dict)
            and set(who) == {"Service"}
            and one(who["Service"], check["service"])
        )
    return extra == {"Resource"} and one(statement.get("Resource"), check["resource"])


def wiring_error(plan, changes, bindings, check):
    kind = check["type"]
    if kind == "plan_reference":
        sources = managed(changes, check["resource_type"])
        targets = managed(changes, check["target_type"])
        if not sources or not all(
            direct_target(plan, bindings, r, check["attribute"], targets, check["target_attribute"])
            for r in sources
        ):
            return f"Wire {check['resource_type']}.{check['attribute']} directly to {check['target_type']}.<label>.{check['target_attribute']}."
    elif kind == "subnet_in_vpc":
        try:
            (vpc,) = managed(changes, "aws_vpc")
            (subnet,) = managed(changes, "aws_subnet")
            parent = ipaddress.IPv4Network(known(vpc, "cidr_block"))
            child = ipaddress.IPv4Network(known(subnet, "cidr_block"))
            if (
                child.prefixlen == check["prefix"]
                and child.prefixlen > parent.prefixlen
                and child.subnet_of(parent)
            ):
                return None
        except (TypeError, ValueError):
            pass
        return f"Choose a /{check['prefix']} subnet wholly inside the VPC CIDR."
    elif kind == "iam_policy":
        resources = managed(changes, check["resource_type"])
        if len(resources) != 1 or not valid_policy(known(resources[0], check["attribute"]), check):
            target = check.get("service", check.get("resource"))
            return f"{check['attribute']}: allow only {check['action']} for {target}, in one statement."
    elif kind == "reciprocal_rules":
        groups = managed(changes, "aws_security_group")
        rules = managed(changes, "aws_security_group_rule")
        edges = {
            tuple(
                direct_target(plan, bindings, r, a, groups, "id")
                for a in ("security_group_id", "source_security_group_id")
            )
            for r in rules
        }
        wanted = {(a["address"], b["address"]) for a in groups for b in groups if a != b}
        if len(groups) != 2 or len(rules) != 2 or edges != wanted:
            return "Use two separate ingress rules: each group must receive HTTPS from the other."
    else:
        raise ValueError(f"Unknown check type: {kind}")
    return None


def module_resources(module):
    yield from module.get("resources", [])
    for child in module.get("child_modules", []):
        yield from module_resources(child)


def guild_error(plan, changes, records, guilds):
    docs = [r for r in records if r["kind"] == "data"]
    resources = [r for r in records if r["kind"] == "resource"]
    if (
        len(resources) != 1
        or resources[0].get("for_each") != "var.guilds"
        or resources[0].get("bucket") != "each.value"
    ):
        return "Use one bucket declaration with for_each = var.guilds and bucket = each.value."
    buckets = managed(changes, "aws_s3_bucket")
    if (
        len(buckets) != len(guilds)
        or {r.get("index"): known(r, "bucket") for r in buckets} != guilds
    ):
        return "Plan one correctly named bucket at each guild key."
    if len(docs) != 1 or "count" not in docs[0] or docs[0]["instances"] != len(guilds):
        return "Count one local policy document per guild."
    ref = f"data.aws_iam_policy_document.{docs[0]['name']}[*].json"
    if not any(
        r["kind"] == "output" and r["name"] == "roster" and r.get("value") == ref for r in records
    ):
        return "Output roster must return the counted documents' [*].json values."
    output = plan.get("output_changes", {}).get("roster", {})
    policies = output.get("after")
    if (
        not isinstance(policies, list)
        or len(policies) != len(guilds)
        or any(
            not valid_policy(
                raw, {"action": "s3:ListBucket", "resource": "arn:aws:s3:::" + guilds[key]}
            )
            for key, raw in zip(sorted(guilds), policies, strict=True)
        )
    ):
        return "Each roster policy must allow only s3:ListBucket on its guild bucket ARN, in key order."
    return None


def module_error(plan, changes, records, check):
    calls = plan.get("configuration", {}).get("root_module", {}).get("module_calls", {})
    if len(calls) != 2 or any(c.get("source") != "./modules/bucket" for c in calls.values()):
        return "Call the same ./modules/bucket module twice from the root."
    child = [r for r in records if r["child"]]
    inputs = {r["name"]: r for r in child if r["kind"] == "variable"}
    if set(inputs) != {"name", "guild"} or any(v.get("type") != "string" for v in inputs.values()):
        return "Declare name and guild in the module, each with type string."
    if check["descriptions"] and any(not v.get("description") for v in inputs.values()):
        return "Give each module variable a nonempty description."
    resources = [r for r in child if r["kind"] == "resource"]
    if len(resources) != 1 or resources[0].get("bucket") != "var.name":
        return "Define one bucket inside the module and set bucket from var.name."
    ref = f"aws_s3_bucket.{resources[0]['name']}.bucket"
    if not any(
        r["kind"] == "output" and r["name"] == "bucket_name" and r.get("value") == ref
        for r in child
    ):
        return "Expose the child bucket's bucket attribute as output bucket_name."
    buckets = managed(changes, "aws_s3_bucket")
    if {r.get("module_address") for r in buckets} != {"module." + name for name in calls} or len(
        buckets
    ) != 2:
        return "Plan exactly one bucket under each of the two module calls."
    if {(known(r, "bucket"), (known(r, "tags") or {}).get("Guild")) for r in buckets} != {
        (bucket, guild) for guild, bucket in check["guilds"].items()
    }:
        return "Give each guild its specified bucket name and matching Guild tag."
    return None


def module_output_error(plan, changes, records, check):
    name, bucket = check["name"], check["bucket"]
    roots = {r["name"]: r.get("value") for r in records if r["kind"] == "output" and not r["child"]}
    config = plan.get("configuration", {}).get("root_module", {}).get("outputs", {}).get(name, {})
    refs = config.get("expression", {}).get("references", [])
    output = plan.get("output_changes", {}).get(name, {})
    for r in managed(changes, "aws_s3_bucket"):
        ref = f"{r.get('module_address')}.bucket_name"
        if (
            known(r, "bucket") == bucket
            and roots.get(name) == ref
            and ref in refs
            and matches(output.get("after"), bucket, output.get("after_unknown"))
        ):
            return None
    return f"Wire root output {name!r} directly to the bucket_name output of the call for {bucket}."


def seed_identity(seed):
    (resource,) = seed["resources"]
    (instance,) = resource["instances"]
    return resource["type"] + "." + resource["name"], instance["attributes"]["id"]


def state_contract(request, records, files):
    if request["state_policy"] == "archive":
        address, bucket = seed_identity(request["seed"])
        imports = [r for r in records if r["kind"] == "import"]
        if not imports or imports[0].get("to") != address or imports[0].get("id") != bucket:
            return f"Declare an import to {address} with id {bucket} from the fixture."
        if not any(r["kind"] == "resource" and r["name"] == address for r in records):
            return f"Declare the matching resource {address}; nothing was imported."
    elif request["state_policy"] == "backend":
        backend = next((r for r in records if r["kind"] == "backend"), {})
        for key, expected in (request["checks"][0] | {"encrypt": "true"}).items():
            if key != "type" and backend.get(key) != expected:
                return f"Set the S3 backend's {key} to {expected}. No remote backend was opened."
        if files.get("lock-answer.txt", "").strip() != request["lock_answer"]:
            return "Choose how the lock prevents concurrent state writers."
    return None


def production_error(plan, changes, records, seed, bridge):
    original = {r["name"]: r["instances"][0]["attributes"]["id"] for r in seed["resources"]}
    config = plan.get("configuration", {}).get("root_module", {})
    expected = {}
    if bridge:
        by_name = {r["name"]: r for r in records}
        span = by_name.get("aws_s3_bucket.span", {})
        if any(
            by_name.get("aws_s3_bucket." + k, {}).get("bucket") != v for k, v in original.items()
        ):
            return "Declare the recorded bucket names; hiding a wrong name is not a repair."
        if span.get("prevent_destroy") != "true" or "bucket" in span.get("ignore_changes", []):
            return "Protect the live span with prevent_destroy = true; do not ignore its identity."
        declared = next(
            (r for r in config.get("resources", []) if r["address"] == "aws_s3_bucket.span"), {}
        )
        if declared.get("depends_on") != ["aws_s3_bucket.anchor"]:
            return "Make the span explicitly depend on the anchor; a no-op cannot prove ordering."
        expected = {"aws_s3_bucket." + k: (None, v) for k, v in original.items()}
    else:
        calls = {r["name"]: r["inputs"] for r in records if r["kind"] == "module"}
        cfg_calls = config.get("module_calls", {})
        if (
            set(calls) != {"dev", "prod"}
            or set(cfg_calls) != set(calls)
            or any(c.get("source") != "./modules/bucket" for c in cfg_calls.values())
        ):
            return "Replace the flat declarations with dev and prod calls to one ./modules/bucket blueprint."
        inputs = {}
        for old, bucket in original.items():
            env, kind = old.split("_", 1)
            inputs.setdefault(env, {})[kind] = bucket
            expected[f"module.{env}.aws_s3_bucket.{kind}"] = ("aws_s3_bucket." + old, bucket)
        if calls != inputs:
            return "Pass each environment its original bucket names as distinct module inputs."
        kinds = set(inputs["dev"])
        child = {
            r["name"]: r.get("bucket") for r in records if r["kind"] == "resource" and r["child"]
        }
        if child != {"aws_s3_bucket." + k: "var." + k for k in kinds}:
            return "Define each bucket once in the shared child and use its corresponding input."
    if {r["address"] for r in changes} != set(expected) or len(changes) != len(expected):
        return "Preserve every original bucket. Check the addresses; creates and destroys are not a refactor."
    for r in changes:
        old, bucket = expected[r["address"]]
        change = r["change"]
        if (
            r.get("previous_address") != old
            or change["actions"] != ["no-op"]
            or any(
                (change.get(side) or {}).get(key) != bucket
                for side in ("before", "after")
                for key in ("id", "bucket")
            )
        ):
            return (
                f"Keep {bucket} unchanged at {r['address']}; check the move and the plan actions."
            )
    return None


def check_plan(
    plan: dict, checks: list[dict], bindings=None, variables=None, seed=None
) -> list[str]:
    failures = []
    changes = plan.get("resource_changes", [])
    addresses = {r["address"] for r in changes}
    for values in (plan.get("planned_values", {}), plan.get("prior_state", {}).get("values", {})):
        addresses.update(r["address"] for r in module_resources(values.get("root_module", {})))
    # Terraform 1.9 can omit data instances already evaluated during planning.
    for data in (bindings or {}).get("scale", []):
        if data["kind"] == "data":
            base = "data.aws_iam_policy_document." + data["name"]
            addresses.update(
                f"{base}[{i}]" if "count" in data else base for i in range(data["instances"])
            )
    if max(len(changes), len(addresses)) > MAX_INSTANCES:
        return [f"A quest may plan at most {MAX_INSTANCES} resource and data instances."]
    for check in checks:
        if check["type"] in {"protected_bridge", "module_moves"}:
            error = production_error(
                plan, changes, bindings["state"], seed, check["type"] == "protected_bridge"
            )
            if error:
                failures.append(error)
        elif check["type"] == "seed_noop":
            address, bucket = seed_identity(seed)
            if not (
                len(changes) == 1
                and changes[0]["address"] == address
                and changes[0]["change"]["actions"] == ["no-op"]
                and all(
                    (changes[0]["change"].get(side) or {}).get(key) == bucket
                    for side in ("before", "after")
                    for key in ("id", "bucket")
                )
            ):
                failures.append(
                    f"Keep {address} ({bucket}) unchanged: the seeded plan must show no-op, not create, replace or destroy."
                )
            elif not any(
                r["kind"] == "resource" and r["name"] == address and r.get("bucket") == bucket
                for r in bindings["state"]
            ):
                failures.append(
                    f"Set bucket explicitly to {bucket}; do not rely on the saved name."
                )
        elif check["type"] == "plan_forbid_actions":
            for resource in changes:
                actions = resource["change"]["actions"]
                present = set(actions)
                if {"create", "delete"} <= present:
                    present.add("replace")
                blocked = sorted(present.intersection(check["actions"]))
                if blocked:
                    failures.append(
                        f"{resource['address']}: forbidden action {', '.join(blocked)}."
                    )
        elif check["type"] == "plan_resource":
            kind = check["resource_type"]
            resources = managed(changes, kind)
            if len(resources) != check["count"]:
                failures.append(f"Expected {check['count']} {kind}, found {len(resources)}.")
            for r in resources:
                change = r["change"]
                for attr, expected in check.get("attributes", {}).items():
                    if not matches(change["after"], {attr: expected}, change.get("after_unknown")):
                        failures.append(
                            f"{r['address']}: {attr} must be {expected!r} and known at plan time."
                        )
                for attr, ref in check.get("bindings", {}).items():
                    actual = (bindings or {}).get(r["address"], {}).get(attr, "")
                    if ref == "local.*":
                        if not actual.startswith("local.") or actual.count(".") != 1:
                            failures.append(
                                f"Set {attr} directly from your local map (local.<name>)."
                            )
                    else:
                        value = (variables or {}).get(ref[4:])
                        if (
                            actual != ref
                            or value is None
                            or not matches(
                                change["after"], {attr: value}, change.get("after_unknown")
                            )
                        ):
                            failures.append(
                                f"Set {attr} from {ref}, the name supplied by the quest."
                            )
        elif check["type"] == "plan_output":
            if error := output_error(plan, changes, check, bindings):
                failures.append(error)
        elif check["type"] == "module_output":
            if error := module_output_error(plan, changes, bindings["scale"], check):
                failures.append(error)
        elif check["type"] == "both_guards":
            guarded = {
                r["name"]
                for r in bindings["state"]
                if r.get("prevent_destroy") == "true" and not r.get("ignore_changes")
            }
            if guarded != {"aws_s3_bucket.anchor", "aws_s3_bucket.span"}:
                failures.append(
                    "Protect both anchor and span with prevent_destroy; do not mask drift."
                )
        elif check["type"] == "guild_roster":
            if error := guild_error(plan, changes, bindings["scale"], variables["guilds"]):
                failures.append(error)
        elif check["type"] == "bucket_module":
            if error := module_error(plan, changes, bindings["scale"], check):
                failures.append(error)
        elif error := wiring_error(plan, changes, bindings, check):
            failures.append(error)
    return failures
