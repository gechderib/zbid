# syntax=docker/dockerfile:1.7

FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmagic1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

FROM base AS builder
WORKDIR /build
RUN pip install --no-cache-dir hatch pip-tools
COPY pyproject.toml ./
RUN pip install --no-cache-dir uv \
    && uv pip compile pyproject.toml -o requirements.txt --no-header \
    && uv pip install --system --no-cache-dir -r requirements.txt

FROM base AS runtime
RUN groupadd --gid 1000 zbid && useradd --uid 1000 --gid zbid --shell /bin/bash --create-home zbid
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY --chown=zbid:zbid . .
USER zbid
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/healthz || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
