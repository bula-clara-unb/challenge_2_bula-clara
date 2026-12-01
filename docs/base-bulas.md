# Base de bulas do MVP (issue #1)

Objetivo: ter as bulas **do paciente** reais dos 15 medicamentos do MVP ingeridas, indexadas e com
**≥ 8 das 9 seções** da RDC ANVISA 47/2009 reconhecidas em cada uma.

## Medicamentos do MVP

Definidos em `bula_clara/config.py` (`MEDICAMENTOS_MVP`), e é de lá que leem o download e o validador:

dipirona · paracetamol · ibuprofeno · ácido acetilsalicílico · losartana · enalapril · captopril ·
hidroclorotiazida · metformina · sinvastatina · omeprazol · amoxicilina · varfarina · clopidogrel · levotiroxina

## Passo a passo

```bash
source .venv/bin/activate
python scripts/baixar_bulas.py          # 1. tenta baixar pela API do bulário
python scripts/registrar_procedencia.py # 1b. registra origem e datas em data/bulas/metadados.json (#22)
python scripts/validar_bulas.py         # 2. confere as 9 seções de cada bula (sai com erro se faltar algo)
python -m bula_clara.ingestao           # 3. gera data/chunks.jsonl (mostra n/9 e quais seções faltam)
python -m bula_clara.recuperador        # 4. cria o índice
python -m bula_clara.cli "Posso tomar ibuprofeno com losartana?" --trace   # 5. teste
```

### 1. Download

`scripts/baixar_bulas.py` usa a API interna do site do Bulário Eletrônico, que não é documentada.
**Situação em 20/11/2026: a API responde `403 Forbidden` a qualquer consulta feita fora do navegador.**
O script agora para na primeira recusa (para não ficar insistindo no site da ANVISA) e lista os arquivos
que faltam baixar à mão. Não tentamos contornar o bloqueio, por exemplo imitando um navegador.

**Download manual** (o caminho que vale hoje):

1. Acesse <https://consultas.anvisa.gov.br/#/bulario/> e pesquise o princípio ativo.
2. Prefira o **genérico** ou o **medicamento de referência**.
3. Baixe a **Bula do Paciente** (não a "do Profissional", que tem outras seções).
4. Salve em `data/bulas/` com o nome do princípio ativo, usando `_` no lugar de espaço:
   `data/bulas/acido_acetilsalicilico.pdf`, `data/bulas/losartana.pdf`, …
   Sufixos são aceitos: `losartana_potassica.pdf` ou `losartana__EMS.pdf` também valem para "losartana".

Os PDFs ficam no git, em `data/bulas/`, junto com `data/bulas/metadados.json` (procedência). Depois de salvar
um PDF novo, rode `python scripts/registrar_procedencia.py` (ver `docs/pipeline-ingestao.md`).

**Atalho para os passos 4 e o registro: `scripts/importar_bulas.py`.** Baixe as bulas normalmente no seu
navegador; elas vão para a pasta Downloads com qualquer nome (`bula_1796164685497.pdf`). Depois rode:

```
python scripts/importar_bulas.py
```

Para cada PDF baixado nos últimos 2 dias, o script:
- confere se é **Bula do Paciente** e ignora a do profissional e outros PDFs;
- **sugere o nome** a partir da capa: a marca®, se houver, senão o princípio ativo sem o sal (`cloridrato de sertralina` → `sertralina`). Você confirma com Enter ou digita outro nome;
- move o PDF para `data/bulas/<nome>.pdf` e registra a procedência no `metadados.json`: fabricante, versão aprovada escrita na bula e data do download. Assim, não é preciso rodar o `registrar_procedencia.py` depois.

O script **não acessa o site da ANVISA**, só organiza o que já foi baixado à mão, então a decisão acima continua valendo. Nas 54 bulas da base, a sugestão de nome coincidiu com o nome escolhido em 49. Nas outras 5, ele sugeriu a marca ou o nome sem o sal, e basta corrigir na confirmação. Opções: `--dias N`, `--copiar` (mantém o original), `--sim` (aceita tudo) e `--pasta`.

### 2. Validação das seções

`scripts/validar_bulas.py` imprime uma linha por medicamento:

