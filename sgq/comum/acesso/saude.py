"""Manutenção › Geral › Saúde do sistema: versão, tempo ligado, disco, base de dados, último backup e erros recentes, numa só vista."""
import datetime
import os
import shutil

from sgq.nucleo import bd
from sgq.nucleo.constantes import DADOS


def _um(c, sql):
    try:
        r = c.execute(sql).fetchone()
        return r[0] if r else None
    except Exception:
        return None


def estado_saude(c):
    from sgq.nucleo.copias import listar_copias
    from sgq.nucleo.diagnostico import resumo_erros
    from sgq.nucleo.versao import INICIO_SERVIDOR, VERSAO
    agora = datetime.datetime.now()
    seg = int((agora - INICIO_SERVIDOR).total_seconds())
    try:
        du = shutil.disk_usage(DADOS if os.path.isdir(DADOS) else os.path.dirname(DADOS))
        disco = {"livre": du.free, "total": du.total}
    except OSError:
        disco = {"livre": None, "total": None}
    banco = {"motor": "PostgreSQL" if bd.usa_postgres() else "SQLite", "tamanho": None, "ligacoes": None, "maximo": None}
    if bd.usa_postgres():
        banco["tamanho"] = _um(c, "SELECT pg_database_size(current_database())")
        banco["ligacoes"] = _um(c, "SELECT COUNT(*) FROM pg_stat_activity WHERE datname=current_database()")
        try:
            banco["maximo"] = int(_um(c, "SHOW max_connections"))
        except (TypeError, ValueError):
            pass
    copias = listar_copias()
    ultima = copias[0]["em"] if copias else ""
    r = resumo_erros(dias=1)
    return {"versao": VERSAO, "ligadoHa": seg, "inicio": INICIO_SERVIDOR.strftime("%Y-%m-%d %H:%M:%S"), "disco": disco, "banco": banco,
            "backup": {"ultima": ultima, "n": len(copias)}, "erros": {"programa": r["erros"], "ambiente": r["ambiente"], "avisos": r["avisos"]}}
