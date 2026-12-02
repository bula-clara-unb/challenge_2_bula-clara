"""OCR da foto da caixa/cartela do medicamento.

Backends (escolha com BULA_OCR=tesseract|easyocr; padrão: tesseract, se instalado, senão easyocr):
- tesseract: leve e rápido. Instalar o programa:
    Windows: https://github.com/UB-Mannheim/tesseract/wiki (marcar "Portuguese" na instalação)
    Linux:   sudo apt install tesseract-ocr tesseract-ocr-por
- easyocr:   mais robusto em foto torta/com reflexo, porém mais pesado (usa torch; baixa o modelo na 1ª vez).
"""
import io
import os
import re
from dataclasses import dataclass, field

from PIL import Image, ImageFilter, ImageOps


@dataclass
class ResultadoOCR:
    texto: str
    confianca: float      # 0–1 (média das palavras reconhecidas)
    backend: str
    # (palavra, altura relativa 0–1): o nome do remédio costuma ser o MAIOR texto da caixa
    palavras: list[tuple[str, float]] = field(default_factory=list)


def abrir_imagem(imagem) -> Image.Image:
    """Aceita caminho, bytes ou PIL.Image."""
    if isinstance(imagem, Image.Image):
        img = imagem
    elif isinstance(imagem, (bytes, bytearray)):
        img = Image.open(io.BytesIO(imagem))
    else:
        img = Image.open(imagem)
    img = ImageOps.exif_transpose(img)  # foto de celular girada
    return img.convert("RGB")


# A ampliação nunca passa disto: uma imagem estreita (5000x5) teria o lado menor levado a 1000 px e viraria
# 1 gigapixel na memória (revisão do #45).
MAX_PIXELS_NO_OCR = 25_000_000


def alturas_relativas(palavras: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """Divide pela maior altura entre as palavras de verdade (letras, 4 ou mais): um "|" ou mancha da borda
    da caixa, que o OCR às vezes lê bem alto, não pode encolher o nome do remédio."""
    reais = [h for p, h in palavras if len(p) >= 4 and p.isalpha()]
    maior = max(reais, default=0) or max((h for _, h in palavras), default=1) or 1
    return [(p, min(h / maior, 1.0)) for p, h in palavras]


def preprocessar(img: Image.Image) -> Image.Image:
    """Cinza + contraste + ampliação: melhora bastante o OCR em fotos de celular."""
    cinza = ImageOps.autocontrast(ImageOps.grayscale(img), cutoff=2)
    menor = min(cinza.size)
    if menor < 1000:   # texto pequeno da caixa: amplia, sem passar de MAX_PIXELS_NO_OCR
        f = min(1000 / menor, (MAX_PIXELS_NO_OCR / (cinza.width * cinza.height)) ** 0.5)
        if f > 1:
            cinza = cinza.resize((max(1, int(cinza.width * f)), max(1, int(cinza.height * f))), Image.LANCZOS)
    return cinza.filter(ImageFilter.SHARPEN)


class OCRTesseract:
    nome = "tesseract"
    aceita_rapido = True   # ler(img, rapido=True) usa só a imagem normal e a invertida

    def __init__(self, idioma="por"):
        import pytesseract
        self.pt = pytesseract
        self.idioma = idioma
        self.pt.get_tesseract_version()   # falha cedo se o programa não estiver instalado

    def variantes(self, img: Image.Image):
        """Normal, invertida (letra branca em fundo colorido) e as duas binarizadas (fundo com degradê)."""
        binaria = img.point(lambda x: 255 if x > 140 else 0)
        return (img, ImageOps.invert(img), binaria, ImageOps.invert(binaria))

    def ler(self, img: Image.Image, rapido: bool = False) -> ResultadoOCR:
        textos, confs, palavras = [], [], []
        variantes = self.variantes(img)
        for variante in variantes[:2] if rapido else variantes:
            d = self.pt.image_to_data(variante, lang=self.idioma, config="--psm 11",
                                      output_type=self.pt.Output.DICT)
            lidas = [(p.strip(), float(c) / 100, h) for p, c, h in zip(d["text"], d["conf"], d["height"])
                     if p.strip() and float(c) > 30]
            novas = [p for p, _, _ in lidas]
            if novas and " ".join(novas) not in " ".join(textos):   # não repete a mesma leitura
                textos += novas
                confs += [c for _, c, _ in lidas]
                # só as palavras das leituras aceitas: o que não está no texto_ocr não decide nada
                palavras += [(p, h) for p, _, h in lidas]
        return ResultadoOCR(" ".join(textos), sum(confs) / len(confs) if confs else 0.0, self.nome,
                            alturas_relativas(palavras))


class OCREasy:
    nome = "easyocr"
    aceita_rapido = True   # aceita o parâmetro, mas lê do mesmo jeito: o EasyOCR já lê uma vez só

    def __init__(self):
        import easyocr
        self.leitor = easyocr.Reader(["pt", "en"], gpu=False, verbose=False)

    def ler(self, img: Image.Image, rapido: bool = False) -> ResultadoOCR:
        import numpy as np
        r = [(caixa, t, c) for caixa, t, c in self.leitor.readtext(np.array(img)) if c > 0.3]
        # A altura de cada trecho vem da caixa que o EasyOCR desenha em volta dele; cada palavra do trecho
        # herda essa altura, para o nome em destaque ganhar como no Tesseract.
        palavras = []
        for caixa, t, _ in r:
            ys = [ponto[1] for ponto in caixa]
            palavras += [(p, float(max(ys) - min(ys))) for p in t.split()]
        confs = [c for _, _, c in r]
        return ResultadoOCR(" ".join(t for _, t, _ in r), sum(confs) / len(confs) if confs else 0.0, self.nome,
                            alturas_relativas(palavras))


def criar_ocr():
    preferido = os.getenv("BULA_OCR", "tesseract")
    ordem = [OCRTesseract, OCREasy] if preferido == "tesseract" else [OCREasy, OCRTesseract]
    erros = []
    for cls in ordem:
        try:
            return cls()
        except Exception as e:  # noqa: BLE001
            erros.append(f"{cls.nome}: {e}")
    raise RuntimeError("Nenhum OCR disponível. Instale o Tesseract ou o easyocr.\n" + "\n".join(erros))


def ler_imagem(imagem, ocr=None, rapido: bool = False) -> ResultadoOCR:
    """`rapido`: menos variantes da imagem, para as tentativas com a foto girada."""
    ocr = ocr or criar_ocr()
    img = preprocessar(abrir_imagem(imagem))
    r = ocr.ler(img, rapido=True) if rapido and getattr(ocr, "aceita_rapido", False) else ocr.ler(img)
    r.texto = re.sub(r"\s+", " ", r.texto).strip()
    return r
