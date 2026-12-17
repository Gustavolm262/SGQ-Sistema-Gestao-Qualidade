"""Famílias e grupos de materiais (cadastro): criar, renomear, ativar/inativar e apagar. Cada grupo pertence a uma família.
Os materiais guardam o nome do grupo e da família; ao renomear aqui, os materiais acompanham."""

import json
from sgq.nucleo import bd


def _nome(d, rot):
    n = " ".join(_txt(d.get("nome")).split())
    if not n:
        raise ValueError("Indique o nome %s." % rot)
    if len(n) > 60:
        raise ValueError("O nome pode ter no máximo 60 caracteres.")
    return n


def _duplicado(c, tabela, nome, onde="", par=(), excepto=None):
    """Compara em Python sem distinguir maiúsculas/acentuação de caixa (o «COLLATE NOCASE» não cobre letras acentuadas em todos os motores)."""
    for r in c.execute("SELECT id, nome FROM %s %s" % (tabela, onde), par):
        if r["id"] != excepto and r["nome"].casefold() == nome.casefold():
            return True
    return False


def lista_grupos(c):
    """Grupos com as suas famílias e o nº de materiais de cada um (para o ecrã e para os seletores)."""
    ug = {r["grupo"]: r["n"] for r in c.execute("SELECT grupo, COUNT(*) AS n FROM eq_materiais WHERE grupo<>'' GROUP BY grupo")}
    uf = {(r["grupo"], r["familia"]): r["n"] for r in c.execute("SELECT grupo, familia, COUNT(*) AS n FROM eq_materiais WHERE familia<>'' GROUP BY grupo, familia")}
    fams = {}
    for f in c.execute("SELECT id, grupo_id, nome, ativo FROM eq_familias ORDER BY lower(nome)"):
        fams.setdefault(f["grupo_id"], []).append({"id": f["id"], "nome": f["nome"], "ativo": bool(f["ativo"]), "grupoId": f["grupo_id"]})
    out = []
    for g in c.execute("SELECT id, nome, ativo FROM eq_grupos ORDER BY lower(nome)"):
        fl = fams.get(g["id"], [])
        for f in fl:
            f["uso"] = uf.get((g["nome"], f["nome"]), 0)
        out.append({"id": g["id"], "nome": g["nome"], "ativo": bool(g["ativo"]), "uso": ug.get(g["nome"], 0), "familias": fl})
    return out


def resolver_grupo_familia(c, grupo, familia):
    """Valida (e devolve com a grafia do cadastro) a família e o grupo escolhidos para um material."""
    if not grupo:
        return "", ""
    g = next((r for r in c.execute("SELECT id, nome FROM eq_grupos") if r["nome"].casefold() == grupo.casefold()), None)
    if not g:
        raise ValueError("A família «%s» não existe. Crie-a primeiro em Cadastros › Famílias e grupos." % grupo)
    if not familia:
        return g["nome"], ""
    f = next((r for r in c.execute("SELECT nome FROM eq_familias WHERE grupo_id=?", (g["id"],)) if r["nome"].casefold() == familia.casefold()), None)
    if not f:
        raise ValueError("O grupo «%s» não existe na família «%s». Crie-o primeiro em Cadastros › Famílias e grupos." % (familia, g["nome"]))
    return g["nome"], f["nome"]


def garantir_grupo_familia(c, quem, grupo, familia):
    """Para a importação de materiais: cria no cadastro o grupo/família que ainda não existam e devolve-os com a grafia do cadastro."""
    if not grupo:
        return "", ""
    g = next((r for r in c.execute("SELECT id, nome FROM eq_grupos") if r["nome"].casefold() == grupo.casefold()), None)
    if not g:
        gid = c.execute("INSERT INTO eq_grupos(nome,ativo,criado_por,criado_em) VALUES(?,1,?,?)", (grupo, quem, agora())).lastrowid
        g = {"id": gid, "nome": grupo}
    if not familia:
        return g["nome"], ""
    f = next((r for r in c.execute("SELECT nome FROM eq_familias WHERE grupo_id=?", (g["id"],)) if r["nome"].casefold() == familia.casefold()), None)
    if not f:
        c.execute("INSERT INTO eq_familias(grupo_id,nome,ativo,criado_por,criado_em) VALUES(?,?,1,?,?)", (g["id"], familia, quem, agora()))
        return g["nome"], familia
    return g["nome"], f["nome"]


