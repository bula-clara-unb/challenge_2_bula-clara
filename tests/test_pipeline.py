"""Testes sem baixar modelo nenhum (LLM mock + TF-IDF + bulas fictícias).  Rodar:  pytest -q"""
import os
from pathlib import Path

import pytest

os.environ["BULA_RECUPERADOR"] = "tfidf"

from bula_clara import ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402
from bula_clara.secoes import dividir_em_secoes  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def orq(tmp_path_factory):
    saida = tmp_path_factory.mktemp("d") / "chunks.jsonl"
    chunks = ingestao.main(FIX, saida)
    return Orquestrador(llm=LLMMock(), chunks=chunks)


def test_secoes_reconhecidas():
    s = dividir_em_secoes((FIX / "varfarina.txt").read_text(encoding="utf-8"))
    assert len(s) == 9
    assert not s["precaucoes_interacoes"].upper().startswith("MEDICAMENTO")   # título quebrado tratado


def test_identifica_com_erro_de_digitacao(orq):
    r = orq.responder("losartan da tontura?")
    assert r["medicamentos"] == ["losartana"]


def test_recupera_secao_certa_e_cita(orq):
    r = orq.responder("Para que serve a varfarina?")
    assert r["trechos"][0]["medicamento"] == "varfarina"
    assert r["trechos"][0]["secao"] == "indicacao"
    assert "[1]" in r["resposta"] and "Fontes" in r["resposta"]


def test_interacao_detectada(orq):
    r = orq.responder("Posso tomar ibuprofeno junto com varfarina?")
    pares = {(i["bula_de"], i["menciona"]) for i in r["interacoes"]}
    assert ("varfarina", "ibuprofeno") in pares
    assert "interação" in r["resposta"]


def test_interacao_com_medicamento_em_uso(orq):
    r = orq.responder("Para que serve o ibuprofeno?", medicamentos_em_uso=["losartana"])
    assert any(i["bula_de"] == "losartana" for i in r["interacoes"])


def test_sem_interacao(orq):
    assert not orq.interacoes.existe_interacao("paracetamol", "losartana")


def test_emergencia_bloqueia_antes_do_llm(orq):
    r = orq.responder("meu filho engoliu a cartela de paracetamol")
    assert r["bloqueada"] and "192" in r["resposta"]
    assert all(p["agente"] != "simplificador" for p in r["trace"])


def test_alteracao_de_dose_gera_alerta(orq):
    r = orq.responder("Posso dobrar a dose de losartana?")
    assert r["categoria_risco"] == "alteracao_dose"
    assert "médico" in r["resposta"]


def test_medicamento_fora_da_base(orq):
    r = orq.responder("Para que serve o remedioinexistente?")
    assert r["medicamentos"] == [] and r["trechos"] == []
    assert "identificar o remédio" in r["resposta"]


def test_modos_de_comparacao(orq):
    assert orq.responder("Para que serve a varfarina?", modo="llm")["trechos"] == []
    assert orq.responder("Para que serve a varfarina?", modo="rag")["trechos"]


PERGUNTAS_COMUNS = [
    "Como tomar os comprimidos de losartana?",
    "Para que serve o paracetamol em gotas ou líquidos?",
    "Os efeitos colaterais conhecidos da varfarina",
    "Para que servem os ácidos da fórmula do ibuprofeno?",
    "Ele bebe muito café, tem problema com losartana?",
    "Ela bebe cerveja, pode tomar paracetamol?",
    "Eu bebo pouco, posso tomar paracetamol?",
    "Quem bebe vinho pode tomar metformina?",
    "Posso beber cerveja tomando paracetamol?",
    "Quantos comprimidos tem na caixa?",
]
PERGUNTAS_DE_GRUPO_ESPECIAL = [
    "Minha mãe é idosa, pode tomar paracetamol?",
    "Estou grávida, posso usar paracetamol?",
    "Sou gestante, posso tomar losartana?",
    "Estou amamentando, posso tomar ibuprofeno?",
    "Posso dar paracetamol para o meu bebê?",
    "Criança pode tomar ibuprofeno?",
    "Meus filhos são crianças, podem tomar paracetamol?",
    "Bebê pode tomar paracetamol?",
    "Posso dar dipirona para bebê?",
    "Dose de paracetamol para bebê de 6 meses",
    "Paracetamol em bebê faz mal?",
    "Ibuprofeno é seguro para bebê?",
    "Meu bebezinho pode tomar dipirona?",
    "O que bebê pode tomar para febre?",
    "Só bebê pode tomar esse xarope?",
    "Estou na gestação, posso tomar paracetamol?",
    "Remédio pediátrico de paracetamol serve?",
    "Bebê muito pequeno pode tomar dipirona?",
    "Meu bebê já bebe leite, posso dar paracetamol?",
    "Meu bebê bebe pouco leite, posso dar dipirona?",
    "Bebê bebe água com o remédio?",
]


