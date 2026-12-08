"""Hook do MkDocs para o site de documentação (mkdocs.yml, docs/superpowers/specs/2026-12-07-site-documentacao-design.md).

1. Em `como-rodar.md`, troca `<!-- incluir: caminho -->` pelo arquivo (READMEs da raiz e do frontend), com os títulos
   descidos um nível (`#` vira `##`) e os links relativos à raiz corrigidos.
2. Em todas as páginas, links relativos que saem de `docs/` ou apontam para páginas excluídas do site viram links
   para o arquivo no GitHub do repositório onde o build roda (GITHUB_REPOSITORY).
"""
import os
import posixpath
import re
import unicodedata
from pathlib import Path

PADRAO = "bula-clara-unb/challenge_2_bula-clara"
# O mesmo que o exclude_docs do mkdocs.yml: as specs de trabalho ficam no repositório, fora do site.
EXCLUIDAS = (
    "apresentacao.md", "superpowers/", "acessibilidade/", "app-web.md", "avaliacao.md", "base-bulas.md",
    "design-system.md", "docker.md", "pipeline-ingestao.md", "treino-lora.md",
)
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


def _rebaixar_titulos(md: str) -> str:
    """Desce cada título um nível (# vira ##), sem mexer em `#` dentro de blocos de código."""
    linhas, em_codigo = [], False
    for linha in md.split("\n"):
        if linha.lstrip().startswith(("```", "~~~")):
            em_codigo = not em_codigo
        elif not em_codigo and re.match(r"#{1,5} ", linha):
            linha = "#" + linha
        linhas.append(linha)
    return "\n".join(linhas)


def incluir_arquivos(md: str, raiz: Path, repo: str) -> str:
    textos = {c: (Path(raiz) / c).read_text(encoding="utf-8") for c in _INCLUIR.findall(md)}
    na_pagina = {}
    for c, t in textos.items():
        titulo = re.search(r"^# (.+)$", t, flags=re.M)
        if titulo:
            na_pagina[c] = _ancora(titulo.group(1))

    def trocar(m: re.Match) -> str:
        return _links_do_readme(_rebaixar_titulos(textos[m.group(1)]), Path(raiz), repo, na_pagina)

    return _INCLUIR.sub(trocar, md)


def on_page_markdown(markdown, page, config, files):  # chamado pelo MkDocs
    raiz = Path(config["config_file_path"]).parent
    repo = repo_atual()
    if _INCLUIR.search(markdown):
        markdown = incluir_arquivos(markdown, raiz, repo)
    return corrigir_links(markdown, page.file.src_uri, raiz, repo)
