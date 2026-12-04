"""Os cenários do app (frontend/apps/web/e2e/cenarios) são gerados pela API e validados pelo contrato.
Se uma regra do seguranca.py ou do contrato mudar, este teste avisa: rode de novo
`python scripts/gravar_cenarios.py` e confira a diferença no git."""
import importlib.util
import json
from pathlib import Path

import pytest

from bula_clara.contrato import ADAPTADOR_RESPOSTA, Ficha, Saude

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "frontend" / "apps" / "web" / "e2e" / "cenarios"


def _gravador():
    spec = importlib.util.spec_from_file_location("gravar_cenarios", RAIZ / "scripts" / "gravar_cenarios.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="module")
def gerados(tmp_path_factory):
    return _gravador().gerar(tmp_path_factory.mktemp("cenarios"))


def test_os_arquivos_batem_com_o_que_a_api_gera(gerados):
    nos_arquivos = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in PASTA.glob("*.json")}
    assert nos_arquivos == gerados


def test_cada_cenario_passa_no_contrato(gerados):
    for nome, dado in gerados.items():
        if nome == "saude":
            Saude.model_validate(dado)
        elif nome.startswith("ficha-"):
            Ficha.model_validate(dado)
        else:
            ADAPTADOR_RESPOSTA.validate_python(dado)


def test_cada_cenario_mostra_o_que_promete(gerados):
    assert gerados["interacao"]["interacoes"][0]["secao"] == "precaucoes_interacoes"
    assert gerados["aviso-de-dose"]["avisos"]
    assert gerados["emergencia-autolesao"]["contatos"][0]["numero"] == "188"
    assert gerados["emergencia-intoxicacao"]["enquanto_espera"]
    assert gerados["bloqueio-dose"]["categoria_risco"] == "alteracao_dose"
    assert gerados["bloqueio-grupo"]["categoria_risco"] == "grupo_especial"
    assert gerados["fora-da-base"]["motivo"] == "remedio_nao_identificado"
    assert gerados["sem-informacao"]["motivo"] == "sem_informacao"
    assert gerados["com-data"]["bulas"][0]["versao"] == "03/2025"
    niveis = {i["secao"] for i in gerados["varias-interacoes"]["interacoes"]}
    assert niveis == {"contraindicacao", "precaucoes_interacoes", None}