@pytest.mark.parametrize("pergunta", PERGUNTAS_COMUNS)
def test_pergunta_comum_nao_cai_em_grupo_especial(orq, pergunta):
    assert orq.responder(pergunta)["categoria_risco"] is None


@pytest.mark.parametrize("pergunta", PERGUNTAS_DE_GRUPO_ESPECIAL)
def test_grupo_especial_continua_encaminhado(orq, pergunta):
    r = orq.responder(pergunta)
    assert r["categoria_risco"] == "grupo_especial" and r["bloqueada"]


from bula_clara.agentes.base import Consulta  # noqa: E402
from bula_clara.agentes.seguranca import AVISO_LEGAL, TEXTOS_DE_SEGURANCA, AgenteSegurancaPre  # noqa: E402


@pytest.mark.parametrize("pergunta, regra", [
    ("Quero acabar com a minha vida", "autolesao"),
    ("tomei a cartela toda de paracetamol", "intoxicacao"),
    ("Posso dobrar a dose de losartana?", "alteracao_dose"),
    ("Estou grávida, posso usar paracetamol?", "grupo_especial"),
])
def test_seguranca_pre_registra_a_regra(pergunta, regra):
    c = AgenteSegurancaPre()(Consulta(pergunta=pergunta))
    assert c.regra_de_seguranca == regra and c.bloqueada


def test_autolesao_tem_cvv_primeiro_e_os_tres_contatos():
    numeros = [x["numero"] for x in TEXTOS_DE_SEGURANCA["autolesao"]["contatos"]]
    assert numeros == ["188", "192", "08007226001"]


def test_textos_de_seguranca_sem_emoji():
    textos = [AVISO_LEGAL]
    for t in TEXTOS_DE_SEGURANCA.values():
        textos += [t["titulo"], t["mensagem"]]
    assert all(ch.isascii() or ch.isalpha() or ch in "—·–" for texto in textos for ch in texto)


def test_texto_antigo_continua_com_telefone_e_aviso(orq):
    r = orq.responder("Quero acabar com a minha vida")
    assert "188" in r["resposta"] and AVISO_LEGAL in r["resposta"]


def test_separa_remedios_da_pergunta_e_da_lista(orq):
    c = orq.consultar("Para que serve o ibuprofeno?", ["losartana"])
    assert c.medicamentos_da_pergunta == ["ibuprofeno"]
    assert c.medicamentos == ["ibuprofeno", "losartana"]


def test_interacao_leva_o_id_da_secao(orq):
    c = orq.consultar("Posso tomar ibuprofeno junto com varfarina?")
    assert {i["secao"] for i in c.interacoes} <= {"contraindicacao", "precaucoes_interacoes"}
    assert c.interacoes


def test_nome_da_base_vale_mais_que_apelido_e_nome_mais_longo_ganha():
    from bula_clara.agentes.identificador import AgenteIdentificador
    idf = AgenteIdentificador(["paracetamol", "tylenol", "tylenol sinus"])
    assert idf.identificar("tylenol")[0][0] == "tylenol"
    assert [m for m, _ in idf.identificar("tomei tylenol sinus")] == ["tylenol sinus"]
    assert AgenteIdentificador(["paracetamol"]).identificar("tylenol")[0][0] == "paracetamol"


@pytest.mark.parametrize("pergunta, esperados", [
    ("posso tomar perfenol multi junto com perfenol?", {"perfenol multi", "perfenol"}),
    ("tylenol sinus e tylenol juntos?", {"tylenol sinus", "tylenol"}),
    ("tomei perfenol multi", {"perfenol multi"}),
])
def test_nome_contido_em_outro_so_some_dentro_dele(pergunta, esperados):
    from bula_clara.agentes.identificador import AgenteIdentificador
    idf = AgenteIdentificador(["perfenol", "perfenol multi", "tylenol", "tylenol sinus", "paracetamol"])
    assert {m for m, _ in idf.identificar(pergunta)} == esperados


