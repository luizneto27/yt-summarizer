# YouTube Summarizer

Script em Python que recebe a URL de um vídeo do YouTube e gera um resumo em português.

O fluxo tem 3 etapas independentes:

```
URL  →  [1] baixar áudio  →  [2] transcrever  →  [3] resumir com IA  →  resumo
        (yt-dlp)             (faster-whisper)      (Gemini)
```

Cada etapa fica em um arquivo próprio, então é possível trocar uma peça (por exemplo, o provedor de IA) sem mexer no resto.

---

## Sumário

1. [Requisitos](#1-requisitos)
2. [Instalação (passo a passo)](#2-instalação-passo-a-passo)
3. [Bibliotecas usadas](#3-bibliotecas-usadas)
4. [Como rodar](#4-como-rodar)
5. [Estrutura e o que cada arquivo faz](#5-estrutura-e-o-que-cada-arquivo-faz)
6. [O que ajustar em cada caso](#6-o-que-ajustar-em-cada-caso)
7. [Erros comuns explicados](#7-erros-comuns-explicados)
8. [Ideias para evoluir](#8-ideias-para-evoluir)

---

## 1. Requisitos

- **Windows 11** (os comandos abaixo são do PowerShell)
- **Python 3.14**
- Espaço em disco: ~500 MB para o modelo de transcrição `small`, mais o áudio dos vídeos

O **FFmpeg não é necessário**: o projeto baixa o áudio no formato original (m4a/webm) e o `faster-whisper` o decodifica sozinho.

---

## 2. Instalação (passo a passo)

### 2.1 Criar a pasta e o ambiente virtual

```powershell
py -3.14 -m venv .venv
.venv\Scripts\Activate.ps1
```

Quando funcionar, o prompt mostra `(.venv)` no início. Confirme com:

```powershell
python --version
```

Se o PowerShell bloquear a ativação ("execução de scripts desabilitada"), rode uma vez:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

e ative o ambiente de novo.

### 2.2 Instalar as dependências

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Ou manualmente:

```powershell
python -m pip install yt-dlp faster-whisper google-genai python-dotenv
```

---

## 3. Bibliotecas usadas

| Biblioteca | Para que serve | Etapa |
|---|---|---|
| `yt-dlp` | Baixa o áudio do vídeo a partir da URL | 1 |
| `faster-whisper` | Transcreve o áudio em texto, rodando localmente (grátis) | 2 |
| `google-genai` | SDK oficial para chamar o Gemini | 3 |
| `python-dotenv` | Lê a chave de API do arquivo `.env` | 3 |

Dica: o YouTube muda com frequência e versões antigas do `yt-dlp` quebram. Se o download parar de funcionar, a primeira coisa a fazer é:

```powershell
python -m pip install -U yt-dlp
```

---

## 4. Como rodar

Com o ambiente virtual ativo:

```powershell
python main.py "https://www.youtube.com/watch?v=ID_DO_VIDEO"
```

Use aspas na URL: o `&` de URLs com playlist quebra o comando no PowerShell sem elas.

Na primeira execução o Whisper baixa o modelo (~500 MB para `small`), então demora mais. Depois fica em cache.

**Saídas geradas** na pasta `downloads/`:

- `<id>.m4a` (ou `.webm`): o áudio baixado
- `<id>.txt`: a transcrição (serve de cache)
- `<id>.resumo.md`: o resumo final

Se você rodar de novo no mesmo vídeo, a transcrição é reaproveitada e só o resumo é gerado outra vez.

**Dica:** teste primeiro com um vídeo curto (2-3 minutos).

---

## 5. Estrutura e o que cada arquivo faz

```
yt-summarizer/
├── .env                 # chave da API e modelo (NÃO versionar)
├── .gitignore
├── requirements.txt
├── main.py              # orquestra as 3 etapas
├── downloader.py        # etapa 1: baixa o áudio
├── transcriber.py       # etapa 2: áudio → texto
├── summarizer.py        # etapa 3: texto → resumo
└── downloads/           # áudios, transcrições e resumos
```

| Arquivo | Responsabilidade |
|---|---|
| `main.py` | Recebe a URL pela linha de comando, chama as etapas em ordem, faz o cache da transcrição e salva o resumo. Também configura a saída em UTF-8 para o terminal do Windows exibir acentos. |
| `downloader.py` | `baixar_audio(url)`: usa o `yt-dlp` para baixar só o áudio (nome do arquivo = ID do vídeo) e devolve o caminho. |
| `transcriber.py` | `transcrever(caminho)`: carrega o modelo Whisper uma única vez e devolve o texto completo. |
| `summarizer.py` | `resumir(texto)`: envia a transcrição ao Gemini com instruções de formato e devolve o resumo. Já tem retry para o erro 429. |
| `.env` | Guarda a chave e o nome do modelo fora do código. |

Os três módulos têm assinaturas simples (`str → Path`, `Path → str`, `str → str`), o que facilita trocar qualquer um deles.

---

## 6. O que ajustar em cada caso

### 6.1 Conforme o seu PC

Tudo isso é no `transcriber.py`, na linha do `WhisperModel(...)`.

**PC fraco (pouca RAM, sem placa de vídeo dedicada):**

```python
_modelo = WhisperModel("base", device="cpu", compute_type="int8")
```

| Modelo | Velocidade (CPU) | Qualidade | RAM aproximada |
|---|---|---|---|
| `tiny` | muito rápido | fraca | ~1 GB |
| `base` | rápido | razoável | ~1 GB |
| `small` | médio | boa (padrão do projeto) | ~2 GB |
| `medium` | lento | muito boa | ~5 GB |
| `large-v3` | muito lento na CPU | melhor | ~10 GB |

Os valores de RAM são aproximados. Se o PC travar ou o Python fechar sozinho, desça um nível.

**PC com placa NVIDIA:**

```python
_modelo = WhisperModel("small", device="cuda", compute_type="float16")
```

Exige as bibliotecas CUDA (cuBLAS e cuDNN) compatíveis instaladas. Se aparecer erro de DLL (veja a seção 8), volte para `device="cpu"`. A GPU acelera muito a transcrição, mas a configuração no Windows costuma dar trabalho.

**Mais velocidade na CPU:** reduzir a busca do decodificador, em `transcribe(...)`:

```python
segmentos, _ = _modelo.transcribe(str(caminho_audio), language=idioma,
                                  vad_filter=True, beam_size=1)
```

**Idioma conhecido:** passar `idioma="pt"` em `transcrever(...)` evita a detecção automática e melhora a precisão em vídeos em português.

### 6.2 Conforme o tamanho do vídeo

| Situação | O que fazer |
|---|---|
| Vídeo curto (até ~30 min) | Nada. O código padrão resolve. |
| Vídeo longo (1h+) | A transcrição demora mais (planeje o tempo) e o texto pode ultrapassar limites de tokens por minuto do plano gratuito. Use o resumo em blocos (abaixo). |
| Vídeo muito longo (3h+) | Resumo em blocos + modelo Whisper menor (`base`/`small`) para a transcrição não levar horas. |
| Vídeo longo, mas só quer uma parte | Baixe só um trecho com a opção `download_ranges` do `yt-dlp` (útil para testes). |

**Resumo em blocos (map-reduce)** para vídeos longos. Adicione ao `summarizer.py`:

```python
def _dividir(texto: str, palavras_por_bloco: int = 8000) -> list[str]:
    palavras = texto.split()
    return [" ".join(palavras[i:i + palavras_por_bloco])
            for i in range(0, len(palavras), palavras_por_bloco)]

def resumir_longo(transcricao: str, palavras_por_bloco: int = 8000) -> str:
    blocos = _dividir(transcricao, palavras_por_bloco)
    if len(blocos) == 1:
        return resumir(transcricao)

    parciais = []
    for n, bloco in enumerate(blocos, 1):
        print(f"Resumindo parte {n}/{len(blocos)}...")
        parciais.append(resumir(bloco))

    juntos = "\n\n---\n\n".join(parciais)
    return resumir("Estes são resumos de partes consecutivas do mesmo vídeo. "
                   "Una-os em um único resumo coerente:\n\n" + juntos)
```

E no `main.py`, troque o import e a chamada:

```python
from summarizer import resumir_longo
...
resumo = resumir_longo(texto)
```

Se o plano gratuito estourar o limite por minuto com vários blocos, coloque um `time.sleep(10)` entre as chamadas do laço.

### 6.3 Conforme a origem do vídeo

- **Vídeo com legendas:** dá para baixar a legenda com o `yt-dlp` (opções `writesubtitles`/`writeautomaticsub` com `skip_download`) e pular o Whisper. É muito mais rápido. Fica como melhoria (seção 9).
- **Playlist:** o `downloader.py` usa `noplaylist=True`, então só o vídeo da URL é baixado. Para processar playlists, seria preciso iterar sobre os itens.
- **Vídeo com restrição de idade, privado ou só para membros:** o `yt-dlp` precisa dos cookies do navegador. Adicione em `opcoes` do `downloader.py`:

```python
"cookiesfrombrowser": ("chrome",),   # ou "firefox", "edge"
```

### 6.4 Trocar de provedor de IA

Só o `summarizer.py` muda. Mantenha a assinatura `resumir(texto) -> str`, troque o SDK (por exemplo `openai` ou `anthropic`), a variável da chave no `.env` e o nome do modelo. O restante do projeto não percebe a diferença.

---

## 7. Erros comuns explicados

### Ambiente e instalação

**`py : O termo 'py' não é reconhecido...` ou `No suitable Python runtime found`**
O Python Launcher não está instalado ou a versão 3.14 não foi encontrada. Rode `py -0` para listar as versões. Se a 3.14 não aparecer, reinstale o Python marcando a opção do launcher, ou use `python -m venv .venv`.

**`...Activate.ps1 cannot be loaded because running scripts is disabled on this system` (PSSecurityException)**
O Windows bloqueia scripts do PowerShell por padrão. Rode `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` e ative de novo.

**`ModuleNotFoundError: No module named 'yt_dlp'` (ou `faster_whisper`, `google`, `dotenv`)**
Quase sempre o ambiente virtual não está ativo (falta o `(.venv)` no prompt) ou as dependências não foram instaladas nele. Ative o venv e rode `python -m pip install -r requirements.txt`.

### Download (yt-dlp)

**`ERROR: [youtube] ...: Sign in to confirm you're not a bot`**
O YouTube desconfiou da requisição. Atualize o `yt-dlp` (`python -m pip install -U yt-dlp`). Se persistir, use os cookies do navegador (seção 7.3).

**`HTTP Error 403: Forbidden`**
O YouTube recusou o download, em geral por versão desatualizada do `yt-dlp`. Atualize. Se continuar, tente de novo mais tarde ou use cookies.

**`Video unavailable` / `Private video` / `This video is not available`**
O vídeo foi removido, é privado, tem bloqueio regional ou exige login. Teste a URL no navegador.

**Aviso: `No supported JavaScript runtime could be found`**
O `yt-dlp` pode exigir um runtime externo de JavaScript (como o Deno) para resolver alguns desafios do YouTube. Se os downloads falharem junto com esse aviso, instale com `winget install DenoLand.Deno` e reabra o terminal. Se o download funcionar, o aviso pode ser ignorado.

**`Unsupported URL` / `is not a valid URL`**
URL incompleta ou sem aspas no PowerShell. Cole a URL inteira entre aspas.

### Transcrição (faster-whisper)

**Aviso do `huggingface_hub` sobre `symlinks` / `cache-system uses symlinks`**
No Windows, sem modo desenvolvedor, o cache do modelo não usa links simbólicos e ocupa um pouco mais de disco. É só um aviso, pode ignorar.

**Primeira execução parece travada**
O modelo está sendo baixado (~500 MB para `small`). Aguarde. Se a conexão cair, rode de novo.

**`Could not load library cudnn_...dll` / `cublas64_12.dll not found` / `CUDA failed`**
Você configurou `device="cuda"`, mas as bibliotecas CUDA não estão instaladas ou não são compatíveis. Volte para `device="cpu", compute_type="int8"`.

**`MemoryError` ou o Python fecha sozinho durante a transcrição**
Falta de RAM para o modelo escolhido. Use um modelo menor (`small` → `base`).

**Transcrição muito lenta**
É esperado na CPU. Reduza o modelo, use `beam_size=1` ou, se tiver GPU NVIDIA, configure CUDA (seção 7.1).

**Transcrição vazia ou resumo estranho**
O vídeo pode não ter fala (só música) ou estar em outro idioma. Confira o `.txt` em `downloads/`. Se o idioma foi detectado errado, force `idioma="pt"`.

### Terminal

**`UnicodeEncodeError: 'charmap' codec can't encode character...`**
O terminal do Windows não usa UTF-8 por padrão e falhou ao imprimir acentos. O `main.py` já tem `sys.stdout.reconfigure(encoding="utf-8")`. Se o erro vier de outro lugar, defina `$env:PYTHONUTF8 = "1"` antes de rodar.

### API do Gemini

**`ValueError: Missing key inputs argument! To use the Google AI API, provide (api_key) arguments...`**
O SDK não encontrou a chave. O `.env` não está na pasta de onde você roda o comando, o nome da variável está errado (`GEMINI_API_KEY`) ou o `load_dotenv()` não foi chamado antes de criar o cliente.

**`400 INVALID_ARGUMENT ... API key not valid`**
Chave errada, com espaço, aspas ou quebra de linha sobrando. Copie de novo, sem aspas, e confira o `.env`.

**`403 PERMISSION_DENIED`**
A chave existe, mas não tem permissão: pode ter sido revogada, pertencer a um projeto restrito ou o serviço não estar disponível para sua conta/região. Crie uma nova chave no AI Studio.

**`404 NOT_FOUND ... model ... is not found`**
O nome em `GEMINI_MODEL` não existe mais ou não está disponível para você. Veja a lista de modelos na documentação e ajuste o `.env`.

**`429 RESOURCE_EXHAUSTED`**
Você passou o limite de requisições ou tokens por minuto (ou o limite do dia) do plano gratuito. O código espera e tenta de novo até 3 vezes. Se persistir: aguarde alguns minutos, use um modelo mais leve, divida em blocos menores (seção 7.2) ou espere a cota diária reiniciar (meia-noite no horário do Pacífico).

**`503 UNAVAILABLE` / `The model is overloaded`**
Instabilidade temporária do lado do Google. Tente novamente em alguns minutos. Se quiser, inclua o código 503 na lógica de retry do `summarizer.py`.

**Resumo vazio ou `TypeError` ao salvar o arquivo (`resposta.text` veio `None`)**
O modelo não devolveu texto, por exemplo por bloqueio de segurança ou resposta vazia. Tente novamente ou outro modelo. Para se proteger, no `summarizer.py` você pode retornar `resposta.text or "(sem resposta do modelo)"`.

**Erro de conexão (`ConnectError`, `getaddrinfo failed`, timeout)**
Sem internet, VPN/proxy ou firewall bloqueando. Teste o acesso no navegador e tente de novo.

---

## 8. Ideias para evoluir

1. **Legendas primeiro:** tentar baixar a legenda do YouTube e só usar o Whisper se não existir.
2. **CLI mais completa** com `argparse`: idioma, tamanho do modelo, tamanho do resumo, modo "tópicos" ou "parágrafo".
3. **Timestamps** nos tópicos do resumo (o Whisper devolve o tempo de cada trecho).
4. **Perguntas sobre o vídeo** (chat usando a transcrição como contexto).
5. **Interface web** com Streamlit ou FastAPI.
6. **Processar playlists** inteiras e gerar um relatório por vídeo.
7. **Limpeza automática** dos áudios baixados depois da transcrição.