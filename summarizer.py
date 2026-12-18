import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
cliente = OpenAI()  # lê OPENAI_API_KEY do ambiente

INSTRUCOES = """Você resume transcrições de vídeos do YouTube em português.
Estruture a resposta assim:
1. Visão geral em 2-3 frases
2. Pontos principais em tópicos
3. Conclusões ou ações práticas, se houver"""

def resumir(transcricao: str, modelo: str | None = None) -> str:
    modelo = modelo or os.getenv("OPENAI_MODEL", "gpt-5.6")
    resposta = cliente.responses.create(
        model=modelo,
        instructions=INSTRUCOES,
        input=f"Transcrição:\n\n{transcricao}",
    )
    return resposta.output_text