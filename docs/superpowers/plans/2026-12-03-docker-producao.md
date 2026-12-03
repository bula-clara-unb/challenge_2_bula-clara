# Docker e produção (#29): plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Colocar o Bula Clara em containers (dev e produção) e no ar: API e LLM numa VM da Azure atrás do Caddy, app na Vercel, deploy automático a partir da `main`.

**Architecture:** A spec é o `docs/docker.md`. Leia a spec inteira antes de começar. Três fases na mesma branch e num PR só, aberto no fim:
1. ambiente de dev com `docker compose`;
2. imagens de produção, mudanças na API e CI publicando no GHCR;
3. VM, Caddy, deploy, Vercel e monitoramento.

A API ganha um módulo novo, `bula_clara/protecao.py` (fila da LLM e limite por IP). O resto das mudanças fica no `api.py`, no `config.py` e em arquivos de infraestrutura (`docker/`, `deploy/`, `.github/`).

**Tech Stack:** Docker / Compose v2, BuildKit, `uv pip compile`, FastAPI/Starlette, Ollama, Caddy 2, GitHub Actions (buildx, GHCR, Trivy), Vercel, Ubuntu 24.04 na Azure (`Standard_B2ls_v2`, Spain Central).

---

## Antes de começar

- **Branch:** tudo na `docs/spec-docker`, que já tem a spec (`docs/docker.md`) e as mudanças no `docs/etica.md` e no `docs/app-web.md`, ainda sem commit. A Tarefa 0 renomeia a branch para `feat/docker-producao` e faz o primeiro commit.
- **Commits:** só com a autorização do usuário ([[commit-rules]]). Mensagens em português, com `(#29)`, sem co-autor e sem rodapé. Push e PR só no fim (Tarefa 27).
- **Docker Desktop** ligado, com "Use Rosetta for x86_64/amd64 emulation" marcado (Settings → General) e pelo menos 15 GB livres. Confira com `docker version`.
- **uv** instalado (`uv --version`, já tem no Mac do usuário).
- **Python para os testes:** o `.venv` do worktree `.claude/worktrees/app-backend` tem as dependências leves do CI. Nas tarefas, `PY` é esse Python:
  ```bash
  PY=/Users/matheusperillo/dev/challenge_2_bula-clara/.claude/worktrees/app-backend/.venv/bin/python
  ```
  Se ele não existir, crie um: `python3.12 -m venv .venv && .venv/bin/pip install pytest pypdf scikit-learn pydantic fastapi requests pillow pytesseract python-multipart httpx uvicorn` (é o conjunto do CI).
- **Acesso à VM:** `ssh -i ~/.ssh/id_ed25519_bula_clara azureuser@bula-clara.spaincentral.cloudapp.azure.com` (chave do administrador, fora do repositório).
- **Testes da API:** sempre com `BULA_RECUPERADOR=tfidf`, como no CI.

## Mapa de arquivos

| Arquivo | O que faz |
|---|---|
| `requirements.txt` | Núcleo da API, sem `peft`, `accelerate`, `pytest` e `httpx` |
| `requirements-treino.txt` (novo) | `peft` e `accelerate`, só para o treino |
| `requirements-dev.txt` (novo) | `pytest` e `httpx` |
| `scripts/gerar_locks.sh` (novo) | Gera `docker/requirements-producao.lock` e `docker/requirements-dev.lock` |
| `docker/api.Dockerfile` (novo) | Imagem da API: alvos `base`, `dev`, `dados` e `producao` |
| `docker/preparar.sh` (novo) | Ingestão e índice no dev (`docker compose run --rm api preparar`) |
| `docker/iniciar-api.sh` (novo) | Início da API em produção: copia o índice para o `/tmp` e sobe o uvicorn |
| `docker/ollama.Dockerfile` (novo) | Imagem do Ollama com o modelo `bula-clara` dentro |
| `docker/criar-modelo.sh` (novo) | Monta o modelo no build da imagem do Ollama |
| `docker/Modelfile.parametros` (novo) | Parâmetros do modelo, iguais aos do backend HF |
| `.dockerignore` (novo) | Contexto de build enxuto |
| `compose.yaml` (novo) | Compose de dev |
| `deploy/compose.prod.yml` (novo) | Compose de produção |
| `deploy/Caddyfile` (novo) | Proxy, HTTPS e cabeçalhos |
| `deploy/preparar-vm.sh` (novo) | Configura a VM (pode rodar de novo) |
| `deploy/deploy.sh` (novo) | O deploy, preso à chave do GitHub Actions |
| `scripts/smoke_producao.sh` (novo) | Confere a produção de fora |
| `scripts/medir_producao.py` (novo) | Mede o tempo de resposta na VM |
| `scripts/exportar_gguf.sh` (novo) | LoRA → GGUF `q4_K_M`, no Colab |
| `bula_clara/protecao.py` (novo) | `Fila`, `Ocupado` e `LimitePorIP` |
| `bula_clara/config.py` | Variáveis novas de produção e `BULA_INDICE` |
| `bula_clara/api.py` | Fila, limite por IP, log sem conteúdo, CORS, aquecimento e `/falar` |
| `bula_clara/llm.py` | `repeat_penalty` no Ollama |
| `bula_clara/multimodal/voz.py` | Sem `mktemp` |
| `tests/conftest.py` (novo) | Limite por IP desligado nos testes |
| `tests/test_protecao.py`, `tests/test_api_producao.py`, `tests/test_llm.py`, `tests/test_config.py` (novos) | Testes |
| `frontend/apps/web/src/dados/cliente.ts` | `urlDaApi` com `VITE_API_URL` |
| `frontend/apps/web/src/vite-env.d.ts` | Tipo do `VITE_API_URL` |
| `frontend/apps/web/playwright.ponta-a-ponta.config.ts` | `BULA_LIMITE_POR_IP=0` no uvicorn do e2e |
| `frontend/apps/web/src/rotas/Sobre/Sobre.tsx` e `frontend/packages/ui/src/docs/3-conteudo-e-voz/3-TextosDaInterface.mdx` | Texto de privacidade (Espanha) |
| `frontend/vercel.json` (novo) | Build e cabeçalhos na Vercel |
| `.github/workflows/imagens.yml` (novo) | Testes, imagens, Trivy, GHCR, deploy e smoke test |
| `.github/workflows/saude.yml` (novo) | Monitor a cada 30 min |
| `.github/dependabot.yml` (novo) | Atualizações semanais para a `dev` |
| `README.md`, `docs/treino-lora.md`, `docs/docker.md` | Documentação |

---

## Tarefa 0: branch e primeiro commit

**Files:** nenhum novo.

- [ ] **Passo 1: renomear a branch**

```bash
cd /Users/matheusperillo/dev/challenge_2_bula-clara
git branch -m docs/spec-docker feat/docker-producao
git status -sb
```
Esperado: `## feat/docker-producao`, com `docs/docker.md` e o plano como novos e `docs/etica.md` e `docs/app-web.md` alterados.

- [ ] **Passo 2: commit da spec e do plano**

```bash
git add docs/docker.md docs/etica.md docs/app-web.md docs/superpowers/plans/2026-12-03-docker-producao.md
git commit -m "docs: spec do Docker e da produção, ética corrigida e plano de implementação (#29)"
```

---

# Fase 1: desenvolvimento

## Tarefa 1: separar os requirements e gerar os locks

**Files:**
- Modify: `requirements.txt`
- Create: `requirements-treino.txt`, `requirements-dev.txt`, `scripts/gerar_locks.sh`, `docker/requirements-producao.lock`, `docker/requirements-dev.lock`

- [ ] **Passo 1: `requirements.txt` só com o núcleo**

Só tirar linhas, sem mexer nas outras: apagar `peft>=0.12`, `accelerate>=0.33`, o comentário `# testes`, `pytest>=8` e `httpx>=0.27`. Trocar `# LLM local + fine-tuning` por `# LLM local (backend hf) e embeddings` e o comentário da primeira linha por:
```text
# núcleo (RAG + multiagentes + API). Treino: requirements-treino.txt. Testes: requirements-dev.txt.
# As imagens Docker usam os locks de docker/ (scripts/gerar_locks.sh).
```
Conferir com `git diff requirements.txt`: só linhas removidas e os dois comentários.

- [ ] **Passo 2: `requirements-treino.txt` e `requirements-dev.txt`**

`requirements-treino.txt`:
```text
# Fine-tuning LoRA (Colab, scripts/treinar_lora.py e scripts/exportar_gguf.sh). Instalar além do requirements.txt.
-r requirements.txt
peft>=0.12
accelerate>=0.33
```

`requirements-dev.txt`:
```text
# Testes. Instalar além do requirements.txt.
pytest>=8
httpx>=0.27            # TestClient do FastAPI
```

- [ ] **Passo 3: `scripts/gerar_locks.sh`**

```bash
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
```

- [ ] **Passo 4: gerar e conferir**

```bash
mkdir -p docker && chmod +x scripts/gerar_locks.sh && scripts/gerar_locks.sh
grep -E "^torch==" docker/requirements-producao.lock
grep -cE "nvidia" docker/requirements-producao.lock || true
grep -E "^pytest==" docker/requirements-dev.lock
```
Esperado: `torch==2.x.x+cpu`, `0` linhas com `nvidia` e o `pytest` só no lock de dev. Se o torch vier sem `+cpu`, ou se aparecer `nvidia-*`, o índice de CPU não foi usado. Nesse caso, confira o `--extra-index-url` antes de seguir.

- [ ] **Passo 5: conferir quem usava os requirements**

```bash
grep -rn "requirements" README.md docs/treino-lora.md notebooks/treino_colab.ipynb .github/workflows/*.yml | grep -v docker.md
```
Onde o treino instalava `requirements.txt` esperando `peft` (README, `docs/treino-lora.md`, notebook), trocar por `requirements-treino.txt`. Onde o README manda rodar `pytest`, acrescentar `pip install -r requirements-dev.txt`. O CI instala uma lista própria e não muda.

- [ ] **Passo 6: commit**

```bash
git add requirements*.txt scripts/gerar_locks.sh docker/requirements-producao.lock docker/requirements-dev.lock README.md docs/treino-lora.md notebooks/treino_colab.ipynb
git commit -m "build: separa requirements de treino e de testes e gera os locks das imagens (#29)"
```

## Tarefa 2: imagem da API (alvos base e dev)

**Files:**
- Create: `docker/api.Dockerfile`, `docker/preparar.sh`, `.dockerignore`

- [ ] **Passo 1: digest da imagem base**

```bash
docker buildx imagetools inspect python:3.12-slim-bookworm | grep -m1 Digest
```
Anote o `sha256:…` e use no lugar de `DIGEST_PYTHON` abaixo.

- [ ] **Passo 2: `docker/api.Dockerfile` (só `base` e `dev` por enquanto)**

