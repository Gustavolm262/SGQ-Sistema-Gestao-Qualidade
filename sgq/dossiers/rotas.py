"""Rotas HTTP dos Dossiers (/api/dos/…). Misturadas na classe Pedido (nucleo/http.py).

GET  /api/dos/dados · /api/dos/dossiers/<id> · /api/dos/dossiers/<id>/pdf (exige «dosExportar») · /api/dos/ficheiros/<id> · /api/dos/modelo (administração)
POST /api/dos/dossiers (criar; «copiarDe» copia o índice de outro) · /api/dos/ficheiros?dossier=&item=&nome=&tipo= (corpo = o ficheiro em bruto) · /api/dos/ficheiros/<id>/mover · /api/dos/modelo/repor
PUT  /api/dos/dossiers/<id> · /api/dos/modelo      DELETE /api/dos/dossiers/<id> · /api/dos/ficheiros/<id>   (vão para a Reciclagem)
Permissões: ver = módulo «dos» (ver); escrever = «dos» (editar; criar/apagar = «dosCriar»/«dosApagar»); modelo e Reciclagem = «dosadm»."""

import mimetypes
import re
from urllib.parse import parse_qs, quote


def _q(url):
    return {k: v[0] for k, v in parse_qs(url.query).items()}


class DosRotas:
    """Rotas da área «dossiers»."""

    def _rotas_get_dos(self, p, url):
        if not p.startswith("/api/dos/"):
            return NAO_TRATADO
        c = ligar()
        try:
            if p == "/api/dos/dados":
                return self._json(D.tudo(c, self._modulo("dos")))
            if p == "/api/dos/modelo":
                self._modulo("dosadm")
                return self._json({"estrutura": D.estrutura_nova(D.modelo(c))})
            r = re.fullmatch(r"/api/dos/dossiers/(\d+)", p)
            if r:
                self._modulo("dos")
                o = D.ficha(c, int(r.group(1)))
                if not o:
                    raise ErroHTTP(404, "Dossier não encontrado.")
                return self._json(o)
            r = re.fullmatch(r"/api/dos/dossiers/(\d+)/pdf", p)
            if r:
                u = self._exportar("dosExportar", "dos", "Dossiers: gerar e descarregar o PDF do dossier")
                try:
                    corpo, n, avisos = P.gerar(c, int(r.group(1)))
                except ErroHTTP:
                    raise
                with c:
                    R.marcar_gerado(c, u, int(r.group(1)))
                o = c.execute("SELECT num, rev FROM dos_dossiers WHERE id=?", (int(r.group(1)),)).fetchone()
                nome = "Dossier_Qualidade_Obra_%s_rev%s.pdf" % (re.sub(r"[^\w-]", "", o["num"]) or "0000", re.sub(r"[^\w-]", "", o["rev"]))
                extra = {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote(nome), "X-Dossier-Paginas": str(n), "X-Dossier-Avisos": quote("; ".join(avisos)[:800])}
                return self._resp(200, corpo, "application/pdf", extra)
            r = re.fullmatch(r"/api/dos/ficheiros/(\d+)", p)
            if r:
                self._modulo("dos")
                f = c.execute("SELECT nome, mime, conteudo FROM dos_ficheiros WHERE id=?", (int(r.group(1)),)).fetchone()
                if not f:
                    raise ErroHTTP(404, "Ficheiro não encontrado.")
                mime = f["mime"] or mimetypes.guess_type(f["nome"])[0] or "application/octet-stream"
                disp = "inline; filename*=UTF-8''%s" % quote(f["nome"])
                return self._resp(200, bytes(f["conteudo"]), mime, {"Content-Disposition": disp, "Content-Security-Policy": "sandbox"})
        finally:
            c.close()
        return NAO_TRATADO

    def _rotas_put_dos(self, p, url):
        if not p.startswith("/api/dos/"):
            return NAO_TRATADO
        r = re.fullmatch(r"/api/dos/dossiers/(\d+)", p)
        if r:
            u = self._modulo("dos", "editar")
            d = self._json_corpo()
            c = ligar()
            try:
                with c:
                    R.guardar(c, u, int(r.group(1)), d)
                return self._json(D.ficha(c, int(r.group(1))))
            finally:
                c.close()
        if p == "/api/dos/modelo":
            u = self._modulo("dosadm", "editar")
            d = self._json_corpo()
            c = ligar()
            try:
                with c:
                    R.guardar_modelo(c, u, d.get("estrutura"))
                return self._json({"estrutura": D.estrutura_nova(D.modelo(c))})
            finally:
                c.close()
        return NAO_TRATADO

    def _rotas_post_dos(self, p, url, u):
        if not p.startswith("/api/dos/"):
            return NAO_TRATADO
        if p == "/api/dos/dossiers":
            u = self._modulo("dos", "editar")
            if not pode_criar(u):
                raise ErroHTTP(403, "Não tem permissão para criar dossiers. Peça ao administrador para ativar «Dossiers: criar dossiers novos» no seu perfil (Configurações › Utilizadores).")
            d = self._json_corpo()
            c = ligar()
            try:
                with c:
                    id_ = R.criar(c, u, d)
                return self._json(D.ficha(c, id_), 201)
            finally:
                c.close()
        if p == "/api/dos/ficheiros":  # corpo = o ficheiro em bruto
            u = self._modulo("dos", "editar")
            q = _q(url)
            dados = self._corpo()
            c = ligar()
            try:
                with c:
                    fid = R.anexar(c, u, int(q.get("dossier") or 0), q.get("item", ""), q.get("nome", ""), q.get("tipo", ""), dados)
                return self._json({"id": fid}, 201)
            finally:
                c.close()
        r = re.fullmatch(r"/api/dos/ficheiros/(\d+)/mover", p)
        if r:
            u = self._modulo("dos", "editar")
            d = self._json_corpo()
            c = ligar()
            try:
                with c:
                    R.mover_ficheiro(c, u, int(r.group(1)), -1 if d.get("dir", 0) < 0 else 1)
                return self._json({"ok": True})
            finally:
                c.close()
        if p == "/api/dos/modelo/repor":
            u = self._modulo("dosadm", "editar")
            c = ligar()
            try:
                with c:
                    R.repor_modelo(c, u)
                return self._json({"estrutura": D.estrutura_nova(D.modelo(c))})
            finally:
                c.close()
        return NAO_TRATADO

    def _rotas_delete_dos(self, p, url):
        r = re.fullmatch(r"/api/dos/(dossiers|ficheiros)/(\d+)", p)
        if not r:
            return NAO_TRATADO
        u = self._modulo("dos", "editar")
        c = ligar()
        try:
            with c:
                if not pode_apagar(u):
                    raise ErroHTTP(403, "Não tem permissão para apagar dossiers ou documentos. Peça ao administrador para ativar «Dossiers: apagar dossiers e documentos» no seu perfil (Configurações › Utilizadores).")
                if r.group(1) == "dossiers":
                    R.apagar(c, u, int(r.group(2)))
                else:
                    R.remover_ficheiro(c, u, int(r.group(2)))
            return self._json({"ok": True})
        finally:
            c.close()


from sgq.dossiers import dados as D
from sgq.dossiers import pdf as P
from sgq.dossiers import registos as R
from sgq.dossiers.permissoes import pode_apagar, pode_criar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.erros import NAO_TRATADO, ErroHTTP
