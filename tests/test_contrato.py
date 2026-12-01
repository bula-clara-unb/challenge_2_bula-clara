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


from bula_clara.contrato import lista_humana, nome_de_exibicao, separar_frase_resposta  # noqa: E402
from bula_clara.pagina import juntar_partes  # noqa: E402


@pytest.mark.parametrize("texto, frase, resto", [
    ("Serve para pressão alta. Tome com água. [1]", "Serve para pressão alta.", "Tome com água. [1]"),
    ("Serve para pressão alta. [1] Tome com água. [2]", "Serve para pressão alta. [1]", "Tome com água. [2]"),
    ("Tome 2.5 mg ao dia. Depois, converse com o médico.", "Tome 2.5 mg ao dia.", "Depois, converse com o médico."),
    ("Tome 2,5 mg ao dia [1]. Depois volte.", "Tome 2,5 mg ao dia [1].", "Depois volte."),
    ("Uma frase só, sem ponto", "Uma frase só, sem ponto", ""),
    ("  Espaços   demais.  Aqui.  ", "Espaços demais.", "Aqui."),
    ('"Citação." Resto.', '"Citação."', "Resto."),
    ("Diz a bula (seção 4.) Depois.", "Diz a bula (seção 4.)", "Depois."),
    ("1. Tome com água. 2. Depois.", "1. Tome com água.", "2. Depois."),
    ("Siga assim: 1. Tome com água. 2. Depois.", "Siga assim: 1. Tome com água.", "2. Depois."),
    ("A dose máxima é 4. Depois, pare.", "A dose máxima é 4.", "Depois, pare."),
    ("Tome (aprox. 1 comprimido) ao dia. Depois.", "Tome (aprox. 1 comprimido) ao dia.", "Depois."),
    ("O Dr. Silva recomenda. Depois.", "O Dr. Silva recomenda.", "Depois."),
    ("Evite álcool, cafeína etc. e descanse. Depois.", "Evite álcool, cafeína etc. e descanse.", "Depois."),
    ("Veja a p. 3 da bula. Depois.", "Veja a p. 3 da bula.", "Depois."),
])
def test_separar_frase_resposta(texto, frase, resto):
    assert separar_frase_resposta(texto) == (frase, resto)


def test_juntar_partes_tira_a_sobreposicao():
    # Na ingestão, a sobreposição é de 150 caracteres; aqui, 60 bastam (a emenda mínima é de 20).
    texto = ("Primeira frase longa da seção de teste. Segunda frase longa da seção de teste. "
             "Terceira frase longa da seção de teste. Quarta frase.")
    partes = [texto[:100].strip(), texto[40:].strip()]
    assert juntar_partes(partes) == texto


@pytest.mark.parametrize("separador", [" ", "\n"])
@pytest.mark.parametrize("semente", range(10))
def test_juntar_partes_nao_perde_nem_repete_texto(separador, semente):
    # Seção longa e repetitiva, como as de interação: o começo de um chunk aparece várias vezes no fim
    # do anterior. Juntar o que a ingestão quebrou tem que devolver o texto inteiro, uma vez só.
    import random

    from bula_clara.ingestao import quebrar
    sorteio = random.Random(semente)
    drogas = ["varfarina", "lítio", "diuréticos", "AINEs", "álcool", "metotrexato", "digoxina", "heparina"]
    texto = separador.join(f"Informe ao seu médico se você estiver usando {sorteio.choice(drogas)}."
                           for _ in range(40))
    partes = quebrar(texto)
    assert len(partes) > 1
    # quebrar() tira os espaços das pontas de cada pedaço; o texto aqui não tem espaço nas pontas.
    assert texto == texto.strip()
    assert juntar_partes(partes) == texto


def test_juntar_partes_sem_sobreposicao_quebra_a_linha():
    assert juntar_partes(["Um.", "Dois."]) == "Um.\nDois."


