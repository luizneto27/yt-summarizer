import sys
from pathlib import Path
from downloader import baixar_audio
from transcriber import transcrever
from summarizer import resumir

# Evita erros de acentuação no terminal do Windows
sys.stdout.reconfigure(encoding="utf-8")

def main(url: str):
    print("Baixando áudio...")
    audio = baixar_audio(url)

    arquivo_txt = audio.with_suffix(".txt")
    if arquivo_txt.exists(): # cache da transcrição
        print("Transcrição em cache, pulando...")
        texto = arquivo_txt.read_text(encoding="utf-8")
    else:
        print("Transcrevendo (pode demorar)...")
        texto = transcrever(audio)
        arquivo_txt.write_text(texto, encoding="utf-8")

    print("Gerando resumo...\n")
    resumo = resumir(texto)
    print(resumo)
    audio.with_suffix(".resumo.md").write_text(resumo, encoding="utf-8")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('Uso: python main.py "<url_do_video>"')
    main(sys.argv[1])