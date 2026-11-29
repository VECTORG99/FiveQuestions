# API de ViajaTú: imagen de producción con las dependencias de uv.lock y sin herramientas de desarrollo.
FROM ghcr.io/astral-sh/uv:0.13.4 AS uv

FROM docker.io/library/python:3.12-slim AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable

FROM docker.io/library/python:3.12-slim
RUN useradd --system --uid 10001 --home-dir /app viajatu
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY alembic.ini ./
COPY migrations ./migrations
# La semilla de ejemplo, para cargarla con `viajatu-catalogo` en entornos de prueba (#36).
COPY datos ./datos
ENV PATH="/app/.venv/bin:${PATH}" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER viajatu
EXPOSE 8000
# Aplica las migraciones pendientes y levanta la API.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn --factory viajatu.main:create_app --host 0.0.0.0 --port 8000 --no-access-log --proxy-headers"]
