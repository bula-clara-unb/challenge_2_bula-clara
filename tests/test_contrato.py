import pytest
from pydantic import ValidationError

from bula_clara.contrato import ADAPTADOR_RESPOSTA, PerguntaEnviada


def _normal(**extra):
    base = {
        "tipo": "resposta", "categoria_risco": None, "frase_resposta": "Serve para pressão alta.",
        "explicacao": "", "avisos": [], "medicamentos": ["Losartana"], "considerados_da_lista": [],
        "interacoes": [], "trechos": [{"numero": 1, "medicamento": "Losartana", "secao": 1}],
        "bulas": [{"medicamento": "Losartana", "versao": None}], "passos": [], "aviso_legal": "x",
    }
    return {**base, **extra}


def test_tipo_escolhe_a_variante():
    r = ADAPTADOR_RESPOSTA.validate_python(_normal())
    assert type(r).__name__ == "RespostaNormal"
    e = ADAPTADOR_RESPOSTA.validate_python({
        "tipo": "emergencia", "categoria_risco": "emergencia", "titulo": "t", "mensagem": "m",
        "contatos": [{"numero": "192", "nome": "SAMU"}], "aviso_legal": "x"})
    assert type(e).__name__ == "RespostaEmergencia"


def test_tipo_desconhecido_e_recusado():
    with pytest.raises(ValidationError):
        ADAPTADOR_RESPOSTA.validate_python({**_normal(), "tipo": "outra"})


def test_campo_a_mais_e_recusado():
    with pytest.raises(ValidationError):
        ADAPTADOR_RESPOSTA.validate_python(_normal(resposta_llm="vazou"))


def test_interacao_com_secao_exige_a_frase():
    sem_frase = {"remedios": ["Losartana", "Ibuprofeno"], "secao": "precaucoes_interacoes"}
    with pytest.raises(ValidationError):
        ADAPTADOR_RESPOSTA.validate_python(_normal(interacoes=[sem_frase]))
    nao_fala = {"remedios": ["Losartana", "Paracetamol"], "secao": None}
    assert ADAPTADOR_RESPOSTA.validate_python(_normal(interacoes=[nao_fala]))


def test_secao_do_trecho_vai_de_1_a_9():
    with pytest.raises(ValidationError):
        ADAPTADOR_RESPOSTA.validate_python(_normal(trechos=[{"numero": 1, "medicamento": "L", "secao": 10}]))


@pytest.mark.parametrize("entrada", [
    {"pergunta": ""},
    {"pergunta": "x" * 501},
    {"pergunta": "ok", "medicamentos_em_uso": ["a"] * 21},
    {"pergunta": "ok", "medicamentos_em_uso": ["a" * 81]},
    {"pergunta": "ok", "modo": "llm"},
])
def test_pergunta_fora_dos_limites(entrada):
    with pytest.raises(ValidationError):
        PerguntaEnviada.model_validate(entrada)


from bula_clara.contrato import juntar_partes, lista_humana, nome_de_exibicao, separar_frase_resposta  # noqa: E402


@pytest.mark.parametrize("texto, frase, resto", [
    ("Serve para pressão alta. Tome com água. [1]", "Serve para pressão alta.", "Tome com água. [1]"),
    ("Serve para pressão alta. [1] Tome com água. [2]", "Serve para pressão alta. [1]", "Tome com água. [2]"),
    ("Tome 2.5 mg ao dia. Depois, converse com o médico.", "Tome 2.5 mg ao dia.", "Depois, converse com o médico."),
    ("Tome 2,5 mg ao dia [1]. Depois volte.", "Tome 2,5 mg ao dia [1].", "Depois volte."),
    ("Uma frase só, sem ponto", "Uma frase só, sem ponto", ""),
    ("  Espaços   demais.  Aqui.  ", "Espaços demais.", "Aqui."),
])
def test_separar_frase_resposta(texto, frase, resto):
    assert separar_frase_resposta(texto) == (frase, resto)


def test_juntar_partes_tira_a_sobreposicao():
    # Na ingestão, a sobreposição é de 150 caracteres; aqui, 60 bastam (o começo procurado tem 40).
    texto = ("Primeira frase longa da seção de teste. Segunda frase longa da seção de teste. "
             "Terceira frase longa da seção de teste. Quarta frase.")
    partes = [texto[:100].strip(), texto[40:].strip()]
    assert juntar_partes(partes) == texto


def test_juntar_partes_sem_sobreposicao_separa_em_paragrafos():
    assert juntar_partes(["Um.", "Dois."]) == "Um.\n\nDois."


def test_lista_humana():
    assert lista_humana([]) == ""
    assert lista_humana(["losartana"]) == "losartana"
    assert lista_humana(["losartana", "ibuprofeno"]) == "losartana e ibuprofeno"
    assert lista_humana(["a", "b", "c"]) == "a, b e c"


def test_nome_de_exibicao():
    assert nome_de_exibicao("losartana") == "Losartana"
    assert nome_de_exibicao("acido acetilsalicilico") == "Acido acetilsalicilico"