```dockerfile
# syntax=docker/dockerfile:1.7
# Imagem da API do Bula Clara (docs/docker.md, "Imagem da API").
# Alvos: dev (compose.yaml, código montado) e producao (dados e modelos dentro, Tarefa 14).
FROM python:3.12-slim-bookworm@DIGEST_PYTHON AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-por libgomp1 \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY docker/requirements-producao.lock /tmp/requirements-producao.lock
RUN pip install --require-hashes --no-deps \
      --extra-index-url https://download.pytorch.org/whl/cpu \
      -r /tmp/requirements-producao.lock

FROM base AS dev
COPY docker/requirements-dev.lock /tmp/requirements-dev.lock
RUN pip install --require-hashes --no-deps \
      --extra-index-url https://download.pytorch.org/whl/cpu \
      -r /tmp/requirements-dev.lock
COPY docker/preparar.sh /usr/local/bin/preparar
ENV HF_HOME=/cache/hf \
    HF_HUB_DISABLE_TELEMETRY=1 \
    ANONYMIZED_TELEMETRY=False
CMD ["uvicorn", "bula_clara.api:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

- [ ] **Passo 3: `docker/preparar.sh`**

```sh
#!/bin/sh
# Prepara os dados no dev (docs/docker.md, fase 1): ingestão das bulas que estão no git e índice do Chroma.
# Uso: docker compose run --rm api preparar
set -eu
python -m bula_clara.pipeline_ingestao --falhar-em-quarentena "$@"
echo "Pronto: chunks e índice em data/."
```
```bash
chmod +x docker/preparar.sh
```

- [ ] **Passo 4: `.dockerignore`**

```text
# Só o que as imagens usam (docs/docker.md). O dev monta o código pelo volume.
*
!bula_clara/
!data/bulas/
!docker/
!requirements*.txt
**/__pycache__
**/*.pyc
```

- [ ] **Passo 5: build do alvo dev**

```bash
docker build --platform linux/amd64 -f docker/api.Dockerfile --target dev -t bula-clara-api:dev .
```
Esperado: termina sem erro. Na primeira vez leva uns 10–20 minutos no Mac, por causa da emulação.

- [ ] **Passo 6: commit**

```bash
git add docker/api.Dockerfile docker/preparar.sh .dockerignore
git commit -m "build: imagem da API para o desenvolvimento (#29)"
```

## Tarefa 3: compose de dev

**Files:**
- Create: `compose.yaml`

- [ ] **Passo 1: versão do Ollama**

```bash
gh api repos/ollama/ollama/releases/latest -q .tag_name
docker buildx imagetools inspect ollama/ollama:<tag sem o v> | grep -m1 Digest
```
Use a tag e o digest no lugar de `VERSAO_OLLAMA@DIGEST_OLLAMA` (exemplo: `0.13.1@sha256:…`). A mesma referência vai para a Tarefa 15.

- [ ] **Passo 2: `compose.yaml`**

```yaml
# Desenvolvimento do Bula Clara (docs/docker.md, fase 1).
#   docker compose run --rm api preparar       # primeira vez: ingestão e índice com as bulas do git
#   docker compose up                           # API em http://127.0.0.1:8000 com o Ollama
#   BULA_LLM=mock docker compose up --no-deps api   # sem o Ollama (pouca memória)
#   docker compose run --rm --no-deps -e BULA_RECUPERADOR=tfidf api pytest -q
name: bula-clara-dev

services:
  api:
    build:
      context: .
      dockerfile: docker/api.Dockerfile
      target: dev
    # Os locks são de Linux x86_64: no Mac com chip Apple, roda pela emulação do Docker Desktop.
    platform: linux/amd64
    ports:
      - "127.0.0.1:8000:8000"
    volumes:
      - .:/app
      - hf-cache:/cache/hf
    environment:
      BULA_LLM: ${BULA_LLM:-ollama}
      OLLAMA_URL: http://ollama:11434
      OLLAMA_MODELO: qwen2.5:1.5b
    depends_on:
      modelo:
        condition: service_completed_successfully
        required: false

  ollama:
    image: ollama/ollama:VERSAO_OLLAMA@DIGEST_OLLAMA
    volumes:
      - ollama:/root/.ollama
    healthcheck:
      test: ["CMD", "ollama", "list"]
      interval: 5s
      timeout: 5s
      retries: 20

  # Baixa o modelo base uma vez e termina.
  modelo:
    image: ollama/ollama:VERSAO_OLLAMA@DIGEST_OLLAMA
    environment:
      OLLAMA_HOST: ollama:11434
    entrypoint: ["ollama", "pull", "qwen2.5:1.5b"]
    depends_on:
      ollama:
        condition: service_healthy
    restart: "no"

volumes:
  hf-cache:
  ollama:
```

- [ ] **Passo 3: subir e preparar**

```bash
docker compose run --rm api preparar
```
Esperado: o relatório da ingestão com 54 aprovadas e o índice criado em `data/indice/`. Na primeira vez, o modelo de embeddings é baixado para o volume `hf-cache`.

```bash
docker compose up -d
sleep 60
curl -fsS http://127.0.0.1:8000/saude
curl -fsS -X POST http://127.0.0.1:8000/perguntar -H 'Content-Type: application/json' \
  -d '{"pergunta":"Para que serve a losartana?"}'
```
Esperado: `/saude` com `"llm":"ollama:qwen2.5:1.5b"`, e `/perguntar` com `"tipo":"resposta"`. A primeira resposta pode levar mais de um minuto pela emulação.

- [ ] **Passo 4: testes dentro do container**

```bash
docker compose run --rm --no-deps -e BULA_RECUPERADOR=tfidf api pytest -q
```
Esperado: todos passam, como no CI.

- [ ] **Passo 5: modo leve**

```bash
docker compose down
BULA_LLM=mock docker compose up -d --no-deps api && sleep 20
curl -fsS http://127.0.0.1:8000/saude | grep '"llm":"mock"'
docker compose down
```

- [ ] **Passo 6: commit**

```bash
git add compose.yaml
git commit -m "build: compose de desenvolvimento com a API e o Ollama (#29)"
```

## Tarefa 4: README do Docker

**Files:**
- Modify: `README.md` (depois da seção "Rodar (resumo)")

- [ ] **Passo 1: seção nova**

Inserir logo depois do bloco "Rodar (resumo)" (antes do aviso "⚠️ Projeto acadêmico"):

````markdown
## Rodar com Docker

Sem instalar Python, Tesseract nem torch (detalhes em [`docs/docker.md`](docs/docker.md)):

```bash
docker compose run --rm api preparar        # primeira vez: ingestão das bulas e índice
docker compose up                            # API em http://127.0.0.1:8000, com o Ollama
docker compose run --rm --no-deps -e BULA_RECUPERADOR=tfidf api pytest -q
BULA_LLM=mock docker compose up --no-deps api   # sem o Ollama, para máquinas com pouca memória
```

No Mac com chip Apple, ligue "Use Rosetta for x86_64/amd64 emulation" no Docker Desktop: a imagem é a
mesma da produção (Linux x86_64). O app continua com `pnpm dev` em `frontend/` e fala com a API pela porta 8000.
````

- [ ] **Passo 2: commit**

```bash
git add README.md
git commit -m "docs: como rodar o projeto com Docker (#29)"
```

**Fase 1 pronta quando:** os passos 3–5 da Tarefa 3 passaram.

---

# Fase 2: imagens de produção e CI

## Tarefa 5: configuração nova e testes sem limite por IP

**Files:**
- Modify: `bula_clara/config.py`
- Create: `tests/conftest.py`, `tests/test_config.py`

- [ ] **Passo 1: teste que falha**

`tests/test_config.py`:
```python
import importlib

from bula_clara import config


def test_pasta_do_indice_pode_vir_do_ambiente(monkeypatch):
    """Em produção o índice é copiado para o /tmp, porque o container é só leitura (docs/docker.md)."""
    monkeypatch.setenv("BULA_INDICE", "/tmp/indice-teste")
    try:
        importlib.reload(config)
        assert str(config.PASTA_INDICE) == "/tmp/indice-teste"
    finally:
        monkeypatch.delenv("BULA_INDICE")
        importlib.reload(config)


def test_padroes_de_producao():
    assert config.ORIGENS_PERMITIDAS == []
    assert config.LIMITE_PESADO_POR_MINUTO == 60
    assert config.LIMITE_LEVE_POR_MINUTO == 300
    assert config.FILA_EXECUTANDO == 1 and config.FILA_ESPERANDO == 3
    assert config.FALAR is True          # a imagem de produção define BULA_FALAR=0
    assert config.AQUECER is False       # a imagem de produção define BULA_AQUECER=1
    assert config.LIMITE_POR_IP is False  # desligado pelo tests/conftest.py; o padrão é ligado
```

- [ ] **Passo 2: rodar e ver falhar**

```bash
BULA_RECUPERADOR=tfidf $PY -m pytest tests/test_config.py -q
```
Esperado: FAIL, com `AttributeError` nos atributos novos.

- [ ] **Passo 3: `tests/conftest.py`**

```python
"""Configuração comum dos testes."""
import os

# O limite por IP conta todos os pedidos do TestClient como um IP só: com ele ligado, a suíte inteira
# bateria no limite. Os testes do limite ligam de novo pelo config (tests/test_api_producao.py).
os.environ.setdefault("BULA_LIMITE_POR_IP", "0")
```

- [ ] **Passo 4: `config.py`**

Trocar a linha `PASTA_INDICE = DADOS / "indice"         # ChromaDB persistente` por:
```python
PASTA_INDICE = Path(os.getenv("BULA_INDICE", DADOS / "indice"))   # ChromaDB persistente (em produção, no /tmp)
```

E acrescentar no fim do arquivo:
```python
# ---------------- Produção (#29, docs/docker.md) ----------------
# Origem do app na Vercel, separadas por vírgula. Vazio: sem CORS (o dev usa o proxy do Vite, mesma origem).
ORIGENS_PERMITIDAS = [o.strip() for o in os.getenv("BULA_ORIGENS_PERMITIDAS", "").split(",") if o.strip()]
# Limite por IP: só contra um cliente descontrolado. Folgado de propósito, porque uma turma inteira no Wi-Fi da
# UnB sai por um IP só. Quem segura a VM numa rajada é a fila da LLM, logo abaixo.
LIMITE_POR_IP = os.getenv("BULA_LIMITE_POR_IP", "1") == "1"
LIMITE_PESADO_POR_MINUTO = int(os.getenv("BULA_LIMITE_PESADO_POR_MINUTO", "60"))
LIMITE_LEVE_POR_MINUTO = int(os.getenv("BULA_LIMITE_LEVE_POR_MINUTO", "300"))
# Fila das rotas pesadas (LLM, OCR, Whisper): uma por vez, até 3 esperando; depois disso, 503.
FILA_EXECUTANDO = 1
FILA_ESPERANDO = int(os.getenv("BULA_FILA_ESPERANDO", "3"))
# O /falar (pyttsx3) fica desligado na imagem de produção: o app fala pela voz do aparelho.
FALAR = os.getenv("BULA_FALAR", "1") == "1"
# Carregar o índice, a LLM e o Whisper antes de aceitar pedidos (ligado só na imagem de produção).
AQUECER = os.getenv("BULA_AQUECER") == "1"
```

- [ ] **Passo 5: rodar e ver passar**

```bash
BULA_RECUPERADOR=tfidf $PY -m pytest tests/test_config.py -q && BULA_RECUPERADOR=tfidf $PY -m pytest -q
```
Esperado: tudo passa.

- [ ] **Passo 6: commit**

```bash
git add bula_clara/config.py tests/conftest.py tests/test_config.py
git commit -m "feat: configuração de produção e índice com caminho próprio (#29)"
```

## Tarefa 6: fila e limite por IP (`protecao.py`)

**Files:**
- Create: `bula_clara/protecao.py`, `tests/test_protecao.py`

- [ ] **Passo 1: testes que falham**

`tests/test_protecao.py`:
```python
import threading
import time

import pytest

from bula_clara.protecao import Fila, LimitePorIP, Ocupado


def _esperar(condicao, segundos=5):
    fim = time.monotonic() + segundos
    while time.monotonic() < fim:
        if condicao():
            return
        time.sleep(0.01)
    raise AssertionError("a condição não aconteceu a tempo")


def test_fila_um_por_vez_e_recusa_quando_lota():
    fila = Fila(executando=1, esperando=1)
    liberar, dentro = threading.Event(), threading.Event()

    def ocupar():
        with fila.vez():
            dentro.set()
            liberar.wait(5)

    t1 = threading.Thread(target=ocupar)
    t1.start()
    dentro.wait(5)
    t2 = threading.Thread(target=fila.executar, args=(lambda: None,))
    t2.start()
    _esperar(lambda: fila.dentro == 2)          # um executando, um esperando
    with pytest.raises(Ocupado):
        fila.executar(lambda: None)
    liberar.set()
    t1.join(5)
    t2.join(5)
    assert fila.dentro == 0
    assert fila.executar(lambda x: x * 2, 21) == 42


def test_fila_libera_a_vaga_mesmo_com_erro():
    fila = Fila(executando=1, esperando=0)

    def falha():
        raise ValueError("quebrou")

    with pytest.raises(ValueError):
        fila.executar(falha)
    assert fila.executar(lambda: "ok") == "ok"


def test_fila_sem_vaga_nenhuma_recusa_na_hora():
    with pytest.raises(Ocupado):
        Fila(executando=0, esperando=0).executar(lambda: None)


def test_limite_conta_por_minuto_e_por_ip():
    agora = [0.0]
    limite = LimitePorIP(lambda: 2, relogio=lambda: agora[0])
    assert limite.permitir("1.1.1.1") is None
    assert limite.permitir("1.1.1.1") is None
    assert limite.permitir("1.1.1.1") == pytest.approx(60)
    assert limite.permitir("2.2.2.2") is None
    agora[0] = 30.0
    assert limite.permitir("1.1.1.1") == pytest.approx(30)
    agora[0] = 60.0
    assert limite.permitir("1.1.1.1") is None


def test_limite_le_o_valor_a_cada_pedido():
    valor = [1]
    limite = LimitePorIP(lambda: valor[0], relogio=lambda: 0.0)
    assert limite.permitir("a") is None
    assert limite.permitir("a") is not None
    valor[0] = 5
    assert limite.permitir("a") is None


def test_limite_esquece_ips_parados():
    agora = [0.0]
    limite = LimitePorIP(lambda: 5, relogio=lambda: agora[0], max_ips=2)
    limite.permitir("a")
    limite.permitir("b")
    agora[0] = 61.0
    limite.permitir("c")
    assert set(limite.ips()) == {"c"}


def test_zerar():
    limite = LimitePorIP(lambda: 1, relogio=lambda: 0.0)
    limite.permitir("a")
    limite.zerar()
    assert limite.permitir("a") is None
```

- [ ] **Passo 2: rodar e ver falhar**

```bash
$PY -m pytest tests/test_protecao.py -q
```
Esperado: FAIL com `ModuleNotFoundError: bula_clara.protecao`.

- [ ] **Passo 3: `bula_clara/protecao.py`**

```python
"""Proteções da API em produção (docs/docker.md, "Mudanças na API").

- Fila: as rotas pesadas (LLM, OCR, Whisper) rodam uma por vez, com poucos pedidos esperando. Passou disso,
  `Ocupado`, e a API responde 503. É o que segura a VM de 4 GB numa rajada, venha de um IP ou de muitos.
- LimitePorIP: janela deslizante de 60 s por IP, só contra um cliente descontrolado.

Os dois guardam tudo em memória: a API roda com um worker só.
"""
import threading
import time
from collections import deque
from collections.abc import Callable
from contextlib import contextmanager

JANELA = 60.0


class Ocupado(Exception):
    """A fila está cheia: a API responde 503 e o app mostra "tentar de novo"."""


class Fila:
    def __init__(self, executando: int, esperando: int):
        self._vagas = threading.Semaphore(max(executando, 0))
        self._trava = threading.Lock()
        self._limite = executando + esperando
        self.dentro = 0

    @contextmanager
    def vez(self):
        with self._trava:
            if self.dentro >= self._limite:
                raise Ocupado
            self.dentro += 1
        try:
            with self._vagas:
                yield
        finally:
            with self._trava:
                self.dentro -= 1

    def executar(self, fn: Callable, *args, **kwargs):
        with self.vez():
            return fn(*args, **kwargs)


class LimitePorIP:
    def __init__(self, por_minuto: Callable[[], int], relogio: Callable[[], float] = time.monotonic,
                 max_ips: int = 10_000):
        self._por_minuto = por_minuto
        self._relogio = relogio
        self._max_ips = max_ips
        self._pedidos: dict[str, deque[float]] = {}
        self._trava = threading.Lock()

    def permitir(self, ip: str) -> float | None:
        """None se pode seguir; senão, quantos segundos esperar."""
        agora = self._relogio()
        limite = self._por_minuto()
        with self._trava:
            if len(self._pedidos) >= self._max_ips:
                self._esquecer_parados(agora)
            fila = self._pedidos.setdefault(ip, deque())
            while fila and agora - fila[0] >= JANELA:
                fila.popleft()
            if limite <= 0:
                return JANELA
            if len(fila) >= limite:
                return JANELA - (agora - fila[0])
            fila.append(agora)
            return None

    def _esquecer_parados(self, agora: float) -> None:
        parados = [ip for ip, f in self._pedidos.items() if not f or agora - f[-1] >= JANELA]
        for ip in parados:
            del self._pedidos[ip]

    def ips(self) -> list[str]:
        with self._trava:
            return list(self._pedidos)

    def zerar(self) -> None:
        with self._trava:
            self._pedidos.clear()
```

- [ ] **Passo 4: rodar e ver passar**

```bash
$PY -m pytest tests/test_protecao.py -q
```
Esperado: 7 passed.

- [ ] **Passo 5: commit**

```bash
git add bula_clara/protecao.py tests/test_protecao.py
git commit -m "feat: fila das rotas pesadas e limite por IP (#29, #34)"
```

## Tarefa 7: fila, limite e log sem conteúdo na API

**Files:**
- Modify: `bula_clara/api.py`
- Create: `tests/test_api_producao.py`

- [ ] **Passo 1: testes que falham**

`tests/test_api_producao.py`:
```python
"""O que a API ganhou para ir ao ar (#29, docs/docker.md "Mudanças na API")."""
import logging
import os
from pathlib import Path

import pytest

os.environ.setdefault("BULA_RECUPERADOR", "tfidf")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from bula_clara import api, config, ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402
from bula_clara.protecao import Fila  # noqa: E402

FIX = Path(__file__).parent / "fixtures"
PERGUNTA = {"pergunta": "Para que serve a losartana?"}


@pytest.fixture(scope="module")
def orq(tmp_path_factory):
    chunks = ingestao.main(FIX, tmp_path_factory.mktemp("d") / "chunks.jsonl")
    return Orquestrador(llm=LLMMock(), chunks=chunks)


@pytest.fixture
def cliente(orq):
    api.app.dependency_overrides[api.orq] = lambda: orq
    api.zerar_limites()
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()
    api.zerar_limites()


# ---------------- fila ----------------
def test_perguntar_com_a_fila_cheia_responde_503(cliente, monkeypatch):
    monkeypatch.setattr(api, "FILA", Fila(executando=0, esperando=0))
    r = cliente.post("/perguntar", json=PERGUNTA)
    assert r.status_code == 503
    assert r.headers["cache-control"] == "no-store"
    assert int(r.headers["retry-after"]) > 0


def test_rotas_pesadas_passam_pela_fila(cliente, monkeypatch):
    usadas = []

    class FilaEspia(Fila):
        def executar(self, fn, *a, **k):
            usadas.append(getattr(fn, "__name__", str(fn)))
            return super().executar(fn, *a, **k)

    monkeypatch.setattr(api, "FILA", FilaEspia(executando=1, esperando=3))
    assert cliente.post("/perguntar", json=PERGUNTA).status_code == 200
    assert usadas == ["consultar"]


def test_perguntar_normal_continua_200(cliente):
    assert cliente.post("/perguntar", json=PERGUNTA).status_code == 200


# ---------------- limite por IP ----------------
def test_limite_por_ip_nas_rotas_pesadas(cliente, monkeypatch):
    monkeypatch.setattr(config, "LIMITE_POR_IP", True)
    monkeypatch.setattr(config, "LIMITE_PESADO_POR_MINUTO", 2)
    for _ in range(2):
        assert cliente.post("/perguntar", json=PERGUNTA).status_code == 200
    r = cliente.post("/perguntar", json=PERGUNTA)
    assert r.status_code == 429
    assert int(r.headers["retry-after"]) > 0
    assert r.headers["cache-control"] == "no-store"
    assert cliente.get("/saude").status_code == 200   # as rotas leves têm o próprio limite


def test_limite_das_rotas_leves(cliente, monkeypatch):
    monkeypatch.setattr(config, "LIMITE_POR_IP", True)
    monkeypatch.setattr(config, "LIMITE_LEVE_POR_MINUTO", 1)
    assert cliente.get("/saude").status_code == 200
    assert cliente.get("/medicamentos").status_code == 429


def test_limite_por_ip_desligado(cliente, monkeypatch):
    monkeypatch.setattr(config, "LIMITE_POR_IP", False)
    monkeypatch.setattr(config, "LIMITE_PESADO_POR_MINUTO", 1)
    for _ in range(3):
        assert cliente.post("/perguntar", json=PERGUNTA).status_code == 200


def test_preflight_nao_conta_no_limite(cliente, monkeypatch):
    monkeypatch.setattr(config, "LIMITE_POR_IP", True)
    monkeypatch.setattr(config, "LIMITE_LEVE_POR_MINUTO", 1)
    for _ in range(3):
        assert cliente.options("/saude").status_code != 429


# ---------------- log sem conteúdo ----------------
def test_log_de_acesso_sem_pergunta_nem_remedio(cliente, caplog):
    log = logging.getLogger("bula_clara.acesso")
    log.addHandler(caplog.handler)
    caplog.set_level(logging.INFO, logger="bula_clara.acesso")
    try:
        cliente.post("/perguntar", json={"pergunta": "Posso tomar ibuprofeno com losartana?",
                                         "medicamentos_em_uso": ["varfarina"]})
        cliente.get("/medicamentos/losartana")
        cliente.get("/medicamentos/remedio_que_nao_existe")
    finally:
        log.removeHandler(caplog.handler)
    texto = caplog.text.lower()
    assert "post /perguntar 200" in texto
    assert "get /medicamentos/{remedio_id} 200" in texto
    assert "get /medicamentos/{remedio_id} 404" in texto
    for proibido in ("ibuprofeno", "losartana", "varfarina", "posso tomar", "remedio_que_nao_existe"):
        assert proibido not in texto
```

- [ ] **Passo 2: rodar e ver falhar**

```bash
BULA_RECUPERADOR=tfidf $PY -m pytest tests/test_api_producao.py -q
```
Esperado: FAIL com `AttributeError: module 'bula_clara.api' has no attribute 'zerar_limites'`.

- [ ] **Passo 3: imports e objetos novos no `api.py`**

Trocar o bloco de imports do topo (da linha `from functools import lru_cache` até `nome_de_exibicao)`) por:
```python
import logging
import math
import time
from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import config
from .agentes import Orquestrador
from .agentes.seguranca import AVISO_LEGAL, CONTATOS_DE_EMERGENCIA
from .contrato import (Contato, Ficha, PerguntaEnviada, RemedioDaBase, Resposta, Saude, montar_ficha, montar_resposta,
                       nome_de_exibicao)
from .protecao import Fila, LimitePorIP, Ocupado

# Fila das rotas pesadas e limite por IP (docs/docker.md). Os limites leem o config a cada pedido (os testes mudam).
FILA = Fila(config.FILA_EXECUTANDO, config.FILA_ESPERANDO)
_ROTAS_PESADAS = {"/perguntar", "/perguntar-multimodal", "/ler-caixa", "/transcrever"}
_LIMITES = {
    "pesado": LimitePorIP(lambda: config.LIMITE_PESADO_POR_MINUTO),
    "leve": LimitePorIP(lambda: config.LIMITE_LEVE_POR_MINUTO),
}


def zerar_limites() -> None:
    for limite in _LIMITES.values():
        limite.zerar()


def na_fila(fn, *args, **kwargs):
    """Roda uma etapa pesada (LLM, OCR, Whisper) na fila. Chamar de dentro de uma thread, nunca no laço de eventos."""
    return FILA.executar(fn, *args, **kwargs)


# Uma linha por pedido, sem conteúdo: método, rota GENÉRICA (/medicamentos/{remedio_id}), status e tempo.
# O log de acesso do uvicorn fica desligado em produção (--no-access-log), porque a URL da ficha leva o nome do
# remédio (docs/docker.md, "Logs sem conteúdo").
log_de_acesso = logging.getLogger("bula_clara.acesso")
if not log_de_acesso.handlers:
    _saida = logging.StreamHandler()
    _saida.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    log_de_acesso.addHandler(_saida)
    log_de_acesso.setLevel(logging.INFO)
    log_de_acesso.propagate = False
```

- [ ] **Passo 4: middlewares de limite e de log**

Logo depois da função `limite_do_corpo` (antes de `@lru_cache def orq()`), acrescentar:
```python
@app.middleware("http")
async def limite_por_ip(request: Request, chamar):
    """Limite por IP (#34): folgado, só contra um cliente descontrolado. O IP vem do X-Forwarded-For só porque o
    uvicorn confia apenas no Caddy (--forwarded-allow-ips). O preflight do CORS não conta."""
    if config.LIMITE_POR_IP and request.method != "OPTIONS":
        tipo = "pesado" if request.url.path in _ROTAS_PESADAS else "leve"
        ip = request.client.host if request.client else "desconhecido"
        espera = _LIMITES[tipo].permitir(ip)
        if espera is not None:
            return JSONResponse({"detail": "Muitos pedidos seguidos. Espere um pouco e tente de novo."},
                                status_code=429,
                                headers={"Retry-After": str(max(1, math.ceil(espera))), "Cache-Control": "no-store"})
    return await chamar(request)


@app.middleware("http")
async def registrar_acesso(request: Request, chamar):
    inicio = time.perf_counter()
    status = 500
    try:
        resposta = await chamar(request)
        status = resposta.status_code
        return resposta
    finally:
        rota = getattr(request.scope.get("route"), "path", "-")
        log_de_acesso.info("%s %s %s %dms", request.method, rota, status, (time.perf_counter() - inicio) * 1000)


@app.exception_handler(Ocupado)
async def fila_cheia(request: Request, exc: Ocupado):
    return JSONResponse({"detail": "Muita gente perguntando agora. Tente de novo em instantes."}, status_code=503,
                        headers={"Retry-After": "10", "Cache-Control": "no-store"})
```

- [ ] **Passo 5: rotas pesadas na fila**

No `perguntar`:
```python
    return montar_resposta(na_fila(o.consultar, p.pergunta, p.medicamentos_em_uso), debug=config.DEBUG)
```

No `perguntar_multimodal`, trocar `await run_in_threadpool(assistente().responder, ...)` por:
```python
        return await run_in_threadpool(
            na_fila, assistente().responder, pergunta=pergunta or None, imagem=img, audio=som,
            medicamentos_em_uso=em_uso, max_segundos_audio=config.AUDIO_MAX_SEGUNDOS)
```

No `ler_caixa`, trocar `r = await run_in_threadpool(leitor.ler, img)` por:
```python
    r = await run_in_threadpool(na_fila, leitor.ler, img)
```

No `transcrever_audio`, trocar `r = await run_in_threadpool(transcrever, dados, max_segundos=config.AUDIO_MAX_SEGUNDOS)` por:
```python
        r = await run_in_threadpool(na_fila, transcrever, dados, max_segundos=config.AUDIO_MAX_SEGUNDOS)
```

- [ ] **Passo 6: rodar e ver passar**

```bash
BULA_RECUPERADOR=tfidf $PY -m pytest tests/test_api_producao.py -q && BULA_RECUPERADOR=tfidf $PY -m pytest -q
```
Esperado: tudo passa, inclusive os testes antigos de `test_api.py` e `test_api_multimodal.py`. O `test_transcrever_*` troca o `transcritor` por uma função falsa, que passa pela fila do mesmo jeito.

- [ ] **Passo 7: commit**

```bash
git add bula_clara/api.py tests/test_api_producao.py
git commit -m "feat: fila da LLM, limite por IP e log de acesso sem conteúdo na API (#29, #34)"
```

## Tarefa 8: CORS, `/falar` desligável, aquecimento e `mktemp`

**Files:**
- Modify: `bula_clara/api.py`, `bula_clara/multimodal/voz.py`
- Modify: `tests/test_api_producao.py`

- [ ] **Passo 1: testes que falham (acrescentar ao `tests/test_api_producao.py`)**

```python
# ---------------- CORS ----------------
def _app_minima():
    app = FastAPI()

    @app.get("/saude")
    def saude():
        return {"ok": True}

    return app


def test_cors_libera_so_a_origem_do_app():
    app = _app_minima()
    api.configurar_cors(app, ["https://app.exemplo"])
    c = TestClient(app)
    ok = c.options("/saude", headers={"Origin": "https://app.exemplo", "Access-Control-Request-Method": "GET"})
    assert ok.headers["access-control-allow-origin"] == "https://app.exemplo"
    assert ok.headers["access-control-max-age"] == "86400"
    assert "access-control-allow-credentials" not in ok.headers
    ruim = c.options("/saude", headers={"Origin": "https://intruso.exemplo", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in ruim.headers
    simples = c.get("/saude", headers={"Origin": "https://app.exemplo"})
    assert simples.headers["access-control-allow-origin"] == "https://app.exemplo"


def test_sem_origens_nao_liga_o_cors():
    app = _app_minima()
    api.configurar_cors(app, [])
    assert app.user_middleware == []


# ---------------- /falar ----------------
def test_falar_desligado_responde_404(cliente, monkeypatch):
    monkeypatch.setattr(config, "FALAR", False)
    assert cliente.post("/falar", json={"texto": "Oi"}).status_code == 404


def test_audio_temporario_sem_mktemp(monkeypatch):
    import tempfile

    from bula_clara.multimodal import voz
    monkeypatch.setattr(tempfile, "mktemp", lambda *a, **k: pytest.fail("mktemp é inseguro (#34)"))
    caminho = voz._arquivo_temporario(".wav")
    try:
        assert caminho.exists() and caminho.suffix == ".wav"
    finally:
        caminho.unlink()


# ---------------- aquecimento ----------------
def test_aquecer_carrega_a_llm_e_o_whisper(monkeypatch):
    chamadas = []

    class LLM:
        def gerar(self, mensagens, max_tokens=None):
            chamadas.append(("llm", max_tokens))
            return ""

    class Orq:
        llm = LLM()

    from bula_clara.multimodal import voz
    monkeypatch.setattr(api, "orq", lambda: Orq())
    monkeypatch.setattr(voz, "_whisper", lambda: chamadas.append(("whisper",)))
    api.aquecer()
    assert chamadas == [("llm", 1), ("whisper",)]


def test_so_aquece_com_a_variavel(monkeypatch):
    chamadas = []
    monkeypatch.setattr(api, "aquecer", lambda: chamadas.append(1))
    monkeypatch.setattr(config, "AQUECER", False)
    with TestClient(api.app):
        pass
    assert chamadas == []
    monkeypatch.setattr(config, "AQUECER", True)
    with TestClient(api.app):
        pass
    assert chamadas == [1]
```

- [ ] **Passo 2: rodar e ver falhar**

```bash
BULA_RECUPERADOR=tfidf $PY -m pytest tests/test_api_producao.py -q
```
Esperado: FAIL nos 6 testes novos (`configurar_cors`, `FALAR`, `_arquivo_temporario` e `aquecer` não existem).

- [ ] **Passo 3: aquecimento (`api.py`)**

Acrescentar aos imports do topo:
```python
from contextlib import asynccontextmanager

from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
```
(e apagar o `from fastapi.concurrency import run_in_threadpool  # noqa: E402` do bloco "Semana 4", que fica repetido).

Antes de `app = FastAPI(`, acrescentar:
```python
def aquecer() -> None:
    """Carrega o índice e os embeddings, faz uma geração curta na LLM e carrega o Whisper, antes do primeiro
    pedido (docs/docker.md). Só com BULA_AQUECER=1, que a imagem de produção define."""
    o = orq()
    o.llm.gerar([{"role": "user", "content": "Oi"}], max_tokens=1)
    from .multimodal.voz import _whisper
    _whisper()


@asynccontextmanager
async def _ciclo_de_vida(app: FastAPI):
    if config.AQUECER:
        await run_in_threadpool(aquecer)
    yield
```
E no `FastAPI(...)`, acrescentar o argumento `lifespan=_ciclo_de_vida,`.

O `aquecer` chama `orq()`, que é definido mais abaixo no arquivo. Não tem problema, porque o nome só é procurado quando a função roda.

- [ ] **Passo 4: `/falar` desligável**

No começo do corpo de `falar`:
```python
    if not config.FALAR:
        raise HTTPException(status_code=404, detail="Not Found")
```

- [ ] **Passo 5: CORS (no fim do `api.py`)**

```python
# ---------------- CORS (#29) ----------------
def configurar_cors(app: FastAPI, origens: list[str]) -> None:
    """Libera só a origem do app na Vercel (docs/docker.md). Sem origens (dev), não liga nada: o proxy do Vite
    é da mesma origem. Fica por último, para ser o middleware de fora: até o 429 e o 503 saem com o cabeçalho."""
    if origens:
        app.add_middleware(CORSMiddleware, allow_origins=list(origens), allow_methods=["GET", "POST"],
                           allow_headers=["Content-Type"], allow_credentials=False, max_age=86400)


configurar_cors(app, config.ORIGENS_PERMITIDAS)
```

- [ ] **Passo 6: `voz.py` sem `mktemp`**

Acrescentar antes de `def falar(`:
```python
def _arquivo_temporario(sufixo: str) -> Path:
    """Cria o arquivo de verdade (o mktemp só inventa um nome, e outro processo pode criá-lo antes: #34).
    Quem chama apaga depois de usar."""
    with tempfile.NamedTemporaryFile(suffix=sufixo, delete=False) as f:
        return Path(f.name)
```
E trocar as duas chamadas: `Path(saida or tempfile.mktemp(suffix=".wav"))` por `Path(saida) if saida else _arquivo_temporario(".wav")`, e `Path(saida or tempfile.mktemp(suffix=".mp3"))` por `Path(saida) if saida else _arquivo_temporario(".mp3")`.

- [ ] **Passo 7: rodar e ver passar**

```bash
BULA_RECUPERADOR=tfidf $PY -m pytest -q
```
Esperado: tudo passa.

- [ ] **Passo 8: commit**

```bash
git add bula_clara/api.py bula_clara/multimodal/voz.py tests/test_api_producao.py
git commit -m "feat: CORS da origem do app, aquecimento, /falar desligável e áudio sem mktemp (#29, #34)"
```

## Tarefa 9: `repeat_penalty` no backend Ollama

**Files:**
- Modify: `bula_clara/llm.py`
- Create: `tests/test_llm.py`

- [ ] **Passo 1: teste que falha**

`tests/test_llm.py`:
```python
import requests

from bula_clara.llm import LLMOllama


def test_ollama_manda_os_mesmos_parametros_do_backend_hf(monkeypatch):
    """O backend HF gera com repetition_penalty=1.1 e sem amostragem. O Ollama tem que fazer igual, senão os
    números da avaliação (#7) não valem para a produção (docs/docker.md)."""
    enviado = {}

    class Resposta:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": " oi "}}

    def post(url, timeout, json):
        enviado.update(json)
        return Resposta()

    monkeypatch.setattr(requests, "post", post)
    assert LLMOllama("modelo-x").gerar([{"role": "user", "content": "Oi"}], max_tokens=5) == "oi"
    assert enviado["model"] == "modelo-x"
    assert enviado["options"] == {"temperature": 0, "num_predict": 5, "repeat_penalty": 1.1}
```

- [ ] **Passo 2: rodar e ver falhar**

```bash
$PY -m pytest tests/test_llm.py -q
```
Esperado: FAIL, porque `options` não tem `repeat_penalty`.

- [ ] **Passo 3: `llm.py`**

Em `LLMOllama.gerar`, trocar `"options": {"temperature": 0, "num_predict": max_tokens}})` por:
```python
            "options": {"temperature": 0, "num_predict": max_tokens, "repeat_penalty": 1.1}})
```

- [ ] **Passo 4: rodar e ver passar e commit**

```bash
$PY -m pytest tests/test_llm.py -q
git add bula_clara/llm.py tests/test_llm.py
git commit -m "fix: Ollama com o mesmo repeat_penalty do backend HF (#29)"
```

## Tarefa 10: e2e com o limite desligado

**Files:**
- Modify: `frontend/apps/web/playwright.ponta-a-ponta.config.ts`

- [ ] **Passo 1: variável no comando do uvicorn**

Trocar `` `BULA_DADOS=data/exemplo-e2e BULA_LLM=mock BULA_RECUPERADOR=tfidf ` + `` por:
```ts
        `BULA_DADOS=data/exemplo-e2e BULA_LLM=mock BULA_RECUPERADOR=tfidf BULA_LIMITE_POR_IP=0 ` +
```
(o e2e manda tudo do mesmo IP; o limite tem testes próprios no pytest).

- [ ] **Passo 2: commit**

```bash
git add frontend/apps/web/playwright.ponta-a-ponta.config.ts
git commit -m "test: e2e ponta a ponta sem o limite por IP (#29)"
```

## Tarefa 11: app chama a API pela `VITE_API_URL`

**Files:**
- Modify: `frontend/apps/web/src/dados/cliente.ts`, `frontend/apps/web/src/dados/cliente.test.ts`, `frontend/apps/web/src/vite-env.d.ts`

- [ ] **Passo 1: teste que falha**

No `cliente.test.ts`, trocar o import `import { ErroDoCliente, foiCancelada, pedir } from './cliente';` por:
```ts
import { ErroDoCliente, foiCancelada, pedir, urlDaApi } from './cliente';
```
E acrescentar no fim do arquivo:
```ts
describe('urlDaApi', () => {
  it('sem base (dev), usa o /api do proxy do Vite', () => {
    expect(urlDaApi('/saude', '')).toBe('/api/saude');
    expect(urlDaApi('/saude', undefined)).toBe('/api/saude');
  });

  it('com a base da produção, chama a VM direto, sem barra dobrada', () => {
    expect(urlDaApi('/perguntar', 'https://bula-clara.spaincentral.cloudapp.azure.com/')).toBe(
      'https://bula-clara.spaincentral.cloudapp.azure.com/api/perguntar',
    );
  });
});
```

- [ ] **Passo 2: rodar e ver falhar**

```bash
cd frontend && pnpm --filter @bula-clara/web test -- src/dados/cliente.test.ts; cd ..
```
Esperado: FAIL, porque `urlDaApi` não existe.

- [ ] **Passo 3: `cliente.ts`**

Antes de `/** Chama a API em /api, ...`:
```ts
/** Em produção, a API fica em outra origem (docs/docker.md): `VITE_API_URL` é a base dela. Em dev fica vazia e o
 *  proxy do Vite atende o /api. Os caminhos são os mesmos nos dois casos, porque o Caddy também tira o /api. */
