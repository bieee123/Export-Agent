from __future__ import annotations

import ast
import sys
from pathlib import Path

from app.config.limits import (
    MAX_COMPLEXITY,
    MAX_COMPONENT_LINES,
    MAX_FILE_LINES,
    MAX_FUNCTION_LINES,
    MAX_HOOK_LINES,
    MAX_NESTING,
    MAX_PARAMS,
    MAX_ROUTER_LINES,
)

FORBIDDEN = {
    "api": (".repo",),
    "domain": ("sqlalchemy", "fastapi", "httpx", ".repo", ".service", ".api"),
    "repo": ("fastapi", ".api", ".service"),
}
CONTROL_NODES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try)
BRANCH_NODES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp)


def _layer(relative: Path) -> str | None:
    parts = relative.parts
    if "modules" not in parts:
        return None
    index = parts.index("modules")
    if index + 2 >= len(parts):
        return None
    layer = parts[index + 2]
    return layer if layer in FORBIDDEN else None


def _nesting(node: ast.AST, depth: int = 0) -> int:
    deepest = depth
    for child in ast.iter_child_nodes(node):
        next_depth = depth + 1 if isinstance(child, CONTROL_NODES) else depth
        deepest = max(deepest, _nesting(child, next_depth))
    return deepest


def _complexity(node: ast.AST) -> int:
    score = 1
    for child in ast.walk(node):
        if isinstance(child, BRANCH_NODES):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += len(child.values) - 1
        elif isinstance(child, ast.comprehension):
            score += 1
    return score


def _function_errors(path: Path, node: ast.AST) -> list[str]:
    errors: list[str] = []
    length = (node.end_lineno or node.lineno) - node.lineno + 1
    if length > MAX_FUNCTION_LINES:
        errors.append(
            f"{path}:{node.lineno} function {node.name} {length} lines > {MAX_FUNCTION_LINES}"
        )
    positional = node.args.posonlyargs + node.args.args
    required = (
        positional[: len(positional) - len(node.args.defaults)]
        if node.args.defaults
        else positional
    )
    if len(required) > MAX_PARAMS:
        errors.append(
            f"{path}:{node.lineno} function {node.name} "
            f"has {len(required)} required positional params"
        )
    nesting = _nesting(node)
    if nesting > MAX_NESTING:
        errors.append(
            f"{path}:{node.lineno} function {node.name} nesting {nesting} > {MAX_NESTING}"
        )
    complexity = _complexity(node)
    if complexity > MAX_COMPLEXITY:
        errors.append(
            f"{path}:{node.lineno} function {node.name} complexity {complexity} > {MAX_COMPLEXITY}"
        )
    return errors


def check_source(path: Path, source: str) -> list[str]:
    errors: list[str] = []
    lines = source.splitlines()
    if len(lines) > MAX_FILE_LINES:
        errors.append(f"{path}: {len(lines)} lines > {MAX_FILE_LINES}")
    if path.name.endswith("router.py") and len(lines) > MAX_ROUTER_LINES:
        errors.append(f"{path}: router {len(lines)} lines > {MAX_ROUTER_LINES}")
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        errors.append(f"{path}: syntax error: {exc}")
        return errors
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            errors.extend(_function_errors(path, node))
    layer = _layer(path)
    if layer is None:
        return errors
    for node in ast.walk(tree):
        modules: list[str] = []
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules = [node.module]
        for module in modules:
            if any(token in module for token in FORBIDDEN[layer]):
                errors.append(f"{path}:{node.lineno} {layer} cannot import {module}")
    return errors


def check_tree(root: Path) -> list[str]:
    errors: list[str] = []
    for path in sorted(root.rglob("*.py")):
        if "alembic" in path.parts or "__pycache__" in path.parts:
            continue
        errors.extend(check_source(path, path.read_text(encoding="utf-8")))
    return errors


def check_frontend(root: Path) -> list[str]:
    errors: list[str] = []
    for path in sorted(root.rglob("*")):
        if path.suffix not in {".ts", ".tsx"} or not path.is_file():
            continue
        relative = path.relative_to(root)
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if "components" in relative.parts and lines > MAX_COMPONENT_LINES:
            errors.append(f"{path}: component {lines} lines > {MAX_COMPONENT_LINES}")
        if "hooks" in relative.parts or path.name.startswith("use"):
            if lines > MAX_HOOK_LINES:
                errors.append(f"{path}: hook {lines} lines > {MAX_HOOK_LINES}")
    return errors


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    errors = check_tree(root / "src")
    errors.extend(check_frontend(root.parent / "frontend" / "src"))
    for error in errors:
        print(error)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
