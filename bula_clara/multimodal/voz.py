"""Voz: pergunta falada (fala → texto) e resposta em áudio (texto → fala).
Pensado para idosos e pessoas com baixa visão.

Fala → texto: faster-whisper (local; baixa o modelo na 1ª vez). Modelo via BULA_WHISPER (padrão "small").
Texto → fala: pyttsx3 (offline, voz do sistema) é o PADRÃO. O gTTS manda o texto para o Google, o que fere o
              docs/etica.md ("nenhum envio para API de terceiros"); só é usado se a pessoa pedir explicitamente
              com BULA_TTS=gtts, rodando a CLI no próprio computador. O app web nem usa o /falar: fala com as
              vozes do próprio aparelho (speechSynthesis com localService: true).
"""
import os
import re
import tempfile
import threading
from functools import lru_cache
from pathlib import Path


# ---------------- fala -> texto ----------------
@lru_cache(maxsize=1)
def _whisper():
    from faster_whisper import WhisperModel
    return WhisperModel(os.getenv("BULA_WHISPER", "small"), device="auto", compute_type="int8")


def prompt_inicial() -> str:
    """Dica de vocabulário para o Whisper: os nomes dos remédios da base. Sem ela, nomes como "paracetamol"
    viram "parece até mal" (#19). O Whisper só guarda o FIM do prompt (~220 tokens), então os 15 do MVP vão por
    último. BULA_WHISPER_VOCAB=0 desliga (para comparar)."""
    base = "Pergunta sobre remédio e bula."
    if os.getenv("BULA_WHISPER_VOCAB", "1") == "0":
        return base
    from .. import config
    mvp = list(config.MEDICAMENTOS_MVP)
    outros = sorted({p.stem.replace("_", " ") for p in config.PASTA_PDFS.glob("*.pdf")} - set(mvp))
    return f"{base} Remédios: {', '.join(outros + mvp)}."


def limpar_transcricao(texto: str) -> str:
    """Tira o ponto que o Whisper às vezes põe depois da interrogação ("Para que serve a dipirona?."): a
    pessoa vê a transcrição para confirmar, e ela vira a pergunta."""
    return re.sub(r"([?!])[\s.]*\.$", r"\1", texto.strip())


class AudioLongoDemais(ValueError):
    """O áudio passa do limite de duração (a API devolve 413)."""


class AudioIlegivel(ValueError):
    """O arquivo não é um áudio que o decodificador entenda (a API devolve 422).
    Qualquer outra falha (modelo que não baixa, memória, ffmpeg faltando) é erro do servidor, não do áudio."""


TAXA = 16000   # Hz, o que o Whisper usa


def _duracao_pelo_cabecalho(caminho: str) -> float | None:
    """A duração que o contêiner declara, sem decodificar o áudio. None quando ele não declara."""
    import av
    try:
        with av.open(caminho) as arquivo:
            return arquivo.duration / av.time_base if arquivo.duration else None
    except av.error.FFmpegError as e:
        raise AudioIlegivel(str(e)) from None


def _decodificar(caminho: str, max_segundos: float):
    """Decodifica medindo a duração: primeiro pelo cabeçalho (barato), depois pelas amostras, porque o
    cabeçalho pode mentir ou faltar."""
    import av
    from faster_whisper.audio import decode_audio
    declarada = _duracao_pelo_cabecalho(caminho)
    if declarada is not None and declarada > max_segundos:
        raise AudioLongoDemais(f"áudio com {declarada:.0f} s (máximo {max_segundos:.0f} s)")
    try:
        amostras = decode_audio(caminho, sampling_rate=TAXA)
    except (av.error.FFmpegError, ValueError) as e:
        raise AudioIlegivel(str(e)) from None
    if len(amostras) / TAXA > max_segundos:
        raise AudioLongoDemais(f"áudio com {len(amostras) / TAXA:.0f} s (máximo {max_segundos:.0f} s)")
    return amostras