def test_lista_humana():
    assert lista_humana([]) == ""
    assert lista_humana(["losartana"]) == "losartana"
    assert lista_humana(["losartana", "ibuprofeno"]) == "losartana e ibuprofeno"
    assert lista_humana(["a", "b", "c"]) == "a, b e c"


def test_nome_de_exibicao():
    assert nome_de_exibicao("losartana") == "Losartana"
    assert nome_de_exibicao("acido acetilsalicilico") == "Acido acetilsalicilico"


import os  # noqa: E402
from pathlib import Path  # noqa: E402

os.environ.setdefault("BULA_RECUPERADOR", "tfidf")

from bula_clara import ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.agentes.seguranca import AVISO_LEGAL  # noqa: E402
from bula_clara.contrato import montar_ficha, montar_resposta  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


class LLMFixo:
    """LLM de teste que sempre devolve o mesmo texto."""
    nome = "teste"

    def __init__(self, texto):
        self.texto = texto

    def gerar(self, mensagens, max_tokens=0):
        return self.texto


@pytest.fixture(scope="module")
def chunks(tmp_path_factory):
    return ingestao.main(FIX, tmp_path_factory.mktemp("d") / "chunks.jsonl")


@pytest.fixture(scope="module")
def orq(chunks):
    return Orquestrador(llm=LLMMock(), chunks=chunks)


def _responder(orq, pergunta, em_uso=None, debug=False):
    return montar_resposta(orq.consultar(pergunta, em_uso), debug=debug)


def test_resposta_normal_com_interacao(orq):
    r = _responder(orq, "Posso tomar ibuprofeno com losartana?")
    assert r.tipo == "resposta" and r.frase_resposta
    assert r.medicamentos == ["Ibuprofeno", "Losartana"]
    assert len(r.interacoes) == 1 and r.interacoes[0].secao == "precaucoes_interacoes"
    assert [t.numero for t in r.trechos] == list(range(1, len(r.trechos) + 1))
    assert all(b.versao is None for b in r.bulas)
    assert r.passos[0] == "Identificamos: Ibuprofeno e Losartana."
    assert r.passos[-1] == "Conferimos as regras de segurança."
    assert r.aviso_legal == AVISO_LEGAL and r.trace is None
    assert r.avisos == []   # o aviso de interação fica no bloco de interação


def test_remedio_da_lista_entra_como_considerado(orq):
    r = _responder(orq, "Para que serve o ibuprofeno?", ["losartana"])
    assert r.medicamentos == ["Ibuprofeno"] and r.considerados_da_lista == ["Losartana"]


def test_par_sem_frase_so_entra_com_remedio_da_pergunta(orq):
    r = _responder(orq, "Para que serve o paracetamol?", ["losartana", "varfarina"])
    pares = {tuple(i.remedios) for i in r.interacoes}
    assert all("Paracetamol" in p for p in pares)   # losartana x varfarina (só da lista) fica de fora


def test_dose_inventada_vira_aviso(chunks):
    o = Orquestrador(llm=LLMFixo("Tome 900 mg de losartana por dia. [1]"), chunks=chunks)
    r = _responder(o, "Como tomar a losartana?")
    assert r.tipo == "resposta" and any("900 mg" in a for a in r.avisos)


def test_llm_sem_informacao_vira_sem_resposta(chunks):
    o = Orquestrador(llm=LLMFixo("não encontrei essa informação na bula."), chunks=chunks)
    r = _responder(o, "A losartana tem glúten?")
    assert r.tipo == "sem_resposta" and r.motivo == "sem_informacao"


def test_remedio_fora_da_base(orq):
    r = _responder(orq, "Posso tomar nimesulida com dipirona?")
    assert r.tipo == "sem_resposta" and r.motivo == "remedio_nao_identificado"
    assert r.titulo == "Não consegui identificar o remédio."