def semear_grupos_familias(c):
    """Em cada arranque: o que já está escrito nos materiais (texto livre das versões antigas) passa para o cadastro, se ainda não estiver lá."""
    for r in c.execute("SELECT id, grupo, familia FROM eq_materiais WHERE grupo<>''").fetchall():
        g, f = garantir_grupo_familia(c, "(migração)", r["grupo"], r["familia"])
        if (g, f) != (r["grupo"], r["familia"]):  # uniformiza a grafia (ex.: «óleos» e «Óleos» passam a ser a mesma família)
            c.execute("UPDATE eq_materiais SET grupo=?, familia=? WHERE id=?", (g, f, r["id"]))
    c.commit()


def criar_grupo(c, u, d):
    nome = _nome(d, "da família")
    try:
        with c:
            if _duplicado(c, "eq_grupos", nome):
                raise ErroHTTP(409, "Já existe uma família com esse nome.")
            gid = c.execute("INSERT INTO eq_grupos(nome,ativo,criado_por,criado_em) VALUES(?,?,?,?)", (nome, 1 if d.get("ativo", True) else 0, u["username"], agora())).lastrowid
            auditar(c, u["username"], "criar", "eq_grupo", gid, nome, None)
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe uma família com esse nome.")
    return gid


def atualizar_grupo(c, u, gid, d):
    nome = _nome(d, "da família")
    ativo = 1 if d.get("ativo", True) else 0
    try:
        with c:
            old = c.execute("SELECT * FROM eq_grupos WHERE id=?", (gid,)).fetchone()
            if not old:
                raise ErroHTTP(404, "Família não encontrada.")
            if _duplicado(c, "eq_grupos", nome, excepto=gid):
                raise ErroHTTP(409, "Já existe uma família com esse nome.")
            difs = {}
            if old["nome"] != nome:
                difs["Nome"] = [old["nome"], nome]
            if bool(old["ativo"]) != bool(ativo):
                difs["Estado"] = ["Ativo" if old["ativo"] else "Inativo", "Ativo" if ativo else "Inativo"]
            if not difs:
                return
            c.execute("UPDATE eq_grupos SET nome=?,ativo=?,alterado_por=?,alterado_em=? WHERE id=?", (nome, ativo, u["username"], agora(), gid))
            if old["nome"] != nome:
                n = c.execute("UPDATE eq_materiais SET grupo=? WHERE grupo=?", (nome, old["nome"])).rowcount
                if n:
                    difs["Materiais atualizados"] = ["", str(n)]
            auditar(c, u["username"], "alterar", "eq_grupo", gid, nome, json.dumps(difs, ensure_ascii=False))
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe uma família com esse nome.")


