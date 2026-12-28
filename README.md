# YouTube Summarizer

Script em Python que recebe a URL de um vídeo do YouTube e gera um resumo em português.

O fluxo busca primeiro uma legenda do YouTube e, quando não há uma utilizável (ou quando solicitado), baixa o áudio para transcrevê-lo localmente com Whisper. Depois, gera o resumo com Gemini:

```
URL  →  [1] obter legenda ou áudio  →  [2] transcrever se necessário  →  [3] resumir  →  resumo
               (yt-dlp)                    (faster-whisper)              (Gemini)
```

As etapas ficam em módulos separados, e a transcrição é armazenada em cache para reutilização.

---

## Sumário

1. [Requisitos](#1-requisitos)
2. [Instalação (passo a passo)](#2-instalação-passo-a-passo)
3. [Bibliotecas usadas](#3-bibliotecas-usadas)
4. [Como rodar](#4-como-rodar)
   - [Guia das flags do yt-summarizer](#guia-das-flags-do-yt-summarizer)
5. [Estrutura e o que cada arquivo faz](#5-estrutura-e-o-que-cada-arquivo-faz)
6. [O que ajustar em cada caso](#6-o-que-ajustar-em-cada-caso)
7. [Erros comuns explicados](#7-erros-comuns-explicados)
8. [Próximas melhorias](#8-próximas-melhorias)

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
| `yt-dlp` | Obtém metadados, legendas e, quando necessário, o áudio do vídeo | 1 |
| `faster-whisper` | Transcreve o áudio localmente quando não há legenda utilizável | 2 |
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

Se for necessário usar o Whisper, na primeira execução ele baixa o modelo (~500 MB para `small`), então demora mais. Depois o modelo fica em cache.

**Saídas geradas** na pasta `downloads/` (ou na pasta definida por `DOWNLOADS_DIR`):

- `<id>.m4a` (ou `.webm`): o áudio baixado quando o Whisper é usado
- `<id>.cache.json`: a transcrição e os metadados usados no cache
- `<id>.resumo.md`: o resumo final

Se você rodar de novo no mesmo vídeo, a transcrição é reaproveitada e só o resumo é gerado outra vez. A legenda baixada é removida depois de ser lida; sua transcrição fica no cache JSON.

**Dica:** teste primeiro com um vídeo curto (2-3 minutos).

### Guia das flags do yt-summarizer

#### Sintaxe básica

```powershell
python main.py "URL_DO_VIDEO" [flags]
```

- Coloque a URL **sempre entre aspas**. No PowerShell, o `&` de URLs com parâmetros quebra o comando sem elas.
- As flags podem vir antes ou depois da URL.
- Para ver a lista de opções: `python main.py --help`.
- Para quebrar o comando em várias linhas no PowerShell, use a crase `` ` `` no fim de cada linha continuada.

#### Resumo rápido

| Flag | Abreviação | Recebe | O que faz |
|---|---|---|---|
| `--modelo` | `-m` | nome do modelo | Escolhe o modelo do Gemini |
| `--idioma` | `-i` | código, como `pt` ou `en` | Informa o idioma falado no vídeo |
| `--whisper` | `-w` | `tiny`, `base`, `small`, `medium` ou `large-v3` | Escolhe o tamanho do modelo Whisper |
| `--forcar-whisper` | — | nada | Ignora as legendas e transcreve o áudio |
| `--sem-capitulos` | — | nada | Não separa o resumo por capítulos |
| `--sem-cache` | — | nada | Não reutiliza a transcrição guardada |
| `--palavras-bloco` | — | número positivo | Define o máximo de palavras por bloco enviado ao modelo |
| `--saida` | `-o` | caminho `.md` | Escolhe onde salvar o resumo |
| `--verbose` | `-v` | nada | Mostra mensagens detalhadas no terminal |

#### Cada flag em detalhe

##### `-m` / `--modelo`

Troca o modelo apenas nesta execução, sem alterar o `.env`.

```powershell
python main.py "URL" -m gemini-2.5-flash
```

Use para trocar um modelo que não está disponível para sua conta ou comparar resultados. O nome precisa corresponder a um modelo disponível para sua chave da API.

##### `-i` / `--idioma`

Indica em que idioma o vídeo é **falado**. Ajuda a escolher a legenda e informa o idioma ao Whisper.

```powershell
python main.py "URL" -i pt
python main.py "URL" -i en
```

Isso **não** muda o idioma do resumo. Por padrão, ele é gerado em português do Brasil; para alterá-lo, configure `IDIOMA_RESUMO` no `.env` (não há uma flag para isso).

##### `-w` / `--whisper`

Escolhe o tamanho do modelo de transcrição. Só tem efeito quando o programa usa o Whisper, por exemplo, se não houver legenda ou se `--forcar-whisper` for informado.

```powershell
python main.py "URL" -w base
python main.py "URL" -w medium
```

`tiny` e `base` são mais leves; `small` é o padrão; `medium` e `large-v3` exigem mais recursos e podem ser lentos na CPU.

##### `--forcar-whisper`

Ignora as legendas do YouTube e transcreve o áudio. Pode ser útil quando a legenda tem erros ou está incompleta.

```powershell
python main.py "URL" --forcar-whisper -w small
```

##### `--sem-capitulos`

Não divide o resumo em capítulos, mesmo que o vídeo tenha capítulos. O texto ainda pode ser dividido em blocos se for longo.

```powershell
python main.py "URL" --sem-capitulos
```

Isso costuma reduzir o número de chamadas à API para vídeos com muitos capítulos.

##### `--sem-cache`

O programa guarda a transcrição em `downloads/<id>.cache.json` (ou em `DOWNLOADS_DIR`). Na próxima execução do mesmo vídeo, ela pode ser reutilizada. Esta flag ignora o cache existente e processa a transcrição novamente.

```powershell
python main.py "URL" --sem-cache
```

**Importante:** se já houver cache, `--forcar-whisper`, `-w` e `-i` não alteram a transcrição reutilizada. Combine essas opções com `--sem-cache` para que tenham efeito:

```powershell
python main.py "URL" --sem-cache --forcar-whisper -w medium
```

As opções que afetam apenas o resumo — `-m`, `--sem-capitulos` e `--palavras-bloco` — continuam funcionando com a transcrição em cache.

##### `--palavras-bloco`

Define o máximo de palavras em cada bloco enviado ao modelo (padrão: 8000). Se o texto for maior, o programa resume os blocos e depois combina os resultados.

```powershell
python main.py "URL" --palavras-bloco 4000
```

Um valor menor cria mais chamadas, mas blocos menores; um valor maior tende a reduzir a quantidade de chamadas.

##### `-o` / `--saida`

Escolhe o caminho do arquivo Markdown. As pastas necessárias são criadas automaticamente. Sem esta flag, o arquivo é salvo em `downloads/<id>.resumo.md` (ou na pasta `DOWNLOADS_DIR`).

```powershell
python main.py "URL" -o resumos/aula01.md
```

##### `-v` / `--verbose`

Mostra mensagens técnicas mais detalhadas no terminal, útil para investigar problemas. O arquivo `logs/yt-summarizer.log` (ou a pasta definida por `LOGS_DIR`) registra os detalhes independentemente desta flag.

```powershell
python main.py "URL" -v
```

#### Receitas por situação

**Uso normal**

```powershell
python main.py "URL"
```

**PC com poucos recursos, vídeo sem legenda**

```powershell
python main.py "URL" -w base
```

**Legenda ruim; transcrever novamente com Whisper**

```powershell
python main.py "URL" --sem-cache --forcar-whisper -w medium
```

**Vídeo longo; reduzir o tamanho dos blocos**

```powershell
python main.py "URL" --palavras-bloco 4000
```

**Evitar um resumo separado por capítulos**

```powershell
python main.py "URL" --sem-capitulos
```

**Vídeo em inglês; refazer a transcrição com Whisper**

```powershell
python main.py "URL" --sem-cache --forcar-whisper -i en
```

**Gerar outro resumo usando o cache da transcrição**

```powershell
python main.py "URL" -m outro-modelo -o resumos/versao-b.md
```

**Investigar um erro**

```powershell
python main.py "URL" -v
```

**Combinação de opções**

```powershell
python main.py "URL" `
  --sem-cache --forcar-whisper -w small -i pt `
  --sem-capitulos --palavras-bloco 6000 `
  -m gemini-2.5-flash -o resumos/aula01.md -v
```

#### Flags e arquivo `.env`

Para as configurações equivalentes, a prioridade é **flag > variável de ambiente > `.env` > valor padrão**. Se a mesma variável estiver definida no ambiente do processo e no `.env`, a variável do ambiente tem prioridade.

| Flag | Variável no `.env` |
|---|---|
| `--modelo` | `GEMINI_MODEL` |
| `--idioma` | `IDIOMA_VIDEO` |
| `--whisper` | `WHISPER_MODEL` |
| `--forcar-whisper` | `USAR_LEGENDAS=false` |
| `--sem-capitulos` | `USAR_CAPITULOS=false` |
| `--sem-cache` | `USAR_CACHE=false` |
| `--palavras-bloco` | `PALAVRAS_POR_BLOCO` |

Use o `.env` para as opções que quer manter entre execuções e as flags para exceções pontuais. As flags booleanas desta lista só desativam recursos: por exemplo, não há flag para reativar capítulos se `USAR_CAPITULOS=false` estiver configurado; altere essa variável para reativá-los. A saída e os logs também podem ser direcionados com `DOWNLOADS_DIR` e `LOGS_DIR`.

#### Código de saída

Útil ao chamar o programa a partir de outro script:

| Código | Significado |
|---|---|
| `0` | Sucesso |
| `1` | Erro esperado, como URL indisponível ou falha da API; uma mensagem explica o problema |
| `2` | Erro inesperado; consulte `logs/yt-summarizer.log` |
| `130` | Interrompido com `Ctrl+C` |

Erros de sintaxe ou opções inválidas da linha de comando também são sinalizados pelo `argparse` com código `2`.

---

## 5. Estrutura e o que cada arquivo faz

```
yt-summarizer/
├── .env                 # chave da API e configurações locais (NÃO versionar)
├── .gitignore
├── requirements.txt
├── main.py              # CLI e ponto de entrada
├── config.py            # configurações padrão, .env e ambiente
├── pipeline.py          # orquestra processamento, cache e saída
├── downloader.py        # metadados e download do áudio
├── legendas.py          # seleção e download de legendas do YouTube
├── transcriber.py       # transcrição local com faster-whisper
├── capitulos.py         # agrupa a transcrição por capítulo
├── summarizer.py        # resumos com Gemini
├── erros.py             # exceções esperadas da aplicação
├── logger.py            # mensagens do terminal e arquivo de log
├── utils.py             # funções auxiliares
├── downloads/           # áudio, cache da transcrição e resumos
└── logs/                # arquivo de log (não versionado)
```

| Arquivo | Responsabilidade |
|---|---|
| `main.py` | Interpreta a URL e as flags, carrega as configurações, configura o logging e chama o pipeline. |
| `config.py` | Centraliza os padrões e lê valores do `.env` e das variáveis de ambiente. |
| `pipeline.py` | Busca a legenda ou usa o Whisper, gerencia o cache, gera o resumo e salva o Markdown. |
| `downloader.py` | Usa `yt-dlp` para obter metadados e, quando necessário, baixar o áudio. |
| `legendas.py` | Escolhe uma legenda disponível e converte o formato baixado em segmentos de texto. |
| `transcriber.py` | Carrega o `faster-whisper` sob demanda e transcreve o áudio se necessário. |
| `capitulos.py` | Agrupa segmentos pelos capítulos do vídeo e combina capítulos curtos. |
| `summarizer.py` | Envia textos ou capítulos ao Gemini, dividindo textos longos em blocos e repetindo chamadas temporariamente limitadas. |
| `erros.py` | Define exceções da aplicação com mensagens apresentáveis ao usuário. |
| `logger.py` | Exibe mensagens no terminal e registra detalhes em `logs/yt-summarizer.log`. |
| `utils.py` | Contém operações auxiliares de texto, tempo, links e ID do vídeo. |
| `.env` | Guarda a chave da API e as configurações locais fora do código. |

---

## 6. O que ajustar em cada caso

As opções comuns podem ser configuradas no `.env`; flags equivalentes e exemplos estão no [guia das flags](#guia-das-flags-do-yt-summarizer). Para adaptar o comportamento padrão:

- **Transcrição:** use `WHISPER_MODEL`, `WHISPER_DEVICE` e `WHISPER_COMPUTE_TYPE`. Se usar GPU, configure um ambiente CUDA compatível; caso apareça erro de biblioteca, volte para `WHISPER_DEVICE=cpu`.
- **Idioma do resumo:** configure `IDIOMA_RESUMO`; `IDIOMA_VIDEO` é o idioma falado e serve para selecionar legenda ou orientar o Whisper.
- **Chamadas à API:** `TENTATIVAS_API`, `ESPERA_BASE_API` e `PAUSA_ENTRE_CHAMADAS` controlam tentativas e pausas entre chamadas ao Gemini.
- **Capítulos:** `MIN_PALAVRAS_CAPITULO` controla a quantidade mínima de palavras antes de capítulos curtos serem combinados.
- **Pastas:** `DOWNLOADS_DIR` e `LOGS_DIR` mudam os locais padrão dos arquivos gerados.
- **Origem do vídeo:** o downloader processa apenas o vídeo da URL, não a playlist inteira. Vídeos privados, com restrição de idade ou exclusivos para membros podem exigir autenticação aceita pelo `yt-dlp`.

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
O YouTube desconfiou da requisição. Atualize o `yt-dlp` (`python -m pip install -U yt-dlp`). Se persistir, o `yt-dlp` pode precisar de cookies do navegador.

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
Você configurou `WHISPER_DEVICE=cuda`, mas as bibliotecas CUDA não estão instaladas ou não são compatíveis. Volte para `WHISPER_DEVICE=cpu` e `WHISPER_COMPUTE_TYPE=int8`.

**`MemoryError` ou o Python fecha sozinho durante a transcrição**
Falta de RAM para o modelo escolhido. Use um modelo menor (`small` → `base`).

**Transcrição muito lenta**
É esperado na CPU. Escolha um modelo menor com `-w base` ou configure um dispositivo compatível; veja a seção de [configurações](#6-o-que-ajustar-em-cada-caso).

**Transcrição vazia ou resumo estranho**
O vídeo pode não ter fala (só música) ou estar em outro idioma. Confira os segmentos no arquivo `downloads/<id>.cache.json`. Se o idioma foi detectado errado, use `-i pt` e `--sem-cache` para refazer a transcrição.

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
Você atingiu um limite da API. O código espera e tenta novamente conforme `TENTATIVAS_API` e `ESPERA_BASE_API`. Se persistir, aguarde e tente mais tarde, aumente `PAUSA_ENTRE_CHAMADAS` ou use blocos menores com `--palavras-bloco`.

**`503 UNAVAILABLE` / `The model is overloaded`**
Instabilidade temporária do lado do Google. O código tenta novamente; se persistir, tente de novo em alguns minutos.

**Resumo vazio ou `TypeError` ao salvar o arquivo (`resposta.text` veio `None`)**
O modelo não devolveu texto, por exemplo por bloqueio de segurança ou resposta vazia. Tente novamente ou escolha outro modelo.

**Erro de conexão (`ConnectError`, `getaddrinfo failed`, timeout)**
Sem internet, VPN/proxy ou firewall bloqueando. Teste o acesso no navegador e tente de novo.

---

## 8. Próximas melhorias

O projeto já tem CLI com flags, seleção de legendas, transcrição com Whisper, cache, resumos em blocos e agrupamento por capítulos. Possíveis evoluções incluem:

1. Permitir perguntas sobre o vídeo usando a transcrição como contexto.
2. Criar uma interface web com Streamlit ou FastAPI.
3. Processar playlists inteiras e gerar um relatório por vídeo.
4. Oferecer uma opção para remover automaticamente o áudio baixado depois da transcrição.