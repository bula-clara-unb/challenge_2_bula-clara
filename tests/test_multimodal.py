"""Testes da semana 4 (foto e voz). O teste com OCR real é pulado se o Tesseract não estiver instalado."""
import os
import shutil
from pathlib import Path

import pytest

os.environ["BULA_RECUPERADOR"] = "tfidf"

from bula_clara import ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.agentes.leitor_imagem import AgenteLeitorImagem  # noqa: E402
from bula_clara.assistente import AssistenteMultimodal  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402
from bula_clara.multimodal.ocr import ResultadoOCR  # noqa: E402
from bula_clara.multimodal.voz import texto_para_fala  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


class OCRFalso:
    """Simula o OCR devolvendo um texto fixo (testa o resto do fluxo sem depender do Tesseract)."""
    nome = "falso"

    def __init__(self, texto):
        self.texto = texto

    def ler(self, img):
        return ResultadoOCR(self.texto, 0.9, self.nome)


@pytest.fixture(scope="module")
def orq(tmp_path_factory):
    chunks = ingestao.main(FIX, tmp_path_factory.mktemp("d") / "chunks.jsonl")
    return Orquestrador(llm=LLMMock(), chunks=chunks)


def _caixa(tmp_path, linhas, inverter=False):
    from PIL import Image, ImageDraw, ImageFont
    try:
        fonte = ImageFont.truetype("DejaVuSans-Bold.ttf", 64)
    except OSError:  # fonte DejaVu não instalada no sistema
        fonte = ImageFont.load_default(size=64)
    fundo, cor = ((20, 60, 160), (255, 255, 255)) if inverter else ((255, 255, 255), (20, 20, 20))
    img = Image.new("RGB", (1400, 700), fundo)
    d = ImageDraw.Draw(img)
    for i, l in enumerate(linhas):
        d.text((60, 60 + i * 120), l, fill=cor, font=fonte)
    p = tmp_path / "caixa.png"
    img.save(p)
    return p


@pytest.mark.parametrize("texto,esperado", [
    ("LOSARTANA POTÁSSICA 50 mg 30 comprimidos revestidos MEDICAMENTO GENÉRICO", "losartana"),
    ("L0SARTANA P0TASSICA 50mg", "losartana"),            # OCR trocou O por 0
    ("Marevan 5 mg varfarina sódica", "varfarina"),       # nome comercial
    ("ADVIL 400mg", "ibuprofeno"),
])
def test_identifica_texto_de_caixa(orq, texto, esperado):
    r = AgenteLeitorImagem(orq.identificador, ocr=OCRFalso(texto)).analisar_texto(ResultadoOCR(texto, 0.9, "falso"))
    assert r["medicamentos"][:1] == [esperado]


def test_extrai_concentracao(orq):
    t = "Losartana potássica 50 mg"
    r = AgenteLeitorImagem(orq.identificador).analisar_texto(ResultadoOCR(t, 0.9, "falso"))
    assert r["concentracoes"] == ["50mg"]


def test_foto_ilegivel(orq):
    t = "lote 2381 val 12/27 industria brasileira"
    r = AgenteLeitorImagem(orq.identificador).analisar_texto(ResultadoOCR(t, 0.5, "falso"))
    assert r["medicamentos"] == [] and "Não consegui ler" in r["mensagem"]


def test_assistente_so_com_foto(orq, tmp_path):
    a = AssistenteMultimodal(orq, ocr=OCRFalso("VARFARINA SÓDICA 5 mg"))
    r = a.responder(imagem=_caixa(tmp_path, ["x"]))
    assert r["medicamentos"] == ["varfarina"]
    assert r["trace"][0]["agente"] == "leitor_imagem"
    assert "Identifiquei na foto: varfarina" in r["resposta"]


def test_foto_mais_pergunta_detecta_interacao(orq, tmp_path):
    a = AssistenteMultimodal(orq, ocr=OCRFalso("Ibuprofeno 400 mg"))
    r = a.responder(pergunta="posso tomar junto com a varfarina?", imagem=_caixa(tmp_path, ["x"]))
    assert {"ibuprofeno", "varfarina"} <= set(r["medicamentos"])
    assert r["interacoes"]


@pytest.mark.skipif(not shutil.which("tesseract"), reason="Tesseract não instalado")
@pytest.mark.parametrize("inverter", [False, True])
def test_ocr_real_em_caixa_sintetica(orq, tmp_path, inverter):
    from bula_clara.multimodal.ocr import OCRTesseract
    foto = _caixa(tmp_path, ["LOSARTANA POTÁSSICA", "50 mg", "30 comprimidos"], inverter)
    r = AgenteLeitorImagem(orq.identificador, ocr=OCRTesseract()).ler(foto)
    assert r["medicamentos"][:1] == ["losartana"], r["texto_ocr"]


def test_texto_para_fala_remove_fontes_e_citacoes():
    resp = ("⚠️ Atenção.\n\nTome 50 mg por dia [1].\n\nFontes (bula ANVISA):\n[1] Losartana — Como usar\n\n"
            "Ligue para o SAMU (192) ou 0800-722-6001.")
    t = texto_para_fala(resp)
    assert "[1]" not in t and "Fontes" not in t and "⚠" not in t
    assert "miligramas" in t


