"""#12: o prompt do Simplificador (exemplo few-shot, trechos cortados e aviso de nome comercial)."""
from bula_clara.agentes.simplificador import notas_de_nomes
from bula_clara.prompts import MAX_TRECHOS_NO_PROMPT, prompt_rag


def _trecho(i, texto="Texto da bula. " * 10):
    return {"medicamento": "dipirona", "secao_nome": "Para que serve", "fonte": "dipirona.pdf", "texto": texto, "id": i}


def test_nome_comercial_vira_observacao():
    assert notas_de_nomes("pra que serve novalgina", ["dipirona"]) == \
        'A pessoa escreveu "novalgina", que é o mesmo remédio da bula de Dipirona.'
    assert notas_de_nomes("pra que serve a dipirona", ["dipirona"]) == ""
    assert notas_de_nomes("pra que serve novalgina", ["losartana"]) == ""   # só se o remédio foi identificado


def test_prompt_tem_exemplo_e_limita_os_trechos():
    msgs = prompt_rag("pra que serve?", [_trecho(i) for i in range(8)], notas="Novalgina é dipirona.")
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user"]
    final = msgs[-1]["content"]
    assert f"[{MAX_TRECHOS_NO_PROMPT}]" in final and f"[{MAX_TRECHOS_NO_PROMPT + 1}]" not in final
    assert "NOMES:\nNovalgina é dipirona." in final
    assert final.rstrip().endswith("só com números.")


def test_trecho_longo_e_cortado_em_fim_de_frase():
    msgs = prompt_rag("?", [_trecho(0, "Frase curta. " * 200)])
    trecho = msgs[-1]["content"].split("\n")[2]
    assert len(trecho) < 1250 and trecho.endswith("(...)")   # TAM_MAX da ingestão (1200) + " (...)"


def test_dataset_de_treino_sem_exemplo():
    assert [m["role"] for m in prompt_rag("?", [_trecho(0)], exemplo=False)] == ["system", "user"]


# ---- ajustes da revisão do #56 ----
from bula_clara.agentes.base import Consulta  # noqa: E402
from bula_clara.agentes.simplificador import AgenteSimplificador, terminar_em_frase_completa  # noqa: E402
from bula_clara.ingestao import TAM_MAX  # noqa: E402
from bula_clara.prompts import escolher_trechos  # noqa: E402


def _de(med, i):
    return {"medicamento": med, "secao_nome": "Para que serve", "fonte": f"{med}.pdf", "texto": "Texto.", "id": i}


def test_trecho_do_tamanho_maximo_da_ingestao_vai_inteiro():
    texto = ("Frase da bula com informação. " * 40)[: TAM_MAX - 10]
    msgs = prompt_rag("?", [_trecho(0, texto)])
    assert "(...)" not in msgs[-1]["content"]


def test_com_mais_trechos_que_o_limite_cada_remedio_fica_com_pelo_menos_um():
    trechos = [_de("losartana", 0), _de("losartana", 1), _de("losartana", 2), _de("ibuprofeno", 3), _de("varfarina", 4)]
    escolhidos = escolher_trechos(trechos)
    assert len(escolhidos) == MAX_TRECHOS_NO_PROMPT
    assert {t["medicamento"] for t in escolhidos} == {"losartana", "ibuprofeno", "varfarina"}
    assert [t["id"] for t in escolhidos] == sorted(t["id"] for t in escolhidos)   # ordem original


class _LLMQueGuarda:
    nome = "mock"

    def __init__(self, resposta="Resposta [1]."):
        self.msgs, self.resposta = None, resposta

    def gerar(self, msgs, max_tokens=None):
        self.msgs = msgs
        return self.resposta


def test_fontes_sao_so_os_trechos_que_o_modelo_leu():
    c = Consulta(pergunta="?")
    c.medicamentos = ["losartana", "ibuprofeno"]
    c.trechos = [_de("losartana", i) for i in range(6)]
    AgenteSimplificador(_LLMQueGuarda())(c)
    assert len(c.trechos) == MAX_TRECHOS_NO_PROMPT


def test_modelo_com_lora_recebe_o_prompt_do_treino_sem_exemplo():
    llm = _LLMQueGuarda()
    llm.nome = "Qwen/Qwen2.5-1.5B-Instruct + LoRA"
    c = Consulta(pergunta="?")
    c.trechos = [_de("dipirona", 0)]
    AgenteSimplificador(llm)(c)
    assert [m["role"] for m in llm.msgs] == ["system", "user"]


def test_resposta_cortada_pelo_limite_termina_na_ultima_frase_completa():
    assert terminar_em_frase_completa("Tome com água [1]. Se tiver dúvida, converse com o farm") == "Tome com água [1]."
    assert terminar_em_frase_completa("Guarde longe da luz. [2]") == "Guarde longe da luz. [2]"
    assert terminar_em_frase_completa("Sem ponto nenhum") == "Sem ponto nenhum"


def test_nota_de_nome_nao_aparece_para_o_proprio_nome_e_usa_o_nome_de_exibicao():
    assert notas_de_nomes("dipirona sódica serve pra febre?", ["dipirona"]) == ""
    nota = notas_de_nomes("posso tomar aas?", ["acido acetilsalicilico"])
    assert "Acido acetilsalicilico" in nota and "a acido" not in nota
