import re
from collections.abc import Collection
from functools import lru_cache
from pathlib import Path

from lark import Lark, Token, Tree
from lark.exceptions import LarkError

from .inputs import MAX_GUILDS, MAX_INSTANCES, MODULE_DIR, Rejected, check_files

PURE_FUNCTIONS = {"format", "join", "lower", "replace", "trimspace", "upper"}
AWS_KEY = re.compile(
    r"(?<![A-Za-z0-9])(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Za-z0-9])"
    r"|(?<![A-Za-z0-9/+])[A-Za-z0-9/+=]{40}(?![A-Za-z0-9/+])"
)
SIGNPOST_ATTRIBUTES = {
    "variable": {"type", "default", "description", "sensitive"},
    "output": {"value", "description", "sensitive"},
    "resource": {"bucket", "tags"},
}


@lru_cache(maxsize=1)
def parser() -> Lark:
    # Compiled by setup from the pinned python-hcl2 grammar, never from a submission.
    with (Path(__file__).resolve().parents[1] / ".tools" / "hcl2.parser").open("rb") as file:
        return Lark.load(file)


def literal(node) -> str | None:
    if not isinstance(node, Tree):
        return None
    if node.data == "expr_term" and len(node.children) == 1:
        return literal(node.children[0])
    if node.data != "string":
        return None
    parts = []
    for part in node.children:
        value = part.children[0]
        if not isinstance(value, Token) or value.type != "STRING_CHARS":
            return None
        parts.append(str(value))
    return "".join(parts)


def check_call(call: Tree, files: dict[str, str], policy_json: bool) -> None:
    name = str(call.children[0].children[0])
    if name in PURE_FUNCTIONS or (policy_json and name == "jsonencode"):
        return
    if name not in {"file", "templatefile"}:
        raise Rejected(f"Function {name}() is not allowed in this level.")
    # Only the call's own first argument can authorize a read.
    args = next(
        (child for child in call.children if getattr(child, "data", "") == "arguments"), None
    )
    path = literal(args.children[0]) if args and args.children else None
    if path not in files:
        raise Rejected(f"{name}() needs a literal filename in this submission's workspace.")
    if name == "templatefile":
        remainder = re.sub(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}", "", files[path])
        if "${" in remainder or "%{" in remainder:
            raise Rejected("A workspace template may interpolate variable names only.")


def traversal(expr: Tree) -> str:
    """Return a plain HCL traversal, not references hidden inside another expression."""
    if expr.data == "identifier":
        return str(expr.children[0])
    if expr.data == "expr_term":
        terms = [
            c for c in expr.children if isinstance(c, Tree) and c.data != "new_line_or_comment"
        ]
        return traversal(terms[0]) if len(terms) == 1 else ""
    if expr.data == "get_attr_expr_term":
        base, attr = expr.children
        prefix = traversal(base)
        if prefix and attr.data == "get_attr":
            return prefix + "." + str(attr.children[-1].children[0])
    return ""


def term(expr):
    return expr.children[0] if expr.data == "expr_term" and len(expr.children) == 1 else expr


def calls(expr, name, argument):
    node = term(expr)
    if node.data != "function_call" or traversal(node.children[0]) != name:
        return False
    args = [
        v
        for v in node.children[-1].children
        if isinstance(v, Tree) and v.data != "new_line_or_comment"
    ]
    return (
        len(args) == 1
        and traversal(args[0]) == argument
        and not any(isinstance(v, Token) for v in node.children[-1].children)
    )


def parts(block):
    labels = [literal(n) for n in block.children[1:-1] if n.data != "new_line_or_comment"]
    return (
        traversal(block.children[0]),
        labels,
        [n for n in block.children[-1].children if n.data != "new_line_or_comment"],
    )


