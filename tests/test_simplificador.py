"""#12: o prompt do Simplificador (exemplo few-shot, trechos cortados e aviso de nome comercial)."""
from bula_clara.agentes.simplificador import notas_de_nomes
from bula_clara.prompts import MAX_TRECHOS_NO_PROMPT, prompt_rag


def _trecho(i, texto="Texto da bula. " * 10):
    return {"medicamento": "dipirona", "secao_nome": "Para que serve", "fonte": "dipirona.pdf", "texto": texto, "id": i}


def test_nome_comercial_vira_observacao():
    assert notas_de_nomes("pra que serve novalgina", ["dipirona"]) == \
        "Novalgina é o mesmo remédio que dipirona: use a bula de dipirona."
    assert notas_de_nomes("pra que serve a dipirona", ["dipirona"]) == ""
    assert notas_de_nomes("pra que serve novalgina", ["losartana"]) == ""   # só se o remédio foi identificado


def test_prompt_tem_exemplo_e_limita_os_trechos():
    msgs = prompt_rag("pra que serve?", [_trecho(i) for i in range(8)], notas="Novalgina é dipirona.")
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user"]
    final = msgs[-1]["content"]
    assert f"[{MAX_TRECHOS_NO_PROMPT}]" in final and f"[{MAX_TRECHOS_NO_PROMPT + 1}]" not in final
    assert "OBSERVAÇÃO:\nNovalgina é dipirona." in final
    assert final.rstrip().endswith("como [1].")


def test_trecho_longo_e_cortado_em_fim_de_frase():
    msgs = prompt_rag("?", [_trecho(0, "Frase curta. " * 200)])
    trecho = msgs[-1]["content"].split("\n")[2]
    assert len(trecho) < 1000 and trecho.endswith("(...)")


def test_dataset_de_treino_sem_exemplo():
    assert [m["role"] for m in prompt_rag("?", [_trecho(0)], exemplo=False)] == ["system", "user"]
