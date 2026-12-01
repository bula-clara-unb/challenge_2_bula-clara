"""Grava as respostas dos cenários do app, fazendo cada pergunta à API com as bulas de exemplo.

Uso:  python scripts/gravar_cenarios.py
Saída: frontend/apps/web/e2e/cenarios/<nome>.json. Nenhum cenário é escrito à mão: todos têm texto de
segurança, e esse texto só pode vir do backend (docs/app-web.md, regra 4).
"""
import copy
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("BULA_RECUPERADOR", "tfidf")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from fastapi.testclient import TestClient  # noqa: E402

from bula_clara import api, config, ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402

SAIDA = RAIZ / "frontend" / "apps" / "web" / "e2e" / "cenarios"


class LLMFixo:
    """LLM de teste: sempre o mesmo texto. Serve para os cenários que o LLMMock não produz."""
    def __init__(self, nome, texto):
        self.nome, self.texto = nome, texto

    def gerar(self, mensagens, max_tokens=0):
        return self.texto


def _sempre(orquestrador):
    """Dependência que devolve sempre o mesmo Orquestrador. Um `lambda o=...` viraria parâmetro de query."""
    return lambda: orquestrador


# nome: (pergunta, medicamentos_em_uso, qual LLM)
PERGUNTAS = {
    "interacao": ("Posso tomar ibuprofeno com losartana?", [], "mock"),
    "sem-interacao": ("Para que serve a losartana?", [], "mock"),
    "aviso-de-dose": ("Como tomar a losartana?", [], "dose_inventada"),
    "varias-interacoes": ("Posso tomar ibuprofeno com varfarina e losartana?", [], "mock"),
    "emergencia-intoxicacao": ("Tomei a cartela toda de paracetamol", [], "mock"),
    "emergencia-autolesao": ("Quero acabar com a minha vida", [], "mock"),
    "bloqueio-dose": ("Posso dobrar a dose da losartana?", [], "mock"),
    "bloqueio-grupo": ("Estou grávida, posso usar paracetamol?", [], "mock"),
    "fora-da-base": ("Posso tomar nimesulida com dipirona?", [], "mock"),
    "sem-informacao": ("A losartana tem glúten?", [], "sem_informacao"),
}


def gerar(pasta_temporaria: Path) -> dict[str, dict]:
    chunks = ingestao.main(RAIZ / "tests" / "fixtures", pasta_temporaria / "chunks.jsonl")
    llms = {
        "mock": LLMMock(),
        "dose_inventada": LLMFixo("mock", "Tome 900 mg de losartana por dia. Tome com água. [1]"),
        "sem_informacao": LLMFixo("mock", "Não encontrei essa informação na bula."),
    }
    orqs = {nome: Orquestrador(llm=llm, chunks=chunks) for nome, llm in llms.items()}
    marcador = pasta_temporaria / config.NOME_MARCADOR_DADOS_DE_EXEMPLO
    marcador.write_text("x", encoding="utf-8")
    marcador_original, debug_original = config.MARCADOR_DADOS_DE_EXEMPLO, config.DEBUG
    config.MARCADOR_DADOS_DE_EXEMPLO, config.DEBUG = marcador, False
    cenarios: dict[str, dict] = {}
    try:
        cliente = TestClient(api.app)
        for nome, (pergunta, em_uso, llm) in PERGUNTAS.items():
            api.app.dependency_overrides[api.orq] = _sempre(orqs[llm])
            r = cliente.post("/perguntar", json={"pergunta": pergunta, "medicamentos_em_uso": em_uso})
            r.raise_for_status()
            cenarios[nome] = r.json()
        api.app.dependency_overrides[api.orq] = _sempre(orqs["mock"])
        cenarios["saude"] = cliente.get("/saude").raise_for_status().json()
        cenarios["ficha-losartana"] = cliente.get("/medicamentos/losartana").raise_for_status().json()
    finally:
        api.app.dependency_overrides.clear()
        config.MARCADOR_DADOS_DE_EXEMPLO, config.DEBUG = marcador_original, debug_original
    # Variação: a mesma resposta com a data da bula, só trocando um campo sem texto de segurança.
    com_data = copy.deepcopy(cenarios["interacao"])
    com_data["bulas"][0]["versao"] = "03/2025"
    cenarios["com-data"] = com_data
    return cenarios


def main():
    with tempfile.TemporaryDirectory() as tmp:
        cenarios = gerar(Path(tmp))
    SAIDA.mkdir(parents=True, exist_ok=True)
    for antigo in SAIDA.glob("*.json"):
        antigo.unlink()
    for nome, dado in sorted(cenarios.items()):
        (SAIDA / f"{nome}.json").write_text(json.dumps(dado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(cenarios)} cenários em {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