def state_blocks(body, policy, records):
    for block in body.children:
        if block.data == "new_line_or_comment":
            continue
        if block.data != "block":
            raise Rejected("Use only quest declarations.")
        kind, labels, fields = parts(block)
        name = ""
        if kind == "terraform" and policy == "backend" and not labels:
            if len(fields) != 1 or fields[0].data != "block":
                raise Rejected("terraform may contain only one S3 backend.")
            kind, labels, fields = parts(fields[0])
            if kind != "backend" or labels != ["s3"]:
                raise Rejected("Only a literal S3 backend is permitted.")
            allowed = {"bucket", "key", "region", "encrypt", "dynamodb_table"}
        elif kind == "import" and policy in {"archive", "archive_receipt"} and not labels:
            allowed = {"to", "id"}
        elif kind == "output" and policy == "archive_receipt" and labels == ["record_id"]:
            allowed = {"value"}
            name = labels[0]
        elif (
            kind == "resource"
            and policy != "backend"
            and len(labels) == 2
            and labels[0] == "aws_s3_bucket"
            and re.fullmatch(r"[a-z][a-z0-9_]*", labels[1] or "")
        ):
            allowed = {"bucket"}
            name = labels[0] + "." + labels[1]
        else:
            raise Rejected(f"The {kind} declaration is not allowed in this State quest.")
        if any(r["kind"] == kind for r in records):
            raise Rejected(f"Use at most one {kind} declaration in this State quest.")
        values = {}
        for field in fields:
            if field.data != "attribute":
                raise Rejected("Nested blocks are not allowed in the State declaration.")
            key, expr = traversal(field.children[0]), field.children[-1]
            if key not in allowed or key in values:
                raise Rejected(f"Unexpected or duplicate State attribute: {key}.")
            if kind == "output":
                value = traversal(expr)
                if value != "aws_s3_bucket.records.id":
                    raise Rejected("Set record_id directly from aws_s3_bucket.records.id.")
            elif key == "to":
                value = traversal(expr)
                if not re.fullmatch(r"aws_s3_bucket\.[a-z][a-z0-9_]*", value):
                    raise Rejected("Import to must be a direct bucket address.")
            elif key == "encrypt":
                value = traversal(expr)
                if value not in {"true", "false"}:
                    raise Rejected("encrypt must be a literal boolean.")
            else:
                value = literal(expr)
                if not re.fullmatch(r"[a-zA-Z0-9_./-]{1,160}", value or ""):
                    raise Rejected(f"{key} must be a plain literal quest value.")
            values[key] = value
        if kind == "output" and "value" not in values:
            raise Rejected("Set record_id directly from aws_s3_bucket.records.id.")
        records.append({"kind": kind, "name": name, "child": False, "instances": 1, **values})


def attributes(fields, permitted):
    values = {}
    for field in fields:
        if field.data != "attribute":
            raise Rejected("This quest does not allow that nested block.")
        name = traversal(field.children[0])
        if name not in permitted or name in values:
            raise Rejected(f"Unexpected or duplicate Production attribute: {name}.")
        values[name] = field.children[-1]
    return values


def name_list(expr, pattern, field):
    node = term(expr)
    if node.data != "tuple":
        raise Rejected(f"{field} requires a literal list of direct names.")
    names = [
        traversal(n) if isinstance(n, Tree) else ""
        for n in node.children
        if getattr(n, "data", "") != "new_line_or_comment"
    ]
    if any(not re.fullmatch(pattern, n) for n in names) or len(names) != len(set(names)):
        raise Rejected(f"{field} requires distinct direct names.")
    return names


