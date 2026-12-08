# Infraestrutura e deploy

A produção é uma VM na Azure com Docker Compose e três contêineres: Caddy, API e Ollama. As imagens são construídas
no GitHub Actions, publicadas no GitHub Container Registry (GHCR) e baixadas pela VM a cada merge na `main`. O app é
servido pela Vercel.

| | |
|---|---|
| VM | `Standard_B2ls_v2` (série B, com créditos de CPU), Spain Central: 2 vCPUs (1 núcleo físico), 4 GiB de RAM, sem GPU |
| Sistema | Ubuntu, Docker CE do repositório oficial, swap de 2 GB (`vm.swappiness=10`) |
| Domínio | `bula-clara.spaincentral.cloudapp.azure.com` (DNS da própria Azure) |
| App | `https://bula-clara.vercel.app` |
| Custo | ~US$ 39/mês, coberto pelo crédito de estudante até meados de fevereiro de 2027 |

## Dentro da VM

```mermaid
flowchart TB
    NET(["Internet"]) -->|"80, 443/tcp, 443/udp"| UFW
    subgraph HOST["Host Ubuntu · /opt/bula-clara"]
        UFW["ufw: só 22, 80 e 443<br/>fail2ban no SSH"]
        FILES["compose.prod.yml · Caddyfile<br/>.env: API_IMAGEM, OLLAMA_IMAGEM, ORIGEM_DO_APP<br/>anterior/: compose e Caddyfile da versão anterior"]
        subgraph BORDA["rede borda (bridge)"]
            CADDY["caddy · caddy:2-alpine @digest<br/>mem 128 MB · cap NET_BIND_SERVICE<br/>tmpfs /tmp"]
        end
        subgraph INTERNA["rede interna · 172.28.0.0/24 · internal: true<br/>IPs automáticos só de .128 a .255"]
            C2["caddy · 172.28.0.2 fixo"]
            API["api · bula-clara-api:sha-commit<br/>mem 2.000 MB · tmpfs /tmp 256 MB<br/>uvicorn :8000 · 1 worker · usuário 10001<br/>healthcheck GET /saude · 30 s · início 300 s"]
            OLL["ollama · bula-clara-ollama:sha-commit<br/>mem 1.800 MB · tmpfs /tmp<br/>:11434 · usuário 10001<br/>healthcheck ollama list · 30 s · início 60 s"]
        end
        VOL[("volumes caddy_data e caddy_config<br/>certificados TLS")]
    end
    UFW --> CADDY
    CADDY --- C2
    C2 -->|"/api/* → :8000"| API
    API -->|":11434"| OLL
    CADDY --- VOL
    API -.->|"depends_on: service_healthy"| OLL
```

Todos os contêineres herdam a mesma base (`x-endurecido` no `compose.prod.yml`):

| Proteção | Valor |
|---|---|
| Sistema de arquivos | `read_only: true`; só o `/tmp` (tmpfs, na memória) é gravável |
| Capacidades | `cap_drop: [ALL]`; o Caddy recebe de volta só `NET_BIND_SERVICE`, para abrir as portas 80 e 443 |
| Privilégios | `no-new-privileges:true` |
| Reinício | `unless-stopped` |
| Logs | `json-file`, 10 MB × 3 arquivos por contêiner |

Por que cada número:

- **Memória.** Somados, os limites dão 3,9 GB numa VM de 4 GiB; o swap segura os picos. A API em repouso usa cerca
  de 1,5 GB (embeddings, Whisper e o índice no `/tmp`, que conta como memória) e o Ollama cerca de 1,1 GB. Os limites
  separados evitam que um serviço derrube o outro por falta de memória.
- **IP fixo do Caddy.** O uvicorn aceita `X-Forwarded-For` só de `172.28.0.2` (`--forwarded-allow-ips`). Sem isso,
  qualquer um poderia mentir o IP e escapar do limite por IP. O `ip_range` começa em `.128` para o `.2` nunca ser
  ocupado por outro contêiner, em qualquer ordem de subida.
- **Rede interna sem saída.** A API e o Ollama não conseguem mandar nada para a internet, nem por engano de uma
  biblioteca. Por isso tudo o que eles precisam (modelos, índice) já vem dentro da imagem.
- **300 s de início no healthcheck da API.** Ela aquece o índice, o modelo e o Whisper antes de aceitar pedidos.

## Imagens

As duas imagens são construídas para `linux/amd64` e todas as imagens base são fixadas por digest.