```
medicamento               seções  situação
losartana                    9/9  ✓ losartana.pdf
omeprazol                    7/9  ✗ omeprazol.pdf  (falta: Se esquecer uma dose, Superdose)
dipirona                       —  ✗ sem bula em data/bulas
...
14/15 medicamentos com ≥ 8/9 seções reconhecidas.
```

O código de saída é `0` só quando os 15 passam. O mínimo vem de `config.MIN_SECOES` (8).

### Se uma bula não atingir 8/9

Os títulos são encontrados por expressões regulares em `bula_clara/secoes.py` (lista `SECOES`). Para corrigir:

1. Veja o texto que o PDF devolve:
   `python -c "from bula_clara.ingestao import ler_texto; print(ler_texto(__import__('pathlib').Path('data/bulas/X.pdf')))"`
2. Procure o título da seção que falta e compare com o padrão em `SECOES`.
3. Ajuste o padrão e acrescente a variação em `tests/test_secoes_validacao.py` para ela não voltar a quebrar.

Variações que já são aceitas:

| Variação | Exemplo |
|---|---|
| Numeração com `.`, `-`, `)` ou sem espaço | `1 - PARA QUE…`, `2) COMO…`, `3.QUANDO…` |
| Título quebrado em duas linhas | `…ANTES DE USAR ESTE` / `MEDICAMENTO?` |
| "EU" e "ME" opcionais no esquecimento | `QUANDO ME ESQUECER…`, `QUANDO EU ESQUECER…` |
| "OS" opcional nos males | `QUAIS MALES QUE ESTE MEDICAMENTO…` |
| "ESTE" ou "ESSE" | `COMO ESSE MEDICAMENTO FUNCIONA?` |
| "PRODUTO" no lugar de "MEDICAMENTO" (fitoterápicos) | `PARA QUE ESTE PRODUTO É INDICADO?` (Seakalm) |
| Acento decomposto pelo PDF (NFD) | `É` extraído como `E` + `◌́` (o texto passa a ser normalizado para NFC) |
| Hífen invisível (U+00AD) e palavra quebrada no fim da linha | `medica-`/`mento` |
| Citação de outra seção no meio do texto | `(ver item` / `3. QUANDO NÃO DEVO USAR…)` dentro da seção 4: títulos fora da ordem 1→9 são ignorados |

### O que é cortado

Depois da seção 9, os PDFs reais trazem **Dizeres legais** (registro MS, CNPJ, farmacêutico responsável, SAC)
e a tabela **Histórico de alteração de bula**, que às vezes repete títulos de seção. Nada disso é texto para o
paciente: sem o corte, a seção "Superdose" chegava a ~5.000 caracteres de tabela. O texto agora é
truncado no primeiro desses marcadores, e todas as bulas validadas terminam na frase padrão
"Ligue para 0800 722 6001, se você precisar de mais orientações".

## Resultado com as bulas reais (22/11/2026)

As 15 bulas do MVP foram baixadas manualmente do Bulário Eletrônico, **todas com 9/9 seções**
(`python scripts/validar_bulas.py` → `15/15`):

| Medicamento | Seções | Chunks |
|---|---|---|
| ácido acetilsalicílico | 9/9 | 29 |
| amoxicilina | 9/9 | 19 |
| captopril | 9/9 | 19 |
| clopidogrel | 9/9 | 32 |
| dipirona | 9/9 | 35 |
| enalapril | 9/9 | 23 |
| hidroclorotiazida | 9/9 | 28 |
| ibuprofeno | 9/9 | 18 |
| levotiroxina | 9/9 | 29 |
| losartana | 9/9 | 25 |
| metformina | 9/9 | 24 |
| omeprazol | 9/9 | 19 |
| paracetamol | 9/9 | 13 |
| sinvastatina | 9/9 | 18 |
| varfarina | 9/9 | 17 |

Total: 348 chunks. `cli "Posso tomar ibuprofeno com losartana?" --trace` (TF-IDF + LLM mock) identifica os dois
medicamentos, recupera a seção 4 das duas bulas (o trecho da losartana sobre anti-inflamatórios reduzirem o
efeito na pressão) e detecta a interação.

## O que foi feito nesta etapa

