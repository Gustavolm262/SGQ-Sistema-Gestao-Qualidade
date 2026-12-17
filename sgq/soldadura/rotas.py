"""Rotas HTTP da Soldadura (/api/sol/…). Misturadas na classe Pedido (nucleo/http.py).

Permissões: ver = módulo «sol» (ver); criar/editar/nova versão/anexar PDF = «sol» (editar); relatórios = «solrel»; alertas e Reciclagem = «soladm»;
apagar certificados e remover ficheiros = opção extra «solApagar»."""

import datetime
import mimetypes
import re
from urllib.parse import parse_qs, quote, unquote


def _q(url):
    return {k: v[0] for k, v in parse_qs(url.query).items()}


def _int(v, padrao=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return padrao


_MINIS = {}  # número do ficheiro -> (bytes, mime) das miniaturas já feitas (só em memória; no máximo 300)


def _miniatura(fid, dados, mime):
    """Miniatura (160 px de lado maior) para a coluna «Imagem» da lista. Usa o Pillow se estiver instalado (opcional: pip install pillow);
    sem ele devolve a imagem original e o navegador encolhe-a, como acontece com as fotos das Máquinas."""
    if fid in _MINIS:
        return _MINIS[fid]
    try:
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(dados))
        im.thumbnail((160, 160))
        buf = io.BytesIO()
        if im.mode in ("RGBA", "LA", "P"):
            im.save(buf, "PNG", optimize=True)
            out = (buf.getvalue(), "image/png")
        else:
            im.convert("RGB").save(buf, "JPEG", quality=80)
            out = (buf.getvalue(), "image/jpeg")
    except Exception:
        return dados, mime
    if len(_MINIS) >= 300:
        _MINIS.pop(next(iter(_MINIS)))
    _MINIS[fid] = out
    return out