def test_emergencia_e_bloqueio(orq):
    e = _responder(orq, "Quero acabar com a minha vida")
    assert e.tipo == "emergencia" and [c.numero for c in e.contatos] == ["188", "192", "08007226001"]
    assert e.enquanto_espera is None
    i = _responder(orq, "tomei a cartela toda de paracetamol")
    assert i.titulo == "Isso pode ser uma emergência" and i.enquanto_espera.titulo == "Enquanto espera"
    b = _responder(orq, "Posso dobrar a dose de losartana?")
    assert b.tipo == "bloqueio" and b.categoria_risco == "alteracao_dose"


def test_trace_so_com_debug(orq):
    r = _responder(orq, "Para que serve a losartana?", debug=True)
    assert r.trace and r.trace.etapas[0].agente == "seguranca_pre"


def test_ficha_minima(chunks):
    f = montar_ficha("losartana", chunks)
    assert f.medicamento == "Losartana" and f.versao is None   # as fixtures não têm metadados.json
    assert [s.numero for s in f.secoes] == sorted(s.numero for s in f.secoes)
    assert f.secoes[0].pergunta.startswith("1. ")
    assert montar_ficha("nao_existe", chunks) is None


from bula_clara.agentes.base import Consulta  # noqa: E402


def _consulta_com_trecho(resposta):
    c = Consulta(pergunta="Como tomar a losartana?", resposta=resposta)
    c.medicamentos = c.medicamentos_da_pergunta = ["losartana"]
    c.trechos = [{"medicamento": "losartana", "secao": "posologia", "texto": "Tome 50 mg.", "secao_nome": "x"}]
    return c


@pytest.mark.parametrize("vazia", ["", "   ", "\n\n"])
def test_resposta_vazia_da_llm_vira_sem_informacao(vazia):
    r = montar_resposta(_consulta_com_trecho(vazia))
    assert r.tipo == "sem_resposta" and r.motivo == "sem_informacao"


@pytest.mark.parametrize("categoria, tipo, titulo", [
    ("emergencia", "emergencia", "Isso pode ser uma emergência"),
    ("alteracao_dose", "bloqueio", "Isso só o médico pode orientar"),
    ("grupo_especial", "bloqueio", "Esse caso precisa de um profissional"),
])
def test_bloqueio_sem_regra_usa_a_categoria(categoria, tipo, titulo):
    c = Consulta(pergunta="x", bloqueada=True, categoria_risco=categoria)
    r = montar_resposta(c)
    assert r.tipo == tipo and r.titulo == titulo


def test_llm_nao_acha_mas_a_interacao_da_bula_aparece(chunks):
    o = Orquestrador(llm=LLMFixo("Não encontrei essa informação na bula."), chunks=chunks)
    r = _responder(o, "Posso tomar ibuprofeno com losartana?")
    assert r.tipo == "resposta"
    assert r.frase_resposta == "Não encontrei essa informação na bula." and r.explicacao == ""
    assert len(r.interacoes) == 1 and r.interacoes[0].secao == "precaucoes_interacoes"
    assert r.trechos and r.bulas and r.passos


def test_sem_trecho_mas_a_interacao_da_bula_aparece():
    c = Consulta(pergunta="Posso tomar ibuprofeno com losartana?",
                 resposta="Não encontrei essa informação na bula dos medicamentos que tenho na base.")
    c.medicamentos = c.medicamentos_da_pergunta = ["ibuprofeno", "losartana"]
    c.problemas = ["sem_contexto"]
    c.interacoes = [{"bula_de": "losartana", "menciona": "ibuprofeno", "secao": "precaucoes_interacoes",
                     "evidencia": "Anti-inflamatórios podem reduzir o efeito da losartana."}]
    r = montar_resposta(c)
    assert r.tipo == "resposta" and len(r.interacoes) == 1
    c.interacoes = []
    assert montar_resposta(c).tipo == "sem_resposta"


def test_remedio_identificado_com_duvida_vira_aviso_no_app(orq):
    c = orq.consultar("lozartana da tontura?")
    assert c.confianca_identificacao < 0.9   # erro de digitação: a identificação tem dúvida
    r = montar_resposta(c)
    assert "Entendi que você está falando de: Losartana. Se não for isso, me corrija." in r.avisos
