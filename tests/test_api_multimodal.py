"""#24: /ler-caixa e /transcrever só LEEM, sem responder. OCR e Whisper falsos: não dependem do Tesseract
nem de baixar modelo."""
import io
import os
from pathlib import Path

import pytest

os.environ.setdefault("BULA_RECUPERADOR", "tfidf")

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from bula_clara import api, config, ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.agentes.leitor_imagem import AgenteLeitorImagem  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402
from bula_clara.multimodal.ocr import ResultadoOCR  # noqa: E402
from bula_clara.multimodal.voz import AudioIlegivel, AudioLongoDemais  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


class OCRFalso:
    nome = "falso"

    def __init__(self, texto):
        self.texto = texto

    def ler(self, img):
        return ResultadoOCR(self.texto, 0.9, self.nome)


def png(tamanho=(200, 100)) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", tamanho, (255, 255, 255)).save(b, "PNG")
    return b.getvalue()


@pytest.fixture(scope="module")
def orq(tmp_path_factory):
    chunks = ingestao.main(FIX, tmp_path_factory.mktemp("d") / "chunks.jsonl")
    return Orquestrador(llm=LLMMock(), chunks=chunks)


@pytest.fixture
def cliente(orq):
    chamadas = []
    orq_responder = orq.responder

    def espiao(*a, **k):   # registra se alguém tentou RESPONDER
        chamadas.append(a)
        return orq_responder(*a, **k)

    orq.responder = espiao
    api.app.dependency_overrides[api.orq] = lambda: orq
    c = TestClient(api.app)
    c.chamadas_ao_pipeline = chamadas
    yield c
    api.app.dependency_overrides.clear()
    orq.responder = orq_responder


def usar_ocr(orq, texto):
    api.app.dependency_overrides[api.leitor_de_caixa] = lambda: AgenteLeitorImagem(orq.identificador, ocr=OCRFalso(texto))


def test_ler_caixa_devolve_so_a_leitura(cliente, orq):
    usar_ocr(orq, "LOSARTANA POTÁSSICA 50 mg 30 comprimidos")
    r = cliente.post("/ler-caixa", files={"imagem": ("caixa.png", png(), "image/png")})
    assert r.status_code == 200
    j = r.json()
    assert j["medicamento"] == {"id": "losartana", "nome": "Losartana"}
    assert j["concentracoes"] == ["50mg"]
    assert set(j) == {"medicamento", "candidatos", "concentracoes", "fora_da_base", "mensagem"}   # nada de resposta
    assert j["fora_da_base"] is False
    assert cliente.chamadas_ao_pipeline == []


def test_ler_caixa_ilegivel(cliente, orq):
    usar_ocr(orq, "lote 2381 val 12/27")
    j = cliente.post("/ler-caixa", files={"imagem": ("c.png", png(), "image/png")}).json()
    assert j["medicamento"] is None and "Não consegui ler" in j["mensagem"]
    assert j["fora_da_base"] is False


def test_ler_caixa_remedio_fora_da_base_nao_culpa_a_foto(cliente, orq):
    """#66: a caixa foi lida (neosoro), mas o remédio não está na base. Fotografar de novo não adianta."""
    usar_ocr(orq, "NEOSORO cloridrato de nafazolina solução nasal descongestionante adulto")
    j = cliente.post("/ler-caixa", files={"imagem": ("c.png", png(), "image/png")}).json()
    assert j["medicamento"] is None and j["fora_da_base"] is True
    assert "ainda não está no Bula Clara" in j["mensagem"] and "foto" not in j["mensagem"].lower()


def test_ler_caixa_recusa_arquivo_grande(cliente, monkeypatch):
    monkeypatch.setattr(config, "FOTO_MAX_BYTES", 1000)
    r = cliente.post("/ler-caixa", files={"imagem": ("c.png", png((800, 800)), "image/png")})
    assert r.status_code == 413


def test_ler_caixa_recusa_bomba_de_pixels(cliente, monkeypatch, orq):
    usar_ocr(orq, "x")
    monkeypatch.setattr(config, "FOTO_MAX_PIXELS", 5000)
    r = cliente.post("/ler-caixa", files={"imagem": ("c.png", png((400, 400)), "image/png")})
    assert r.status_code == 413


def test_ler_caixa_recusa_o_que_nao_e_imagem(cliente, orq):
    usar_ocr(orq, "x")
    r = cliente.post("/ler-caixa", files={"imagem": ("c.png", b"isto nao e imagem", "image/png")})
    assert r.status_code == 422


def test_transcrever_devolve_so_o_texto(cliente):
    recebido = {}

    def falso(dados, max_segundos=None):
        recebido.update(dados=dados, max_segundos=max_segundos)
        return {"texto": "posso tomar com varfarina?", "duracao_s": 2.4, "logprob_medio": -0.2}

    api.app.dependency_overrides[api.transcritor] = lambda: falso
    r = cliente.post("/transcrever", files={"audio": ("p.ogg", b"OggS-falso", "audio/ogg")})
    assert r.status_code == 200
    assert r.json() == {"texto": "posso tomar com varfarina?", "duracao_s": 2.4}
    assert recebido == {"dados": b"OggS-falso", "max_segundos": config.AUDIO_MAX_SEGUNDOS}
    assert cliente.chamadas_ao_pipeline == []


def test_transcrever_audio_longo_413(cliente):
    def longo(dados, max_segundos=None):
        raise AudioLongoDemais("áudio com 90 s (máximo 60 s)")

    api.app.dependency_overrides[api.transcritor] = lambda: longo
    assert cliente.post("/transcrever", files={"audio": ("p.ogg", b"x", "audio/ogg")}).status_code == 413


