from bula_clara.multimodal import voz


def test_prompt_traz_os_remedios_do_mvp_no_fim(monkeypatch):
    monkeypatch.delenv("BULA_WHISPER_VOCAB", raising=False)
    p = voz.prompt_inicial()
    assert p.startswith("Pergunta sobre remédio e bula.")
    # o Whisper guarda só o fim do prompt: os nomes do MVP precisam estar lá
    assert p.rstrip(".").endswith("levotiroxina")
    assert "paracetamol" in p and "losartana" in p


def test_vocabulario_pode_ser_desligado(monkeypatch):
    monkeypatch.setenv("BULA_WHISPER_VOCAB", "0")
    assert voz.prompt_inicial() == "Pergunta sobre remédio e bula."


def test_transcricao_sem_ponto_depois_da_interrogacao():
    assert voz.limpar_transcricao(" Para que serve a dipirona?. ") == "Para que serve a dipirona?"
    assert voz.limpar_transcricao("Posso tomar com café?!.") == "Posso tomar com café?!"
    assert voz.limpar_transcricao("Posso tomar ibuprofeno com varfarina.") == "Posso tomar ibuprofeno com varfarina."
    assert voz.limpar_transcricao("") == ""