def production_blocks(body, policy, child, records):
    ident = r"[a-z][a-z0-9_]*"
    address = rf"aws_s3_bucket\.{ident}"
    inputs = {"hall"} if policy == "hall" else {"records", "assets"}
    for block in body.children:
        if block.data == "new_line_or_comment":
            continue
        if block.data != "block":
            raise Rejected("Use only quest declarations.")
        kind, labels, fields = parts(block)
        if any(not re.fullmatch(ident, label or "") for label in labels):
            raise Rejected("Use literal resource, variable or module names.")
        name = labels[-1] if labels else ""
        row = {"kind": kind, "name": name, "instances": 1, "child": child}
        if kind == "resource" and len(labels) == 2 and labels[0] == "aws_s3_bucket":
            row["name"] = "aws_s3_bucket." + name
            nested = [f for f in fields if f.data == "block"]
            if nested:
                if (
                    policy != "bridge"
                    or len(nested) != 1
                    or parts(nested[0])[:2] != ("lifecycle", [])
                ):
                    raise Rejected("Only a single Bridge lifecycle block is allowed.")
                for key, expr in attributes(
                    parts(nested[0])[2],
                    {"prevent_destroy", "create_before_destroy", "ignore_changes"},
                ).items():
                    if key == "ignore_changes":
                        row[key] = name_list(expr, "bucket|tags", key)
                    else:
                        row[key] = traversal(expr)
                        if row[key] not in {"true", "false"}:
                            raise Rejected(f"{key} must be a literal boolean.")
            attrs = attributes(
                [f for f in fields if f.data != "block"],
                {"bucket", "depends_on"} if policy == "bridge" else {"bucket"},
            )
            if "depends_on" in attrs:
                row["depends_on"] = name_list(attrs["depends_on"], address, "depends_on")
            if "bucket" in attrs:
                value = literal(attrs["bucket"])
                if not re.fullmatch(r"[a-z0-9-]{1,63}", value or ""):
                    value = traversal(attrs["bucket"])
                    if not child or value not in {"var." + k for k in inputs}:
                        raise Rejected("Use a literal bucket name or a direct child input.")
                row["bucket"] = value
        elif policy != "bridge" and not child and kind == "module" and len(labels) == 1:
            attrs = attributes(fields, inputs | {"source"})
            if "source" not in attrs or literal(attrs.pop("source")) != "./" + MODULE_DIR:
                raise Rejected("Use the literal local source ./modules/bucket.")
            if sum(r["kind"] == kind for r in records) >= 2:
                raise Rejected("Use at most two root module calls.")
            row["inputs"] = {k: literal(expr) for k, expr in attrs.items()}
            if any(not re.fullmatch(r"[a-z0-9-]{1,63}", v or "") for v in row["inputs"].values()):
                raise Rejected("Module inputs must be literal quest bucket names.")
        elif (
            policy != "bridge"
            and child
            and kind == "variable"
            and labels == [name]
            and name in inputs
        ):
            attrs = attributes(fields, {"type"})
            if "type" not in attrs or traversal(attrs["type"]) != "string":
                raise Rejected("Declare a string input in the shared module.")
        elif policy != "bridge" and not child and kind == "moved" and not labels:
            attrs = attributes(fields, {"from", "to"})
            for key, pattern in (("from", address), ("to", rf"module\.{ident}\.{address}")):
                value = traversal(attrs[key]) if key in attrs else ""
                if not re.fullmatch(pattern, value):
                    raise Rejected(
                        "Move a direct root bucket address to a direct module bucket address."
                    )
                row[key] = value
            if sum(r["kind"] == kind for r in records) >= 2 * len(inputs):
                raise Rejected("Too many moved declarations for this fixture.")
        else:
            raise Rejected(f"The {kind} declaration is not allowed in this Production quest.")
        records.append(row)


def scale_blocks(body, policy, child, variables, records, allowed_calls):
    guilds = variables.get("guilds", {}) if policy == "guilds" else {}
    if policy == "guilds" and (not isinstance(guilds, dict) or not 1 <= len(guilds) <= MAX_GUILDS):
        raise Rejected("The quest must supply a bounded guild map.")
    for block in body.children:
        if block.data == "new_line_or_comment":
            continue
        if block.data != "block":
            raise Rejected("Use quest declarations at the top level.")
        kind = traversal(block.children[0])
        labels = [literal(n) or "" for n in block.children[1:-1] if n.data != "new_line_or_comment"]
        if not labels or not all(re.fullmatch(r"[a-z][a-z0-9_]*", label) for label in labels):
            raise Rejected(f"Use literal quest labels for {kind}.")
        name = labels[-1]
        content = block.children[-1]
        attributes = [a for a in content.children if a.data == "attribute"]
        attrs = {traversal(a.children[0]): a.children[-1] for a in attributes}
        if len(attrs) != len(attributes):
            raise Rejected("Declare each attribute only once.")
        nested = [n for n in content.children if n.data == "block"]
        record = {"kind": kind, "name": name, "child": child, "instances": 1}
        if kind == "resource" and labels[:-1] == ["aws_s3_bucket"] and (guilds or child):
            permitted = {"for_each", "bucket"} if guilds else {"bucket", "tags"}
        elif kind == "data":
            if not guilds or labels[:-1] != ["aws_iam_policy_document"]:
                raise Rejected(
                    "Only the Barracks aws_iam_policy_document data source is permitted."
                )
            permitted = {"count"}
            if len(nested) == 1:
                stmt = nested[0]
                if (
                    len(stmt.children) == 2
                    and traversal(stmt.children[0]) == "statement"
                    and all(
                        n.data == "new_line_or_comment"
                        or (
                            n.data == "attribute"
                            and traversal(n.children[0]) in {"actions", "effect", "resources"}
                        )
                        for n in stmt.children[-1].children
                    )
                ):
                    nested = []
        elif kind == "module":
            if child or guilds or len(labels) != 1:
                raise Rejected("Only two root module calls are allowed; no nested modules.")
            source = literal(attrs["source"]) if "source" in attrs else None
            if source != "./" + MODULE_DIR:
                raise Rejected(
                    "Module source must be the literal ./modules/bucket inside this submission."
                )
            permitted = {"source", "name", "guild"}
            if sum(r["kind"] == "module" for r in records) >= 2:
                raise Rejected("Use at most two root module calls.")
        elif (
            kind == "variable"
            and len(labels) == 1
            and ((guilds and name == "guilds") or (child and name in {"name", "guild"}))
        ):
            permitted = {"type", "description"}
            if "type" in attrs:
                expr = attrs["type"]
                if guilds and calls(expr, "map", "string"):
                    allowed_calls.add(id(term(expr)))
                elif guilds or traversal(expr) not in {"string", "bool", "number"}:
                    raise Rejected("Use map(string) for guilds or a primitive child input type.")
        elif kind == "output" and len(labels) == 1:
            permitted = {"value", "description"}
        else:
            raise Rejected(f"The {kind} declaration is not allowed here.")
        if nested:
            raise Rejected(
                f"Nested {traversal(nested[0].children[0])} blocks are not allowed here."
            )
        if set(attrs) - permitted:
            raise Rejected(
                f"{kind} attribute {min(set(attrs) - permitted)!r} is not needed for this quest."
            )
        for key, expr in attrs.items():
            record[key if key != "name" else "input_name"] = traversal(expr)
            if key == "description":
                record[key] = (literal(expr) or "").strip()
            if key == "for_each":
                if traversal(expr) != "var.guilds":
                    raise Rejected("for_each must use the quest's bounded var.guilds map directly.")
                record["instances"] = len(guilds)
            if key == "count":
                node = term(expr)
                digits = "".join(map(str, node.children))
                if calls(expr, "length", "var.guilds"):
                    record["instances"] = len(guilds)
                elif node.data == "int_lit" and re.fullmatch(r"[0-4]", digits):
                    record["instances"] = int(digits)
                else:
                    raise Rejected(
                        f"count must be a literal 0..{MAX_GUILDS} or length(var.guilds)."
                    )
            if key == "value" and term(expr).data == "full_splat_expr_term":
                base, splat = term(expr).children
                if len(splat.children) == 1 and splat.children[0].data == "get_attr":
                    record["value"] = (
                        traversal(base) + "[*]." + traversal(splat.children[0].children[-1])
                    )
        records.append(record)
    for node in body.iter_subtrees():
        if node.data in {"for_tuple_expr", "for_object_expr"}:
            raise Rejected("Comprehensions are not needed for this bounded quest.")
        if node.data == "function_call":
            if guilds and any(
                calls(node, function, "var.guilds") for function in ("length", "values")
            ):
                allowed_calls.add(id(node))
            if id(node) not in allowed_calls:
                raise Rejected(
                    f"Function {traversal(node.children[0])}() is not allowed in this level."
                )


