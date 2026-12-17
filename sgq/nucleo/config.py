"""Configuração do SGQ (rede, base de dados, HTTPS).

A configuração lê-se, por esta ordem de prioridade (a primeira que existir ganha):
  1. opções na linha de comandos (ex.: --porta 9000, --rede, --banco postgresql://...)
  2. variáveis de ambiente (SGI_DATABASE_URL, SGI_HOST, SGI_PORTA, ...)
  3. ficheiro config.ini (ao lado do server.py) — veja config.exemplo.ini
  4. valores por omissão (só neste computador, porta 8080, base de dados SQLite)
"""
import configparser, os
from urllib.parse import quote

OMISSAO = {
    "host": "127.0.0.1",   # 127.0.0.1 = só este computador; 0.0.0.0 = toda a rede
    "porta": 8080,
    "banco_url": "",       # vazio = SQLite (ficheiro dados/sgi.db)
    "proxy_confiavel": False,  # True se o SGQ está atrás de nginx/Caddy/IIS (usa o IP real do cliente)
    "cookie_seguro": False,    # True se o acesso é por HTTPS (também atrás de um proxy HTTPS)
    "abrir_browser": True,
    "copias_pasta_extra": "",  # pasta externa (disco de rede/externo) para uma 2.ª cópia diária
    "copias_manter_dias": 30,
}


def _bool(v):
    return str(v).strip().lower() in ("1", "true", "sim", "yes", "on", "s")


def _url_banco(sec):
    """Monta a URL PostgreSQL a partir de host/porta/nome/utilizador/senha do config.ini."""
    if sec.get("url"):
        return sec["url"].strip()
    if not sec.get("nome"):
        return ""
    cred = quote(sec.get("utilizador", "sgi"), safe="")
    if sec.get("senha"):
        cred += ":" + quote(sec["senha"], safe="")
    return "postgresql://%s@%s:%s/%s" % (cred, sec.get("host", "localhost"), sec.get("porta", "5432"), quote(sec["nome"], safe=""))


def carregar(pasta, args=()):
    cfg = dict(OMISSAO)
    # 3. config.ini
    ini = configparser.ConfigParser(interpolation=None)
    caminho = os.path.join(pasta, "config.ini")
    if os.path.exists(caminho):
        ini.read(caminho, encoding="utf-8")
        if ini.has_section("servidor"):
            s = ini["servidor"]
            cfg["host"] = s.get("host", cfg["host"])
            cfg["porta"] = int(s.get("porta", cfg["porta"]))
            cfg["proxy_confiavel"] = _bool(s.get("proxy_confiavel", cfg["proxy_confiavel"]))
            cfg["cookie_seguro"] = _bool(s.get("cookie_seguro", cfg["cookie_seguro"]))
        if ini.has_section("copias"):
            k = ini["copias"]
            cfg["copias_pasta_extra"] = k.get("pasta_extra", cfg["copias_pasta_extra"]).strip()
            cfg["copias_manter_dias"] = int(k.get("manter_dias", cfg["copias_manter_dias"]))
        if ini.has_section("banco"):
            cfg["banco_url"] = _url_banco(ini["banco"]) or cfg["banco_url"]
    # 2. variáveis de ambiente
    env = os.environ.get
    if env("SGI_DATABASE_URL"):
        cfg["banco_url"] = env("SGI_DATABASE_URL")
    if env("SGI_HOST"):
        cfg["host"] = env("SGI_HOST")
    if env("SGI_PORTA"):
        cfg["porta"] = int(env("SGI_PORTA"))
    if env("SGI_PROXY_CONFIAVEL"):
        cfg["proxy_confiavel"] = _bool(env("SGI_PROXY_CONFIAVEL"))
    if env("SGI_COPIAS_EXTRA"):
        cfg["copias_pasta_extra"] = env("SGI_COPIAS_EXTRA")
    if env("SGI_COOKIE_SEGURO"):
        cfg["cookie_seguro"] = _bool(env("SGI_COOKIE_SEGURO"))
    # 1. linha de comandos
    a = list(args)

    def valor(nome):
        return a[a.index(nome) + 1] if nome in a and a.index(nome) + 1 < len(a) else None
    if "--rede" in a:
        cfg["host"] = "0.0.0.0"
    if valor("--host"):
        cfg["host"] = valor("--host")
    if valor("--porta"):
        cfg["porta"] = int(valor("--porta"))
    if valor("--banco"):
        cfg["banco_url"] = valor("--banco")
    if "--sqlite" in a:
        cfg["banco_url"] = ""
    if "--sem-browser" in a or cfg["host"] not in ("127.0.0.1", "localhost", "::1"):
        cfg["abrir_browser"] = False  # num servidor de rede não se abre o navegador
    return cfg


