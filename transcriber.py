"""Etapa 2 (alternativa às legendas): transcrição local com faster-whisper."""
from __future__ import annotations

import logging
from pathlib import Path

from config import Config
from erros import ErroTranscricao
from utils import formatar_tempo

log = logging.getLogger(__name__)

_modelos: dict = {}


def _carregar_modelo(cfg: Config):
    chave = (cfg.whisper_modelo, cfg.whisper_device, cfg.whisper_compute)
    if chave not in _modelos:
        from faster_whisper import WhisperModel  # import tardio: só carrega se for preciso

        log.info("Carregando o modelo Whisper '%s' (na primeira vez ele é baixado)...", cfg.whisper_modelo)
        try:
            _modelos[chave] = WhisperModel(
                cfg.whisper_modelo, device=cfg.whisper_device, compute_type=cfg.whisper_compute
            )
        except Exception as erro:
            raise ErroTranscricao(
                f"Não foi possível carregar o modelo Whisper: {erro}. "
                "Se você usa GPU (WHISPER_DEVICE=cuda), volte para WHISPER_DEVICE=cpu no .env."
            ) from erro
    return _modelos[chave]


def transcrever(caminho: Path, cfg: Config, idioma: str | None = None, duracao: float = 0):
    """Devolve (segmentos, idioma_detectado). Segmentos = [{'inicio': s, 'texto': '...'}]."""
    modelo = _carregar_modelo(cfg)
    log.info("Transcrevendo o áudio (isso pode demorar)...")
    segmentos: list[dict] = []
    try:
        gerador, info = modelo.transcribe(str(caminho), language=idioma, vad_filter=True)
        proximo_aviso = 60.0
        for seg in gerador:
            texto = seg.text.strip()
            if texto:
                segmentos.append({"inicio": float(seg.start), "texto": texto})
            if seg.end >= proximo_aviso:
                if duracao:
                    log.info("Transcrevendo... %d%%", min(100, int(seg.end * 100 / duracao)))
                else:
                    log.info("Transcrevendo... %s", formatar_tempo(seg.end))
                proximo_aviso = seg.end + 60
    except Exception as erro:
        raise ErroTranscricao(f"Falha durante a transcrição: {erro}") from erro

    if not segmentos:
        raise ErroTranscricao("A transcrição saiu vazia (o vídeo pode não ter fala).")
    return segmentos, info.language
