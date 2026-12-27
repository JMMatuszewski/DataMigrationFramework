FROM python:3.13-slim-bookworm AS base
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PATH="/app/.venv/bin:$PATH"

FROM base AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /bin/uv
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock LICENSE ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev --no-install-project
COPY src src
# Editable installation preserves the application's repository-relative resource paths.
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev

FROM base
RUN useradd --create-home --uid 10001 desk && mkdir data reports keys runtime && chown desk data reports keys runtime
COPY --from=build /app /app
COPY alembic.ini .
COPY migrations migrations
COPY configs configs
COPY tests/bdd/features tests/bdd/features
COPY scripts scripts
USER desk
CMD ["python","scripts/demo.py","serve"]
