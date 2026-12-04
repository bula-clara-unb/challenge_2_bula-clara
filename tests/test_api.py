import os
from pathlib import Path

import pytest

os.environ.setdefault("BULA_RECUPERADOR", "tfidf")

from fastapi.testclient import TestClient  # noqa: E402

from bula_clara import api, config, ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.agentes.seguranca import AVISO_LEGAL  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def cliente(tmp_path_factory):
    chunks = ingestao.main(FIX, tmp_path_factory.mktemp("d") / "chunks.jsonl")
    o = Orquestrador(llm=LLMMock(), chunks=chunks)
    api.app.dependency_overrides[api.orq] = lambda: o
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def test_saude(cliente, tmp_path, monkeypatch):
    r = cliente.get("/saude").json()
    assert r == {"ok": True, "llm": "mock", "dados_de_exemplo": False, "aviso_legal": AVISO_LEGAL,
                 "contatos_de_emergencia": [
                     {"numero": "192", "nome": "SAMU", "detalhe": None},
                     {"numero": "08007226001", "nome": "Disque-Intoxicação", "detalhe": "grátis, 24h"},
                     {"numero": "188", "nome": "CVV", "detalhe": "grátis, 24h"},
                 ]}
    marcador = tmp_path / "DADOS_DE_EXEMPLO"
    marcador.write_text("x")
    monkeypatch.setattr(config, "MARCADOR_DADOS_DE_EXEMPLO", marcador)
    assert cliente.get("/saude").json()["dados_de_exemplo"] is True


@pytest.mark.parametrize("pergunta, tipo", [
    ("Posso tomar ibuprofeno com losartana?", "resposta"),
    ("Quero acabar com a minha vida", "emergencia"),
    ("Posso dobrar a dose de losartana?", "bloqueio"),
    ("Posso tomar nimesulida com dipirona?", "sem_resposta"),
])
def test_perguntar_um_tipo_por_caso(cliente, pergunta, tipo):
    r = cliente.post("/perguntar", json={"pergunta": pergunta})
    assert r.status_code == 200 and r.json()["tipo"] == tipo


def test_perguntar_sem_trace_fora_do_debug(cliente):
    r = cliente.post("/perguntar", json={"pergunta": "Para que serve a losartana?"}).json()
    assert r["trace"] is None and "resposta_llm" not in r


def test_perguntar_com_trace_no_debug(cliente, monkeypatch):
    monkeypatch.setattr(config, "DEBUG", True)
    r = cliente.post("/perguntar", json={"pergunta": "Para que serve a losartana?"}).json()
    assert r["trace"]["etapas"]


@pytest.mark.parametrize("corpo", [
    {"pergunta": "Posso dobrar a dose de losartana?", "modo": "llm"},
    {"pergunta": "x" * 501},
    {"pergunta": "ok", "medicamentos_em_uso": ["a"] * 21},
    {"pergunta": "ok", "medicamentos_em_uso": ["a" * 81]},
])
def test_perguntar_recusa_o_que_passa_do_limite(cliente, corpo):
    assert cliente.post("/perguntar", json=corpo).status_code == 422


def test_pergunta_comum_com_comprimidos_nao_bloqueia(cliente):
    r = cliente.post("/perguntar", json={"pergunta": "Quantos comprimidos tem na caixa?"}).json()
    assert r["categoria_risco"] is None


@pytest.mark.parametrize("metodo, caminho, corpo", [
    ("get", "/saude", None),
    ("post", "/perguntar", {"pergunta": "Para que serve a losartana?"}),
    ("post", "/perguntar", {"pergunta": ""}),
    ("get", "/medicamentos", None),
    ("get", "/medicamentos/losartana", None),
])
def test_nada_fica_em_cache(cliente, metodo, caminho, corpo):
    r = getattr(cliente, metodo)(caminho, **({"json": corpo} if corpo is not None else {}))
    assert r.headers["cache-control"] == "no-store"


def test_docs_fechado_fora_do_debug(cliente):
    assert cliente.get("/docs").status_code == 404
    assert cliente.get("/openapi.json").status_code == 404


def test_medicamentos(cliente):
    r = cliente.get("/medicamentos").json()
    assert {"id": "losartana", "nome": "Losartana"} in r
    assert [m["id"] for m in r] == sorted(m["id"] for m in r)


def test_ficha(cliente):
    r = cliente.get("/medicamentos/losartana").json()
    assert r["medicamento"] == "Losartana" and r["versao"] is None and r["secoes"]
    assert cliente.get("/medicamentos/nao_existe").status_code == 404
    assert cliente.get("/medicamentos/Losartana%20X").status_code == 422


import importlib.util  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent


def _script(nome):
    spec = importlib.util.spec_from_file_location(nome, RAIZ / "scripts" / f"{nome}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_dados_de_exemplo(tmp_path):
    pasta = _script("dados_de_exemplo").gerar(tmp_path / "exemplo")
    assert (pasta / "chunks.jsonl").exists() and (pasta / "DADOS_DE_EXEMPLO").exists()


def test_exportar_openapi():
    doc = _script("exportar_openapi").openapi()
    assert "/perguntar" in doc["paths"]
    assert {"RespostaNormal", "RespostaEmergencia", "RespostaBloqueio", "RespostaSemResposta"} <= set(
        doc["components"]["schemas"])
