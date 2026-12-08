# Visão geral da arquitetura

O Bula Clara tem três partes que rodam em lugares diferentes: o app (um PWA em React, servido pela Vercel), a API
(FastAPI, com os seis agentes, a busca e o OCR e a voz) e o modelo de linguagem (Ollama). A API e o Ollama rodam numa
VM na Azure, atrás do Caddy. Esta página mostra como as partes se ligam. Cada uma tem a sua página com o detalhe:

| Assunto | Página |
|---|---|
| Rotas, limites, fila e contrato da resposta | [API](api.md) |
| O que cada agente faz, com as regras e os limiares | [Agentes](agentes.md) |
| OCR da caixa e transcrição da voz | [Foto e voz](foto-e-voz.md) |
| Como as bulas viram trechos no índice | [Bulas e ingestão](bulas-e-ingestao.md) |
| Modelo, prompt e LoRA | [Modelo e LoRA](modelo.md) |
| VM, contêineres, imagens, CI/CD e deploy | [Infraestrutura e deploy](infraestrutura.md) |
| Controles de segurança e privacidade | [Segurança e privacidade](seguranca.md) |
| App, design system e acessibilidade | [App e design system](frontend.md) |
| Requisitos, capacidade e decisões | [System design](system-design.md) |

## Contexto

Quem usa, o que entra e o que sai. As bulas são baixadas do Bulário Eletrônico da ANVISA por um script e versionadas
no repositório: em produção, o sistema não fala com a ANVISA nem com nenhum outro serviço.

```mermaid
flowchart TB
    P([Pessoa que toma remédio<br/>celular ou computador])
    subgraph BC["Bula Clara"]
        APP[App web PWA]
        BACK[API + agentes + Ollama<br/>VM na Azure]
    end
    ANVISA[(Bulário Eletrônico da ANVISA<br/>PDFs das bulas do paciente)]
    DA[(Dados Abertos da ANVISA<br/>DADOS_ABERTOS_MEDICAMENTOS.csv)]
    REPO[(Repositório no GitHub<br/>data/bulas/*.pdf + metadados.json)]
    PROF([Farmacêutico ou médico])
    EMERG([SAMU 192 · Disque-Intoxicação 0800 722 6001<br/>CVV 188])

    P -->|pergunta digitada, foto da caixa<br/>ou pergunta falada| APP
    APP -->|resposta curta, explicação,<br/>interações e fontes| P
    APP <-->|HTTPS · JSON e multipart| BACK
    ANVISA -->|scripts/baixar_bulas.py<br/>feito pelo grupo, fora da produção| REPO
    DA -->|bula_clara/catalogo.py<br/>catálogo e status de cada remédio| REPO
    REPO -->|bulas entram na imagem<br/>no build| BACK
    BC -.->|mudança de dose, grupo especial,<br/>informação fora da bula| PROF
    BC -.->|intoxicação, overdose,<br/>autolesão| EMERG
```

## Contêineres e rede

Cada seta tem o protocolo e a porta. O navegador baixa o app da Vercel e depois fala **direto** com a VM: a pergunta,
a foto e o áudio não passam pela Vercel. Na VM, o Caddy é o único contêiner com porta publicada; a API e o Ollama
estão numa rede Docker interna sem saída para a internet.