def check_hcl(
    text: str,
    files: dict[str, str],
    allowed_resources: list[str],
    variables: Collection[str],
    resource_attributes: dict | None,
    policy,
    child,
    records,
) -> dict:
    bindings = {}
    policy_calls = set()
    body = parser().parse(text).children[0]
    scale_calls = set()
    if policy in {"archive", "archive_receipt", "backend", "drift"}:
        state_blocks(body, policy, records)
    elif policy in {"bridge", "hall", "monolith"}:
        production_blocks(body, policy, child, records)
    elif policy:
        scale_blocks(body, policy, child, variables, records, scale_calls)
    for item in [] if policy else body.children:
        if item.data == "new_line_or_comment":
            continue
        if item.data != "block":
            raise Rejected(
                "Only quest declarations are allowed at the top level."
                if variables
                else "Only resource declarations are allowed at the top level."
            )
        kind = str(item.children[0].children[0])
        labels = [child for child in item.children[1:-1] if child.data != "new_line_or_comment"]
        first = literal(labels[0]) if labels else None
        if kind in {"terraform", "provider"}:
            raise Rejected(
                f"Provider configuration ({first or kind}) is locked to the quest AWS provider."
            )
        if kind == "module":
            raise Rejected("No module sources are allowlisted for this level.")
        if kind == "data":
            raise Rejected(f"The {first or 'requested'} data source is not allowed in lite mode.")
        if kind == "resource":
            records.append({"kind": kind, "instances": 1, "child": False})
            if len(labels) != 2 or not literal(labels[1]) or first not in allowed_resources:
                raise Rejected(
                    f"Resource type {first!r} is not allowed; use {', '.join(allowed_resources)}."
                )
        elif not variables or kind not in {"variable", "locals", "output"}:
            raise Rejected(f"The {kind} block is not allowed in this level.")
        elif kind == "variable" and (len(labels) != 1 or first not in variables):
            raise Rejected(f"Declare only inputs supplied by this quest: {', '.join(variables)}.")
        elif (kind == "locals" and labels) or (
            kind == "output" and (len(labels) != 1 or not first)
        ):
            raise Rejected(f"Unexpected labels on the {kind} block.")
        for nested in item.children[-1].find_data("block"):
            block_type = str(nested.children[0].children[0])
            raise Rejected(f"Nested {block_type} blocks are not allowed in this level.")
        attrs = {}
        for attribute in item.children[-1].find_data("attribute"):
            name, expr = str(attribute.children[0].children[0]), attribute.children[-1]
            if kind == "resource" and name == "provider":
                raise Rejected("Resource provider selection is locked to the quest AWS provider.")
            if (
                kind == "resource"
                and name in {"count", "for_each"}
                and not variables
                and resource_attributes is None
            ):
                raise Rejected(f"Resource attribute {name!r} is not needed for this quest.")
            if kind == "resource" and resource_attributes is not None:
                if name not in resource_attributes.get(first, ()):
                    raise Rejected(f"{first} attribute {name!r} is not needed for this quest.")
                attrs[name] = traversal(expr)
                if (first, name) in {
                    ("aws_iam_role", "assume_role_policy"),
                    ("aws_iam_role_policy", "policy"),
                }:
                    policy_calls.update(id(call) for call in expr.find_data("function_call"))
            if variables:
                if kind in SIGNPOST_ATTRIBUTES and name not in SIGNPOST_ATTRIBUTES[kind]:
                    raise Rejected(f"{kind} attribute {name!r} is not needed for this quest.")
                if kind == "variable" and name == "type" and traversal(expr) != "string":
                    raise Rejected("Quest input variables must have string type.")
                attrs[name] = traversal(expr)
        if (variables or resource_attributes is not None) and kind == "resource":
            bindings[f"{first}.{literal(labels[1])}"] = attrs
        elif variables and kind == "output":
            bindings[f"output.{first}"] = attrs

    for node in body.iter_subtrees():
        if node.data in {"heredoc_template", "heredoc_template_trim", "provider_function_call"}:
            raise Rejected(
                "Heredocs and provider-defined functions are not supported in this level."
            )
        if node.data == "string_part" and isinstance(node.children[0], Token):
            if "%{" in node.children[0] or node.children[0].type == "ESCAPED_INTERPOLATION":
                raise Rejected("Template directives and escaped interpolations are not supported.")
        if node.data == "function_call" and id(node) not in scale_calls:
            check_call(node, files, id(node) in policy_calls)
    return bindings


