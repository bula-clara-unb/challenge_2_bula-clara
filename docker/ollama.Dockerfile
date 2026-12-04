# syntax=docker/dockerfile:1.7
# Ollama com o modelo "bula-clara" dentro (docs/docker.md, "Imagem do Ollama").
# MODELO=base (padrão) ou MODELO=lora com GGUF_URL e GGUF_SHA256 da Release.

FROM curlimages/curl:8.23.0@sha256:3fb7e13e5d179a845c97d78204f3f1064d1907037f26a3ebf91710571151fd93 AS gguf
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

# A imagem oficial traz uns 4 GB de bibliotecas de GPU (CUDA, MLX, Vulkan). A VM não tem GPU: fica só o binário
# e as bibliotecas de CPU, em cima do mesmo Ubuntu da imagem oficial.
FROM ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4 AS binarios
RUN rm -rf /usr/lib/ollama/cuda_* /usr/lib/ollama/mlx_* /usr/lib/ollama/rocm* /usr/lib/ollama/vulkan /usr/lib/ollama/include

FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391
COPY --from=binarios /usr/bin/ollama /usr/bin/ollama
COPY --from=binarios /usr/lib/ollama /usr/lib/ollama
COPY --from=modelo /modelos /modelos
# Sem volume em /modelos (o compose não monta nada aqui): o modelo é o da imagem. HOME no /tmp porque o Ollama
# grava uma chave ao iniciar e o container é só leitura. Sem prune, que tentaria apagar arquivos do /modelos.
# Sem nuvem: o Ollama não tenta buscar recomendações nem modelos no ollama.com (a rede interna já bloquearia).
ENV OLLAMA_MODELS=/modelos \
    OLLAMA_HOST=0.0.0.0:11434 \
    OLLAMA_KEEP_ALIVE=-1 \
    OLLAMA_NUM_PARALLEL=1 \
    OLLAMA_MAX_LOADED_MODELS=1 \
    OLLAMA_NOPRUNE=1 \
    OLLAMA_NO_CLOUD=1 \
    OLLAMA_VULKAN=0 \
    HOME=/tmp/casa
USER 10001
EXPOSE 11434
ENTRYPOINT ["/usr/bin/ollama"]
CMD ["serve"]
