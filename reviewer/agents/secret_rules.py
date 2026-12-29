"""Rule-based checks that run alongside the model and give the same result every time."""

import ast
import re
from collections.abc import Iterator

from reviewer.loader import CodeFile
from reviewer.models import AgentName, Confidence, Finding, Severity

# The name must end with one of these words, so `token_url` and `password_field` do not match.
SECRET_NAME = re.compile(r"(password|passwd|pwd|secret|secret_key|token|api_?key|access_key|private_key)$", re.I)
# Whitespace usually means a message such as "Invalid password" rather than a secret.
SECRET_VALUE = re.compile(r"\S{4,}")


def _name_of(node: ast.expr | None) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        node = node.slice
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _named_values(node: ast.AST) -> list[tuple[str | None, ast.expr | None]]:
    if isinstance(node, ast.Assign):
        return [(_name_of(target), node.value) for target in node.targets]
    if isinstance(node, ast.AnnAssign):
        return [(_name_of(node.target), node.value)]
    if isinstance(node, ast.keyword):
        return [(node.arg, node.value)]
    if isinstance(node, ast.Dict):
        return [(_name_of(key), value) for key, value in zip(node.keys, node.values)]
    if isinstance(node, ast.arguments):
        positional = node.posonlyargs + node.args
        with_defaults = positional[len(positional) - len(node.defaults) :]
        pairs = [*zip(with_defaults, node.defaults), *zip(node.kwonlyargs, node.kw_defaults)]
        return [(arg.arg, default) for arg, default in pairs]
    return []


def _secrets(content: str) -> Iterator[tuple[str, ast.Constant]]:
    """Raise SyntaxError if the code cannot be parsed."""
    for node in ast.walk(ast.parse(content)):
        for name, value in _named_values(node):
            if (
                name
                and SECRET_NAME.search(name)
                and isinstance(value, ast.Constant)
                and isinstance(value.value, str)
                and SECRET_VALUE.fullmatch(value.value)
            ):
                yield name, value


def secret_values(content: str) -> set[str]:
    """The secret text found in a file, so that reports can hide it."""
    try:
        return {value.value for _, value in _secrets(content)}
    except SyntaxError:
        return set()


def find_hardcoded_secrets(file: CodeFile) -> list[Finding]:
    """Raise SyntaxError if the file cannot be parsed."""
    changed = set(file.changed_lines)
    findings = []
    for name, value in _secrets(file.content):
        lines = [n for n in range(value.lineno, value.end_lineno + 1) if n in changed]
        if lines:
            findings.append(
                Finding(
                    agent=AgentName.SECURITY,
                    file=file.path,
                    line=lines[0],
                    severity=Severity.CRITICAL,
                    confidence=Confidence.MEDIUM,
                    problem=f"Hardcoded secret in `{name}`.",
                    evidence=f'{name} = "****"',
                    fix="Load it from an environment variable or secret manager, and replace the exposed value.",
                    rule_based=True,
                )
            )
    return sorted(findings, key=lambda finding: finding.line)
