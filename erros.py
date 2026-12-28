"""Erros "esperados" do projeto: carregam uma mensagem amigável para o usuário."""


class ErroApp(Exception):
    """Base de todos os erros esperados."""


class ErroDownload(ErroApp):
    """Falha ao obter informações, áudio ou legenda do vídeo."""


class ErroTranscricao(ErroApp):
    """Falha ao transcrever o áudio."""


class ErroResumo(ErroApp):
    """Falha ao gerar o resumo com o modelo de linguagem."""