- `bula_clara/config.py`: a lista do MVP e o mínimo de seções (`MEDICAMENTOS_MVP`, `MIN_SECOES`) ficam num lugar só.
- `scripts/baixar_bulas.py`: para no primeiro `401/403` e imprime o caminho exato de cada PDF que falta.
- `scripts/validar_bulas.py` (novo): verifica o critério de pronto da issue e retorna código de saída.
- `bula_clara/ingestao.py`: além de `n/9`, mostra **quais** seções não foram reconhecidas.
- `bula_clara/secoes.py`: padrões mais tolerantes (tabela acima), normalização Unicode, corte dos dizeres
  legais/histórico e títulos aceitos só em ordem crescente.
- `tests/test_secoes_validacao.py` (novo): cobre as variações e o validador.
- Os passos 3–5 (ingestão → índice → CLI) foram verificados de ponta a ponta com as bulas fictícias de
  `tests/fixtures/` (TF-IDF + LLM mock): 4/4 bulas com 9/9 seções e a interação ibuprofeno × losartana detectada.

## Base ampliada: 54 bulas (01/12/2026)

Além das 15 do MVP, entraram 39 bulas baixadas à mão do Bulário (genéricos e marcas, inclusive combinações
e fitoterápicos). Com elas a base tem **54 bulas, todas com 9/9 seções** (1.165 chunks).

- **Fitoterápicos.** A bula do Seakalm (passiflora) escreve "ESTE PRODUTO" nos títulos e era reconhecida
  com 5/9. Os padrões de `secoes.py` aceitam "MEDICAMENTO" ou "PRODUTO"; nenhuma outra bula mudou.
- **Nome do arquivo = nome na base.** Bulas de marca ficam com o nome da marca (`concor.pdf`,
  `tylenol_sinus.pdf`); genéricos, com o princípio ativo (`rosuvastatina_calcica.pdf`).
- **Classes terapêuticas** (`bula_clara/conhecimento.py`, usadas pelo Agente de Interações): as 54 bulas
  têm entrada em `CLASSES`. O critério é o mesmo do MVP:
  - o nome do princípio ativo entra sempre;
  - um termo de classe só entra se alguma bula da base usa esse termo nas seções 3 ou 4;
  - termos genéricos que aparecem fora de contexto de interação (corticosteroide, antidepressivo,
    anti-histamínico, sedativo, opioide, contraceptivo…) estão em `TERMOS_FRACOS`. Eles só contam quando a
    frase também fala de risco ("aumenta", "reduz", "evite"…).

  Com a base real, aparecem com a frase da bula como evidência, por exemplo: lítio × ibuprofeno,
  varfarina × cetoprofeno (Fenbip) e clonidina × bisoprolol (Concor).
- **Princípio ativo → bula de marca** (`APELIDOS`): "salbutamol" → Aerolin, "prednisona" → Corticorten,
  "bisoprolol" → Concor, "cetoprofeno" → Fenbip, "ciclobenzaprina" → Musculare, e outros. Também entraram as
  grafias dos genéricos ("rosuvastatina" → `rosuvastatina calcica`, "sumatriptana", "cetorolaco"…).
- **Identificador** (`agentes/identificador.py`):
  - o nome de uma bula da base vale mais que um apelido igual: "tylenol" abre `tylenol.pdf`, e não mais a
    bula de paracetamol;
  - entre dois nomes encontrados, vale o mais longo: "tylenol sinus" não conta também como "tylenol".
- **Efeito no catálogo** (`catalogo.py`): o catálogo passa os princípios ativos do CSV da ANVISA pelos
  mesmos `APELIDOS`. Por isso "prednisona" aparece como `corticorten`, com bula disponível.

Para acrescentar uma bula: salve o PDF, rode `registrar_procedencia.py` e `validar_bulas.py`, e acrescente
a entrada em `CLASSES` conferindo os termos nas seções 3/4 das outras bulas.

## Status

- [x] Baixar manualmente os PDFs (a API está bloqueando com 403): 15/15.
- [x] `python scripts/validar_bulas.py` → 15/15 com 9/9 seções.
- [x] Ingestão → índice → CLI de ponta a ponta com as bulas reais.

Fica para depois, fora do escopo da #1: gerar o índice com o recuperador padrão (ChromaDB + embeddings).
Aqui ele foi validado com TF-IDF.
