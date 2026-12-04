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


def check_plan(plan: dict, checks: list[dict]) -> list[str]:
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
        else:
            raise ValueError(f"Unknown check type: {check['type']}")
    return failures