def transcrever(audio, max_segundos: float | None = None) -> dict:
    """audio: caminho do arquivo ou bytes (wav, mp3, ogg/opus do WhatsApp, m4a...).
    Com max_segundos, o áudio é medido ANTES de transcrever: se passar, AudioLongoDemais; se não for um áudio
    que o decodificador entenda, AudioIlegivel."""
    caminho, temp = audio, None
    if isinstance(audio, (bytes, bytearray)):
        temp = tempfile.NamedTemporaryFile(delete=False, suffix=".audio")
        temp.write(audio); temp.close()
        caminho = temp.name
    try:
        entrada = str(caminho)
        if max_segundos is not None:
            entrada = _decodificar(entrada, max_segundos)
        segmentos, info = _whisper().transcribe(entrada, language="pt", vad_filter=True,
                                                initial_prompt=prompt_inicial())
        segs = list(segmentos)
        texto = limpar_transcricao(" ".join(s.text.strip() for s in segs))
        conf = sum(s.avg_logprob for s in segs) / len(segs) if segs else None
        return {"texto": texto, "duracao_s": round(info.duration, 1), "logprob_medio": conf}
    finally:
        if temp:
            Path(temp.name).unlink(missing_ok=True)


# ---------------- texto -> fala ----------------
_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿️]")


def texto_para_fala(resposta: str) -> str:
    """Prepara a resposta para leitura em voz alta: tira fontes, citações [n] e emojis;
    expande números de telefone e siglas para a voz ler direito."""
    t = resposta.split("Fontes (bula ANVISA):")[0]
    t = re.sub(r"\[\d+\]", "", t)
    t = _EMOJI.sub("", t)
    t = re.sub(r"0800[ -]?722[ -]?6001", "zero oitocentos, sete dois dois, seis zero zero um", t)
    t = t.replace("192", "cento e noventa e dois").replace("188", "cento e oitenta e oito")
    t = re.sub(r"\s*[()]\s*", ", ", t)
    t = re.sub(r",\s*([,.])", r"\1", t)
    t = re.sub(r"\bmg\b", "miligramas", t)
    t = re.sub(r"\bml\b", "mililitros", t)
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n{2,}", "\n", t).strip()


# O pyttsx3 tem um motor só por processo, e o /falar roda em várias threads ao mesmo tempo: duas falas
# juntas no mesmo motor quebram ("run loop already started") ou travam. Uma de cada vez.
_TRAVA_DA_VOZ = threading.Lock()


def _arquivo_temporario(sufixo: str) -> Path:
    """Cria o arquivo de verdade (o mktemp só inventa um nome, e outro processo pode criá-lo antes: #34).
    Quem chama apaga depois de usar."""
    with tempfile.NamedTemporaryFile(suffix=sufixo, delete=False) as f:
        return Path(f.name)


def falar(resposta: str, saida: str | Path | None = None) -> Path:
    """Gera o áudio (wav com pyttsx3, o padrão; mp3 com gTTS só com BULA_TTS=gtts) e devolve o caminho.
    Quem chama é responsável por apagar o arquivo depois de usar."""
    texto = texto_para_fala(resposta)
    backend = os.getenv("BULA_TTS", "pyttsx3")
    if backend == "pyttsx3":
        import pyttsx3
        saida = Path(saida) if saida else _arquivo_temporario(".wav")
        with _TRAVA_DA_VOZ:
            motor = pyttsx3.init()
            for v in motor.getProperty("voices"):
                if "pt" in (v.id + str(getattr(v, "languages", ""))).lower():
                    motor.setProperty("voice", v.id); break
            motor.setProperty("rate", 160)   # um pouco mais devagar que o padrão
            # No macOS, o driver do sistema (NSSpeechSynthesizer) grava AIFF mesmo com o nome .wav.
            motor.save_to_file(texto, str(saida)); motor.runAndWait()
        return saida
    from gtts import gTTS
    saida = Path(saida) if saida else _arquivo_temporario(".mp3")
    gTTS(texto, lang="pt", tld="com.br", slow=False).save(str(saida))
    return saida
