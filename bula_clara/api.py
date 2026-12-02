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
from fastapi.concurrency import run_in_threadpool  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from pydantic import Field  # noqa: E402
from starlette.background import BackgroundTask  # noqa: E402

from .agentes.leitor_imagem import AgenteLeitorImagem  # noqa: E402
from .assistente import AssistenteMultimodal  # noqa: E402
from .contrato import LeituraDaCaixa, Transcricao, montar_leitura  # noqa: E402
from .uploads import abrir_imagem_segura, ler_com_limite  # noqa: E402


@lru_cache
def assistente() -> AssistenteMultimodal:
    return AssistenteMultimodal(orq())


@app.post("/perguntar-multimodal")
async def perguntar_multimodal(pergunta: str = Form(""), medicamentos_em_uso: str = Form(""),
                               imagem: UploadFile | None = File(None), audio: UploadFile | None = File(None)):
    """Foto e/ou áudio e já RESPONDE, sem confirmação. Fica para a CLI e a demo; o app usa /ler-caixa e
    /transcrever, confirma com a pessoa e só então chama o /perguntar (#24)."""
    em_uso = [m.strip() for m in medicamentos_em_uso.split(",") if m.strip()]
    return assistente().responder(
        pergunta=pergunta or None,
        imagem=await ler_com_limite(imagem, config.FOTO_MAX_BYTES) if imagem else None,
        audio=await ler_com_limite(audio, config.AUDIO_MAX_BYTES) if audio else None,
        medicamentos_em_uso=em_uso,
    )


class Texto(BaseModel):
    texto: str = Field(min_length=1, max_length=3000)


@app.post("/falar")
def falar(t: Texto):
    """Converte uma resposta em áudio para ser tocado ao usuário. Usa a voz OFFLINE do sistema (pyttsx3):
    nada é enviado a terceiros (docs/etica.md). O arquivo gerado é apagado logo depois de enviado (#34).
    O app web não usa esta rota: fala com as vozes do próprio aparelho."""
    from .multimodal.voz import falar as gerar_audio
    caminho = gerar_audio(t.texto)
    tipo = "audio/mpeg" if caminho.suffix == ".mp3" else "audio/wav"
    return FileResponse(caminho, media_type=tipo, filename=f"resposta{caminho.suffix}",
                        background=BackgroundTask(caminho.unlink, missing_ok=True))


# ---------------- #24: ler a caixa e transcrever SEM responder (a pessoa confirma antes) ----------------
_leitores: dict[int, AgenteLeitorImagem] = {}


def leitor_de_caixa(o: Orquestrador = Depends(orq)) -> AgenteLeitorImagem:
    """Um leitor por orquestrador; o OCR só é carregado na primeira foto."""
    return _leitores.setdefault(id(o), AgenteLeitorImagem(o.identificador))


def transcritor():
    from .multimodal.voz import transcrever
    return transcrever


@app.post("/ler-caixa", response_model=LeituraDaCaixa)
async def ler_caixa(imagem: UploadFile = File(...), leitor: AgenteLeitorImagem = Depends(leitor_de_caixa)):
    """Só lê a foto da caixa e diz qual remédio parece ser. NÃO responde nada: o app mostra
    "É esse o remédio?" e, depois da confirmação, chama o /perguntar (risco R3 do definicoes.md).
    Foto de até 5 MB."""
    dados = await ler_com_limite(imagem, config.FOTO_MAX_BYTES)
    img = abrir_imagem_segura(dados, config.FOTO_MAX_PIXELS)
    r = await run_in_threadpool(leitor.ler, img)
    return montar_leitura(r)


@app.post("/transcrever", response_model=Transcricao)
async def transcrever_audio(audio: UploadFile = File(...), transcrever=Depends(transcritor)):
    """Só transcreve a pergunta falada (Whisper, local). NÃO responde: o app mostra "Entendi: ... Está certo?"
    e, depois da confirmação, chama o /perguntar. Áudio de até 60 s e 2 MB."""
    from .multimodal.voz import AudioLongoDemais
    dados = await ler_com_limite(audio, config.AUDIO_MAX_BYTES)
    try:
        r = await run_in_threadpool(transcrever, dados, max_segundos=config.AUDIO_MAX_SEGUNDOS)
    except AudioLongoDemais as e:
        raise HTTPException(status_code=413, detail=str(e)) from None
    except Exception:  # noqa: BLE001  (formato que o decodificador não entende)
        raise HTTPException(status_code=422, detail="Não consegui ler o áudio") from None
    return Transcricao(texto=r["texto"], duracao_s=r["duracao_s"])
