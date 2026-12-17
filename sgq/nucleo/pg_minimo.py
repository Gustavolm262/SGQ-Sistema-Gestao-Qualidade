"""Driver mínimo de PostgreSQL (sobre a biblioteca «libpq» que vem com o PostgreSQL).

SÓ É USADO se nem «psycopg» nem «psycopg2» estiverem instalados. O recomendado é instalar o driver oficial:

    pip install "psycopg[binary]"

Este ficheiro permite funcionar sem instalar nada, desde que exista a libpq no computador
(Linux: pacote libpq5 / postgresql-client; Windows: libpq.dll da instalação do PostgreSQL).
Oferece só o necessário ao SGQ: connect(), commit(), rollback(), cursor().execute(), fetch*().
"""
import ctypes, ctypes.util, os, sys

CONEXAO_OK, TUPLOS_OK, COMANDO_OK = 0, 2, 1


class Error(Exception):
    pass


class IntegrityError(Error):
    pass


def _carregar():
    nomes = []
    achado = ctypes.util.find_library("pq")
    if achado:
        nomes.append(achado)
    nomes += ["libpq.so.5", "libpq.so", "libpq.dylib", "libpq.dll"]
    if os.name == "nt":  # Windows: procura nas pastas habituais do PostgreSQL
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),):
            pg = os.path.join(base, "PostgreSQL")
            if os.path.isdir(pg):
                for v in sorted(os.listdir(pg), reverse=True):
                    nomes.append(os.path.join(pg, v, "bin", "libpq.dll"))
    for n in nomes:
        try:
            return ctypes.CDLL(n)
        except OSError:
            continue
    raise ImportError("Não encontrei o driver do PostgreSQL. Instale-o com:  pip install \"psycopg[binary]\"")


_lib = _carregar()
_P, _I, _S = ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p
_lib.PQconnectdb.restype, _lib.PQconnectdb.argtypes = _P, [_S]
_lib.PQstatus.restype, _lib.PQstatus.argtypes = _I, [_P]
_lib.PQerrorMessage.restype, _lib.PQerrorMessage.argtypes = _S, [_P]
_lib.PQfinish.argtypes = [_P]
_lib.PQsetClientEncoding.argtypes = [_P, _S]
_lib.PQexec.restype, _lib.PQexec.argtypes = _P, [_P, _S]
_lib.PQexecParams.restype = _P
_lib.PQexecParams.argtypes = [_P, _S, _I, ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(_S),
                              ctypes.POINTER(_I), ctypes.POINTER(_I), _I]
_lib.PQresultStatus.restype, _lib.PQresultStatus.argtypes = _I, [_P]
_lib.PQresultErrorMessage.restype, _lib.PQresultErrorMessage.argtypes = _S, [_P]
_lib.PQresultErrorField.restype, _lib.PQresultErrorField.argtypes = _S, [_P, _I]
_lib.PQntuples.restype, _lib.PQntuples.argtypes = _I, [_P]
_lib.PQnfields.restype, _lib.PQnfields.argtypes = _I, [_P]
_lib.PQfname.restype, _lib.PQfname.argtypes = _S, [_P, _I]
_lib.PQftype.restype, _lib.PQftype.argtypes = ctypes.c_uint, [_P, _I]
_lib.PQgetvalue.restype, _lib.PQgetvalue.argtypes = _P, [_P, _I, _I]
_lib.PQgetlength.restype, _lib.PQgetlength.argtypes = _I, [_P, _I, _I]
_lib.PQgetisnull.restype, _lib.PQgetisnull.argtypes = _I, [_P, _I, _I]
_lib.PQcmdTuples.restype, _lib.PQcmdTuples.argtypes = _S, [_P]
_lib.PQclear.argtypes = [_P]

OID_BOOL, OID_BYTEA, OID_INT8, OID_INT2, OID_INT4, OID_OID = 16, 17, 20, 21, 23, 26
OIDS_INT = (OID_INT8, OID_INT2, OID_INT4, OID_OID)
OIDS_FLOAT = (700, 701, 1700)


def _erro(res, conn=None):
    msg = (_lib.PQresultErrorMessage(res) or b"").decode("utf-8", "replace").strip() if res else \
          (_lib.PQerrorMessage(conn) or b"").decode("utf-8", "replace").strip()
    estado = _lib.PQresultErrorField(res, ord("C")) if res else None
    classe = Error
    if estado and estado.decode()[:2] == "23":  # violação de integridade (chave duplicada, FK…)
        classe = IntegrityError
    return classe(msg or "erro desconhecido na base de dados")


def _marcadores(sql):
    """Troca os marcadores %s por $1, $2… (e %% por %), ignorando o que está entre aspas."""
    out, n, i, aspas = [], 0, 0, False
    while i < len(sql):
        ch = sql[i]
        if ch == "'":
            aspas = not aspas
            out.append(ch)
        elif ch == "%" and not aspas and sql[i:i + 2] == "%s":
            n += 1
            out.append("$%d" % n)
            i += 1
        elif ch == "%" and sql[i:i + 2] == "%%":
            out.append("%")
            i += 1
        else:
            out.append(ch)
        i += 1
    return "".join(out), n