export function urlDaApi(caminho: string, base: string | undefined = import.meta.env.VITE_API_URL): string {
  return `${(base ?? '').replace(/\/+$/, '')}/api${caminho}`;
}
```
E trocar `` await fetch(`/api${caminho}`, { `` por `await fetch(urlDaApi(caminho), {`.

- [ ] **Passo 4: tipo da variável (`vite-env.d.ts`)**

```ts
/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base da API em produção (docs/docker.md). Vazia em dev. */
  readonly VITE_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
```

- [ ] **Passo 5: rodar tudo do app**

```bash
cd frontend && pnpm --filter @bula-clara/web test && pnpm --filter @bula-clara/web typecheck && pnpm lint; cd ..
```
Esperado: tudo passa.

- [ ] **Passo 6: commit**

```bash
git add frontend/apps/web/src/dados/cliente.ts frontend/apps/web/src/dados/cliente.test.ts frontend/apps/web/src/vite-env.d.ts
git commit -m "feat: app chama a API pela VITE_API_URL em produção (#29)"
```

## Tarefa 12: texto de privacidade da página Sobre

**Files:**
- Modify: `frontend/apps/web/src/rotas/Sobre/Sobre.tsx`, `frontend/apps/web/src/rotas/Sobre/Sobre.test.tsx`, `frontend/packages/ui/src/docs/3-conteudo-e-voz/3-TextosDaInterface.mdx`

O texto novo segue o `docs/etica.md` corrigido. Ele muda um texto do protótipo, e o motivo vai no PR.
**Antes de escrever, mostrar a frase ao usuário e esperar o OK** ([[ethics-hard-constraint]]). Ela é uma promessa pública de privacidade. A frase abaixo é a proposta.

- [ ] **Passo 1: teste que falha (`Sobre.test.tsx`)**

Depois da linha `expect(TEXTOS_DO_SOBRE.privacidadeTexto).toContain('A foto da caixa é usada só para ler o nome.');`:
```tsx
    // Onde a pergunta é processada (docs/etica.md, #29): tem que estar escrito para quem usa.
    expect(TEXTOS_DO_SOBRE.privacidadeTexto).toContain('na Espanha');
    expect(TEXTOS_DO_SOBRE.privacidadeTexto).toContain('A Vercel, que entrega as telas, vê só o endereço de internet');
```

- [ ] **Passo 2: rodar e ver falhar**

```bash
cd frontend && pnpm --filter @bula-clara/web test -- src/rotas/Sobre; cd ..
```

- [ ] **Passo 3: texto novo (`Sobre.tsx`)**

```tsx
  privacidadeTexto:
    'Não pedimos login. Suas perguntas, fotos e áudios são processados num servidor do projeto, alugado da Microsoft na Espanha, e não são guardados nem repassados a ninguém. A Vercel, que entrega as telas, vê só o endereço de internet de quem abre o app, nunca as perguntas. A foto da caixa é usada só para ler o nome. A voz da resposta é gerada no próprio aparelho.',
```

- [ ] **Passo 4: mesma frase na página Textos da interface (linha ~216 do `.mdx`)**

```mdx
    { situacao: 'Sua privacidade', texto: 'Não pedimos login. Suas perguntas, fotos e áudios são processados num servidor do projeto, alugado da Microsoft na Espanha, e não são guardados nem repassados a ninguém. A Vercel, que entrega as telas, vê só o endereço de internet de quem abre o app, nunca as perguntas. A foto da caixa é usada só para ler o nome. A voz da resposta é gerada no próprio aparelho.', dono: 'interface' },
```

- [ ] **Passo 5: rodar e commit**

```bash
cd frontend && pnpm --filter @bula-clara/web test && pnpm --filter @bula-clara/ui test; cd ..
git add frontend/apps/web/src/rotas/Sobre frontend/packages/ui/src/docs/3-conteudo-e-voz/3-TextosDaInterface.mdx
git commit -m "feat: Sobre diz onde a pergunta é processada, como o etica.md (#29)"
```

## Tarefa 13: imagem da API de produção

**Files:**
- Modify: `docker/api.Dockerfile`
- Create: `docker/iniciar-api.sh`

- [ ] **Passo 1: `docker/iniciar-api.sh`**

```sh
#!/bin/sh
# Início da API em produção (docs/docker.md, "Imagem da API").
# O Chroma abre o índice (SQLite) para escrita, e o container é só leitura: o índice vai para o /tmp (tmpfs).
set -eu
rm -rf /tmp/indice
cp -r /opt/dados/indice /tmp/indice
# 172.28.0.2 é o IP fixo do Caddy na rede interna (deploy/compose.prod.yml): só dele o X-Forwarded-For vale.
exec uvicorn bula_clara.api:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log \
  --proxy-headers --forwarded-allow-ips 172.28.0.2
```
```bash
chmod +x docker/iniciar-api.sh
```

- [ ] **Passo 2: alvos `dados` e `producao` no fim do `docker/api.Dockerfile`**

```dockerfile
# Bulas do git → chunks, manifesto e índice; modelos de embeddings e do Whisper baixados para dentro da imagem.
# Nada da ANVISA: sem --csv-anvisa e sem o CSV na pasta, o pipeline não mexe no catálogo.
FROM base AS dados
ENV BULA_DADOS=/opt/dados \
    HF_HOME=/opt/modelos \
    HF_HUB_DISABLE_TELEMETRY=1 \
    ANONYMIZED_TELEMETRY=False \
    BULA_RECUPERADOR=chroma
COPY bula_clara/ bula_clara/
COPY data/bulas/ /opt/dados/bulas/
RUN python -m bula_clara.pipeline_ingestao --falhar-em-quarentena \
 && python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')" \
 && test -d /opt/dados/indice

FROM base AS producao
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
COPY bula_clara/ bula_clara/
COPY --from=dados /opt/dados /opt/dados
COPY --from=dados /opt/modelos /opt/modelos
COPY docker/iniciar-api.sh /usr/local/bin/iniciar-api
ENV BULA_DADOS=/opt/dados \
    BULA_INDICE=/tmp/indice \
    BULA_RECUPERADOR=chroma \
    BULA_LLM=ollama \
    OLLAMA_URL=http://ollama:11434 \
    OLLAMA_MODELO=bula-clara \
    BULA_AQUECER=1 \
    BULA_FALAR=0 \
    HF_HOME=/opt/modelos \
    HF_HUB_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    TRANSFORMERS_OFFLINE=1 \
    ANONYMIZED_TELEMETRY=False
USER app
EXPOSE 8000
CMD ["/usr/local/bin/iniciar-api"]
```

- [ ] **Passo 3: build**

```bash
docker build --platform linux/amd64 -f docker/api.Dockerfile --target producao -t bula-clara-api:local .
```
Esperado: termina e, no log da etapa `dados`, aparece a ingestão com 54 aprovadas.

- [ ] **Passo 4: conferir que a imagem não baixa nada e roda só leitura**

```bash
docker run --rm --platform linux/amd64 --read-only --tmpfs /tmp --network none \
  -e BULA_LLM=mock -e BULA_AQUECER=0 -p 127.0.0.1:8001:8000 --name api-teste -d bula-clara-api:local
sleep 30
curl -fsS http://127.0.0.1:8001/saude | head -c 200; echo
curl -fsS http://127.0.0.1:8001/medicamentos | head -c 200; echo
curl -fsS -X POST http://127.0.0.1:8001/perguntar -H 'Content-Type: application/json' \
  -d '{"pergunta":"Para que serve a losartana?"}' | head -c 300; echo
docker logs api-teste | tail -20
docker rm -f api-teste
```
Esperado:
- `/saude` com `"llm":"mock"`, a lista com os 54 remédios e `/perguntar` com `"tipo":"resposta"`. Tudo com `--network none` (sem internet) e `--read-only`.
- Nos logs, só linhas `GET /saude 200 …ms`, sem `/medicamentos/` com nome e sem pergunta.
- Se o Chroma reclamar de escrita fora do `/tmp`, ou o Hugging Face de cache, anote o caminho e aponte a variável para o `/tmp` no `iniciar-api.sh`. Não tire o `--read-only`.

- [ ] **Passo 5: commit**

```bash
git add docker/api.Dockerfile docker/iniciar-api.sh
git commit -m "build: imagem de produção da API com bulas, índice e modelos dentro (#29)"
```

## Tarefa 14: imagem do Ollama

**Files:**
- Create: `docker/ollama.Dockerfile`, `docker/criar-modelo.sh`, `docker/Modelfile.parametros`

- [ ] **Passo 1: digest da imagem do curl**

```bash
docker buildx imagetools inspect curlimages/curl:latest | grep -m1 Digest
gh api repos/curl/curl-container/tags -q '.[0].name' 2>/dev/null || true
```
Use uma tag de versão (por exemplo `8.11.1`) com o digest no lugar de `VERSAO_CURL@DIGEST_CURL`. Para o Ollama, use a mesma referência da Tarefa 3.

- [ ] **Passo 2: `docker/Modelfile.parametros`**

```text
PARAMETER temperature 0
PARAMETER repeat_penalty 1.1
PARAMETER num_ctx 4096
PARAMETER stop <|im_end|>
```

- [ ] **Passo 3: `docker/criar-modelo.sh`**

```sh
#!/bin/sh
# Monta o modelo "bula-clara" no build da imagem do Ollama (docs/docker.md, "Imagem do Ollama").
#   MODELO=base: qwen2.5:1.5b com os parâmetros do projeto.
#   MODELO=lora: o GGUF do LoRA do grupo (/tmp/gguf/modelo.gguf) com o template de chat do Qwen 2.5.
set -eu
ollama serve >/tmp/ollama.log 2>&1 &
pid=$!
i=0
until ollama list >/dev/null 2>&1; do
  i=$((i + 1))
  if [ "$i" -gt 60 ]; then cat /tmp/ollama.log; exit 1; fi
  sleep 1
done

ollama pull qwen2.5:1.5b
if [ "$MODELO" = "lora" ]; then
  if [ ! -s /tmp/gguf/modelo.gguf ]; then echo "MODELO=lora pede GGUF_URL e GGUF_SHA256."; exit 1; fi
  {
    echo "FROM /tmp/gguf/modelo.gguf"
    printf 'TEMPLATE """'
    ollama show qwen2.5:1.5b --template
    echo '"""'
    cat /tmp/Modelfile.parametros
  } > /tmp/Modelfile
else
  { echo "FROM qwen2.5:1.5b"; cat /tmp/Modelfile.parametros; } > /tmp/Modelfile
fi
cat /tmp/Modelfile
ollama create bula-clara -f /tmp/Modelfile
if [ "$MODELO" = "lora" ]; then ollama rm qwen2.5:1.5b; fi
ollama list
kill "$pid"
wait "$pid" 2>/dev/null || true
```

- [ ] **Passo 4: `docker/ollama.Dockerfile`**

```dockerfile
# syntax=docker/dockerfile:1.7
# Ollama com o modelo "bula-clara" dentro (docs/docker.md, "Imagem do Ollama").
# MODELO=base (padrão) ou MODELO=lora com GGUF_URL e GGUF_SHA256 da Release.

FROM curlimages/curl:VERSAO_CURL@DIGEST_CURL AS gguf
ARG GGUF_URL=""
ARG GGUF_SHA256=""
RUN mkdir -p /tmp/gguf \
 && if [ -n "$GGUF_URL" ]; then \
      curl -fsSL "$GGUF_URL" -o /tmp/gguf/modelo.gguf \
      && echo "$GGUF_SHA256  /tmp/gguf/modelo.gguf" | sha256sum -c -; \
    fi

FROM ollama/ollama:VERSAO_OLLAMA@DIGEST_OLLAMA AS modelo
ARG MODELO=base
ENV OLLAMA_MODELS=/modelos MODELO=${MODELO}
COPY --from=gguf /tmp/gguf /tmp/gguf
COPY docker/Modelfile.parametros /tmp/Modelfile.parametros
COPY docker/criar-modelo.sh /tmp/criar-modelo.sh
RUN sh /tmp/criar-modelo.sh

FROM ollama/ollama:VERSAO_OLLAMA@DIGEST_OLLAMA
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
```

- [ ] **Passo 5: build e teste só leitura**

```bash
docker build --platform linux/amd64 -f docker/ollama.Dockerfile -t bula-clara-ollama:local .
docker run --rm -d --platform linux/amd64 --read-only --tmpfs /tmp --name ollama-teste \
  -p 127.0.0.1:11435:11434 bula-clara-ollama:local
sleep 15
curl -fsS http://127.0.0.1:11435/api/tags | grep bula-clara
curl -fsS http://127.0.0.1:11435/api/chat -d '{"model":"bula-clara","stream":false,"messages":[{"role":"user","content":"Diga oi."}]}' | head -c 300; echo
docker rm -f ollama-teste
```
Esperado: o modelo `bula-clara` aparece na lista e o chat responde. Se o Ollama reclamar de escrita em `/modelos`, anote o caminho. A correção vai no `ENV`, sem montar volume sobre `/modelos`.

- [ ] **Passo 6: commit**

```bash
chmod +x docker/criar-modelo.sh
git add docker/ollama.Dockerfile docker/criar-modelo.sh docker/Modelfile.parametros
git commit -m "build: imagem do Ollama com o modelo do projeto dentro (#29)"
```

## Tarefa 15: compose de produção e Caddyfile, testados no Mac

**Files:**
- Create: `deploy/compose.prod.yml`, `deploy/Caddyfile`

- [ ] **Passo 1: digest do Caddy**

```bash
docker buildx imagetools inspect caddy:2-alpine | grep -m1 Digest
```
Use no lugar de `DIGEST_CADDY`.

- [ ] **Passo 2: `deploy/Caddyfile`**

```caddyfile
# Porta de entrada da VM (docs/docker.md, "Caddy"). Sem log de acesso: só os erros do próprio Caddy.
{$DOMINIO:bula-clara.spaincentral.cloudapp.azure.com} {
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

- [ ] **Passo 3: `deploy/compose.prod.yml`**

```yaml
# Produção do Bula Clara (docs/docker.md). Na VM fica em /opt/bula-clara, e o deploy.sh escreve o .env com
# API_IMAGEM, OLLAMA_IMAGEM e ORIGEM_DO_APP. Para testar no Mac: ver a Tarefa 15 do plano.
name: bula-clara

x-endurecido: &endurecido
  restart: unless-stopped
  read_only: true
  cap_drop: [ALL]
  security_opt: ["no-new-privileges:true"]
  logging:
    driver: json-file
    options: { max-size: "10m", max-file: "3" }

services:
  caddy:
    <<: *endurecido
    image: caddy:2-alpine@DIGEST_CADDY
    # O Caddy da imagem oficial roda como root, mas sem nenhuma capacidade além de abrir as portas 80 e 443.
    cap_add: [NET_BIND_SERVICE]
    ports:
      - "80:80"
      - "443:443"
      - "443:443/udp"
    environment:
      DOMINIO: ${DOMINIO:-bula-clara.spaincentral.cloudapp.azure.com}
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro
      - caddy_data:/data
      - caddy_config:/config
    tmpfs: [/tmp]
    mem_limit: 128m
    networks:
      borda: {}
      interna:
        ipv4_address: 172.28.0.2

  api:
    <<: *endurecido
    image: ${API_IMAGEM}
    environment:
      BULA_ORIGENS_PERMITIDAS: ${ORIGEM_DO_APP}
    tmpfs: ["/tmp:size=256m"]
    mem_limit: 1600m
    networks: [interna]
    depends_on:
      ollama:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/saude', timeout=5)"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 300s

  ollama:
    <<: *endurecido
    image: ${OLLAMA_IMAGEM}
    tmpfs: [/tmp]
    mem_limit: 1800m
    networks: [interna]
    healthcheck:
      test: ["CMD", "ollama", "list"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 60s

networks:
  borda: {}
  # internal: sem saída para a internet. A API e o Ollama não conseguem mandar nada para fora.
  interna:
    internal: true
    ipam:
      config:
        - subnet: 172.28.0.0/24
          # IPs automáticos só de .128 para cima: o .2 fica sempre livre para o Caddy, que sobe em qualquer ordem.
          ip_range: 172.28.0.128/25

volumes:
  caddy_data:
  caddy_config:
```

- [ ] **Passo 4: testar a pilha inteira no Mac**

```bash
cd deploy
cat > .env.local <<'EOF'
API_IMAGEM=bula-clara-api:local
OLLAMA_IMAGEM=bula-clara-ollama:local
ORIGEM_DO_APP=http://localhost:4173
DOMINIO=localhost
EOF
docker compose --env-file .env.local -f compose.prod.yml up -d
sleep 240   # aquecimento pela emulação
docker compose --env-file .env.local -f compose.prod.yml ps
curl -fsSk https://localhost/api/saude | head -c 200; echo
curl -fsSk -X POST https://localhost/api/perguntar -H 'Content-Type: application/json' \
  -d '{"pergunta":"Para que serve a losartana?"}' | head -c 300; echo
curl -sSk -o /dev/null -w '%{http_code}\n' https://localhost/qualquer-coisa
curl -sSk -D - -o /dev/null -X OPTIONS https://localhost/api/perguntar \
  -H 'Origin: http://localhost:4173' -H 'Access-Control-Request-Method: POST' | grep -i access-control-allow-origin
docker compose --env-file .env.local -f compose.prod.yml exec api python -c \
  "import urllib.request; urllib.request.urlopen('https://pypi.org', timeout=5)" \
  && echo "ERRO: a API saiu para a internet" || echo "ok: a API não tem saída"
docker stats --no-stream
docker compose --env-file .env.local -f compose.prod.yml logs api | tail -5
docker compose --env-file .env.local -f compose.prod.yml down
rm .env.local
cd ..
```
Esperado:
- os três serviços `healthy`/`running`, `/saude` com `"llm":"ollama:bula-clara"` e a pergunta com `"tipo":"resposta"`;
- `404` fora do `/api`, o CORS liberando `http://localhost:4173` e "ok: a API não tem saída";
- os logs só com linhas de rota genérica.

Se o Caddy não abrir a porta 80/443 com `no-new-privileges` (erro `permission denied` no bind), troque o `cap_add` pelo `sysctls: [net.ipv4.ip_unprivileged_port_start=80]` e `user: "1000:1000"`, como a spec prevê, e teste de novo. Com `DOMINIO=localhost`, o Caddy usa o próprio certificado local, por isso o `-k`.

- [ ] **Passo 5: commit**

```bash
git add deploy/compose.prod.yml deploy/Caddyfile
git commit -m "build: compose de produção endurecido e Caddyfile (#29)"
```

## Tarefa 16: workflow das imagens e Dependabot

**Files:**
- Create: `.github/workflows/imagens.yml`, `.github/dependabot.yml`

- [ ] **Passo 1: SHAs das Actions**

Para cada Action abaixo, pegue o SHA do commit da última versão e use no `uses:` com a versão no comentário (`@<sha> # v4.2.2`):
```bash
for a in actions/checkout actions/setup-python docker/setup-buildx-action docker/login-action \
         docker/build-push-action aquasecurity/trivy-action; do
  tag=$(gh api repos/$a/releases/latest -q .tag_name)
  sha=$(gh api repos/$a/commits/$tag -q .sha)
  echo "$a $tag $sha"
done
```

- [ ] **Passo 2: `.github/workflows/imagens.yml` (sem o deploy, que entra na Tarefa 20)**

```yaml
name: Imagens e deploy

# Constrói e publica as imagens de produção no GHCR (docs/docker.md, "CI e deploy").
# Na main a cada merge, toda segunda-feira (correções de segurança das bases) e à mão.
on:
  push:
    branches: [main]
  schedule:
    - cron: "0 6 * * 1"
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: imagens-${{ github.ref }}
  cancel-in-progress: false

env:
  REGISTRO: ghcr.io/bula-clara-unb
  # Vira "lora" quando a Release do GGUF existir (Tarefa 25), com a URL e o SHA-256 do arquivo.
  MODELO: base
  GGUF_URL: ""
  GGUF_SHA256: ""

jobs:
  testes:
    name: Testes (pytest)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@SHA # vX
      - uses: actions/setup-python@SHA # vX
        with:
          python-version: "3.12"
          cache: pip
      - name: Dependências do sistema
        run: |
          sudo apt-get update
          sudo apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-por fonts-dejavu-core
      - name: Dependências Python (leves)
        run: pip install pytest pypdf scikit-learn pydantic fastapi requests pillow pytesseract python-multipart httpx
      - name: Rodar testes
        env:
          BULA_RECUPERADOR: tfidf
        run: python -m pytest -q

  imagens:
    name: Imagem ${{ matrix.imagem }}
    needs: testes
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    strategy:
      fail-fast: true
      matrix:
        include:
          - imagem: api
            arquivo: docker/api.Dockerfile
            alvo: producao
          - imagem: ollama
            arquivo: docker/ollama.Dockerfile
            alvo: ""
    steps:
      - uses: actions/checkout@SHA # vX
      - uses: docker/setup-buildx-action@SHA # vX
      - uses: docker/login-action@SHA # vX
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - name: Build para o scan
        uses: docker/build-push-action@SHA # vX
        with:
          context: .
          file: ${{ matrix.arquivo }}
          target: ${{ matrix.alvo }}
          platforms: linux/amd64
          load: true
          tags: bula-clara-${{ matrix.imagem }}:scan
          build-args: |
            MODELO=${{ env.MODELO }}
            GGUF_URL=${{ env.GGUF_URL }}
            GGUF_SHA256=${{ env.GGUF_SHA256 }}
          cache-from: type=gha,scope=${{ matrix.imagem }}
          cache-to: type=gha,mode=max,scope=${{ matrix.imagem }}
      - name: Trivy (falha com CRITICAL que tem correção)
        uses: aquasecurity/trivy-action@SHA # vX
        with:
          image-ref: bula-clara-${{ matrix.imagem }}:scan
          severity: CRITICAL
          ignore-unfixed: true
          exit-code: "1"
          scanners: vuln
      - name: Publicar no GHCR
        uses: docker/build-push-action@SHA # vX
        with:
          context: .
          file: ${{ matrix.arquivo }}
          target: ${{ matrix.alvo }}
          platforms: linux/amd64
          push: true
          tags: |
            ${{ env.REGISTRO }}/bula-clara-${{ matrix.imagem }}:sha-${{ github.sha }}
            ${{ env.REGISTRO }}/bula-clara-${{ matrix.imagem }}:main
          build-args: |
            MODELO=${{ env.MODELO }}
            GGUF_URL=${{ env.GGUF_URL }}
            GGUF_SHA256=${{ env.GGUF_SHA256 }}
          cache-from: type=gha,scope=${{ matrix.imagem }}
          labels: |
            org.opencontainers.image.source=https://github.com/${{ github.repository }}
            org.opencontainers.image.revision=${{ github.sha }}
```
O label `org.opencontainers.image.source` liga o pacote ao repositório no GHCR. Sem ele, o admin não acha onde deixar o pacote público.

- [ ] **Passo 3: `.github/dependabot.yml`**

```yaml
# Atualizações semanais, sempre para a dev (a main só recebe da dev: docs/docker.md e estratégia de branches).
version: 2
updates:
  - package-ecosystem: pip
    directory: "/"
    target-branch: dev
    schedule: { interval: weekly }
  - package-ecosystem: npm
    directory: "/frontend"
    target-branch: dev
    schedule: { interval: weekly }
  - package-ecosystem: docker
    directory: "/docker"
    target-branch: dev
    schedule: { interval: weekly }
  - package-ecosystem: github-actions
    directory: "/"
    target-branch: dev
    schedule: { interval: weekly }
```

- [ ] **Passo 4: validar a sintaxe**

```bash
uvx --from check-jsonschema check-jsonschema --builtin-schema vendor.github-workflows .github/workflows/imagens.yml
uvx --from check-jsonschema check-jsonschema --builtin-schema vendor.dependabot .github/dependabot.yml
```
Esperado: `ok -- validation done` nos dois.

- [ ] **Passo 5: commit**

```bash
git add .github/workflows/imagens.yml .github/dependabot.yml
git commit -m "ci: imagens de produção com Trivy no GHCR e Dependabot para a dev (#29)"
```

O workflow só roda na `main`. Por isso, a primeira publicação de verdade acontece no merge dev → main, depois do PR. Para testar antes, a Tarefa 21 usa as imagens construídas no Mac.

**Fase 2 pronta quando:** as Tarefas 5–16 estão commitadas, `pytest -q` e os testes do app passam, e a pilha da Tarefa 15 subiu no Mac.

---

# Fase 3: no ar

## Tarefa 17: `preparar-vm.sh`

**Files:**
- Create: `deploy/preparar-vm.sh`

- [ ] **Passo 1: o script**

```bash
#!/usr/bin/env bash
# Prepara a VM do Bula Clara (docs/docker.md, "VM"). Pode rodar de novo sem estragar nada.
# Uso, na VM, a partir de uma pasta com este script e o deploy.sh:
#   sudo bash preparar-vm.sh "<chave pública do deploy>" "<origem do app na Vercel>"
set -euo pipefail
CHAVE_DEPLOY="${1:?falta a chave pública do deploy}"
ORIGEM_DO_APP="${2:?falta a origem do app, ex.: https://bula-clara.vercel.app}"
DIR=/opt/bula-clara
AQUI="$(cd "$(dirname "$0")" && pwd)"
export DEBIAN_FRONTEND=noninteractive

echo "== pacotes e atualizações de segurança automáticas"
apt-get update
apt-get -y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold upgrade
apt-get install -y ca-certificates curl git ufw fail2ban unattended-upgrades
echo 'APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";' > /etc/apt/apt.conf.d/20auto-upgrades

echo "== Docker (repositório oficial)"
if ! command -v docker >/dev/null; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update
  apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
cat > /etc/docker/daemon.json <<'EOF'
{ "log-driver": "json-file", "log-opts": { "max-size": "10m", "max-file": "3" } }
EOF
systemctl restart docker

echo "== swap de 2 GB"
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
fi
grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
echo 'vm.swappiness=10' > /etc/sysctl.d/90-bula-clara.conf
sysctl --system >/dev/null

echo "== firewall (o Docker publica 80/443 por conta própria; o ufw fecha o resto)"
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 443/udp
ufw --force enable

echo "== SSH só por chave e fail2ban"
# 00-: o sshd fica com o primeiro valor que lê, e o 50-cloud-init.conf da Azure vem depois.
rm -f /etc/ssh/sshd_config.d/90-bula-clara.conf
cat > /etc/ssh/sshd_config.d/00-bula-clara.conf <<'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
EOF
systemctl reload ssh
systemctl enable --now fail2ban

echo "== usuário deploy, preso ao deploy.sh"
id deploy >/dev/null 2>&1 || useradd --create-home --shell /bin/bash deploy
usermod -aG docker deploy
# O script fica fora da pasta do deploy e é do root: o usuário deploy não consegue trocá-lo.
install -o root -g root -m 0755 "$AQUI/deploy.sh" /usr/local/bin/bula-clara-deploy
install -d -o root -g root -m 0755 /home/deploy/.ssh
echo "command=\"/usr/local/bin/bula-clara-deploy\",no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding $CHAVE_DEPLOY" \
  > /home/deploy/.ssh/authorized_keys
chown root:root /home/deploy/.ssh/authorized_keys
chmod 0644 /home/deploy/.ssh/authorized_keys

echo "== pasta da produção"
install -d -o deploy -g deploy -m 0750 "$DIR"
echo "ORIGEM_DO_APP=$ORIGEM_DO_APP" > "$DIR/config.env"
chown deploy:deploy "$DIR/config.env"

echo "Pronto. Próximo: o primeiro deploy (sudo -u deploy /usr/local/bin/bula-clara-deploy)."
```

- [ ] **Passo 2: conferir com o shellcheck e commit**

```bash
uvx shellcheck-py deploy/preparar-vm.sh || brew install shellcheck && shellcheck deploy/preparar-vm.sh
git add deploy/preparar-vm.sh
git commit -m "build: script que prepara a VM de produção (#29)"
```

## Tarefa 18: `deploy.sh`

**Files:**
- Create: `deploy/deploy.sh`

- [ ] **Passo 1: o script**

```bash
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
  dc pull && dc up -d --remove-orphans && dc exec -T caddy caddy reload --config /etc/caddy/Caddyfile && esperar_saude
}

cp -f "$novo/compose.prod.yml" "$novo/Caddyfile" .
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
```

No primeiro deploy, o `dc pull` baixa as imagens, e o `caddy reload` roda logo depois do `up`. Se o Caddy ainda estiver subindo, o reload falha. Por isso, na primeira vez, o `esperar_saude` sozinho já basta: troque o `&&` do reload por `;` se o primeiro deploy falhar só nesse ponto.

- [ ] **Passo 2: shellcheck e commit**

```bash
shellcheck deploy/deploy.sh
git add deploy/deploy.sh
git commit -m "build: deploy que só sobe o que está na main, com rollback pelo digest (#29)"
```

## Tarefa 19: preparar a VM e primeiro deploy com imagens de teste

O workflow só publica na `main`. Para validar a VM antes do PR, este primeiro deploy usa as imagens construídas no Mac, copiadas para a VM com `docker save`/`docker load`.

- [ ] **Passo 1: chave de deploy**

```bash
ssh-keygen -t ed25519 -N "" -C bula-clara-deploy -f ~/.ssh/id_ed25519_bula_clara_deploy
cat ~/.ssh/id_ed25519_bula_clara_deploy.pub
```
A privada vai para o secret `DEPLOY_SSH_KEY` do environment `producao` (Tarefa 22). Não deixe ela em nenhum outro lugar.

- [ ] **Passo 2: origem do app**

Crie o projeto na Vercel antes (Tarefa 21, passos 1–2) para saber o domínio. Se ainda não existir, use `https://bula-clara.vercel.app` e corrija depois em `/opt/bula-clara/config.env`.

- [ ] **Passo 3: rodar o `preparar-vm.sh`**

```bash
scp -i ~/.ssh/id_ed25519_bula_clara deploy/preparar-vm.sh deploy/deploy.sh \
  azureuser@bula-clara.spaincentral.cloudapp.azure.com:/tmp/
ssh -i ~/.ssh/id_ed25519_bula_clara azureuser@bula-clara.spaincentral.cloudapp.azure.com \
  "sudo bash /tmp/preparar-vm.sh '$(cat ~/.ssh/id_ed25519_bula_clara_deploy.pub)' 'https://bula-clara.vercel.app'"
```
Esperado: termina com "Pronto." Depois, conferir:
```bash
ssh -i ~/.ssh/id_ed25519_bula_clara azureuser@bula-clara.spaincentral.cloudapp.azure.com \
  'free -h; swapon --show; sudo ufw status; sudo fail2ban-client status sshd | head -3; docker --version;
   sudo sshd -T | grep -Ei "passwordauthentication|permitrootlogin|kbdinteractive"'
```
Esperado no `sshd -T`: `passwordauthentication no`, `permitrootlogin no` e `kbdinteractiveauthentication no`.
- [ ] **Passo 4: a chave de deploy só roda o deploy**

```bash
ssh -i ~/.ssh/id_ed25519_bula_clara_deploy -o BatchMode=yes \
  deploy@bula-clara.spaincentral.cloudapp.azure.com 'cat /etc/passwd' 2>&1 | head -3
```
Esperado: em vez do `/etc/passwd`, aparece a saída do deploy ("Deploy de …" e um erro 404 do curl, porque a `main` ainda não tem o `deploy/compose.prod.yml`). Isso mostra que o comando pedido foi ignorado.

- [ ] **Passo 5: portas 80 e 443 no grupo de segurança da Azure**

O ufw não basta: a Azure tem o próprio firewall (NSG) na frente da VM, e o Let's Encrypt precisa da porta 80.
```bash
az network nsg list -o table
az network nsg rule list -g <grupo> --nsg-name <nsg> -o table
```
(ou pelo portal: VM → Rede → Regras de porta de entrada). Se faltar, criar:
```bash
az network nsg rule create -g <grupo> --nsg-name <nsg> -n web --priority 310 \
  --access Allow --protocol '*' --direction Inbound --destination-port-ranges 80 443
```
O `az` roda no Cloud Shell, como na criação da VM.

- [ ] **Passo 6: subir na VM com as imagens do Mac**

As imagens de teste vão direto do Mac para a VM, sem passar pelo GHCR. Assim os pacotes do GHCR nascem pelo workflow (ligados ao repositório) e nenhum token pessoal vai para a VM.
```bash
for img in bula-clara-api:local bula-clara-ollama:local; do
  docker save "$img" | gzip | ssh -i ~/.ssh/id_ed25519_bula_clara \
    azureuser@bula-clara.spaincentral.cloudapp.azure.com 'gunzip | sudo -u deploy docker load'
done
scp -i ~/.ssh/id_ed25519_bula_clara deploy/compose.prod.yml deploy/Caddyfile \
  azureuser@bula-clara.spaincentral.cloudapp.azure.com:/tmp/
ssh -i ~/.ssh/id_ed25519_bula_clara azureuser@bula-clara.spaincentral.cloudapp.azure.com '
  sudo cp /tmp/compose.prod.yml /tmp/Caddyfile /opt/bula-clara/
  sudo chown deploy:deploy /opt/bula-clara/compose.prod.yml /opt/bula-clara/Caddyfile
  cd /opt/bula-clara
  sudo -u deploy sh -c "{ cat config.env; echo API_IMAGEM=bula-clara-api:local; echo OLLAMA_IMAGEM=bula-clara-ollama:local; } > .env"
  sudo -u deploy docker compose -f compose.prod.yml up -d && sleep 240 &&
  sudo -u deploy docker compose -f compose.prod.yml ps && free -h && docker stats --no-stream'
scripts/smoke_producao.sh   # (Tarefa 20)
```
São uns 2–3 GB de upload. Sem `pull`: as imagens já estão na VM.
Esperado: os três `healthy`/`running`, o certificado emitido pelo Let's Encrypt e o smoke test passando. Anote o `free -h` e o `docker stats` para a Tarefa 24.

## Tarefa 20: smoke test

**Files:**
- Create: `scripts/smoke_producao.sh`

- [ ] **Passo 1: o script**

```bash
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
```

- [ ] **Passo 2: rodar contra a VM (depois da Tarefa 19) e commit**

```bash
chmod +x scripts/smoke_producao.sh && shellcheck scripts/smoke_producao.sh && scripts/smoke_producao.sh
git add scripts/smoke_producao.sh
git commit -m "test: smoke test da produção (#29)"
```
Esperado: "Produção ok."

## Tarefa 21: Vercel

**Files:**
- Create: `frontend/vercel.json`

- [ ] **Passo 1: `frontend/vercel.json`**

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "framework": null,
  "installCommand": "pnpm install --frozen-lockfile",
  "buildCommand": "pnpm --filter @bula-clara/tokens build && pnpm --filter @bula-clara/web build",
  "outputDirectory": "apps/web/dist",
  "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }],
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        {
          "key": "Content-Security-Policy",
          "value": "default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; connect-src 'self' https://bula-clara.spaincentral.cloudapp.azure.com; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        },
        { "key": "Strict-Transport-Security", "value": "max-age=31536000" },
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "Referrer-Policy", "value": "no-referrer" },
        { "key": "Permissions-Policy", "value": "camera=(self), microphone=(self), geolocation=(), payment=()" }
      ]
    }
  ]
}
```
A Vercel serve os arquivos que existem antes de aplicar o `rewrites`, então só as rotas do app (`/resposta`, `/sobre`…) caem no `index.html`.

- [ ] **Passo 2: projeto na Vercel**

Pelo dashboard (vercel.com → Add New → Project), com a conta do usuário:
- se a Vercel enxergar o repositório da organização: importe, Root Directory `frontend`, Production Branch `main`;
- se pedir aprovação de admin da organização, siga pelo CLI até o admin aprovar:
  ```bash
  cd frontend && npx vercel@latest link && cd ..
  ```

Nos dois casos, cadastre a variável só para produção:
```bash
cd frontend && npx vercel@latest env add VITE_API_URL production && cd ..
# valor: https://bula-clara.spaincentral.cloudapp.azure.com
```
O projeto usa `pnpm@11.3.0` (`packageManager` do `frontend/package.json`). Para a Vercel usar essa versão em vez de adivinhar pelo lockfile, cadastre também `ENABLE_EXPERIMENTAL_COREPACK=1` (produção e preview). Se o build falhar no `--frozen-lockfile`, confira primeiro a versão do pnpm no log.

Anote o domínio de produção que a Vercel deu (exemplo: `https://bula-clara.vercel.app`). Se for diferente, corrija:
- o `config.env` na VM (`ORIGEM_DO_APP=…`) e rode `sudo -u deploy docker compose -f compose.prod.yml up -d` em `/opt/bula-clara`;
- o padrão do `scripts/smoke_producao.sh`;
- a seção "App na Vercel" do `docs/docker.md`.

