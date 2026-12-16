"""Pipeline test support: `ml_pipelines/` lives at the repo root, outside the backend package."""

import shutil
import sys
from pathlib import Path

import pytest

from app.settings import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

FEATURE_STORE = REPO_ROOT / "data" / "feature_store"


@pytest.fixture
def store_copy(tmp_path: Path) -> Path:
    """A throwaway copy of the committed feature store (the real one is never written)."""
    target = tmp_path / "feature_store"
    shutil.copytree(FEATURE_STORE, target)
    return target
