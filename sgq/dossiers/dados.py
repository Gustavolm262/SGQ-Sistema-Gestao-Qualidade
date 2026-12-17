"""Dossiers › leitura: lista de dossiers, ficha (identificação, índice e documentos por item) e modelo de índice."""

import json
import os

from sgq.comum.ajudas_modulo import json_ou, meta_get
from sgq.dossiers.permissoes import pode_apagar, pode_criar

CHAVE_MODELO = "dos_modelo"
ESTADOS = ("Em preparação", "Emitido")
PASTA = os.path.dirname(__file__)


def modelo_inicial():
    with open(os.path.join(PASTA, "modelo_inicial.json"), encoding="utf-8") as f:
        return json.load(f)


def estrutura_nova(caps):
    """Dá um código a cada capítulo (c1, c2…) e a cada item (i1, i2…) de um modelo."""
    out, n = [], 0
    for k, ch in enumerate(caps, 1):
        itens = []
        for it in ch.get("items", []):
            n += 1
            itens.append({"id": "i%d" % n, "pt": it.get("pt", ""), "en": it.get("en", ""), "fr": it.get("fr", ""), "lvl": 2 if it.get("lvl") == 2 else 1, "on": bool(it.get("on", True))})
        out.append({"id": "c%d" % k, "pt": ch.get("pt", ""), "en": ch.get("en", ""), "fr": ch.get("fr", ""), "on": bool(ch.get("on", True)), "items": itens})
    return out


def modelo(c):
    """O modelo de índice (capítulos e itens sem códigos) guardado, ou o do dossier original."""
    m = json_ou(meta_get(c, CHAVE_MODELO, ""), None)
    return m if isinstance(m, list) and m else modelo_inicial()


def numerar(est):
    """Numeração do índice: capítulo n, item n.a, subitem n.a.b (só contam os que estão ativos). Devolve {id: número}."""
    m, c = {}, 0
    for ch in est:
        if not ch.get("on"):
            continue
        c += 1
        m[ch["id"]] = str(c)
        a = b = 0
        for it in ch["items"]:
            if not it.get("on"):
                continue
            if it.get("lvl") == 1:
                a += 1
                b = 0
                m[it["id"]] = "%d.%d" % (c, a)
            else:
                b += 1
                m[it["id"]] = "%d.%d.%d" % (c, max(a, 1), b)
    return m


def _cab(r):
    return {"id": r["id"], "num": r["num"], "cli": r["cli"], "obra": r["obra"], "loc": r["loc"] or "", "exc": r["exc"], "data": r["data"] or "", "rev": r["rev"], "vazios": bool(r["vazios"]),
            "estado": r["estado"], "geradoEm": r["gerado_em"] or "", "geradoPor": r["gerado_por"] or "", "criadoPor": r["criado_por"] or "", "criadoEm": r["criado_em"] or "",
            "alteradoPor": r["alterado_por"] or "", "alteradoEm": r["alterado_em"] or "", "versao": "%s#%s" % (r["alterado_em"] or r["criado_em"] or "", r["ver"] or 0)}


def ficheiros(c, dos_id):
    """{código do item: [{id, nome, tamanho, mime}]} (sem o conteúdo)."""
    out = {}
    for f in c.execute("SELECT id, item, nome, mime, tamanho FROM dos_ficheiros WHERE dos_id=? ORDER BY item, ordem, id", (dos_id,)):
        out.setdefault(f["item"], []).append({"id": f["id"], "nome": f["nome"], "mime": f["mime"] or "", "tamanho": f["tamanho"] or 0})
    return out


def ficha(c, id_):
    r = c.execute("SELECT * FROM dos_dossiers WHERE id=?", (id_,)).fetchone()
    if not r:
        return None
    o = _cab(r)
    o["estrutura"] = json_ou(r["estrutura"], [])
    o["ficheiros"] = ficheiros(c, id_)
    o["numeros"] = numerar(o["estrutura"])
    return o


def lista(c):
    out = []
    for r in c.execute("SELECT * FROM dos_dossiers ORDER BY data DESC, num DESC, id DESC"):
        o = _cab(r)
        est = json_ou(r["estrutura"], [])
        itens = [it for ch in est if ch.get("on") for it in ch["items"] if it.get("on")]
        com = {f["item"] for f in c.execute("SELECT DISTINCT item FROM dos_ficheiros WHERE dos_id=?", (r["id"],))}
        o["capitulos"] = sum(1 for ch in est if ch.get("on"))
        o["itens"] = len(itens)
        o["itensComDocs"] = sum(1 for it in itens if it["id"] in com)
        o["nFicheiros"] = c.execute("SELECT COUNT(*) FROM dos_ficheiros WHERE dos_id=?", (r["id"],)).fetchone()[0]
        out.append(o)
    return out


def tudo(c, u):
    return {"dossiers": lista(c), "estados": list(ESTADOS), "pode": {"criar": pode_criar(u), "apagar": pode_apagar(u)}}
