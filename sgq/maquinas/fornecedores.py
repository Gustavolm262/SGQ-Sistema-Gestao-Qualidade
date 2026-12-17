"""Máquinas › Cadastros › Fornecedores: criar, editar e apagar. Cada material pode estar ligado a um fornecedor (eq_materiais.fornecedor_id);
o material guarda também o nome (coluna «fornecedor»), que acompanha as mudanças de nome do fornecedor."""

import json

from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora

CAMPOS = (("nif", "NIF", 30), ("contacto", "Pessoa de contacto", 100), ("telefone", "Telefone", 40), ("email", "E-mail", 120), ("morada", "Morada", 200), ("obs", "Observações", 1000))


def _dados_fornecedor(d):
    nome = " ".join(_txt(d.get("nome")).split())
    if not nome:
        raise ValueError("Indique o nome do fornecedor.")
    if len(nome) > 100:
        raise ValueError("O nome do fornecedor pode ter no máximo 100 caracteres.")
    x = {"nome": nome, "ativo": 1 if d.get("ativo", True) else 0}
    for k, rot, n in CAMPOS:
        v = " ".join(_txt(d.get(k)).split()) if k != "obs" else _txt(d.get(k)).strip()
        if len(v) > n:
            raise ValueError("%s: no máximo %d caracteres." % (rot, n))
        x[k] = v
    if x["email"] and ("@" not in x["email"] or " " in x["email"]):
        raise ValueError("O e-mail do fornecedor não parece válido.")
    return x


def _duplicado(c, nome, excepto=None):
    for r in c.execute("SELECT id, nome FROM eq_fornecedores"):
        if r["id"] != excepto and r["nome"].casefold() == nome.casefold():
            return True
    return False


def criar_eq_fornecedor(c, u, d):
    x = _dados_fornecedor(d)
    with c:
        if _duplicado(c, x["nome"]):
            raise ErroHTTP(409, "Já existe um fornecedor com esse nome.")
        fid = c.execute("INSERT INTO eq_fornecedores(nome,nif,contacto,telefone,email,morada,obs,ativo,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?)",
                        (x["nome"], x["nif"], x["contacto"], x["telefone"], x["email"], x["morada"], x["obs"], x["ativo"], u["username"], agora())).lastrowid
        auditar(c, u["username"], "criar", "eq_fornecedor", fid, x["nome"], _campos_txt(*[(rot, x[k]) for k, rot, _n in CAMPOS if k != "obs"]))
        _bump_equip(c)
    return fid


def atualizar_eq_fornecedor(c, u, fid, d):
    x = _dados_fornecedor(d)
    with c:
        old = c.execute("SELECT * FROM eq_fornecedores WHERE id=?", (fid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Fornecedor não encontrado.")
        if _duplicado(c, x["nome"], fid):
            raise ErroHTTP(409, "Já existe um fornecedor com esse nome.")
        difs = {}
        if old["nome"] != x["nome"]:
            difs["Nome"] = [old["nome"], x["nome"]]
        if bool(old["ativo"]) != bool(x["ativo"]):
            difs["Estado"] = ["Ativo" if old["ativo"] else "Inativo", "Ativo" if x["ativo"] else "Inativo"]
        for k, rot, _n in CAMPOS:
            if (old[k] or "") != x[k]:
                difs[rot] = [old[k] or "", x[k]]
        if not difs:
            return
        c.execute("UPDATE eq_fornecedores SET nome=?,nif=?,contacto=?,telefone=?,email=?,morada=?,obs=?,ativo=?,alterado_por=?,alterado_em=? WHERE id=?",
                  (x["nome"], x["nif"], x["contacto"], x["telefone"], x["email"], x["morada"], x["obs"], x["ativo"], u["username"], agora(), fid))
        if old["nome"] != x["nome"]:  # os materiais ligados acompanham o novo nome
            c.execute("UPDATE eq_materiais SET fornecedor=? WHERE fornecedor_id=?", (x["nome"], fid))
            c.execute("UPDATE eq_mov SET fornecedor=? WHERE fornecedor_id=?", (x["nome"], fid))
        auditar(c, u["username"], "alterar", "eq_fornecedor", fid, x["nome"], json.dumps(difs, ensure_ascii=False))
        _bump_equip(c)


def apagar_eq_fornecedor(c, u, fid):
    with c:
        old = c.execute("SELECT * FROM eq_fornecedores WHERE id=?", (fid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Fornecedor não encontrado.")
        n = c.execute("SELECT COUNT(*) FROM eq_materiais WHERE fornecedor_id=?", (fid,)).fetchone()[0]
        nm = c.execute("SELECT COUNT(*) FROM eq_mov WHERE fornecedor_id=?", (fid,)).fetchone()[0]
        proteger(c, "O fornecedor «%s» já está ligado a %d material(is) e a %d movimento(s) de stock." % (old["nome"], n, nm), n + nm)
        _lixo_registo(c, "eq_fornecedor", old, old["nome"], u["username"])
        c.execute("UPDATE eq_materiais SET fornecedor_id=NULL WHERE fornecedor_id=?", (fid,))  # os materiais (se a proteção foi levantada) ficam só com o nome em texto
        c.execute("DELETE FROM eq_fornecedores WHERE id=?", (fid,))
        auditar(c, u["username"], "eliminar", "eq_fornecedor", fid, old["nome"], _campos_txt(("Materiais que estavam ligados", n or "")))
        _bump_equip(c)


def lista_fornecedores(c):
    return [{"id": r["id"], "nome": r["nome"], "nif": r["nif"] or "", "contacto": r["contacto"] or "", "telefone": r["telefone"] or "", "email": r["email"] or "",
             "morada": r["morada"] or "", "obs": r["obs"] or "", "ativo": bool(r["ativo"]), "uso": r["uso"],
             "criadoPor": r["criado_por"] or "", "criadoEm": r["criado_em"] or "", "altPor": r["alterado_por"] or "", "altEm": r["alterado_em"] or ""}
            for r in c.execute("SELECT x.*, (SELECT COUNT(*) FROM eq_materiais m WHERE m.fornecedor_id=x.id) AS uso FROM eq_fornecedores x ORDER BY lower(x.nome)")]


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.registos.lixeira import _lixo_registo
from sgq.documental.estado import _campos_txt
from sgq.maquinas.uso import proteger
from sgq.maquinas.util import _bump_equip
