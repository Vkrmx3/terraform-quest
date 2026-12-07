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
            resources = [
                r
                for r in changes
                if r["mode"] == "managed" and r["type"] == kind and r["change"]["after"] is not None
            ]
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
        else:
            raise ValueError(f"Unknown check type: {check['type']}")
    return failures
