"""API HTTP.  Rodar:  uvicorn bula_clara.api:app --reload   (com BULA_DEBUG=1, o /docs abre)"""
import logging
import math
import time
from contextlib import asynccontextmanager
from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import config
from .agentes import Orquestrador
from .agentes.seguranca import AVISO_LEGAL, CONTATOS_DE_EMERGENCIA
from .contrato import (Contato, Ficha, PerguntaEnviada, RemedioDaBase, Resposta, Saude, montar_ficha, montar_resposta,
                       nome_de_exibicao)
from .protecao import Fila, LimitePorIP, Ocupado

# Fila das rotas pesadas e limite por IP (docs/docker.md). Os limites leem o config a cada pedido (os testes mudam).
FILA = Fila(config.FILA_EXECUTANDO, config.FILA_ESPERANDO)
_ROTAS_PESADAS = {"/perguntar", "/perguntar-multimodal", "/ler-caixa", "/transcrever"}
_LIMITES = {
    "pesado": LimitePorIP(lambda: config.LIMITE_PESADO_POR_MINUTO),
    "leve": LimitePorIP(lambda: config.LIMITE_LEVE_POR_MINUTO),
}


def zerar_limites() -> None:
    for limite in _LIMITES.values():
        limite.zerar()


def na_fila(fn, *args, **kwargs):
    """Roda uma etapa pesada (LLM, OCR, Whisper) na fila. Chamar de dentro de uma thread, nunca no laço de eventos."""
    return FILA.executar(fn, *args, **kwargs)


# Uma linha por pedido, sem conteúdo: método, rota GENÉRICA (/medicamentos/{remedio_id}), status e tempo.
# O log de acesso do uvicorn fica desligado em produção (--no-access-log), porque a URL da ficha leva o nome do
# remédio (docs/docker.md, "Logs sem conteúdo").
log_de_acesso = logging.getLogger("bula_clara.acesso")
if not log_de_acesso.handlers:
    _saida = logging.StreamHandler()
    _saida.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    log_de_acesso.addHandler(_saida)
    log_de_acesso.setLevel(logging.INFO)
    log_de_acesso.propagate = False


def aquecer() -> None:
    """Carrega o índice e os embeddings, faz uma geração curta na LLM e carrega o Whisper, antes do primeiro
    pedido (docs/docker.md). Só com BULA_AQUECER=1, que a imagem de produção define."""
    o = orq()
    o.llm.gerar([{"role": "user", "content": "Oi"}], max_tokens=1)
    from .multimodal.voz import _whisper
    _whisper()


@asynccontextmanager
async def _ciclo_de_vida(app: FastAPI):
    if config.AQUECER:
        await run_in_threadpool(aquecer)
    yield


