"""Logging: mensagens curtas no terminal, histórico detalhado em logs/yt-summarizer.log."""
from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

_BIBLIOTECAS_BARULHENTAS = (
    "httpx", "httpcore", "urllib3", "faster_whisper", "huggingface_hub",
    "google_genai", "google.auth", "asyncio", "filelock",
)


def configurar_logging(pasta_logs: Path, verbose: bool = False) -> Path:
    pasta_logs.mkdir(parents=True, exist_ok=True)
    caminho_log = pasta_logs / "yt-summarizer.log"

    raiz = logging.getLogger()
    raiz.handlers.clear()
    raiz.setLevel(logging.DEBUG)

    console = logging.StreamHandler(sys.stderr)
    console.setLevel(logging.DEBUG if verbose else logging.INFO)
    console.setFormatter(logging.Formatter("%(message)s"))

    arquivo = RotatingFileHandler(caminho_log, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    arquivo.setLevel(logging.DEBUG)
    arquivo.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"))

    raiz.addHandler(console)
    raiz.addHandler(arquivo)

    for nome in _BIBLIOTECAS_BARULHENTAS:
        logging.getLogger(nome).setLevel(logging.WARNING)

    return caminho_log