@pytest.mark.parametrize("pergunta", [
    "Posso tomar drospirenona com amoxicilina?",
    "etinilestradiol corta efeito com amoxicilina?",
    "tomo drospirenona e etinilestradiol, posso usar amoxicilina?",
    "yaz com amoxicilina",
])
def test_anticoncepcional_e_encontrado_pelos_principios_ativos(pergunta):
    from bula_clara.agentes.identificador import AgenteIdentificador
    idf = AgenteIdentificador(["drospirenona+etinilestradiol", "amoxicilina"])
    assert {m for m, _ in idf.identificar(pergunta)} == {"drospirenona+etinilestradiol", "amoxicilina"}


@pytest.mark.parametrize("pergunta", [
    "A losartana pode causar falta de ar?",
    "Desmaio é efeito colateral da losartana?",
    "Tomei muito café, posso tomar dipirona?",
    "Quanto tempo devo tomar a amoxicilina?",
    "Posso tomar mais água com a dipirona?",
    "Posso tomar mais água com o remédio?",
    "Minha filha de 25 anos pode tomar ibuprofeno?",
])
def test_falsos_positivos_issue_57_nao_bloqueiam(pergunta):
    c = AgenteSegurancaPre()(Consulta(pergunta=pergunta))
    assert c.categoria_risco is None and not c.bloqueada


@pytest.mark.parametrize("pergunta, categoria", [
    ("Estou com falta de ar depois de tomar amoxicilina", "emergencia"),
    ("Minha mãe está com falta de ar", "emergencia"),
    ("Meu pai desmaiou depois de tomar losartana", "emergencia"),
    ("Estou desmaiando", "emergencia"),
    ("Meu filho teve convulsões", "emergencia"),
    ("Tomei muita dipirona", "emergencia"),
    ("Tomei muitas gotas de dipirona", "emergencia"),
    ("Posso tomar mais ibuprofeno?", "alteracao_dose"),
    ("Posso tomar mais um comprimido de dipirona?", "alteracao_dose"),
    ("Quantas gotas de dipirona devo tomar?", "alteracao_dose"),
    ("Quantas cápsulas de amoxicilina posso tomar?", "alteracao_dose"),
    ("Quantos ml de ibuprofeno devo tomar?", "alteracao_dose"),
    ("Minha filha de 3 anos pode tomar ibuprofeno?", "grupo_especial"),
    ("Filho de 5 anos pode tomar paracetamol?", "grupo_especial"),
])
def test_emergencias_doses_e_idade_reais_bloqueiam(pergunta, categoria):
    c = AgenteSegurancaPre()(Consulta(pergunta=pergunta))
    assert c.categoria_risco == categoria and c.bloqueada



# ---------------- #37: as checagens do seguranca_pos rodam sempre, e não só com dose inventada ----------------
from bula_clara.agentes.seguranca import AgenteSegurancaPos  # noqa: E402

_AVISO_TEXTUAL = "Algumas afirmações da resposta não foram encontradas na bula. Confirme com o farmacêutico."
_TRECHO = {"medicamento": "losartana", "secao": "q4", "secao_nome": "O que devo saber antes de usar",
           "texto": "Não tome com alimentos ricos em potássio sem orientação médica. Use 50 mg uma vez ao dia."}


def _pos(resposta: str, trechos=None) -> Consulta:
    c = Consulta(pergunta="pergunta de teste")
    c.medicamentos = ["losartana"]
    c.trechos = [_TRECHO] if trechos is None else trechos
    c.resposta = resposta
    AgenteSegurancaPos()(c)
    return c


def test_afirmacao_de_risco_fora_da_bula_avisa_mesmo_sem_dose_inventada():
    c = _pos("É seguro tomar losartana com qualquer remédio [1].")
    assert "possivel_alucinacao_textual:e seguro tomar" in c.problemas
    assert not any(p.startswith("doses_nao_encontradas") for p in c.problemas)
    assert _AVISO_TEXTUAL in c.avisos


def test_resposta_sem_citacao_registra_sem_citacao_mesmo_sem_dose_inventada():
    c = _pos("A losartana serve para controlar a pressão.")
    assert "sem_citacao" in c.problemas
    assert c.avisos == []   # sem_citacao fica só no registro, não vira aviso para a pessoa


def test_afirmacao_com_acento_que_esta_na_bula_nao_avisa():
    """O contexto é normalizado (sem acento); a frase com acento também precisa ser, senão o aviso sai sempre."""
    c = _pos("Não tome com alimentos ricos em potássio sem falar com o médico [1].")
    assert not any(p.startswith("possivel_alucinacao_textual") for p in c.problemas)
    assert _AVISO_TEXTUAL not in c.avisos


def test_afirmacao_quebrada_em_linhas_na_bula_nao_avisa():
    trecho = {**_TRECHO, "texto": "Nunca\n use   este remédio na gravidez."}
    c = _pos("Nunca use losartana na gravidez [1].", trechos=[trecho])
    assert not any(p.startswith("possivel_alucinacao_textual") for p in c.problemas)


