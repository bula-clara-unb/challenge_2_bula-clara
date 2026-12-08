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


def test_link_para_spec_fora_do_site_vai_para_o_github():
    saida = ml.corrigir_links("[spec](docker.md#caddy)", pagina="infraestrutura.md", raiz=RAIZ, repo=REPO)
    assert saida == f"[spec]({REPO}/blob/main/docs/docker.md#caddy)"


def test_links_externos_e_ancoras_ficam_iguais():
    md = "[app](https://bula-clara.vercel.app) [topo](#topo) [mail](mailto:a@b.c)"
    assert ml.corrigir_links(md, pagina="index.md", raiz=RAIZ, repo=REPO) == md


def test_link_de_subpasta_resolve_pelo_caminho_da_pagina():
    md = "[código](../../bula_clara/agentes/seguranca.py)"
    saida = ml.corrigir_links(md, pagina="acessibilidade/checklist-manual.md", raiz=RAIZ, repo=REPO)
    assert saida == f"[código]({REPO}/blob/main/bula_clara/agentes/seguranca.py)"


def test_readme_incluido_com_links_ajustados_e_titulo_rebaixado(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "etica.md").write_text("x")
    (tmp_path / "frontend").mkdir()
    (tmp_path / "README.md").write_text(
        "# Projeto\n\nVeja [ética](docs/etica.md), [front](frontend/README.md) e [código](bula_clara/api.py).\n"
    )
    (tmp_path / "frontend" / "README.md").write_text("# Frontend\n")
    md = "<!-- incluir: README.md -->\n\n<!-- incluir: frontend/README.md -->"
    saida = ml.incluir_arquivos(md, raiz=tmp_path, repo=REPO)
    assert saida.startswith("## Projeto")
    assert "[ética](etica.md)" in saida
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


def test_todos_os_titulos_descem_um_nivel_menos_dentro_de_codigo(tmp_path):
    (tmp_path / "README.md").write_text("# Projeto\n\n## Rodar\n\n```bash\n# comentário\npip install x\n```\n\n### Detalhe\n")
    saida = ml.incluir_arquivos("<!-- incluir: README.md -->", raiz=tmp_path, repo=REPO)
    assert "## Projeto\n" in saida
    assert "### Rodar\n" in saida
    assert "#### Detalhe\n" in saida
    assert "\n# comentário\n" in saida