def test_transcrever_audio_ilegivel_422(cliente):
    def quebrado(dados, max_segundos=None):
        raise AudioIlegivel("formato desconhecido")

    api.app.dependency_overrides[api.transcritor] = lambda: quebrado
    assert cliente.post("/transcrever", files={"audio": ("p.ogg", b"x", "audio/ogg")}).status_code == 422


def test_transcrever_falha_do_servidor_nao_culpa_o_audio(orq):
    """Modelo que não baixa, memória, ffmpeg faltando: é erro do servidor (500), não "Não consegui ler o áudio"."""
    def sem_modelo(dados, max_segundos=None):
        raise RuntimeError("não consegui baixar o modelo do Whisper")

    api.app.dependency_overrides[api.orq] = lambda: orq
    api.app.dependency_overrides[api.transcritor] = lambda: sem_modelo
    try:
        r = TestClient(api.app, raise_server_exceptions=False).post(
            "/transcrever", files={"audio": ("p.ogg", b"x", "audio/ogg")})
    finally:
        api.app.dependency_overrides.clear()
    assert r.status_code == 500


def test_transcrever_recusa_arquivo_grande(cliente, monkeypatch):
    monkeypatch.setattr(config, "AUDIO_MAX_BYTES", 10)
    api.app.dependency_overrides[api.transcritor] = lambda: (lambda d, max_segundos=None: {})
    assert cliente.post("/transcrever", files={"audio": ("p.ogg", b"x" * 100, "audio/ogg")}).status_code == 413


def test_falar_padrao_e_offline_e_apaga_o_arquivo(cliente, monkeypatch):
    """Sem BULA_TTS, o /falar usa a voz offline (pyttsx3) e nunca o gTTS; o arquivo some depois de enviado."""
    import sys
    import types
    monkeypatch.delenv("BULA_TTS", raising=False)
    gerados = []

    class Motor:
        def getProperty(self, _):
            return []

        def setProperty(self, *_):
            pass

        def save_to_file(self, texto, caminho):
            Path(caminho).write_bytes(b"RIFF-falso")
            gerados.append(Path(caminho))

        def runAndWait(self):
            pass

    monkeypatch.setitem(sys.modules, "pyttsx3", types.SimpleNamespace(init=Motor))
    monkeypatch.setitem(sys.modules, "gtts", None)   # importar o gTTS quebraria o teste
    r = cliente.post("/falar", json={"texto": "Tome 50 mg por dia."})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    assert gerados and not gerados[0].exists()


# ---------------- revisão do #45 ----------------

def test_ler_caixa_recusa_imagem_estreita_que_viraria_bomba_no_ocr(cliente, orq):
    """5000x5 tem 25 mil pixels e passa no limite, mas o OCR ampliaria o lado menor até 1000 px (1 gigapixel)."""
    usar_ocr(orq, "LOSARTANA")
    r = cliente.post("/ler-caixa", files={"imagem": ("c.png", png((5000, 5)), "image/png")})
    assert r.status_code == 422


def test_abrir_imagem_segura_nao_mexe_no_limite_global_do_pillow():
    from bula_clara.uploads import abrir_imagem_segura
    antes = Image.MAX_IMAGE_PIXELS
    abrir_imagem_segura(png(), 5000 * 5000)
    with pytest.raises(Exception):
        abrir_imagem_segura(png((400, 400)), 5000)
    assert Image.MAX_IMAGE_PIXELS == antes


def test_mensagem_de_413_abaixo_de_1_mb(cliente, monkeypatch):
    monkeypatch.setattr(config, "FOTO_MAX_BYTES", 1000)
    r = cliente.post("/ler-caixa", files={"imagem": ("c.png", png((800, 800)), "image/png")})
    assert r.status_code == 413 and "0 MB" not in r.json()["detail"] and "KB" in r.json()["detail"]


def test_pedido_grande_demais_e_recusado_pelo_content_length(cliente, monkeypatch):
    """O servidor recusa pelo Content-Length, antes de o multipart ser lido e guardado."""
    monkeypatch.setattr(config, "FOTO_MAX_BYTES", 1000)
    lido = []
    monkeypatch.setattr(api, "ler_com_limite", lambda *a, **k: lido.append(1))
    r = cliente.post("/ler-caixa", files={"imagem": ("c.png", b"x" * 200_000, "image/png")})
    assert r.status_code == 413 and lido == []
    assert r.headers["Cache-Control"] == "no-store"


def test_perguntar_multimodal_passa_pelas_mesmas_checagens(cliente, orq, monkeypatch):
    usar_ocr(orq, "LOSARTANA")
    monkeypatch.setattr(config, "FOTO_MAX_PIXELS", 5000)
    r = cliente.post("/perguntar-multimodal", files={"imagem": ("c.png", png((400, 400)), "image/png")})
    assert r.status_code == 413


def test_perguntar_multimodal_limita_a_duracao_do_audio(cliente, orq, monkeypatch):
    from bula_clara.assistente import AssistenteMultimodal
    monkeypatch.setattr(api, "assistente", lambda: AssistenteMultimodal(orq))
    recebido = {}

    def falso(audio, max_segundos=None):
        recebido["max_segundos"] = max_segundos
        raise AudioLongoDemais("áudio com 90 s (máximo 60 s)")

    import bula_clara.multimodal.voz as voz
    monkeypatch.setattr(voz, "transcrever", falso)
    r = cliente.post("/perguntar-multimodal", files={"audio": ("p.ogg", b"OggS", "audio/ogg")})
    assert r.status_code == 413 and recebido["max_segundos"] == config.AUDIO_MAX_SEGUNDOS
