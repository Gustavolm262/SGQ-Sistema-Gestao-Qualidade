"""Rotas HTTP das Auditorias (/api/aut/…). Misturadas na classe Pedido (nucleo/http.py).

GET  /api/aut/dados · /api/aut/historico?ent=&id= · /api/aut/anexos?ent=&id= · /api/aut/anexos/<id> (ficheiro) · /api/aut/resumo.pdf · /api/aut/config · /api/aut/alertas/previsao · /api/aut/textos
POST /api/aut/<lista> · /api/aut/cons/<id>/fechar · /api/aut/cons/<id>/reabrir · /api/aut/anexos?ent=&id=&nome=&nota= (corpo = o ficheiro) · /api/aut/alertas/enviar
PUT  /api/aut/<lista>/<id> · /api/aut/config · /api/aut/textos
DELETE /api/aut/<lista>/<id> · /api/aut/anexos/<id>, com <lista> = prog, cons, efic, docs, lac, rot, req ou fon.
Permissões: ver = módulo «aut» (ver); escrever = «aut» (editar; criar/apagar = opções «autCriar»/«autApagar»); exportar o PDF = «autExportar»; avisos e textos = «autadm»."""

import re
from urllib.parse import parse_qs, quote


def _q(url):
    return {k: v[0] for k, v in parse_qs(url.query).items()}


