"""Contrato da API com o app (docs/app-web.md, seção Contrato).

Os mesmos campos estão em frontend/apps/web/src/dados/contrato.ts (zod). As respostas gravadas em
frontend/apps/web/e2e/cenarios/ passam pelos dois lados: se um mudar sem o outro, o CI quebra.
"""
import itertools
import re
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from .agentes.base import Consulta
from .agentes.seguranca import AVISO_LEGAL, SEM_RESPOSTA, TEXTOS_DE_SEGURANCA
from .pagina import montar_pagina
from .secoes import ORDEM, normalizar


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PerguntaEnviada(Modelo):
    pergunta: str = Field(min_length=1, max_length=500)
    medicamentos_em_uso: list[Annotated[str, Field(min_length=1, max_length=80)]] = Field(
        default_factory=list, max_length=20)


class Contato(Modelo):
    numero: str
    nome: str
    detalhe: str | None = None


class Saude(Modelo):
    ok: bool
    llm: str
    dados_de_exemplo: bool
    aviso_legal: str
    # Os contatos da tela Sobre. Vêm daqui, e não da interface, como todo texto de segurança.
    contatos_de_emergencia: list[Contato]


class Trecho(Modelo):
    numero: int = Field(ge=1)
    medicamento: str
    secao: int = Field(ge=1, le=9)


class EvidenciaDaBula(Modelo):
    frase: str
    remedio: str


class InteracaoComFrase(Modelo):
    remedios: tuple[str, str]
    secao: Literal["contraindicacao", "precaucoes_interacoes"]
    evidencia: EvidenciaDaBula


class InteracaoSemFrase(Modelo):
    remedios: tuple[str, str]
    secao: None = None


Interacao = Union[InteracaoComFrase, InteracaoSemFrase]


class BulaUsada(Modelo):
    medicamento: str
    versao: str | None


class EtapaDoTrace(Modelo):
    agente: str
    duracao_ms: float
    detalhe: str | None = None


class TrechoDoTrace(Modelo):
    remedio: str
    secao: str
    texto: str
    pontuacao: float | None = None


class Trace(Modelo):
    etapas: list[EtapaDoTrace]
    trechos: list[TrechoDoTrace] | None = None
    ocr: str | None = None


class RespostaNormal(Modelo):
    tipo: Literal["resposta"] = "resposta"
    categoria_risco: None = None
    frase_resposta: str = Field(min_length=1)
    explicacao: str
    avisos: list[str]
    medicamentos: list[str]
    considerados_da_lista: list[str]
    interacoes: list[Interacao]
    trechos: list[Trecho]
    bulas: list[BulaUsada]
    passos: list[str]
    aviso_legal: str
    trace: Trace | None = None


class EnquantoEspera(Modelo):
    titulo: str
    texto: str


class RespostaEmergencia(Modelo):
    tipo: Literal["emergencia"] = "emergencia"
    categoria_risco: Literal["emergencia"] = "emergencia"
    titulo: str
    mensagem: str
    contatos: list[Contato] = Field(min_length=1)
    enquanto_espera: EnquantoEspera | None = None
    aviso_legal: str


class RespostaBloqueio(Modelo):
    tipo: Literal["bloqueio"] = "bloqueio"
    categoria_risco: Literal["alteracao_dose", "grupo_especial"]
    titulo: str
    mensagem: str
    aviso_legal: str


class RespostaSemResposta(Modelo):
    tipo: Literal["sem_resposta"] = "sem_resposta"
    categoria_risco: None = None
    motivo: Literal["remedio_nao_identificado", "sem_informacao"]
    titulo: str | None = None
    mensagem: str
    aviso_legal: str


Resposta = Annotated[
    Union[RespostaNormal, RespostaEmergencia, RespostaBloqueio, RespostaSemResposta],
    Field(discriminator="tipo"),
]
ADAPTADOR_RESPOSTA = TypeAdapter(Resposta)


