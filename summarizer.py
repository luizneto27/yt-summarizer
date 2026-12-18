import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

load_dotenv()
cliente = genai.Client()  # lê GEMINI_API_KEY do ambiente

INSTRUCOES = """Você resume transcrições de vídeos do YouTube em português.
Estruture a resposta assim:
1. Visão geral em 2-3 frases
2. Pontos principais em tópicos
3. Conclusões ou ações práticas, se houver"""

def resumir(transcricao: str, modelo: str | None = None, tentativas: int = 3) -> str:
    modelo = modelo or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    for i in range(tentativas):
        try:
            resposta = cliente.models.generate_content(
                model=modelo,
                contents=f"Transcrição:\n\n{transcricao}",
                config=types.GenerateContentConfig(system_instruction=INSTRUCOES),
            )
            return resposta.text
        except APIError as erro:
            # 429 = limite do nível gratuito; espera e tenta de novo
            if getattr(erro, "code", None) == 429 and i < tentativas - 1:
                espera = 30 * (i + 1)
                print(f"Limite atingido, aguardando {espera}s...")
                time.sleep(espera)
            else:
                raise