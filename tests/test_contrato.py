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
