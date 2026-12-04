import requests

from bula_clara.llm import LLMOllama


def test_ollama_manda_os_mesmos_parametros_do_backend_hf(monkeypatch):
    """O backend HF gera com repetition_penalty=1.1 e sem amostragem. O Ollama tem que fazer igual, senão os
    números da avaliação (#7) não valem para a produção (docs/docker.md)."""
    enviado = {}

    class Resposta:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": " oi "}}

    def post(url, timeout, json):
        enviado.update(json)
        return Resposta()

    monkeypatch.setattr(requests, "post", post)
    assert LLMOllama("modelo-x").gerar([{"role": "user", "content": "Oi"}], max_tokens=5) == "oi"
    assert enviado["model"] == "modelo-x"
    assert enviado["options"] == {"temperature": 0, "num_predict": 5, "repeat_penalty": 1.1}
