"""Funções pequenas e puras usadas pelo resto do projeto."""
from __future__ import annotations

import re

_PADRAO_ID = re.compile(r"(?:v=|youtu\.be/|/shorts/|/embed/|/live/)([A-Za-z0-9_-]{11})")


def extrair_id_video(url: str) -> str | None:
    """Tira o ID de 11 caracteres de uma URL do YouTube (ou None se não achar)."""
    achado = _PADRAO_ID.search(url)
    return achado.group(1) if achado else None


def formatar_tempo(segundos: float) -> str:
    """125 -> '02:05' ; 3725 -> '1:02:05'."""
    total = int(segundos)
    horas, resto = divmod(total, 3600)
    minutos, segs = divmod(resto, 60)
    return f"{horas}:{minutos:02d}:{segs:02d}" if horas else f"{minutos:02d}:{segs:02d}"


def link_no_tempo(video_id: str, segundos: float) -> str:
    return f"https://youtu.be/{video_id}?t={int(segundos)}"


def contar_palavras(texto: str) -> int:
    return len(texto.split())


def texto_dos_segmentos(segmentos: list[dict]) -> str:
    return " ".join(s["texto"] for s in segmentos)


def dividir_em_blocos(texto: str, palavras_por_bloco: int) -> list[str]:
    """Divide o texto em blocos de no máximo N palavras (sem cortar palavras ao meio)."""
    palavras = texto.split()
    if not palavras:
        return [""]
    return [
        " ".join(palavras[i:i + palavras_por_bloco])
        for i in range(0, len(palavras), palavras_por_bloco)
    ]
