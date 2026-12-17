"""Verificação da instalação: depois de uma atualização (e quando o suporte pedir em Diagnóstico) o servidor testa-se a si próprio.

Não basta o servidor «responder»: uma atualização a meio pode deixar o site sem um ficheiro .js, sem um modelo .html, com a versão trocada
ou com uma rota a falhar. Aqui testa-se o que o utilizador vai precisar logo ao abrir o site. Cada teste devolve uma lista de falhas
(vazia = bem). Um teste que ele próprio tenha um erro interno é ignorado (e registado), para um engano daqui nunca reverter uma boa atualização."""

import json
import os
import re
import urllib.error
import urllib.request

# rotas que têm de existir (200 ou, sem sessão, 401/403; nunca 404 nem erro 5xx)
ROTAS_API = ("/api/aparencia", "/api/pessoas", "/api/nc/dados", "/api/rmm/dados", "/api/sol/dados", "/api/ge/dados", "/api/orc/dados", "/api/aut/dados", "/api/dos/dados", "/api/equip")
_RE_REF = re.compile(r"""(?:src|href)="([^"#?]+)(?:\?[^"]*)?\"""")
_RE_MODELO = re.compile(r"""\bmodelo\(\s*'([a-z0-9-]+/[a-z0-9-]+)'""")


def _pedir(porta, caminho, timeout=10):
    """(estado, corpo) de um GET local; HTTPError devolve o seu estado em vez de levantar."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (porta, caminho), timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as x:
        return x.code, b""


def _ficheiros_da_pagina(porta, falhas):
    """A página inicial abre, e todos os .js/.css que ela pede existem e não estão vazios."""
    st, corpo = _pedir(porta, "/")
    if st != 200 or not corpo:
        falhas.append("A página inicial não abre (estado %s)." % st)
        return 0
    n = 0
    for ref in sorted(set(_RE_REF.findall(corpo.decode("utf-8", "replace")))):
        if ref.startswith(("http:", "https:", "//", "data:")):
            continue
        n += 1
        st, b = _pedir(porta, "/" + ref.lstrip("/"))
        if st != 200 or not b:
            falhas.append("Ficheiro do site em falta ou vazio: %s (estado %s)." % (ref, st))
    return n


def _modelos(porta, falhas):
    """/modelos.json abre e tem todos os modelos que os .js pedem com modelo('módulo/nome')."""
    from sgq.nucleo.constantes import STATIC
    st, corpo = _pedir(porta, "/modelos.json")
    if st != 200:
        falhas.append("Os modelos de página (/modelos.json) não abrem (estado %s)." % st)
        return 0
    modelos = json.loads(corpo.decode("utf-8"))
    pedidos = {}
    for raiz, _d, fs in os.walk(STATIC):
        for f in fs:
            if f.endswith(".js"):
                with open(os.path.join(raiz, f), encoding="utf-8", errors="replace") as fh:
                    for k in _RE_MODELO.findall(fh.read()):
                        pedidos.setdefault(k, f)
    em_falta = sorted(k for k in pedidos if k not in modelos)
    for k in em_falta[:20]:
        falhas.append("Falta o modelo de página «%s» (pedido por %s)." % (k, pedidos[k]))
    return len(pedidos)


def _rotas(porta, falhas):
    for r in ROTAS_API:
        st, _b = _pedir(porta, r)
        if st not in (200, 401, 403):
            falhas.append("A rota %s respondeu com o estado %s." % (r, st))
    return len(ROTAS_API)


def _base_dados(falhas):
    from sgq.nucleo.bd_acesso import ligar
    c = ligar()
    try:
        c.execute("SELECT COUNT(*) FROM utilizadores").fetchone()
    except Exception as x:
        falhas.append("A base de dados não respondeu: %s" % str(x)[:150])
    finally:
        c.close()
    return 1


def _versoes(falhas):
    """O site (config.js) e o servidor (versao.py) têm a mesma versão, e nenhum ficheiro com «build» está desatualizado."""
    from sgq.nucleo.constantes import STATIC
    from sgq.nucleo.versao import VERSAO, estado_ficheiros
    with open(os.path.join(STATIC, "nucleo", "js", "config.js"), encoding="utf-8") as f:
        m = re.search(r"SGQ_VERSAO\s*=\s*'([^']+)'", f.read())
    if m and m.group(1) != VERSAO:
        falhas.append("O site é da versão %s mas o servidor é da %s (atualização a meio)." % (m.group(1), VERSAO))
    mau = [x["f"] for x in estado_ficheiros() if not x["ok"]]
    for rel in mau[:20]:
        falhas.append("Ficheiro desatualizado ou em falta: %s." % rel)
    return 1


def verificar_instalacao(porta):
    """Corre todos os testes. Devolve {"ok": bool, "falhas": [texto…], "testes": n}."""
    from sgq.nucleo.log import LOG
    falhas, testes = [], 0
    for nome, fn in (("página", lambda: _ficheiros_da_pagina(porta, falhas)), ("modelos", lambda: _modelos(porta, falhas)),
                     ("rotas", lambda: _rotas(porta, falhas)), ("base de dados", lambda: _base_dados(falhas)), ("versões", lambda: _versoes(falhas))):
        try:
            testes += fn() or 0
        except Exception as x:  # erro do próprio teste (não da instalação): ignora e regista
            LOG.warning("Verificação da instalação: o teste «%s» não pôde correr (%s).", nome, x)
    return {"ok": not falhas, "falhas": falhas, "testes": testes}
