"""Biblioteca de imagens (logótipos, ícones…) partilhada pelos designers de etiquetas e relatórios.
Quem pode editar relatórios acrescenta e apaga; quem vê relatórios pode usar as imagens."""

import base64
import re

from sgq.comum.saidas.relatorios import rel_pode_gerir, rel_pode_ver
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora

_IMG = re.compile(r"^data:image/(png|jpeg|webp|gif);base64,([A-Za-z0-9+/=]+)$")
MAX_BYTES = 1_500_000
MAX_IMAGENS = 300


def pode_ver(u):
    return any(rel_pode_ver(u, m) for m in ("maq", "rmm", "doc"))


def pode_gerir(u):
    return any(rel_pode_gerir(u, m) for m in ("maq", "rmm", "doc"))


def listar(c, u):
    if not pode_ver(u):
        raise ErroHTTP(403, "Não tem permissão para ver as imagens.")
    return {"gerir": pode_gerir(u), "lista": [{"id": r["id"], "nome": r["nome"], "por": r["criado_por"] or "", "em": (r["criado_em"] or "")[:16]}
                                              for r in c.execute("SELECT id, nome, criado_por, criado_em FROM biblioteca_imagens ORDER BY lower(nome), id")]}


def obter(c, u, iid):
    if not pode_ver(u):
        raise ErroHTTP(403, "Não tem permissão para ver as imagens.")
    r = c.execute("SELECT mime, conteudo FROM biblioteca_imagens WHERE id=?", (iid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Imagem não encontrada.")
    return r["mime"], bytes(r["conteudo"])


def guardar(c, u, d):
    if not pode_gerir(u):
        raise ErroHTTP(403, "Não tem permissão para acrescentar imagens (é preciso «Pode editar» em Relatórios).")
    nome = (d.get("nome") or "").strip()[:80]
    m = _IMG.match(d.get("src") or "")
    if not nome:
        raise ErroHTTP(400, "Dê um nome à imagem.")
    if not m:
        raise ErroHTTP(400, "Imagem inválida (use PNG, JPEG, WebP ou GIF).")
    dados = base64.b64decode(m.group(2))
    if len(dados) > MAX_BYTES:
        raise ErroHTTP(400, "A imagem é demasiado grande (máx. 1,5 MB).")
    with c:
        if c.execute("SELECT COUNT(*) FROM biblioteca_imagens").fetchone()[0] >= MAX_IMAGENS:
            raise ErroHTTP(400, "A biblioteca está cheia (%d imagens). Apague algumas." % MAX_IMAGENS)
        iid = c.execute("INSERT INTO biblioteca_imagens(nome,mime,conteudo,criado_por,criado_em) VALUES(?,?,?,?,?)",
                        (nome, "image/" + m.group(1), dados, u["username"], agora())).lastrowid
        auditar(c, u["username"], "criar", "imagem", iid, nome)
    return {"id": iid}


def apagar(c, u, iid):
    if not pode_gerir(u):
        raise ErroHTTP(403, "Não tem permissão para apagar imagens.")
    with c:
        r = c.execute("SELECT nome FROM biblioteca_imagens WHERE id=?", (iid,)).fetchone()
        if not r:
            raise ErroHTTP(404, "Imagem não encontrada.")
        c.execute("DELETE FROM biblioteca_imagens WHERE id=?", (iid,))
        auditar(c, u["username"], "apagar", "imagem", iid, r["nome"])
