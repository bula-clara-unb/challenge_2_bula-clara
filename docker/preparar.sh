#!/bin/sh
# Prepara os dados no dev (docs/docker.md, fase 1): ingestão das bulas que estão no git e índice do Chroma.
# Uso: docker compose run --rm api preparar
set -eu
python -m bula_clara.pipeline_ingestao --falhar-em-quarentena "$@"
echo "Pronto: chunks e índice em data/."