def _int(v, padrao=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return padrao


class AutRotas:
    """Rotas da área «auditorias»."""

    def _rotas_get_aut(self, p, url):
        if not p.startswith("/api/aut/"):
            return NAO_TRATADO
        q = _q(url)
        c = ligar()
        try:
            if p == "/api/aut/dados":
                u = self._modulo("aut")
                return self._json(D.tudo(c, u))
            if p == "/api/aut/resumo.pdf":
                self._modulo("aut")
                self._exportar("autExportar", "aut", "Auditorias: exportar (PDF do Resumo, listas)")
                return self._resp(200, S.resumo_pdf(c, None), "application/pdf", {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote("resumo-auditorias.pdf")})
            if p == "/api/aut/historico":
                self._modulo("aut")
                return self._json({"linhas": R.historico(c, q.get("ent", ""), _int(q.get("id")))})
            if p == "/api/aut/anexos":
                self._modulo("aut")
                return self._json({"anexos": A.listar(c, q.get("ent", ""), _int(q.get("id")))})
            r = re.fullmatch(r"/api/aut/anexos/(\d+)", p)
            if r:
                self._modulo("aut")
                f = c.execute("SELECT nome, mime, conteudo FROM aut_anexos WHERE id=?", (int(r.group(1)),)).fetchone()
                if not f:
                    raise ErroHTTP(404, "Anexo não encontrado.")
                mime = f["mime"] or "application/octet-stream"
                abre = mime == "application/pdf" or mime.startswith("image/")
                disp = "%s; filename*=UTF-8''%s" % ("inline" if abre else "attachment", quote(f["nome"]))
                return self._resp(200, bytes(f["conteudo"]), mime, {"Content-Disposition": disp, "Content-Security-Policy": "sandbox"})
            if p in ("/api/aut/config", "/api/aut/alertas/previsao", "/api/aut/textos"):
                self._modulo("autadm")
                if p == "/api/aut/config":
                    return self._json(D.config(c))
                if p == "/api/aut/textos":
                    return self._json({"textos": D.textos_admin(c)})
                n, corpo = S.texto(S.digest(c))
                return self._json({"n": n, "texto": corpo, "destinatarios": [x["nome"] for x in S.destinatarios(c)]})
        finally:
            c.close()
        return NAO_TRATADO

    def _rotas_put_aut(self, p, url):
        if p in ("/api/aut/config", "/api/aut/textos"):
            u = self._modulo("autadm", "editar")
            d = self._json_corpo()
            c = ligar()
            try:
                with c:
                    (R.guardar_config if p.endswith("config") else R.guardar_texto)(c, u, d)
                return self._json(D.config(c) if p.endswith("config") else {"textos": D.textos_admin(c)})
            finally:
                c.close()
        r = re.fullmatch(r"/api/aut/(\w+)/(\d+)", p)
        if not r or r.group(1) not in ENT:
            return NAO_TRATADO
        u = self._modulo("aut", "editar")
        d = self._json_corpo()
        c = ligar()
        try:
            with c:
                R.guardar(c, u, r.group(1), d, int(r.group(2)))
            return self._json({"ok": True})
        finally:
            c.close()

    def _rotas_post_aut(self, p, url, u):
        r = re.fullmatch(r"/api/aut/cons/(\d+)/(fechar|reabrir)", p)
        if r:
            u = self._modulo("aut", "editar")
            d = self._json_corpo()
            c = ligar()
            try:
                with c:
                    (R.fechar_constatacao if r.group(2) == "fechar" else R.reabrir_constatacao)(c, u, int(r.group(1)), d)
                return self._json({"ok": True})
            finally:
                c.close()
        if p == "/api/aut/alertas/enviar":
            u = self._modulo("autadm", "editar")
            c = ligar()
            try:
                with c:
                    n = S.gerar_alertas(c, True)
                return self._json({"criadas": n})
            finally:
                c.close()
        if p == "/api/aut/anexos":  # corpo = o ficheiro em bruto
            u = self._modulo("aut", "editar")
            q = _q(url)
            dados = self._corpo()
            c = ligar()
            try:
                with c:
                    fid = A.anexar(c, u, q.get("ent", ""), _int(q.get("id")), q.get("nome", ""), q.get("nota", ""), dados)
                return self._json({"id": fid}, 201)
            finally:
                c.close()
        r = re.fullmatch(r"/api/aut/(\w+)", p)
        if not r or r.group(1) not in ENT:
            return NAO_TRATADO
        u = self._modulo("aut", "editar")
        if not pode_criar(u):
            raise ErroHTTP(403, "Não tem permissão para criar registos. Peça ao administrador para ativar «Auditorias: criar registos novos» no seu perfil (Configurações › Utilizadores).")
        d = self._json_corpo()
        c = ligar()
        try:
            with c:
                id_ = R.guardar(c, u, r.group(1), d)
            return self._json({"id": id_}, 201)
        finally:
            c.close()

    def _rotas_delete_aut(self, p, url):
        r = re.fullmatch(r"/api/aut/anexos/(\d+)", p)
        if r:
            u = self._modulo("aut", "editar")
            if not pode_apagar(u):
                raise ErroHTTP(403, "Não tem permissão para apagar. Peça ao administrador para ativar «Auditorias: apagar registos» no seu perfil (Configurações › Utilizadores).")
            c = ligar()
            try:
                with c:
                    A.remover(c, u, int(r.group(1)))
                return self._json({"ok": True})
            finally:
                c.close()
        r = re.fullmatch(r"/api/aut/(\w+)/(\d+)", p)
        if not r or r.group(1) not in ENT:
            return NAO_TRATADO
        u = self._modulo("aut", "editar")
        if not pode_apagar(u):
            raise ErroHTTP(403, "Não tem permissão para apagar registos. Peça ao administrador para ativar «Auditorias: apagar registos» no seu perfil (Configurações › Utilizadores).")
        c = ligar()
        try:
            with c:
                R.apagar(c, u, r.group(1), int(r.group(2)))
            return self._json({"ok": True})
        finally:
            c.close()


from sgq.auditorias import dados as D
from sgq.auditorias import anexos as A
from sgq.auditorias import registos as R
from sgq.auditorias import saidas as S
from sgq.auditorias.entidades import ENT
from sgq.auditorias.permissoes import pode_apagar, pode_criar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.erros import NAO_TRATADO, ErroHTTP
