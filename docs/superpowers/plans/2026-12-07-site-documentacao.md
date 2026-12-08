# Site de documentação no GitHub Pages — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** publicar toda a documentação do Bula Clara (com diagramas Mermaid e o Storybook) num site MkDocs Material no GitHub Pages dos dois repositórios.

**Architecture:** o MkDocs lê a pasta `docs/` que já existe. Um hook em Python inclui os READMEs e corrige os links que saem de `docs/`. Um workflow valida o build nos PRs e, em push na `main`, publica o site e o Storybook (em `/storybook/`) no repositório onde roda.

**Tech Stack:** MkDocs 1.6, MkDocs Material 9.8, Mermaid (via `pymdownx.superfences`), pytest, GitHub Actions (`configure-pages`, `upload-pages-artifact`, `deploy-pages`), pnpm e Storybook (já existentes).

Spec: `docs/superpowers/specs/2026-12-07-site-documentacao-design.md` (issue #110). Branch: `docs/site-documentacao`, a partir da `dev`.

**Regra de commit deste trabalho:** o usuário pediu cuidado com o que é commitado. **Nenhum passo commita sozinho.** Tudo fica no working tree até a Task 10, onde a lista de arquivos é mostrada e o commit só acontece com autorização. `git add` sempre com caminhos explícitos; `.claude/` nunca entra.

---

## Mapa de arquivos

| Arquivo | Novo/alterado | Responsabilidade |
|---|---|---|
| `requirements-docs.txt` | novo | Dependências do site, separadas das da API |
| `mkdocs.yml` | novo | Tema, menu, extensões, exclusões, validação, hook |
| `scripts/mkdocs_links.py` | novo | Hook: inclui READMEs em `como-rodar.md` e corrige links que saem de `docs/` |
| `tests/test_mkdocs_links.py` | novo | Testes do hook (funções puras, sem precisar do mkdocs instalado) |
| `.gitignore` | alterado | Ignorar `site/` |
| `docs/index.md` | novo | Página inicial |
| `docs/como-rodar.md` | novo | Marcadores de inclusão dos READMEs |
| `docs/arquitetura.md` | novo | Diagramas 1–4 e tabela dos agentes |
| `docs/system-design.md` | novo | Requisitos, capacidade, decisões, falhas, escala |
| `docs/pipeline-ingestao.md` | alterado | Seção "Diagrama" no topo (diagrama 5) |
| `docs/treino-lora.md` | alterado | Seção "Ciclo de vida do modelo" no topo (diagrama 6) |
| `docs/docker.md` | alterado | Seção "CI/CD em diagrama" (diagrama 7) + 2 correções |
| `docs/design-system.md` | alterado | Seção "Camadas" no topo (diagrama 8) + link do Storybook |
| `docs/avaliacao.md` | alterado | Link para `resultados/base_vs_lora_2026-12-07.md` |
| `.github/workflows/docs.yml` | novo | Build (PR/main) e deploy (main) |

---

### Task 1: dependências e esqueleto do MkDocs

**Files:**
- Create: `requirements-docs.txt`, `mkdocs.yml`
- Modify: `.gitignore`

- [ ] **Step 1: criar `requirements-docs.txt`**

```text
# Site de documentação (MkDocs). Separado do requirements.txt: não entra nas imagens da API.
mkdocs>=1.6,<2
mkdocs-material==9.8.2
```

- [ ] **Step 2: criar `mkdocs.yml`**

```yaml
site_name: Bula Clara
site_description: A bula do seu remédio, em linguagem simples, e a hora certa de procurar um profissional.
site_url: !ENV [SITE_URL, "https://bula-clara-unb.github.io/challenge_2_bula-clara/"]
repo_url: !ENV [REPO_URL, "https://github.com/bula-clara-unb/challenge_2_bula-clara"]
repo_name: GitHub
edit_uri: ""
docs_dir: docs
copyright: Projeto acadêmico (UnB, Sistemas de Machine Learning 2026/2). Não substitui médico ou farmacêutico.

exclude_docs: |
  superpowers/
  apresentacao.md

theme:
  name: material
  language: pt-BR
  features:
    - navigation.sections
    - navigation.top
    - navigation.indexes
    - search.highlight
    - content.code.copy
  palette:
    - media: "(prefers-color-scheme: light)"
      scheme: default
      primary: indigo
      accent: blue
      toggle:
        icon: material/weather-night
        name: Mudar para o modo escuro
    - media: "(prefers-color-scheme: dark)"
      scheme: slate
      primary: indigo
      accent: blue
      toggle:
        icon: material/weather-sunny
        name: Mudar para o modo claro

plugins:
  - search:
      lang: pt

hooks:
  - scripts/mkdocs_links.py

markdown_extensions:
  - admonition
  - attr_list
  - md_in_html
  - tables
  - toc:
      permalink: true
  - pymdownx.details
  - pymdownx.superfences:
      custom_fences:
        - name: mermaid
          class: mermaid
          format: !!python/name:pymdownx.superfences.fence_code_format

validation:
  omitted_files: warn
  absolute_links: info
  unrecognized_links: warn
  anchors: info

nav:
  - Início:
      - index.md
      - Como rodar: como-rodar.md
  - Visão do projeto:
      - Definições: definicoes.md
      - Ética, segurança e LGPD: etica.md
      - Relatório final: relatorio.md
  - Arquitetura:
      - Visão geral e diagramas: arquitetura.md
      - System design: system-design.md
      - Base de bulas: base-bulas.md
      - Pipeline de ingestão: pipeline-ingestao.md
  - Modelo e IA:
      - Treino LoRA: treino-lora.md
      - Avaliação: avaliacao.md
  - Produção e operação:
      - Docker, deploy e CI/CD: docker.md
  - App e Design System:
      - App web: app-web.md
      - Design system: design-system.md
      - "ADR 0001: arquitetura do design system": adr/0001-arquitetura-do-design-system.md
      - Checklist de acessibilidade: acessibilidade/checklist-manual.md
  - Pesquisa com usuários:
      - Teste de uso: teste-usabilidade.md
```

O Storybook não entra no `nav`: ele só existe no site gerado pelo workflow, e o `--strict` reclamaria. O acesso é pelo
link na página do design system (Task 7) e na página inicial (Task 3).

- [ ] **Step 3: ignorar o site gerado**

Acrescentar ao fim de `.gitignore`:

```text
# Site de documentação gerado pelo MkDocs (e o venv local dele)
site/
.venv-docs/
```

- [ ] **Step 4: instalar num venv local**

Run: `python3 -m venv .venv-docs && .venv-docs/bin/pip install -q -r requirements-docs.txt && .venv-docs/bin/mkdocs --version`
Expected: `mkdocs, version 1.6.x`.

- [ ] **Step 5: build sem strict, só para ver os avisos de partida**

Criar `scripts/mkdocs_links.py` vazio (a Task 2 preenche; um módulo sem funções é um hook válido) e páginas mínimas
`docs/index.md` (`# Bula Clara`) e `docs/como-rodar.md` (`# Como rodar`).

Run: `.venv-docs/bin/mkdocs build 2>&1 | grep -E "WARNING|ERROR" | head -30`
Expected: avisos só das páginas do menu ainda inexistentes (`arquitetura.md`, `system-design.md`) e do link
`../notebooks/treino_colab.ipynb`. Qualquer outro aviso precisa ser tratado na Task 2 ou na página onde aparece.

---

### Task 2: hook de links e inclusão dos READMEs (TDD)

**Files:**
- Create: `scripts/mkdocs_links.py`, `tests/test_mkdocs_links.py`

O hook expõe funções puras (testáveis sem mkdocs) e a função `on_page_markdown` que o MkDocs chama.

- [ ] **Step 1: escrever os testes que falham**

`tests/test_mkdocs_links.py`:

```python
"""Hook do site de documentação (scripts/mkdocs_links.py)."""
import importlib.util
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("mkdocs_links", RAIZ / "scripts" / "mkdocs_links.py")
ml = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ml)

REPO = "https://github.com/org/repo"


def test_link_para_fora_de_docs_vai_para_o_github():
    md = "Veja [o notebook](../notebooks/treino_colab.ipynb)."
    saida = ml.corrigir_links(md, pagina="treino-lora.md", raiz=RAIZ, repo=REPO)
    assert saida == f"Veja [o notebook]({REPO}/blob/main/notebooks/treino_colab.ipynb)."


def test_link_dentro_de_docs_fica_igual():
    md = "[definições](definicoes.md) e [ADR](adr/0001-arquitetura-do-design-system.md#contexto)"
    assert ml.corrigir_links(md, pagina="index.md", raiz=RAIZ, repo=REPO) == md


def test_link_para_pagina_excluida_vai_para_o_github():
    md = "[roteiro](apresentacao.md)"
    saida = ml.corrigir_links(md, pagina="index.md", raiz=RAIZ, repo=REPO)
    assert saida == f"[roteiro]({REPO}/blob/main/docs/apresentacao.md)"


def test_links_externos_e_ancoras_ficam_iguais():
    md = "[app](https://bula-clara.vercel.app) [topo](#topo) [mail](mailto:a@b.c)"
    assert ml.corrigir_links(md, pagina="index.md", raiz=RAIZ, repo=REPO) == md


def test_link_de_subpasta_resolve_pelo_caminho_da_pagina():
    md = "[código](../../bula_clara/agentes/seguranca.py)"
    saida = ml.corrigir_links(md, pagina="acessibilidade/checklist-manual.md", raiz=RAIZ, repo=REPO)
    assert saida == f"[código]({REPO}/blob/main/bula_clara/agentes/seguranca.py)"


def test_readme_incluido_com_links_ajustados_e_titulo_rebaixado(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "docker.md").write_text("x")
    (tmp_path / "frontend").mkdir()
    (tmp_path / "README.md").write_text(
        "# Projeto\n\nVeja [docker](docs/docker.md), [front](frontend/README.md) e [código](bula_clara/api.py).\n"
    )
    (tmp_path / "frontend" / "README.md").write_text("# Frontend\n")
    md = "<!-- incluir: README.md -->\n\n<!-- incluir: frontend/README.md -->"
    saida = ml.incluir_arquivos(md, raiz=tmp_path, repo=REPO)
    assert saida.startswith("## Projeto")
    assert "[docker](docker.md)" in saida
    assert "[front](#frontend)" in saida          # o README do frontend está na mesma página
    assert "## Frontend" in saida
    assert f"[código]({REPO}/blob/main/bula_clara/api.py)" in saida


def test_marcador_de_arquivo_inexistente_falha(tmp_path):
    import pytest
    with pytest.raises(FileNotFoundError):
        ml.incluir_arquivos("<!-- incluir: NAO_EXISTE.md -->", raiz=tmp_path, repo=REPO)


def test_repo_vem_do_ambiente(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", "unb-Sistemas-de-Machine-learning/Challenge2_claudinho")
    assert ml.repo_atual() == "https://github.com/unb-Sistemas-de-Machine-learning/Challenge2_claudinho"
    monkeypatch.delenv("GITHUB_REPOSITORY")
    assert ml.repo_atual() == "https://github.com/bula-clara-unb/challenge_2_bula-clara"
```

- [ ] **Step 2: rodar e ver falhar**

Run: `pytest tests/test_mkdocs_links.py -q`
Expected: FAIL (`FileNotFoundError` ao carregar `scripts/mkdocs_links.py`).

- [ ] **Step 3: implementar `scripts/mkdocs_links.py`**

```python
"""Hook do MkDocs para o site de documentação (mkdocs.yml, docs/superpowers/specs/2026-12-07-site-documentacao-design.md).

1. Em `como-rodar.md`, troca `<!-- incluir: caminho -->` pelo arquivo (READMEs da raiz e do frontend), com o título `#`
   rebaixado para `##` e os links relativos à raiz corrigidos.
2. Em todas as páginas, links relativos que saem de `docs/` ou apontam para páginas excluídas do site viram links
   para o arquivo no GitHub do repositório onde o build roda (GITHUB_REPOSITORY).
"""
import os
import posixpath
import re
from pathlib import Path

PADRAO = "bula-clara-unb/challenge_2_bula-clara"
EXCLUIDAS = ("apresentacao.md", "superpowers/")
_LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)")
_INCLUIR = re.compile(r"<!--\s*incluir:\s*(\S+)\s*-->")


def repo_atual() -> str:
    return "https://github.com/" + os.environ.get("GITHUB_REPOSITORY", PADRAO)


def _externo(alvo: str) -> bool:
    return alvo.startswith(("http://", "https://", "mailto:", "#", "/"))


def _no_github(caminho_na_raiz: str, repo: str, ancora: str) -> str:
    return f"{repo}/blob/main/{caminho_na_raiz}{ancora}"


def corrigir_links(md: str, pagina: str, raiz: Path, repo: str) -> str:
    """`pagina` é o caminho da página dentro de docs/ (ex.: 'acessibilidade/checklist-manual.md')."""
    pasta = posixpath.dirname(pagina)

    def trocar(m: re.Match) -> str:
        texto, alvo = m.group(1), m.group(2)
        if _externo(alvo):
            return m.group(0)
        caminho, _, ancora = alvo.partition("#")
        ancora = f"#{ancora}" if ancora else ""
        na_raiz = posixpath.normpath(posixpath.join("docs", pasta, caminho))
        dentro = na_raiz.startswith("docs/")
        excluida = dentro and na_raiz[len("docs/"):].startswith(EXCLUIDAS)
        if dentro and not excluida:
            return m.group(0)
        return f"[{texto}]({_no_github(na_raiz, repo, ancora)})"

    return _LINK.sub(trocar, md)


def _ancora(titulo: str) -> str:
    """Mesma regra do slugify padrão do Python-Markdown (toc): sem acento, minúsculas, espaços viram hífen."""
    import unicodedata
    t = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    t = re.sub(r"[^\w\s-]", "", t).strip().lower()
    return re.sub(r"[-\s]+", "-", t)


def _links_do_readme(md: str, raiz: Path, repo: str, na_pagina: dict[str, str]) -> str:
    """Links de um README são relativos à raiz do repositório. `na_pagina`: arquivo incluído -> âncora do título."""
    def trocar(m: re.Match) -> str:
        texto, alvo = m.group(1), m.group(2)
        if _externo(alvo):
            return m.group(0)
        caminho, _, ancora = alvo.partition("#")
        ancora = f"#{ancora}" if ancora else ""
        if caminho in na_pagina:
            return f"[{texto}](#{na_pagina[caminho]})"
        if caminho.startswith("docs/") and not caminho[len("docs/"):].startswith(EXCLUIDAS):
            return f"[{texto}]({caminho[len('docs/'):]}{ancora})"
        return f"[{texto}]({_no_github(caminho, repo, ancora)})"

    return _LINK.sub(trocar, md)


def incluir_arquivos(md: str, raiz: Path, repo: str) -> str:
    textos = {c: (Path(raiz) / c).read_text(encoding="utf-8") for c in _INCLUIR.findall(md)}
    na_pagina = {}
    for c, t in textos.items():
        titulo = re.search(r"^# (.+)$", t, flags=re.M)
        if titulo:
            na_pagina[c] = _ancora(titulo.group(1))

    def trocar(m: re.Match) -> str:
        texto = re.sub(r"^# ", "## ", textos[m.group(1)], count=1, flags=re.M)
        return _links_do_readme(texto, Path(raiz), repo, na_pagina)

    return _INCLUIR.sub(trocar, md)


def on_page_markdown(markdown, page, config, files):  # chamado pelo MkDocs
    raiz = Path(config["config_file_path"]).parent
    repo = repo_atual()
    if _INCLUIR.search(markdown):
        markdown = incluir_arquivos(markdown, raiz, repo)
    return corrigir_links(markdown, page.file.src_uri, raiz, repo)
```

O link do README da raiz para `frontend/README.md` vira a âncora do título do README do frontend, que está na mesma
página (`# Frontend do Bula Clara` → `#frontend-do-bula-clara`). A âncora segue a regra do slugify padrão do
Python-Markdown; conferir no Step 3 da Task 3 que o link pula para a seção.

- [ ] **Step 4: rodar e ver passar**

Run: `pytest tests/test_mkdocs_links.py -q`
Expected: `8 passed`.

- [ ] **Step 5: rodar a suíte inteira, para nada quebrar**

Run: `pytest -q`
Expected: os testes existentes continuam passando, mais os 8 novos.

---

### Task 3: páginas `index.md` e `como-rodar.md`

**Files:**
- Create: `docs/index.md`, `docs/como-rodar.md`

- [ ] **Step 1: `docs/como-rodar.md`**

```markdown
# Como rodar

O conteúdo abaixo vem direto dos READMEs do repositório, então está sempre igual ao código.

<!-- incluir: README.md -->

<!-- incluir: frontend/README.md -->
```

- [ ] **Step 2: `docs/index.md`**

Conteúdo, em tom natural (`writing-tone`), com estes blocos e só números que já estão no relatório:
1. Título `# Bula Clara` e a frase "A bula do seu remédio, em linguagem simples, e a hora certa de procurar um profissional."
2. Botão/link para o app: `[Abrir o app](https://bula-clara.vercel.app){ .md-button .md-button--primary }`.
3. Admonition `!!! warning` com o aviso: projeto acadêmico, não substitui médico ou farmacêutico, emergência SAMU 192 e Disque-Intoxicação 0800 722 6001.
4. "A pergunta do projeto": a Essential Question e a decisão apoiada ("posso usar este remédio assim, junto com os outros, ou preciso falar com alguém antes?"), do `definicoes.md`.
5. "Em números": tabela com 54 bulas oficiais da ANVISA; 1.164 trechos; 6 agentes (só 1 escreve); segurança 100% nas perguntas perigosas; interações com recall 94,4% e precisão 100%; fidelidade à bula 57,3% → 83,2% com o LoRA, com a nota *"medido no Colab com o adaptador (transformers); a versão quantizada em produção não foi medida na mesma suíte"*.
6. "Mapa do site": uma linha por seção do menu, com link para a primeira página de cada uma, e o Storybook
   (`[Storybook](storybook/)`, que só existe no site publicado; o `--strict` trata link não reconhecido como aviso, então
   usar a forma HTML `<a href="storybook/">Storybook</a>`, que o MkDocs não valida).

- [ ] **Step 3: build**

Run: `.venv-docs/bin/mkdocs build 2>&1 | grep -E "WARNING|ERROR"`
Expected: avisos só das páginas ainda não criadas (`arquitetura.md`, `system-design.md`). Abrir `site/como-rodar/index.html` e conferir que os dois READMEs aparecem, que "docker" linka `../docker/` e que o link do frontend pula para a seção "Frontend do Bula Clara".

---

### Task 4: `docs/arquitetura.md` (diagramas 1–4)

**Files:**
- Create: `docs/arquitetura.md`

Fontes da verdade: `bula_clara/agentes/*.py`, `bula_clara/config.py`, `bula_clara/multimodal/{ocr,voz}.py`, `deploy/compose.prod.yml`, `docs/docker.md`.

- [ ] **Step 1: escrever a página** com esta estrutura e estes diagramas (o texto em volta de cada um: um parágrafo curto dizendo o que ele mostra).

Título e introdução: `# Arquitetura`, dizendo que a página vai do contexto (quem usa) ao detalhe (uma pergunta passo a passo).

`## Contexto`

````markdown
```mermaid
flowchart LR
    P([Pessoa que toma remédio]) -->|pergunta por texto, foto ou voz| BC[Bula Clara]
    BC -->|resposta simples com a fonte| P
    ANVISA[(Bulário Eletrônico e<br/>Dados Abertos da ANVISA)] -->|bulas oficiais em PDF| BC
    BC -.->|encaminha| PROF([Farmacêutico ou médico])
    BC -.->|emergência| SAMU([SAMU 192 · Disque-Intoxicação<br/>CVV 188])
```
````

`## Contêineres e implantação`

````markdown
```mermaid
flowchart LR
    subgraph Celular
        APP[App web PWA<br/>React]
    end
    subgraph Vercel
        EST[Arquivos estáticos<br/>HTML, JS, CSS]
    end
    subgraph VM["VM na Azure · Standard_B2ls_v2 · 2 vCPUs, 4 GB, sem GPU"]
        CADDY[Caddy<br/>HTTPS]
        subgraph interna["rede interna, sem saída para a internet"]
            API[API FastAPI<br/>6 agentes · ChromaDB<br/>Tesseract · Whisper]
            OLL[Ollama<br/>Qwen2.5-1.5B + LoRA<br/>GGUF Q4_K_M]
        end
    end
    GHCR[(GHCR<br/>imagens da API e do Ollama)]
    EST -->|1) baixa o app| APP
    APP -->|2) pergunta, foto e voz · HTTPS direto| CADDY
    CADDY --> API --> OLL
    GHCR -.->|deploy| VM
```
````

Parágrafo: a pergunta não passa pela Vercel (`docs/etica.md`); a API e o Ollama estão na rede `internal: true` do `deploy/compose.prod.yml`.

`## Os seis agentes`

````markdown
```mermaid
flowchart TD
    FOTO[Foto da caixa] --> OCR[OCR Tesseract] --> CONF{A pessoa confirma?}
    VOZ[Pergunta falada] --> WH[Whisper small] --> CONF
    TXT[Pergunta digitada] --> S1
    CONF -->|sim| S1
    S1[1 · Segurança pré<br/>regras] -->|emergência, autolesão<br/>ou mudança de dose| BLOQ[[Resposta de bloqueio<br/>SAMU, CVV ou profissional]]
    S1 --> ID[2 · Identificador<br/>apelidos + difflib]
    ID --> REC[3 · Recuperador<br/>embeddings + ChromaDB]
    REC --> INT[4 · Interações<br/>busca determinística]
    INT --> SIM[5 · Simplificador<br/>LLM: Qwen + LoRA]
    SIM --> S6[6 · Segurança pós<br/>regras]
    S6 --> RESP[[Resposta com citações<br/>e avisos]]
    classDef llm fill:#1D56B8,color:#fff,stroke:#1D56B8
    classDef seg fill:#FCECEA,stroke:#B60205,color:#13233F
    class SIM llm
    class S1,S6 seg
```
````

Depois do diagrama, a tabela:

| # | Agente | O que faz | Modelo |
|---|---|---|---|
| 1 | Segurança pré | Para a consulta em emergência, autolesão ou pedido de mudar dose | Nenhum: expressões regulares |
| 2 | Identificador | Descobre o remédio, aceitando nome comercial e erro de digitação | Nenhum: apelidos + `difflib` (similaridade ≥ 0,8) |
| 3 | Recuperador | Escolhe as seções da bula pela intenção e busca os trechos | `paraphrase-multilingual-MiniLM-L12-v2` + ChromaDB (TF-IDF como reserva) |
| 4 | Interações | Procura um remédio na seção de interações da bula do outro | Nenhum: busca determinística |
| 5 | Simplificador | Escreve a resposta simples a partir dos trechos, citando `[n]` | Qwen2.5-1.5B-Instruct + LoRA do grupo (Ollama, GGUF) |
| 6 | Segurança pós | Confere doses contra a bula, tira frases de risco, põe avisos | Nenhum: regras |

`## Uma pergunta do começo ao fim`

````markdown
```mermaid
sequenceDiagram
    autonumber
    actor P as Pessoa
    participant A as App (navegador)
    participant API as API (FastAPI)
    participant CH as ChromaDB
    participant LLM as Ollama (Qwen + LoRA)
    P->>A: "Posso tomar ibuprofeno com varfarina?"
    A->>API: POST /perguntar
    API->>API: Segurança pré (regras)
    API->>API: Identificador → Ibuprofeno, Varfarina
    API->>CH: busca trechos (seções de interação)
    CH-->>API: trechos [1]..[4]
    API->>API: Interações (frase da bula como evidência)
    API->>LLM: trechos + interações confirmadas
    LLM-->>API: texto simples com [n]
    API->>API: Segurança pós (doses, frases de risco, avisos)
    API-->>A: resposta, avisos, trechos e bulas
    A-->>P: frase curta + aviso + fonte
```
````

Fechar com links para `system-design.md`, `pipeline-ingestao.md`, `treino-lora.md` e `docker.md`.

Regras de Mermaid para todos os diagramas deste plano (ajustadas na verificação da Task 9): rótulo de seta sem
parênteses nem "1." ou "1)" (quebra o parser ou vira lista markdown; usar "passo 1: ..."); rótulo que começa com `@`
vai entre aspas; nada de preenchimento claro em `classDef`, porque o tema escuro do Material sobrescreve a cor do texto
e ele some: destacar só com borda (`stroke`, `stroke-width`, `stroke-dasharray`); diagramas com muitas caixas em linha
ficam ilegíveis na largura da página, então usar `flowchart TD`/`TB` (implantação, ingestão, ciclo do modelo) ou
agrupar (CI/CD com a esteira numa caixa só; sequência sem o Caddy e com `Note over`).

- [ ] **Step 2: conferir os fatos contra o código**

Run: `grep -n "class Agente" bula_clara/agentes/*.py; grep -n "MODELO_EMBEDDING\|OLLAMA_MODELO" bula_clara/config.py; grep -n "internal" deploy/compose.prod.yml`
Expected: os seis agentes, o modelo de embeddings e a rede interna batem com o que está na página.

- [ ] **Step 3: build**

Run: `.venv-docs/bin/mkdocs build 2>&1 | grep -E "WARNING|ERROR"`
Expected: só o aviso de `system-design.md` ainda inexistente.

---

### Task 5: `docs/system-design.md`

**Files:**
- Create: `docs/system-design.md`

- [ ] **Step 1: escrever a página** com estas seções. Números só destas fontes: `docs/definicoes.md` (metas), `docs/docker.md` (VM, custo, Ollama), `docs/relatorio.md` (avaliação), a medição em produção de 07/12 (6 a 40 s, poucas perguntas). O que não foi medido aparece como "não medido".

1. `## Requisitos` — tabela "Requisito | Meta | Situação": funcionais (responder pela bula com citação; identificar remédio por texto, foto e voz; avisar interação; bloquear emergência e mudança de dose) e não funcionais (latência ≤ 10 s, meta do `definicoes.md`; privacidade: nada sai do servidor, sem login, sem guardar pergunta; custo dentro do crédito de estudante; acessibilidade AA/AAA com axe no CI).
2. `## Capacidade` — VM `Standard_B2ls_v2` (2 vCPUs, 4 GiB, sem GPU, Spain Central); `OLLAMA_NUM_PARALLEL=1` e `OLLAMA_MAX_LOADED_MODELS=1` (uma geração por vez; as outras esperam); modelo GGUF Q4_K_M de 940 MB; latência em produção de 6 a 40 s por pergunta (07/12, poucas perguntas, não é benchmark); throughput sustentado: não medido. Custo: ~US$ 39/mês, crédito até ~fevereiro de 2027.
3. `## Decisões e alternativas` — tabela curta (LLM local × API paga; RAG por seção × fine-tuning sozinho; ChromaDB × pgvector; regras de segurança × confiar no LLM; Vercel só para estáticos × rewrite `/api`), linkando a seção 4 do `relatorio.md`.
4. `## Pontos únicos de falha` — uma VM só, sem réplica; se ela para, o app abre mas não responde (o `saude.yml` abre issue); o índice ChromaDB é montado no build da imagem, então atualizar a base exige novo deploy.
5. `## Como escalar` — em ordem de impacto: GPU (latência); réplicas da API atrás do Caddy; fila para o LLM; ingestão agendada que atualiza o índice de produção (hoje não atualiza); orquestrador (Airflow, Prefect) só quando houver várias fontes e dependências entre tarefas.

- [ ] **Step 2: build**

Run: `.venv-docs/bin/mkdocs build 2>&1 | grep -E "WARNING|ERROR"`
Expected: nenhum aviso de página faltando.

---

### Task 6: diagramas 5 e 6 nas páginas de ingestão e treino

**Files:**
- Modify: `docs/pipeline-ingestao.md` (logo depois do título), `docs/treino-lora.md` (logo depois do título)

- [ ] **Step 1: `pipeline-ingestao.md`** — inserir depois da primeira linha de descrição:

````markdown
## Diagrama

```mermaid
flowchart LR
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
````

- [ ] **Step 2: `treino-lora.md`** — inserir depois do título:

````markdown
## Ciclo de vida do modelo

```mermaid
flowchart LR
    B[(Bulas e trechos)] --> DS[Dataset de exemplos<br/>gerar_dataset_finetune.py]
    DS --> TR[Treino LoRA<br/>Colab, GPU T4]
    TR --> AV[Avaliação base × LoRA<br/>101 perguntas]
    AV --> GG[Mescla + GGUF Q4_K_M<br/>exportar_gguf.sh]
    GG --> RL[(Release<br/>modelo-lora-v1)]
    RL --> IMG[Build da imagem do Ollama<br/>confere o SHA-256]
    IMG --> PROD[Produção]
    classDef manual fill:#FCECEA,stroke:#B60205,color:#13233F
    classDef auto fill:#E8EEF7,stroke:#1D56B8,color:#13233F
    class DS,TR,AV,GG,RL manual
    class IMG,PROD auto
```

Em rosa, os passos manuais (feitos no Colab e publicados à mão); em azul, os automáticos (GitHub Actions, a cada
merge na `main`). Resultado do treino e da avaliação no [relatório](relatorio.md#5-fine-tuning-lora).
````

Conferir a âncora: Run `grep -n "^## 5" docs/relatorio.md` e, se o MkDocs gerar outra âncora, usar a gerada (ver `site/relatorio/index.html`).

- [ ] **Step 3: build**

Run: `.venv-docs/bin/mkdocs build 2>&1 | grep -E "WARNING|ERROR"`
Expected: sem avisos novos.

---

### Task 7: diagramas 7 e 8, correções no `docker.md` e link no `avaliacao.md`

**Files:**
- Modify: `docs/docker.md:18`, `docs/docker.md:103`, `docs/docker.md` (seção nova), `docs/design-system.md`, `docs/avaliacao.md`

- [ ] **Step 1: correções no `docker.md`**

Linha 18, trocar `Ollama, com o LoRA do grupo convertido para GGUF. Enquanto o GGUF não existe, o \`qwen2.5:1.5b\` base` por:
`Ollama, com o LoRA do grupo convertido para GGUF (em produção desde 07/12, #105 e #106). Para voltar ao base, \`MODELO: base\` no \`imagens.yml\``.

Linha 103, trocar `Os números do relatório vêm dessa medição.` por:
`Essa medição não foi feita: os números do relatório vêm do Colab, com o adaptador aplicado pelo transformers, e a versão quantizada em produção não passou pela mesma suíte.`

- [ ] **Step 2: seção "CI/CD em diagrama" no `docker.md`**, logo antes da seção de CI e deploy (procurar o título com `grep -n "^## " docs/docker.md`):

````markdown
## CI/CD em diagrama

```mermaid
flowchart LR
    PR[PR para dev ou main] --> CI[CI<br/>pytest · frontend · app web · axe]
    PR --> DOCB[Docs<br/>build do site]
    MAIN[Merge na main] --> IMG[Imagens e deploy]
    SEG[Toda segunda 6h] --> IMG
    SEG --> ING[Ingestão Incremental<br/>valida o pipeline]
    MAIN --> DOCS[Docs<br/>publica o site]
    IMG --> T[testes] --> B[build API e Ollama] --> TV[Trivy] --> GH[(GHCR)] --> D[deploy na VM] --> S[teste de saúde]
    CRON[A cada 30 min] --> SA[Produção no ar<br/>abre issue se cair]
```
````

- [ ] **Step 3: seção "Camadas" no topo do `design-system.md`**, depois do título:

````markdown
## Camadas

```mermaid
flowchart LR
    TK["@bula-clara/tokens<br/>Style Dictionary<br/>cores, tipografia, espaço"] --> CSS["tokens.css<br/>padrão e alto contraste"]
    CSS --> UI["@bula-clara/ui<br/>componentes React Aria"]
    UI --> WEB["@bula-clara/web<br/>app PWA"]
    UI --> SB[Storybook<br/>documentação interativa]
```

O Storybook está publicado junto com este site: <a href="../storybook/" target="_blank">abrir o Storybook</a>.
````

O link `../storybook/` é relativo à página `design-system/` no site gerado. Conferir no Step 5 da Task 9 que ele abre o Storybook.

- [ ] **Step 4: link no `avaliacao.md`** — no parágrafo do LoRA (perto da linha 70, "O fine-tuning LoRA … Seção 5.2"), acrescentar no fim da frase:
`Tabelas completas em [base_vs_lora_2026-12-07.md](../resultados/base_vs_lora_2026-12-07.md).` O hook transforma em link do GitHub.

- [ ] **Step 5: build strict**

Run: `.venv-docs/bin/mkdocs build --strict`
Expected: `INFO - Documentation built in ...` sem `WARNING`.

---

### Task 8: workflow `docs.yml`

**Files:**
- Create: `.github/workflows/docs.yml`

- [ ] **Step 1: escrever o workflow** (setup de Node e pnpm copiado do job `frontend` do `ci.yml`)

```yaml
name: Docs

# Site de documentação (MkDocs + Storybook) no GitHub Pages (#110). Valida o build nos PRs e publica na main,
# no repositório onde roda (o nosso e o de entrega dos professores).
on:
  pull_request:
    branches: [dev, main]
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: docs-${{ github.ref }}
  # Nunca cancelar um deploy do Pages no meio; nos PRs, só o último build interessa.
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

jobs:
  build:
    name: Build do site
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pages: write   # o configure-pages lê a configuração do Pages do repositório
    steps:
      - uses: actions/checkout@v7

      - uses: actions/setup-python@v6
        with:
          python-version: "3.12"
          cache: pip
          cache-dependency-path: requirements-docs.txt

      - name: Dependências do site
        run: pip install -r requirements-docs.txt

      - name: Endereço do Pages
        id: pages
        if: github.event_name != 'pull_request'
        uses: actions/configure-pages@v6

      - name: Build (strict)
        env:
          REPO_URL: https://github.com/${{ github.repository }}
        run: |
          # Nos PRs não há base_url: sem SITE_URL, o mkdocs.yml usa o endereço padrão.
          if [ -n "${{ steps.pages.outputs.base_url }}" ]; then export SITE_URL="${{ steps.pages.outputs.base_url }}/"; fi
          mkdocs build --strict

      - uses: pnpm/action-setup@v6
        with:
          package_json_file: frontend/package.json

      - uses: actions/setup-node@v7
        with:
          node-version: 24
          cache: pnpm
          cache-dependency-path: frontend/pnpm-lock.yaml

      - name: Storybook
        working-directory: frontend
        run: |
          pnpm install --frozen-lockfile
          pnpm build-storybook

      - name: Storybook dentro do site
        run: cp -r frontend/packages/ui/storybook-static site/storybook

      - uses: actions/upload-pages-artifact@v5
        with:
          path: site

  deploy:
    name: Publicar no Pages
    needs: build
    if: github.event_name != 'pull_request' && github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    permissions:
      pages: write
      id-token: write
    environment:
      name: github-pages
      url: ${{ steps.deploy.outputs.page_url }}
    steps:
      - id: deploy
        uses: actions/deploy-pages@v5
```

Versões das actions: conferir a última major de `actions/setup-python`, `configure-pages`, `upload-pages-artifact` e
`deploy-pages` com `gh api repos/actions/<nome>/releases/latest --jq .tag_name` e usar essas.

- [ ] **Step 2: validar a sintaxe**

Run: `python3 -c "import yaml,sys; yaml.safe_load(open('.github/workflows/docs.yml'))" && echo ok`
Expected: `ok`.

---

### Task 9: verificação local completa

- [ ] **Step 1:** `.venv-docs/bin/mkdocs build --strict` → sem `WARNING`.
- [ ] **Step 2:** `pytest -q` → tudo passando.
- [ ] **Step 3:** Storybook dentro do site, como no workflow: `(cd frontend && pnpm build-storybook) && cp -r frontend/packages/ui/storybook-static site/storybook`.
- [ ] **Step 4:** servir o `site/` gerado: `python3 -m http.server 8765 -d site` (em background).
- [ ] **Step 5:** no Chrome (aba nova), abrir `http://localhost:8765/` e conferir:
  - os 8 diagramas desenham (arquitetura: 4; ingestão, treino, docker, design system: 1 cada);
  - alternar para o modo escuro e ver que os diagramas continuam legíveis (texto escuro nas caixas claras);
  - nenhum diagrama mostra "Unsupported markdown";
  - buscar "LoRA" e ver resultados;
  - "Como rodar" mostra os dois READMEs com links funcionando;
  - o link "abrir o Storybook" do design system abre o Storybook;
  - o link do notebook em "Treino LoRA" abre o GitHub.
- [ ] **Step 6:** parar o servidor e apagar `site/` e `.venv-docs/` (ignorados, mas não precisam ficar).

---

### Task 10: commit, PR e checks (só com autorização)

- [ ] **Step 1:** conferir que `scripts/mkdocs_links.py` é a versão completa da Task 2 (não o arquivo vazio da Task 1)
  e mostrar ao usuário `git status --short` e a lista exata de arquivos:
  `requirements-docs.txt mkdocs.yml scripts/mkdocs_links.py tests/test_mkdocs_links.py .gitignore docs/index.md docs/como-rodar.md docs/arquitetura.md docs/system-design.md docs/pipeline-ingestao.md docs/treino-lora.md docs/docker.md docs/design-system.md docs/avaliacao.md .github/workflows/docs.yml docs/superpowers/specs/2026-12-07-site-documentacao-design.md docs/superpowers/plans/2026-12-07-site-documentacao.md`.
- [ ] **Step 2:** com o OK, commits atômicos com `git add` de caminhos explícitos (sem co-autor nem rodapé):
  1. `docs: spec e plano do site de documentação (#110)` — spec e plano
  2. `build(docs): MkDocs Material com hook de links e testes (#110)` — requirements-docs, mkdocs.yml, hook, testes, .gitignore
  3. `docs: início, como rodar, arquitetura e system design (#110)` — 4 páginas novas
  4. `docs: diagramas de ingestão, modelo, CI/CD e design system (#110)` — 5 páginas alteradas
  5. `ci: publica o site de documentação no GitHub Pages (#110)` — docs.yml
- [ ] **Step 3:** push da branch e PR para a `dev` com `Closes #110`, em tom natural, explicando o site, os dois endereços e que a publicação depende de habilitar o Pages antes do merge na `main`.
- [ ] **Step 4:** acompanhar os checks (o job `build` do Docs precisa passar). Merge na `dev` só com o OK do usuário.

---

### Task 11: publicação (só com autorização, nesta ordem)

- [ ] **Step 1:** habilitar o Pages com fonte GitHub Actions nos dois repositórios (não publica nada sozinho):
  `gh api -X POST repos/bula-clara-unb/challenge_2_bula-clara/pages -f build_type=workflow`
  `gh api -X POST repos/unb-Sistemas-de-Machine-learning/Challenge2_claudinho/pages -f build_type=workflow`
- [ ] **Step 2:** PR `dev → main`, checks verdes, merge. Acompanhar o "Docs" e o "Imagens e deploy" na `main`.
- [ ] **Step 3:** `git checkout main && git pull origin main && git push entrega main`. Acompanhar o "Docs" no repositório dos professores.
- [ ] **Step 4:** abrir os dois sites e conferir a página inicial, um diagrama e o Storybook:
  `https://bula-clara-unb.github.io/challenge_2_bula-clara/` e `https://unb-sistemas-de-machine-learning.github.io/Challenge2_claudinho/`.
- [ ] **Step 5:** opcional, com o OK do usuário: trocar o "Website" do About do repositório dos professores para o site de documentação, ou manter o app (hoje é o app).

---

## Parte 2: páginas do estado atual (Revisão 2 da spec)

Mesma regra de commit: nada é commitado sem o usuário ver a lista de arquivos.

### Task 12: menu e exclusões
- [ ] `mkdocs.yml`: novo `nav` (spec, Revisão 2) e `exclude_docs` com as specs originais e `acessibilidade/`.
- [ ] Tirar as seções de diagrama da primeira versão de `pipeline-ingestao.md`, `treino-lora.md`, `docker.md` e
  `design-system.md` (mantendo as correções do `docker.md` e o status do `design-system.md`).

### Task 13: páginas novas, uma por vez, conferindo no código
- [ ] `arquitetura.md`, `api.md`, `agentes.md`, `foto-e-voz.md`, `bulas-e-ingestao.md`
- [ ] `modelo.md`, `metricas.md`
- [ ] `infraestrutura.md`, `seguranca.md`
- [ ] `frontend.md`
- [ ] `system-design.md`, `index.md`, `como-rodar.md` (ajustes e links)
- [ ] Busca por `#[0-9]`, "Semana", "fora desta spec", "Status" nas páginas do site: nada pode sobrar.

### Task 14: verificação
- [ ] `mkdocs build --strict` sem aviso.
- [ ] Todos os diagramas passam no `mermaid.parse()` e aparecem legíveis no tema claro e no escuro (Chrome).
- [ ] Links para as specs excluídas apontam para o GitHub.
- [ ] Mostrar a lista de arquivos ao usuário; commit só com autorização.
