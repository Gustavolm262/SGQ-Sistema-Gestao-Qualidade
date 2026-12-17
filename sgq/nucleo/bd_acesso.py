"""Abrir a ligação à base de dados (ligar), nome do motor, e os metadados/versão dos dados (_meta, _versao) usados para a atualização automática dos ecrãs."""

from sgq.nucleo import bd


# ---------------------------------------------------------------- base de dados
def ligar():
    """Abre uma ligação à base de dados (PostgreSQL em rede, ou SQLite local). Feche sempre com c.close()."""
    return bd.ligar(DB)


def NOME_BANCO():
    """Nome mostrado no topo do site."""
    return "PostgreSQL" if bd.usa_postgres() else "SQLite"


def _meta(c, chave, valor):
    """Guarda (ou atualiza) um valor na tabela meta."""
    c.execute("INSERT INTO meta(chave,valor) VALUES(?,?) ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor", (chave, valor))


def _versao(c):
    r = c.execute("SELECT valor FROM meta WHERE chave='versao'").fetchone()
    return int(r[0]) if r else 1


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.constantes import DB
