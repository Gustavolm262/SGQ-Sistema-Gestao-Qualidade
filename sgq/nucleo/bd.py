"""CAMADA DE BASE DE DADOS do SGQ.

Serve dois motores com a MESMA interface, para o resto do código não saber qual está a usar:
  - PostgreSQL  → modo REDE (vários utilizadores em simultâneo, em computadores diferentes). Recomendado.
  - SQLite      → um único ficheiro local (dados/sgi.db). Útil para testes ou uso num só computador.

Qual é usado? Se existir uma ligação PostgreSQL configurada (variável SGI_DATABASE_URL ou config.ini → [banco]),
usa-se PostgreSQL; caso contrário, SQLite. Ver LEIA-ME.md.

Interface (igual nos dois motores):
    c = ligar(caminho_sqlite)      c.execute(sql, params) → cursor      c.close()
    with c: ...                    (grava no fim; desfaz se houver erro)
    c.bloquear()                   inicia uma gravação exclusiva (equivale ao BEGIN IMMEDIATE do SQLite)
    c.colunas(tabela)              nomes das colunas de uma tabela
    criar_esquema(c, sql)          cria as tabelas
    ErroIntegridade                erro de chave duplicada / referência inválida

As consultas escrevem-se com «?» como marcador e SQL comum aos dois motores.
"""
import os, queue, re, sqlite3, threading, time

# ---------------------------------------------------------------- configuração
URL = ""  # ligação PostgreSQL, ex.: postgresql://utilizador:palavra-passe@servidor:5432/sgi  ("" = usar SQLite)
SEARCH_PATH = "comum, documental, maquinas, rmm, nc, soldadura, estrategica, orcamentacao, auditorias, dossiers, public"  # ordem de procura das tabelas (o SQL do programa não leva o prefixo do schema)
TAMANHO_POOL = 40  # ligações PostgreSQL mantidas abertas e reutilizadas (cobre ~30-40 utilizadores ao mesmo tempo sem reabrir ligações; o PostgreSQL aceita 100 por omissão)


def configurar(url):
    """Define a ligação PostgreSQL (ou '' para SQLite). Chamado no arranque do servidor."""
    global URL
    URL = (url or "").strip()
    _fechar_pool()


def usa_postgres():
    return bool(URL)


class ErroIntegridade(Exception):
    """Chave duplicada, referência inexistente, etc. (igual em SQLite e PostgreSQL)."""


# ---------------------------------------------------------------- driver PostgreSQL
_drv = None  # (nome, módulo)


def _driver():
    global _drv
    if _drv:
        return _drv
    try:
        import psycopg  # versão 3 (recomendada)
        _drv = ("psycopg", psycopg)
    except ImportError:
        try:
            import psycopg2
            _drv = ("psycopg2", psycopg2)
        except ImportError:
            from sgq.nucleo import pg_minimo  # alternativa sem instalação (precisa da libpq)
            _drv = ("minimo", pg_minimo)
    return _drv


def nome_driver():
    return _driver()[0] if usa_postgres() else "sqlite3"


def _erros_integridade():
    nome, m = _driver()
    return (m.IntegrityError,)


# ---------------------------------------------------------------- linhas com acesso por nome e por posição
class Linha(tuple):
    """Uma linha de resultado: r["nome"], r[0], dict(r) e r.keys() funcionam (como no sqlite3.Row)."""

    def __new__(cls, indice, valores):
        o = tuple.__new__(cls, valores)
        o._ix = indice
        return o

    def __getitem__(self, k):
        if isinstance(k, str):
            return tuple.__getitem__(self, self._ix[k])
        return tuple.__getitem__(self, k)

    def keys(self):
        return list(self._ix)


def _valor(v):
    return bytes(v) if isinstance(v, memoryview) else v


# ---------------------------------------------------------------- tradução de SQL para PostgreSQL
TABELAS_COM_ID = {"orc_historico", "sol_historico", "dos_dossiers", "dos_ficheiros", "aut_programa", "aut_constatacoes", "aut_eficacia", "aut_documentos", "aut_lacunas", "aut_roteiro", "aut_requisitos", "aut_fontes", "aut_anexos", "aut_historico", "orc_orcamentos", "orc_linhas", "ge_processos", "ge_indicadores", "ge_indicadores_hist", "ge_anexos", "ge_objetivos", "ge_itens", "eq_mov_ficheiros", "sol_validacoes", "sol_imagens", "areas", "importacoes", "setores", "tarefa_ficheiros", "pessoas", "utilizadores", "auditoria", "ficheiros", "ficheiro_versoes", "tarefa_comentarios", "normas_ficheiros", "notificacoes", "perfis", "lixeira", "fila_email", "equipamentos", "eq_tipos", "eq_plano", "eq_verif_hist", "eq_unidades", "eq_fornecedores", "eq_materiais", "eq_mat_conv", "eq_mov", "eq_mat_hab", "eq_relatorios", "doc_versoes", "doc_leituras", "eq_interv_edicoes", "eq_interv_fotos", "eq_grupos", "eq_familias", "eq_intervencoes", "eq_ficheiros", "rmm_tipos", "rmm_criterios", "rmm_equipamentos", "rmm_calibracoes", "rmm_leituras", "sol_certificados", "sol_ficheiros", "sol_notas", "rmm_movimentos", "rmm_ficheiros", "rmm_grupos", "rmm_familias", "eq_egrupos", "eq_efamilias", "cenarios_colunas", "biblioteca_imagens", "nc_tipos", "nc_listas", "nc_campos", "nc_registos", "nc_causas", "nc_acoes", "nc_historico"}
_RE_INSERT = re.compile(r"^\s*INSERT\s+INTO\s+(\w+)", re.I)


