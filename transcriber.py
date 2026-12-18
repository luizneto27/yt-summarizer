from faster_whisper import WhisperModel

_modelo = None

def transcrever(caminho_audio, tamanho="small", idioma=None) -> str:
    global _modelo
    if _modelo is None:
        _modelo = WhisperModel(tamanho, device="cpu", compute_type="int8")
    segmentos, _ = _modelo.transcribe(str(caminho_audio), language=idioma, vad_filter=True)
    return " ".join(seg.text.strip() for seg in segmentos)