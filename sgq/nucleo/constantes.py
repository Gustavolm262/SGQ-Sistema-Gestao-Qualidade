"""Caminhos (BASE, STATIC, DADOS), limites (tamanho máximo de ficheiro/JSON, duração da sessão, horizonte das tarefas periódicas), nome do cookie e a configuração em uso (CFG, preenchida no arranque)."""

import os
import re
from sgq.nucleo import config

# Em Windows, um programa de consola lançado por este servidor (node, pg_dump, openssl…) abre uma janela preta se o servidor não tiver consola própria; esta opção impede-o.
SEM_JANELA = {"creationflags": 0x08000000} if os.name == "nt" else {}


# pasta do projeto (onde está o server.py): sgq/nucleo/constantes.py -> sobe três níveis
BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

STATIC = os.path.join(BASE, "static")

DADOS = os.path.join(BASE, "dados")

DB = os.path.join(DADOS, "sgi.db")

MAX_FICHEIRO = 200 * 1024 * 1024  # 200 MB por ficheiro

MAX_JSON = 20 * 1024 * 1024

SESSAO_HORAS = 12  # a sessão caduca ao fim destas horas

HORIZONTE_MESES = 12  # as tarefas periódicas são criadas com esta antecedência (12 meses)

CFG = dict(config.OMISSAO)  # configuração em uso (preenchida no arranque; ver config.py)

COOKIE = "sgi_sessao"

PBKDF2_ITER = 240000

RE_USER = re.compile(r"^[A-Za-z0-9._-]{3,40}$")
