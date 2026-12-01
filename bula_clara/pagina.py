"""Página do remédio: as 9 seções da bula do paciente, na ordem da RDC 47/2009, montadas a partir dos chunks."""
from .conhecimento import APELIDOS
from .procedencia import CAMPOS as CAMPOS_PROCEDENCIA
from .secoes import NOME_SECAO, ORDEM, PERGUNTA_SECAO, normalizar

MIN_SOBREPOSICAO = 20   # abaixo disso, coincidência no fim/começo não é tratada como sobreposição


def juntar_partes(partes: list[str]) -> str:
    """Junta os pedaços de uma seção sem repetir a sobreposição que `ingestao.quebrar` deixa entre eles."""
    texto = ""
    for parte in partes:
        if not texto:
            texto = parte
            continue
        k = next((k for k in range(min(len(texto), len(parte)), MIN_SOBREPOSICAO - 1, -1)
                  if texto.endswith(parte[:k])), 0)
        texto = texto + parte[k:] if k else f"{texto}\n{parte}"
    return texto


def _chave(nome: str) -> str:
    return " ".join(normalizar(nome).replace("_", " ").replace("-", " ").split())


def resolver_nome(nome: str, disponiveis: set[str]) -> str | None:
    """Nome da URL -> medicamento da base. Aceita acento/caixa/`_` e nomes comerciais conhecidos."""
    por_chave = {_chave(m): m for m in disponiveis}
    chave = _chave(nome)
    if chave in por_chave:
        return por_chave[chave]
    apelido = APELIDOS.get(chave)
    return por_chave.get(_chave(apelido)) if apelido else None


def montar_pagina(chunks: list[dict], nome: str) -> dict | None:
    med = resolver_nome(nome, {c["medicamento"] for c in chunks})
    if med is None:
        return None
    do_med = [c for c in chunks if c["medicamento"] == med]
    # duas bulas da mesma substância (dipirona.pdf e dipirona__EMS.pdf) não podem virar uma página misturada:
    # vale a primeira em ordem alfabética, como no pipeline (que põe a outra em quarentena)
    fonte = min(c.get("fonte") or "" for c in do_med)
    do_med = [c for c in do_med if (c.get("fonte") or "") == fonte]
    por_secao: dict[str, list[dict]] = {}
    for c in do_med:
        por_secao.setdefault(c["secao"], []).append(c)

    secoes = []
    for sid in sorted(por_secao, key=ORDEM.__getitem__):
        partes = sorted(por_secao[sid], key=lambda c: int(c["id"].rsplit("::", 1)[1]))
        secoes.append({
            "id": sid,
            "numero": ORDEM[sid] + 1,
            "nome": NOME_SECAO[sid],
            "pergunta": PERGUNTA_SECAO[sid],
            "texto": juntar_partes([c["texto"] for c in partes]),
        })

    ref = do_med[0]
    return {
        "medicamento": med,
        "procedencia": {"arquivo": ref.get("fonte"), **{k: ref.get(k) for k in CAMPOS_PROCEDENCIA}},
        "secoes": secoes,
        "secoes_faltando": [sid for sid in NOME_SECAO if sid not in por_secao],
    }
