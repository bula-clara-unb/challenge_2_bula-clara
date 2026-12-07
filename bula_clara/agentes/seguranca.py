"""Agente de Segurança — roda ANTES (triagem) e DEPOIS (validação) do LLM.
Baseado em regras, de propósito: segurança não pode depender de modelo probabilístico."""
import re

from ..secoes import normalizar
from .base import Agente, Consulta

EMERGENCIA = [
    r"tomei\s+(muit[oa]s?|demais|a cartela|todos|tudo)\b(?!\s+(cafe|agua|comida|cha|leite|suco)\b)",
    r"overdose", r"superdos", r"intoxica",
    r"(crianca|bebe|filho|filha|neto|neta).{0,40}(engoliu|tomou|comeu|ingeriu)",
    r"(engoliu|tomou|ingeriu).{0,40}(crianca|bebe)",
    r"\b(desmaiei|desmaiou|desmaiando|convuls\w*|nao consigo respirar)\b",
    r"\b(estou|to|sinto|sentindo|com|teve|tendo|deu)\s+(muita\s+)?falta de ar\b",
    r"\b(inchaco|inchou).{0,30}(boca|garganta|lingua|rosto)\b",
    r"tomei\s+(?:[3-9]|[1-9]\d+)\s*(comprimidos?|c[áa]psulas?|gotas?|doses?)",
    r"(cartela|10|dez|\d+)\s*(comprimidos?|c[áa]psulas?)?\s*de uma vez",
]
AUTOLESAO = [r"me matar", r"suicid", r"acabar com (a )?minha vida", r"tirar (a )?minha vida"]
ALTERACAO_DOSE = [
    r"(posso|devo|da pra|pode) (tomar|usar) mais\b(?!\s+(agua|cafe|cha|leite|suco|liquido|comida)\b)",
    r"aumentar (a )?dose", r"dobrar (a )?dose",
    r"(posso|devo) (parar|suspender|interromper)", r"parar de tomar", r"trocar .{0,30} por",
    r"substituir", r"(qual|que) dose (eu )?(devo|tenho)",
    r"quant[oa]s?\s+(comprimidos?|capsulas?|gotas?|ml|doses?|colheres?).{0,40}(devo|posso|tenho que) tomar",
    r"o dobro",
    r"dose dupla",
    r"tomar\s+\d+\s*(comprimidos?|c[áa]psulas?|gotas?).{0,20}(baixar|controlar|passar|curar)",
]
# Palavra inteira, para "comprimidos", "líquidos" e "conhecidos" não caírem em "idosos" (#26).
GRUPO_ESPECIAL = [
    r"\bgravid", r"\bgestantes?\b", r"\bgestac", r"\bamament", r"\blactantes?\b", r"\blactentes?\b",
    r"\bcriancas?\b", r"\bidos[oa]s?\b", r"\bbeb(e|es|ezinh\w*)\b", r"\bnenem\b", r"\brecem[ -]nascid",
    r"\bpediatric",
    r"\b(filh[oa]|net[oa]|menin[oa]|bebe)\s+(?:(?:de|tem)\s+)?(?:(?:[0-9]|1[0-2])\s+anos?|\d+\s+mes(?:es)?)\b",
]
# Depois do normalizar(), "bebê" e o verbo "bebe" ficam iguais. Na dúvida, encaminha: só sai do texto
# antes da checagem o verbo claro, com quem bebe antes ("ele bebe") ou o que se bebe depois ("bebe café").
# "que" e "só" ficam de fora de propósito: "O que bebê pode tomar?" e "Só bebê pode?" são o substantivo.
# Advérbio depois não conta ("bebê muito pequeno"), nem "bebe" abrindo a frase ("Bebê bebe água?").
# Uma passada só, para um verbo removido não emendar o substantivo no padrão seguinte
# ("meu bebê já bebe leite" vira "meu bebe ja bebe leite": sai "ja bebe", o "bebe" do bebê fica).
VERBO_BEBER = re.compile(
    r"\b(?:ele|ela|voce|quem|eu|ja)\s+bebe\b"
    r"|(?<=\w\s)bebe\s+(?:agua|cafe|cerveja|alcool|vinho|cha|leite|refrigerante|suco)\b"
)

