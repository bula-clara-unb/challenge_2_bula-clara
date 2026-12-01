"""Agente Simplificador — o único que usa o LLM. Redige a resposta simples a partir dos trechos e das
interações já verificadas, sempre citando os trechos."""
import re

from ..conhecimento import APELIDOS
from ..prompts import prompt_rag
from ..secoes import normalizar
from .base import Agente, Consulta

MAX_TOKENS_RESPOSTA = 220   # 4 frases curtas cabem com folga; menos texto = menos chance de sair do contexto


def notas_de_nomes(pergunta: str, medicamentos: list[str]) -> str:
    """Quando a pessoa usa um nome comercial ("novalgina"), avisa o modelo de que é o mesmo remédio da bula
    ("dipirona"). Sem isso, o modelo dizia que Novalgina era "parecida" com dipirona (#12)."""
    t = normalizar(pergunta)
    notas = []
    for apelido, med in APELIDOS.items():
        if med in medicamentos and re.search(rf"\b{re.escape(normalizar(apelido))}\b", t):
            notas.append(f"{apelido.title()} é o mesmo remédio que {med}: use a bula de {med}.")
    return "\n".join(dict.fromkeys(notas))


class AgenteSimplificador(Agente):
    nome = "simplificador"

    def __init__(self, llm):
        self.llm = llm

    def executar(self, c: Consulta):
        if c.bloqueada or not c.trechos:
            return {"llm": "não chamado"}
        extra = "\n".join(
            f"- A bula de {i['bula_de'].title()} cita {i['menciona'].title()}: \"{i['evidencia']}\""
            for i in c.interacoes
        )
        msgs = prompt_rag(c.pergunta, c.trechos, extra, notas_de_nomes(c.pergunta, c.medicamentos))
        c.resposta = self.llm.gerar(msgs, max_tokens=MAX_TOKENS_RESPOSTA)
        return {"llm": self.llm.nome, "tamanho_resposta": len(c.resposta)}
