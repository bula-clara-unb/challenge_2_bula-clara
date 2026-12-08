# Como rodar

Há três jeitos de rodar o Bula Clara localmente, do mais leve ao mais completo. Os três usam as 54 bulas que já estão
no repositório (`data/bulas/`), sem baixar nada da ANVISA.

| Jeito | Precisa de | Respostas |
|---|---|---|
| [Só o app, com dados de exemplo](#so-o-app-com-dados-de-exemplo) | Python e Node | De mentira (bulas fictícias e LLM `mock`); o app mostra a faixa "Versão de teste" |
| [Com Docker](#com-docker) | Docker | De verdade, com o Ollama e o modelo base |
| [Python direto](#python-direto) | Python 3.12, Tesseract, alguns GB para o PyTorch | De verdade, com o modelo que você escolher |

## Só o app, com dados de exemplo

Dois terminais, a partir da raiz do repositório. A API não baixa nenhum modelo.

```bash
# terminal 1: a API
pip install -r requirements.txt
python scripts/dados_de_exemplo.py
BULA_DADOS=data/exemplo BULA_LLM=mock BULA_RECUPERADOR=tfidf uvicorn bula_clara.api:app --reload --port 8000
```

```bash
# terminal 2: o app
cd frontend
corepack enable           # Node 22 ou mais novo, pnpm 11
pnpm install
pnpm --filter @bula-clara/tokens build
pnpm --filter @bula-clara/web dev     # http://localhost:5173
```

O Vite repassa `/api` para a porta 8000, então não precisa configurar CORS. Com `BULA_DEBUG=1` na API, o app mostra
o funcionamento interno dos agentes.

## Com Docker

Sem instalar Python, Tesseract nem PyTorch. A imagem de desenvolvimento é a mesma base da produção (Linux x86_64); no
Mac com chip Apple, ligue "Use Rosetta for x86_64/amd64 emulation" no Docker Desktop.

```bash
docker compose run --rm api preparar          # primeira vez: ingestão das bulas e índice ChromaDB
docker compose up                              # API em http://127.0.0.1:8000, com o Ollama e o qwen2.5:1.5b
BULA_LLM=mock docker compose up --no-deps api  # sem o Ollama, para máquinas com pouca memória
docker compose run --rm --no-deps -e BULA_RECUPERADOR=tfidf api pytest -q
```

O app continua com `pnpm --filter @bula-clara/web dev` em `frontend/` e fala com a API pela porta 8000.

## Python direto

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
pip install -r requirements-multimodal.txt            # foto e voz; precisa do Tesseract com português
python -m bula_clara.pipeline_ingestao                # trechos, manifesto e índice ChromaDB em data/
python -m bula_clara.cli "Posso tomar ibuprofeno com losartana?" --trace
BULA_DEBUG=1 uvicorn bula_clara.api:app --reload      # http://localhost:8000/docs
```

Tesseract com português: `sudo apt install tesseract-ocr tesseract-ocr-por` no Linux, `brew install tesseract
tesseract-lang` no Mac.

A CLI também aceita foto e voz:

```bash
python -m bula_clara.cli --foto caixa.jpg --trace
python -m bula_clara.cli "posso tomar com varfarina?" --foto caixa.jpg
python -m bula_clara.cli --audio pergunta.ogg --falar
```

### Variáveis de ambiente

| Variável | Padrão | O que faz |
|---|---|---|
| `BULA_LLM` | `hf` | `hf` (transformers local, com o LoRA se existir), `ollama` ou `mock` |
| `BULA_LORA` | `modelos/bula-clara-lora` | Pasta do adaptador LoRA para o backend `hf` |
| `OLLAMA_URL`, `OLLAMA_MODELO` | `http://localhost:11434`, `qwen2.5:1.5b` | Onde está o Ollama e qual modelo usar |
| `BULA_RECUPERADOR` | `chroma` | `chroma` (embeddings) ou `tfidf` (sem modelo nenhum) |
| `BULA_DADOS`, `BULA_INDICE` | `data/`, `data/indice` | Pasta das bulas e dos trechos, e do índice |
| `BULA_TOP_K`, `BULA_MAX_TOKENS` | `4`, `350` | Trechos por busca e tokens nos modos de avaliação |
| `BULA_OCR` | `tesseract` | `tesseract` ou `easyocr` |
| `BULA_WHISPER` | `small` | Tamanho do modelo do Whisper |
| `BULA_DEBUG` | desligado | Abre o `/docs` e devolve o trace dos agentes. Nunca em produção |
| `BULA_ORIGENS_PERMITIDAS` | vazio | Origens liberadas no CORS, separadas por vírgula |

Os limites da API (por IP, fila) também têm variáveis; estão em [API](api.md#limites-e-fila).

## Testes

```bash
python -m pytest -q        # não precisa de modelo; use BULA_RECUPERADOR=tfidf se não tiver o chromadb
```

## Frontend

```bash
cd frontend
pnpm --filter @bula-clara/ui exec playwright install chromium   # uma vez só
pnpm --filter @bula-clara/tokens test     # gera os tokens e testa o contraste
pnpm storybook                            # http://localhost:6006
pnpm --filter @bula-clara/ui test         # componentes e stories, com axe
pnpm --filter @bula-clara/web test        # Vitest do app
pnpm --filter @bula-clara/web e2e         # telas com axe, contra o build, com respostas gravadas
pnpm --filter @bula-clara/web e2e:ponta-a-ponta   # o fluxo contra a API de verdade
pnpm lint && pnpm typecheck
```

As respostas gravadas (`frontend/apps/web/e2e/cenarios/`) são geradas pelo backend com
`python scripts/gravar_cenarios.py`; nunca são editadas à mão.

## Este site

```bash
python -m venv .venv-docs && .venv-docs/bin/pip install -r requirements-docs.txt
.venv-docs/bin/mkdocs serve     # http://127.0.0.1:8000
```

`mkdocs build --strict` falha com link quebrado ou página fora do menu; é o que o CI roda.
