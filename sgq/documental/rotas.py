"""Rotas HTTP da gestão documental (/api/estado, /api/registos, /api/normas, /api/ficheiros, anexos, comentários, …) e métodos auxiliares do Pedido."""

from urllib.parse import parse_qs
from urllib.parse import quote
from urllib.parse import unquote
from urllib.parse import urlparse
import mimetypes
import os
from sgq.nucleo import bd


class DocumentalRotas:
    """Rotas HTTP e auxiliares da área «documental» (misturadas na classe Pedido)."""

    def _descarregar(self, fid):
        c = ligar()
        try:
            f = c.execute("SELECT nome, mime, conteudo FROM ficheiros WHERE id=?", (fid,)).fetchone()
        finally:
            c.close()
        if not f:
            return self._resp(404, b"Ficheiro nao encontrado")
        mime = f["mime"] or mimetypes.guess_type(f["nome"])[0] or "application/octet-stream"
        ver = mime == "application/pdf" or mime.startswith("image/") and "svg" not in mime
        disp = "%s; filename*=UTF-8''%s" % ("inline" if ver else "attachment", quote(f["nome"]))
        self._resp(200, f["conteudo"], mime, {"Content-Disposition": disp})


    # --- versões dos ficheiros dos documentos
    def _info_ficheiro(self, c, fid):
        f = c.execute("SELECT id, nome, tamanho, criado_por, criado_em, numero, nota FROM ficheiros WHERE id=?", (fid,)).fetchone()
        n = c.execute("SELECT COUNT(*) FROM ficheiro_versoes WHERE ficheiro_id=?", (fid,)).fetchone()[0]
        return {"id": f["id"], "name": f["nome"], "size": f["tamanho"], "url": "/api/ficheiros/%d" % f["id"],
                "por": f["criado_por"] or "", "em": f["criado_em"] or "", "num": f["numero"] or 1,
                "nota": f["nota"] or "", "nv": n}

    @staticmethod
    def _arquivar(c, fid):
        """Guarda a versão em vigor no histórico (cópia feita dentro da própria base de dados)."""
        c.execute("INSERT INTO ficheiro_versoes(ficheiro_id,numero,nome,mime,tamanho,conteudo,nota,criado_por,criado_em) "
                  "SELECT id,COALESCE(numero,1),nome,mime,tamanho,conteudo,nota,criado_por,criado_em FROM ficheiros WHERE id=?", (fid,))

    def _nova_versao(self, u, fid, url):
        q = parse_qs(url.query)
        nome = os.path.basename(q.get("nome", [""])[0]) or "ficheiro"
        mime = q.get("tipo", [""])[0]
        nota = (q.get("nota", [""])[0] or "").strip()[:500]
        dados = self._corpo()
        if not dados:
            raise ErroHTTP(400, "Ficheiro vazio.")
        c = ligar()
        try:
            with c:
                f = c.execute("SELECT f.id, f.numero, f.nome, d.cod, d.titulo FROM ficheiros f JOIN documentos d ON d.id=f.doc_id WHERE f.id=?",
                              (fid,)).fetchone()
                if not f:
                    raise ErroHTTP(404, "Ficheiro não encontrado.")
                novo = (f["numero"] or 1) + 1
                self._arquivar(c, fid)
                c.execute("UPDATE ficheiros SET nome=?, mime=?, tamanho=?, conteudo=?, nota=?, numero=?, criado_por=?, criado_em=? WHERE id=?",
                          (nome, mime, len(dados), dados, nota, novo, u["username"], agora(), fid))
                auditar(c, u["username"], "versao", "ficheiro", fid, "%s – %s" % (f["cod"], f["titulo"]),
                        "%s (versão %d)%s" % (nome, novo, (": " + nota) if nota else ""))
            return self._json(self._info_ficheiro(c, fid))
        finally:
            c.close()

    def _listar_versoes(self, fid):
        c = ligar()
        try:
            f = c.execute("SELECT id, numero FROM ficheiros WHERE id=?", (fid,)).fetchone()
            if not f:
                raise ErroHTTP(404, "Ficheiro não encontrado.")
            return self._json([{"id": r["id"], "num": r["numero"], "name": r["nome"], "size": r["tamanho"],
                                "nota": r["nota"] or "", "por": r["criado_por"] or "", "em": r["criado_em"] or "",
                                "url": "/api/ficheiro-versoes/%d" % r["id"]}
                               for r in c.execute("SELECT id,numero,nome,tamanho,nota,criado_por,criado_em FROM ficheiro_versoes "
                                                  "WHERE ficheiro_id=? ORDER BY numero DESC, id DESC", (fid,))])
        finally:
            c.close()

    def _descarregar_versao(self, vid):
        c = ligar()
        try:
            f = c.execute("SELECT nome, mime, conteudo FROM ficheiro_versoes WHERE id=?", (vid,)).fetchone()
        finally:
            c.close()
        if not f:
            return self._resp(404, b"Versao nao encontrada")
        mime = f["mime"] or mimetypes.guess_type(f["nome"])[0] or "application/octet-stream"
        ver = mime == "application/pdf" or mime.startswith("image/") and "svg" not in mime
        disp = "%s; filename*=UTF-8''%s" % ("inline" if ver else "attachment", quote(f["nome"]))
        self._resp(200, f["conteudo"], mime, {"Content-Disposition": disp})

    def _restaurar_versao(self, u, vid):
        c = ligar()
        try:
            with c:
                v = c.execute("SELECT * FROM ficheiro_versoes WHERE id=?", (vid,)).fetchone()
                if not v:
                    raise ErroHTTP(404, "Versão não encontrada.")
                fid = v["ficheiro_id"]
                f = c.execute("SELECT f.numero, d.cod, d.titulo FROM ficheiros f JOIN documentos d ON d.id=f.doc_id WHERE f.id=?", (fid,)).fetchone()
                novo = (f["numero"] or 1) + 1
                nota = "Restaurada a partir da versão %d" % v["numero"]
                self._arquivar(c, fid)
                c.execute("UPDATE ficheiros SET nome=?, mime=?, tamanho=?, conteudo=?, nota=?, numero=?, criado_por=?, criado_em=? WHERE id=?",
                          (v["nome"], v["mime"], v["tamanho"], bytes(v["conteudo"]), nota, novo, u["username"], agora(), fid))
                auditar(c, u["username"], "restaurar", "ficheiro", fid, "%s – %s" % (f["cod"], f["titulo"]),
                        "%s (versão %d, a partir da %d)" % (v["nome"], novo, v["numero"]))
            return self._json(self._info_ficheiro(c, fid))
        finally:
            c.close()


    # --- comentários nas tarefas
    def _tarefa_visivel(self, u, tarefa_id, c):
        """Administradores comentam em qualquer tarefa; os outros só nas tarefas em que são o responsável."""
        t = c.execute("SELECT id, titulo, responsavel_id FROM tarefas WHERE id=?", (tarefa_id,)).fetchone()
        if not t:
            raise ErroHTTP(404, "Tarefa não encontrada: grave a tarefa primeiro.")
        if u["papel"] != "admin" and not (u.get("pessoaId") and t["responsavel_id"] == u["pessoaId"]):
            raise ErroHTTP(403, "Só o responsável pela tarefa ou um administrador pode ver e escrever comentários.")
        return t

    @staticmethod
    def _json_comentarios(c, tarefa_id):
        return [{"id": r["id"], "por": r["utilizador"], "nome": r["nome"], "texto": r["texto"], "em": r["criado_em"]}
                for r in c.execute("SELECT id, utilizador, nome, texto, criado_em FROM tarefa_comentarios WHERE tarefa_id=? ORDER BY id",
                                   (tarefa_id,))]

    def _listar_comentarios(self, u, url):
        tid = parse_qs(url.query).get("tarefa", [""])[0]
        c = ligar()
        try:
            self._tarefa_visivel(u, tid, c)
            return self._json(self._json_comentarios(c, tid))
        finally:
            c.close()

    def _comentar(self, u):
        d = self._json_corpo()
        tid, texto = _txt(d.get("tarefa")), _txt(d.get("texto")).strip()
        if not texto:
            raise ErroHTTP(400, "Escreva o comentário.")
        if len(texto) > 2000:
            raise ErroHTTP(400, "Comentário demasiado longo (máximo 2000 caracteres).")
        c = ligar()
        try:
            with c:
                t = self._tarefa_visivel(u, tid, c)
                c.execute("INSERT INTO tarefa_comentarios(tarefa_id,utilizador,nome,texto,criado_em) VALUES(?,?,?,?,?)",
                          (tid, u["username"], u["nome"], texto, agora()))
                auditar(c, u["username"], "comentar", "tarefa", tid, t["titulo"], texto[:200])
                if t["responsavel_id"] and t["responsavel_id"] != u.get("pessoaId"):  # avisa o responsável
                    r = c.execute("SELECT nome FROM pessoas WHERE id=?", (t["responsavel_id"],)).fetchone()
                    _notificar(c, tid, t["titulo"], t["responsavel_id"], r["nome"] if r else None, None,
                               "%s comentou: %s" % (u["nome"], texto[:200]), u["username"], "comentario")
            return self._json(self._json_comentarios(c, tid))
        finally:
            c.close()

    def _apagar_comentario(self, u, cid):
        c = ligar()
        try:
            with c:
                r = c.execute("SELECT k.tarefa_id, k.utilizador, k.texto, t.titulo FROM tarefa_comentarios k JOIN tarefas t ON t.id=k.tarefa_id WHERE k.id=?",
                              (cid,)).fetchone()
                if not r:
                    raise ErroHTTP(404, "Comentário não encontrado.")
                if u["papel"] != "admin" and r["utilizador"] != u["username"]:
                    raise ErroHTTP(403, "Só pode apagar os seus próprios comentários.")
                _lixo_registo(c, "tarefa_comentario", c.execute("SELECT * FROM tarefa_comentarios WHERE id=?", (cid,)).fetchone(), "%s · comentário de %s" % (r["titulo"], r["utilizador"]), u["username"], {"pai": r["titulo"]})
                c.execute("DELETE FROM tarefa_comentarios WHERE id=?", (cid,))
                auditar(c, u["username"], "remover", "comentario", cid, r["titulo"], r["texto"][:200])
            return self._json(self._json_comentarios(c, r["tarefa_id"]))
        finally:
            c.close()

    def _pode_tarefa(self, u, tarefa_id, c):
        """Administradores mexem em qualquer tarefa; os outros só nas tarefas em que são o responsável."""
        t = c.execute("SELECT id, titulo, responsavel_id FROM tarefas WHERE id=?", (tarefa_id,)).fetchone()
        if not t:
            raise ErroHTTP(404, "Tarefa não encontrada: grave a tarefa primeiro.")
        if u["papel"] != "admin" and not (u.get("pessoaId") and t["responsavel_id"] == u["pessoaId"]):
            raise ErroHTTP(403, "Só o responsável pela tarefa ou um administrador pode mexer nos anexos.")
        return t

    def _descarregar_tarefa(self, u, fid):
        c = ligar()
        try:
            f = c.execute("SELECT tarefa_id, nome, mime, conteudo FROM tarefa_ficheiros WHERE id=?", (fid,)).fetchone()
            if f:
                self._pode_tarefa(u, f["tarefa_id"], c)
        finally:
            c.close()
        if not f:
            return self._resp(404, b"Ficheiro nao encontrado")
        mime = f["mime"] or mimetypes.guess_type(f["nome"])[0] or "application/octet-stream"
        ver = mime == "application/pdf" or mime.startswith("image/") and "svg" not in mime
        disp = "%s; filename*=UTF-8''%s" % ("inline" if ver else "attachment", quote(f["nome"]))
        self._resp(200, f["conteudo"], mime, {"Content-Disposition": disp})

    def _anexar_tarefa(self, u, url):
        q = parse_qs(url.query)
        tid, nome = q["tarefa"][0], os.path.basename(q["nome"][0]) or "ficheiro"
        mime = q.get("tipo", [""])[0]
        dados = self._corpo()
        c = ligar()
        try:
            with c:
                t = self._pode_tarefa(u, tid, c)
                cur = c.execute("INSERT INTO tarefa_ficheiros(tarefa_id,nome,mime,tamanho,conteudo,criado_por) VALUES(?,?,?,?,?,?)",
                                (tid, nome, mime, len(dados), dados, u["username"]))
                auditar(c, u["username"], "anexar", "ficheiro", cur.lastrowid, "tarefa: " + t["titulo"], nome)
        finally:
            c.close()
        self._json({"id": cur.lastrowid})

    def _descarregar_norma(self, fid):
        c = ligar()
        try:
            f = c.execute("SELECT nome,mime,conteudo FROM normas_ficheiros WHERE id=?", (fid,)).fetchone()
        finally:
            c.close()
        if not f:
            return self._resp(404, b"Ficheiro nao encontrado")
        disp = "inline; filename*=UTF-8''%s" % quote(f["nome"])
        self._resp(200, f["conteudo"], f["mime"] or "application/pdf", {"Content-Disposition": disp})

    def _anexar(self, u, url):
        q = parse_qs(url.query)
        doc, nome = q["doc"][0], os.path.basename(q["nome"][0]) or "ficheiro"
        mime = q.get("tipo", [""])[0]
        dados = self._corpo()
        c = ligar()
        try:
            with c:
                cur = c.execute("INSERT INTO ficheiros(doc_id,nome,mime,tamanho,conteudo,criado_por) VALUES(?,?,?,?,?,?)",
                                (doc, nome, mime, len(dados), dados, u["username"]))
                d = c.execute("SELECT cod, titulo FROM documentos WHERE id=?", (doc,)).fetchone()
                auditar(c, u["username"], "anexar", "ficheiro", cur.lastrowid, "%s – %s" % (d["cod"], d["titulo"]), nome)
        except bd.ErroIntegridade:
            raise ErroHTTP(404, "Documento nao encontrado: grave o documento primeiro")
        finally:
            c.close()
        self._json({"id": cur.lastrowid})

    def _rotas_get_documental(self, p, url):
        if p == "/api/estado":
            u = self._auth()
            return self._json(ler_estado(u))
        if p == "/api/normas-anexos":
            self._auth()
            c = ligar()
            try:
                return self._json([{"id": r["id"], "norma": r["norma"], "nome": r["nome"],
                                    "url": "/api/normas-anexos/%d" % r["id"],
                                    "por": r["criado_por"] or "", "em": r["criado_em"] or ""}
                                   for r in c.execute("SELECT id,norma,nome,criado_por,criado_em FROM normas_ficheiros ORDER BY norma,id")])
            finally:
                c.close()
        if p.startswith("/api/normas-anexos/"):
            self._auth()
            return self._descarregar_norma(self._id(p))
        if p.startswith("/api/ficheiros/") and p.endswith("/versoes"):
            u = self._modulo("docs")
            return self._listar_versoes(int(p.split("/")[3]))
        if p.startswith("/api/ficheiro-versoes/"):
            u = self._modulo("docs")
            return self._descarregar_versao(self._id(p))
        if p.startswith("/api/ficheiros/"):
            u = self._modulo("docs")
            return self._descarregar(self._id(p))
        if p == "/api/tarefa-comentarios":
            return self._listar_comentarios(self._modulo("plan"), url)
        if p.startswith("/api/tarefa-ficheiros/"):
            return self._descarregar_tarefa(self._modulo("plan"), self._id(p))
        if p == "/api/normas":
            self._auth()
            c = ligar()
            try:
                return self._json(listar_normas(c))
            finally:
                c.close()
        if p == "/api/alertas":
            self._cfg("alertas")
            c = ligar()
            try:
                return self._json(ler_alertas(c))
            finally:
                c.close()
        if p.startswith("/api/docver/"):
            u = self._modulo("docs")
            q = parse_qs(urlparse(self.path).query)
            did = _txt((q.get("id") or [""])[0])
            c = ligar()
            try:
                if p == "/api/docver/versoes" and did:
                    return self._json({"versoes": doc_versoes(c, did)})
                if p == "/api/docver/ficheiros" and did:
                    return self._json({"ficheiros": ler_ficheiros_doc(c, did)})
                if p == "/api/docver/leituras" and did:
                    return self._json(doc_leituras(c, u, did))
                if p == "/api/docver/pendentes":
                    return self._json({"pendentes": leituras_pendentes(c, u)})
            finally:
                c.close()
            raise ErroHTTP(404, "Nao encontrado")
        return NAO_TRATADO

    def _rotas_put_documental(self, p, url):
        if p == "/api/estado":
            u = self._auth()
            corpo = self._json_corpo()
            ver = gravar_estado(corpo, u)
            registar_massa(u, corpo.get("massa"))
            try:  # cria já as tarefas periódicas e os avisos que esta gravação tenha tornado devidos
                novas = gerar_recorrentes()
            except Exception as x:
                print("Aviso (tarefas periódicas):", x)
                novas = 0
            if novas:
                c = ligar()
                try:
                    ver = _versao(c)
                finally:
                    c.close()
            return self._json({"ok": True, "versao": ver, "recarregar": bool(novas), "banco": NOME_BANCO()})
        if p == "/api/alertas":
            u = self._cfg("alertas", "editar")
            c = ligar()
            try:
                return self._json(gravar_alertas(c, u, self._json_corpo()))
            finally:
                c.close()
        if p.startswith("/api/normas/"):
            u = self._permitir("gerirNormas")
            c = ligar()
            try:
                atualizar_norma(c, u, self._sid(p), self._json_corpo())
            finally:
                c.close()
            return self._json({"ok": True})
        if p.startswith("/api/requisitos/"):
            u = self._permitir("gerirNormas")
            c = ligar()
            try:
                novo = atualizar_requisito(c, u, self._sid(p), self._json_corpo())
            finally:
                c.close()
            return self._json({"ok": True, "id": novo})
        return NAO_TRATADO

    def _rotas_post_documental(self, p, url, u):
        if p == "/api/registos":
            u = self._auth()
            corpo = self._json_corpo()
            r = gravar_registos(corpo, u)
            registar_massa(u, corpo.get("massa"))
            try:  # cria já as tarefas periódicas e os avisos que esta gravação tenha tornado devidos
                novas = gerar_recorrentes()
            except Exception as x:
                print("Aviso (tarefas periódicas):", x)
                novas = 0
            if novas:
                c = ligar()
                try:
                    r["versao"] = _versao(c)
                finally:
                    c.close()
                r["recarregar"] = True
            r["ok"], r["banco"] = True, NOME_BANCO()
            return self._json(r)
        if p == "/api/alertas/executar":
            ua = self._cfg("alertas", "editar")
            c = ligar()
            try:
                antes = c.execute("SELECT COUNT(*) FROM notificacoes").fetchone()[0]
            finally:
                c.close()
            gerar_recorrentes()
            c = ligar()
            try:
                depois = c.execute("SELECT COUNT(*) FROM notificacoes").fetchone()[0]
                with c:
                    auditar(c, ua["username"], "executar", "alertas", None, "Alertas e tarefas periódicas", "execução manual: %d aviso(s) novo(s)" % max(0, depois - antes))
            finally:
                c.close()
            return self._json({"novos": max(0, depois - antes)})
        if p == "/api/docver/ler":
            u = self._modulo("docs")
            did = _txt(self._json_corpo().get("id"))
            if not did:
                raise ErroHTTP(400, "Pedido inválido.")
            c = ligar()
            try:
                return self._json(doc_confirmar_leitura(c, u, did))
            finally:
                c.close()
        if p.startswith("/api/ficheiros/") and p.endswith("/versao"):
            self._modulo("docs", "editar")
            return self._nova_versao(u, int(p.split("/")[3]), url)
        if p.startswith("/api/ficheiro-versoes/") and p.endswith("/restaurar"):
            self._modulo("docs", "editar")
            return self._restaurar_versao(u, int(p.split("/")[3]))
        if p == "/api/ficheiros":
            self._modulo("docs", "editar")
            return self._anexar(u, url)
        if p == "/api/tarefa-ficheiros":
            self._modulo("plan", "editar")
            return self._anexar_tarefa(u, url)
        if p == "/api/tarefa-comentarios":
            self._modulo("plan", "editar")
            return self._comentar(u)
        if p == "/api/normas":
            self._permitir("gerirNormas")
            c = ligar()
            try:
                return self._json({"id": criar_norma(c, u, self._json_corpo())})
            finally:
                c.close()
        if p.startswith("/api/normas/") and p.endswith("/requisitos"):
            self._permitir("gerirNormas")
            c = ligar()
            try:
                return self._json({"id": criar_requisito(c, u, unquote(p.split("/")[3]), self._json_corpo())})
            finally:
                c.close()
        if p == "/api/normas-anexos":
            adm = self._permitir("gerirNormas")
            q = parse_qs(url.query)
            norma = q.get("norma", [""])[0]
            nome = os.path.basename(q.get("nome", ["norma.pdf"])[0]) or "norma.pdf"
            if not nome.lower().endswith(".pdf"):
                raise ErroHTTP(400, "Só são permitidos ficheiros PDF.")
            dados = self._corpo()
            if not dados.startswith(b"%PDF-"):
                raise ErroHTTP(400, "O ficheiro selecionado não parece ser um PDF válido.")
            c = ligar()
            try:
                if not c.execute("SELECT 1 FROM normas WHERE id=?", (norma,)).fetchone():
                    raise ErroHTTP(400, "Norma inválida.")
                with c:
                    cur = c.execute("INSERT INTO normas_ficheiros(norma,nome,mime,tamanho,conteudo,criado_por) VALUES(?,?,?,?,?,?)",
                                    (norma, nome, "application/pdf", len(dados), dados, adm["username"]))
                    auditar(c, adm["username"], "anexar", "norma", cur.lastrowid, norma, nome)
            finally:
                c.close()
            return self._json({"id": cur.lastrowid})
        return NAO_TRATADO

    def _rotas_delete_documental(self, p, url):
        if p.startswith("/api/normas-anexos/"):
            adm = self._permitir("gerirNormas")
            fid = self._id(p)
            c = ligar()
            try:
                with c:
                    f = c.execute("SELECT norma,nome FROM normas_ficheiros WHERE id=?", (fid,)).fetchone()
                    if not f:
                        raise ErroHTTP(404, "Anexo da norma não encontrado.")
                    _lixo_registo(c, "norma_ficheiro", c.execute("SELECT * FROM normas_ficheiros WHERE id=?", (fid,)).fetchone(), "%s · %s" % (f["norma"], f["nome"]), adm["username"], {"pai": f["norma"]})
                    c.execute("DELETE FROM normas_ficheiros WHERE id=?", (fid,))
                    auditar(c, adm["username"], "remover", "norma", fid, f["norma"], f["nome"])
            finally:
                c.close()
            return self._json({"ok": True})
        if p.startswith("/api/tarefa-ficheiros/"):
            u = self._modulo("plan", "editar")
            c = ligar()
            try:
                with c:
                    f = c.execute("SELECT tarefa_id, nome FROM tarefa_ficheiros WHERE id=?", (self._id(p),)).fetchone()
                    if not f:
                        raise ErroHTTP(404, "Anexo não encontrado.")
                    t = self._pode_tarefa(u, f["tarefa_id"], c)
                    _lixo_registo(c, "tarefa_ficheiro", c.execute("SELECT * FROM tarefa_ficheiros WHERE id=?", (self._id(p),)).fetchone(), "%s · %s" % (t["titulo"], f["nome"]), u["username"], {"pai": t["titulo"]})
                    c.execute("DELETE FROM tarefa_ficheiros WHERE id=?", (self._id(p),))
                    auditar(c, u["username"], "remover", "ficheiro", self._id(p), "tarefa: " + t["titulo"], f["nome"])
            finally:
                c.close()
            return self._json({"ok": True})
        if p.startswith("/api/tarefa-comentarios/"):
            return self._apagar_comentario(self._modulo("plan", "editar"), self._id(p))
        if p.startswith("/api/ficheiro-versoes/"):
            self._modulo("docs", "editar")
            u = self._permitir("excluirAnexos")
            c = ligar()
            try:
                with c:
                    v = c.execute("SELECT v.numero, v.nome, d.cod, d.titulo FROM ficheiro_versoes v JOIN ficheiros f ON f.id=v.ficheiro_id "
                                  "JOIN documentos d ON d.id=f.doc_id WHERE v.id=?", (self._id(p),)).fetchone()
                    if not v:
                        raise ErroHTTP(404, "Versão não encontrada.")
                    _lixo_registo(c, "doc_versao", c.execute("SELECT * FROM ficheiro_versoes WHERE id=?", (self._id(p),)).fetchone(), "%s – %s · %s (versão %d)" % (v["cod"], v["titulo"], v["nome"], v["numero"]), u["username"], {"pai": "%s – %s" % (v["cod"], v["titulo"])})
                    c.execute("DELETE FROM ficheiro_versoes WHERE id=?", (self._id(p),))
                    auditar(c, u["username"], "remover", "ficheiro", self._id(p), "%s – %s" % (v["cod"], v["titulo"]),
                            "%s (versão anterior %d)" % (v["nome"], v["numero"]))
            finally:
                c.close()
            return self._json({"ok": True})
        if p.startswith("/api/ficheiros/"):
            self._modulo("docs", "editar")
            u = self._permitir("excluirAnexos")
            c = ligar()
            try:
                with c:
                    f = c.execute("SELECT f.nome, f.numero, d.cod, d.titulo FROM ficheiros f JOIN documentos d ON d.id=f.doc_id WHERE f.id=?",
                                  (self._id(p),)).fetchone()
                    if not f:
                        raise ErroHTTP(404, "Anexo não encontrado.")
                    fid = self._id(p)
                    _lixo_doc_ficheiro(c, c.execute("SELECT * FROM ficheiros WHERE id=?", (fid,)).fetchone(), u["username"], "%s – %s · %s" % (f["cod"], f["titulo"], f["nome"]))
                    # Se houver versões anteriores, a mais recente passa a ser a em vigor (as restantes mantêm-se).
                    ant = c.execute("SELECT * FROM ficheiro_versoes WHERE ficheiro_id=? ORDER BY numero DESC, id DESC LIMIT 1",
                                    (fid,)).fetchone()
                    if ant:
                        c.execute("UPDATE ficheiros SET nome=?, mime=?, tamanho=?, conteudo=?, nota=?, numero=?, criado_por=?, criado_em=? WHERE id=?",
                                  (ant["nome"], ant["mime"], ant["tamanho"], bytes(ant["conteudo"]), ant["nota"],
                                   ant["numero"] or 1, ant["criado_por"], ant["criado_em"], fid))
                        c.execute("DELETE FROM ficheiro_versoes WHERE id=?", (ant["id"],))
                        auditar(c, u["username"], "remover", "ficheiro", fid, "%s – %s" % (f["cod"], f["titulo"]),
                                "%s (versão %d removida; voltou à versão %d: %s)" % (f["nome"], f["numero"] or 1, ant["numero"] or 1, ant["nome"]))
                        res = {"ok": True, "promovida": self._info_ficheiro(c, fid)}
                    else:
                        c.execute("DELETE FROM ficheiros WHERE id=?", (fid,))
                        auditar(c, u["username"], "remover", "ficheiro", fid, "%s – %s" % (f["cod"], f["titulo"]), f["nome"])
                        res = {"ok": True}
            finally:
                c.close()
            return self._json(res)
        if p.startswith("/api/normas/"):
            u = self._permitir("gerirNormas")
            c = ligar()
            try:
                apagar_norma(c, u, self._sid(p))
            finally:
                c.close()
            return self._json({"ok": True})
        if p.startswith("/api/requisitos/"):
            u = self._permitir("gerirNormas")
            c = ligar()
            try:
                apagar_requisito(c, u, self._sid(p))
            finally:
                c.close()
            return self._json({"ok": True})
        return NAO_TRATADO


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.avisos.notificacoes import _notificar
from sgq.documental.alertas import gravar_alertas, ler_alertas
from sgq.documental.estado import ler_estado, ler_ficheiros_doc
from sgq.documental.normas import (apagar_norma,
    apagar_requisito,
    atualizar_norma,
    atualizar_requisito,
    criar_norma,
    criar_requisito,
    listar_normas)
from sgq.documental.tarefas import gerar_recorrentes, gravar_estado, gravar_registos, registar_massa
from sgq.documental.versoes import doc_confirmar_leitura, doc_leituras, doc_versoes, leituras_pendentes
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import NOME_BANCO, _versao, ligar
from sgq.nucleo.erros import ErroHTTP, NAO_TRATADO
from sgq.nucleo.util import _txt, agora
from sgq.comum.registos.lixeira import _lixo_registo, _lixo_doc_ficheiro
