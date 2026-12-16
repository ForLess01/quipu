# syntax=docker/dockerfile:1
#
# Quipu backend image (linux/amd64, multi-stage).
#
# Build context = REPOSITORY ROOT (the image needs data/ next to backend/):
#   docker build --platform linux/amd64 -f backend/Dockerfile -t ghcr.io/forless01/quipu-backend .
#
# builder : python:3.11-slim + uv, `uv sync --frozen --no-dev` from backend/pyproject.toml + backend/uv.lock.
# runtime : python:3.11-slim, non-root user, the venv, backend/app, data/feature_store,
#           data/snapshots, data/raw/wikispeedia (route model) and the public Supabase root CA
#           (/srv/certs, referenced by sslrootcert in QUIPU_DATABASE_URL). No tests, docs, caches,
#           .env or keys.
# Secrets (QUIPU_ADMIN_KEY, ...) are injected at run time by the platform, never baked in.
# .dockerignore at the repo root keeps the context free of secrets and local agent state.

FROM --platform=linux/amd64 python:3.11-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /build
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

FROM --platform=linux/amd64 python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    QUIPU_ENV=prod \
    QUIPU_DATA_DIR=/srv/data \
    QUIPU_DB_PATH=/srv/var/quipu.sqlite3

RUN groupadd --system --gid 10001 quipu \
    && useradd --system --uid 10001 --gid quipu --no-create-home --shell /usr/sbin/nologin quipu \
    && mkdir -p /srv/var /srv/data \
    && chown -R quipu:quipu /srv/var

COPY --from=builder /opt/venv /opt/venv
COPY --chown=root:root backend/app /srv/backend/app
COPY --chown=root:root data/feature_store /srv/data/feature_store
COPY --chown=root:root data/raw/wikispeedia /srv/data/raw/wikispeedia
COPY --chown=root:root data/snapshots /srv/data/snapshots
# Public Supabase root CA for sslmode=verify-full (pinned in tests/pipelines/test_dockerfile.py).
COPY --chown=root:root backend/certs/supabase-prod-ca-2021.crt /srv/certs/supabase-prod-ca-2021.crt

WORKDIR /srv/backend
USER quipu
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
