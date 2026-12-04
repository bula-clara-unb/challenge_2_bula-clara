#!/bin/sh
# Início da API em produção (docs/docker.md, "Imagem da API").
# O Chroma abre o índice (SQLite) para escrita, e o container é só leitura: o índice vai para o /tmp (tmpfs).
set -eu
rm -rf /tmp/indice
cp -r /opt/dados/indice /tmp/indice
# 172.28.0.2 é o IP fixo do Caddy na rede interna (deploy/compose.prod.yml): só dele o X-Forwarded-For vale.
exec uvicorn bula_clara.api:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log \
  --proxy-headers --forwarded-allow-ips 172.28.0.2
