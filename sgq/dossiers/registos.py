"""Dossiers › escrita: criar, guardar (identificação + índice), documentos de cada item, apagar (Reciclagem) e modelo de índice."""

import datetime
import json
import re

from sgq.comum.ajudas_modulo import aud, escolha, json_ou, meta_get, texto, txt
from sgq.comum.registos.lixeira import _lixo_registo
from sgq.dossiers import dados as D
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora

MAX_CAPS, MAX_ITENS, MAX_FICH_ITEM = 40, 60, 40
RE_ID = re.compile(r"^[A-Za-z0-9_-]{1,20}$")
TIPOS_OK = ("application/pdf", "image/jpeg", "image/png")


def _estrutura(d, existente_ids=None):
    """Valida o índice: capítulos e itens com código próprio, nomes nas 3 línguas e níveis 1 (item) ou 2 (subitem)."""
    if not isinstance(d, list):
        raise ErroHTTP(400, "Índice inválido.")
    if len(d) > MAX_CAPS:
        raise ErroHTTP(400, "Um dossier tem no máximo %d capítulos." % MAX_CAPS)
    vistos, out = set(), []
    for ch in d:
        if not isinstance(ch, dict) or not RE_ID.match(str(ch.get("id", ""))) or ch["id"] in vistos:
            raise ErroHTTP(400, "Capítulo inválido ou repetido.")
        vistos.add(ch["id"])
        itens = ch.get("items") if isinstance(ch.get("items"), list) else []
        if len(itens) > MAX_ITENS:
            raise ErroHTTP(400, "Um capítulo tem no máximo %d itens." % MAX_ITENS)
        its = []
        for it in itens:
            if not isinstance(it, dict) or not RE_ID.match(str(it.get("id", ""))) or it["id"] in vistos:
                raise ErroHTTP(400, "Item inválido ou repetido.")
            vistos.add(it["id"])
            its.append({"id": it["id"], "pt": texto(it.get("pt"), "Item (português)", 300, True), "en": texto(it.get("en"), "Item (inglês)", 300), "fr": texto(it.get("fr"), "Item (francês)", 300),
                        "lvl": 2 if it.get("lvl") == 2 else 1, "on": bool(it.get("on", True))})
        out.append({"id": ch["id"], "pt": texto(ch.get("pt"), "Capítulo (português)", 300, True), "en": texto(ch.get("en"), "Capítulo (inglês)", 300), "fr": texto(ch.get("fr"), "Capítulo (francês)", 300),
                    "on": bool(ch.get("on", True)), "items": its})
    return out


def _cabecalho(c, d, atual=None):
    num = texto(d.get("num"), "Nº da obra", 60, True)
    rev = texto(d.get("rev") or "00", "Revisão", 20, True)
    q = "SELECT id FROM dos_dossiers WHERE lower(num)=lower(?) AND rev=?" + (" AND id<>?" if atual else "")
    if c.execute(q, (num, rev) + ((atual["id"],) if atual else ())).fetchone():
        raise ErroHTTP(409, "Já existe o dossier da obra %s, revisão %s." % (num, rev))
    data = txt(d.get("data"))
    if data:
        try:
            datetime.date.fromisoformat(data)
        except ValueError:
            raise ErroHTTP(400, "Data inválida.")
    return {"num": num, "rev": rev, "cli": texto(d.get("cli"), "Cliente", 200), "obra": texto(d.get("obra"), "Obra", 200, True), "loc": texto(d.get("loc"), "Localização", 200),
            "exc": escolha(d.get("exc") or "EXC2", ("EXC1", "EXC2", "EXC3", "EXC4"), "Classe de execução"), "data": data, "vazios": 1 if d.get("vazios", True) else 0,
            "estado": escolha(d.get("estado") or "Em preparação", D.ESTADOS, "Estado")}


def _ver(r):
    return "%s#%s" % (r["alterado_em"] or r["criado_em"] or "", r["ver"] or 0)