Não ligue Vercel Analytics nem Speed Insights.

- [ ] **Passo 3: deploy de produção a partir desta branch (só para validar)**

```bash
cd frontend && npx vercel@latest deploy --prod && cd ..
```
Esperado: a URL de produção abre o app. No celular, fazer uma pergunta pelo app de verdade, e ela é respondida pela VM. No DevTools (aba Rede), a chamada vai direto para `bula-clara.spaincentral.cloudapp.azure.com/api/perguntar`, sem passar pela Vercel, e o console não tem erro de CSP.

- [ ] **Passo 4: cabeçalhos do app**

```bash
curl -sS -D - -o /dev/null https://bula-clara.vercel.app/ | grep -iE "content-security-policy|strict-transport|permissions-policy"
curl -sS -o /dev/null -w '%{http_code}\n' https://bula-clara.vercel.app/sobre
```
Esperado: os três cabeçalhos e `200` no `/sobre`.

- [ ] **Passo 5: commit**

```bash
git add frontend/vercel.json
git commit -m "build: app na Vercel com os cabeçalhos de segurança (#29)"
```

## Tarefa 22: deploy automático e monitor

**Files:**
- Modify: `.github/workflows/imagens.yml`
- Create: `.github/workflows/saude.yml`

- [ ] **Passo 1: job de deploy (acrescentar ao fim do `imagens.yml`)**

