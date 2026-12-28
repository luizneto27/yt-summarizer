"""Etapa 1: informações do vídeo e download do áudio (yt-dlp)."""
from __future__ import annotations

import logging
from pathlib import Path

import yt_dlp
from yt_dlp.utils import DownloadError
from erros import ErroDownload

log = logging.getLogger(__name__)

_DICAS = [
    ("Sign in to confirm", "O YouTube pediu confirmação de que você não é um robô. "
     "Atualize o yt-dlp (python -m pip install -U yt-dlp) ou use os cookies do navegador."),
    ("HTTP Error 403", "O YouTube recusou o acesso (403). Atualize o yt-dlp: python -m pip install -U yt-dlp."),
    ("HTTP Error 429", "Muitas requisições ao YouTube (429). Espere alguns minutos e tente de novo."),
    ("Private video", "O vídeo é privado."),
    ("members-only", "O vídeo é exclusivo para membros do canal."),
    ("confirm your age", "O vídeo tem restrição de idade e exige login (use os cookies do navegador)."),
    ("Video unavailable", "O vídeo está indisponível (removido, privado ou bloqueado na sua região)."),
    ("Unsupported URL", "URL não suportada. Use o link completo do vídeo, entre aspas."),
    ("is not a valid URL", "URL inválida. Use o link completo do vídeo, entre aspas."),
    ("getaddrinfo failed", "Sem conexão com a internet."),
]


class _LoggerYT:
    """Encaminha as mensagens do yt-dlp para o nosso logging."""

    def debug(self, msg):
        log.debug(msg)

    def info(self, msg):
        log.debug(msg)

    def warning(self, msg):
        log.warning(msg)

    def error(self, msg):
        log.debug(msg)  # o erro também chega como exceção; evitamos mostrar duas vezes


def _explicar_erro(erro: Exception) -> str:
    texto = str(erro)
    for trecho, explicacao in _DICAS:
        if trecho.lower() in texto.lower():
            return explicacao
    primeira_linha = texto.strip().splitlines()[0] if texto.strip() else "erro desconhecido"
    return f"Falha no download: {primeira_linha}"


def opcoes_base() -> dict:
    return {"quiet": True, "noprogress": True, "noplaylist": True, "logger": _LoggerYT()}


def obter_info(url: str) -> dict:
    """Metadados do vídeo (título, canal, capítulos, legendas disponíveis...) sem baixar nada."""
    log.info("Buscando informações do vídeo...")
    try:
        with yt_dlp.YoutubeDL({**opcoes_base(), "skip_download": True}) as ydl:
            return ydl.extract_info(url, download=False)
    except DownloadError as erro:
        raise ErroDownload(_explicar_erro(erro)) from erro


def extrair_meta(info: dict) -> dict:
    """Só o que o projeto usa, num dicionário simples (também vai para o cache)."""
    capitulos = [
        {"inicio": float(c.get("start_time") or 0), "titulo": c.get("title") or "(sem título)"}
        for c in (info.get("chapters") or [])
    ]
    return {
        "id": info["id"],
        "titulo": info.get("title") or info["id"],
        "canal": info.get("channel") or info.get("uploader") or "",
        "duracao": info.get("duration") or 0,
        "url": info.get("webpage_url") or f"https://www.youtube.com/watch?v={info['id']}",
        "idioma": info.get("language"),
        "capitulos": capitulos,
    }


def baixar_audio(url: str, pasta: Path) -> Path:
    """Baixa só o áudio, no formato original (m4a/webm). Não precisa de FFmpeg."""
    pasta.mkdir(parents=True, exist_ok=True)
    opcoes = {
        **opcoes_base(),
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": str(pasta / "%(id)s.%(ext)s"),
    }
    log.info("Baixando áudio...")
    try:
        with yt_dlp.YoutubeDL(opcoes) as ydl:
            info = ydl.extract_info(url, download=True)
            caminho = Path(ydl.prepare_filename(info))
    except DownloadError as erro:
        raise ErroDownload(_explicar_erro(erro)) from erro
    if not caminho.exists():
        raise ErroDownload(f"O download terminou, mas o arquivo não foi encontrado: {caminho}")
    return caminho