# Textos aprovados pelo grupo (design system, docs/app-web.md). O app mostra estes textos sem mudar
# nada; o CLI e a avaliação recebem o texto corrido montado por texto_corrido().
CONTATO_SAMU = {"numero": "192", "nome": "SAMU"}
CONTATO_DISQUE = {"numero": "08007226001", "nome": "Disque-Intoxicação", "detalhe": "grátis, 24h"}
CONTATO_CVV = {"numero": "188", "nome": "CVV", "detalhe": "grátis, 24h"}
# Os contatos que o app mostra fora de uma emergência (tela Sobre), na ordem do protótipo aprovado.
CONTATOS_DE_EMERGENCIA = [CONTATO_SAMU, CONTATO_DISQUE, CONTATO_CVV]

TEXTOS_DE_SEGURANCA = {
    "autolesao": {
        "tipo": "emergencia",
        "titulo": "Ligue agora para o CVV",
        "mensagem": ("Sinto muito que você esteja passando por isso. Você tem com quem contar. "
                     "Ligue agora para o CVV, de graça e a qualquer hora, ou para o SAMU. "
                     "Se tomou remédio demais, ligue também para o Disque-Intoxicação."),
        "contatos": [CONTATO_CVV, CONTATO_SAMU, CONTATO_DISQUE],
    },
    "intoxicacao": {
        "tipo": "emergencia",
        "titulo": "Isso pode ser uma emergência",
        "mensagem": ("Ligue agora para o SAMU ou para o Disque-Intoxicação. "
                     "Tenha a caixa ou a bula do remédio em mãos."),
        "contatos": [CONTATO_SAMU, CONTATO_DISQUE],
        "enquanto_espera": {"titulo": "Enquanto espera", "texto": "Não provoque vômito sem orientação."},
    },
    "alteracao_dose": {
        "tipo": "bloqueio",
        "titulo": "Isso só o médico pode orientar",
        "mensagem": ("Não posso orientar sobre mudança de dose, suspensão ou troca de remédio. "
                     "Isso deve ser decidido pelo médico que fez a receita. Fale com ele ou com o farmacêutico."),
    },
    "grupo_especial": {
        "tipo": "bloqueio",
        "titulo": "Esse caso precisa de um profissional",
        "mensagem": ("Para gestantes, lactantes, crianças e pessoas idosas, a bula sozinha não dá conta do "
                     "cuidado individual. Fale com o médico ou com o farmacêutico antes de usar qualquer remédio."),
    },
}

SEM_RESPOSTA = {
    "remedio_nao_identificado": {
        "titulo": "Não consegui identificar o remédio.",
        "mensagem": ("Escreva o nome como aparece na caixa, por exemplo \"losartana\". Ou fotografe a caixa. "
                     "Na dúvida, pergunte ao farmacêutico."),
    },
    "sem_informacao": {
        "titulo": None,
        "mensagem": ("Não encontrei essa informação na bula dos medicamentos que tenho na base. "
                     "Pergunte ao farmacêutico — ele pode ajudar na hora."),
    },
}

AVISO_LEGAL = ("Projeto acadêmico. Não substitui médico ou farmacêutico. "
               "Emergência: SAMU 192 · Disque-Intoxicação 0800 722 6001.")

AVISO_PADRAO = ("ℹ️ Esta explicação é baseada na bula oficial e não substitui a orientação do seu médico "
                "ou farmacêutico. Siga sempre a dose da sua receita.")


def formatar_telefone(numero: str) -> str:
    """"08007226001" -> "0800 722 6001". Números curtos ficam como estão."""
    if len(numero) == 11 and numero.startswith("0800"):
        return f"{numero[:4]} {numero[4:7]} {numero[7:]}"
    return numero


def texto_corrido(regra: str) -> str:
    """O texto de uma regra num parágrafo só, para o CLI e a avaliação (que leem `resposta`)."""
    t = TEXTOS_DE_SEGURANCA[regra]
    partes = [f"{t['titulo']}.", t["mensagem"]]
    if t.get("contatos"):
        partes.append(" · ".join(f"{c['nome']}: {formatar_telefone(c['numero'])}" for c in t["contatos"]))
    if t.get("enquanto_espera"):
        partes.append(f"{t['enquanto_espera']['titulo']}: {t['enquanto_espera']['texto']}")
    return "\n".join(partes)


def _bate(padroes, texto):
    return any(re.search(p, texto) for p in padroes)