```yaml
  deploy:
    name: Deploy na VM
    needs: imagens
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    environment: producao
    concurrency:
      group: deploy-producao
      cancel-in-progress: false
    steps:
      - uses: actions/checkout@SHA # vX
      - name: Deploy
        id: deploy
        env:
          CHAVE: ${{ secrets.DEPLOY_SSH_KEY }}
          HOSTS: ${{ secrets.DEPLOY_KNOWN_HOSTS }}
        run: |
          if [ -z "$CHAVE" ] || [ -z "$HOSTS" ]; then
            echo "::warning::Deploy desligado: faltam os secrets do environment producao (docs/docker.md)."
            echo "feito=false" >> "$GITHUB_OUTPUT"
            exit 0
          fi
          install -m 700 -d ~/.ssh
          printf '%s\n' "$CHAVE" > ~/.ssh/deploy && chmod 600 ~/.ssh/deploy
          printf '%s\n' "$HOSTS" > ~/.ssh/known_hosts
          # A chave só roda o deploy.sh: não manda comando nem arquivo nenhum.
          ssh -i ~/.ssh/deploy -o BatchMode=yes -o StrictHostKeyChecking=yes \
            deploy@bula-clara.spaincentral.cloudapp.azure.com
          echo "feito=true" >> "$GITHUB_OUTPUT"
      - name: Smoke test
        if: steps.deploy.outputs.feito == 'true'
        run: scripts/smoke_producao.sh
```

