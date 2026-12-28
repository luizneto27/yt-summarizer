"""Etapa 3: resumo com o Gemini. Inclui resumo em blocos (ideia 3) e por capítulos (ideia 2)."""
from __future__ import annotations

import logging
import os
import time

from config import Config
from erros import ErroResumo
from utils import dividir_em_blocos, formatar_tempo, link_no_tempo

log = logging.getLogger(__name__)

# ----------------------------------------------------------------------------
# Prompts (edite à vontade). {idioma} é preenchido com Config.idioma_resumo.
# ----------------------------------------------------------------------------
_AVISO = (
    "A transcrição vem de reconhecimento de fala ou legendas automáticas e pode ter erros; "
    "corrija nomes óbvios com bom senso, mas não invente nada que não esteja no texto."
)

PROMPT_RESUMO = (
    "Você resume transcrições de vídeos do YouTube. Responda em {idioma}. " + _AVISO + "\n"
    "Estruture a resposta em Markdown assim:\n"
    "## Visão geral\n(2 a 3 frases)\n\n"
    "## Pontos principais\n(tópicos)\n\n"
    "## Conclusões\n(conclusões ou ações práticas, se houver)"
)

PROMPT_CAPITULO = (
    "Você resume um capítulo de um vídeo do YouTube. Responda em {idioma}. " + _AVISO + "\n"
    "Escreva de 3 a 6 tópicos curtos em Markdown (começando com '- '). "
    "Não escreva título nem introdução."
)

PROMPT_VISAO_GERAL = (
    "A seguir estão os resumos dos capítulos de um vídeo. Responda em {idioma}, em Markdown. "
    "Escreva uma visão geral de 3 a 4 frases e, depois, uma lista com as 3 a 6 principais conclusões. "
    "Não repita os resumos dos capítulos."
)

PROMPT_PARCIAL = (
    "Você recebe UMA PARTE de uma transcrição longa. Responda em {idioma}. " + _AVISO + "\n"
    "Resuma em tópicos detalhados, preservando fatos, números e nomes próprios."
)

PROMPT_UNIAO = (
    "\n\nATENÇÃO: o conteúdo a seguir não é a transcrição, e sim resumos de partes consecutivas "
    "do mesmo material. Una-os em um único resumo coerente, sem repetições."
)

_TEMPORARIOS = {429, 500, 502, 503, 504}
_cliente_cache = None


# ----------------------------------------------------------------------------
# Chamada ao modelo (com retry e mensagens de erro claras)
# ----------------------------------------------------------------------------
def _cliente():
    global _cliente_cache
    if _cliente_cache is None:
        if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
            raise ErroResumo(
                "Chave da API não encontrada. Crie o arquivo .env na pasta do projeto com a linha "
                "GEMINI_API_KEY=sua-chave (sem aspas e sem espaços)."
            )
        from google import genai

        _cliente_cache = genai.Client()
    return _cliente_cache


def _explicar_erro_api(erro, cfg: Config) -> str:
    codigo = getattr(erro, "code", None)
    msg = getattr(erro, "message", None) or str(erro)
    if codigo == 400 and "api key" in msg.lower():
        return "Chave da API inválida. Confira o GEMINI_API_KEY no .env (sem aspas, sem espaços)."
    if codigo == 400:
        return f"A API recusou a requisição (400): {msg}"
    if codigo == 403:
        return "Sem permissão para usar a API (403). A chave pode ter sido revogada ou ser de outro projeto."
    if codigo == 404:
        return (f"Modelo '{cfg.modelo_llm}' não encontrado (404). "
                "Troque GEMINI_MODEL no .env por um modelo disponível para você.")
    if codigo == 429:
        return ("Limite de uso da API atingido (429), mesmo após novas tentativas. "
                "Espere alguns minutos, aumente PAUSA_ENTRE_CHAMADAS no .env ou use um modelo mais leve.")
    if codigo in (500, 502, 503, 504):
        return f"A API do Gemini está instável ({codigo}). Tente novamente em alguns minutos."
    return f"Erro da API ({codigo}): {msg}"


