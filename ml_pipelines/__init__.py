"""Offline ML pipelines (docs/06:196-215). The backend is not an installed package, so importing
this package puts `<repo>/backend` at the front of `sys.path`."""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
