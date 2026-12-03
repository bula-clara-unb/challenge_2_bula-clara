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

# Bulas do git → chunks, manifesto e índice; modelos de embeddings e do Whisper baixados para dentro da imagem.
# O pipeline grava o chunks.jsonl e o manifesto com 0600 (root); o chmod deixa a leitura para o usuário app.
# Nada da ANVISA: sem --csv-anvisa e sem o CSV na pasta, o pipeline não mexe no catálogo.
FROM base AS dados
ENV BULA_DADOS=/opt/dados \
    HF_HOME=/opt/modelos \
    HF_HUB_DISABLE_TELEMETRY=1 \
    ANONYMIZED_TELEMETRY=False \
    BULA_RECUPERADOR=chroma
COPY bula_clara/ bula_clara/
COPY data/bulas/ /opt/dados/bulas/
RUN python -m bula_clara.pipeline_ingestao --falhar-em-quarentena \
 && python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')" \
 && test -d /opt/dados/indice \
 && chmod -R a+rX /opt/dados /opt/modelos

FROM base AS producao
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
COPY bula_clara/ bula_clara/
COPY --from=dados /opt/dados /opt/dados
COPY --from=dados /opt/modelos /opt/modelos
COPY docker/iniciar-api.sh /usr/local/bin/iniciar-api
ENV BULA_DADOS=/opt/dados \
    BULA_INDICE=/tmp/indice \
    BULA_RECUPERADOR=chroma \
    BULA_LLM=ollama \
    OLLAMA_URL=http://ollama:11434 \
    OLLAMA_MODELO=bula-clara \
    BULA_AQUECER=1 \
    BULA_FALAR=0 \
    HF_HOME=/opt/modelos \
    HF_HUB_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    TRANSFORMERS_OFFLINE=1 \
    ANONYMIZED_TELEMETRY=False
USER app
EXPOSE 8000
CMD ["/usr/local/bin/iniciar-api"]
