"""Interface de linha de comando.  Uso: python main.py "<url>" [opções]"""
from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import replace
from pathlib import Path

from config import Config
from erros import ErroApp
from logger import configurar_logging
from pipeline import processar_video


def criar_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="yt-summarizer",
        description="Resume um vídeo do YouTube a partir da URL.",
    )
    p.add_argument("url", help="link do vídeo (use aspas no PowerShell)")
    p.add_argument("-m", "--modelo", help="modelo do Gemini (padrão: GEMINI_MODEL do .env)")
    p.add_argument("-i", "--idioma", help="idioma falado no vídeo, ex.: pt, en (padrão: automático)")
    p.add_argument("-w", "--whisper", choices=["tiny", "base", "small", "medium", "large-v3"],
                   help="tamanho do modelo Whisper (só usado se não houver legenda)")
    p.add_argument("--forcar-whisper", action="store_true", help="ignora as legendas e transcreve o áudio")
    p.add_argument("--sem-capitulos", action="store_true", help="não separa o resumo por capítulos")
    p.add_argument("--sem-cache", action="store_true", help="ignora a transcrição guardada em cache")
    p.add_argument("--palavras-bloco", type=int, help="tamanho máximo (em palavras) de cada bloco enviado ao modelo")
    p.add_argument("-o", "--saida", type=Path, help="arquivo .md de saída (padrão: downloads/<id>.resumo.md)")
    p.add_argument("-v", "--verbose", action="store_true", help="mostra mensagens detalhadas (debug)")
    return p


def aplicar_argumentos(cfg: Config, args: argparse.Namespace) -> Config:
    """A linha de comando tem prioridade sobre o .env."""
    mudancas: dict = {}
    if args.modelo:
        mudancas["modelo_llm"] = args.modelo
    if args.idioma:
        mudancas["idioma_video"] = args.idioma
    if args.whisper:
        mudancas["whisper_modelo"] = args.whisper
    if args.forcar_whisper:
        mudancas["usar_legendas"] = False
    if args.sem_capitulos:
        mudancas["usar_capitulos"] = False
    if args.sem_cache:
        mudancas["usar_cache"] = False
    if args.palavras_bloco:
        mudancas["palavras_por_bloco"] = args.palavras_bloco
    if args.saida:
        mudancas["arquivo_saida"] = args.saida
    if args.verbose:
        mudancas["verbose"] = True
    return replace(cfg, **mudancas)


def main(argv: list[str] | None = None) -> int:
    # Evita erros de acentuação no terminal do Windows
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")

    args = criar_parser().parse_args(argv)
    cfg = aplicar_argumentos(Config.do_ambiente(), args)
    caminho_log = configurar_logging(cfg.pasta_logs, cfg.verbose)
    log = logging.getLogger("main")

    try:
        destino, documento = processar_video(args.url, cfg)
    except ErroApp as erro:
        log.error("Erro: %s", erro)
        log.debug("Detalhes técnicos:", exc_info=True)
        return 1
    except KeyboardInterrupt:
        log.warning("Interrompido pelo usuário.")
        return 130
    except Exception:
        log.error("Erro inesperado. Os detalhes técnicos estão em %s", caminho_log)
        log.debug("Traceback:", exc_info=True)
        return 2

    print(documento)
    log.info("Resumo salvo em %s", destino)
    return 0


if __name__ == "__main__":
    sys.exit(main())
