import re
from collections.abc import Collection
from functools import lru_cache
from pathlib import Path

from lark import Lark, Token, Tree
from lark.exceptions import LarkError

from .inputs import Rejected, check_files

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


def check_hcl(
    text: str,
    files: dict[str, str],
    allowed_resources: list[str],
    variables: Collection[str],
    resource_attributes: dict | None,
) -> dict:
    bindings = {}
    policy_calls = set()
    body = parser().parse(text).children[0]
    for item in body.children:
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

    for node in body.iter_subtrees():
        if node.data in {"heredoc_template", "heredoc_template_trim", "provider_function_call"}:
            raise Rejected(
                "Heredocs and provider-defined functions are not supported in this level."
            )
        if node.data == "string_part" and isinstance(node.children[0], Token):
            if "%{" in node.children[0] or node.children[0].type == "ESCAPED_INTERPOLATION":
                raise Rejected("Template directives and escaped interpolations are not supported.")
        if node.data == "function_call":
            check_call(node, files, id(node) in policy_calls)
    return bindings


def scan(
    files: dict[str, str],
    allowed_resources: list[str],
    variables: Collection[str] = (),
    resource_attributes: dict | None = None,
) -> dict:
    check_files(files)
    if any(AWS_KEY.search(text) for text in files.values()):
        raise Rejected("Remove the AWS credential-shaped string. The quest supplies its provider.")
    bindings = {}
    for name, text in files.items():
        if name.endswith(".tf"):
            try:
                bindings.update(
                    check_hcl(text, files, allowed_resources, variables, resource_attributes)
                )
            except Rejected as exc:
                raise Rejected(f"{name}: {exc}") from exc
            except (LarkError, RecursionError) as exc:
                raise Rejected(
                    f"{name}: invalid or excessively nested HCL: {str(exc)[:500]}"
                ) from exc
    return bindings
