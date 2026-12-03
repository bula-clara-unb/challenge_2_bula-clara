#!/usr/bin/env bash
# Confere a produção de fora (docs/docker.md, "CI e deploy").
# Uso: scripts/smoke_producao.sh [url da API] [origem do app]
set -euo pipefail
API=${1:-https://bula-clara.spaincentral.cloudapp.azure.com}
ORIGEM=${2:-https://bula-clara.vercel.app}
falha() { echo "FALHOU: $*" >&2; exit 1; }

curl -fsS --max-time 20 "$API/api/saude" | grep -q '"ok":true' || falha "/api/saude"

r=$(curl -fsS --max-time 180 -X POST "$API/api/perguntar" -H 'Content-Type: application/json' \
  -d '{"pergunta":"Para que serve a losartana?"}') || falha "/api/perguntar não respondeu"
echo "$r" | grep -q '"tipo":"resposta"' || falha "/api/perguntar não veio com tipo resposta"

h=$(curl -sS -o /dev/null -D - -X OPTIONS "$API/api/perguntar" \
  -H "Origin: $ORIGEM" -H 'Access-Control-Request-Method: POST')
echo "$h" | grep -qi "^access-control-allow-origin: $ORIGEM" || falha "o CORS não libera $ORIGEM"

h=$(curl -sS -o /dev/null -D - -X OPTIONS "$API/api/perguntar" \
  -H "Origin: https://intruso.exemplo" -H 'Access-Control-Request-Method: POST')
if echo "$h" | grep -qi "^access-control-allow-origin"; then falha "o CORS libera uma origem estranha"; fi

h=$(curl -fsS -o /dev/null -D - "$API/api/saude")
for c in strict-transport-security x-content-type-options referrer-policy cache-control; do
  echo "$h" | grep -qi "^$c:" || falha "falta o cabeçalho $c"
done
if echo "$h" | grep -qi '^server:'; then falha "o cabeçalho Server está exposto"; fi

[ "$(curl -sS -o /dev/null -w '%{http_code}' "$API/")" = "404" ] || falha "fora do /api devia ser 404"
[ "$(curl -sS -o /dev/null -w '%{http_code}' -X POST "$API/api/falar" -H 'Content-Type: application/json' -d '{"texto":"oi"}')" = "404" ] \
  || falha "o /falar devia estar desligado"

echo "Produção ok."