```mermaid
flowchart TB
    subgraph APIIMG["docker/api.Dockerfile"]
        A0["base · python:3.12-slim-bookworm @digest<br/>tesseract-ocr + por · libgomp1<br/>pip --require-hashes · torch de CPU"]
        A0 --> A1["dev · locks de dev + uvicorn --reload<br/>usado pelo compose.yaml"]
        A0 --> A2["dados · ingestão das 54 bulas<br/>--falhar-em-quarentena<br/>índice ChromaDB · Whisper small int8"]
        A0 --> A3["producao · usuário app 10001<br/>código + /opt/dados + /opt/modelos<br/>offline: HF_HUB_OFFLINE, TRANSFORMERS_OFFLINE"]
        A2 -->|"COPY --from"| A3
    end
    subgraph OLLIMG["docker/ollama.Dockerfile"]
        O0["gguf · curlimages/curl @digest<br/>baixa o GGUF da Release<br/>sha256sum -c"]
        O1["modelo · ollama/ollama:0.40.19 @digest<br/>pull qwen2.5:1.5b · ollama create bula-clara"]
        O2["binarios · tira CUDA, ROCm, MLX e Vulkan<br/>uns 4 GB de bibliotecas de GPU"]
        O3["final · ubuntu:24.04 @digest<br/>binário + libs de CPU + /modelos<br/>usuário 10001"]
        O0 --> O1 --> O3
        O2 --> O3
    end
```

Variáveis da imagem de produção da API:

| Variável | Valor | Efeito |
|---|---|---|
| `BULA_DADOS` | `/opt/dados` | Bulas, trechos, manifesto e o índice original |
| `BULA_INDICE` | `/tmp/indice` | O índice é copiado para o tmpfs ao iniciar (o Chroma abre para escrita) |
| `BULA_RECUPERADOR` | `chroma` | Embeddings + ChromaDB |
| `BULA_LLM` | `ollama` | Gera pelo Ollama |
| `OLLAMA_URL` | `http://ollama:11434` | Pelo nome do serviço, na rede interna |
| `OLLAMA_MODELO` | `bula-clara` | O modelo criado no build da imagem do Ollama |
| `BULA_AQUECER` | `1` | Carrega tudo antes do primeiro pedido |
| `BULA_FALAR` | `0` | Desliga o `/falar` |
| `HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE` | `1` | Nunca tenta baixar modelo |
| `HF_HUB_DISABLE_TELEMETRY`, `ANONYMIZED_TELEMETRY` | `1`, `False` | Sem telemetria do Hugging Face nem do Chroma |
| `BULA_ORIGENS_PERMITIDAS` | a origem do app (vem do `.env`) | CORS |

As dependências Python vêm de locks com hash (`docker/requirements-producao.lock`, gerados por
`scripts/gerar_locks.sh`): um pacote alterado no PyPI faz o build falhar.

## CI/CD

```mermaid
flowchart TB
    PR(["PR ou push na dev ou na main"]) --> CI["CI<br/>PR para main só vem da dev<br/>pytest com Tesseract · TF-IDF, sem modelo<br/>frontend: tokens e contraste, lint, tipos,<br/>testes das stories com axe, Storybook<br/>app web: testes, build, orçamento de JS,<br/>Playwright com axe, ponta a ponta<br/>contra a API com o LLM mock"]
    PR --> DOCB["Docs<br/>mkdocs build --strict + Storybook"]
    PRI(["PR que mexe na ingestão"]) --> ING
    MAIN(["merge na main"]) --> IMG
    MAIN --> DOCS["Docs<br/>build e publicação no GitHub Pages"]
    SEG(["segunda, 6h UTC"]) --> IMG
    SEG --> ING["Ingestão Incremental<br/>tests/fixtures · TF-IDF · sem índice<br/>manifesto e relatório como artefato"]
    CRON(["a cada 30 min"]) --> SA["Produção no ar<br/>GET /api/saude, 2 tentativas<br/>abre ou fecha a issue producao-fora-do-ar"]
    subgraph IMG["Imagens e deploy"]
        T["pytest"] --> BLD["build das 2 imagens<br/>cache do Actions por imagem"]
        BLD --> TRV["Trivy · falha com CVE<br/>CRITICAL que tem correção"]
        TRV --> PUSH["push no GHCR<br/>sha-commit e main"]
        PUSH --> DEP["deploy por SSH<br/>environment producao"]
        DEP --> SMK["smoke_producao.sh"]
    end
```

O build de segunda-feira existe para as imagens receberem as correções de segurança das bases mesmo sem commit novo. O
Dependabot abre PRs para as Actions, o pip, o npm e as imagens Docker.

O mesmo workflow roda também no repositório de entrega da disciplina: lá ele publica as imagens no GHCR da organização
de lá, e o deploy fica desligado (sem os secrets do environment `producao`), então a VM continua recebendo só daqui.

## Deploy

O GitHub Actions entra na VM por SSH como o usuário `deploy`, com uma chave que **só consegue rodar o `deploy.sh`**
(`command=` no `authorized_keys`, sem terminal, sem redirecionamento de porta). O script não recebe nada de quem
chama: ele mesmo lê o commit da `main` no repositório público.