class SecaoDaFicha(Modelo):
    numero: int = Field(ge=1, le=9)
    pergunta: str
    texto: str


class Ficha(Modelo):
    medicamento: str
    versao: str | None
    secoes: list[SecaoDaFicha]


class RemedioDaBase(Modelo):
    id: str
    nome: str


# ---------------- auxiliares de texto ----------------

# Fim de frase: ponto, exclamação ou interrogação que não está entre dígitos ("2.5 mg"), seguido de
# aspas ou parêntese que fecham, das citações [n] que acompanham a frase e de um espaço (ou do fim).
_FIM_DE_FRASE = re.compile(r"[.!?](?!\d)[\"'”’»)]*(?:\s*\[\d+\])*(?=\s|$)")
# Ponto que não fecha frase: abreviação ("aprox.", "Dr.") ou número de item de lista ("1. Tome...").
_ABREVIACOES = {"aprox", "ex", "dr", "dra", "sr", "sra", "etc", "obs", "p"}
_ITEM_DE_LISTA = re.compile(r"(?:^|:\s)\d+$")


def _fecha_frase(texto: str, m: re.Match) -> bool:
    if texto[m.start()] != ".":
        return True
    antes = texto[:m.start()]
    palavra = re.search(r"[^\s(\"'“‘«]*$", antes).group()
    if palavra.lower() in _ABREVIACOES:
        return False
    return not _ITEM_DE_LISTA.search(antes)


def separar_frase_resposta(texto: str) -> tuple[str, str]:
    """Primeira frase (a frase-resposta) e o resto (a explicação). O resto pode ser vazio."""
    texto = " ".join(texto.split())
    m = next((m for m in _FIM_DE_FRASE.finditer(texto) if _fecha_frase(texto, m)), None)
    if not m:
        return texto, ""
    return texto[:m.end()].strip(), texto[m.end():].strip()


def lista_humana(itens: list[str]) -> str:
    if len(itens) <= 1:
        return "".join(itens)
    return f"{', '.join(itens[:-1])} e {itens[-1]}"


def nome_de_exibicao(medicamento: str) -> str:
    """"losartana" -> "Losartana". Só a primeira letra, para nome composto não virar "Acido Acetil..."."""
    return medicamento[:1].upper() + medicamento[1:]


# ---------------- montar o contrato a partir da Consulta ----------------

PERGUNTAS_DAS_SECOES = [
    "1. Para que este medicamento é indicado?",
    "2. Como este medicamento funciona?",
    "3. Quando não devo usar este medicamento?",
    "4. O que devo saber antes de usar este medicamento?",
    "5. Onde, como e por quanto tempo posso guardar este medicamento?",
    "6. Como devo usar este medicamento?",
    "7. O que devo fazer quando eu me esquecer de usar este medicamento?",
    "8. Quais os males que este medicamento pode me causar?",
    "9. O que fazer se alguém usar uma quantidade maior do que a indicada deste medicamento?",
]
_PESO_DA_SECAO = {"contraindicacao": 0, "precaucoes_interacoes": 1}
_EXTENSO = {2: "duas", 3: "três", 4: "quatro"}


def numero_da_secao(secao_id: str) -> int:
    return ORDEM[secao_id] + 1


def _sem_resposta(motivo: str) -> RespostaSemResposta:
    t = SEM_RESPOSTA[motivo]
    return RespostaSemResposta(motivo=motivo, titulo=t["titulo"], mensagem=t["mensagem"], aviso_legal=AVISO_LEGAL)


# Bloqueio que chegou sem a regra (não devia acontecer): a categoria diz qual texto mostrar.
_REGRA_DA_CATEGORIA = {"emergencia": "intoxicacao", "alteracao_dose": "alteracao_dose",
                       "grupo_especial": "grupo_especial"}


def _llm_nao_achou(texto: str) -> bool:
    return normalizar(texto).strip().startswith("nao encontrei")


