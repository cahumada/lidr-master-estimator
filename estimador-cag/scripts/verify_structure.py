"""Validación automática: estructura de carpetas y carga de la app FastAPI."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_RELATIVE_PATHS = [
    "app/__init__.py",
    "app/main.py",
    "app/config.py",
    "app/context/__init__.py",
    "app/context/examples.py",
    "app/routers/__init__.py",
    "app/routers/estimations.py",
    "app/services/__init__.py",
    "app/services/llm_service.py",
    "pyproject.toml",
    ".env.example",
    ".gitignore",
    "README.md",
    "streamlit_app.py",
]


def main() -> int:
    missing = [p for p in REQUIRED_RELATIVE_PATHS if not (ROOT / p).is_file()]
    if missing:
        print("Faltan archivos o rutas incorrectas:", file=sys.stderr)
        for m in missing:
            print(f"  - {m}", file=sys.stderr)
        return 1

    sys.path.insert(0, str(ROOT))

    from app.main import app  # noqa: E402

    assert app.title == "Estimador CAG"
    print("Estructura OK y app.main:app importa correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
