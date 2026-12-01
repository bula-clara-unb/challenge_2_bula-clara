"""Contrato da API com o app (docs/app-web.md, seção Contrato).

Os mesmos campos estão em frontend/apps/web/src/dados/contrato.ts (zod). As respostas gravadas em
frontend/apps/web/e2e/cenarios/ passam pelos dois lados: se um mudar sem o outro, o CI quebra.
"""
import re
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Saude(Modelo):
    ok: bool
    llm: str
    dados_de_exemplo: bool
    aviso_legal: str


class PerguntaEnviada(Modelo):
    pergunta: str = Field(min_length=1, max_length=500)
    medicamentos_em_uso: list[Annotated[str, Field(min_length=1, max_length=80)]] = Field(
        default_factory=list, max_length=20)


class Contato(Modelo):
    numero: str
    nome: str
    detalhe: str | None = None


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

# Fim de frase: ponto, exclamação ou interrogação que não está entre dígitos ("2.5 mg"), seguido das
# citações [n] que acompanham a frase e de um espaço (ou do fim do texto).
_FIM_DE_FRASE = re.compile(r"[.!?](?!\d)(?:\s*\[\d+\])*(?=\s|$)")


def separar_frase_resposta(texto: str) -> tuple[str, str]:
    """Primeira frase (a frase-resposta) e o resto (a explicação). O resto pode ser vazio."""
    texto = " ".join(texto.split())
    m = _FIM_DE_FRASE.search(texto)
    if not m:
        return texto, ""
    return texto[:m.end()].strip(), texto[m.end():].strip()


def juntar_partes(partes: list[str]) -> str:
    """Junta os chunks de uma seção. A ingestão repete até 150 caracteres entre um chunk e o próximo
    (SOBREPOSICAO): quando o começo do próximo aparece no fim do texto, ele continua de lá."""
    texto = ""
    for parte in partes:
        if not texto:
            texto = parte
            continue
        cauda = texto[-400:]
        pos = cauda.find(parte[:40])
        if len(parte) >= 40 and pos >= 0:
            texto = texto[: len(texto) - len(cauda) + pos] + parte
        else:
            texto = f"{texto}\n\n{parte}"
    return texto


def lista_humana(itens: list[str]) -> str:
    if len(itens) <= 1:
        return "".join(itens)
    return f"{', '.join(itens[:-1])} e {itens[-1]}"


def nome_de_exibicao(medicamento: str) -> str:
    """"losartana" -> "Losartana". Só a primeira letra, para nome composto não virar "Acido Acetil..."."""
    return medicamento[:1].upper() + medicamento[1:]
