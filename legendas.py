"""Ideia 1: usar a legenda do YouTube (rápida) antes de transcrever o áudio com Whisper."""
from __future__ import annotations

import json
import logging
from pathlib import Path

import yt_dlp
from yt_dlp.utils import DownloadError

from downloader import opcoes_base

log = logging.getLogger(__name__)


def escolher_legenda(info: dict, idioma_pref: str | None) -> tuple[str, bool] | None:
    """Escolhe qual legenda baixar. Devolve (código_do_idioma, é_automática) ou None.

    Ordem de preferência:
      1) legenda feita por humanos no idioma pedido / idioma do vídeo
      2) legenda automática no idioma ORIGINAL (códigos '...-orig'; evita traduções automáticas)
      3) legenda automática no idioma do vídeo
      4) legenda humana em qualquer idioma
    """
    manuais = sorted(k for k in (info.get("subtitles") or {}) if k != "live_chat")
    autos = sorted((info.get("automatic_captions") or {}).keys())
    idioma_video = (info.get("language") or "").lower() or None
    bases = [b.lower() for b in (idioma_pref, idioma_video) if b]

    def casa(codigo: str, base: str) -> bool:
        c = codigo.lower()
        return c == base or c.startswith(base + "-")

    for base in bases:
        for codigo in manuais:
            if casa(codigo, base):
                return codigo, False

    originais = [c for c in autos if c.lower().endswith("-orig")]
    for base in bases:
        for codigo in originais:
            if casa(codigo, base):
                return codigo, True
    if originais:
        return originais[0], True

    if idioma_video:
        for codigo in autos:
            if codigo.lower() == idioma_video:
                return codigo, True

    if manuais:
        return manuais[0], False
    return None


def ler_json3(caminho: Path) -> list[dict]:
    """Converte o formato json3 do YouTube em [{'inicio': segundos, 'texto': '...'}, ...]."""
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    segmentos: list[dict] = []
    anterior = None
    for evento in dados.get("events", []):
        partes = evento.get("segs")
        if not partes:
            continue
        texto = "".join(p.get("utf8", "") for p in partes).replace("\n", " ").strip()
        if not texto or texto == anterior:
            continue
        segmentos.append({"inicio": evento.get("tStartMs", 0) / 1000, "texto": texto})
        anterior = texto
    return segmentos


def baixar_legenda(url: str, info: dict, pasta: Path, idioma_pref: str | None = None):
    """Tenta baixar a legenda. Devolve (segmentos, código_do_idioma) ou None se não der."""
    escolha = escolher_legenda(info, idioma_pref)
    if escolha is None:
        log.info("O vídeo não tem legendas utilizáveis.")
        return None

    codigo, automatica = escolha
    log.info("Baixando legenda '%s' (%s)...", codigo, "automática" if automatica else "manual")
    pasta.mkdir(parents=True, exist_ok=True)
    video_id = info["id"]
    opcoes = {
        **opcoes_base(),
        "skip_download": True,
        "writesubtitles": not automatica,
        "writeautomaticsub": automatica,
        "subtitleslangs": [codigo],
        "subtitlesformat": "json3",
        "outtmpl": str(pasta / "%(id)s.%(ext)s"),
    }
    try:
        with yt_dlp.YoutubeDL(opcoes) as ydl:
            ydl.download([url])
    except DownloadError as erro:
        log.warning("Não consegui baixar a legenda (%s). Vou transcrever o áudio.",
                    str(erro).strip().splitlines()[0] if str(erro).strip() else "erro")
        return None

    arquivos = sorted(pasta.glob(f"{video_id}.*.json3"))
    if not arquivos:
        log.warning("A legenda não foi salva (provavelmente limite do YouTube). Vou transcrever o áudio.")
        return None

    try:
        segmentos = ler_json3(arquivos[0])
    except (json.JSONDecodeError, OSError) as erro:
        log.warning("Legenda ilegível (%s). Vou transcrever o áudio.", erro)
        return None
    finally:
        for arquivo in arquivos:
            arquivo.unlink(missing_ok=True)  # o conteúdo vai para o cache; não precisamos do arquivo

    if not segmentos:
        log.warning("A legenda veio vazia. Vou transcrever o áudio.")
        return None
    return segmentos, codigo
