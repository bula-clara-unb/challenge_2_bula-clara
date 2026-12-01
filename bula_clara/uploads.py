"""Leitura segura de uploads (#34): tamanho máximo lido em blocos e imagem validada antes do OCR."""
import io
import warnings

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

BLOCO = 64 * 1024


async def ler_com_limite(arquivo: UploadFile, max_bytes: int) -> bytes:
    """Lê o upload em blocos e para assim que passar do limite (413), sem carregar tudo na memória."""
    partes, total = [], 0
    while bloco := await arquivo.read(BLOCO):
        total += len(bloco)
        if total > max_bytes:
            raise HTTPException(status_code=413, detail=f"Arquivo maior que {max_bytes // (1024 * 1024)} MB")
        partes.append(bloco)
    if not total:
        raise HTTPException(status_code=422, detail="Arquivo vazio")
    return b"".join(partes)


def abrir_imagem_segura(dados: bytes, max_pixels: int) -> Image.Image:
    """Abre a foto recusando imagens enormes (bomba de descompressão) e arquivos que não são imagem."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        anterior = Image.MAX_IMAGE_PIXELS
        Image.MAX_IMAGE_PIXELS = max_pixels
        try:
            img = Image.open(io.BytesIO(dados))
            img.load()
            return img
        except (Image.DecompressionBombError, Image.DecompressionBombWarning):
            raise HTTPException(status_code=413, detail="Imagem grande demais") from None
        except (UnidentifiedImageError, OSError):
            raise HTTPException(status_code=422, detail="O arquivo enviado não é uma imagem") from None
        finally:
            Image.MAX_IMAGE_PIXELS = anterior
