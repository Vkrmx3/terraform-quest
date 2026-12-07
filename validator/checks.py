import ipaddress
import json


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


def output_error(plan, changes, check):
    name, attr = check["name"], check["attribute"]
    output = plan.get("output_changes", {}).get(name)
    if not output:
        return f"Add output {name!r} for the bucket name."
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
        if (
            value is not None
            and "after" in output
            and f"{r['address']}.{attr}" in refs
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


def check_plan(plan: dict, checks: list[dict], bindings=None, variables=None) -> list[str]:
    failures = []
    changes = plan.get("resource_changes", [])
    for check in checks:
        if check["type"] == "plan_forbid_actions":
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
            if error := output_error(plan, changes, check):
                failures.append(error)
        elif error := wiring_error(plan, changes, bindings, check):
            failures.append(error)
    return failures