@pytest.mark.parametrize("regra", ["intoxicacao", "autolesao"])
def test_fala_le_o_disque_intoxicacao_dos_textos_de_seguranca(regra):
    from bula_clara.agentes.seguranca import texto_corrido
    t = texto_para_fala(texto_corrido(regra))
    assert "zero oitocentos, sete dois dois, seis zero zero um" in t and "0800" not in t


def test_fala_le_o_disque_intoxicacao_com_hifen():
    assert "0800" not in texto_para_fala("Ligue 0800-722-6001.")


def test_preprocessar_nunca_amplia_alem_do_limite_de_pixels():
    from bula_clara.multimodal.ocr import MAX_PIXELS_NO_OCR, preprocessar
    from PIL import Image
    estreita = Image.new("RGB", (5000, 5), (255, 255, 255))
    saida = preprocessar(estreita)
    assert saida.width * saida.height <= MAX_PIXELS_NO_OCR


def test_ocr_criado_uma_vez_so_com_duas_fotos_ao_mesmo_tempo(monkeypatch):
    import threading
    import time
    from bula_clara.agentes.identificador import AgenteIdentificador
    from bula_clara.agentes.leitor_imagem import AgenteLeitorImagem
    import bula_clara.multimodal.ocr as ocr

    criados = []

    class Falso:
        nome = "falso"

        def ler(self, img):
            return ocr.ResultadoOCR("LOSARTANA", 0.9, "falso")

    def criar():
        criados.append(1)
        time.sleep(0.05)
        return Falso()

    monkeypatch.setattr(ocr, "criar_ocr", criar)
    leitor = AgenteLeitorImagem(AgenteIdentificador(["losartana"]))
    from PIL import Image
    img = Image.new("RGB", (50, 50))
    ts = [threading.Thread(target=leitor.ler, args=(img,)) for _ in range(2)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert len(criados) == 1


def test_falar_com_pyttsx3_um_de_cada_vez(monkeypatch, tmp_path):
    """O pyttsx3 tem um motor só por processo: duas falas ao mesmo tempo não podem rodar juntas."""
    import sys
    import threading
    import time
    import types
    monkeypatch.delenv("BULA_TTS", raising=False)
    ativos, maximo = [0], [0]

    class Motor:
        def getProperty(self, _):
            return []

        def setProperty(self, *_):
            pass

        def save_to_file(self, texto, caminho):
            self.caminho = caminho

        def runAndWait(self):
            ativos[0] += 1
            maximo[0] = max(maximo[0], ativos[0])
            time.sleep(0.05)
            ativos[0] -= 1

    monkeypatch.setitem(sys.modules, "pyttsx3", types.SimpleNamespace(init=lambda: Motor()))
    from bula_clara.multimodal.voz import falar
    ts = [threading.Thread(target=falar, args=("oi", tmp_path / f"{i}.wav")) for i in range(3)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert maximo[0] == 1


def _av_falso(duracao_us, erro_ao_abrir=False):
    import types

    class FFmpegError(Exception):
        pass

    class Arquivo:
        duration = duracao_us

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def abrir(_):
        if erro_ao_abrir:
            raise FFmpegError("Invalid data found when processing input")
        return Arquivo()

    return types.SimpleNamespace(open=abrir, time_base=1_000_000, error=types.SimpleNamespace(FFmpegError=FFmpegError))


def test_audio_longo_e_recusado_pelo_cabecalho_sem_decodificar(monkeypatch):
    import sys
    import types
    from bula_clara.multimodal import voz
    decodificou = []
    monkeypatch.setitem(sys.modules, "av", _av_falso(45 * 60 * 1_000_000))
    monkeypatch.setitem(sys.modules, "faster_whisper", types.ModuleType("faster_whisper"))
    monkeypatch.setitem(sys.modules, "faster_whisper.audio",
                        types.SimpleNamespace(decode_audio=lambda *a, **k: decodificou.append(1)))
    with pytest.raises(voz.AudioLongoDemais):
        voz.transcrever(b"OggS", max_segundos=60)
    assert decodificou == []


def test_arquivo_que_nao_e_audio_vira_audio_ilegivel(monkeypatch):
    import sys
    import types
    from bula_clara.multimodal import voz
    monkeypatch.setitem(sys.modules, "av", _av_falso(None, erro_ao_abrir=True))
    monkeypatch.setitem(sys.modules, "faster_whisper", types.ModuleType("faster_whisper"))
    monkeypatch.setitem(sys.modules, "faster_whisper.audio", types.SimpleNamespace(decode_audio=lambda *a, **k: None))
    with pytest.raises(voz.AudioIlegivel):
        voz.transcrever(b"isto nao e audio", max_segundos=60)


def test_nome_em_destaque_ganha_do_texto_pequeno(orq):
    """Nome grande x nome pequeno na mesma caixa: vale o que está em destaque (#18)."""
    leitor = AgenteLeitorImagem(orq.identificador)
    palavras = [("VARFARINA", 1.0), ("losartana", 0.2)]
    r = leitor.analisar_texto(ResultadoOCR("losartana 50 mg VARFARINA", 0.9, "falso", palavras))
    assert r["medicamentos"][0] == "varfarina"


def test_sem_alturas_mantem_a_ordem_do_identificador(orq):
    leitor = AgenteLeitorImagem(orq.identificador)
    r = leitor.analisar_texto(ResultadoOCR("VARFARINA 5 mg", 0.9, "falso"))
    assert r["medicamentos"] == ["varfarina"]
