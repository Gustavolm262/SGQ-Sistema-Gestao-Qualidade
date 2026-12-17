"""Funções auxiliares de equipamentos (datas, próxima intervenção preventiva, versão dos dados)."""

import calendar
import datetime


def _eq_data(s, nome):
    """Data AAAA-MM-DD válida, ou None se vazia."""
    s = _txt(s).strip()
    if not s:
        return None
    try:
        if not RE_DATA.match(s):
            raise ValueError
        datetime.date.fromisoformat(s)
    except ValueError:
        raise ValueError("%s: data inválida (use AAAA-MM-DD)." % nome)
    return s


def _eq_proxima(ultima, n, u):
    """Data da próxima intervenção preventiva: a última + n dias/meses/anos (no fim do mês, ajusta ao último dia). None se faltar a data."""
    if not ultima or not n or n < 1 or u not in EQ_UNID:
        return None
    try:
        d = datetime.date.fromisoformat(ultima)
    except ValueError:
        return None
    if u == "d":
        return d + datetime.timedelta(days=n)
    y, m = divmod(d.year * 12 + d.month - 1 + n * (12 if u == "a" else 1), 12)
    m += 1
    return datetime.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _fmt_data(s):
    return "/".join(reversed(s.split("-"))) if s else ""


def _eq_versao(c):
    r = c.execute("SELECT valor FROM meta WHERE chave='equip_versao'").fetchone()
    return int(r[0]) if r else 0


def _bump_equip(c):
    """Sobe a versão dos equipamentos: quem os tiver abertos recarrega sozinho (não mexe na versão dos documentos/tarefas)."""
    c.execute("INSERT INTO meta(chave,valor) VALUES('equip_versao','0') ON CONFLICT(chave) DO NOTHING")
    c.execute("UPDATE meta SET valor=CAST(valor AS INTEGER)+1 WHERE chave='equip_versao'")


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.cadastros.pessoas import RE_DATA
from sgq.maquinas.constantes import EQ_UNID
from sgq.nucleo.util import _txt
