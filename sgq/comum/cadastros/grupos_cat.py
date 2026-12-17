"""Cadastro de famílias e grupos reutilizável (RMM e equipamentos de Máquinas): criar, renomear, ativar/inativar e apagar.
Cada grupo pertence a uma família. A tabela que usa o cadastro (equipamentos) guarda o NOME do grupo e da família; ao renomear aqui, ela acompanha.
(Os grupos de materiais de Máquinas têm o seu próprio código, em sgq/maquinas/grupos.py.)"""

import json

from sgq.nucleo import bd
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora


class Catalogo:
    def __init__(self, tg, tf, uso, pref, rotulo, onde, bump=None, lixo=None, proteger=None):
        """tg/tf: tabelas de grupos e famílias; uso: tabela com as colunas «grupo» e «familia» (texto); pref: prefixo da auditoria (ex.: «rmm_»);
        rotulo: o que se conta («equipamento(s)»); onde: caminho do ecrã, para as mensagens; bump: função chamada após cada alteração; lixo: função (c, «grupo»/«familia», registo, título, utilizador, extra) chamada antes de apagar, para guardar na Reciclagem."""
        self.tg, self.tf, self.uso, self.pref, self.rotulo, self.onde, self.bump = tg, tf, uso, pref, rotulo, onde, bump or (lambda c: None)
        self.lixo = lixo
        self.proteger = proteger  # função opcional (c, descrição, n, sugestão): decide se o que está em uso pode ser apagado (usada por Máquinas); sem ela, o que está em uso nunca se apaga

    # ---------------------------------------------------------------- utilitários
    @staticmethod
    def _nome(d, rot):
        n = " ".join(_txt(d.get("nome")).split())
        if not n:
            raise ErroHTTP(400, "Indique o nome %s." % rot)
        if len(n) > 60:
            raise ErroHTTP(400, "O nome pode ter no máximo 60 caracteres.")
        return n

    @staticmethod
    def _duplicado(c, tabela, nome, onde="", par=(), excepto=None):
        for r in c.execute("SELECT id, nome FROM %s %s" % (tabela, onde), par):
            if r["id"] != excepto and r["nome"].casefold() == nome.casefold():
                return True
        return False

    # ---------------------------------------------------------------- leitura
    def lista(self, c):
        ug = {r["grupo"]: r["n"] for r in c.execute("SELECT grupo, COUNT(*) AS n FROM %s WHERE grupo<>'' GROUP BY grupo" % self.uso)}
        uf = {(r["grupo"], r["familia"]): r["n"] for r in c.execute("SELECT grupo, familia, COUNT(*) AS n FROM %s WHERE familia<>'' GROUP BY grupo, familia" % self.uso)}
        fams = {}
        for f in c.execute("SELECT id, grupo_id, nome, ativo FROM %s ORDER BY lower(nome)" % self.tf):
            fams.setdefault(f["grupo_id"], []).append({"id": f["id"], "nome": f["nome"], "ativo": bool(f["ativo"]), "grupoId": f["grupo_id"]})
        out = []
        for g in c.execute("SELECT id, nome, ativo FROM %s ORDER BY lower(nome)" % self.tg):
            fl = fams.get(g["id"], [])
            for f in fl:
                f["uso"] = uf.get((g["nome"], f["nome"]), 0)
            out.append({"id": g["id"], "nome": g["nome"], "ativo": bool(g["ativo"]), "uso": ug.get(g["nome"], 0), "familias": fl})
        return out

    def resolver(self, c, grupo, familia):
        """Valida (e devolve com a grafia do cadastro) a família e o grupo escolhidos."""
        grupo, familia = _txt(grupo).strip(), _txt(familia).strip()
        if not grupo:
            if familia:
                raise ErroHTTP(400, "Escolha a família antes do grupo.")
            return "", ""
        g = next((r for r in c.execute("SELECT id, nome FROM %s" % self.tg) if r["nome"].casefold() == grupo.casefold()), None)
        if not g:
            raise ErroHTTP(400, "A família «%s» não existe. Crie-a primeiro em %s." % (grupo, self.onde))
        if not familia:
            return g["nome"], ""
        f = next((r for r in c.execute("SELECT nome FROM %s WHERE grupo_id=?" % self.tf, (g["id"],)) if r["nome"].casefold() == familia.casefold()), None)
        if not f:
            raise ErroHTTP(400, "O grupo «%s» não existe na família «%s». Crie-o primeiro em %s." % (familia, g["nome"], self.onde))
        return g["nome"], f["nome"]

    def garantir(self, c, quem, grupo, familia):
        """Para as importações: cria o grupo/família que ainda não exista e devolve-os com a grafia do cadastro."""
        grupo, familia = _txt(grupo).strip(), _txt(familia).strip()
        if not grupo:
            return "", ""
        g = next((r for r in c.execute("SELECT id, nome FROM %s" % self.tg) if r["nome"].casefold() == grupo.casefold()), None)
        if not g:
            gid = c.execute("INSERT INTO %s(nome,ativo,criado_por,criado_em) VALUES(?,1,?,?)" % self.tg, (grupo, quem, agora())).lastrowid
            g = {"id": gid, "nome": grupo}
        if not familia:
            return g["nome"], ""
        f = next((r for r in c.execute("SELECT nome FROM %s WHERE grupo_id=?" % self.tf, (g["id"],)) if r["nome"].casefold() == familia.casefold()), None)
        if not f:
            c.execute("INSERT INTO %s(grupo_id,nome,ativo,criado_por,criado_em) VALUES(?,?,1,?,?)" % self.tf, (g["id"], familia, quem, agora()))
            return g["nome"], familia
        return g["nome"], f["nome"]

    # ---------------------------------------------------------------- grupos
    def criar_grupo(self, c, u, d):
        nome = self._nome(d, "da família")
        try:
            with c:
                if self._duplicado(c, self.tg, nome):
                    raise ErroHTTP(409, "Já existe uma família com esse nome.")
                gid = c.execute("INSERT INTO %s(nome,ativo,criado_por,criado_em) VALUES(?,?,?,?)" % self.tg, (nome, 1 if d.get("ativo", True) else 0, u["username"], agora())).lastrowid
                auditar(c, u["username"], "criar", self.pref + "grupo", gid, nome, None)
                self.bump(c)
        except bd.ErroIntegridade:
            raise ErroHTTP(409, "Já existe uma família com esse nome.")
        return gid

    def atualizar_grupo(self, c, u, gid, d):
        nome = self._nome(d, "da família")
        ativo = 1 if d.get("ativo", True) else 0
        try:
            with c:
                old = c.execute("SELECT * FROM %s WHERE id=?" % self.tg, (gid,)).fetchone()
                if not old:
                    raise ErroHTTP(404, "Família não encontrada.")
                if self._duplicado(c, self.tg, nome, excepto=gid):
                    raise ErroHTTP(409, "Já existe uma família com esse nome.")
                difs = {}
                if old["nome"] != nome:
                    difs["Nome"] = [old["nome"], nome]
                if bool(old["ativo"]) != bool(ativo):
                    difs["Estado"] = ["Ativo" if old["ativo"] else "Inativo", "Ativo" if ativo else "Inativo"]
                if not difs:
                    return
                c.execute("UPDATE %s SET nome=?,ativo=?,alterado_por=?,alterado_em=? WHERE id=?" % self.tg, (nome, ativo, u["username"], agora(), gid))
                if old["nome"] != nome:
                    n = c.execute("UPDATE %s SET grupo=? WHERE grupo=?" % self.uso, (nome, old["nome"])).rowcount
                    if n:
                        difs["Atualizados"] = ["", str(n)]
                auditar(c, u["username"], "alterar", self.pref + "grupo", gid, nome, json.dumps(difs, ensure_ascii=False))
                self.bump(c)
        except bd.ErroIntegridade:
            raise ErroHTTP(409, "Já existe uma família com esse nome.")

    def apagar_grupo(self, c, u, gid):
        with c:
            old = c.execute("SELECT * FROM %s WHERE id=?" % self.tg, (gid,)).fetchone()
            if not old:
                raise ErroHTTP(404, "Família não encontrada.")
            n = c.execute("SELECT COUNT(*) FROM %s WHERE grupo=?" % self.uso, (old["nome"],)).fetchone()[0]
            if n and self.proteger:
                self.proteger(c, "A família «%s» já está em uso em %d %s." % (old["nome"], n, self.rotulo), n, "Ponha-a Inativa em vez de a apagar (ou mude esses registos de família).")
            elif n:
                raise ErroHTTP(409, "A família está em uso em %d %s. Ponha-a Inativa em vez de a apagar (ou mude esses registos de família)." % (n, self.rotulo))
            nf = c.execute("SELECT COUNT(*) FROM %s WHERE grupo_id=?" % self.tf, (gid,)).fetchone()[0]
            if nf:
                raise ErroHTTP(409, "A família tem %d grupo(s). Apague-os primeiro." % nf)
            if self.lixo:
                self.lixo(c, "grupo", old, old["nome"], u["username"])
            c.execute("DELETE FROM %s WHERE id=?" % self.tg, (gid,))
            auditar(c, u["username"], "eliminar", self.pref + "grupo", gid, old["nome"], None)
            self.bump(c)

    # ---------------------------------------------------------------- famílias
    def criar_familia(self, c, u, d):
        nome = self._nome(d, "do grupo")
        try:
            gid = int(d.get("grupoId"))
        except (TypeError, ValueError):
            raise ErroHTTP(400, "Escolha a família do grupo.")
        try:
            with c:
                g = c.execute("SELECT nome FROM %s WHERE id=?" % self.tg, (gid,)).fetchone()
                if not g:
                    raise ErroHTTP(404, "Família não encontrada.")
                if self._duplicado(c, self.tf, nome, "WHERE grupo_id=?", (gid,)):
                    raise ErroHTTP(409, "Essa família já tem um grupo com esse nome.")
                fid = c.execute("INSERT INTO %s(grupo_id,nome,ativo,criado_por,criado_em) VALUES(?,?,?,?,?)" % self.tf,
                                (gid, nome, 1 if d.get("ativo", True) else 0, u["username"], agora())).lastrowid
                auditar(c, u["username"], "criar", self.pref + "familia", fid, nome, json.dumps({"Família": g["nome"]}, ensure_ascii=False))
                self.bump(c)
        except bd.ErroIntegridade:
            raise ErroHTTP(409, "Essa família já tem um grupo com esse nome.")
        return fid

    def atualizar_familia(self, c, u, fid, d):
        nome = self._nome(d, "do grupo")
        ativo = 1 if d.get("ativo", True) else 0
        try:
            with c:
                old = c.execute("SELECT f.*, g.nome AS gnome FROM %s f JOIN %s g ON g.id=f.grupo_id WHERE f.id=?" % (self.tf, self.tg), (fid,)).fetchone()
                if not old:
                    raise ErroHTTP(404, "Grupo não encontrado.")
                if self._duplicado(c, self.tf, nome, "WHERE grupo_id=?", (old["grupo_id"],), excepto=fid):
                    raise ErroHTTP(409, "Essa família já tem um grupo com esse nome.")
                difs = {}
                if old["nome"] != nome:
                    difs["Nome"] = [old["nome"], nome]
                if bool(old["ativo"]) != bool(ativo):
                    difs["Estado"] = ["Ativa" if old["ativo"] else "Inativa", "Ativa" if ativo else "Inativa"]
                if not difs:
                    return
                c.execute("UPDATE %s SET nome=?,ativo=?,alterado_por=?,alterado_em=? WHERE id=?" % self.tf, (nome, ativo, u["username"], agora(), fid))
                if old["nome"] != nome:
                    n = c.execute("UPDATE %s SET familia=? WHERE grupo=? AND familia=?" % self.uso, (nome, old["gnome"], old["nome"])).rowcount
                    if n:
                        difs["Atualizados"] = ["", str(n)]
                auditar(c, u["username"], "alterar", self.pref + "familia", fid, "%s › %s" % (old["gnome"], nome), json.dumps(difs, ensure_ascii=False))
                self.bump(c)
        except bd.ErroIntegridade:
            raise ErroHTTP(409, "Essa família já tem um grupo com esse nome.")

    def apagar_familia(self, c, u, fid):
        with c:
            old = c.execute("SELECT f.*, g.nome AS gnome FROM %s f JOIN %s g ON g.id=f.grupo_id WHERE f.id=?" % (self.tf, self.tg), (fid,)).fetchone()
            if not old:
                raise ErroHTTP(404, "Grupo não encontrado.")
            n = c.execute("SELECT COUNT(*) FROM %s WHERE grupo=? AND familia=?" % self.uso, (old["gnome"], old["nome"])).fetchone()[0]
            if n and self.proteger:
                self.proteger(c, "O grupo «%s» já está em uso em %d %s." % (old["nome"], n, self.rotulo), n, "Ponha-o Inativo em vez de o apagar (ou mude esses registos de grupo).")
            elif n:
                raise ErroHTTP(409, "O grupo está em uso em %d %s. Ponha-o Inativo em vez de o apagar (ou mude esses registos de grupo)." % (n, self.rotulo))
            if self.lixo:
                self.lixo(c, "familia", old, "%s › %s" % (old["gnome"], old["nome"]), u["username"], {"pai": old["gnome"]})
            c.execute("DELETE FROM %s WHERE id=?" % self.tf, (fid,))
            auditar(c, u["username"], "eliminar", self.pref + "familia", fid, "%s › %s" % (old["gnome"], old["nome"]), None)
            self.bump(c)