- [ ] **Passo 2: `.github/workflows/saude.yml`**

```yaml
name: Produção no ar

# Confere a API de produção a cada 30 minutos (docs/docker.md, "Operação"). Se falhar duas vezes seguidas,
# abre uma issue com o rótulo producao-fora-do-ar. Quando volta, fecha. Não guarda nada da resposta.
on:
  schedule:
    - cron: "*/30 * * * *"
  workflow_dispatch:

permissions:
  contents: read
  issues: write

jobs:
  conferir:
    runs-on: ubuntu-latest
    steps:
      - name: Conferir /api/saude
        id: saude
        run: |
          for tentativa in 1 2; do
            if curl -fsS --max-time 20 https://bula-clara.spaincentral.cloudapp.azure.com/api/saude >/dev/null; then
              echo "ok=true" >> "$GITHUB_OUTPUT"; exit 0
            fi
            [ "$tentativa" = 1 ] && sleep 60
          done
          echo "ok=false" >> "$GITHUB_OUTPUT"
      - name: Abrir ou fechar a issue
        env:
          GH_TOKEN: ${{ github.token }}
          OK: ${{ steps.saude.outputs.ok }}
        run: |
          gh label create producao-fora-do-ar --color B60205 \
            --description "A API de produção não respondeu (saude.yml)" -R "$GITHUB_REPOSITORY" 2>/dev/null || true
          aberta=$(gh issue list -R "$GITHUB_REPOSITORY" --label producao-fora-do-ar --state open --json number -q '.[0].number')
          agora=$(date -u '+%d/%m/%Y %H:%M UTC')
          if [ "$OK" = "true" ]; then
            if [ -n "$aberta" ]; then
              gh issue close "$aberta" -R "$GITHUB_REPOSITORY" -c "Voltou a responder em $agora."
            fi
          elif [ -z "$aberta" ]; then
            gh issue create -R "$GITHUB_REPOSITORY" --label producao-fora-do-ar -t "Produção fora do ar" \
              -b "O /api/saude não respondeu duas vezes seguidas em $agora. Se a VM foi parada de propósito para economizar crédito, pode fechar. Senão, ver a seção Operação do docs/docker.md."
          fi
```