def _marcadores(sql):
    """«?» → «%s» (fora de aspas) e «%» → «%%»."""
    out, aspas = [], False
    for ch in sql:
        if ch == "'":
            aspas = not aspas
        if not aspas and ch == "?":
            out.append("%s")
        elif ch == "%":
            out.append("%%")
        else:
            out.append(ch)
    return "".join(out)


def esquema_para_postgres(sql):
    """Converte o esquema (escrito em SQLite) para PostgreSQL."""
    sql = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
    sql = re.sub(r"\bBLOB\b", "BYTEA", sql)
    sql = sql.replace("DEFAULT CURRENT_TIMESTAMP", "DEFAULT to_char(now() AT TIME ZONE 'UTC','YYYY-MM-DD HH24:MI:SS')")
    # «UNIQUE COLLATE NOCASE» (SQLite) → índice único sobre lower(coluna) (PostgreSQL)
    extra = []
    for m in re.finditer(r"CREATE TABLE IF NOT EXISTS (\w+)\((.*?)\);", sql, re.S):
        for col in re.finditer(r"(\w+) TEXT NOT NULL UNIQUE COLLATE NOCASE", m.group(2)):
            extra.append("CREATE UNIQUE INDEX IF NOT EXISTS ux_%s_%s ON %s(lower(%s));" % (m.group(1), col.group(1), m.group(1), col.group(1)))
    sql = sql.replace(" UNIQUE COLLATE NOCASE", "")
    return sql + "\n" + "\n".join(extra)


def _separar(script):
    return [s.strip() for s in script.split(";") if s.strip()]


# ---------------------------------------------------------------- ligação
class Ligacao:
    """Envolve a ligação do motor escolhido."""

    def __init__(self, bruta, pg):
        self._c, self.pg = bruta, pg
        self._pool = None

    # --- executar
    def execute(self, sql, params=()):
        if not self.pg:
            try:
                return self._c.execute(sql, params)
            except sqlite3.IntegrityError as x:
                raise ErroIntegridade(str(x))
        return self._exec_pg(sql, params)

    def _exec_pg(self, sql, params):
        sql_pg = _marcadores(sql)
        ret_id = False
        m = _RE_INSERT.match(sql)
        if m and m.group(1).lower() in TABELAS_COM_ID and "RETURNING" not in sql.upper():
            sql_pg += " RETURNING id"
            ret_id = True
        ps = tuple(self._param(p) for p in params)
        cur = self._c.cursor()
        try:
            cur.execute(sql_pg, ps)
        except _erros_integridade() as x:
            raise ErroIntegridade(str(x))
        except Exception:
            import os, sys
            if os.environ.get('SGI_DEBUG_SQL'):
                print('SQL FALHOU:', sql_pg, ps, file=sys.stderr)
            raise
        return CursorPG(cur, ret_id)

    @staticmethod
    def _param(p):
        if isinstance(p, bool):
            return int(p)
        if isinstance(p, (bytes, bytearray)):
            nome, m = _driver()
            if nome == "psycopg2":
                return m.Binary(bytes(p))
        return p

    def executemany(self, sql, linhas):
        for ps in linhas:
            self.execute(sql, ps)

    # --- transações
    def __enter__(self):
        return self

    def __exit__(self, tipo, valor, tb):
        if tipo is None:
            self._c.commit()
        else:
            self._c.rollback()
        return False

    def commit(self):
        self._c.commit()

    def rollback(self):
        self._c.rollback()

    def bloquear(self):
        """Início de uma gravação exclusiva: duas gravações destas nunca correm ao mesmo tempo."""
        if self.pg:
            self.execute("SELECT pg_advisory_xact_lock(727401)")
        else:
            self._c.execute("BEGIN IMMEDIATE")

    # --- estrutura
    def colunas(self, tabela):
        if self.pg:
            return {r[0] for r in self.execute("SELECT column_name FROM information_schema.columns "
                                               "WHERE table_schema = ANY(current_schemas(false)) AND table_name=?", (tabela,))}
        return {r["name"] for r in self._c.execute("PRAGMA table_info(%s)" % tabela)}

    def adicionar_coluna(self, tabela, nome, tipo):
        self.execute("ALTER TABLE %s ADD COLUMN %s %s" % (tabela, nome, tipo))

    def criar_esquema(self, script, schema=None):
        """Cria as tabelas do script. PostgreSQL: dentro do schema indicado (as tabelas dos outros continuam visíveis para as chaves externas)."""
        if not self.pg:
            self._c.execute("PRAGMA journal_mode=WAL")
            self._c.executescript(script)
            return
        self.execute("SELECT pg_advisory_xact_lock(727402)")  # dois servidores a arrancar juntos não se atropelam
        if schema:
            self.execute('CREATE SCHEMA IF NOT EXISTS "%s"' % schema)
            self.execute('SET LOCAL search_path TO "%s", %s' % (schema, SEARCH_PATH))
        for instrucao in _separar(esquema_para_postgres(script)):
            self.execute(instrucao)
        self._c.commit()

    def reiniciar_sequencias(self):
        """PostgreSQL: depois de importar dados com id, acerta os contadores automáticos."""
        for t in sorted(TABELAS_COM_ID):
            self.execute("SELECT setval(pg_get_serial_sequence('%s','id'), COALESCE((SELECT MAX(id) FROM %s),0)+1, false)" % (t, t))

    # --- fechar / devolver ao conjunto
    def close(self):
        if self.pg:
            _devolver(self)
        else:
            self._c.close()


