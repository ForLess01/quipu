"""T-10 / S10 — static invariants of `backend/Dockerfile` (never built: user rule)."""

import re

import pytest

from app.settings import REPO_ROOT

DOCKERFILE = REPO_ROOT / "backend" / "Dockerfile"
DOCKERIGNORE = REPO_ROOT / ".dockerignore"


def _instructions() -> list[tuple[str, str]]:
    """Logical instructions (line continuations joined, comments dropped)."""
    out: list[tuple[str, str]] = []
    buffer = ""
    for raw in DOCKERFILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not buffer and (not line or line.startswith("#")):
            continue
        buffer = f"{buffer} {line}".strip() if buffer else line
        if buffer.endswith("\\"):
            buffer = buffer[:-1].rstrip()
            continue
        keyword, _, rest = buffer.partition(" ")
        out.append((keyword.upper(), rest.strip()))
        buffer = ""
    return out


def _stage_instructions(index: int) -> list[tuple[str, str]]:
    stages: list[list[tuple[str, str]]] = []
    for keyword, rest in _instructions():
        if keyword == "FROM":
            stages.append([])
        if stages:
            stages[-1].append((keyword, rest))
    return stages[index]


def test_dockerfile_has_documented_header_and_two_named_stages() -> None:
    text = DOCKERFILE.read_text(encoding="utf-8")
    assert text.lstrip().startswith("#")
    assert "build context" in text.split("FROM", 1)[0].lower()
    froms = [rest for kw, rest in _instructions() if kw == "FROM"]
    assert len(froms) == 2
    assert re.search(r"\bAS builder\b", froms[0], re.IGNORECASE)
    assert re.search(r"\bAS runtime\b", froms[1], re.IGNORECASE)


def test_both_stages_are_pinned_to_linux_amd64_python_311_slim() -> None:
    """docs/16:20 runtime is Python 3.11; builder and runtime must match or the venv breaks."""
    froms = [rest for kw, rest in _instructions() if kw == "FROM"]
    for rest in froms:
        assert "--platform=linux/amd64" in rest
    assert "python:3.11-slim" in froms[0]
    assert "python:3.11-slim" in froms[1]
    assert "ghcr.io/astral-sh/uv" in " ".join(rest for kw, rest in _stage_instructions(0))


def test_builder_installs_locked_runtime_dependencies_only() -> None:
    runs = " ".join(rest for kw, rest in _stage_instructions(0) if kw == "RUN")
    assert "uv sync" in runs
    assert "--frozen" in runs
    assert "--no-dev" in runs
    copies = " ".join(rest for kw, rest in _stage_instructions(0) if kw == "COPY")
    assert "backend/pyproject.toml" in copies and "backend/uv.lock" in copies


def test_runtime_runs_as_non_root_user() -> None:
    runtime = _stage_instructions(1)
    users = [rest for kw, rest in runtime if kw == "USER"]
    assert users, "runtime stage must set USER"
    assert users[-1].split(":")[0] not in {"root", "0"}
    assert [kw for kw, _ in runtime].index("USER") < [kw for kw, _ in runtime].index("CMD")


def test_runtime_copies_only_app_venv_and_required_data() -> None:
    copies = [rest for kw, rest in _stage_instructions(1) if kw == "COPY"]
    joined = " ".join(copies)
    assert "--from=builder" in joined
    assert "--chown=root:root data/snapshots /srv/data/snapshots" in copies
    for needed in ("backend/app", "data/feature_store", "data/raw/wikispeedia"):
        assert needed in joined
    for forbidden in ("backend/tests", "odd", "docs", "frontend", "data/raw/scifact", "data/cache"):
        assert not re.search(rf"(^|\s){re.escape(forbidden)}(/|\s|$)", joined), forbidden


def test_no_secret_or_env_file_is_copied() -> None:
    for kw, rest in _instructions():
        if kw in {"COPY", "ADD"}:
            assert not re.search(r"\.env|\.pem|\.key|secrets|credentials", rest), rest
        assert kw != "ADD" or not rest.startswith(("http://", "https://"))
    envs = " ".join(rest for kw, rest in _instructions() if kw in {"ENV", "ARG"})
    assert not re.search(r"ADMIN_KEY|PASSWORD|SECRET|TOKEN", envs, re.IGNORECASE)


def test_runtime_environment_healthcheck_and_command() -> None:
    runtime = _stage_instructions(1)
    env = " ".join(rest for kw, rest in runtime if kw == "ENV")
    assert "QUIPU_ENV=prod" in env
    assert "QUIPU_DATA_DIR=/srv/data" in env
    assert "QUIPU_DB_PATH=/srv/var/quipu.sqlite3" in env
    health = [rest for kw, rest in runtime if kw == "HEALTHCHECK"]
    assert health and "/api/health" in health[0]
    cmd = [rest for kw, rest in runtime if kw == "CMD"]
    assert cmd
    for token in ("uvicorn", "app.main:app", "0.0.0.0", "8000"):
        assert token in cmd[0]
    assert any(kw == "EXPOSE" and rest.strip() == "8000" for kw, rest in runtime)


def test_dockerignore_excludes_secrets_caches_and_agent_state() -> None:
    entries = {
        line.strip().lstrip("/").rstrip("/")
        for line in DOCKERIGNORE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }
    required = {
        ".git", ".venv", "graphify-out", ".atl", ".engram", ".claude", ".env*", "*.pem", "*.key",
        "odd", "try", "data/cache", "frontend/node_modules",
    }  # fmt: skip
    missing = {r for r in required if r not in entries and not any(e.endswith(r) for e in entries)}
    assert not missing, missing
    assert any("__pycache__" in e for e in entries)
    assert any(".pytest_cache" in e for e in entries) and any(".ruff_cache" in e for e in entries)


SUPABASE_CA = REPO_ROOT / "backend" / "certs" / "supabase-prod-ca-2021.crt"
# SHA-256 of the DER "Supabase Root 2021 CA", matched on 2026-12-16 between Supabase's HTTPS
# download and the root served by aws-0-sa-east-1.pooler.supabase.com.
SUPABASE_CA_SHA256 = "807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa"


def test_bundled_supabase_root_ca_matches_the_pinned_fingerprint() -> None:
    """verify-full needs Supabase's private root; only the pinned public CA may ship."""
    import hashlib
    import ssl

    pem = SUPABASE_CA.read_text(encoding="ascii")
    assert pem.count("BEGIN CERTIFICATE") == 1
    assert "PRIVATE KEY" not in pem
    assert hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest() == SUPABASE_CA_SHA256


def test_runtime_ships_the_supabase_root_ca_for_verified_tls() -> None:
    copies = [rest for kw, rest in _stage_instructions(1) if kw == "COPY"]
    expected = (
        "--chown=root:root backend/certs/supabase-prod-ca-2021.crt /srv/certs/supabase-prod-ca-2021.crt"
    )
    assert expected in copies


@pytest.mark.parametrize("path", ["backend/pyproject.toml", "backend/uv.lock", "backend/app/main.py"])
def test_dockerfile_inputs_exist(path: str) -> None:
    assert (REPO_ROOT / path).is_file()
