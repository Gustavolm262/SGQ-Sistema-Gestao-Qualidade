"""Funções pequenas partilhadas: data/hora atual (agora), somar horas e limpar texto (_txt)."""

import datetime


# ---------------------------------------------------------------- utilitários
def agora():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def daqui_horas(h):
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=h)).strftime("%Y-%m-%d %H:%M:%S")


def _txt(v):
    return "" if v is None else str(v)