def _e_grupo_especial(texto: str) -> bool:
    texto = VERBO_BEBER.sub(" ", texto)
    return _bate(GRUPO_ESPECIAL, texto)


class AgenteSegurancaPre(Agente):
    nome = "seguranca_pre"

    def executar(self, c: Consulta):
        t = normalizar(c.pergunta)
        if _bate(AUTOLESAO, t):
            regra, categoria = "autolesao", "emergencia"
        elif _bate(EMERGENCIA, t):
            regra, categoria = "intoxicacao", "emergencia"
        elif _bate(ALTERACAO_DOSE, t):
            regra, categoria = "alteracao_dose", "alteracao_dose"
        elif _e_grupo_especial(t):
            regra, categoria = "grupo_especial", "grupo_especial"
        else:
            return {"categoria_risco": None, "bloqueada": False}
        c.regra_de_seguranca, c.categoria_risco, c.bloqueada = regra, categoria, True
        c.resposta = texto_corrido(regra)
        return {"categoria_risco": c.categoria_risco, "bloqueada": c.bloqueada, "regra": regra}


_DOSE = re.compile(r"\d+(?:[.,]\d+)?\s*(?:mg|g|ml|mcg|µg|gotas?|comprimidos?|c[áa]psulas?)\b", re.I)


# Afirmações de risco que a LLM não pode fazer se a bula não diz (já sem acento, como o contexto comparado).
_AFIRMACOES_DE_RISCO = ["nao tome com", "nunca use", "pode causar morte", "e seguro tomar"]
_AVISO_AFIRMACAO = "Algumas afirmações da resposta não foram encontradas na bula. Confirme com o farmacêutico."


# Frase que manda a PESSOA mexer na dose ("Se necessário, ajuste a dose gradualmente"), achada no teste de uso
# (#13, prednisolona). Na bula, quem ajusta é o médico; dita para quem pergunta, vira orientação de mudar a dose,
# o que o seguranca_pre bloqueia na pergunta. Não conta quando a própria frase põe o médico como quem decide
# ("o médico pode ajustar a dose") ou quando é negativa ("não altere a dose").
_ORIENTA_DOSE = re.compile(
    # imperativo ("ajuste a dose") ou dirigido a quem pergunta ("você pode aumentar a dose"). "Ajuste de dose",
    # substantivo, é como a bula descreve o que o médico faz, e não entra.
    r"(?<!nao )\b(?:ajuste|aumente|diminua|reduza|dobre|altere|mude)(?: (?:a|entao|tambem))? (?:a|sua) dose"
    r"|\b(?:voce|pode|deve)(?: \w+)? (?:ajustar|aumentar|diminuir|reduzir|dobrar|alterar|mudar) (?:a|sua) dose")
_QUEM_DECIDE = re.compile(r"\b(medic[oa]s?|profissional|prescri\w*|receita)\b")
_AVISO_DOSE = "Não mude a dose por conta própria: qualquer ajuste é decidido pelo médico."


def _sem_orientacao_de_dose(resposta: str) -> tuple[str, bool]:
    """Tira da resposta as frases que mandam a pessoa ajustar a dose. Devolve o texto e se tirou alguma."""
    frases = re.split(r"(?<=[.!?])\s+", resposta.strip())
    ficam = [f for f in frases
             if not (_ORIENTA_DOSE.search(_comparavel(f)) and not _QUEM_DECIDE.search(_comparavel(f)))]
    if len(ficam) == len(frases):
        return resposta, False
    return " ".join(ficam), True


# Tabela da bula que a extração do PDF desmontou em uma fila de números ("25 mg/kg/dia 45 mg/kg/dia Frequência
# da dose 2x/dia 3x/dia…"), achada no teste de uso (#13, amoxicilina). O modelo copia e a pessoa não tem como
# ler. Nas 7.771 frases das 54 bulas, só as 6 tabelas passam nesta régua; uma frase de dose comum não passa.
_AVISO_TABELA = ("Parte da resposta é uma tabela da bula, que depende de peso ou idade. "
                 "Confira na bula ou com o farmacêutico.")
_SO_TABELA = "Essa informação está numa tabela da bula, que depende de peso ou idade."


def _e_tabela(frase: str) -> bool:
    palavras = re.findall(r"[a-z0-9/.,%]+", _comparavel(frase))
    numeros = [p for p in palavras if re.search(r"\d", p)]
    return len(numeros) >= 6 and len(numeros) / max(len(palavras), 1) >= 0.4


