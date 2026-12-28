"""Ideia 2: agrupar a transcrição pelos capítulos do vídeo."""
from __future__ import annotations
from utils import contar_palavras


def agrupar_por_capitulo(segmentos: list[dict], capitulos: list[dict], min_palavras: int = 150) -> list[dict]:
    """Devolve [{'titulo', 'inicio', 'texto'}, ...], um item por capítulo.

    Capítulos curtos demais (menos de `min_palavras`) são fundidos com o vizinho,
    para não gastar uma chamada da API num trecho de 10 segundos.
    """
    if not capitulos:
        return []

    capitulos = sorted(capitulos, key=lambda c: c["inicio"])
    grupos = [{"titulo": c["titulo"], "inicio": c["inicio"], "partes": []} for c in capitulos]

    for seg in segmentos:
        indice = 0
        for i, cap in enumerate(capitulos):
            if seg["inicio"] >= cap["inicio"]:
                indice = i
            else:
                break
        grupos[indice]["partes"].append(seg["texto"])

    brutos = [{"titulo": g["titulo"], "inicio": g["inicio"], "texto": " ".join(g["partes"])} for g in grupos]

    resultado: list[dict] = []
    pendente = None
    for grupo in brutos:
        if pendente:
            grupo = {
                "titulo": f"{pendente['titulo']} / {grupo['titulo']}",
                "inicio": pendente["inicio"],
                "texto": f"{pendente['texto']} {grupo['texto']}".strip(),
            }
            pendente = None
        if contar_palavras(grupo["texto"]) < min_palavras:
            pendente = grupo
        else:
            resultado.append(grupo)

    if pendente:
        if resultado:
            ultimo = resultado[-1]
            ultimo["titulo"] = f"{ultimo['titulo']} / {pendente['titulo']}"
            ultimo["texto"] = f"{ultimo['texto']} {pendente['texto']}".strip()
        else:
            resultado.append(pendente)
    return resultado