def _interacoes(c: Consulta) -> list[InteracaoComFrase | InteracaoSemFrase]:
    """Um item por par (sem repetir A-B e B-A). Com frase, a de "Quando não usar" ganha da de
    "Antes de usar". Sem frase, o par só entra se envolver um remédio da pergunta."""
    if len(c.medicamentos) < 2:
        return []
    com_frase, sem_frase = [], []
    for a, b in itertools.combinations(c.medicamentos, 2):
        achadas = [i for i in c.interacoes if {i["bula_de"], i["menciona"]} == {a, b}]
        if achadas:
            i = min(achadas, key=lambda x: _PESO_DA_SECAO.get(x["secao"], 9))
            com_frase.append(InteracaoComFrase(
                remedios=(nome_de_exibicao(i["bula_de"]), nome_de_exibicao(i["menciona"])),
                secao=i["secao"],
                evidencia=EvidenciaDaBula(frase=i["evidencia"], remedio=nome_de_exibicao(i["bula_de"])),
            ))
        elif a in c.medicamentos_da_pergunta or b in c.medicamentos_da_pergunta:
            sem_frase.append(InteracaoSemFrase(remedios=(nome_de_exibicao(a), nome_de_exibicao(b))))
    return [*com_frase, *sem_frase]


def _passos(c: Consulta, trechos: list[Trecho], bulas: list[BulaUsada]) -> list[str]:
    passos = [f"Identificamos: {lista_humana([nome_de_exibicao(m) for m in c.medicamentos])}."]
    if trechos:
        secoes = sorted({t.secao for t in trechos})
        qual = "a seção" if len(secoes) == 1 else "as seções"
        de_onde = "da bula" if len(bulas) == 1 else f"das {_EXTENSO.get(len(bulas), len(bulas))} bulas"
        passos.append(f"Lemos {qual} {lista_humana([str(s) for s in secoes])} {de_onde}.")
    if len(c.medicamentos) >= 2:
        passos.append("Checamos se uma bula fala da outra.")
    passos.append("Conferimos as regras de segurança.")
    return passos


def _trace(c: Consulta) -> Trace:
    etapas = []
    for p in c.trace:
        detalhe = "; ".join(f"{k}: {v}" for k, v in p.items() if k not in ("agente", "ms"))
        etapas.append(EtapaDoTrace(agente=p["agente"], duracao_ms=p["ms"], detalhe=detalhe[:200] or None))
    trechos = [TrechoDoTrace(remedio=nome_de_exibicao(t["medicamento"]), secao=t["secao"], texto=t["texto"],
                             pontuacao=t.get("score")) for t in c.trechos]
    return Trace(etapas=etapas, trechos=trechos or None)