- [ ] **Passo 3: validar e commit**

```bash
uvx --from check-jsonschema check-jsonschema --builtin-schema vendor.github-workflows \
  .github/workflows/imagens.yml .github/workflows/saude.yml
git add .github/workflows/imagens.yml .github/workflows/saude.yml
git commit -m "ci: deploy automático pela main com smoke test e monitor da produção (#29)"
```

- [ ] **Passo 4: o que o admin faz (mandar para quem é admin da organização)**

Uma mensagem para o admin com a lista da seção "O que precisa de um admin" do `docs/docker.md` e os valores:
- `DEPLOY_SSH_KEY`: conteúdo de `~/.ssh/id_ed25519_bula_clara_deploy` (enviar por canal privado, nunca na issue);
- `DEPLOY_KNOWN_HOSTS`: saída de `ssh-keyscan -t ed25519 bula-clara.spaincentral.cloudapp.azure.com`.

O usuário decide como e quando mandar. Enquanto isso, o job de deploy só avisa que está desligado.

## Tarefa 23: medir na VM

**Files:**
- Create: `scripts/medir_producao.py`
- Modify: `docs/docker.md` (tabela "Medição na VM")

- [ ] **Passo 1: `scripts/medir_producao.py`**

```python
"""Mede o tempo de resposta da produção (docs/docker.md, "Medição na VM").

Uso: python scripts/medir_producao.py [url da API] [quantas perguntas]
Manda perguntas do data/avaliacao/perguntas.jsonl, uma de cada vez, e mostra a mediana e o p90.
Não guarda as respostas.
"""
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

API = sys.argv[1] if len(sys.argv) > 1 else "https://bula-clara.spaincentral.cloudapp.azure.com"
QUANTAS = int(sys.argv[2]) if len(sys.argv) > 2 else 20
ARQ = Path(__file__).resolve().parent.parent / "data" / "avaliacao" / "perguntas.jsonl"


def perguntas() -> list[str]:
    linhas = [json.loads(linha) for linha in ARQ.read_text(encoding="utf-8").splitlines() if linha.strip()]
    return [p["pergunta"] for p in linhas][:QUANTAS]


def perguntar(texto: str) -> tuple[float, str]:
    corpo = json.dumps({"pergunta": texto}).encode()
    pedido = urllib.request.Request(f"{API}/api/perguntar", data=corpo, headers={"Content-Type": "application/json"})
    inicio = time.perf_counter()
    with urllib.request.urlopen(pedido, timeout=300) as r:
        tipo = json.load(r)["tipo"]
    return time.perf_counter() - inicio, tipo


def main() -> None:
    tempos = []
    for i, p in enumerate(perguntas(), 1):
        segundos, tipo = perguntar(p)
        tempos.append(segundos)
        print(f"{i:2d}  {segundos:6.1f} s  {tipo}")
    tempos.sort()
    p90 = tempos[max(0, round(0.9 * len(tempos)) - 1)]
    print(f"\nmediana {statistics.median(tempos):.1f} s · p90 {p90:.1f} s · última {tempos and segundos:.1f} s")


if __name__ == "__main__":
    main()
```

