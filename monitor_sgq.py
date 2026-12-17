#!/usr/bin/env python3
"""Monitor SGQ — mostra ao vivo, numa janela à parte, as queries que estão a correr no PostgreSQL do SGQ
(como o DBMonitor da Alterdata). Não precisa de instalar nada: corre com o Python que já está no computador
(o mesmo que faz o server.py do SGQ funcionar) e só usa a biblioteca padrão.

Como encontra o banco (pela mesma ordem do próprio SGQ — ver sgq/nucleo/config.py):
  1. variável de ambiente SGI_DATABASE_URL
  2. config.ini (secção [banco]) na mesma pasta deste script

Como encontra o psql: PATH do Windows, senão C:\\Program Files\\PostgreSQL\\<versão>\\bin (a mais recente),
a mesma procura que o SGQ já faz para o pg_dump (ver sgq/nucleo/copias.py).

Uso: coloque este ficheiro na mesma pasta do server.py do SGQ (onde já está o config.ini) e corra
    python monitor_sgq.py
(ou dê duplo clique, se o .py estiver associado ao Python no Windows).
"""
import configparser
import os
import re
import shutil
import subprocess
import sys
import time

INTERVALO = 2.0       # segundos entre cada atualização
LIMIAR_LENTO = 1.0    # queries mais lentas que isto (segundos) aparecem marcadas com um aviso
SEP = "\x01"          # separador de campos (um carácter que não aparece em SQL normal)

SQL = """
SELECT pid::text, usename, COALESCE(application_name,''), state,
       COALESCE(EXTRACT(EPOCH FROM (clock_timestamp()-query_start)),0)::text,
       regexp_replace(query, '[\\n\\r\\t]+', ' ', 'g')
FROM pg_stat_activity
WHERE datname = current_database() AND pid <> pg_backend_pid() AND state <> 'idle'
ORDER BY query_start;
"""


def pasta_do_script():
    return os.path.dirname(os.path.abspath(sys.argv[0] if getattr(sys, "frozen", False) else __file__))


def url_banco(sec):
    """Monta a URL PostgreSQL a partir de host/porta/nome/utilizador/senha (ou «url» direta), tal como
    sgq/nucleo/config.py faz."""
    if sec.get("url"):
        return sec["url"].strip()
    if not sec.get("nome"):
        return ""
    from urllib.parse import quote
    cred = quote(sec.get("utilizador", "sgi"), safe="")
    if sec.get("senha"):
        cred += ":" + quote(sec["senha"], safe="")
    return "postgresql://%s@%s:%s/%s" % (cred, sec.get("host", "localhost"), sec.get("porta", "5432"),
                                          quote(sec["nome"], safe=""))


def achar_url_banco():
    if os.environ.get("SGI_DATABASE_URL"):
        return os.environ["SGI_DATABASE_URL"]
    caminho = os.path.join(pasta_do_script(), "config.ini")
    ini = configparser.ConfigParser(interpolation=None)
    if ini.read(caminho, encoding="utf-8") and ini.has_section("banco"):
        return url_banco(dict(ini["banco"]))
    return ""