class SolRotas:
    """Rotas e auxiliares da área «soldadura»."""

    # ------------------------------------------------------------ GET
    def _rotas_get_sol(self, p, url):
        if not p.startswith("/api/sol/"):
            return NAO_TRATADO
        u = self._modulo("sol")
        q = _q(url)
        c = ligar()
        try:
            if p == "/api/sol/dados":
                return self._json(D.tudo(c, q.get("ref"), _int(q.get("le")), _int(q.get("li"))))
            if p in ("/api/sol/relatorio-periodo", "/api/sol/relatorio-periodo.csv", "/api/sol/relatorio-periodo.zip", "/api/sol/relatorio-periodo.pdf"):
                self._modulo("solrel")
                de, ate, sd = q.get("de", ""), q.get("ate", ""), q.get("soldador", "")
                for nome_, v_ in (("inicial", de), ("final", ate)):
                    if v_ and not re.fullmatch(r"\d{4}-\d\d-\d\d", v_):
                        raise ErroHTTP(400, "A data %s do período é inválida." % nome_)
                    if v_:
                        try:
                            datetime.date.fromisoformat(v_)
                        except ValueError:
                            raise ErroHTTP(400, "A data %s do período é inválida." % nome_)
                if de and ate and ate < de:
                    raise ErroHTTP(400, "A data final do período é anterior à inicial.")
                if p.endswith(".json") or p == "/api/sol/relatorio-periodo":
                    return self._json(RP.dados(c, de, ate, sd))
                self._exportar("solExportar", "sol", "Soldadura: exportar para Excel, CSV e PDF das fichas")
                if p.endswith(".pdf"):
                    pb, _n = RP.pdf_unico(c, de, ate, sd)
                    return self._resp(200, pb, "application/pdf", {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote("soldadura-relatorio-%s_%s.pdf" % (de or "inicio", ate or "fim"))})
                if p.endswith(".csv"):
                    return self._resp(200, RP.csv_texto(RP.dados(c, de, ate, sd)).encode("utf-8"), "text/csv; charset=utf-8",
                                      {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote("soldadura-relatorio-periodo.csv")})
                zb, n = RP.zip_bytes(c, de, ate, sd)
                if not n:
                    raise ErroHTTP(404, "Não há PDFs nem imagens anexados nos certificados e validações deste período.")
                return self._resp(200, zb, "application/zip", {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote("soldadura-pdfs-%s_%s.zip" % (de or "inicio", ate or "fim"))})
            r = re.fullmatch(r"/api/sol/certificados/(\d+)", p)
            if r:
                return self._json(D.obter(c, int(r.group(1))))
            r = re.fullmatch(r"/api/sol/certificados/(\d+)/juntar-opcoes", p)
            if r:
                return self._json(D.candidatos_juntar(c, int(r.group(1))))
            r = re.fullmatch(r"/api/sol/certificados/(\d+)/impacto", p)
            if r:
                return self._json(D.impacto(c, int(r.group(1))))
            r = re.fullmatch(r"/api/sol/ficheiros/(\d+)", p)
            if r:
                f = c.execute("SELECT nome, mime, conteudo FROM sol_ficheiros WHERE id=?", (int(r.group(1)),)).fetchone()
                if not f:
                    raise ErroHTTP(404, "Ficheiro não encontrado.")
                mime = f["mime"] or mimetypes.guess_type(f["nome"])[0] or "application/octet-stream"
                ver = mime == "application/pdf" or (mime.startswith("image/") and "svg" not in mime)
                disp = "%s; filename*=UTF-8''%s" % ("inline" if ver else "attachment", quote(f["nome"]))
                dados = bytes(f["conteudo"])
                if _q(url).get("mini") and mime.startswith("image/") and "svg" not in mime:
                    dados, mime = _miniatura(int(r.group(1)), dados, mime)  # sem Pillow instalado devolve o original
                # o conteúdo de um ficheiro nunca muda (cada anexo tem o seu número): o navegador pode guardá-lo
                return self._resp(200, dados, mime, {"Content-Disposition": disp, "Content-Security-Policy": "sandbox", "Cache-Control": "private, max-age=86400"})
            r = re.fullmatch(r"/api/sol/imagens/(\d+)", p)
            if r:
                f = c.execute("SELECT nome, mime, conteudo FROM sol_imagens WHERE id=?", (int(r.group(1)),)).fetchone()
                if not f:
                    raise ErroHTTP(404, "Imagem não encontrada.")
                dados, mime = bytes(f["conteudo"]), f["mime"] or "image/png"
                if _q(url).get("mini"):
                    dados, mime = _miniatura(-int(r.group(1)), dados, mime)
                return self._resp(200, dados, mime, {"Content-Disposition": "inline; filename*=UTF-8''%s" % quote(f["nome"]), "Content-Security-Policy": "sandbox", "Cache-Control": "private, max-age=3600"})
            r = re.fullmatch(r"/api/sol/eps/(\d+)/imagem", p)
            if r:
                f = c.execute("SELECT imagem, mime, imagem_nome FROM sol_eps WHERE n=?", (int(r.group(1)),)).fetchone()
                if not f or not f["imagem"]:
                    return self._resp(404, b"Sem imagem")
                nome = f["imagem_nome"] or "EPS-%s" % r.group(1)
                return self._resp(200, bytes(f["imagem"]), f["mime"] or "image/jpeg", {"Content-Security-Policy": "sandbox", "Cache-Control": "no-cache",
                                                                                         "Content-Disposition": "inline; filename*=UTF-8''%s" % quote(nome)})
            r = re.fullmatch(r"/api/sol/soldadores/([^/]+)/ficha\.pdf", p)
            if r:
                self._exportar("solExportar", "sol", "Soldadura: exportar para Excel, CSV e PDF das fichas")
                g = gerar_ficha(c, unquote(r.group(1)), q.get("ref") or None)
                if not g:
                    raise ErroHTTP(404, "Não há certificados em vigor para o soldador Nº %s." % unquote(r.group(1)))
                return self._resp(200, g[1], "application/pdf", {"Content-Disposition": "inline; filename*=UTF-8''%s" % quote("ficha-soldador-%s.pdf" % unquote(r.group(1)))})
            if p == "/api/sol/exportar/certificados.csv":
                self._exportar("solExportar", "sol", "Soldadura: exportar para Excel, CSV e PDF das fichas")
                return self._resp(200, gerar_csv(c), "text/csv; charset=utf-8", {"Content-Disposition": 'attachment; filename="soldadura-certificados-%s.csv"' % hoje_iso()})
            if p == "/api/sol/por-ligar":
                self._modulo("sol")
                return self._json(D.por_ligar(c))
            if p == "/api/sol/config":
                return self._json(D.config(c))
            if p == "/api/sol/alertas/previsao":
                self._modulo("soladm")
                g, _ = digest(c)
                n, corpo = texto_digest(g)
                return self._json({"n": n, "texto": corpo, "destinatarios": [x["nome"] for x in destinatarios(c)]})
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ PUT
    def _rotas_put_sol(self, p, url):
        if not p.startswith("/api/sol/"):
            return NAO_TRATADO
        d = self._json_corpo()
        c = ligar()
        try:
            r = re.fullmatch(r"/api/sol/certificados/(\d+)", p)
            if r:
                u = self._modulo("sol", "editar")
                with c:
                    D.editar(c, u, int(r.group(1)), d)
                return self._json(D.obter(c, int(r.group(1))))
            r = re.fullmatch(r"/api/sol/imagens/(\d+)", p)
            if r:
                u = self._modulo("sol", "editar")
                with c:
                    return self._json(D.editar_imagem(c, u, int(r.group(1)), d))
            r = re.fullmatch(r"/api/sol/eps/(\d+)", p)
            if r:
                u = self._modulo("sol", "editar")
                with c:
                    D.guardar_eps(c, u, int(r.group(1)), d)
                return self._json({"ok": True})
            if p == "/api/sol/config":
                u = self._modulo("soladm", "editar")
                with c:
                    D.guardar_config(c, u, d)
                return self._json(D.config(c))
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ POST
    def _rotas_post_sol(self, p, url, u):
        if not p.startswith("/api/sol/"):
            return NAO_TRATADO
        c = ligar()
        try:
            if p == "/api/sol/imagens":  # corpo = a imagem em bruto; nome, tipo e descrição vão no endereço
                u = self._modulo("sol", "editar")
                q = _q(url)
                dados = self._corpo()
                with c:
                    return self._json(D.criar_imagem(c, u, q.get("nome"), q.get("tipo"), dados, q.get("desc")), 201)
            if p == "/api/sol/ficheiros":  # corpo = o ficheiro em bruto; grupo e nome vão no endereço
                return self._sol_anexar(c, self._modulo("sol", "editar"), _q(url))
            r = re.fullmatch(r"/api/sol/eps/(\d+)/imagem", p)
            if r:  # corpo = o ficheiro em bruto; nome e tipo vão no endereço
                u = self._modulo("sol", "editar")
                q = _q(url)
                dados = self._corpo()
                if not dados:
                    raise ErroHTTP(400, "O ficheiro está vazio.")
                with c:
                    D.anexar_eps(c, u, int(r.group(1)), (q.get("nome") or "EPS").replace("\\", "/").split("/")[-1][:200], q.get("tipo", "")[:100], dados)
                return self._json({"ok": True})
            d = self._json_corpo()
            if p == "/api/sol/validacoes":
                u = self._modulo("sol", "editar")
                with c:
                    return self._json(D.registar_validacao(c, u, d), 201)
            r = re.fullmatch(r"/api/sol/validacoes/(\d+)/anular", p)
            if r:
                u = self._modulo("sol", "editar")
                with c:
                    return self._json(D.anular_validacao(c, u, int(r.group(1)), d.get("motivo")))
            if p == "/api/sol/eps":
                u = self._modulo("sol", "editar")
                with c:
                    n = D.guardar_eps(c, u, None, d)
                return self._json({"n": n}, 201)
            if p == "/api/sol/certificados":
                u = self._modulo("sol", "editar")
                if u["papel"] != "admin" and not (u.get("permissoes") or {}).get("solCriar"):
                    raise ErroHTTP(403, "Não tem permissão para criar certificados. Peça ao administrador para ativar «Soldadura: criar certificados novos» no seu perfil (Configurações › Utilizadores).")
                with c:
                    cid = D.criar(c, u, d)
                return self._json(D.obter(c, cid), 201)
            r = re.fullmatch(r"/api/sol/certificados/(\d+)/restaurar", p)
            if r:
                u = self._modulo("sol", "editar")
                with c:
                    D.restaurar_versao(c, u, int(r.group(1)))
                return self._json(D.obter(c, int(r.group(1))))
            r = re.fullmatch(r"/api/sol/certificados/(\d+)/versao", p)
            if r:
                u = self._modulo("sol", "editar")
                with c:
                    nid = D.nova_versao(c, u, int(r.group(1)), d)
                return self._json(D.obter(c, nid), 201)
            if p == "/api/sol/certificados/arquivar":
                u = self._modulo("sol", "editar")
                ids = [i for i in (_int(x) for x in (d.get("ids") or [])) if i]
                if not ids:
                    raise ErroHTTP(400, "Escolha os certificados.")
                with c:
                    n = D.arquivar(c, u, ids, d.get("arquivar", True) not in (False, 0, "0"))
                return self._json({"alterados": n})
            r = re.fullmatch(r"/api/sol/certificados/(\d+)/juntar", p)
            if r:
                u = self._modulo("sol", "editar")
                try:
                    destino = int(d.get("destinoId"))
                except (TypeError, ValueError):
                    raise ErroHTTP(400, "Escolha o certificado a que vai juntar.")
                with c:
                    D.juntar_certificado(c, u, int(r.group(1)), destino, d.get("motivo"))
                return self._json(D.obter(c, destino))
            r = re.fullmatch(r"/api/sol/certificados/(\d+)/separar", p)
            if r:
                u = self._modulo("sol", "editar")
                with c:
                    nid = D.separar_versao(c, u, int(r.group(1)))
                return self._json(D.obter(c, nid))
            if p == "/api/sol/ligar-pessoas":
                u = self._modulo("sol", "editar")
                with c:
                    r = D.ligar_pessoas(c, u, d.get("mapa") if isinstance(d.get("mapa"), dict) else None)
                return self._json(r)
            if p == "/api/sol/criar-pessoas":
                u = self._modulo("sol", "editar")
                return self._json(D.criar_pessoas(c, u, d.get("setorId")))
            if p == "/api/sol/alertas/enviar":
                self._modulo("soladm", "editar")
                hoje_ = datetime.date.today().isoformat()
                if D.meta_get(c, "sol_alerta_dia") == hoje_ and not d.get("repetir"):
                    return self._json({"criadas": 0, "jaHoje": True})  # o ecrã pergunta se quer mesmo criar de novo
                with c:
                    n = gerar_alertas(c, True)
                    D._meta(c, "sol_alerta_dia", hoje_)  # o ciclo automático das 07:00 não repete
                return self._json({"criadas": n})
        finally:
            c.close()
        return NAO_TRATADO

    def _sol_anexar(self, c, u, q):
        grupo = _int(q.get("grupo"))
        nome = (q.get("nome") or "ficheiro").replace("\\", "/").split("/")[-1][:200] or "ficheiro"
        dados = self._corpo(D.MAX_ANEXO + 1024)
        outro_ = q.get("outro") == "1" and not _int(q.get("val"))
        mime = D.tipo_anexo(nome, dados, outro_)  # PDF/imagem (ou Office em «outros anexos»), pelo conteúdo, até 25 MB
        with c:
            cur = c.execute("SELECT id, codigo, soldador_nome FROM sol_certificados WHERE grupo=? AND atual=1", (grupo,)).fetchone() if grupo else None
            if not cur:
                raise ErroHTTP(404, "Certificado não encontrado.")
            if c.execute("SELECT COUNT(*) FROM sol_ficheiros WHERE grupo=?", (grupo,)).fetchone()[0] >= D.MAX_ANEXOS_CERT:
                raise ErroHTTP(400, "Um certificado tem no máximo %d ficheiros anexados." % D.MAX_ANEXOS_CERT)
            cert = _int(q.get("cert")) or cur["id"]  # o ficheiro pertence a uma versão: por omissão, a em vigor
            if cert != cur["id"] and not c.execute("SELECT 1 FROM sol_certificados WHERE id=? AND grupo=?", (cert, grupo)).fetchone():
                raise ErroHTTP(400, "Essa versão não pertence a este certificado.")
            val = _int(q.get("val")) or None  # anexo de uma validação (interna/externa): fica ligado a ela e também aparece nos ficheiros do certificado
            if val and not c.execute("SELECT 1 FROM sol_validacoes WHERE id=? AND grupo=?", (val, grupo)).fetchone():
                raise ErroHTTP(400, "Essa validação não pertence a este certificado.")
            fid = c.execute("INSERT INTO sol_ficheiros(grupo,cert_id,val_id,outro,nome,mime,tamanho,conteudo,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (grupo, cert, val, 1 if q.get("outro") == "1" and not val else 0, nome, mime, len(dados), dados, u["username"], agora())).lastrowid
            D.hist(c, u, grupo, "Ficheiro anexado", "Ficheiro", "", nome, "outros anexos" if q.get("outro") == "1" and not val else ("anexo de uma validação" if val else ""))
            D.aud(c, u, "anexar", "sol_ficheiro", fid, "%s – %s" % (cur["soldador_nome"], cur["codigo"]), nome + (" (outros anexos)" if q.get("outro") == "1" and not val else ""))
        return self._json({"id": fid}, 201)

    # ------------------------------------------------------------ DELETE
    def _rotas_delete_sol(self, p, url):
        if not p.startswith("/api/sol/"):
            return NAO_TRATADO
        c = ligar()
        try:
            r = re.fullmatch(r"/api/sol/certificados/(\d+)", p)
            if r:
                u = self._modulo("sol", "editar")
                if not pode_apagar_sol(u):
                    raise ErroHTTP(403, "Não tem permissão para apagar certificados (é preciso a opção «Soldadura: apagar»).")
                with c:
                    D.apagar(c, u, int(r.group(1)), _q(url).get("confirmar", ""))
                return self._json({"ok": True})
            r = re.fullmatch(r"/api/sol/imagens/(\d+)", p)
            if r:
                u = self._modulo("sol", "editar")
                if not pode_apagar_sol(u):
                    raise ErroHTTP(403, "Não tem permissão para apagar imagens (é preciso a opção «Soldadura: apagar»).")
                with c:
                    D.apagar_imagem(c, u, int(r.group(1)))
                return self._json({"ok": True})
            r = re.fullmatch(r"/api/sol/eps/(\d+)", p)
            if r:
                u = self._modulo("sol", "editar")
                if not pode_apagar_sol(u):
                    raise ErroHTTP(403, "Não tem permissão para apagar EPS (é preciso a opção «Soldadura: apagar»).")
                with c:
                    D.apagar_eps(c, u, int(r.group(1)))
                return self._json({"ok": True})
            r = re.fullmatch(r"/api/sol/ficheiros/(\d+)", p)
            if r:
                u = self._modulo("sol", "editar")
                if not pode_apagar_sol(u):
                    raise ErroHTTP(403, "Não tem permissão para remover ficheiros (é preciso a opção «Soldadura: apagar»).")
                with c:
                    f = c.execute("SELECT f.*, k.codigo, k.soldador_nome FROM sol_ficheiros f LEFT JOIN sol_certificados k ON k.grupo=f.grupo AND k.atual=1 WHERE f.id=?",
                                  (int(r.group(1)),)).fetchone()
                    if not f:
                        raise ErroHTTP(404, "Ficheiro não encontrado.")
                    titulo = "%s (%s)" % (f["nome"], f["codigo"] or "certificado")
                    guardar_ficheiro(c, u, c.execute("SELECT * FROM sol_ficheiros WHERE id=?", (f["id"],)).fetchone(), titulo)
                    c.execute("DELETE FROM sol_ficheiros WHERE id=?", (f["id"],))
                    D.aud(c, u, "remover", "sol_ficheiro", f["id"], f["codigo"] or "", f["nome"])
                    D.hist(c, u, f["grupo"], "Ficheiro removido", "Ficheiro", f["nome"], "(removido)", "")
                return self._json({"ok": True})
        finally:
            c.close()
        return NAO_TRATADO


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.bd_acesso import ligar
from sgq.soldadura.ficha_pdf import gerar as gerar_ficha
from sgq.nucleo.erros import NAO_TRATADO, ErroHTTP
from sgq.nucleo.util import agora
from sgq.soldadura import dados as D
from sgq.soldadura import relatorio_periodo as RP
from sgq.soldadura.permissoes import pode_apagar_sol
from sgq.soldadura.reciclagem import guardar_ficheiro
from sgq.soldadura.saidas import destinatarios, digest, gerar_alertas, gerar_csv, texto_digest


def hoje_iso():
    import datetime
    return datetime.date.today().isoformat()