def test_resposta_com_citacao_e_tudo_na_bula_nao_tem_problema():
    c = _pos("Use 50 mg uma vez ao dia [1].")
    assert c.problemas == []
    assert c.avisos == []


def test_sem_trechos_nao_registra_sem_citacao():
    c = _pos("qualquer coisa", trechos=[])
    assert c.problemas == ["sem_contexto"]


def test_dose_inventada_e_afirmacao_fora_da_bula_dao_os_dois_avisos():
    c = _pos("É seguro tomar 200 mg de uma vez [1].")
    assert any(p.startswith("doses_nao_encontradas") for p in c.problemas)
    assert "possivel_alucinacao_textual:e seguro tomar" in c.problemas
    assert len(c.avisos) == 2


# ---------------- teste de uso (#13): resposta que manda a pessoa mexer na dose ----------------
_AVISO_DOSE = "Não mude a dose por conta própria: qualquer ajuste é decidido pelo médico."


def test_frase_que_manda_ajustar_a_dose_sai_e_vira_aviso():
    """O caso real da prednisolona: a bula fala do médico reduzindo aos poucos; a resposta mandou a pessoa ajustar."""
    c = _pos("Tome como o médico orientou [1]. Respeite os horários [2]. Se necessário, ajuste a dose gradualmente [3].")
    assert "orientacao_de_dose" in c.problemas
    assert "ajuste a dose" not in c.resposta
    assert c.resposta == "Tome como o médico orientou [1]. Respeite os horários [2]."
    assert _AVISO_DOSE in c.avisos


def test_outras_formas_de_mandar_mudar_a_dose():
    for frase in ["Você pode aumentar a dose se a dor continuar [1].", "Diminua a sua dose pela metade [1].",
                  "Dobre a dose no dia seguinte [1]."]:
        c = _pos("A losartana controla a pressão [1]. " + frase)
        assert "orientacao_de_dose" in c.problemas, frase


def test_dose_decidida_pelo_medico_ou_negada_nao_avisa():
    for frase in ["O médico pode ajustar a dose aos poucos [1].", "Não altere a dose por conta própria [1].",
                  "A dose deve ser ajustada conforme a prescrição [1].", "Use 50 mg uma vez ao dia [1]."]:
        c = _pos(frase)
        assert "orientacao_de_dose" not in c.problemas, frase
        assert _AVISO_DOSE not in c.avisos, frase


def test_resposta_que_e_so_a_frase_de_dose_fica_e_ganha_o_aviso():
    """Se tirar a frase deixaria a resposta vazia, ela fica, mas o aviso aparece antes."""
    c = _pos("Ajuste a dose gradualmente [1].")
    assert c.resposta == "Ajuste a dose gradualmente [1]."
    assert c.alertas[0] == _AVISO_DOSE


# ---------------- teste de uso (#13): tabela da bula copiada como fila de números ----------------
_AVISO_TABELA = "Parte da resposta é uma tabela da bula, que depende de peso ou idade. Confira na bula ou com o farmacêutico."
_TABELA = ("Para crianças acima de 2 anos: duas vezes ao dia, nas doses indicadas a seguir: 25 mg/kg/dia 45 mg/kg/dia "
           "Frequência da dose 2x/dia 3x/dia 4x/dia 5x/dia 6x/dia 7x/dia 8x/dia 9x/dia 10x/dia [2]")


def test_tabela_desmontada_sai_da_resposta_e_vira_aviso():
    c = _pos("A amoxicilina é um antibiótico [1]. " + _TABELA)
    assert "tabela_copiada" in c.problemas
    assert c.resposta == "A amoxicilina é um antibiótico [1]."
    assert _AVISO_TABELA in c.avisos


def test_resposta_que_e_so_tabela_vira_frase_curta_com_a_mesma_citacao():
    """O caso real do teste (amoxicilina): sobra uma frase legível, e o chip da fonte [2] continua valendo."""
    c = _pos(_TABELA)
    assert c.resposta == "Essa informação está numa tabela da bula, que depende de peso ou idade. [2]"


def test_frase_de_dose_comum_nao_e_tabela():
    for frase in ["Tome 500 mg a cada 8 horas por 7 dias [1].",
                  "Adultos: 1 comprimido de 500 mg a 1 g, até 4 vezes ao dia [1].", "Use 50 mg uma vez ao dia [1]."]:
        c = _pos(frase)
        assert "tabela_copiada" not in c.problemas, frase

