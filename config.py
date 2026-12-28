"""Configuração central. Valores padrão -> sobrescritos pelo .env -> sobrescritos pela linha de comando."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _bool(valor: str | None, padrao: bool) -> bool:
    if valor is None:
        return padrao
    return valor.strip().lower() in {"1", "true", "sim", "yes", "on"}


def _int(valor: str | None, padrao: int) -> int:
    try:
        return int(valor) if valor else padrao
    except ValueError:
        return padrao


def _float(valor: str | None, padrao: float) -> float:
    try:
        return float(valor) if valor else padrao
    except ValueError:
        return padrao


@dataclass
class Config:
    # Pastas
    pasta_saida: Path = Path("downloads")
    pasta_logs: Path = Path("logs")
    arquivo_saida: Path | None = None  # se None: <pasta_saida>/<id>.resumo.md

    # Modelo de linguagem
    modelo_llm: str = "gemini-3.5-flash-lite"
    idioma_resumo: str = "português do Brasil"
    tentativas_api: int = 3
    espera_base_api: int = 30       # segundos (multiplica a cada tentativa)
    pausa_entre_chamadas: float = 4.0  # segundos entre chamadas seguidas (ajuda no plano gratuito)

    # Transcrição
    idioma_video: str | None = None  # None = automático
    whisper_modelo: str = "small"
    whisper_device: str = "cpu"
    whisper_compute: str = "int8"

    # Comportamento
    usar_legendas: bool = True
    usar_capitulos: bool = True
    usar_cache: bool = True
    palavras_por_bloco: int = 8000
    min_palavras_capitulo: int = 150
    verbose: bool = False

    @classmethod
    def do_ambiente(cls) -> "Config":
        """Lê o .env (se existir) e as variáveis de ambiente."""
        load_dotenv()
        p = cls()
        return cls(
            pasta_saida=Path(os.getenv("DOWNLOADS_DIR", str(p.pasta_saida))),
            pasta_logs=Path(os.getenv("LOGS_DIR", str(p.pasta_logs))),
            modelo_llm=os.getenv("GEMINI_MODEL", p.modelo_llm),
            idioma_resumo=os.getenv("IDIOMA_RESUMO", p.idioma_resumo),
            tentativas_api=_int(os.getenv("TENTATIVAS_API"), p.tentativas_api),
            espera_base_api=_int(os.getenv("ESPERA_BASE_API"), p.espera_base_api),
            pausa_entre_chamadas=_float(os.getenv("PAUSA_ENTRE_CHAMADAS"), p.pausa_entre_chamadas),
            idioma_video=os.getenv("IDIOMA_VIDEO") or None,
            whisper_modelo=os.getenv("WHISPER_MODEL", p.whisper_modelo),
            whisper_device=os.getenv("WHISPER_DEVICE", p.whisper_device),
            whisper_compute=os.getenv("WHISPER_COMPUTE_TYPE", p.whisper_compute),
            usar_legendas=_bool(os.getenv("USAR_LEGENDAS"), p.usar_legendas),
            usar_capitulos=_bool(os.getenv("USAR_CAPITULOS"), p.usar_capitulos),
            usar_cache=_bool(os.getenv("USAR_CACHE"), p.usar_cache),
            palavras_por_bloco=_int(os.getenv("PALAVRAS_POR_BLOCO"), p.palavras_por_bloco),
            min_palavras_capitulo=_int(os.getenv("MIN_PALAVRAS_CAPITULO"), p.min_palavras_capitulo),
        )
