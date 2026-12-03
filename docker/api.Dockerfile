# syntax=docker/dockerfile:1.7
# Imagem da API do Bula Clara (docs/docker.md, "Imagem da API").
# Alvos: dev (compose.yaml, código montado) e producao (dados e modelos dentro, Tarefa 14).
FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-por libgomp1 \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY docker/requirements-producao.lock /tmp/requirements-producao.lock
RUN pip install --require-hashes --no-deps \
      --extra-index-url https://download.pytorch.org/whl/cpu \
      -r /tmp/requirements-producao.lock

FROM base AS dev
COPY docker/requirements-dev.lock /tmp/requirements-dev.lock
RUN pip install --require-hashes --no-deps \
      --extra-index-url https://download.pytorch.org/whl/cpu \
      -r /tmp/requirements-dev.lock
COPY docker/preparar.sh /usr/local/bin/preparar
# PYTHONPATH para o `pytest -q` achar o pacote bula_clara (o CI usa python -m pytest).
ENV PYTHONPATH=/app \
    HF_HOME=/cache/hf \
    HF_HUB_DISABLE_TELEMETRY=1 \
    ANONYMIZED_TELEMETRY=False
CMD ["uvicorn", "bula_clara.api:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
