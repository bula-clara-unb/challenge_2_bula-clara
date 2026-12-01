# App web do Bula Clara

O app que a pessoa usa. A spec está em `docs/app-web.md`, e os componentes vêm de `@bula-clara/ui`.

## Rodar

São dois terminais, a partir da raiz do repositório.

**1. A API, com as bulas de exemplo** (não baixa modelo nenhum):

```bash
pip install -r requirements.txt   # ou só: fastapi uvicorn pydantic pypdf scikit-learn requests pillow pytesseract python-multipart
python scripts/dados_de_exemplo.py
BULA_DADOS=data/exemplo BULA_LLM=mock BULA_RECUPERADOR=tfidf uvicorn bula_clara.api:app --reload --port 8000
```

Para ver o funcionamento interno dos agentes (`DemoTrace`), acrescente `BULA_DEBUG=1`.

**2. O app:**

```bash
cd frontend
pnpm install
pnpm --filter @bula-clara/web dev    # http://localhost:5173
```

Enquanto a API usar o LLM `mock` ou as bulas de exemplo, toda tela mostra a faixa "Versão de teste". As respostas são de mentira.

Para respostas de verdade, troque as variáveis da API: bulas reais ingeridas (`BULA_DADOS` padrão) e `BULA_LLM=ollama` (ou `hf`).

## Testes

```bash
pnpm --filter @bula-clara/web test           # Vitest
pnpm --filter @bula-clara/web e2e            # telas com axe, contra o build, com respostas gravadas
pnpm --filter @bula-clara/web e2e:ponta-a-ponta   # o fluxo contra a API de verdade (sobe tudo sozinho)
```

As respostas gravadas ficam em `e2e/cenarios/` e são geradas pelo backend (`python scripts/gravar_cenarios.py`). Nunca edite à mão.

## Trabalhando numa tela nova

1. Leia as regras da seção "Regras que valem para todas as telas" da spec.
2. Monte a tela só com componentes de `@bula-clara/ui`, dentro da `Moldura`.
3. Teste a lógica no Vitest e a tela no Playwright, com o axe nas quatro situações de `e2e/apoio.ts`.