def _pausa(cfg: Config) -> None:
    if cfg.pausa_entre_chamadas > 0:
        time.sleep(cfg.pausa_entre_chamadas)


def _gerar(instrucoes: str, conteudo: str, cfg: Config) -> str:
    from google.genai import types
    from google.genai.errors import APIError

    cliente = _cliente()
    for tentativa in range(1, cfg.tentativas_api + 1):
        try:
            resposta = cliente.models.generate_content(
                model=cfg.modelo_llm,
                contents=conteudo,
                config=types.GenerateContentConfig(system_instruction=instrucoes),
            )
        except APIError as erro:
            codigo = getattr(erro, "code", None)
            if codigo in _TEMPORARIOS and tentativa < cfg.tentativas_api:
                espera = cfg.espera_base_api * tentativa
                log.warning("API ocupada ou com limite atingido (erro %s). "
                            "Nova tentativa em %ds (%d/%d)...", codigo, espera, tentativa, cfg.tentativas_api)
                time.sleep(espera)
                continue
            raise ErroResumo(_explicar_erro_api(erro, cfg)) from erro
        except Exception as erro:
            raise ErroResumo(f"Falha de conexão com a API: {erro}") from erro

        texto = (resposta.text or "").strip()
        if not texto:
            raise ErroResumo("O modelo devolveu uma resposta vazia (pode ter sido bloqueada pelos filtros "
                             "de segurança). Tente de novo ou use outro modelo.")
        return texto
    raise ErroResumo("Não foi possível obter resposta do modelo.")


# ----------------------------------------------------------------------------
# Estratégias de resumo
# ----------------------------------------------------------------------------
def resumir_texto(texto: str, cfg: Config, instrucao: str | None = None) -> str:
    """Resume um texto. Se for grande demais, divide em blocos e junta os resumos (map-reduce)."""
    instrucao = (instrucao or PROMPT_RESUMO).format(idioma=cfg.idioma_resumo)
    blocos = dividir_em_blocos(texto, cfg.palavras_por_bloco)

    if len(blocos) == 1:
        return _gerar(instrucao, f"Transcrição:\n\n{texto}", cfg)

    log.info("Texto longo: dividido em %d blocos.", len(blocos))
    parciais = []
    for n, bloco in enumerate(blocos, 1):
        log.info("Resumindo bloco %d/%d...", n, len(blocos))
        parciais.append(_gerar(PROMPT_PARCIAL.format(idioma=cfg.idioma_resumo),
                               f"Parte {n} de {len(blocos)}:\n\n{bloco}", cfg))
        _pausa(cfg)
    log.info("Unindo os resumos parciais...")
    return _gerar(instrucao + PROMPT_UNIAO, "\n\n---\n\n".join(parciais), cfg)


def resumir_por_capitulos(grupos: list[dict], video_id: str, cfg: Config) -> str:
    """Um resumo por capítulo (com link no tempo) + uma visão geral no topo."""
    partes = []
    for n, grupo in enumerate(grupos, 1):
        log.info("Resumindo capítulo %d/%d: %s", n, len(grupos), grupo["titulo"])
        resumo = resumir_texto(grupo["texto"], cfg, instrucao=PROMPT_CAPITULO)
        partes.append((grupo, resumo))
        _pausa(cfg)

    log.info("Gerando a visão geral...")
    base = "\n\n".join(f"{g['titulo']}:\n{r}" for g, r in partes)
    visao = _gerar(PROMPT_VISAO_GERAL.format(idioma=cfg.idioma_resumo), base, cfg)

    linhas = ["## Visão geral", "", visao, "", "## Capítulos", ""]
    for grupo, resumo in partes:
        tempo = formatar_tempo(grupo["inicio"])
        linhas += [f"### [{tempo}]({link_no_tempo(video_id, grupo['inicio'])}) {grupo['titulo']}", "", resumo, ""]
    return "\n".join(linhas).strip()