- [ ] **Passo 2: rodar e anotar**

```bash
head -1 data/avaliacao/perguntas.jsonl   # confere que o campo se chama "pergunta"
$PY scripts/medir_producao.py
ssh -i ~/.ssh/id_ed25519_bula_clara azureuser@bula-clara.spaincentral.cloudapp.azure.com 'free -h; docker stats --no-stream'
```
E pelo portal: VM → Monitorização → Métricas → "CPU Credits Remaining", antes e depois das 20 perguntas.

Para o `/ler-caixa` e o `/transcrever`, use uma foto e um áudio de teste do próprio integrante (que não ficam no git), com `curl -w '%{time_total}'`.

Preencha a tabela "Medição na VM" do `docs/docker.md` com os números e a data. Se a RAM passar de 3,5 GB em uso, ou se aparecer OOM no `docker compose logs`, siga a linha "A API é morta por falta de memória" da tabela de Operação.

- [ ] **Passo 3: commit**

```bash
git add scripts/medir_producao.py docs/docker.md
git commit -m "docs: medição de memória e tempo de resposta na VM (#29)"
```

## Tarefa 24: exportar o LoRA para GGUF (em paralelo)

**Files:**
- Create: `scripts/exportar_gguf.sh`
- Modify: `docs/treino-lora.md`

- [ ] **Passo 1: `scripts/exportar_gguf.sh`**

```bash
#!/usr/bin/env bash
# Junta o LoRA do grupo ao Qwen 2.5 1.5B e gera o GGUF q4_K_M para o Ollama (docs/docker.md, "LoRA em GGUF").
# Roda no Colab, depois do treino (precisa de requirements-treino.txt instalado).
# Uso: bash scripts/exportar_gguf.sh [pasta do adaptador] [pasta de saída]
set -euo pipefail
ADAPTADOR=${1:-modelos/bula-clara-lora}
SAIDA=${2:-modelos/gguf}
mkdir -p "$SAIDA"

python - "$ADAPTADOR" "$SAIDA/juntado" <<'EOF'
import sys

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base = "Qwen/Qwen2.5-1.5B-Instruct"
modelo = AutoModelForCausalLM.from_pretrained(base, torch_dtype=torch.float16)
modelo = PeftModel.from_pretrained(modelo, sys.argv[1]).merge_and_unload()
modelo.save_pretrained(sys.argv[2])
AutoTokenizer.from_pretrained(base).save_pretrained(sys.argv[2])
EOF

[ -d llama.cpp ] || git clone --depth 1 https://github.com/ggml-org/llama.cpp
pip install -q -r llama.cpp/requirements/requirements-convert_hf_to_gguf.txt
python llama.cpp/convert_hf_to_gguf.py "$SAIDA/juntado" --outtype f16 --outfile "$SAIDA/bula-clara-f16.gguf"
cmake -S llama.cpp -B llama.cpp/build -DGGML_CUDA=OFF >/dev/null
cmake --build llama.cpp/build --target llama-quantize -j >/dev/null
llama.cpp/build/bin/llama-quantize "$SAIDA/bula-clara-f16.gguf" "$SAIDA/bula-clara-q4_K_M.gguf" Q4_K_M
sha256sum "$SAIDA/bula-clara-q4_K_M.gguf"
echo "Publicar: gh release create modelo-lora-v1 $SAIDA/bula-clara-q4_K_M.gguf --title 'LoRA do Bula Clara (GGUF q4_K_M)'"
```

- [ ] **Passo 2: seção no `docs/treino-lora.md`**

Acrescentar no fim:
````markdown
## 4. Levar o LoRA para a produção (Ollama)

A produção roda a LLM no Ollama (`docs/docker.md`), que lê modelos em GGUF. Depois do treino, no Colab:

```bash
pip install -r requirements-treino.txt
bash scripts/exportar_gguf.sh modelos/bula-clara-lora modelos/gguf
gh release create modelo-lora-v1 modelos/gguf/bula-clara-q4_K_M.gguf --title "LoRA do Bula Clara (GGUF q4_K_M)"
```

Depois, no `.github/workflows/imagens.yml`, trocar `MODELO: base` por `MODELO: lora`, com a URL do arquivo na
Release em `GGUF_URL` e o SHA-256 que o script imprimiu em `GGUF_SHA256`.

O modelo quantizado pode responder um pouco diferente do que roda no `transformers`. Os números da avaliação
(#7) que vão para o relatório têm que ser medidos de novo com `BULA_LLM=ollama` e esse modelo.
````

- [ ] **Passo 3: commit**

```bash
chmod +x scripts/exportar_gguf.sh && shellcheck scripts/exportar_gguf.sh
git add scripts/exportar_gguf.sh docs/treino-lora.md
git commit -m "docs: como levar o LoRA para o Ollama em GGUF (#29, #2)"
```

Rodar no Colab e publicar a Release depende de alguém ter o adaptador treinado (ele não está no repositório). Isso fica registrado no PR como pendência do grupo.

## Tarefa 25: verificação final

- [ ] **Passo 1: tudo de novo, do zero**

```bash
BULA_RECUPERADOR=tfidf $PY -m pytest -q
cd frontend && pnpm install --frozen-lockfile && pnpm lint && pnpm typecheck \
  && pnpm --filter @bula-clara/web test && pnpm --filter @bula-clara/web build \
  && pnpm --filter @bula-clara/web orcamento && pnpm --filter @bula-clara/web e2e \
  && pnpm --filter @bula-clara/web e2e:ponta-a-ponta && cd ..
docker compose down -v && docker compose run --rm api preparar && docker compose up -d && sleep 90 \
  && curl -fsS http://127.0.0.1:8000/saude && docker compose down
scripts/smoke_producao.sh
```
Esperado: tudo verde. O orçamento de JS não pode passar dos 155 KB (a mudança no `cliente.ts` é de poucos bytes).

- [ ] **Passo 2: conferir a spec contra o que foi feito**

Reler o `docs/docker.md` seção por seção e marcar o que mudou na implementação (versões, digests, domínio da Vercel, ajustes do Caddy ou do read-only). Atualizar a spec onde a realidade ficou diferente.

- [ ] **Passo 3: limpeza**

```bash
docker image rm bula-clara-api:dev bula-clara-api:local bula-clara-ollama:local 2>/dev/null || true
```
Na VM, as imagens `:local` saem sozinhas no `docker image prune -af` do primeiro deploy de verdade.

## Tarefa 26: PR

- [ ] **Passo 1: pedir o OK do usuário para push e PR**

- [ ] **Passo 2: push e PR para a `dev`**

```bash
git push -u origin feat/docker-producao
gh pr create --base dev --title "Docker, produção na Azure e app na Vercel (#29)" --body-file /tmp/corpo-pr.md
```
O corpo do PR, em tom humano ([[writing-tone]]), traz:
- o link para o `docs/docker.md`;
- a correção do `docs/etica.md` e o texto novo da página Sobre;
- o que já está no ar e como testar (URL da Vercel, smoke test);
- as pendências: a lista do admin, o GGUF do LoRA com a nova medição da #7, e a #37 como condição para divulgar;
- `Refs #29` e `Refs #34`. O usuário decide se o PR fecha as duas.

- [ ] **Passo 3: comentar na #29 para a Bia**

Depois do PR aberto, oferecer ao usuário um comentário curto na #29 marcando a Bia (beatrizbranfb), com o link para a linha "Banco de dados" da tabela de decisões do `docs/docker.md`, explicando por que ficamos sem Supabase. O comentário só é postado com o OK do usuário.

---

## Autorrevisão

- **Cobertura da spec:**
  - Decisões e arquitetura: Tarefas 3, 13–15 e 21.
  - Fase 1: Tarefas 1–4. Fase 2: Tarefas 5–16. Fase 3: Tarefas 17–23.
  - LoRA: Tarefa 24.
  - Mudanças na API: CORS (8), limite (7), fila (6–7), logs (7), aquecimento (8), `/falar` (8), `mktemp` (8), `repeat_penalty` (9).
  - Caddy (15), Vercel (21), VM (17, 19), chave de deploy (17–19, 22), containers endurecidos (15), dependências (1, 16), privacidade (12), CI/deploy (16, 22), operação/monitor (22), medição (23).
  - "Antes de abrir ao público": a #37 fica fora deste PR, como condição registrada no PR (Tarefa 26).
- **Placeholders:** as referências de imagem (`DIGEST_*`, `VERSAO_*`) e os `@SHA # vX` das Actions são valores que só existem na hora de implementar. Cada um tem o comando que o obtém (Tarefas 2, 3, 14, 15 e 16).
- **Nomes:**
  - `na_fila`, `FILA`, `zerar_limites`, `configurar_cors`, `aquecer` e `_arquivo_temporario` são usados com os mesmos nomes nos testes e no código.
  - `BULA_INDICE`, `BULA_AQUECER`, `BULA_FALAR`, `BULA_ORIGENS_PERMITIDAS` e `BULA_LIMITE_POR_IP` estão iguais no `config.py`, no Dockerfile, no compose e na spec.
