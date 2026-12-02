from __future__ import annotations

from pathlib import Path

from scripts.check_limits import check_frontend, check_source, check_tree


def test_file_line_limit():
    errors = check_source(Path("modules/x/domain/big.py"), "x = 1\n" * 251)
    assert any("lines > 250" in error for error in errors)


def test_function_line_limit():
    body = "\n".join(f"    x{i} = {i}" for i in range(45))
    source = f"def too_long():\n{body}\n"
    errors = check_source(Path("modules/x/domain/f.py"), source)
    assert any("function too_long" in error for error in errors)


def test_required_positional_params():
    source = "def many(a, b, c, d, e, f):\n    return a\n"
    errors = check_source(Path("modules/x/domain/f.py"), source)
    assert any("required positional params" in error for error in errors)


def test_nesting_limit():
    source = (
        "def deep(a):\n"
        "    if a:\n"
        "        if a:\n"
        "            if a:\n"
        "                if a:\n"
        "                    return 1\n"
    )
    errors = check_source(Path("modules/x/domain/f.py"), source)
    assert any("nesting" in error for error in errors)


def test_complexity_limit():
    body = "\n".join(f"    if x == {i}:\n        return {i}" for i in range(11))
    source = f"def complex(x):\n{body}\n    return -1\n"
    errors = check_source(Path("modules/x/domain/f.py"), source)
    assert any("complexity" in error for error in errors)


def test_router_line_limit():
    source = "# x\n" * 151
    errors = check_source(Path("modules/x/api/router.py"), source)
    assert any("router 151 lines" in error for error in errors)


def test_api_cannot_import_repo():
    source = "from app.modules.x.repo import thing\n"
    errors = check_source(Path("modules/x/api/router.py"), source)
    assert any("api cannot import" in error for error in errors)


def test_domain_cannot_import_sqlalchemy():
    source = "import sqlalchemy\n"
    errors = check_source(Path("modules/x/domain/f.py"), source)
    assert any("domain cannot import" in error for error in errors)


def test_frontend_limits(tmp_path):
    component = tmp_path / "components" / "Big.tsx"
    component.parent.mkdir()
    component.write_text("x\n" * 151, encoding="utf-8")
    hook = tmp_path / "hooks" / "useBig.ts"
    hook.parent.mkdir()
    hook.write_text("x\n" * 81, encoding="utf-8")
    errors = check_frontend(tmp_path)
    assert any("component 151 lines" in error for error in errors)
    assert any("hook 81 lines" in error for error in errors)


def test_current_source_respects_limits():
    root = Path(__file__).resolve().parents[1] / "src"
    frontend = Path(__file__).resolve().parents[2] / "frontend" / "src"
    assert check_tree(root) == []
    assert check_frontend(frontend) == []