def criar(c, u, d):
    """Dossier novo com o índice do modelo (ou, com «copiarDe», o índice de outro dossier, sem os documentos)."""
    h = _cabecalho(c, d)
    if d.get("copiarDe"):
        o = c.execute("SELECT estrutura FROM dos_dossiers WHERE id=?", (int(d["copiarDe"]),)).fetchone()
        if not o:
            raise ErroHTTP(404, "Dossier a copiar não encontrado.")
        est = json_ou(o["estrutura"], [])
    else:
        est = D.estrutura_nova(D.modelo(c))
    id_ = c.execute("INSERT INTO dos_dossiers(num, rev, cli, obra, loc, exc, data, vazios, estado, estrutura, criado_por, criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (h["num"], h["rev"], h["cli"], h["obra"], h["loc"], h["exc"], h["data"], h["vazios"], h["estado"], json.dumps(est, ensure_ascii=False), u["username"], agora())).lastrowid
    aud(c, u, "criar", "dos_dossier", id_, "%s rev. %s – %s" % (h["num"], h["rev"], h["obra"]), {"cliente": h["cli"]})
    return id_


def guardar(c, u, id_, d):
    atual = c.execute("SELECT * FROM dos_dossiers WHERE id=?", (id_,)).fetchone()
    if not atual:
        raise ErroHTTP(404, "Dossier não encontrado.")
    ver = txt(d.get("versao"))
    if ver and ver != _ver(atual):
        raise ErroHTTP(409, "Este dossier foi alterado por outra pessoa entretanto. Foi recarregado: confirme o que escreveu e repita.")
    h = _cabecalho(c, d, atual)
    sets, vals = ["num=?", "rev=?", "cli=?", "obra=?", "loc=?", "exc=?", "data=?", "vazios=?", "estado=?"], [h["num"], h["rev"], h["cli"], h["obra"], h["loc"], h["exc"], h["data"], h["vazios"], h["estado"]]
    dif = {k: [atual[k], h[k]] for k in ("num", "rev", "cli", "obra", "loc", "exc", "data", "estado") if (atual[k] or "") != (h[k] or "")}
    if "estrutura" in d:
        est = _estrutura(d["estrutura"])
        ids = {x["id"] for ch in est for x in [ch] + ch["items"]}
        for f in c.execute("SELECT * FROM dos_ficheiros WHERE dos_id=?", (id_,)).fetchall():
            if f["item"] not in ids:  # o item saiu do índice: os documentos vão para a Reciclagem
                _remover_ficheiro(c, u, f, atual)
        sets.append("estrutura=?")
        vals.append(json.dumps(est, ensure_ascii=False))
        if json.dumps(est, ensure_ascii=False) != atual["estrutura"]:
            dif["indice"] = "alterado"
    c.execute("UPDATE dos_dossiers SET %s, alterado_por=?, alterado_em=?, ver=ver+1 WHERE id=?" % ", ".join(sets), tuple(vals) + (u["username"], agora(), id_))
    if dif:
        aud(c, u, "alterar", "dos_dossier", id_, "%s rev. %s – %s" % (h["num"], h["rev"], h["obra"]), dif)


def _toca(c, id_):
    c.execute("UPDATE dos_dossiers SET ver=ver+1 WHERE id=?", (id_,))


def anexar(c, u, id_, item, nome, mime, dados):
    r = c.execute("SELECT * FROM dos_dossiers WHERE id=?", (id_,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Dossier não encontrado.")
    if not any(x["id"] == item for ch in json_ou(r["estrutura"], []) for x in ch["items"]):
        raise ErroHTTP(404, "Item não encontrado no índice. Guarde o índice primeiro.")
    if not dados:
        raise ErroHTTP(400, "O ficheiro está vazio.")
    nome = (nome or "ficheiro").replace("\\", "/").split("/")[-1][:200] or "ficheiro"
    if dados[:5] == b"%PDF-":
        mime = "application/pdf"
    elif dados[:3] == b"\xff\xd8\xff":
        mime = "image/jpeg"
    elif dados[:8] == b"\x89PNG\r\n\x1a\n":
        mime = "image/png"
    else:
        raise ErroHTTP(400, "Só se aceitam PDF, JPG e PNG. Documentos Word ou Excel têm de ser exportados para PDF.")
    n = c.execute("SELECT COUNT(*), COALESCE(MAX(ordem),0) FROM dos_ficheiros WHERE dos_id=? AND item=?", (id_, item)).fetchone()
    if n[0] >= MAX_FICH_ITEM:
        raise ErroHTTP(400, "Um item tem no máximo %d documentos." % MAX_FICH_ITEM)
    fid = c.execute("INSERT INTO dos_ficheiros(dos_id, item, ordem, nome, mime, tamanho, conteudo, criado_por, criado_em) VALUES(?,?,?,?,?,?,?,?,?)", (id_, item, n[1] + 1, nome, mime, len(dados), dados, u["username"], agora())).lastrowid
    aud(c, u, "anexar", "dos_ficheiro", fid, "%s · %s" % (r["num"], nome), {"item": item})
    _toca(c, id_)
    return fid


def _remover_ficheiro(c, u, f, dos=None):
    dos = dos or c.execute("SELECT * FROM dos_dossiers WHERE id=?", (f["dos_id"],)).fetchone()
    titulo = "%s · %s" % (dos["num"] if dos else "dossier", f["nome"])
    _lixo_registo(c, "dos_ficheiro", f, titulo, u["username"], {"pai": dos["num"] if dos else ""})
    c.execute("DELETE FROM dos_ficheiros WHERE id=?", (f["id"],))
    aud(c, u, "remover", "dos_ficheiro", f["id"], titulo, "enviado para a Reciclagem")


def remover_ficheiro(c, u, fid):
    f = c.execute("SELECT * FROM dos_ficheiros WHERE id=?", (fid,)).fetchone()
    if not f:
        raise ErroHTTP(404, "Ficheiro não encontrado.")
    _remover_ficheiro(c, u, f)
    _toca(c, f["dos_id"])


def mover_ficheiro(c, u, fid, direcao):
    """Sobe (-1) ou desce (+1) um documento dentro do mesmo item (a ordem em que entra no PDF)."""
    f = c.execute("SELECT * FROM dos_ficheiros WHERE id=?", (fid,)).fetchone()
    if not f:
        raise ErroHTTP(404, "Ficheiro não encontrado.")
    L = c.execute("SELECT id FROM dos_ficheiros WHERE dos_id=? AND item=? ORDER BY ordem, id", (f["dos_id"], f["item"])).fetchall()
    ids = [x["id"] for x in L]
    i = ids.index(fid)
    j = i + (-1 if direcao < 0 else 1)
    if 0 <= j < len(ids):
        ids[i], ids[j] = ids[j], ids[i]
        for k, x in enumerate(ids):
            c.execute("UPDATE dos_ficheiros SET ordem=? WHERE id=?", (k + 1, x))
        _toca(c, f["dos_id"])


def apagar(c, u, id_):
    r = c.execute("SELECT * FROM dos_dossiers WHERE id=?", (id_,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Dossier não encontrado.")
    titulo = "%s rev. %s – %s" % (r["num"], r["rev"], r["obra"])
    _lixo_registo(c, "dos_dossier", r, titulo, u["username"])
    c.execute("DELETE FROM dos_dossiers WHERE id=?", (id_,))
    aud(c, u, "apagar", "dos_dossier", id_, titulo, "enviado para a Reciclagem")


def marcar_gerado(c, u, id_):
    c.execute("UPDATE dos_dossiers SET gerado_em=?, gerado_por=? WHERE id=?", (agora(), u["username"], id_))
    r = c.execute("SELECT num, rev, obra FROM dos_dossiers WHERE id=?", (id_,)).fetchone()
    aud(c, u, "exportar", "dos_dossier", id_, "%s rev. %s – %s" % (r["num"], r["rev"], r["obra"]), "PDF do dossier gerado")


# ---------------------------------------------------------------- modelo de índice
def guardar_modelo(c, u, d):
    est = _estrutura(d)
    modelo = [{"pt": ch["pt"], "en": ch["en"], "fr": ch["fr"], "on": ch["on"], "items": [{k: v for k, v in it.items() if k != "id"} for it in ch["items"]]} for ch in est]
    _meta(c, D.CHAVE_MODELO, json.dumps(modelo, ensure_ascii=False))
    aud(c, u, "alterar", "dos_modelo", None, "Modelo de índice dos dossiers", {"capitulos": len(modelo)})


def repor_modelo(c, u):
    c.execute("DELETE FROM meta WHERE chave=?", (D.CHAVE_MODELO,))
    aud(c, u, "alterar", "dos_modelo", None, "Modelo de índice dos dossiers", "reposto o modelo original")