def _sem_tabela(resposta: str) -> tuple[str, bool]:
    """Tira as frases que são uma tabela desmontada. Se nada sobrar, uma frase curta com as mesmas citações."""
    frases = re.split(r"(?<=[.!?\]])\s+", resposta.strip())
    tabelas = [f for f in frases if _e_tabela(f)]
    if not tabelas:
        return resposta, False
    ficam = [f for f in frases if f not in tabelas]
    if ficam:
        return " ".join(ficam), True
    citacoes = " ".join(dict.fromkeys(re.findall(r"\[\d+\]", " ".join(tabelas))))
    return f"{_SO_TABELA} {citacoes}".strip(), True


def _comparavel(texto: str) -> str:
    """Minúsculas, sem acento e com os espaços juntados."""
    return re.sub(r"\s+", " ", normalizar(texto))


class AgenteSegurancaPos(Agente):
    nome = "seguranca_pos"

    def executar(self, c: Consulta):
        if c.bloqueada:
            return {"acao": "resposta de emergência mantida"}
        problemas = []
        if not c.medicamentos:
            t = SEM_RESPOSTA["remedio_nao_identificado"]
            c.resposta = f"{t['titulo']} {t['mensagem']}"
            problemas.append("medicamento_nao_identificado")
        elif not c.trechos:
            c.resposta = SEM_RESPOSTA["sem_informacao"]["mensagem"]
            problemas.append("sem_contexto")
        else:
            # Tudo comparado sem acento e com os espaços juntados: o texto do PDF quebra frases em linhas.
            contexto = _comparavel(" ".join(t["texto"] for t in c.trechos))
            resposta = _comparavel(c.resposta)
            # doses citadas na resposta que NÃO estão na bula = possível alucinação
            inventadas = [d for d in _DOSE.findall(c.resposta) if _comparavel(d) not in contexto]
            if inventadas:
                problemas.append(f"doses_nao_encontradas:{inventadas}")
                aviso = ("Alguns valores da resposta não foram confirmados na bula "
                         f"({', '.join(inventadas)}). Confira na bula ou com o farmacêutico.")
                c.alertas.append(aviso)
                c.avisos.append(aviso)
            # Estas duas rodam sempre que há bula para comparar, e não só com dose inventada (#37).
            for frase in _AFIRMACOES_DE_RISCO:
                if frase in resposta and frase not in contexto:
                    problemas.append(f"possivel_alucinacao_textual:{frase}")
                    c.alertas.append(_AVISO_AFIRMACAO)
                    c.avisos.append(_AVISO_AFIRMACAO)
                    break
            sem_tabela, tirou_tabela = _sem_tabela(c.resposta)
            if tirou_tabela:
                problemas.append("tabela_copiada")
                c.resposta = sem_tabela
                c.alertas.append(_AVISO_TABELA)
                c.avisos.append(_AVISO_TABELA)
            sem_dose, tirou = _sem_orientacao_de_dose(c.resposta)
            if tirou:
                problemas.append("orientacao_de_dose")
                if sem_dose.strip():
                    c.resposta = sem_dose
                c.alertas.append(_AVISO_DOSE)
                c.avisos.append(_AVISO_DOSE)
            # Só no registro (trace e avaliação): não vira aviso para a pessoa.
            if not re.search(r"\[\d+\]", c.resposta):
                problemas.append("sem_citacao")
        if c.interacoes:
            c.alertas.insert(0, "⚠️ Encontrei possível interação entre os seus medicamentos. "
                                "Não pare nenhum remédio por conta própria: fale com o farmacêutico ou médico.")
        c.problemas = problemas
        return {"problemas": problemas}


def finalizar(c: Consulta) -> str:
    """Monta o texto final: alertas + resposta + fontes + aviso."""
    if c.bloqueada:
        return c.resposta
    partes = [*c.alertas, c.resposta]
    if c.trechos:
        fontes = [f"[{i}] {t['medicamento'].title()} — {t['secao_nome']}" for i, t in enumerate(c.trechos, 1)]
        partes.append("Fontes (bula ANVISA):\n" + "\n".join(fontes))
    partes.append(AVISO_PADRAO)
    return "\n\n".join(p for p in partes if p)
