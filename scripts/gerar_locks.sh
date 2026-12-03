#!/usr/bin/env bash
# Gera os locks das imagens Docker (docs/docker.md). Rode de novo depois de mudar qualquer requirements*.txt.
# Os locks são para Linux x86_64 e Python 3.12, a plataforma das imagens, mesmo rodando no Mac.
set -euo pipefail
cd "$(dirname "$0")/.."
comum=(
  --python-version 3.12
  --python-platform x86_64-manylinux_2_28
  --generate-hashes
  --index-url https://pypi.org/simple
  --extra-index-url https://download.pytorch.org/whl/cpu
  --index-strategy unsafe-best-match
  --no-header
)
uv pip compile requirements.txt requirements-multimodal.txt "${comum[@]}" -o docker/requirements-producao.lock
# O de dev reaproveita as versões do de produção, para o dev rodar o mesmo que vai ao ar.
uv pip compile requirements.txt requirements-multimodal.txt requirements-dev.txt \
  -c docker/requirements-producao.lock "${comum[@]}" -o docker/requirements-dev.lock
echo "Locks gerados em docker/."
