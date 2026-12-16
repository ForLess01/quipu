"""Layering rules from docs/14_ARQUITECTURA_SISTEMA_APP.md (lines 71-76).

`app.ml` and `app.mlops` are pure domain/science layers: they must not depend on
HTTP frameworks, HTTP clients, databases, or the outer `app` layers.
"""

import ast
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[1] / "app"

REQUIRED_PACKAGES = ("api", "services", "ml", "mlops", "connectors", "db")

FORBIDDEN_IN_PURE_LAYERS = (
    "fastapi",
    "starlette",
    "httpx",
    "requests",
    "sqlite3",
    "psycopg",
    "app.api",
    "app.services",
    "app.connectors",
    "app.db",
)


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules.add(node.module)
    return modules


@pytest.mark.parametrize("package", REQUIRED_PACKAGES)
def test_layer_package_exists(package: str) -> None:
    assert (APP_DIR / package / "__init__.py").is_file()


@pytest.mark.parametrize("layer", ("ml", "mlops"))
def test_pure_layers_have_no_http_or_db_imports(layer: str) -> None:
    offending: list[str] = []
    for source in sorted((APP_DIR / layer).rglob("*.py")):
        for module in _imported_modules(source):
            if any(module == bad or module.startswith(bad + ".") for bad in FORBIDDEN_IN_PURE_LAYERS):
                offending.append(f"{source.relative_to(APP_DIR)} imports {module}")
    assert offending == []


def test_app_factory_builds_fastapi_app() -> None:
    from app.main import create_app

    app = create_app()
    assert app.title == "Quipu API"
