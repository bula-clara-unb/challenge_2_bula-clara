"""O que a API ganhou para ir ao ar (#29, docs/docker.md "Mudanças na API")."""
import logging
import os
from pathlib import Path

import pytest

os.environ.setdefault("BULA_RECUPERADOR", "tfidf")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from bula_clara import api, config, ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402
from bula_clara.protecao import Fila  # noqa: E402

FIX = Path(__file__).parent / "fixtures"
PERGUNTA = {"pergunta": "Para que serve a losartana?"}


@pytest.fixture(scope="module")
def orq(tmp_path_factory):
    chunks = ingestao.main(FIX, tmp_path_factory.mktemp("d") / "chunks.jsonl")
    return Orquestrador(llm=LLMMock(), chunks=chunks)


@pytest.fixture
def cliente(orq):
    api.app.dependency_overrides[api.orq] = lambda: orq
    api.zerar_limites()
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()
    api.zerar_limites()


# ---------------- fila ----------------
def test_perguntar_com_a_fila_cheia_responde_503(cliente, monkeypatch):
    monkeypatch.setattr(api, "FILA", Fila(executando=0, esperando=0))
    r = cliente.post("/perguntar", json=PERGUNTA)
    assert r.status_code == 503
    assert r.headers["cache-control"] == "no-store"
    assert int(r.headers["retry-after"]) > 0


def test_rotas_pesadas_passam_pela_fila(cliente, monkeypatch):
    usadas = []

    class FilaEspia(Fila):
        def executar(self, fn, *a, **k):
            usadas.append(getattr(fn, "__name__", str(fn)))
            return super().executar(fn, *a, **k)

    monkeypatch.setattr(api, "FILA", FilaEspia(executando=1, esperando=3))
    assert cliente.post("/perguntar", json=PERGUNTA).status_code == 200
    assert usadas == ["consultar"]


def test_perguntar_normal_continua_200(cliente):
    assert cliente.post("/perguntar", json=PERGUNTA).status_code == 200


# ---------------- limite por IP ----------------
def test_limite_por_ip_nas_rotas_pesadas(cliente, monkeypatch):
    monkeypatch.setattr(config, "LIMITE_POR_IP", True)
    monkeypatch.setattr(config, "LIMITE_PESADO_POR_MINUTO", 2)
    for _ in range(2):
        assert cliente.post("/perguntar", json=PERGUNTA).status_code == 200
    r = cliente.post("/perguntar", json=PERGUNTA)
    assert r.status_code == 429
    assert int(r.headers["retry-after"]) > 0
    assert r.headers["cache-control"] == "no-store"
    assert cliente.get("/saude").status_code == 200   # as rotas leves têm o próprio limite


def test_limite_das_rotas_leves(cliente, monkeypatch):
    monkeypatch.setattr(config, "LIMITE_POR_IP", True)
    monkeypatch.setattr(config, "LIMITE_LEVE_POR_MINUTO", 1)
    assert cliente.get("/saude").status_code == 200
    assert cliente.get("/medicamentos").status_code == 429


def test_limite_por_ip_desligado(cliente, monkeypatch):
    monkeypatch.setattr(config, "LIMITE_POR_IP", False)
    monkeypatch.setattr(config, "LIMITE_PESADO_POR_MINUTO", 1)
    for _ in range(3):
        assert cliente.post("/perguntar", json=PERGUNTA).status_code == 200


def test_preflight_nao_conta_no_limite(cliente, monkeypatch):
    monkeypatch.setattr(config, "LIMITE_POR_IP", True)
    monkeypatch.setattr(config, "LIMITE_LEVE_POR_MINUTO", 1)
    for _ in range(3):
        assert cliente.options("/saude").status_code != 429


# ---------------- log sem conteúdo ----------------
def test_log_de_acesso_sem_pergunta_nem_remedio(cliente, caplog):
    log = logging.getLogger("bula_clara.acesso")
    log.addHandler(caplog.handler)
    caplog.set_level(logging.INFO, logger="bula_clara.acesso")
    try:
        cliente.post("/perguntar", json={"pergunta": "Posso tomar ibuprofeno com losartana?",
                                         "medicamentos_em_uso": ["varfarina"]})
        cliente.get("/medicamentos/losartana")
        cliente.get("/medicamentos/remedio_que_nao_existe")
    finally:
        log.removeHandler(caplog.handler)
    texto = caplog.text.lower()
    assert "post /perguntar 200" in texto
    assert "get /medicamentos/{remedio_id} 200" in texto
    assert "get /medicamentos/{remedio_id} 404" in texto
    for proibido in ("ibuprofeno", "losartana", "varfarina", "posso tomar", "remedio_que_nao_existe"):
        assert proibido not in texto


# ---------------- CORS ----------------
def _app_minima():
    app = FastAPI()

    @app.get("/saude")
    def saude():
        return {"ok": True}

    return app


def test_cors_libera_so_a_origem_do_app():
    app = _app_minima()
    api.configurar_cors(app, ["https://app.exemplo"])
    c = TestClient(app)
    ok = c.options("/saude", headers={"Origin": "https://app.exemplo", "Access-Control-Request-Method": "GET"})
    assert ok.headers["access-control-allow-origin"] == "https://app.exemplo"
    assert ok.headers["access-control-max-age"] == "86400"
    assert "access-control-allow-credentials" not in ok.headers
    ruim = c.options("/saude", headers={"Origin": "https://intruso.exemplo", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in ruim.headers
    simples = c.get("/saude", headers={"Origin": "https://app.exemplo"})
    assert simples.headers["access-control-allow-origin"] == "https://app.exemplo"


def test_sem_origens_nao_liga_o_cors():
    app = _app_minima()
    api.configurar_cors(app, [])
    assert app.user_middleware == []


# ---------------- /falar ----------------
def test_falar_desligado_responde_404(cliente, monkeypatch):
    monkeypatch.setattr(config, "FALAR", False)
    assert cliente.post("/falar", json={"texto": "Oi"}).status_code == 404


def test_audio_temporario_sem_mktemp(monkeypatch):
    import tempfile

    from bula_clara.multimodal import voz
    monkeypatch.setattr(tempfile, "mktemp", lambda *a, **k: pytest.fail("mktemp é inseguro (#34)"))
    caminho = voz._arquivo_temporario(".wav")
    try:
        assert caminho.exists() and caminho.suffix == ".wav"
    finally:
        caminho.unlink()


# ---------------- aquecimento ----------------
def test_aquecer_carrega_a_llm_e_o_whisper(monkeypatch):
    chamadas = []

    class LLM:
        def gerar(self, mensagens, max_tokens=None):
            chamadas.append(("llm", max_tokens))
            return ""

    class Orq:
        llm = LLM()

    from bula_clara.multimodal import voz
    monkeypatch.setattr(api, "orq", lambda: Orq())
    monkeypatch.setattr(voz, "_whisper", lambda: chamadas.append(("whisper",)))
    api.aquecer()
    assert chamadas == [("llm", 1), ("whisper",)]


def test_so_aquece_com_a_variavel(monkeypatch):
    chamadas = []
    monkeypatch.setattr(api, "aquecer", lambda: chamadas.append(1))
    monkeypatch.setattr(config, "AQUECER", False)
    with TestClient(api.app):
        pass
    assert chamadas == []
    monkeypatch.setattr(config, "AQUECER", True)
    with TestClient(api.app):
        pass
    assert chamadas == [1]
