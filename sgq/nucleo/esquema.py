"""Schemas do PostgreSQL: um por área (comum, documental, maquinas, rmm, nc, soldadura, estrategica, orcamentacao, auditorias, dossiers).

- Cada área descreve as suas tabelas no seu próprio esquema.py (DDL + NOVAS_COLUNAS).
- Este módulo junta tudo: cria os schemas/tabelas pela ordem certa e, em bases antigas
  (tudo em «public»), move as tabelas existentes para o schema da sua área.
- O SQL do programa NÃO leva prefixo (ex.: «FROM documentos»): a ligação usa
  search_path = comum, documental, maquinas, rmm, nc, public (ver bd.SEARCH_PATH).
- SQLite (apenas desenvolvimento/testes): ignora os schemas e cria tudo num só ficheiro.
"""
import re

from sgq.comum import esquema as _comum
from sgq.documental import esquema as _documental
from sgq.estrategica import esquema as _ge
from sgq.maquinas import esquema as _maquinas
from sgq.nc import esquema as _nc
from sgq.orcamentacao import esquema as _orc
from sgq.auditorias import esquema as _aut
from sgq.dossiers import esquema as _dos
from sgq.rmm import esquema as _rmm
from sgq.soldadura import esquema as _sol

# ordem de criação: «comum» primeiro (os outros referenciam pessoas, áreas, …)
AREAS = (_comum, _documental, _maquinas, _rmm, _nc, _sol, _ge, _orc, _aut, _dos)
SCHEMAS = tuple(a.SCHEMA for a in AREAS)
_RE_TABELA = re.compile(r"CREATE TABLE IF NOT EXISTS (\w+)")


def tabelas_de(area):
    return _RE_TABELA.findall(area.DDL)


def schema_de_tabela():
    """{tabela: schema} para todas as tabelas conhecidas."""
    return {t: a.SCHEMA for a in AREAS for t in tabelas_de(a)}


def novas_colunas():
    """Junta as NOVAS_COLUNAS de todas as áreas ({tabela: [(coluna, tipo), …]})."""
    r = {}
    for a in AREAS:
        r.update(a.NOVAS_COLUNAS)
    return r


def ddl_completo():
    """Todo o DDL numa só string (usado pelo SQLite, que não tem schemas)."""
    return "\n".join(a.DDL for a in AREAS)


def mover_tabelas_antigas(c):
    """PostgreSQL: tabelas que ainda estejam em «public» (base criada antes dos schemas, ou cópia antiga restaurada)
    passam para o schema da sua área. Não mexe em dados; as sequências (ids) acompanham a tabela."""
    if not c.pg:
        return
    c.execute("SELECT pg_advisory_xact_lock(727402)")
    for s in SCHEMAS:
        c.execute('CREATE SCHEMA IF NOT EXISTS "%s"' % s)
    em_public = {r[0] for r in c.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")}
    for tabela, schema in schema_de_tabela().items():
        if tabela in em_public:
            # se já houver uma tabela com o mesmo nome no schema da área, a de «public» é a mais antiga/restaurada e prevalece
            c.execute('DROP TABLE IF EXISTS "%s"."%s" CASCADE' % (schema, tabela))
            c.execute('ALTER TABLE public."%s" SET SCHEMA "%s"' % (tabela, schema))
    c._c.commit()


def criar_tudo(c):
    """Cria (se faltarem) os schemas e as tabelas de todas as áreas."""
    if not c.pg:
        c.criar_esquema(ddl_completo())
        return
    for a in AREAS:
        c.criar_esquema(a.DDL, a.SCHEMA)