def montar_resposta(c: Consulta, debug: bool = False):
    """Monta o contrato a partir da Consulta que o pipeline preencheu. Não chama nenhum agente."""
    if c.bloqueada:
        t = TEXTOS_DE_SEGURANCA[c.regra_de_seguranca or _REGRA_DA_CATEGORIA[c.categoria_risco]]
        if t["tipo"] == "emergencia":
            espera = t.get("enquanto_espera")
            return RespostaEmergencia(
                titulo=t["titulo"], mensagem=t["mensagem"], contatos=[Contato(**x) for x in t["contatos"]],
                enquanto_espera=EnquantoEspera(**espera) if espera else None, aviso_legal=AVISO_LEGAL)
        return RespostaBloqueio(categoria_risco=c.categoria_risco, titulo=t["titulo"], mensagem=t["mensagem"],
                                aviso_legal=AVISO_LEGAL)
    if "medicamento_nao_identificado" in c.problemas:
        return _sem_resposta("remedio_nao_identificado")
    if not c.resposta.strip():
        return _sem_resposta("sem_informacao")
    # Sem trecho ou sem resposta da LLM, mas uma bula fala da outra: a interação não pode sumir da tela.
    if ("sem_contexto" in c.problemas or _llm_nao_achou(c.resposta)) and not c.interacoes:
        return _sem_resposta("sem_informacao")

    frase, explicacao = separar_frase_resposta(c.resposta)
    trechos = [Trecho(numero=i, medicamento=nome_de_exibicao(t["medicamento"]), secao=numero_da_secao(t["secao"]))
               for i, t in enumerate(c.trechos, 1)]
    versoes: dict[str, str | None] = {}
    for t in c.trechos:
        versoes[t["medicamento"]] = versoes.get(t["medicamento"]) or t.get("versao_bula")
    bulas = [BulaUsada(medicamento=nome_de_exibicao(m), versao=formatar_versao(v)) for m, v in versoes.items()]
    da_pergunta = c.medicamentos_da_pergunta
    return RespostaNormal(
        frase_resposta=frase,
        explicacao=explicacao,
        avisos=list(c.avisos),
        medicamentos=[nome_de_exibicao(m) for m in da_pergunta],
        considerados_da_lista=[nome_de_exibicao(m) for m in c.medicamentos if m not in da_pergunta],
        interacoes=_interacoes(c),
        trechos=trechos,
        bulas=bulas,
        passos=_passos(c, trechos, bulas),
        aviso_legal=AVISO_LEGAL,
        trace=_trace(c) if debug else None,
    )


def formatar_versao(versao_bula: str | None) -> str | None:
    """"2025-03-01" (data de aprovação da bula, em ISO) -> "03/2025", como o selo de fonte mostra."""
    if not versao_bula:
        return None
    ano, mes, _ = versao_bula.split("-")
    return f"{mes}/{ano}"


def montar_ficha(remedio_id: str, chunks: list[dict]) -> Ficha | None:
    """A ficha: a página do remédio da #22 (uma bula só, seções na ordem da RDC 47/2009, sem repetir a
    sobreposição dos chunks) no formato do contrato, com a data da versão da bula."""
    pagina = montar_pagina(chunks, remedio_id)
    if pagina is None:
        return None
    secoes = [SecaoDaFicha(numero=s["numero"], pergunta=PERGUNTAS_DAS_SECOES[s["numero"] - 1], texto=s["texto"])
              for s in pagina["secoes"]]
    return Ficha(medicamento=nome_de_exibicao(pagina["medicamento"]),
                 versao=formatar_versao(pagina["procedencia"]["versao_bula"]), secoes=secoes)


# ---------------- foto da caixa e voz: só a leitura, para a pessoa confirmar (#24) ----------------

class LeituraDaCaixa(Modelo):
    """O que o sistema leu na foto. O app pergunta "É esse o remédio?" antes de mandar a pergunta:
    nada é respondido aqui (defesa contra o risco R3, identificar o remédio errado)."""
    medicamento: RemedioDaBase | None          # o mais provável; None se não deu para ler
    candidatos: list[RemedioDaBase]            # outros nomes encontrados na foto, se houver
    concentracoes: list[str]                   # ex.: ["50mg"], para a pessoa conferir com a caixa
    fora_da_base: bool = False                 # leu texto na caixa, mas o remédio não está na base (#66)
    mensagem: str


class Transcricao(Modelo):
    """O que o sistema entendeu do áudio. O app mostra "Entendi: ... Está certo?" antes de perguntar."""
    texto: str
    duracao_s: float


def montar_leitura(r: dict) -> LeituraDaCaixa:
    remedios = [RemedioDaBase(id=m.replace(" ", "_"), nome=nome_de_exibicao(m)) for m in r["medicamentos"]]
    return LeituraDaCaixa(medicamento=remedios[0] if remedios else None, candidatos=remedios[1:],
                          concentracoes=r["concentracoes"], fora_da_base=r.get("fora_da_base", False),
                          mensagem=r["mensagem"])
