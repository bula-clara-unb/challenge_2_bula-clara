"""Página do remédio (GET /medicamentos/{nome}) e procedência das bulas (issue #22)."""
import json
import os
import shutil
from pathlib import Path

import pytest

os.environ["BULA_RECUPERADOR"] = "tfidf"

from fastapi.testclient import TestClient  # noqa: E402

from bula_clara import api, ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402
from bula_clara.pagina import juntar_partes  # noqa: E402
from bula_clara.procedencia import extrair_data_aprovacao, registrar  # noqa: E402
from bula_clara.secoes import SECOES, dividir_em_secoes  # noqa: E402

FIX = Path(__file__).parent / "fixtures"
PROC_LOSARTANA = {"origem": "Bulário Eletrônico da ANVISA", "fabricante": "Medley",
                  "versao_bula": "2025-03-01", "data_coleta": "2026-11-20"}


@pytest.fixture(scope="module")
def cliente(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("bulas")
    for f in FIX.glob("*.txt"):
        shutil.copy(f, pasta / f.name)
    (pasta / "metadados.json").write_text(json.dumps({"losartana.txt": PROC_LOSARTANA}), encoding="utf-8")
    chunks = ingestao.main(pasta, pasta / "chunks.jsonl")
    o = Orquestrador(llm=LLMMock(), chunks=chunks)
    original = api.orq
    api.orq = lambda: o
    yield TestClient(api.app)
    api.orq = original


def test_secoes_na_ordem_da_rdc(cliente):
    r = cliente.get("/medicamentos/losartana")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["medicamento"] == "losartana"
    assert [s["id"] for s in corpo["secoes"]] == [sid for sid, _, _ in SECOES]
    assert [s["numero"] for s in corpo["secoes"]] == list(range(1, 10))
    assert corpo["secoes"][0]["pergunta"] == "Para que serve?"
    assert corpo["secoes_faltando"] == []


def test_texto_da_secao_e_o_original(cliente):
    original = dividir_em_secoes((FIX / "varfarina.txt").read_text(encoding="utf-8"))
    secoes = {s["id"]: s["texto"] for s in cliente.get("/medicamentos/varfarina").json()["secoes"]}
    assert secoes == original


def test_procedencia_e_sem_cache(cliente):
    r = cliente.get("/medicamentos/losartana")
    assert r.headers["cache-control"] == "no-store"
    assert r.json()["procedencia"] == {"arquivo": "losartana.txt", **PROC_LOSARTANA}


def test_sem_data_registrada_vem_null(cliente):
    proc = cliente.get("/medicamentos/paracetamol").json()["procedencia"]
    assert proc["versao_bula"] is None and proc["data_coleta"] is None


def test_nome_tolerante_e_nome_comercial(cliente):
    assert cliente.get("/medicamentos/LOSARTANA").json()["medicamento"] == "losartana"
    assert cliente.get("/medicamentos/tylenol").json()["medicamento"] == "paracetamol"


def test_remedio_fora_da_base_da_404(cliente):
    r = cliente.get("/medicamentos/remedioinexistente")
    assert r.status_code == 404
    assert "remedioinexistente" in r.json()["detail"]
    assert r.headers["cache-control"] == "no-store"


def test_trechos_do_perguntar_trazem_procedencia(cliente):
    r = cliente.post("/perguntar", json={"pergunta": "Para que serve a losartana?"})
    trecho = next(t for t in r.json()["trechos"] if t["medicamento"] == "losartana")
    assert trecho["fonte"] == "losartana.txt"
    assert trecho["versao_bula"] == "2025-03-01" and trecho["data_coleta"] == "2026-11-20"


def test_juntar_partes_remove_sobreposicao():
    texto = "\n".join(f"Frase de teste número {i}, com algum conteúdo para encher o pedaço." for i in range(120))
    partes = ingestao.quebrar(texto)
    assert len(partes) > 3
    assert juntar_partes(partes) == texto


def test_extrair_data_aprovacao():
    assert extrair_data_aprovacao("Esta bula foi aprovada pela Anvisa em 03/11/2025.") == "2025-11-03"
    assert extrair_data_aprovacao("sem data") is None
    duas = "aprovada pela ANVISA em 06/12/2024 ... aprovada pela Anvisa em 12/05/2026"
    assert extrair_data_aprovacao(duas) is None   # datas diferentes: não escolhemos uma


def test_registrar_mantem_campos_existentes(tmp_path):
    registrar(tmp_path, "x.pdf", origem="Bulário Eletrônico da ANVISA", versao_bula=None)
    entrada = registrar(tmp_path, "x.pdf", fabricante="EMS")
    assert entrada == {"origem": "Bulário Eletrônico da ANVISA", "fabricante": "EMS",
                       "versao_bula": None, "data_coleta": None}


def test_duas_bulas_da_mesma_substancia_nao_se_misturam():
    from bula_clara.pagina import montar_pagina
    def chunk(fonte, texto, fab):
        return {"id": "dipirona::indicacao::0", "medicamento": "dipirona", "secao": "indicacao",
                "secao_nome": "Para que serve", "texto": texto, "fonte": fonte, "fabricante": fab}
    pagina = montar_pagina([chunk("dipirona__EMS.pdf", "texto da EMS", "EMS"),
                            chunk("dipirona.pdf", "texto da referência", None)], "dipirona")
    assert pagina["procedencia"]["arquivo"] == "dipirona.pdf"
    assert [s["texto"] for s in pagina["secoes"]] == ["texto da referência"]
