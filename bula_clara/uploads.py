"""Leitura segura de uploads (#34): tamanho máximo lido em blocos e imagem validada antes do OCR."""
import io
import warnings

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

BLOCO = 64 * 1024


def _tamanho_legivel(n: int) -> str:
    return f"{n / (1024 * 1024):.1f} MB".replace(".0 MB", " MB") if n >= 1024 * 1024 else f"{max(1, n // 1024)} KB"


async def ler_com_limite(arquivo: UploadFile, max_bytes: int) -> bytes:
    """Lê o upload em blocos e recusa (413) o que passar do limite. Quando a rota roda, o Starlette já recebeu
    o arquivo inteiro: o que impede um upload enorme de chegar é o limite pelo Content-Length, no api.py."""
    partes, total = [], 0
    while bloco := await arquivo.read(BLOCO):
        total += len(bloco)
        if total > max_bytes:
            raise HTTPException(status_code=413, detail=f"Arquivo maior que {_tamanho_legivel(max_bytes)}")
        partes.append(bloco)
    if not total:
        raise HTTPException(status_code=422, detail="Arquivo vazio")
    return b"".join(partes)


# Uma foto de caixa nunca é 20 vezes mais larga que alta. Acima disso, o arquivo não é uma foto de caixa, e a
# ampliação do OCR transformaria poucos pixels em uma imagem gigante.
MAX_PROPORCAO = 20


def abrir_imagem_segura(dados: bytes, max_pixels: int) -> Image.Image:
    """Abre a foto recusando imagens enormes (bomba de descompressão), proporções absurdas e arquivos que não
    são imagem. O tamanho é conferido pelo cabeçalho, antes de decodificar, sem mexer no limite global do Pillow
    (que valeria para as outras threads ao mesmo tempo)."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            img = Image.open(io.BytesIO(dados))
            largura, altura = img.size
            if largura * altura > max_pixels:
                raise HTTPException(status_code=413, detail="Imagem grande demais")
            if max(largura, altura) > MAX_PROPORCAO * max(1, min(largura, altura)):
                raise HTTPException(status_code=422, detail="O arquivo não parece uma foto de caixa")
            img.load()
            return img
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise HTTPException(status_code=413, detail="Imagem grande demais") from None
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=422, detail="O arquivo enviado não é uma imagem") from None