```mermaid
flowchart TB
    subgraph NAV["Navegador da pessoa"]
        PWA["App React 19 · React Router 7<br/>TanStack Query · zod"]
        SW["Service worker Workbox<br/>cache só do shell estático"]
    end
    subgraph VERCEL["Vercel · bula-clara.vercel.app"]
        DIST["apps/web/dist<br/>HTML, JS, CSS, fontes, ícones<br/>CSP e cabeçalhos do vercel.json"]
    end
    subgraph VM["VM Azure Standard_B2ls_v2 · Spain Central · Ubuntu · ufw: 22, 80, 443"]
        subgraph BORDA["rede borda · bridge"]
            CADDY["caddy · caddy:2-alpine<br/>portas 80, 443/tcp, 443/udp<br/>TLS automático · corpo até 6 MB"]
        end
        subgraph INTERNA["rede interna · 172.28.0.0/24 · internal: true, sem saída"]
            CIP["caddy em 172.28.0.2"]
            API["api · uvicorn :8000 · 1 worker<br/>FastAPI · 6 agentes · ChromaDB em /tmp<br/>MiniLM · Tesseract · Whisper small"]
            OLL["ollama · :11434<br/>modelo bula-clara<br/>Qwen2.5-1.5B + LoRA · GGUF Q4_K_M"]
        end
    end
    GHCR[("ghcr.io/bula-clara-unb<br/>bula-clara-api · bula-clara-ollama<br/>tag sha-commit")]
    GHA["GitHub Actions<br/>Imagens e deploy"]

    DIST -->|"HTTPS 443 · GET do app"| PWA
    PWA -->|"HTTPS 443 · fetch /api/...<br/>origem liberada pelo CORS"| CADDY
    CADDY --- CIP
    CIP -->|"HTTP :8000 · handle_path /api/*<br/>tira o /api · X-Forwarded-For"| API
    API -->|"HTTP :11434 · POST /api/chat<br/>temperature 0 · num_predict 220"| OLL
    GHA -->|"SSH · usuário deploy<br/>só roda o deploy.sh"| VM
    GHA -->|"push das imagens"| GHCR
    GHCR -->|"pull pelo host"| VM
```

| Contêiner | Imagem | Porta | Rede | Memória | O que roda |
|---|---|---|---|---|---|
| `caddy` | `caddy:2-alpine` (fixada por digest) | 80, 443/tcp, 443/udp publicadas | `borda` e `interna` (IP fixo `172.28.0.2`) | 128 MB | Proxy reverso, TLS, cabeçalhos |
| `api` | `ghcr.io/bula-clara-unb/bula-clara-api:sha-<commit>` | 8000, só na rede interna | `interna` | 2.000 MB | FastAPI, agentes, ChromaDB, embeddings, OCR, Whisper |
| `ollama` | `ghcr.io/bula-clara-unb/bula-clara-ollama:sha-<commit>` | 11434, só na rede interna | `interna` | 1.800 MB | Ollama 0.40 com o modelo `bula-clara` |

Limites, volumes, healthchecks e o deploy estão em [Infraestrutura e deploy](infraestrutura.md).

## Mapa do código

| Pasta | O que tem |
|---|---|
| `bula_clara/api.py` | A API: rotas, middlewares, fila e limite por IP (estes em `protecao.py`), leitura segura de uploads (`uploads.py`) |
| `bula_clara/contrato.py` | O contrato com o app (Pydantic). O mesmo contrato, em zod, está em `frontend/apps/web/src/dados/contrato.ts` |
| `bula_clara/agentes/` | Um arquivo por agente, a `Consulta` compartilhada (`base.py`) e o `Orquestrador` |
| `bula_clara/multimodal/` | OCR (`ocr.py`) e voz (`voz.py`) |
| `bula_clara/secoes.py`, `ingestao.py`, `pipeline_ingestao.py` | Segmentação nas 9 seções, trechos e pipeline incremental |
| `bula_clara/recuperador.py` | ChromaDB com embeddings, e TF-IDF como reserva |
| `bula_clara/llm.py`, `prompts.py` | Backends do modelo (`hf`, `ollama`, `mock`) e os prompts |
| `bula_clara/conhecimento.py` | Nomes comerciais (apelidos) e classes terapêuticas usadas nas interações |
| `scripts/` | Download e validação das bulas, dataset e treino do LoRA, exportação para GGUF, avaliação, smoke test |
| `frontend/packages/tokens` | Tokens do design system (Style Dictionary) |
| `frontend/packages/ui` | Componentes (React Aria) e o Storybook |
| `frontend/apps/web` | O app |
| `docker/` | Dockerfiles da API e do Ollama, scripts de início e de criação do modelo, locks de dependências |
| `deploy/` | `compose.prod.yml`, `Caddyfile`, `deploy.sh` e `preparar-vm.sh` |
| `.github/workflows/` | CI, imagens e deploy, ingestão incremental, monitoramento e este site |
