# Bulas e ingestão

A base tem **54 bulas do paciente** baixadas do Bulário Eletrônico da ANVISA, que viram **1.164 trechos** no índice.
As bulas ficam no repositório (`data/bulas/*.pdf`), junto com a procedência de cada uma
(`data/bulas/metadados.json`). O índice de produção é montado a partir delas, no build da imagem da API.

## As 9 seções da RDC 47/2009

A RDC ANVISA nº 47/2009 padroniza a bula do paciente em 9 perguntas. O sistema usa essas seções em tudo: para buscar
(o Recuperador filtra por seção), para citar ("seção 4 da bula") e para montar a ficha do remédio no app.

| Nº | Id | Nome curto | Título na bula |
|---|---|---|---|
| 1 | `indicacao` | Para que serve | Para que este medicamento é indicado? |
| 2 | `funcionamento` | Como funciona | Como este medicamento funciona? |
| 3 | `contraindicacao` | Quando não usar | Quando não devo usar este medicamento? |
| 4 | `precaucoes_interacoes` | Antes de usar / Interações | O que devo saber antes de usar este medicamento? |
| 5 | `armazenamento` | Como guardar | Onde, como e por quanto tempo posso guardar este medicamento? |
| 6 | `posologia` | Como usar | Como devo usar este medicamento? |
| 7 | `esquecimento` | Se esquecer uma dose | O que devo fazer quando eu me esquecer de usar este medicamento? |
| 8 | `reacoes_adversas` | Efeitos colaterais | Quais os males que este medicamento pode me causar? |
| 9 | `superdose` | Superdose | O que fazer se alguém usar uma quantidade maior do que a indicada? |

## Do PDF ao índice

```mermaid
flowchart TB
    PDF["data/bulas/nome.pdf<br/>nome do arquivo = nome do remédio<br/>nome__fabricante.pdf quando há mais de um"] --> H["SHA-256 do arquivo"]
    MAN[("manifesto.json anterior<br/>hash, status e procedência<br/>de cada arquivo")] --> D
    META[("metadados.json<br/>origem, fabricante,<br/>versao_bula, data_coleta")] --> D
    H --> D{"detectar_delta"}
    D -->|"parser ou modelo de<br/>embeddings mudou, ou --forcar"| TOT["reconstrução total"]
    D -->|"hash e procedência iguais"| INAL["inalterado<br/>fica como está"]
    D -->|"novo ou mudou"| TXT["pypdf extrai o texto<br/>limpeza: NFC, hífen invisível,<br/>palavra quebrada no fim da linha"]
    TOT --> TXT
    TXT --> CORTE["corta Dizeres legais e<br/>Histórico de alteração da bula"]
    CORTE --> SEC["divide nas 9 seções pelos títulos<br/>título fora da ordem 1 a 9 é citação,<br/>não seção nova"]
    SEC --> Q{"portão de qualidade"}
    Q -->|"menos de 8 seções<br/>ou remédio já ingerido<br/>por outro arquivo"| QUA["quarentena<br/>sem trechos · motivo no manifesto"]
    Q -->|"8 ou 9 seções"| CH["trechos de até 1.200 caracteres<br/>150 de sobreposição<br/>corte em fim de linha ou de frase"]
    CH --> EMB["embeddings<br/>paraphrase-multilingual-MiniLM-L12-v2<br/>384 dimensões, CPU"]
    EMB --> IDX[("ChromaDB · coleção bulas<br/>distância de cosseno<br/>upsert em lotes de 256")]
    CH --> JSONL[("chunks.jsonl")]
    QUA --> NOVO[("manifesto.json novo<br/>+ relatório da execução")]
    CH --> NOVO
```

Detalhes de cada etapa (`bula_clara/pipeline_ingestao.py`, `ingestao.py` e `secoes.py`):

- **Delta pelo hash.** Só os arquivos novos ou alterados são processados. Os removidos e os alterados têm os trechos
  antigos apagados do índice (`delete where fonte = arquivo`) antes do `upsert` dos novos. Mudar a versão do parser
  ou o modelo de embeddings força a reconstrução de tudo, porque os vetores antigos deixam de servir.
- **Títulos.** As expressões aceitam variações dos PDFs: "ESTE" ou "ESSE", "MEDICAMENTO" ou "PRODUTO"
  (fitoterápicos), numeração com ponto, hífen ou parêntese, e o título quebrado em duas linhas.
- **Portão de qualidade.** Uma bula precisa de pelo menos 8 das 9 seções reconhecidas (`MIN_SECOES`). Abaixo disso,
  ela fica em quarentena, com o motivo ("apenas 6/9 seções reconhecidas"). Um segundo arquivo do mesmo remédio também
  vai para a quarentena, para a base não ter duas bulas diferentes respondendo pela mesma pergunta. Remédio sem
  classe terapêutica cadastrada entra, mas com o aviso `sem_classes_em_conhecimento`, porque as interações dele só
  serão achadas pelo nome.
