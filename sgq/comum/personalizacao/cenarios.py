"""Cenários de colunas das listas: cada pessoa guarda o seu (no servidor, segue-a em qualquer computador) e qualquer pessoa pode
escolher um cenário feito por outra. As escolhas pessoais de cada lista ficam nas preferências do utilizador (chave «cols»)."""

import json
import re

from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora

_RE_LISTA = re.compile(r"^[a-z][a-z0-9_]{1,30}$")


def _lista(v):
    v = (v or "").strip()
    if not _RE_LISTA.match(v):
        raise ErroHTTP(400, "Lista inválida.")
    return v


def _chaves(v):
    if not isinstance(v, list) or not v or len(v) > 80 or any(not isinstance(k, str) or not 0 < len(k) <= 80 for k in v):
        raise ErroHTTP(400, "Escolha pelo menos uma coluna.")
    return list(dict.fromkeys(v))


def listar_cenarios(c, lista):
    lista = _lista(lista)
    return [{"id": r["id"], "nome": r["nome"], "dono": r["dono"], "donoId": r["dono_id"], "chaves": json.loads(r["chaves"] or "[]")}
            for r in c.execute("SELECT s.id, s.nome, s.dono_id, s.chaves, COALESCE(u.username, '?') AS dono FROM cenarios_colunas s "
                               "LEFT JOIN utilizadores u ON u.id=s.dono_id WHERE s.lista=? ORDER BY lower(s.nome)", (lista,))]


def gravar_cenario(c, u, d):
    lista, chaves = _lista(d.get("lista")), _chaves(d.get("chaves"))
    nome = (d.get("nome") or "").strip()
    if not nome or len(nome) > 60:
        raise ErroHTTP(400, "Dê um nome ao cenário (até 60 letras).")
    with c:
        antigo = c.execute("SELECT id, dono_id FROM cenarios_colunas WHERE lista=? AND lower(nome)=lower(?)", (lista, nome)).fetchone()
        if antigo:  # mesmo nome: só o dono (ou um administrador) o pode substituir
            if antigo["dono_id"] != u["id"] and u["papel"] != "admin":
                raise ErroHTTP(409, "Já existe um cenário com esse nome, feito por outra pessoa. Escolha outro nome.")
            c.execute("UPDATE cenarios_colunas SET chaves=? WHERE id=?", (json.dumps(chaves), antigo["id"]))
            cid = antigo["id"]
        else:
            cid = c.execute("INSERT INTO cenarios_colunas(lista,nome,dono_id,chaves,criado_em) VALUES(?,?,?,?,?)",
                            (lista, nome, u["id"], json.dumps(chaves), agora())).lastrowid
        auditar(c, u["username"], "guardar", "cenario_colunas", cid, "%s · %s" % (lista, nome))
    return {"id": cid}


def apagar_cenario(c, u, cid):
    with c:
        r = c.execute("SELECT lista, nome, dono_id FROM cenarios_colunas WHERE id=?", (cid,)).fetchone()
        if not r:
            raise ErroHTTP(404, "Cenário não encontrado.")
        if r["dono_id"] != u["id"] and u["papel"] != "admin":
            raise ErroHTTP(403, "Só quem fez o cenário (ou um administrador) o pode apagar.")
        c.execute("DELETE FROM cenarios_colunas WHERE id=?", (cid,))
        auditar(c, u["username"], "apagar", "cenario_colunas", cid, "%s · %s" % (r["lista"], r["nome"]))
