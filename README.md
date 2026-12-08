# Bula Clara 💊

Assistente multiagente que explica **bulas oficiais da ANVISA** em linguagem simples, verifica **interações** entre
os medicamentos do usuário e aplica **regras de segurança**. A LLM é um **Qwen2.5-1.5B-Instruct ajustado pelo grupo com LoRA**.

- **App:** https://bula-clara.vercel.app
- **Documentação** (arquitetura, diagramas, API, modelo, métricas, produção e design system): https://unb-sistemas-de-machine-learning.github.io/Challenge2_claudinho/

Challenge 2 — Tópicos Especiais em Software (UnB/FCTE) · Big Idea: Qualidade de Vida
Definições do projeto (problema, stakeholders, riscos, métricas): [`docs/definicoes.md`](docs/definicoes.md)

## Arquitetura

```
pergunta ─► Segurança (pré) ─► Identificador ─► Recuperador (RAG) ─► Interações ─► Simplificador (LLM) ─► Segurança (pós) ─► resposta + fontes
              regras             nome/apelido/     ChromaDB +           cruza a seção 4     Qwen2.5 + LoRA      valida doses,
              emergência         erro de digitação embeddings,         das bulas           (único agente       citação, avisos
              e dose                               filtro por seção                         que usa LLM)
```

| Pasta/arquivo | Conteúdo |
|---|---|
| `bula_clara/ingestao.py` | PDF → 9 seções da RDC 47/2009 → `data/chunks.jsonl` |
| `bula_clara/pipeline_ingestao.py` | ingestão incremental com manifesto, quarentena e upsert ([`docs/pipeline-ingestao.md`](docs/pipeline-ingestao.md)) |
| `bula_clara/catalogo.py` | catálogo ANVISA (`DADOS_ABERTOS_MEDICAMENTOS.csv`) com status `ok`/`pendente` e lotes |
| `bula_clara/recuperador.py` | ChromaDB + embeddings multilíngues (reserva: TF-IDF) |
| `bula_clara/llm.py` | backends `hf` (local + LoRA), `ollama`, `mock` |
| `bula_clara/agentes/` | um arquivo por agente + `orquestrador.py` |
| `scripts/baixar_bulas.py` | baixa as bulas do Bulário Eletrônico |
| `scripts/validar_bulas.py` | confere as 9 seções das bulas do MVP ([`docs/base-bulas.md`](docs/base-bulas.md)) |
| `scripts/gerar_dataset_finetune.py` / `treinar_lora.py` / `plotar_treino.py` | fine-tuning LoRA e gráfico de perda ([`docs/treino-lora.md`](docs/treino-lora.md)) |
| `scripts/avaliar.py` | métricas: LLM puro × RAG × multiagentes |
| `notebooks/treino_colab.ipynb` | treino no Colab (GPU T4 gratuita) |
| `frontend/` | design system e interface web ([`frontend/README.md`](frontend/README.md)) |

## Rodar (resumo)

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt   # o -dev é só para o pytest
python scripts/baixar_bulas.py          # ou baixe os PDFs à mão para data/bulas/ (ver docs/base-bulas.md)
python scripts/validar_bulas.py         # confere se os 15 do MVP têm ≥ 8/9 seções
python -m bula_clara.ingestao
python -m bula_clara.recuperador        # cria o índice
python -m bula_clara.cli "Posso tomar ibuprofeno com losartana?" --trace
uvicorn bula_clara.api:app --reload     # http://localhost:8000/docs
pytest -q                               # testes (não precisam de modelo)
```

Variáveis úteis: `BULA_LLM=hf|ollama|mock`, `BULA_RECUPERADOR=chroma|tfidf`, `BULA_LORA=caminho/do/adaptador`.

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

> ⚠️ Projeto acadêmico. Não substitui médico ou farmacêutico. Emergência: SAMU 192 · Disque-Intoxicação 0800-722-6001.

## Semana 4 — Multimodal (foto e voz)

```bash
pip install -r requirements-multimodal.txt
# + instalar o Tesseract com Português (Windows: https://github.com/UB-Mannheim/tesseract/wiki)
python -m bula_clara.cli --foto caixa.jpg --trace                  # identifica o remédio pela foto
python -m bula_clara.cli "posso tomar com varfarina?" --foto caixa.jpg
python -m bula_clara.cli --audio pergunta.ogg --falar              # pergunta falada, resposta em mp3
python scripts/avaliar_imagens.py                                  # acurácia nas fotos de data/avaliacao/fotos/
```
API da página do remédio: `GET /medicamentos/{id}` devolve a ficha do remédio (contrato em `docs/app-web.md`):
as seções da bula na ordem da RDC 47/2009 e a data da versão da bula no formato `MM/AAAA`
(`data/bulas/metadados.json`, ver `docs/pipeline-ingestao.md`). O `id` é o nome do remédio na base, em
minúsculas e sem acento (`losartana`, `drospirenona+etinilestradiol`); fora desse formato a API responde 422.
A procedência completa (arquivo, origem, data de coleta) fica em `bula_clara.pagina.montar_pagina`.
Quem já tinha o índice ChromaDB criado antes disso precisa reconstruí-lo (`python -m bula_clara.recuperador`):
os campos de procedência só entram no índice quando ele é criado, e sem isso `origem` e `data_coleta` vêm
`null` nos trechos do `/perguntar`.

API: `POST /perguntar-multimodal` (form-data: `pergunta`, `medicamentos_em_uso`, `imagem`, `audio`) e `POST /falar`.
Código: `bula_clara/multimodal/` (OCR e voz), `bula_clara/agentes/leitor_imagem.py`, `bula_clara/assistente.py`.
