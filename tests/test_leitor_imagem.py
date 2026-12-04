"""Leitor de imagem com as fotos reais (#18): nome composto, destaque, rotação e o relatório sem dados pessoais.
Nada aqui depende do Tesseract: o OCR é simulado."""

from PIL import Image

from bula_clara.agentes.identificador import AgenteIdentificador
from bula_clara.agentes.leitor_imagem import AgenteLeitorImagem
from bula_clara.multimodal.ocr import OCRTesseract, ResultadoOCR

BASE = ["tylenol", "tylenol sinus", "perfenol", "perfenol multi", "losartana", "varfarina", "dipirona"]


def _leitor(ocr=None):
    return AgenteLeitorImagem(AgenteIdentificador(BASE), ocr=ocr)


def _ler_texto(texto, palavras=None):
    """OCR que leu `texto`, com as palavras na ordem de leitura (altura 1.0 se não for dada)."""
    if palavras is None:
        palavras = [(p, 1.0) for p in texto.split()]
    return _leitor().analisar_texto(ResultadoOCR(texto, 0.9, "falso", palavras))


# ---------------- nome composto ----------------

def test_nome_composto_em_linhas_separadas_troca_o_curto():
    """TYLENOL numa linha e SINUS em outra, com só números entre eles: é o Tylenol Sinus."""
    r = _ler_texto("TYLENOL 750 mg SINUS")
    assert r["medicamentos"] == ["tylenol sinus"]


def test_palavra_parecida_longe_do_nome_nao_vira_nome_composto():
    """Caixa de Perfenol comum: um "MULTA" perdido no fim da caixa não transforma em Perfenol Multi."""
    r = _ler_texto("PERFENOL paracetamol clorfeniramina dores musculares gripe MULTA")
    assert r["medicamentos"] == ["perfenol"]


def test_nome_curto_que_aparece_sozinho_tambem_fica():
    """"TYLENOL SINUS ... TYLENOL": o segundo Tylenol é outra ocorrência e continua valendo, como no Identificador."""
    r = _ler_texto("TYLENOL 750 mg SINUS gotas TYLENOL")
    assert set(r["medicamentos"]) == {"tylenol sinus", "tylenol"}


def test_parte_comum_nao_derruba_remedio_de_nome_parecido():
    """O curto só sai quando o nome dele é um termo inteiro do composto, e não um pedaço de texto."""
    leitor = _leitor()
    achados = leitor.nomes_compostos([("losartana", 1.0)], [("TYLENOL", 1.0), ("SINUS", 1.0), ("losartana", 0.3)])
    assert dict(achados).keys() == {"tylenol sinus", "losartana"}


# ---------------- destaque ----------------

def test_nome_exato_em_letra_menor_ganha_de_palpite_fraco_em_letra_grande():
    leitor = _leitor()
    candidatos = [("losartana", 1.0), ("varfarina", 0.82)]
    palavras = [("VARFXRINA", 1.0), ("losartana", 0.5)]
    assert leitor.ordenar_por_destaque(candidatos, palavras)[0][0] == "losartana"


def test_nome_quase_certo_em_destaque_ganha_do_exato_em_letra_pequena():
    """O caso do Perfenol: "DERFENOL" (OCR trocou o P) em letra grande, e "dipirona" pequeno no verso."""
    leitor = _leitor()
    candidatos = [("dipirona", 1.0), ("perfenol", 0.88)]
    palavras = [("DERFENOL", 1.0), ("dipirona", 0.3)]
    assert leitor.ordenar_por_destaque(candidatos, palavras)[0][0] == "perfenol"


def test_dois_nomes_exatos_o_maior_ganha():
    leitor = _leitor()
    candidatos = [("losartana", 1.0), ("varfarina", 1.0)]
    palavras = [("losartana", 0.2), ("VARFARINA", 1.0)]
    assert leitor.ordenar_por_destaque(candidatos, palavras)[0][0] == "varfarina"


# ---------------- palavras e alturas do Tesseract ----------------

class _PytesseractFalso:
    """Devolve uma leitura por variante da imagem, na ordem em que o OCRTesseract pede."""
    class Output:
        DICT = "dict"

    def __init__(self, leituras):
        self.leituras = list(leituras)

    def image_to_data(self, *_, **__):
        palavras = self.leituras.pop(0)
        return {"text": [p for p, _ in palavras], "conf": ["90"] * len(palavras), "height": [h for _, h in palavras]}


def _tesseract_falso(leituras):
    ocr = OCRTesseract.__new__(OCRTesseract)
    ocr.pt, ocr.idioma = _PytesseractFalso(leituras), "por"
    return ocr


def test_alturas_ignoram_risco_de_borda_e_leitura_repetida():
    ocr = _tesseract_falso([
        [("LOSARTANA", 40), ("50", 10)],     # normal
        [("LOSARTANA", 90)],                 # invertida: a mesma leitura, descartada do texto
        [("|", 400), ("potassica", 20)],     # binarizada: um risco enorme da borda da caixa
        [],
    ])
    r = ocr.ler(Image.new("L", (10, 10)))
    alturas = dict(r.palavras)
    assert alturas["LOSARTANA"] == 1.0           # o maior texto de verdade, e não o "|"
    assert [p for p, _ in r.palavras].count("LOSARTANA") == 1


# ---------------- caixa girada ----------------

class _OCRGirado:
    """Só lê o nome quando a imagem está deitada (mais larga que alta)."""
    nome = "falso"
    aceita_rapido = True

    def __init__(self, texto_em_pe=""):
        self.texto_em_pe = texto_em_pe
        self.chamadas = []

    def ler(self, img, rapido=False):
        self.chamadas.append((img.width > img.height, rapido))
        if img.width > img.height:
            return ResultadoOCR("LOSARTANA 50 mg", 0.9, self.nome)
        return ResultadoOCR(self.texto_em_pe, 0.9, self.nome)


def test_caixa_fotografada_deitada_e_lida_girando():
    ocr = _OCRGirado()
    r = _leitor(ocr).ler(Image.new("RGB", (100, 200), "white"))
    assert r["medicamentos"] == ["losartana"]
    assert all(rapido for _, rapido in ocr.chamadas[1:])   # as tentativas giradas usam menos variantes


def test_com_texto_legivel_e_sem_remedio_nao_tenta_girar():
    """Caixa em pé com bastante texto e nenhum remédio da base: não gasta mais OCR girando."""
    ocr = _OCRGirado("COMPRIMIDOS REVESTIDOS SUPLEMENTO FERRO ELEMENTAR VITAMINA")
    r = _leitor(ocr).ler(Image.new("RGB", (100, 200), "white"))
    assert r["medicamentos"] == []
    assert len(ocr.chamadas) == 1


# ---------------- fora da base (#66) ----------------

def test_texto_legivel_sem_remedio_da_base_e_fora_da_base():
    r = _ler_texto("NEOSORO cloridrato de nafazolina solução nasal descongestionante")
    assert r["medicamentos"] == [] and r["fora_da_base"] is True


def test_pouco_texto_e_foto_ruim_nao_fora_da_base():
    r = _ler_texto("lote 2381 val 12/27")
    assert r["medicamentos"] == [] and r["fora_da_base"] is False


def test_remedio_da_base_nao_e_fora_da_base():
    assert _ler_texto("LOSARTANA POTÁSSICA 50 mg")["fora_da_base"] is False
