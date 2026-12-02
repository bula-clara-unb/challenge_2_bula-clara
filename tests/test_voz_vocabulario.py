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
