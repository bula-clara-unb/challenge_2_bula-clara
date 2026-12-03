# syntax=docker/dockerfile:1.7
# Ollama com o modelo "bula-clara" dentro (docs/docker.md, "Imagem do Ollama").
# MODELO=base (padrão) ou MODELO=lora com GGUF_URL e GGUF_SHA256 da Release.

FROM curlimages/curl:8.11.1@sha256:c1fe1679c34d9784c1b0d1e5f62ac0a79fca01fb6377cdd33e90473c6f9f9a69 AS gguf
ARG GGUF_URL=""
ARG GGUF_SHA256=""
RUN mkdir -p /tmp/gguf \
 && if [ -n "$GGUF_URL" ]; then \
      curl -fsSL "$GGUF_URL" -o /tmp/gguf/modelo.gguf \
      && echo "$GGUF_SHA256  /tmp/gguf/modelo.gguf" | sha256sum -c -; \
    fi

FROM ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4 AS modelo
ARG MODELO=base
ENV OLLAMA_MODELS=/modelos MODELO=${MODELO}
COPY --from=gguf /tmp/gguf /tmp/gguf
COPY docker/Modelfile.parametros /tmp/Modelfile.parametros
COPY docker/criar-modelo.sh /tmp/criar-modelo.sh
RUN sh /tmp/criar-modelo.sh

FROM ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4
COPY --from=modelo /modelos /modelos
# Sem volume em /modelos (o compose não monta nada aqui): o modelo é o da imagem. HOME no /tmp porque o Ollama
# grava uma chave ao iniciar e o container é só leitura. Sem prune, que tentaria apagar arquivos do /modelos.
ENV OLLAMA_MODELS=/modelos \
    OLLAMA_HOST=0.0.0.0:11434 \
    OLLAMA_KEEP_ALIVE=-1 \
    OLLAMA_NUM_PARALLEL=1 \
    OLLAMA_MAX_LOADED_MODELS=1 \
    OLLAMA_NOPRUNE=1 \
    HOME=/tmp/casa
USER 10001