app = FastAPI(
    lifespan=_ciclo_de_vida,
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


# Folga para os campos do formulário e os cabeçalhos do multipart, além do arquivo em si.
_FOLGA_DO_MULTIPART = 64 * 1024


def _limite_do_corpo(caminho: str) -> int | None:
    """O maior corpo aceito em cada rota de upload. Lido do config a cada pedido (os testes mudam o limite)."""
    return {
        "/ler-caixa": config.FOTO_MAX_BYTES,
        "/transcrever": config.AUDIO_MAX_BYTES,
        "/perguntar-multimodal": config.FOTO_MAX_BYTES + config.AUDIO_MAX_BYTES,
    }.get(caminho)


def _numero(texto: str | None) -> int | None:
    try:
        return int(texto) if texto else None
    except ValueError:
        return None


@app.middleware("http")
async def limite_do_corpo(request: Request, chamar):
    """Recusa pelo Content-Length, antes de o Starlette ler o multipart e guardar o arquivo (#34). Sem
    Content-Length (envio em partes), o ler_com_limite da rota ainda recusa, mas só depois de receber tudo: em
    produção, o proxy também precisa de um limite de corpo (client_max_body_size)."""
    limite = _limite_do_corpo(request.url.path)
    declarado = _numero(request.headers.get("content-length"))
    if limite is not None and declarado is not None and declarado > limite + _FOLGA_DO_MULTIPART:
        return JSONResponse({"detail": "Arquivo grande demais"}, status_code=413, headers={"Cache-Control": "no-store"})
    return await chamar(request)


@app.middleware("http")
async def limite_por_ip(request: Request, chamar):
    """Limite por IP (#34): folgado, só contra um cliente descontrolado. O IP vem do X-Forwarded-For só porque o
    uvicorn confia apenas no Caddy (--forwarded-allow-ips). O preflight do CORS não conta."""
    if config.LIMITE_POR_IP and request.method != "OPTIONS":
        tipo = "pesado" if request.url.path in _ROTAS_PESADAS else "leve"
        ip = request.client.host if request.client else "desconhecido"
        espera = _LIMITES[tipo].permitir(ip)
        if espera is not None:
            return JSONResponse({"detail": "Muitos pedidos seguidos. Espere um pouco e tente de novo."},
                                status_code=429,
                                headers={"Retry-After": str(max(1, math.ceil(espera))), "Cache-Control": "no-store"})
    return await chamar(request)


@app.middleware("http")
async def registrar_acesso(request: Request, chamar):
    inicio = time.perf_counter()
    status = 500
    try:
        resposta = await chamar(request)
        status = resposta.status_code
        return resposta
    finally:
        rota = getattr(request.scope.get("route"), "path", "-")
        log_de_acesso.info("%s %s %s %dms", request.method, rota, status, (time.perf_counter() - inicio) * 1000)


@app.exception_handler(Ocupado)
async def fila_cheia(request: Request, exc: Ocupado):
    return JSONResponse({"detail": "Muita gente perguntando agora. Tente de novo em instantes."}, status_code=503,
                        headers={"Retry-After": "10", "Cache-Control": "no-store"})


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
    return montar_resposta(na_fila(o.consultar, p.pergunta, p.medicamentos_em_uso), debug=config.DEBUG)


# ---------------- Semana 4: multimodal ----------------
from fastapi import File, Form, UploadFile  # noqa: E402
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
    /transcrever, confirma com a pessoa e só então chama o /perguntar (#24). Passa pelas mesmas checagens
    das duas rotas: foto aberta com segurança e áudio com duração máxima."""
    from .multimodal.voz import AudioIlegivel, AudioLongoDemais
    em_uso = [m.strip() for m in medicamentos_em_uso.split(",") if m.strip()]
    img = None
    if imagem:
        dados = await ler_com_limite(imagem, config.FOTO_MAX_BYTES)
        img = await run_in_threadpool(abrir_imagem_segura, dados, config.FOTO_MAX_PIXELS)
    som = await ler_com_limite(audio, config.AUDIO_MAX_BYTES) if audio else None
    try:
        return await run_in_threadpool(
            na_fila, assistente().responder, pergunta=pergunta or None, imagem=img, audio=som,
            medicamentos_em_uso=em_uso, max_segundos_audio=config.AUDIO_MAX_SEGUNDOS)
    except AudioLongoDemais as e:
        raise HTTPException(status_code=413, detail=str(e)) from None
    except AudioIlegivel:
        raise HTTPException(status_code=422, detail="Não consegui ler o áudio") from None


class Texto(BaseModel):
    texto: str = Field(min_length=1, max_length=3000)


@app.post("/falar")
def falar(t: Texto):
    """Converte uma resposta em áudio para ser tocado ao usuário. Usa a voz OFFLINE do sistema (pyttsx3):
    nada é enviado a terceiros (docs/etica.md). O arquivo gerado é apagado logo depois de enviado (#34).
    O app web não usa esta rota: fala com as vozes do próprio aparelho."""
    if not config.FALAR:
        raise HTTPException(status_code=404, detail="Not Found")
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
    # Decodificar a foto e o OCR são pesados: fora do laço de eventos, para não travar as outras rotas.
    img = await run_in_threadpool(abrir_imagem_segura, dados, config.FOTO_MAX_PIXELS)
    r = await run_in_threadpool(na_fila, leitor.ler, img)
    return montar_leitura(r)


@app.post("/transcrever", response_model=Transcricao)
async def transcrever_audio(audio: UploadFile = File(...), transcrever=Depends(transcritor)):
    """Só transcreve a pergunta falada (Whisper, local). NÃO responde: o app mostra "Entendi: ... Está certo?"
    e, depois da confirmação, chama o /perguntar. Áudio de até 60 s e 2 MB."""
    from .multimodal.voz import AudioIlegivel, AudioLongoDemais
    dados = await ler_com_limite(audio, config.AUDIO_MAX_BYTES)
    try:
        r = await run_in_threadpool(na_fila, transcrever, dados, max_segundos=config.AUDIO_MAX_SEGUNDOS)
    except AudioLongoDemais as e:
        raise HTTPException(status_code=413, detail=str(e)) from None
    except AudioIlegivel:
        # Só o formato que o decodificador não entende é culpa do áudio. O resto (modelo que não baixa,
        # memória, ffmpeg faltando) sobe como 500 e aparece no log do servidor.
        raise HTTPException(status_code=422, detail="Não consegui ler o áudio") from None
    return Transcricao(texto=r["texto"], duracao_s=r["duracao_s"])


# ---------------- CORS (#29) ----------------
def configurar_cors(app: FastAPI, origens: list[str]) -> None:
    """Libera só a origem do app na Vercel (docs/docker.md). Sem origens (dev), não liga nada: o proxy do Vite
    é da mesma origem. Fica por último, para ser o middleware de fora: até o 429 e o 503 saem com o cabeçalho."""
    if origens:
        app.add_middleware(CORSMiddleware, allow_origins=list(origens), allow_methods=["GET", "POST"],
                           allow_headers=["Content-Type"], allow_credentials=False, max_age=86400)


configurar_cors(app, config.ORIGENS_PERMITIDAS)
