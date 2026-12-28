"""Orquestra as etapas. Foi separado do main.py para poder ser chamado por outras interfaces (menu, app...)."""
from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from capitulos import agrupar_por_capitulo
from config import Config
from downloader import baixar_audio, extrair_meta, obter_info
from legendas import baixar_legenda
from summarizer import resumir_por_capitulos, resumir_texto
from transcriber import transcrever
from utils import extrair_id_video, formatar_tempo, texto_dos_segmentos

log = logging.getLogger(__name__)

VERSAO_CACHE = 1

def _caminho_cache(cfg: Config, video_id: str) -> Path:
    return cfg.pasta_saida / f"{video_id}.cache.json"


def _ler_cache(cfg: Config, video_id: str) -> dict | None:
    caminho = _caminho_cache(cfg, video_id)
    if not caminho.exists():
        return None
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as erro:
        log.warning("Cache ilegível (%s); vou refazer.", erro)
        return None
    return dados if dados.get("versao") == VERSAO_CACHE else None


def _salvar_cache(cfg: Config, meta: dict, fonte: str, segmentos: list[dict]) -> None:
    dados = {"versao": VERSAO_CACHE, "meta": meta, "fonte": fonte, "segmentos": segmentos}
    _caminho_cache(cfg, meta["id"]).write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")


# --- etapas --------------------------------------------------------------------
def _obter_transcricao(url: str, info: dict, meta: dict, cfg: Config) -> tuple[list[dict], str]:
    """Legenda do YouTube primeiro; se não der, baixa o áudio e usa o Whisper."""
    if cfg.usar_legendas:
        resultado = baixar_legenda(url, info, cfg.pasta_saida, cfg.idioma_video)
        if resultado:
            segmentos, codigo = resultado
            return segmentos, f"legenda do YouTube ({codigo})"

    audio = baixar_audio(url, cfg.pasta_saida)
    segmentos, idioma = transcrever(audio, cfg, cfg.idioma_video, meta["duracao"])
    return segmentos, f"Whisper {cfg.whisper_modelo} ({idioma})"


def _gerar_corpo(segmentos: list[dict], meta: dict, cfg: Config) -> str:
    if cfg.usar_capitulos and len(meta["capitulos"]) >= 2:
        grupos = agrupar_por_capitulo(segmentos, meta["capitulos"], cfg.min_palavras_capitulo)
        if len(grupos) >= 2:
            log.info("Usando os %d capítulos do vídeo.", len(grupos))
            return resumir_por_capitulos(grupos, meta["id"], cfg)
    return resumir_texto(texto_dos_segmentos(segmentos), cfg)


def _montar_documento(meta: dict, fonte: str, cfg: Config, corpo: str) -> str:
    cabecalho = [
        f"# {meta['titulo']}",
        "",
        f"- **Canal:** {meta['canal'] or 'desconhecido'}",
        f"- **Duração:** {formatar_tempo(meta['duracao'])}",
        f"- **Link:** {meta['url']}",
        f"- **Transcrição:** {fonte}",
        f"- **Modelo de resumo:** {cfg.modelo_llm}",
        f"- **Gerado em:** {datetime.now():%d/%m/%Y %H:%M}",
        "",
        "---",
        "",
    ]
    return "\n".join(cabecalho) + "\n" + corpo + "\n"


# --- função principal ----------------------------------------------------------
def processar_video(url: str, cfg: Config) -> tuple[Path, str]:
    """URL -> (caminho do arquivo .md, texto do documento)."""
    cfg.pasta_saida.mkdir(parents=True, exist_ok=True)

    dados = None
    video_id = extrair_id_video(url)
    if cfg.usar_cache and video_id:
        dados = _ler_cache(cfg, video_id)

    if dados:
        meta, fonte, segmentos = dados["meta"], dados["fonte"], dados["segmentos"]
        log.info("Transcrição encontrada no cache: %s", meta["titulo"])
    else:
        info = obter_info(url)
        meta = extrair_meta(info)
        log.info("Vídeo: %s (%s)", meta["titulo"], formatar_tempo(meta["duracao"]))
        segmentos, fonte = _obter_transcricao(url, info, meta, cfg)
        _salvar_cache(cfg, meta, fonte, segmentos)

    corpo = _gerar_corpo(segmentos, meta, cfg)
    documento = _montar_documento(meta, fonte, cfg, corpo)

    destino = cfg.arquivo_saida or (cfg.pasta_saida / f"{meta['id']}.resumo.md")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(documento, encoding="utf-8")
    return destino, documento