```mermaid
sequenceDiagram
    autonumber
    participant GA as GitHub Actions
    participant VM as VM · deploy.sh
    participant GH as GitHub
    participant REG as GHCR
    participant C as Contêineres
    GA->>VM: ssh deploy@VM, sem comando
    Note over VM: flock: um deploy por vez
    VM->>GH: git ls-remote · commit da main
    VM->>GH: baixa compose.prod.yml e Caddyfile<br/>daquele commit
    Note over VM: guarda os digests das imagens<br/>que estão rodando e os arquivos atuais
    VM->>REG: docker compose pull · sha-commit
    VM->>C: up -d · caddy reload
    loop até 72 vezes, a cada 5 s
        VM->>C: GET https://domínio/api/saude<br/>resolvido para 127.0.0.1
    end
    alt respondeu
        VM->>VM: docker image prune
        VM-->>GA: No ar: sha-commit
        GA->>C: smoke_producao.sh
    else não respondeu em 6 min
        VM->>C: volta os arquivos anteriores e<br/>sobe as imagens pelo digest
        VM-->>GA: falha · job vermelho
    end
```

A volta usa o **digest**, não a tag: a tag `sha-<commit>` pode ter sido reconstruída pelo build semanal. Uma imagem
carregada à mão (`docker load`) não tem digest de registro, e nesse caso não há para onde voltar.

O teste de fumaça (`scripts/smoke_producao.sh`) confere, contra a produção:

- `/api/saude` responde `ok`;
- `/api/perguntar` devolve uma resposta do tipo `resposta` para "Para que serve a losartana?";
- o CORS libera a origem do app e **não** libera outra origem;
- os cabeçalhos `Strict-Transport-Security`, `X-Content-Type-Options`, `Referrer-Policy` e `Cache-Control` estão lá,
  e o `Server` não;
- fora do `/api` a resposta é `404`, e o `/falar` está desligado.

## Operação

| Situação | O que acontece |
|---|---|
| A API ou o Ollama caem | O Compose reinicia o contêiner. Enquanto isso, o app mostra o erro de conexão |
| Falta memória | O swap segura o pico; os limites por contêiner evitam que um derrube o outro |
| Muita gente ao mesmo tempo | A fila devolve `503` e o app pede para tentar de novo. Os créditos de CPU da série B se esgotam e as respostas ficam mais lentas |
| Deploy quebrado | O `deploy.sh` volta para a versão anterior e o job fica vermelho |
| A VM some ou é comprometida | Não há estado para recuperar. Criar outra VM, rodar o `deploy/preparar-vm.sh` e refazer o último deploy |
| O crédito chega a 50% ou 80% | Alerta de orçamento por e-mail |
| O crédito acaba | A Azure para a VM. Nada é cobrado, e o app fica sem resposta |

Os logs (`docker compose logs` na VM) têm só linhas técnicas: método, rota genérica, status e tempo.

### Medição na VM

Com o modelo base e 20 perguntas seguidas, uma de cada vez:

| Medida | Valor |
|---|---|
| RAM em repouso (api / ollama / caddy) | 1,5 GB / 1,1 GB / 14 MB |
| RAM depois das 20 perguntas | api 0,7 GB · ollama 1,56 GB · caddy 14 MB · 0,9 GB da VM em swap |
| Tempo do `/perguntar` | mediana 25,6 s · p90 42 s · máximo 64,5 s |
| Onde vai o tempo | Ler o contexto (700 a 1.600 tokens) a ~41 tokens/s e gerar a ~8 tokens/s |
| Efeito do `num_thread 2` | Um pedido de 1.300 tokens caiu de ~40 s para ~35 s |

## Preparar uma VM nova

`deploy/preparar-vm.sh <chave pública do deploy> <origem do app>`, como root, numa VM Ubuntu nova:

1. Atualiza os pacotes e liga as atualizações de segurança automáticas (`unattended-upgrades`).
2. Instala o Docker do repositório oficial, com logs limitados a 10 MB × 3.
3. Cria o swap de 2 GB.
4. Configura o `ufw` (só 22, 80 e 443), SSH só por chave, sem root e sem senha, e o `fail2ban`.
5. Cria o usuário `deploy`, preso ao `deploy.sh` instalado em `/usr/local/bin/bula-clara-deploy`.
6. Escreve o `/opt/bula-clara/config.env` com a origem do app.

## Rodar localmente com Docker

O `compose.yaml` da raiz é o ambiente de desenvolvimento: a API no alvo `dev` (código montado, `--reload`) e o Ollama
oficial com o `qwen2.5:1.5b`. Os comandos estão em [Como rodar](como-rodar.md#com-docker).