def scan(
    files: dict[str, str],
    allowed_resources: list[str],
    variables: Collection[str] = (),
    resource_attributes: dict | None = None,
    policy=None,
    caller=None,
) -> dict:
    modules = policy in {"module", "locked_module", "hall", "monolith"}
    check_files(files, modules)
    if policy == "locked_module":
        if not caller or any(not name.startswith(MODULE_DIR + "/") for name in files):
            raise Rejected("The callers are read-only. Submit only files in modules/bucket.")
        files = {"main.tf": caller, **files}
    if any(AWS_KEY.search(text) for text in files.values()):
        raise Rejected("Remove the AWS credential-shaped string. The quest supplies its provider.")
    bindings = {}
    records = []
    for name, text in files.items():
        if name.endswith(".tf"):
            try:
                bindings.update(
                    check_hcl(
                        text,
                        files,
                        allowed_resources,
                        variables,
                        resource_attributes,
                        policy,
                        "/" in name,
                        records,
                    )
                )
            except Rejected as exc:
                raise Rejected(f"{name}: {exc}") from exc
            except (LarkError, RecursionError) as exc:
                raise Rejected(
                    f"{name}: invalid or excessively nested HCL: {str(exc)[:500]}"
                ) from exc
    call_count = sum(r["kind"] == "module" for r in records)
    if call_count and not any(n.startswith(MODULE_DIR + "/") and n.endswith(".tf") for n in files):
        raise Rejected("Supply the local modules/bucket Terraform files.")
    total = sum(
        r["instances"] * (call_count if r["child"] else 1)
        for r in records
        if r["kind"] in {"resource", "data"}
    )
    if total > MAX_INSTANCES:
        raise Rejected(f"A quest may plan at most {MAX_INSTANCES} resource and data instances.")
    if policy == "bridge":
        names = {r["name"] for r in records}
        for r in records:
            if set(r.get("depends_on", [])) - (names - {r["name"]}):
                raise Rejected("depends_on must refer to other declared resources in this quest.")
    if policy in {"archive", "archive_receipt", "backend", "drift", "bridge", "hall", "monolith"}:
        bindings["state"] = records
    elif policy:
        bindings["scale"] = records
    return bindings
