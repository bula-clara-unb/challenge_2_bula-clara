"""API HTTP.  Rodar:  uvicorn bula_clara.api:app --reload   ->  http://localhost:8000/docs"""
from functools import lru_cache

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

from .agentes import Orquestrador
from .pagina import montar_pagina

app = FastAPI(title="Bula Clara", description="Assistente multiagente que explica bulas da ANVISA")


@lru_cache
def orq() -> Orquestrador:
    return Orquestrador()


class Pergunta(BaseModel):
    pergunta: str
    medicamentos_em_uso: list[str] = []
    modo: str = "multiagente"   # llm | rag | multiagente


@app.get("/saude")
def saude():
    return {"ok": True, "llm": orq().llm.nome}


@app.get("/medicamentos")
def medicamentos():
    return sorted({c["medicamento"] for c in orq().chunks})


SEM_CACHE = {"Cache-Control": "no-store"}   # o nome do remédio na URL é dado de saúde (celular compartilhado)


@app.get("/medicamentos/{nome}")
def medicamento(nome: str, response: Response):
    """Página do remédio: as seções da bula na ordem da RDC 47/2009, com a fonte e a data da versão."""
    pagina = montar_pagina(orq().chunks, nome)
    if pagina is None:
        raise HTTPException(404, detail=f"Não temos a bula de '{nome}' na base. Veja a lista em /medicamentos.",
                            headers=SEM_CACHE)
    response.headers.update(SEM_CACHE)
    return pagina


@app.post("/perguntar")
def perguntar(p: Pergunta):
    return orq().responder(p.pergunta, p.medicamentos_em_uso, p.modo)


# ---------------- Semana 4: multimodal ----------------
from fastapi import File, Form, UploadFile  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402

from .assistente import AssistenteMultimodal  # noqa: E402


@lru_cache
def assistente() -> AssistenteMultimodal:
    return AssistenteMultimodal(orq())


@app.post("/perguntar-multimodal")
async def perguntar_multimodal(pergunta: str = Form(""), medicamentos_em_uso: str = Form(""),
                               imagem: UploadFile | None = File(None), audio: UploadFile | None = File(None)):
    """Foto da caixa e/ou áudio da pergunta (multipart/form-data). Remédios em uso separados por vírgula."""
    em_uso = [m.strip() for m in medicamentos_em_uso.split(",") if m.strip()]
    return assistente().responder(
        pergunta=pergunta or None,
        imagem=await imagem.read() if imagem else None,
        audio=await audio.read() if audio else None,
        medicamentos_em_uso=em_uso,
    )


class Texto(BaseModel):
    texto: str


@app.post("/falar")
def falar(t: Texto):
    """Converte uma resposta em áudio (mp3) para ser tocado ao usuário."""
    from .multimodal.voz import falar as gerar_audio
    caminho = gerar_audio(t.texto)
    return FileResponse(caminho, media_type="audio/mpeg", filename="resposta.mp3")
