"""Tipos de intervenção preventiva e unidades de medida: criar, editar, apagar."""

import json
from sgq.nucleo import bd


# --- catálogo de intervenções preventivas («tipos de intervenção»)
def _texto_tipo(d):
    t = " ".join(_txt(d.get("t")).split())
    if not t:
        raise ValueError("Indique o texto da intervenção preventiva.")
    if len(t) > 200:
        raise ValueError("O texto da intervenção preventiva pode ter no máximo 200 caracteres.")
    return t


def criar_eq_tipo(c, u, d):
    t = _texto_tipo(d)
    try:
        with c:
            tid = c.execute("INSERT INTO eq_tipos(texto,ativo,criado_por,criado_em) VALUES(?,1,?,?)", (t, u["username"], agora())).lastrowid
            auditar(c, u["username"], "criar", "eq_tipo", tid, t, None)
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe uma intervenção preventiva com esse texto.")
    return tid


def atualizar_eq_tipo(c, u, tid, d):
    t = _texto_tipo(d)
    ativo = 1 if d.get("ativo", True) else 0
    try:
        with c:
            old = c.execute("SELECT * FROM eq_tipos WHERE id=?", (tid,)).fetchone()
            if not old:
                raise ErroHTTP(404, "Intervenção preventiva não encontrada.")
            difs = {}
            if old["texto"] != t:
                difs["Texto"] = [old["texto"], t]
            if bool(old["ativo"]) != bool(ativo):
                difs["Estado"] = ["Ativa" if old["ativo"] else "Inativa", "Ativa" if ativo else "Inativa"]
            if not difs:
                return
            c.execute("UPDATE eq_tipos SET texto=?, ativo=?, alterado_por=?, alterado_em=? WHERE id=?", (t, ativo, u["username"], agora(), tid))
            auditar(c, u["username"], "alterar", "eq_tipo", tid, t, json.dumps(difs, ensure_ascii=False))
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe uma intervenção preventiva com esse texto.")


def apagar_eq_tipo(c, u, tid):
    with c:
        old = c.execute("SELECT * FROM eq_tipos WHERE id=?", (tid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Intervenção preventiva não encontrada.")
        n = c.execute("SELECT COUNT(*) FROM eq_plano WHERE tipo_id=?", (tid,)).fetchone()[0]
        if n:
            raise ErroHTTP(409, "A intervenção preventiva está no plano de %d equipamento(s). Ponha-a Inativa em vez de a apagar." % n)
        feitas = c.execute("SELECT COUNT(*) FROM eq_verif_hist WHERE tipo_id=?", (tid,)).fetchone()[0]
        feitas += c.execute("""SELECT COUNT(*) FROM eq_intervencoes WHERE extra=0 AND (itens LIKE ? OR itens LIKE ?)""", ('%"t": ' + str(tid) + ',%', '%"t": ' + str(tid) + '}%')).fetchone()[0]
        proteger(c, "A intervenção preventiva «%s» já foi usada em %d registo(s) (intervenções ou histórico dos planos)." % (old["texto"], feitas), feitas)
        _lixo_eq_tipo(c, old, u["username"])
        c.execute("DELETE FROM eq_mat_hab WHERE tipo_id=?", (tid,))
        c.execute("DELETE FROM eq_tipos WHERE id=?", (tid,))
        auditar(c, u["username"], "eliminar", "eq_tipo", tid, old["texto"], None)
        _bump_equip(c)


# --- unidades de medida e materiais (Máquinas › Cadastros)
def _dados_unidade(d):
    nome = " ".join(_txt(d.get("nome")).split())
    sigla = " ".join(_txt(d.get("sigla")).split())
    if not nome:
        raise ValueError("Indique o nome da unidade (ex.: Caixa, Litro).")
    if not sigla:
        raise ValueError("Indique a abreviatura da unidade (ex.: cx, l).")
    if len(nome) > 40 or len(sigla) > 12:
        raise ValueError("Nome (até 40 caracteres) ou abreviatura (até 12) demasiado longos.")
    return nome, sigla, 1 if d.get("ativo", True) else 0


def criar_eq_unidade(c, u, d):
    nome, sigla, ativo = _dados_unidade(d)
    try:
        with c:
            uid = c.execute("INSERT INTO eq_unidades(nome,sigla,ativo,criado_por,criado_em) VALUES(?,?,?,?,?)", (nome, sigla, ativo, u["username"], agora())).lastrowid
            auditar(c, u["username"], "criar", "eq_unidade", uid, nome, _campos_txt(("Abreviatura", sigla)))
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe uma unidade com esse nome.")
    return uid


def atualizar_eq_unidade(c, u, uid, d):
    nome, sigla, ativo = _dados_unidade(d)
    try:
        with c:
            old = c.execute("SELECT * FROM eq_unidades WHERE id=?", (uid,)).fetchone()
            if not old:
                raise ErroHTTP(404, "Unidade não encontrada.")
            difs = {}
            if old["nome"] != nome:
                difs["Nome"] = [old["nome"], nome]
            if old["sigla"] != sigla:
                difs["Abreviatura"] = [old["sigla"], sigla]
            if bool(old["ativo"]) != bool(ativo):
                difs["Estado"] = ["Ativa" if old["ativo"] else "Inativa", "Ativa" if ativo else "Inativa"]
            if not difs:
                return
            c.execute("UPDATE eq_unidades SET nome=?,sigla=?,ativo=?,alterado_por=?,alterado_em=? WHERE id=?", (nome, sigla, ativo, u["username"], agora(), uid))
            auditar(c, u["username"], "alterar", "eq_unidade", uid, nome, json.dumps(difs, ensure_ascii=False))
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe uma unidade com esse nome.")


def apagar_eq_unidade(c, u, uid):
    with c:
        old = c.execute("SELECT * FROM eq_unidades WHERE id=?", (uid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Unidade não encontrada.")
        n = c.execute("SELECT (SELECT COUNT(*) FROM eq_materiais WHERE unidade_id=?) + (SELECT COUNT(*) FROM eq_mat_conv WHERE unidade_id=?)", (uid, uid)).fetchone()[0]
        if n:
            raise ErroHTTP(409, "A unidade está em uso em %d material(is) (como unidade ou conversão). Ponha-a Inativa em vez de a apagar." % n)
        _lixo_registo(c, "eq_unidade", old, old["nome"], u["username"])
        c.execute("DELETE FROM eq_unidades WHERE id=?", (uid,))
        auditar(c, u["username"], "eliminar", "eq_unidade", uid, old["nome"], None)
        _bump_equip(c)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.registos.lixeira import _lixo_eq_tipo
from sgq.documental.estado import _campos_txt
from sgq.maquinas.uso import proteger
from sgq.maquinas.util import _bump_equip
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
from sgq.comum.registos.lixeira import _lixo_registo
