# Pipeline de Ingestão Incremental

Este pipeline permite evoluir a base de bulas do Bula Clara de forma contínua e segura sem reprocessar arquivos que não mudaram.

## Diagrama

```mermaid
flowchart TD
    PDF[(Bulas em data/bulas/<br/>PDF ou TXT)] --> DELTA{SHA-256 mudou?}
    DELTA -->|não| PULA[Pula: zero retrabalho]
    DELTA -->|sim| EXT[Extrai o texto]
    EXT --> SEC[Separa nas 9 seções<br/>da RDC 47/2009]
    SEC --> QUAL{8 de 9 seções<br/>e sem duplicata?}
    QUAL -->|não| QUAR[Quarentena]
    QUAL -->|sim| CH[Trechos em<br/>data/chunks.jsonl]
    CH --> EMB[Embeddings<br/>MiniLM multilíngue]
    EMB --> DB[(ChromaDB)]
```

Em produção, o índice é montado no **build da imagem da API**, a partir das bulas que estão no git. O workflow
semanal "Ingestão Incremental" roda por padrão na pasta `tests/fixtures`: ele valida o pipeline, mas não atualiza a
base de produção.

## Como funciona

1. **Detecção de delta (`SHA-256`):** compara os arquivos em `data/bulas/` (`.pdf` e `.txt`) com o histórico salvo em `data/manifesto.json`:
   - **Inalterados:** mesmo `SHA-256` e mesmos metadados — são pulados (zero retrabalho).
   - **Novos / modificados:** apenas esses passam pela extração de texto e segmentação na RDC ANVISA 47/2009.
   - **Removidos:** seus chunks são removidos de `data/chunks.jsonl` e do índice vetorial.
   - **Mudança de versão:** se `VERSAO_PARSER` ou `MODELO_EMBEDDING` em `bula_clara/config.py` mudar (ou com `--forcar`), o pipeline dispara reconstrução completa automaticamente.
2. **Portão de qualidade:**
   - Exige no mínimo `config.MIN_SECOES` (8/9 seções) para ativar a bula. Arquivos abaixo do mínimo ou com medicamento duplicado entram em **quarentena** (não contaminam `data/chunks.jsonl` nem o índice).
   - Medicamentos válidos ainda ausentes em `bula_clara/conhecimento.py` (`CLASSES`) geram aviso `sem_classes_em_conhecimento` no relatório.
3. **Escrita atômica e upsert no ChromaDB:**
   - `data/chunks.jsonl`, `data/manifesto.json` e o relatório em `data/relatorios/` são gravados via arquivo temporário + `os.replace`.
   - O ChromaDB recebe apenas remoção das fontes alteradas/removidas e `upsert` dos chunks novos/modificados.

## Procedência das bulas (`metadados.json`)

Cada bula tem uma entrada em `data/bulas/metadados.json` dizendo de onde veio e de quando é (issue #22):

```json
{
  "losartana.pdf": {
    "origem": "Bulário Eletrônico da ANVISA",
    "fabricante": null,
    "versao_bula": "2025-11-03",
    "data_coleta": "2026-11-20"
  }
}
```

- `versao_bula`: a data "aprovada pela Anvisa em dd/mm/aaaa" escrita na própria bula. Se a bula não traz
  essa data, ou traz datas diferentes (PDF com várias apresentações), fica `null` e a interface mostra
  "data da versão não informada". Nunca preenchemos com uma data chutada.
- `data_coleta`: dia em que o PDF foi baixado (mitigação do risco R5 de `docs/definicoes.md`).
- `fabricante`: quando `null`, é inferido do sufixo `__FABRICANTE` no nome do arquivo, se existir.

`scripts/baixar_bulas.py` preenche a entrada sozinho. Para PDF baixado à mão, rode
`python scripts/registrar_procedencia.py` logo depois de salvar o arquivo (usa a data de modificação do
arquivo como `data_coleta` e não mexe em entradas que já existem).

Esses campos vão para cada chunk, para o manifesto, para os `trechos` do `POST /perguntar` e para a
ficha do remédio em `GET /medicamentos/{id}` (lá só a data da versão, como `MM/AAAA`). Mudar um deles faz o pipeline reprocessar o arquivo.

Na primeira execução depois dessa mudança, um manifesto antigo não tem `origem` nem `data_coleta`, então
**todas as bulas aparecem como modificadas e são reprocessadas uma vez**. É esperado; nas execuções
seguintes volta a ser incremental. Se o índice ChromaDB for antigo, reconstrua com
`python -m bula_clara.recuperador`.

## Execução local (CLI)

```bash
python -m bula_clara.pipeline_ingestao
# ou pelo script wrapper:
python scripts/rodar_ingestao.py
```

Opções principais:
- `--dry-run`: simula o delta e o portão de qualidade sem alterar `chunks.jsonl`, `manifesto.json` nem o índice.
- `--forcar`: força reprocessamento e reconstrução total do índice.
- `--sem-indice`: atualiza apenas `chunks.jsonl` e `manifesto.json` (útil em ambientes sem `chromadb`).
- `--falhar-em-quarentena`: sai com código `1` se algum arquivo estiver em quarentena.
- `--exigir-mvp`: sai com código `1` se faltar algum medicamento de `MEDICAMENTOS_MVP`.
- `--json`: imprime o relatório completo em JSON na saída padrão.

## Rotina no GitHub Actions

O workflow `.github/workflows/ingestao-incremental.yml` executa o pipeline:
- **Agendado:** toda segunda-feira às 06:00 UTC (`cron: "0 6 * * 1"`).
- **Manual (`workflow_dispatch`):** permite escolher `pasta`, `forcar`, `dry_run` e `falhar_em_quarentena`.
- **Em PRs/pushes:** quando há mudanças nos módulos de ingestão/segmentação.

O estado incremental entre execuções no Actions é preservado em `.ingestao-state/` via `actions/cache`, e o manifesto + relatório são publicados como artefato (`ingestao-relatorio`).

## Catálogo oficial da ANVISA (`ok` × `pendente`) e lotes incrementais

O módulo `bula_clara/catalogo.py` cruza o arquivo oficial `DADOS_ABERTOS_MEDICAMENTOS.csv` (Dados Abertos da ANVISA) com `data/manifesto.json` sem editar o CSV original:

- **`ok`**: medicamento ativo no `manifesto.json` (já ingerido e aprovado no portão de qualidade).
- **`quarentena`**: arquivo presente no manifesto, mas barrado pelo portão de qualidade.
- **`pendente`**: presente no catálogo oficial ou no MVP, ainda sem bula ingerida.

```bash
# 1. Baixar o CSV oficial e listar os próximos 15 medicamentos sem "ok"
python -m bula_clara.catalogo --baixar --proximo-lote 15

# 2. Exportar a tabela de acompanhamento (delimitada por ';' em UTF-8 para Excel)
python -m bula_clara.catalogo --exportar-csv data/catalogo.csv

# 3. Após colocar novos PDFs em data/bulas/, rodar o pipeline incremental
# (quando DADOS_ABERTOS_MEDICAMENTOS.csv existir, o catálogo é atualizado automaticamente)
python -m bula_clara.pipeline_ingestao
```

