"""Agente Simplificador — o único que usa o LLM. Redige a resposta simples a partir dos trechos e das
interações já verificadas, sempre citando os trechos."""
import re

from ..conhecimento import APELIDOS
from ..prompts import escolher_trechos, prompt_rag
from ..secoes import normalizar
from .base import Agente, Consulta

MAX_TOKENS_RESPOSTA = 220   # 4 frases curtas cabem com folga; menos texto = menos chance de sair do contexto
# Fim de frase, com as citações que vierem logo depois ("... água [1]." ou "... luz. [2]").
_FIM_DE_FRASE = re.compile(r"[.!?](?:\s*\[\d+\])*")


def terminar_em_frase_completa(texto: str) -> str:
    """Se o limite de tokens cortou a resposta no meio de uma frase, ela termina na última frase completa.
    Sem nenhum fim de frase, fica como veio."""
    texto = texto.rstrip()
    fins = list(_FIM_DE_FRASE.finditer(texto))
    if not fins or fins[-1].end() == len(texto):
        return texto
    return texto[: fins[-1].end()]


def notas_de_nomes(pergunta: str, medicamentos: list[str]) -> str:
    """Quando a pessoa usa um nome comercial ("novalgina"), avisa o modelo de que é o mesmo remédio da bula
    ("dipirona"). Sem isso, o modelo dizia que Novalgina era "parecida" com dipirona (#12)."""
    t = normalizar(pergunta)
    notas = []
    for apelido, med in APELIDOS.items():
        ap = normalizar(apelido)
        if ap.startswith(normalizar(med)):   # "dipirona sódica" já diz o nome da bula: nada a avisar
            continue
        if med in medicamentos and re.search(rf"\b{re.escape(ap)}\b", t):
            exibicao = med[:1].upper() + med[1:]   # como o app mostra ("Acido acetilsalicilico")
            notas.append(f"A pessoa escreveu \"{apelido}\", que é o mesmo remédio da bula de {exibicao}.")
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
        # A lista de Fontes sai de c.trechos: fica só com o que vai para o modelo.
        c.trechos = escolher_trechos(c.trechos)
        # O modelo com LoRA foi treinado sem o exemplo (scripts/gerar_dataset_finetune.py): recebe o mesmo formato.
        com_lora = self.llm.nome.endswith("+ LoRA")
        msgs = prompt_rag(c.pergunta, c.trechos, extra, notas_de_nomes(c.pergunta, c.medicamentos),
                          exemplo=not com_lora)
        c.resposta = terminar_em_frase_completa(self.llm.gerar(msgs, max_tokens=MAX_TOKENS_RESPOSTA))
        return {"llm": self.llm.nome, "tamanho_resposta": len(c.resposta)}
