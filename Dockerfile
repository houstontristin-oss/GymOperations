FROM node:24-bookworm-slim AS frontend-build

WORKDIR /build/frontend

COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

COPY frontend/ ./

RUN npm run build


FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GYMOPS_SYNC_DB_PATH=/app/data/synchronizations.sqlite3

WORKDIR /app

COPY pyproject.toml ./
COPY src/ ./src/
COPY mocks/ ./mocks/

RUN pip install --no-cache-dir -e .

COPY --from=frontend-build \
    /build/frontend/dist \
    /app/frontend/dist

RUN groupadd --gid 10001 gymops \
    && useradd --uid 10001 --gid 10001 --create-home gymops \
    && mkdir -p /app/data \
    && chown gymops:gymops /app/data

USER gymops

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)"

CMD ["python", "-m", "uvicorn", "gymops.api.production:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]