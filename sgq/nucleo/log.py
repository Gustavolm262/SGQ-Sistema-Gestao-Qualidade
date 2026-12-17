"""Ficheiro de registo (log) rotativo do servidor."""

import logging.handlers
import os
import sys
import threading
import traceback


LOG = logging.getLogger("sgq")


def iniciar_log():
    """Regista o que se passa em dados/servidor.log (1 MB por ficheiro, guarda os 3 anteriores). Serve para descobrir
    erros quando o servidor corre oculto, sem janela."""
    try:
        os.makedirs(DADOS, exist_ok=True)
        h = logging.handlers.RotatingFileHandler(os.path.join(DADOS, "servidor.log"), maxBytes=1000000, backupCount=3, encoding="utf-8")
    except OSError:
        return
    h.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S"))
    LOG.addHandler(h)
    LOG.setLevel(logging.INFO)
    LOG.propagate = False

    def _grave(tipo, valor, tb):
        LOG.critical("Erro não tratado:\n%s", "".join(traceback.format_exception(tipo, valor, tb)))
    sys.excepthook = _grave
    threading.excepthook = lambda a: _grave(a.exc_type, a.exc_value, a.exc_traceback)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.constantes import DADOS