def apagar_grupo(c, u, gid):
    with c:
        old = c.execute("SELECT * FROM eq_grupos WHERE id=?", (gid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Família não encontrada.")
        n = c.execute("SELECT COUNT(*) FROM eq_materiais WHERE grupo=?", (old["nome"],)).fetchone()[0]
        proteger(c, "A família «%s» já está em uso em %d material(is)." % (old["nome"], n), n, "Ponha-a Inativa em vez de a apagar (ou mude esses materiais de família).")
        nf = c.execute("SELECT COUNT(*) FROM eq_familias WHERE grupo_id=?", (gid,)).fetchone()[0]
        if nf:
            raise ErroHTTP(409, "A família tem %d grupo(s). Apague-os primeiro." % nf)
        _lixo_registo(c, "eq_grupo", old, old["nome"], u["username"])
        c.execute("DELETE FROM eq_grupos WHERE id=?", (gid,))
        auditar(c, u["username"], "eliminar", "eq_grupo", gid, old["nome"], None)
        _bump_equip(c)


def criar_familia(c, u, d):
    nome = _nome(d, "do grupo")
    try:
        gid = int(d.get("grupoId"))
    except (TypeError, ValueError):
        raise ValueError("Escolha a família do grupo.")
    try:
        with c:
            g = c.execute("SELECT nome FROM eq_grupos WHERE id=?", (gid,)).fetchone()
            if not g:
                raise ErroHTTP(404, "Família não encontrada.")
            if _duplicado(c, "eq_familias", nome, "WHERE grupo_id=?", (gid,)):
                raise ErroHTTP(409, "Essa família já tem um grupo com esse nome.")
            fid = c.execute("INSERT INTO eq_familias(grupo_id,nome,ativo,criado_por,criado_em) VALUES(?,?,?,?,?)", (gid, nome, 1 if d.get("ativo", True) else 0, u["username"], agora())).lastrowid
            auditar(c, u["username"], "criar", "eq_familia", fid, nome, _campos_txt(("Família", g["nome"])))
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Essa família já tem um grupo com esse nome.")
    return fid


def atualizar_familia(c, u, fid, d):
    nome = _nome(d, "do grupo")
    ativo = 1 if d.get("ativo", True) else 0
    try:
        with c:
            old = c.execute("SELECT f.*, g.nome AS gnome FROM eq_familias f JOIN eq_grupos g ON g.id=f.grupo_id WHERE f.id=?", (fid,)).fetchone()
            if not old:
                raise ErroHTTP(404, "Grupo não encontrado.")
            if _duplicado(c, "eq_familias", nome, "WHERE grupo_id=?", (old["grupo_id"],), excepto=fid):
                raise ErroHTTP(409, "Essa família já tem um grupo com esse nome.")
            difs = {}
            if old["nome"] != nome:
                difs["Nome"] = [old["nome"], nome]
            if bool(old["ativo"]) != bool(ativo):
                difs["Estado"] = ["Ativa" if old["ativo"] else "Inativa", "Ativa" if ativo else "Inativa"]
            if not difs:
                return
            c.execute("UPDATE eq_familias SET nome=?,ativo=?,alterado_por=?,alterado_em=? WHERE id=?", (nome, ativo, u["username"], agora(), fid))
            if old["nome"] != nome:
                n = c.execute("UPDATE eq_materiais SET familia=? WHERE grupo=? AND familia=?", (nome, old["gnome"], old["nome"])).rowcount
                if n:
                    difs["Materiais atualizados"] = ["", str(n)]
            auditar(c, u["username"], "alterar", "eq_familia", fid, "%s › %s" % (old["gnome"], nome), json.dumps(difs, ensure_ascii=False))
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Essa família já tem um grupo com esse nome.")


def apagar_familia(c, u, fid):
    with c:
        old = c.execute("SELECT f.*, g.nome AS gnome FROM eq_familias f JOIN eq_grupos g ON g.id=f.grupo_id WHERE f.id=?", (fid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Grupo não encontrado.")
        n = c.execute("SELECT COUNT(*) FROM eq_materiais WHERE grupo=? AND familia=?", (old["gnome"], old["nome"])).fetchone()[0]
        proteger(c, "O grupo «%s» já está em uso em %d material(is)." % (old["nome"], n), n, "Ponha-o Inativo em vez de o apagar (ou mude esses materiais de grupo).")
        _lixo_registo(c, "eq_familia", old, "%s › %s" % (old["gnome"], old["nome"]), u["username"], {"pai": old["gnome"]})
        c.execute("DELETE FROM eq_familias WHERE id=?", (fid,))
        auditar(c, u["username"], "eliminar", "eq_familia", fid, "%s › %s" % (old["gnome"], old["nome"]), None)
        _bump_equip(c)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.cadastros.grupos_cat import Catalogo
from sgq.documental.estado import _campos_txt
from sgq.maquinas.uso import proteger
from sgq.maquinas.util import _bump_equip

# cadastro de grupos e famílias dos EQUIPAMENTOS (separado do dos materiais, que está acima)
CAT_EQ = Catalogo("eq_egrupos", "eq_efamilias", "equipamentos", "eq_e", "equipamento(s)", "Cadastros › Famílias e grupos de equipamentos", _bump_equip, proteger=proteger)
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
from sgq.comum.registos.lixeira import _lixo_registo