class CursorPG:
    def __init__(self, cur, ret_id):
        self._cur = cur
        self.lastrowid = None
        if ret_id:
            r = cur.fetchone()
            self.lastrowid = r[0] if r else None
            self._nomes = None
        else:
            d = cur.description
            self._nomes = None
            if d:
                nomes = [x[0] if not hasattr(x, "name") else x.name for x in d]
                ix = {}
                for i, n in enumerate(nomes):
                    ix.setdefault(n, i)
                self._nomes = ix

    @property
    def rowcount(self):
        return self._cur.rowcount

    @property
    def description(self):
        return self._cur.description

    def _linha(self, r):
        if r is None or self._nomes is None:
            return None if r is None else tuple(_valor(v) for v in r)
        return Linha(self._nomes, [_valor(v) for v in r])

    def fetchone(self):
        return self._linha(self._cur.fetchone())

    def fetchall(self):
        return [self._linha(r) for r in self._cur.fetchall()]

    def __iter__(self):
        return iter(self.fetchall())


# ---------------------------------------------------------------- conjunto (pool) de ligações PostgreSQL
_pool = queue.LifoQueue()
_pool_lock = threading.Lock()


def _nova_pg():
    nome, m = _driver()
    if nome == "psycopg":
        bruta = m.connect(URL, autocommit=False)
    else:
        bruta = m.connect(URL)
    lig = Ligacao(bruta, True)
    lig.execute("SET search_path TO " + SEARCH_PATH)  # as tabelas estão em schemas (comum, documental, maquinas, rmm)
    bruta.commit()  # sem isto o pool desfaria o SET ao devolver a ligação
    return lig


def _viva(lig):
    if time.monotonic() - getattr(lig, "_livre_desde", 0) < 20:
        return True  # usada há instantes: dispensa a ida extra à BD a cada pedido
    try:
        lig._c.cursor().execute("SELECT 1")
        lig._c.rollback()
        return True
    except Exception:
        return False


def _devolver(lig):
    try:
        lig._c.rollback()
    except Exception:
        _descartar(lig)
        return
    if _pool.qsize() < TAMANHO_POOL:
        lig._livre_desde = time.monotonic()
        _pool.put(lig)
    else:
        _descartar(lig)


def _descartar(lig):
    try:
        lig._c.close()
    except Exception:
        pass


def _fechar_pool():
    while True:
        try:
            _descartar(_pool.get_nowait())
        except queue.Empty:
            return


def testar_url(url):
    """Tenta abrir e fechar já uma ligação a um URL PostgreSQL à parte (não mexe na ligação ativa nem no pool).
    Usado por Manutenção › Ligação à base de dados para confirmar servidor/porta/nome/utilizador/senha antes de gravar."""
    nome, m = _driver()
    try:
        if nome == "psycopg":
            bruta = m.connect(url, autocommit=True, connect_timeout=6)
        elif nome == "psycopg2":
            bruta = m.connect(url, connect_timeout=6)
        else:
            bruta = m.connect(url)
        bruta.close()
        return True, ""
    except Exception as x:
        return False, str(x)


def ligar(caminho_sqlite):
    """Abre uma ligação (PostgreSQL se configurado, senão o ficheiro SQLite indicado). Feche com .close()."""
    if not URL:
        c = sqlite3.connect(caminho_sqlite, timeout=30)
        c.execute("PRAGMA foreign_keys=ON")
        c.row_factory = sqlite3.Row
        return Ligacao(c, False)
    while True:
        try:
            lig = _pool.get_nowait()
        except queue.Empty:
            return _nova_pg()
        if _viva(lig):
            return lig
        _descartar(lig)