def achar_psql():
    nome = "psql.exe" if os.name == "nt" else "psql"
    r = shutil.which(nome)
    if r:
        return r
    bases = [os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432"), r"C:\Program Files"]
    vistas = set()
    for base in bases:
        if not base or base in vistas:
            continue
        vistas.add(base)
        raiz = os.path.join(base, "PostgreSQL")
        try:
            versoes = sorted((v for v in os.listdir(raiz) if v.isdigit()), key=int, reverse=True)
        except OSError:
            versoes = []
        for v in versoes:
            candidato = os.path.join(raiz, v, "bin", nome)
            if os.path.isfile(candidato):
                return candidato
    return None


def ocultar_senha(url):
    return re.sub(r"://([^:/@]+):[^@]*@", r"://\1:****@", url)


def consultar(psql, url):
    """As queries que estão a correr agora no PostgreSQL (pg_stat_activity) — a mesma informação que o
    DBMonitor mostrava, lida diretamente do motor do banco (por isso aparecem todas, de qualquer módulo,
    sem o SGQ precisar de passar por nenhum sítio especial)."""
    try:
        r = subprocess.run([psql, url, "--no-psqlrc", "-X", "-q", "-t", "-A", "-F" + SEP, "-c", SQL],
                            capture_output=True, text=True, timeout=10,
                            env=dict(os.environ, PGCONNECT_TIMEOUT="5", PGCLIENTENCODING="UTF8"))
    except Exception as e:
        return None, str(e)
    if r.returncode != 0:
        return None, (r.stderr or "").strip()
    linhas = []
    for l in r.stdout.splitlines():
        if not l.strip():
            continue
        c = l.split(SEP)
        if len(c) < 6:
            continue
        try:
            segundos = float(c[4])
        except ValueError:
            segundos = 0.0
        q = c[5].strip()
        if len(q) > 140:
            q = q[:140] + "…"
        linhas.append({"pid": c[0], "utilizador": c[1], "aplicacao": c[2], "estado": c[3],
                        "duracao": segundos, "query": q})
    return linhas, None


def formatar_duracao(s):
    if s < 1:
        return "<1s"
    s = int(s)
    if s < 60:
        return "%ds" % s
    return "%dm%02ds" % (s // 60, s % 60)


def limpar():
    os.system("cls" if os.name == "nt" else "clear")


def desenhar(linhas, erro, url):
    limpar()
    print("SGQ – Monitor de base de dados    %s    (Ctrl+C para sair)" % time.strftime("%H:%M:%S"))
    print("Ligação: " + ocultar_senha(url))
    print("-" * 118)
    if erro:
        print("Erro ao consultar o banco: " + erro)
        return
    if not linhas:
        print("(nenhuma query em execução neste momento)")
        return
    print("   %-7s %-9s %-8s %-22s %s" % ("PID", "DURAÇÃO", "ESTADO", "UTILIZADOR", "QUERY"))
    lentas = 0
    for l in linhas:
        marca = " ⚠ " if l["duracao"] >= LIMIAR_LENTO else "   "
        if l["duracao"] >= LIMIAR_LENTO:
            lentas += 1
        util = l["utilizador"] + (" (%s)" % l["aplicacao"] if l["aplicacao"] else "")
        print("%s%-7s %-9s %-8s %-22s %s" % (marca, l["pid"], formatar_duracao(l["duracao"]), l["estado"], util, l["query"]))
    print()
    if lentas:
        print("⚠  %d query(s) a demorar mais de %.0fs — pode ser a causa de alguma lentidão sentida agora." % (lentas, LIMIAR_LENTO))


def main():
    url = achar_url_banco()
    if not url:
        print("Não encontrei a ligação ao banco de dados do SGQ.\n")
        print("Este programa procura, por esta ordem:")
        print("  1. a variável de ambiente SGI_DATABASE_URL")
        print("  2. um ficheiro config.ini (secção [banco]) na mesma pasta deste script\n")
        print("Coloque este ficheiro na mesma pasta do server.py do SGQ, ou defina SGI_DATABASE_URL.")
        input("\n(prima Enter para fechar)")
        return
    psql = achar_psql()
    if not psql:
        print("Não encontrei o psql (do PostgreSQL) neste computador.")
        print(r"Normalmente fica em C:\Program Files\PostgreSQL\<versão>\bin.")
        input("\n(prima Enter para fechar)")
        return

    print("SGQ – Monitor de base de dados")
    print("Ligação: " + ocultar_senha(url))
    print("psql:    " + psql)
    print("\nA ligar... (Ctrl+C para sair)")
    time.sleep(1)

    try:
        while True:
            linhas, erro = consultar(psql, url)
            desenhar(linhas, erro, url)
            time.sleep(INTERVALO)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
