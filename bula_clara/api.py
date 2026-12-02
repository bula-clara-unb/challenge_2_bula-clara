"""API HTTP.  Rodar:  uvicorn bula_clara.api:app --reload   (com BULA_DEBUG=1, o /docs abre)"""
from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from pydantic import BaseModel

from . import config
from .agentes import Orquestrador
from .agentes.seguranca import AVISO_LEGAL, CONTATOS_DE_EMERGENCIA
from .contrato import (Contato, Ficha, PerguntaEnviada, RemedioDaBase, Resposta, Saude, montar_ficha, montar_resposta,
                       nome_de_exibicao)

app = FastAPI(
    title="Bula Clara",
    description="Assistente multiagente que explica bulas da ANVISA",
    docs_url="/docs" if config.DEBUG else None,
    redoc_url=None,
    openapi_url="/openapi.json" if config.DEBUG else None,
)


@app.middleware("http")
async def sem_cache(request: Request, chamar):
    """Nada de saúde fica no cache do navegador nem de proxy (#34)."""
    resposta = await chamar(request)
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@lru_cache
def orq() -> Orquestrador:
    return Orquestrador()


@app.get("/saude", response_model=Saude)
def saude(o: Orquestrador = Depends(orq)):
    return Saude(ok=True, llm=o.llm.nome, dados_de_exemplo=config.MARCADOR_DADOS_DE_EXEMPLO.exists(),
                 aviso_legal=AVISO_LEGAL,
                 contatos_de_emergencia=[Contato(**c) for c in CONTATOS_DE_EMERGENCIA])


@app.get("/medicamentos", response_model=list[RemedioDaBase])
def medicamentos(o: Orquestrador = Depends(orq)):
    nomes = sorted({c["medicamento"] for c in o.chunks})
    return [RemedioDaBase(id=m.replace(" ", "_"), nome=nome_de_exibicao(m)) for m in nomes]


@app.get("/medicamentos/{remedio_id}", response_model=Ficha)
def ficha(remedio_id: str = Path(pattern=r"^[a-z0-9_+]{1,60}$"), o: Orquestrador = Depends(orq)):
    """A ficha do remédio: as seções da bula na ordem da RDC 47/2009 e a data da versão (#22).
    O id é o que o /medicamentos devolve; nomes comerciais conhecidos (`tylenol`) também valem."""
    f = montar_ficha(remedio_id, o.chunks)
    if f is None:
        raise HTTPException(status_code=404, detail="Remédio fora da base")
    return f


@app.post("/perguntar", response_model=Resposta)
def perguntar(p: PerguntaEnviada, o: Orquestrador = Depends(orq)):
    """Sempre o pipeline multiagente completo, com as travas de segurança. Não existe `modo` aqui:
    a comparação dos modos é feita pelo scripts/avaliar.py, direto no Orquestrador."""
    return montar_resposta(o.consultar(p.pergunta, p.medicamentos_em_uso), debug=config.DEBUG)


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
