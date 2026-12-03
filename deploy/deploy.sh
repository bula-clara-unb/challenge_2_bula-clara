#!/usr/bin/env bash
# Deploy do Bula Clara (docs/docker.md, "Chave de deploy"). Fica em /usr/local/bin/bula-clara-deploy, do root,
# e é o único comando que a chave do GitHub Actions consegue rodar (command= no authorized_keys).
# Não aceita NADA de quem chama: lê o commit da main no repositório público, baixa o compose e o Caddyfile desse
# commit e sobe as imagens sha-<commit>. Se a saúde não responder, volta para as imagens anteriores pelo digest.
set -euo pipefail
REPO=bula-clara-unb/challenge_2_bula-clara
REGISTRO=ghcr.io/bula-clara-unb
DOMINIO=bula-clara.spaincentral.cloudapp.azure.com
DIR=/opt/bula-clara
cd "$DIR"

exec 9>"$DIR/.trava"
flock -n 9 || { echo "Outro deploy está rodando."; exit 1; }

dc() { docker compose -f compose.prod.yml "$@"; }

sha=$(git ls-remote "https://github.com/$REPO" refs/heads/main | cut -f1)
[[ "$sha" =~ ^[0-9a-f]{40}$ ]] || { echo "Não consegui ler o commit da main."; exit 1; }
echo "Deploy de $sha"

novo=$(mktemp -d)
trap 'rm -rf "$novo"' EXIT
for arq in compose.prod.yml Caddyfile; do
  curl -fsSL "https://raw.githubusercontent.com/$REPO/$sha/deploy/$arq" -o "$novo/$arq"
done

# O que está rodando agora, pelo digest. A tag sha-<commit> pode ter mudado de conteúdo (rebuild semanal).
digest_rodando() {
  [ -f compose.prod.yml ] || return 0
  local cid
  cid=$(dc ps -q "$1" 2>/dev/null || true)
  [ -n "$cid" ] || return 0
  # Imagem carregada à mão (docker load) não tem RepoDigests: aí não há para onde voltar.
  docker image inspect -f '{{if .RepoDigests}}{{index .RepoDigests 0}}{{end}}' "$(docker inspect -f '{{.Image}}' "$cid")"
}
api_antes=$(digest_rodando api)
ollama_antes=$(digest_rodando ollama)
mkdir -p anterior
for arq in compose.prod.yml Caddyfile; do [ -f "$arq" ] && cp -f "$arq" anterior/; done

escrever_env() {
  { cat config.env; echo "API_IMAGEM=$1"; echo "OLLAMA_IMAGEM=$2"; } > .env
}

esperar_saude() {
  for _ in $(seq 72); do
    if curl -fsS --max-time 5 --resolve "$DOMINIO:443:127.0.0.1" "https://$DOMINIO/api/saude" >/dev/null 2>&1; then
      return 0
    fi
    sleep 5
  done
  return 1
}

subir() {
  # O Caddyfile é montado como arquivo: o up não percebe quando ele muda, por isso o reload. Na primeira vez o Caddy
  # pode ainda estar subindo e o reload falhar; aí ele é reiniciado e lê o arquivo novo do mesmo jeito.
  dc pull && dc up -d --remove-orphans \
    && { dc exec -T caddy caddy reload --config /etc/caddy/Caddyfile || dc restart caddy; } \
    && esperar_saude
}

cp -f "$novo/compose.prod.yml" "$novo/Caddyfile" .
# O Caddy roda sem capacidades (nem a de ler arquivo alheio): o Caddyfile tem que ser legível por todos.
chmod 0644 compose.prod.yml Caddyfile
escrever_env "$REGISTRO/bula-clara-api:sha-$sha" "$REGISTRO/bula-clara-ollama:sha-$sha"
if subir; then
  docker image prune -af >/dev/null
  echo "No ar: sha-$sha"
  exit 0
fi

echo "Falhou. Voltando para a versão anterior." >&2
if [ -n "$api_antes" ] && [ -n "$ollama_antes" ]; then
  cp -f anterior/compose.prod.yml anterior/Caddyfile .
  escrever_env "$api_antes" "$ollama_antes"
  if dc up -d --remove-orphans && esperar_saude; then
    echo "Versão anterior de volta." >&2
  else
    echo "A versão anterior também não respondeu. Olhe os logs: docker compose -f $DIR/compose.prod.yml logs" >&2
  fi
else
  echo "Não havia versão anterior rodando." >&2
fi
exit 1