- **Escrita atômica.** O `chunks.jsonl`, o manifesto e o relatório são gravados num arquivo temporário e renomeados,
  para uma execução interrompida não deixar um arquivo pela metade.
- **No build da imagem**, o pipeline roda com `--falhar-em-quarentena`: se alguma bula do repositório cair na
  quarentena, o build falha e nada vai para a produção.

## Um trecho

Cada trecho guarda de onde veio. O id é `remédio::seção::parte`.

```json
{
  "id": "losartana::posologia::0",
  "medicamento": "losartana",
  "secao": "posologia",
  "secao_nome": "Como usar",
  "texto": "…",
  "fonte": "losartana.pdf",
  "origem": "Bulário Eletrônico da ANVISA",
  "fabricante": null,
  "versao_bula": "2025-11-03",
  "data_coleta": "2026-11-20"
}
```

No ChromaDB, o texto é o documento e o resto vai nos metadados (o Chroma não aceita `null`, então os campos vazios
ficam de fora). O filtro do Recuperador usa `medicamento` e `secao`.

## Procedência

`data/bulas/metadados.json` tem uma entrada por arquivo:

| Campo | O que é |
|---|---|
| `origem` | "Bulário Eletrônico da ANVISA" |
| `fabricante` | Preenchido quando a base tem mais de uma bula do mesmo remédio |
| `versao_bula` | A data em que a ANVISA aprovou aquele texto ("Esta bula foi aprovada pela Anvisa em dd/mm/aaaa"). Só é preenchida quando a bula traz exatamente uma data assim; se não traz, ou traz datas diferentes, fica `null`. Nunca é chutada |
| `data_coleta` | O dia em que o grupo baixou o PDF |

O app mostra a versão no selo da fonte ("Losartana, versão de 11/2025", ou "data da versão não informada") e na ficha do remédio. Mudar a procedência de um arquivo
também conta como mudança no delta.

## As 54 bulas

Ácido acetilsalicílico, Aerofrin, Aerolin, Alginac, Amoxicilina, AtivB, Atomoxetina, Belspan, Bilastina,
Budesonida, Captopril, Climatrix, Clonidina, Clopidogrel, Concor, Corticorten, Dipirona, Doxiciclina,
Drospirenona + etinilestradiol, Duloxetina, Enalapril, Expec, Fenbip, Hidroclorotiazida, Ibuprofeno, Levotiroxina,
Lítio, Losartana, Metformina, Musculare, Neopiridin, Neosoro, Nimesulida, Omeprazol, Ondansetrona, Paracetamol,
Percof, Perfenol, Perfenol Multi, Prednisolona, Profergan, Quetiapina, Rosuvastatina cálcica, Seakalm, Secnidazol,
Sepurin, Sinvastatina, Succinato de sumatriptana, Toragesic, Tramadol, Trometamol cetorolaco, Tylenol, Tylenol Sinus
e Varfarina.

Os 15 primeiros remédios escolhidos (os mais comuns em farmácia: dipirona, paracetamol, ibuprofeno, ácido
acetilsalicílico, losartana, enalapril, captopril, hidroclorotiazida, metformina, sinvastatina, omeprazol,
amoxicilina, varfarina, clopidogrel e levotiroxina) estão em `MEDICAMENTOS_MVP`. O pipeline avisa se algum deles
faltar (`--exigir-mvp` faz isso virar erro), e o Whisper recebe os nomes deles no fim do prompt.

## Catálogo da ANVISA

`bula_clara/catalogo.py` cruza o CSV de Dados Abertos da ANVISA (`DADOS_ABERTOS_MEDICAMENTOS.csv`, só registros
válidos) com o manifesto. Cada princípio ativo ganha um status: `ok` (bula ingerida), `quarentena` ou `pendente`. O
comando `--proximo-lote 15` lista os próximos pendentes para baixar. O CSV não entra na imagem de produção: o catálogo
é uma ferramenta do grupo para crescer a base.

## Quando roda

| Onde | Pasta | O que faz |
|---|---|---|
| Build da imagem da API (estágio `dados`) | `data/bulas/` do commit | Ingestão completa, índice ChromaDB e falha se houver quarentena. **É assim que a produção recebe bulas novas**: commit do PDF e do `metadados.json`, merge na `main`, deploy |
| Workflow "Ingestão Incremental" (segundas, 6h UTC, e em PR que mexe na ingestão) | `tests/fixtures` por padrão | Valida o pipeline com TF-IDF e sem índice, guarda o estado entre execuções no cache do Actions e publica o manifesto e o relatório como artefato. Não mexe na produção |
| Na máquina do grupo | `data/bulas/` | `python -m bula_clara.pipeline_ingestao` (`--dry-run` para simular, `--forcar` para reconstruir tudo) |
