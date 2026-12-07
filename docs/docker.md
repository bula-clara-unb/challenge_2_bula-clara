# Docker e produção do Bula Clara (#29)

Este documento descreve como o projeto roda em containers, tanto no desenvolvimento quanto em produção, e como uma versão chega ao ar. Ele também lista o que precisa estar pronto antes de o app ser aberto ao público.

## Objetivo

- Qualquer pessoa do grupo sobe a API com `docker compose up`, sem instalar Python, Tesseract nem torch.
- O app fica no ar numa URL pública com HTTPS, e nada do que a pessoa pergunta sai para terceiros.
- Um merge na `main` coloca a versão nova no ar sozinho. Se der errado, a versão anterior volta.

## Decisões

| Assunto | Decisão | Por quê |
|---|---|---|
| Onde fica o app (PWA) | Vercel, a partir da `main` | Arquivo estático com CDN e deploy por PR. A Vercel só entrega HTML, JS e CSS e nunca vê uma pergunta |
| Onde fica a API e a LLM | Uma VM na Azure (Azure for Students), com Docker Compose | A LLM precisa de um servidor com uns 4 GB de RAM. Sem GPU, sem serviço gerenciado |
| Como o app chega na API | O navegador chama a VM direto, com CORS fechado | Um rewrite `/api` na Vercel faria toda pergunta, foto e áudio passar pelos servidores dela, o que o `docs/etica.md` não permite |
| LLM | Ollama, com o LoRA do grupo convertido para GGUF (em produção desde 07/12, #105 e #106). Para voltar ao base, `MODELO: base` no `imagens.yml` | O `llm.py` em float32 na CPU ocupa uns 6 GB. O 1.5B quantizado ocupa ~1 GB e responde mais rápido |
| Bulas e índice | Os PDFs ficam no git (`data/bulas/` + `metadados.json`), e o build da imagem roda a ingestão e monta o índice | O git já versiona, guarda o hash e a procedência de cada PDF. A imagem sai igual à que o CI testou e não baixa nada da ANVISA |
| Banco de dados | Nenhum | Não há login nem histórico, e a lista de remédios fica no aparelho. O índice das bulas é dado público, só leitura, e vai dentro da imagem. O Supabase foi descartado porque a busca mandaria o embedding da pergunta para fora, o plano gratuito pausa depois de 7 dias sem uso, e a busca ficaria mais lenta |
| Deploy | Merge na `main` → CI publica as imagens no GHCR → job por SSH faz `pull` e `up` e confere a saúde | Segue a estratégia de branches: a `main` é a produção |
| Região e tamanho | Spain Central, `Standard_B2ls_v2` (2 vCPUs, 4 GiB) | A conta de estudante só liberou essa combinação. A distância (~0,2 s) não pesa perto do tempo da LLM |

## O que já foi criado na Azure (03/12/2026)

- Assinatura Azure for Students: US$ 100 de crédito, válido até 03/12/2027. Sem cartão: quando o crédito acaba, os recursos param e nada é cobrado.
- Orçamento `orcamento-bula-clara` com aviso por e-mail em 50% e 80% do custo real e em 100% do previsto.
- Grupo de recursos `rg-bula-clara`.
- VM `vm-bula-clara`: Spain Central, `Standard_B2ls_v2`, Ubuntu 24.04 LTS x64, disco SSD Standard de 30 GB, IP público estático, nome DNS `bula-clara.spaincentral.cloudapp.azure.com`. Portas 22, 80 e 443 abertas. Login só por chave SSH (a chave do administrador fica fora do repositório). O login por senha vem desligado de fábrica.

Custo estimado: US$ 0,0456/h de VM (~US$ 33/mês), mais ~US$ 3,6 do IP e ~US$ 2–3 do disco, uns **US$ 39/mês** no total. Com a VM ligada direto, o crédito dura até meados de fevereiro de 2027. Parada pelo portal ("Parado (desalocado)"), ela custa só o disco e o IP.

A conta de estudante bloqueia quase todas as regiões (`RequestDisallowedByAzure`). Para conferir de novo, rode no Cloud Shell um `az vm create ... --validate`, que valida sem criar nada.

## Arquitetura

```
navegador ──HTTPS──▶ Vercel  (PWA estático + cabeçalhos do vercel.json)
    │
    └──HTTPS──▶ bula-clara.spaincentral.cloudapp.azure.com   (VM)
                 └─ caddy   :80/:443   HTTPS automático, limite de corpo, /api/* → api:8000 sem o prefixo
                     └─ api      FastAPI, 1 worker; bulas, índice, embeddings e Whisper dentro da imagem
                         └─ ollama   modelo do grupo dentro da imagem; sem porta publicada
```

- Três serviços no `compose.prod.yml`. `api` e `ollama` usam imagens nossas do GHCR, e o `caddy` usa a imagem oficial, fixada por digest, com o `Caddyfile` montado.
- Duas redes:
  - `interna`, com `internal: true`: `api`, `ollama` e o Caddy, que tem IP fixo nela. Uma rede `internal` não tem saída para a internet, então **a API e o Ollama não conseguem mandar nada para fora**, nem por engano (telemetria de alguma biblioteca, por exemplo);
  - `borda`: só o Caddy, que publica as portas 80 e 443.
- O app usa os mesmos caminhos (`/api/...`) em dev e em produção. Muda só a base: em dev é vazia (o proxy do Vite atende `/api`), e em produção é `VITE_API_URL=https://bula-clara.spaincentral.cloudapp.azure.com`. O Caddy tira o `/api` do mesmo jeito que o proxy do Vite.

## Fases

Cada fase vira um PR para a `dev`, nesta ordem. A conversão do LoRA corre em paralelo.

### Fase 1: desenvolvimento

- `docker/api.Dockerfile` com os alvos `dev` e `producao` (ver "Imagem da API").
- `compose.yaml` na raiz, com os serviços `api` e `ollama`:
  - `api`: alvo `dev`, código montado, `uvicorn --reload`, porta 8000 só em `127.0.0.1`, `BULA_LLM=ollama`, `OLLAMA_URL=http://ollama:11434`. Roda como `linux/amd64` também no Mac com chip Apple (pela emulação do Docker Desktop), para usar os mesmos locks da produção.
  - `ollama`: imagem oficial e um volume para os modelos. Um serviço de uma vez só (`modelo`) faz `ollama pull qwen2.5:1.5b` e termina.
  - Dados: a pasta `data/` montada. Na primeira vez, `docker compose run --rm api preparar` roda a ingestão e monta o índice com as bulas do git. Para quem quer só testar a interface, `scripts/dados_de_exemplo.py` continua valendo.
- Para quem tem pouca memória: `BULA_LLM=mock docker compose up api` sobe sem o Ollama.
- Requirements separados:
  - `requirements.txt`: núcleo da API.
  - `requirements-multimodal.txt`: OCR e voz, como hoje.
  - `requirements-treino.txt`: novo, com `peft` e `accelerate` (só o Colab e o `treinar_lora.py` usam).
  - `requirements-dev.txt`: pytest e httpx.
  - As imagens usam dois locks com hashes, em `docker/`: `requirements-producao.lock` (núcleo + multimodal) e `requirements-dev.lock` (mais o dev, com as mesmas versões do de produção). Os dois são gerados por `scripts/gerar_locks.sh` com o `uv pip compile --generate-hashes` para Linux x86_64 e Python 3.12. O torch vem do índice de CPU (`https://download.pytorch.org/whl/cpu`), sem as bibliotecas de CUDA.
- Atualizar o README com o "Como rodar com Docker".

**Pronto quando:** numa máquina sem Python, depois do `docker compose run --rm api preparar`, o `docker compose up` sobe a API, `curl localhost:8000/saude` responde, uma pergunta de verdade é respondida pelo Ollama, e `docker compose run --rm api pytest -q` passa.

### Fase 2: imagens de produção e CI

- Alvo `producao` da imagem da API, com bulas, índice e modelos dentro.
- `docker/ollama.Dockerfile`, com o modelo dentro.
- `.github/workflows/imagens.yml`: testes, build, scan e publicação no GHCR (ver "CI e deploy"). Por enquanto sem o job de deploy.
- Ajustes na API: CORS, limite por IP, fila da LLM, logs sem conteúdo, aquecimento e `/falar` desligado em produção (ver "Mudanças na API").
- Ajuste no app: `VITE_API_URL` no `src/dados/cliente.ts`.
- Ajuste no `llm.py`: o backend Ollama passa a mandar `repeat_penalty: 1.1`, como o backend HF já faz.

**Pronto quando:** as imagens `ghcr.io/bula-clara-unb/bula-clara-api` e `bula-clara-ollama` estão publicadas e públicas, o Trivy passa, e o `compose.prod.yml` sobe localmente com elas e responde a uma pergunta de verdade.

### Fase 3: no ar

- `deploy/preparar-vm.sh`, `deploy/deploy.sh`, `deploy/compose.prod.yml` e `deploy/Caddyfile`.
- Job de deploy no `imagens.yml`, environment `producao` e chave de deploy.
- `frontend/vercel.json` com os cabeçalhos, e o projeto na Vercel apontando para a `main`.
- Workflow de disponibilidade (`saude.yml`).
- Texto de privacidade novo na página Sobre (o mesmo do `docs/etica.md`).
- Medir RAM e tempo de resposta na VM e registrar aqui.

**Pronto quando:** o app na Vercel responde perguntas pela VM com HTTPS, o smoke test do deploy passa, a medição está registrada, e as condições de "Antes de abrir ao público" estão cumpridas.

### Em paralelo: LoRA em GGUF

No notebook do Colab, logo depois do treino (#2):

1. `merge_and_unload()` do adaptador sobre o `Qwen/Qwen2.5-1.5B-Instruct` e salvar o modelo juntado.
2. Converter com o `convert_hf_to_gguf.py` do llama.cpp e quantizar em `q4_K_M`.
3. Publicar o `.gguf` numa GitHub Release (`modelo-lora-v1`), junto com o SHA-256.
4. Medir a avaliação (#7) de novo com `BULA_LLM=ollama` usando esse modelo, porque o quantizado pode responder um pouco diferente do que roda no `transformers`. Essa medição não foi feita: os números do relatório vêm do Colab, com o adaptador aplicado pelo `transformers`, e a versão quantizada em produção não passou pela mesma suíte.

O `docs/treino-lora.md` ganha uma seção com esses passos.

## Imagem da API

`docker/api.Dockerfile`, multi-stage, `linux/amd64`, base `python:3.12-slim-bookworm` fixada por digest.

1. **`base`:** `apt` com `tesseract-ocr` e `tesseract-ocr-por`. Depois `pip install --require-hashes` do `requirements-producao.lock`. O `espeak-ng` não entra: o app fala pela voz do aparelho e o `/falar` fica desligado em produção. O `pyttsx3` vem no lock, mas sem o espeak não é usado.
2. **`dev`:** `base` + `requirements-dev.lock`. O código vem pelo volume.
3. **`dados`:** parte da `base`, copia `bula_clara/`, `scripts/` e `data/bulas/` e roda:
   - `BULA_DADOS=/opt/dados python -m bula_clara.pipeline_ingestao --pasta data/bulas --falhar-em-quarentena`, que gera `chunks.jsonl`, o manifesto e o índice do Chroma. Se alguma bula cair em quarentena, o build falha. Sem `--csv-anvisa` e sem o CSV na pasta de dados, o pipeline não mexe no catálogo e não acessa a ANVISA. Conferido em 03/12 com `--dry-run`: 54 aprovadas, nenhuma em quarentena;
   - o download do modelo de embeddings e do Whisper `small` para `HF_HOME=/opt/modelos`.
4. **`producao`:** `base` + o código + o que a etapa `dados` gerou (`/opt/dados` e `/opt/modelos`).
   - Usuário `app` (uid 10001), sem root.
   - `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`, `TRANSFORMERS_OFFLINE=1` e `ANONYMIZED_TELEMETRY=False` (telemetria do Chroma), para não baixar nem mandar nada em execução. A rede interna já impede, mas assim não fica dependendo só dela.
   - `BULA_DADOS=/opt/dados`, `BULA_LLM=ollama`, `BULA_AQUECER=1` e `BULA_FALAR=0`. `BULA_DEBUG` não é definido.
   - O Chroma abre o índice (SQLite) para escrita, e o sistema de arquivos do container é só leitura. Por isso, o `docker/iniciar-api.sh` copia `/opt/dados/indice` para `/tmp/indice` (`tmpfs`) ao iniciar, e a API lê de lá (`BULA_INDICE=/tmp/indice`, variável nova no `config.py`). O índice tem poucos MB.
   - Depois disso, o script roda `uvicorn bula_clara.api:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log --proxy-headers --forwarded-allow-ips 172.28.0.2` (o IP fixo do Caddy na rede interna).

`.dockerignore`: tudo que não é `bula_clara/`, `scripts/`, `data/bulas/` e os requirements (o `frontend/`, o `.git/` e os notebooks ficam de fora).

## Imagem do Ollama

`docker/ollama.Dockerfile`, a partir de `ollama/ollama` fixada por digest. O argumento de build `MODELO` escolhe o modelo:

- `MODELO=lora`: baixa o `.gguf` da Release com `ADD --checksum=sha256:…` e roda `ollama create bula-clara -f Modelfile` durante o build.
- `MODELO=base`: roda `ollama pull qwen2.5:1.5b` e depois `ollama cp qwen2.5:1.5b bula-clara`.

Nos dois casos, o modelo no ar se chama `bula-clara` (`OLLAMA_MODELO=bula-clara` na API), e trocar de modelo é só mudar o argumento.

O `docker/Modelfile` usa:
- o template de chat do Qwen 2.5 (copiado de `ollama show qwen2.5:1.5b --modelfile`) e o `stop` `<|im_end|>`;
- `temperature 0`, `repeat_penalty 1.1` e `num_ctx 4096`, iguais aos do backend HF.

Em execução: `OLLAMA_KEEP_ALIVE=-1` (o modelo fica na memória), `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`, os modelos em `OLLAMA_MODELS=/modelos`, usuário sem root e sem porta publicada.

Dois cuidados no compose:
- **Nunca montar um volume sobre `/modelos`.** O Docker só copia o conteúdo da imagem para um volume nomeado quando ele é criado, então as imagens seguintes continuariam rodando o modelo antigo.
- O Ollama grava uma chave em `$HOME` ao iniciar. Com o sistema de arquivos só leitura, o `HOME` aponta para um `tmpfs`.

## Mudanças na API

- **CORS:** `CORSMiddleware` só quando `BULA_ORIGENS_PERMITIDAS` está definida (em produção, a origem exata do app na Vercel). Libera `GET`, `POST` e `OPTIONS`, sem credenciais, com `max_age=86400`. Em dev a variável fica vazia e nada muda.
- **Fila da LLM (a proteção principal):** um semáforo deixa uma geração por vez. Se já houver 3 pedidos esperando, o próximo recebe `503`, que o app já trata como erro com "tentar de novo". É isso que segura a VM numa rajada, venha de um IP ou de muitos.
- **Limite por IP (só contra um cliente descontrolado):** middleware próprio, em memória (é um worker só), sem dependência nova:
  - 60 pedidos por minuto por IP nas rotas que usam a LLM, o OCR ou o Whisper (`/perguntar`, `/perguntar-multimodal`, `/ler-caixa`, `/transcrever`), e 300 por minuto nas leves (`/saude`, `/medicamentos`). Acima disso, `429` com `Retry-After`;
  - **os números são generosos de propósito.** Na apresentação (#15) e no teste com colegas (#13), a turma inteira pode estar no Wi-Fi da UnB, atrás de um IP só, e as operadoras de celular também compartilham IP (CGNAT). Uns 30 celulares com 2 perguntas por minuto cada dão 60. Um limite apertado bloquearia justamente esses dias;
  - o IP vem do `X-Forwarded-For` só porque o uvicorn confia apenas no IP fixo do Caddy na rede interna;
  - os números ficam no `config.py`, com teste no pytest.
- **Logs sem conteúdo:** o log de acesso do uvicorn fica desligado (`--no-access-log`), porque `GET /medicamentos/{id}` leva o nome do remédio na URL. No lugar dele, um middleware registra uma linha por pedido com o método, a **rota genérica** (`/medicamentos/{remedio_id}`), o status e o tempo. Um teste faz uma pergunta e pede uma ficha e confere que nem a pergunta nem o nome do remédio aparecem no log.
- **Aquecimento:** com `BULA_AQUECER=1` (ligado só na imagem de produção, para não atrasar o `--reload` do dev), o `lifespan` da API carrega o índice e os embeddings, o Whisper e faz uma geração curta no Ollama antes de aceitar pedidos. O `/saude` só responde depois disso e serve de healthcheck do compose.
- **`/falar` desligado em produção:** a rota responde `404` com `BULA_FALAR=0`, que a imagem de produção define. No dev e na CLI o padrão continua ligado. O app não usa o `/falar`, e sem ele a imagem não precisa do espeak.
- **`mktemp`:** o `voz.py` ainda usa `tempfile.mktemp` no `falar`. Trocar por `NamedTemporaryFile(delete=False)`, que já é apagado depois de enviado (#34).

## Caddy

`deploy/Caddyfile`:

```
bula-clara.spaincentral.cloudapp.azure.com {
	request_body {
		max_size 6MB
	}
	handle_path /api/* {
		reverse_proxy api:8000
	}
	handle {
		respond 404
	}
	header {
		Strict-Transport-Security "max-age=31536000"
		X-Content-Type-Options "nosniff"
		Referrer-Policy "no-referrer"
		-Server
	}
}
```

- O `handle_path` tira o prefixo `/api`, igual ao proxy do Vite.
- O certificado sai do Let's Encrypt e fica num volume `caddy_data`, para não pedir de novo a cada deploy.
- O Caddy não tem `log` de acesso: registra só os próprios erros.

## App na Vercel

- Projeto na Vercel com build pela `main` e `VITE_API_URL` definida só no ambiente de produção:
  - Root Directory: `frontend`
  - Install Command: `pnpm install --frozen-lockfile`
  - Build Command: `pnpm --filter @bula-clara/tokens build && pnpm --filter @bula-clara/web build` (os tokens vêm antes, como no job `web` do CI)
  - Output Directory: `apps/web/dist`
  - O `vercel.json` fica em `frontend/`, a raiz do projeto na Vercel.
- `vercel.json` com os cabeçalhos do `docs/app-web.md` ("Segurança"), mudando só o `connect-src`:
  `connect-src 'self' https://bula-clara.spaincentral.cloudapp.azure.com`
- Sem Vercel Analytics, Speed Insights ou qualquer script da Vercel.
- Os previews dos PRs servem para revisar a interface, mas não falam com a API, porque a origem deles não está no CORS. Esse comportamento é de propósito.
- A tabela de cabeçalhos e o parágrafo do CSP no `docs/app-web.md` são atualizados junto com esta spec, apontando para cá, para não existirem dois CSPs diferentes.

## Segurança

### VM (`deploy/preparar-vm.sh`)

O script pode rodar de novo sem estragar nada. Ele faz:

- `apt` atualizado e `unattended-upgrades` com as atualizações de segurança automáticas;
- Docker Engine e o plugin compose, do repositório oficial;
- 2 GB de swap em `/swapfile`, com `vm.swappiness=10`;
- `ufw` liberando só 22, 80 e 443;
- `fail2ban` no SSH;
- `PasswordAuthentication no` e `PermitRootLogin no` conferidos;
- o usuário `deploy`, a pasta `/opt/bula-clara` e o `deploy.sh`.

### Chave de deploy

Quem usa Docker numa máquina é, na prática, root nela. Por isso a chave que fica no GitHub é a parte mais sensível.

- Ela é uma chave própria, só para o deploy, e não a do administrador.
- No `authorized_keys` do usuário `deploy`, ela fica presa a um único comando:
  `command="/opt/bula-clara/deploy.sh",no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding ssh-ed25519 …`
  Mesmo que vaze, ela só consegue pedir o deploy de uma tag.
- **O `deploy.sh` não aceita nada de quem chama**: ignora o comando e a entrada padrão. Ele mesmo descobre o commit atual da `main` (`git ls-remote` no repositório público), baixa o `deploy/compose.prod.yml` e o `deploy/Caddyfile` desse commit e sobe as imagens `sha-<esse commit>`. Se o compose viesse de quem chama, uma chave vazada poderia mandar um compose com `privileged: true` e o disco da VM montado, e virar root. Assim, uma chave vazada só consegue **refazer o deploy do que já está na `main`**. Publicar uma imagem nova exige o token do GHCR, que a chave não tem.
- Se a `main` andou entre o build e o deploy, a imagem do commit novo ainda não existe, o `pull` falha e nada muda. O job seguinte acerta.
- O environment `producao` do GitHub só aceita a branch `main`, e a `main` só recebe PR com revisão (proteção de branch ligada).
- A chave privada fica só no secret `DEPLOY_SSH_KEY` do environment. O `known_hosts` da VM fica no secret `DEPLOY_KNOWN_HOSTS`, para o job não aceitar qualquer servidor.

### Containers

| | api | ollama | caddy |
|---|---|---|---|
| Usuário | não root | não root | root da imagem oficial, mas sem nenhuma capacidade além de `NET_BIND_SERVICE` |
| Sistema de arquivos | só leitura, `/tmp` em `tmpfs` | só leitura, `HOME` em `tmpfs` | só leitura, exceto os volumes `caddy_data` e `caddy_config` |
| Capacidades | `cap_drop: ALL` | `cap_drop: ALL` | `cap_drop: ALL` + `NET_BIND_SERVICE` |
| `no-new-privileges` | sim | sim | sim |
| Memória | 1,6 GB | 1,8 GB | 128 MB |
| Rede | só interna | só interna | interna (IP fixo) + borda |
| Reinício | `unless-stopped` | `unless-stopped` | `unless-stopped` |

Os limites de memória são o ponto de partida. A medição da fase 3 ajusta os números.

O Caddy fica como root porque um usuário comum com `no-new-privileges` não consegue abrir as portas 80 e 443 (as capacidades de arquivo são ignoradas nesse modo). Com `cap_drop: ALL`, esse root não tem poder nenhum além de abrir portas baixas. A alternativa (`sysctls: net.ipv4.ip_unprivileged_port_start=80` com usuário comum) fica para testar quando o compose existir.

### Dependências

- As imagens base (`python`, `ollama/ollama` e `caddy`) são fixadas por digest.
- Os locks Python têm hashes, e o `pip install` usa `--require-hashes`.
- As Actions do GitHub são fixadas pelo SHA do commit.
- O Dependabot fica ligado para `pip`, `npm`, `docker` e `github-actions`.
- O **Trivy** varre as duas imagens no CI e falha o build quando houver vulnerabilidade `CRITICAL` com correção disponível.
- O `imagens.yml` também roda toda segunda-feira, para reconstruir as imagens com as correções de segurança mesmo sem código novo, e faz o deploy se tudo passar.

### Privacidade

- Nada é guardado: sem banco, sem log com conteúdo, sem cache de resposta (`no-store` na API e nenhum `runtimeCaching` no service worker).
- Nada sai para terceiros: a LLM, os embeddings, o OCR e o Whisper rodam na VM, e a Vercel entrega só arquivos estáticos.
- O `docs/etica.md` registra os detalhes: a pergunta é processada num servidor na Espanha (União Europeia), operado pela Microsoft Azure, e não é guardada; a Vercel vê o endereço IP de quem abre o app, como qualquer site, mas não vê as perguntas.
- A página Sobre resume em uma frase: processado num servidor seguro da Microsoft, sem guardar e sem repassar.

### O que continua sendo risco

- Um ataque com muitos IPs ao mesmo tempo consegue deixar o app lento. A Azure tem uma proteção básica gratuita. Para um projeto acadêmico, aceitamos esse risco.
- A qualidade e a segurança do conteúdo dependem das travas do backend (`seguranca_pre` e `seguranca_pos`) e do aviso legal, não da infraestrutura. Por isso a #37 é condição para abrir ao público.

## CI/CD em diagrama

```mermaid
flowchart LR
    PR([PR ou push na dev ou na main]) --> CI[CI<br/>pytest, frontend, app web, axe]
    PR --> DOCB[Docs<br/>só o build do site]
    MAIN([Merge na main]) --> IMG[Imagens e deploy<br/>testes → build → Trivy → GHCR<br/>→ deploy na VM → teste de saúde]
    MAIN --> DOCS[Docs<br/>build e publicação no Pages]
    SEG([Toda segunda]) --> IMG
    SEG --> ING[Ingestão Incremental<br/>valida o pipeline em fixtures]
    CRON([A cada 30 min]) --> SA[Produção no ar<br/>abre issue se cair]
```

## CI e deploy

`.github/workflows/imagens.yml` roda em push na `main`, toda segunda-feira e manualmente:

1. **testes:** o mesmo pytest do `ci.yml`.
2. **imagens:** `docker buildx` para `linux/amd64`, com cache do GitHub Actions.
   - Tags: `sha-<commit>` e `main`.
   - `api`: alvo `producao`. `ollama`: com o `MODELO` definido no próprio workflow (`base` até a Release do GGUF existir).
   - Trivy nas duas, depois publicação no GHCR.
3. **deploy** (environment `producao`, só na `main`):
   - faz só `ssh deploy@bula-clara.spaincentral.cloudapp.azure.com`, sem mandar nada. A chave dispara o `deploy.sh`;
   - o `deploy.sh` descobre o commit da `main`, baixa o compose e o `Caddyfile` desse commit, **anota o digest (`@sha256:…`) das imagens que estão rodando**, faz `docker compose pull` e `up -d` e espera o `/saude` responder em até 5 minutos;
   - se não responder, sobe de novo as imagens pelos digests anotados e sai com erro, e o job fica vermelho.
   - O rollback usa o digest e não a tag porque a tag muda de conteúdo: o rebuild de segunda-feira publica uma imagem nova com o mesmo `sha-<commit>`, já que o commit não mudou. Voltar "para a tag anterior" voltaria para a imagem quebrada.
4. **smoke test**, de fora da VM:
   - `GET /api/saude` com `200`;
   - um `POST /api/perguntar` com uma pergunta fixa de exemplo, com resposta do tipo esperado;
   - o preflight `OPTIONS` com a origem da Vercel recebendo `Access-Control-Allow-Origin`, e uma origem qualquer sem esse cabeçalho;
   - os cabeçalhos do Caddy presentes.

Os pacotes do GHCR ficam **públicos**. A imagem só tem código aberto e bulas públicas, e assim a VM baixa sem credencial.

Na Vercel, a integração com o GitHub faz o deploy da `main` sozinha.

### Repositório de entrega dos professores

A nossa `main` também vai para `unb-Sistemas-de-Machine-learning/Challenge2_claudinho` (remote `entrega`), e lá o mesmo `imagens.yml` roda (#97):

- O workflow publica no GHCR de quem roda (`ghcr.io/<dono do repositório em minúsculas>`). Aqui é `ghcr.io/bula-clara-unb`, lá é o da org dos professores.
- O `deploy.sh` não muda e não aceita nada de quem chama. Ele sempre lê a `main` **daqui** e puxa as imagens da `bula-clara-unb`. O deploy disparado pelo repositório de entrega refaz o deploy do mesmo commit, com as nossas imagens. As imagens publicadas lá não vão para a VM.
- Lá também existe o environment `producao` com `DEPLOY_SSH_KEY` e `DEPLOY_KNOWN_HOSTS`. Sem eles o deploy é pulado com um aviso e o job fica verde sem ter feito nada.

Para mandar uma versão nova:

```bash
git checkout main && git pull origin main
# espere o "Imagens e deploy" daqui terminar verde para esse commit
git push entrega main
```

A espera importa: antes disso a VM tenta puxar um `sha-<commit>` que ainda não existe e faz rollback, ou o `flock` do `deploy.sh` recusa porque o deploy daqui ainda está rodando.

### O que precisa de um admin da organização `bula-clara-unb`

Quem mantém a VM tem permissão de escrita (`write`) no repositório, não de admin. Os workflows novos e o `.github/dependabot.yml` entram por PR normal. Só isto precisa de um admin, uma vez:

- permitir que membros publiquem pacotes públicos na organização, se ainda não for permitido, e deixar `bula-clara-api` e `bula-clara-ollama` públicos depois da primeira publicação;
- ligar a proteção da `main` (só PR com revisão);
- criar o environment `producao` (só a branch `main`) e cadastrar os secrets `DEPLOY_SSH_KEY` e `DEPLOY_KNOWN_HOSTS`;
- instalar a integração da Vercel no repositório.

Outra saída é o admin promover quem mantém a VM a admin do repositório.

## Operação

`.github/workflows/saude.yml`, a cada 30 minutos: chama `https://bula-clara.spaincentral.cloudapp.azure.com/api/saude`. Se falhar duas vezes seguidas, abre uma issue (ou comenta na que estiver aberta) com o rótulo `producao-fora-do-ar`. Quando volta, comenta e fecha.

| Situação | O que acontece |
|---|---|
| O Ollama ou a API caem | O compose reinicia o container. Enquanto isso, o `/saude` falha e o app mostra o erro de conexão que já existe |
| Falta memória | O swap segura o pico. Os limites por container evitam que um serviço derrube o outro |
| Muita gente ao mesmo tempo | A fila devolve `503` e o app mostra "tentar de novo". A série B gasta os créditos de CPU e as respostas ficam mais lentas |
| Deploy quebrado | O `deploy.sh` volta para as imagens anteriores (pelo digest) e o job fica vermelho |
| A API é morta por falta de memória (OOM) | Tirar o Whisper do aquecimento e carregá-lo só no primeiro `/transcrever`. Se ainda faltar, redimensionar a VM |
| A VM é comprometida ou se perde | Não há estado. É só apagar a VM, criar outra igual, rodar o `preparar-vm.sh` e refazer o último deploy |
| O crédito chega a 50% ou 80% | Chega o e-mail do orçamento. O grupo decide se para a VM fora dos dias de uso |
| O crédito acaba | A Azure para a VM. Nada é cobrado |

Para acompanhar sem expor nada: `docker compose logs` na VM mostra só as linhas técnicas (rota genérica, status e tempo).

## O que mudou no `docs/etica.md`

O `docs/etica.md` dizia que o processamento era "100% local (modelo Qwen2.5-1.5B via 'transformers')". Com o app no ar, isso deixa de ser verdade: a pergunta, a foto e o áudio saem do aparelho e são processados na VM do projeto, na Azure, na Espanha. A Microsoft opera o hardware e é operadora no sentido da LGPD, e isso é uma transferência internacional de dados (art. 33). Além disso, a Vercel registra o IP de quem abre o app, e o IP é dado pessoal na LGPD.

O item 1 do `etica.md` foi reescrito junto com esta spec para descrever o que acontece de verdade:
- servidor do projeto, sem APIs de terceiros e sem saída para a internet;
- nada guardado, e logs sem conteúdo;
- hospedagem na Espanha (União Europeia) e o que a Vercel vê.

Continua valendo o que já valia: nenhum terceiro recebe a pergunta, não há login e nada é guardado.

A página Sobre resume isso numa frase (o texto está no `docs/etica.md`). Ela entra na fase 3 e é condição para abrir ao público.

## Antes de abrir ao público

O app só é divulgado fora do grupo quando:

- a **#37** está fechada (as checagens do `seguranca_pos` rodam em toda resposta, e não só quando há dose inventada);
- o limite por IP e a fila da LLM estão no ar (o que faltava da #34);
- a página Sobre tem o texto de privacidade novo, o mesmo do `docs/etica.md`;
- o smoke test passa, e a medição da VM está registrada aqui.

Os falsos positivos da #57 deixam a experiência pior, mas não deixam passar resposta perigosa, então não travam a abertura.

## Medição na VM

Medido em 03/12/2026, com o modelo base (`qwen2.5:1.5b`) e as imagens construídas no Mac:

| Medida | Valor |
|---|---|
| RAM em repouso (api / ollama / caddy) | 1,5 GB / 1,1 GB / 14 MB |
| RAM depois de 20 perguntas | api 0,7 GB, ollama 1,56 GB (de 1,76), caddy 14 MB; 0,9 GB da VM em swap |
| Tempo de resposta do `/perguntar` (20 perguntas do `data/avaliacao`, uma de cada vez) | mediana 25,6 s, p90 42 s, máximo 64,5 s |
| Onde vai o tempo | ler o contexto (uns 700 a 1.600 tokens) a ~41 tokens/s e gerar a ~8 tokens/s, na CPU |
| Tempo do `/ler-caixa` e do `/transcrever` | falta medir, com uma foto e um áudio de teste |
| Créditos de CPU da série B depois de 20 perguntas seguidas | falta ver no portal (Monitorização → Métricas) |

A VM tem 1 núcleo físico com 2 threads, e o Ollama usava só 1. Com `num_thread 2` (no `docker/Modelfile.parametros`),
um pedido de 1.300 tokens caiu de ~40 s para ~35 s. O que mais pesa é o tamanho do contexto (`BULA_TOP_K=4` trechos):
diminuir isso muda a qualidade das respostas e tem que passar pela avaliação da #7 antes.

Se a RAM não couber, o caminho é redimensionar a VM pelo portal, sem mudar código.

## Fora desta spec

- Deixar a API escalar com vários workers ou várias VMs.
- Um ambiente de teste (staging) separado da produção.
- Domínio próprio. O nome da Azure basta por enquanto, e trocar depois é só mudar o `Caddyfile`, o `VITE_API_URL` e o CORS.
- O Storybook e o app continuam fora do Docker.
