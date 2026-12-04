"""Página do remédio (GET /medicamentos/{id}, a ficha do contrato) e procedência das bulas (issue #22)."""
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
from bula_clara.pagina import juntar_partes, montar_pagina  # noqa: E402
from bula_clara.procedencia import extrair_data_aprovacao, registrar  # noqa: E402
from bula_clara.secoes import ORDEM, dividir_em_secoes  # noqa: E402

FIX = Path(__file__).parent / "fixtures"
PROC_LOSARTANA = {"origem": "Bulário Eletrônico da ANVISA", "fabricante": "Medley",
                  "versao_bula": "2025-03-01", "data_coleta": "2026-11-20"}


@pytest.fixture(scope="module")
def chunks(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("bulas")
    for f in FIX.glob("*.txt"):
        shutil.copy(f, pasta / f.name)
    (pasta / "metadados.json").write_text(json.dumps({"losartana.txt": PROC_LOSARTANA}), encoding="utf-8")
    return ingestao.main(pasta, pasta / "chunks.jsonl")


@pytest.fixture(scope="module")
def cliente(chunks):
    o = Orquestrador(llm=LLMMock(), chunks=chunks)
    api.app.dependency_overrides[api.orq] = lambda: o
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def test_secoes_na_ordem_da_rdc(cliente):
    r = cliente.get("/medicamentos/losartana")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["medicamento"] == "Losartana"
    assert [s["numero"] for s in corpo["secoes"]] == list(range(1, 10))   # as 9 seções, nenhuma faltando
    assert corpo["secoes"][0]["pergunta"] == "1. Para que este medicamento é indicado?"


def test_texto_da_secao_e_o_original(cliente):
    original = dividir_em_secoes((FIX / "varfarina.txt").read_text(encoding="utf-8"))
    secoes = {s["numero"]: s["texto"] for s in cliente.get("/medicamentos/varfarina").json()["secoes"]}
    assert secoes == {ORDEM[sid] + 1: texto for sid, texto in original.items()}


def test_procedencia_e_sem_cache(cliente, chunks):
    r = cliente.get("/medicamentos/losartana")
    assert r.headers["cache-control"] == "no-store"
    assert r.json()["versao"] == "03/2025"   # a data da bula, como o selo de fonte mostra
    assert montar_pagina(chunks, "losartana")["procedencia"] == {"arquivo": "losartana.txt", **PROC_LOSARTANA}


def test_sem_data_registrada_vem_null(cliente, chunks):
    assert cliente.get("/medicamentos/paracetamol").json()["versao"] is None
    proc = montar_pagina(chunks, "paracetamol")["procedencia"]
    assert proc["versao_bula"] is None and proc["data_coleta"] is None


def test_nome_tolerante_e_nome_comercial(cliente, chunks):
    assert montar_pagina(chunks, "LOSARTANA")["medicamento"] == "losartana"
    assert cliente.get("/medicamentos/tylenol").json()["medicamento"] == "Paracetamol"


def test_remedio_fora_da_base_da_404(cliente):
    r = cliente.get("/medicamentos/remedioinexistente")
    assert r.status_code == 404
    assert r.headers["cache-control"] == "no-store"


def test_id_fora_do_formato_nem_chega_na_base(cliente):
    assert cliente.get("/medicamentos/LOSARTANA").status_code == 422


def test_perguntar_traz_a_data_da_bula(cliente):
    r = cliente.post("/perguntar", json={"pergunta": "Para que serve a losartana?"})
    assert {"medicamento": "Losartana", "versao": "03/2025"} in r.json()["bulas"]


def test_todo_remedio_da_base_real_abre_a_ficha_pelo_id():
    """Os ids do /medicamentos (nome com `_` no lugar do espaço) passam no formato da rota e voltam ao remédio.
    "drospirenona+etinilestradiol" é o caso que pegou: o `+` precisa valer."""
    import re

    from bula_clara.contrato import montar_ficha
    pasta = Path(__file__).parent.parent / "data" / "bulas"
    nomes = {ingestao.nome_medicamento(p) for p in pasta.glob("*.pdf")}
    assert len(nomes) >= 50
    falsos = [{"id": f"{m}::indicacao::0", "medicamento": m, "secao": "indicacao", "texto": "x", "fonte": f"{m}.pdf"}
              for m in nomes]
    for m in nomes:
        remedio_id = m.replace(" ", "_")
        assert re.fullmatch(r"[a-z0-9_+]{1,60}", remedio_id), remedio_id
        assert montar_ficha(remedio_id, falsos) is not None, remedio_id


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
