from pathlib import Path
import yt_dlp

def baixar_audio(url: str, pasta: str = "downloads") -> Path:
    Path(pasta).mkdir(exist_ok=True)
    opcoes = {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": f"{pasta}/%(id)s.%(ext)s",
        "noplaylist": True,
        "quiet": True,
    }
    with yt_dlp.YoutubeDL(opcoes) as ydl:
        info = ydl.extract_info(url, download=True)
        return Path(ydl.prepare_filename(info))