def _caminho_ini(pasta):
    return os.path.join(pasta, "config.ini")


def ler_banco(pasta):
    """A secção [banco] do config.ini tal como está hoje, sem a senha (só diz se há uma guardada). Usado por
    Manutenção › Ligação à base de dados; se usa «url» direto, os outros campos (host, porta…) vêm vazios."""
    ini = configparser.ConfigParser(interpolation=None)
    caminho = _caminho_ini(pasta)
    sec = {}
    if os.path.exists(caminho):
        ini.read(caminho, encoding="utf-8")
        if ini.has_section("banco"):
            sec = dict(ini["banco"])
    return {"url": sec.get("url", ""), "host": sec.get("host", "localhost" if sec else ""), "porta": sec.get("porta", "5432" if sec else ""),
            "nome": sec.get("nome", ""), "utilizador": sec.get("utilizador", "sgi" if sec else ""), "temSenha": bool(sec.get("senha") or sec.get("url"))}


def montar_url_teste(pasta, dados):
    """URL a testar/gravar: se a senha vier vazia (campo deixado em branco), usa a que já estava guardada."""
    url = (dados.get("url") or "").strip()
    if url:
        return url
    if not (dados.get("nome") or "").strip():
        return ""
    sec = dict(dados)
    if not sec.get("senha"):
        ini = configparser.ConfigParser(interpolation=None)
        caminho = _caminho_ini(pasta)
        if os.path.exists(caminho):
            ini.read(caminho, encoding="utf-8")
            if ini.has_section("banco"):
                sec["senha"] = ini["banco"].get("senha", "")
    return _url_banco(sec)


def gravar_banco(pasta, dados):
    """Grava a secção [banco] do config.ini (mantém as outras secções). «sqlite»: true apaga a secção (volta ao SQLite local)."""
    ini = configparser.ConfigParser(interpolation=None)
    caminho = _caminho_ini(pasta)
    if os.path.exists(caminho):
        ini.read(caminho, encoding="utf-8")
    if dados.get("sqlite"):
        ini.remove_section("banco")
    else:
        if not ini.has_section("banco"):
            ini.add_section("banco")
        sec = ini["banco"]
        url = (dados.get("url") or "").strip()
        senha_anterior = sec.get("senha", "")
        for k in list(sec):
            del sec[k]
        if url:
            sec["url"] = url
        else:
            sec["host"] = (dados.get("host") or "localhost").strip()
            sec["porta"] = str(dados.get("porta") or "5432").strip()
            sec["nome"] = (dados.get("nome") or "").strip()
            sec["utilizador"] = (dados.get("utilizador") or "sgi").strip()
            senha = dados.get("senha")
            if senha:  # em branco = mantém a que já lá estava
                sec["senha"] = senha
            elif senha_anterior:
                sec["senha"] = senha_anterior
    with open(caminho, "w", encoding="utf-8") as fh:
        ini.write(fh)


def banco_sem_senha(url):
    """Para mostrar no ecrã sem expor a palavra-passe."""
    if "@" in url and "://" in url:
        esq, dir_ = url.rsplit("@", 1)
        esquema, cred = esq.split("://", 1)
        return "%s://%s@%s" % (esquema, cred.split(":")[0], dir_)
    return url