class Cursor:
    def __init__(self, conn):
        self._conn = conn
        self.description, self.rowcount, self._linhas, self._pos = None, -1, [], 0

    def execute(self, sql, params=()):
        c = self._conn
        c._garantir_transacao()
        sql, n = _marcadores(sql)
        params = tuple(params or ())
        if n != len(params):
            raise Error("número de parâmetros (%d) diferente dos marcadores (%d)" % (len(params), n))
        tipos = (ctypes.c_uint * max(n, 1))()
        valores = (_S * max(n, 1))()
        comprimentos = (_I * max(n, 1))()
        formatos = (_I * max(n, 1))()
        guardar = []  # mantém vivos os buffers até ao fim da chamada
        for i, v in enumerate(params):
            if v is None:
                valores[i] = None
            elif isinstance(v, (bytes, bytearray, memoryview)):
                b = bytes(v)
                guardar.append(b)
                tipos[i], valores[i], comprimentos[i], formatos[i] = OID_BYTEA, b, len(b), 1
            else:
                if isinstance(v, bool):
                    v = int(v)
                if isinstance(v, int):
                    tipos[i] = OID_INT8  # tal como o psycopg 3: um inteiro não se compara com texto
                b = str(v).encode("utf-8")
                guardar.append(b)
                valores[i], comprimentos[i] = b, len(b)
        res = _lib.PQexecParams(c._pg, sql.encode("utf-8"), n, tipos, valores, comprimentos, formatos, 0)
        if not res:
            raise _erro(None, c._pg)
        try:
            estado = _lib.PQresultStatus(res)
            if estado not in (TUPLOS_OK, COMANDO_OK):
                raise _erro(res)
            self._linhas, self._pos = [], 0
            if estado == TUPLOS_OK:
                nc, nl = _lib.PQnfields(res), _lib.PQntuples(res)
                tipos_col = [_lib.PQftype(res, j) for j in range(nc)]
                self.description = [(_lib.PQfname(res, j).decode(), tipos_col[j]) for j in range(nc)]
                for i in range(nl):
                    self._linhas.append(tuple(self._valor(res, i, j, tipos_col[j]) for j in range(nc)))
                self.rowcount = nl
            else:
                self.description = None
                t = _lib.PQcmdTuples(res)
                self.rowcount = int(t) if t else -1
        finally:
            _lib.PQclear(res)
        return self

    @staticmethod
    def _valor(res, i, j, oid):
        if _lib.PQgetisnull(res, i, j):
            return None
        ptr = _lib.PQgetvalue(res, i, j)
        bruto = ctypes.string_at(ptr, _lib.PQgetlength(res, i, j))
        if oid == OID_BYTEA:
            return bytes.fromhex(bruto[2:].decode()) if bruto[:2] == b"\\x" else bruto
        t = bruto.decode("utf-8")
        if oid in OIDS_INT:
            return int(t)
        if oid == OID_BOOL:
            return t == "t"
        if oid in OIDS_FLOAT:
            return float(t)
        return t

    def fetchone(self):
        if self._pos >= len(self._linhas):
            return None
        self._pos += 1
        return self._linhas[self._pos - 1]

    def fetchall(self):
        r = self._linhas[self._pos:]
        self._pos = len(self._linhas)
        return r

    def __iter__(self):
        return iter(self.fetchall())

    def close(self):
        pass


class Connection:
    def __init__(self, dsn):
        self._pg = _lib.PQconnectdb(dsn.encode("utf-8"))
        if not self._pg or _lib.PQstatus(self._pg) != CONEXAO_OK:
            msg = (_lib.PQerrorMessage(self._pg) or b"").decode("utf-8", "replace").strip() if self._pg else "sem memória"
            if self._pg:
                _lib.PQfinish(self._pg)
                self._pg = None
            raise Error(msg or "não foi possível ligar ao PostgreSQL")
        _lib.PQsetClientEncoding(self._pg, b"UTF8")
        self._em_transacao = False
        self._simples("SET client_min_messages TO warning")  # sem avisos «já existe» no ecrã

    def _simples(self, comando):
        res = _lib.PQexec(self._pg, comando.encode())
        try:
            if not res or _lib.PQresultStatus(res) not in (TUPLOS_OK, COMANDO_OK):
                raise _erro(res, self._pg)
        finally:
            if res:
                _lib.PQclear(res)

    def _garantir_transacao(self):
        if not self._em_transacao:
            self._simples("BEGIN")
            self._em_transacao = True

    def cursor(self):
        return Cursor(self)

    def commit(self):
        if self._em_transacao:
            self._em_transacao = False
            self._simples("COMMIT")

    def rollback(self):
        if self._em_transacao:
            self._em_transacao = False
            try:
                self._simples("ROLLBACK")
            except Error:
                pass

    @property
    def fechada(self):
        return self._pg is None

    def close(self):
        if self._pg:
            _lib.PQfinish(self._pg)
            self._pg = None


def connect(dsn):
    return Connection(dsn)
