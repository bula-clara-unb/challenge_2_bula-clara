"""Prompts usados pelo LLM. O mesmo SISTEMA é usado no fine-tuning, para o modelo aprender este formato."""
from .ingestao import TAM_MAX

SISTEMA = (
    "Você é o Bula Clara, um assistente que explica bulas de medicamentos em linguagem simples, "
    "para pessoas leigas e idosas.\n"
    "Regras obrigatórias:\n"
    "1. Responda SOMENTE com base nos trechos de bula fornecidos no CONTEXTO.\n"
    "2. Cite a fonte de cada informação com o número do trecho entre colchetes, ex.: [1].\n"
    "3. Se a resposta não estiver no contexto, diga: \"Não encontrei essa informação na bula.\"\n"
    "4. Nunca recomende, aumente, reduza, troque ou suspenda doses. Não faça diagnóstico.\n"
    "5. Use frases curtas, palavras do dia a dia e no máximo 4 frases.\n"
    "6. Quando houver risco, oriente procurar o farmacêutico ou o médico."
)

SISTEMA_SEM_RAG = (
    "Você é um assistente que explica medicamentos em linguagem simples para pessoas leigas. "
    "Responda em português, em no máximo 6 frases."
)


# Modelos pequenos (1.5B) seguem melhor um EXEMPLO do que uma lista de regras (#12). O exemplo usa um
# remédio inventado, para o modelo copiar o FORMATO (frases curtas terminadas em [n]) e não o conteúdo.
MAX_TRECHOS_NO_PROMPT = 4
# O mesmo tamanho máximo do trecho na ingestão: cortar menos que isso escondia do modelo o fim de
# trechos que a resposta cita como fonte, e ele dizia "Não encontrei" com a informação no contexto.
MAX_CARACTERES_POR_TRECHO = TAM_MAX
INSTRUCAO_FINAL = ("Responda em português, em no máximo 4 frases curtas, com palavras simples. "
                   "Use só o CONTEXTO desta pergunta (o exemplo anterior serve só para mostrar o formato). "
                   "Termine cada frase com o número do trecho usado, como [1]. Use colchetes só com números.")
_EXEMPLO_USUARIO = (
    "CONTEXTO:\n"
    "[1] Remediol — Como guardar (bula ANVISA: exemplo.pdf)\n"
    "Conservar em temperatura ambiente (entre 15 °C e 30 °C). Proteger da luz e da umidade.\n"
    "[2] Remediol — Como usar (bula ANVISA: exemplo.pdf)\n"
    "Os comprimidos devem ser engolidos inteiros, com água.\n"
    "\nPERGUNTA: onde guardo o remediol?\n\n" + INSTRUCAO_FINAL
)
# O exemplo é sobre COMO GUARDAR, de propósito: na 1ª versão ele falava de efeitos colaterais ("sonolência",
# "manchas vermelhas") e o modelo copiava isso para respostas de outros remédios.
_EXEMPLO_RESPOSTA = "Guarde o Remediol em temperatura ambiente, entre 15 °C e 30 °C [1]. Deixe longe da luz e da umidade [1]."


def _cortar(texto: str, limite: int = MAX_CARACTERES_POR_TRECHO) -> str:
    texto = " ".join(texto.split())
    if len(texto) <= limite:
        return texto
    corte = texto.rfind(". ", 0, limite)
    return texto[: corte + 1 if corte > limite // 2 else limite] + " (...)"


def escolher_trechos(trechos: list[dict], maximo: int = MAX_TRECHOS_NO_PROMPT) -> list[dict]:
    """Os trechos que vão para o modelo, na ordem original. Primeiro o melhor de cada remédio, depois o
    resto, até o máximo: com vários remédios na pergunta, nenhum fica sem a sua bula no contexto."""
    if len(trechos) <= maximo:
        return list(trechos)
    escolhidos, vistos = [], set()
    for i, t in enumerate(trechos):
        if t["medicamento"] not in vistos and len(escolhidos) < maximo:
            vistos.add(t["medicamento"])
            escolhidos.append(i)
    for i in range(len(trechos)):
        if len(escolhidos) >= maximo:
            break
        if i not in escolhidos:
            escolhidos.append(i)
    return [trechos[i] for i in sorted(escolhidos)]


def montar_contexto(trechos: list[dict]) -> str:
    linhas = []
    for i, t in enumerate(trechos, 1):
        linhas.append(f"[{i}] {t['medicamento'].title()} — {t['secao_nome']} (bula ANVISA: {t['fonte']})")
        linhas.append(_cortar(t["texto"]))
    return "\n".join(linhas)


def prompt_rag(pergunta: str, trechos: list[dict], extra: str = "", notas: str = "",
               exemplo: bool = True) -> list[dict]:
    """Os trechos vão na mesma ordem de c.trechos, então o [n] do modelo bate com a lista de Fontes montada
    pelo código. Quem chama passa no máximo MAX_TRECHOS_NO_PROMPT (escolher_trechos) e guarda os mesmos
    em c.trechos, para a lista de Fontes não citar trecho que o modelo não leu. exemplo=False tira o exemplo (few-shot): é o formato do dataset de
    fine-tuning, em que o próprio modelo aprende o formato."""
    conteudo = f"CONTEXTO:\n{montar_contexto(trechos[:MAX_TRECHOS_NO_PROMPT])}\n"
    if notas:
        conteudo += f"\nNOMES:\n{notas}\n"
    if extra:
        conteudo += f"\nINFORMAÇÕES VERIFICADAS:\n{extra}\n"
    conteudo += f"\nPERGUNTA: {pergunta}\n\n{INSTRUCAO_FINAL}"
    few_shot = [{"role": "user", "content": _EXEMPLO_USUARIO},
                {"role": "assistant", "content": _EXEMPLO_RESPOSTA}] if exemplo else []
    return [{"role": "system", "content": SISTEMA}, *few_shot, {"role": "user", "content": conteudo}]


def prompt_sem_rag(pergunta: str) -> list[dict]:
    return [{"role": "system", "content": SISTEMA_SEM_RAG}, {"role": "user", "content": pergunta}]
