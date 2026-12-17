"""Rotas HTTP do RMM (/api/rmm/…). Misturadas na classe Pedido (nucleo/http.py).

Permissões: ver o RMM = módulo «rmm» (ver); registar/editar = «rmm» (editar); critérios = «rmmcr»; administração = «rmmadm»;
anular, forçar e apagar = opção extra «rmmAnular»."""

import hmac
import json
import mimetypes
import re
from urllib.parse import parse_qs, quote, urlparse


def _q(url):
    return {k: v[0] for k, v in parse_qs(url.query).items()}


class _SoPrever(Exception):
    """Desfaz a transação da pré-visualização (a validação grava de verdade e depois anula)."""


class RmmRotas:
    """Rotas e auxiliares da área «rmm»."""

    # ------------------------------------------------------------ GET
    def _rotas_get_rmm(self, p, url):
        if not p.startswith("/api/rmm"):
            return NAO_TRATADO
        if p == "/api/rmm/calendario.ics":  # público: o calendário (Outlook, telemóvel) não tem sessão; protege-o uma chave
            c = ligar()
            try:
                if not hmac.compare_digest(_q(url).get("t", ""), meta_get(c, "rmm_ics_token") or "-"):
                    raise ErroHTTP(403, "Chave inválida.")
                return self._resp(200, gerar_ics(c), "text/calendar; charset=utf-8")
            finally:
                c.close()
        u = self._modulo("rmm")
        q = _q(url)
        c = ligar()
        try:
            if p == "/api/rmm/dados":
                return self._json(tudo(c))
            r = re.fullmatch(r"/api/rmm/equipamentos/(\d+)/ficha\.pdf", p)
            if r:
                self._exportar("rmmExportar", "rmm", "RMM: exportar para Excel e PDF das fichas")
                g = gerar_ficha(c, int(r.group(1)))
                return self._resp(200, g[1], "application/pdf", {"Content-Disposition": "inline; filename*=UTF-8''%s" % quote("ficha-rmm-%s.pdf" % g[0])})
            r = re.fullmatch(r"/api/rmm/equipamentos/(\d+)", p)
            if r:
                return self._json(detalhe_equipamento(c, int(r.group(1))))
            if p == "/api/rmm/calibracoes":
                return self._json(listar_calibracoes(c, q))
            r = re.fullmatch(r"/api/rmm/calibracoes/(\d+)", p)
            if r:
                return self._json(carregar_cal(c, int(r.group(1))))
            r = re.fullmatch(r"/api/rmm/foto/(\d+)", p)
            if r:
                f = c.execute("SELECT mime, conteudo FROM rmm_fotos WHERE equipamento_id=?", (int(r.group(1)),)).fetchone()
                if not f:
                    return self._resp(404, b"Sem foto")
                return self._resp(200, bytes(f["conteudo"]), f["mime"], {"Content-Security-Policy": "sandbox", "Cache-Control": "private, max-age=3600"})
            r = re.fullmatch(r"/api/rmm/ficheiros/(\d+)", p)
            if r:
                f = c.execute("SELECT nome, mime, conteudo FROM rmm_ficheiros WHERE id=?", (int(r.group(1)),)).fetchone()
                if not f:
                    raise ErroHTTP(404, "Ficheiro não encontrado.")
                mime = f["mime"] or mimetypes.guess_type(f["nome"])[0] or "application/octet-stream"
                ver = mime == "application/pdf" or (mime.startswith("image/") and "svg" not in mime)
                disp = "%s; filename*=UTF-8''%s" % ("inline" if ver else "attachment", quote(f["nome"]))
                return self._resp(200, bytes(f["conteudo"]), mime, {"Content-Disposition": disp, "Content-Security-Policy": "sandbox"})
            r = re.fullmatch(r"/api/rmm/exportar/(plano|calibracoes)\.csv", p)
            if r:
                self._exportar("rmmExportar", "rmm", "RMM: exportar para Excel e PDF das fichas")
                return self._resp(200, gerar_csv(c, r.group(1)), "text/csv; charset=utf-8",
                                  {"Content-Disposition": 'attachment; filename="rmm-%s-%s.csv"' % (r.group(1), hoje().isoformat())})
            if p == "/api/rmm/excel/modelo":  # modelo .xlsx de cada tabela (quem pode editar essa tabela)
                ent = q.get("entidade", "")
                if ent not in excel.PERMISSAO:
                    raise ErroHTTP(400, "Tabela desconhecida.")
                self._modulo(excel.PERMISSAO[ent], "editar")
                nome = "Modelo_RMM_%s.xlsx" % excel.NOMES[ent].replace(" ", "_")
                return self._resp(200, importar.escrever_modelo(ent, excel.listas_modelo(c)), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                  {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote(nome)})
            if p == "/api/rmm/alertas/previsao":
                d = digest(c)
                n, corpo = texto_digest(d)
                return self._json({"n": n, "texto": corpo, "destinatarios": [g["nome"] for g in destinatarios(c)]})
            # ---- administração
            if p == "/api/rmm/config":
                completa = nivel_modulo(u, "rmmadm") != "nada"
                if completa and not meta_get(c, "rmm_ics_token"):
                    with c:
                        _meta(c, "rmm_ics_token", secrets.token_urlsafe(24))
                return self._json(config(c, completa))
            self._modulo("rmmadm")
            if p == "/api/rmm/por-ligar":
                return self._json(por_ligar(c))
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ PUT
    def _rotas_put_rmm(self, p, url):
        if not p.startswith("/api/rmm"):
            return NAO_TRATADO
        d = self._json_corpo()
        c = ligar()
        try:
            r = re.fullmatch(r"/api/rmm/equipamentos/(\d+)", p)
            if r:
                u = self._modulo("rmm", "editar")
                with c:
                    guardar_equipamento(c, u, d, int(r.group(1)))
                return self._json(detalhe_equipamento(c, int(r.group(1))))
            r = re.fullmatch(r"/api/rmm/criterios/(\d+)", p)
            if r:
                u = self._modulo("rmmcr", "editar")
                with c:
                    resp = editar_criterio(c, u, int(r.group(1)), d)
                return self._json(resp)
            r = re.fullmatch(r"/api/rmm/tipos/(\d+)", p)
            if r:
                u = self._modulo("rmm", "editar")
                with c:
                    guardar_tipo(c, u, d, int(r.group(1)))
                return self._json({"ok": True})
            r = re.fullmatch(r"/api/rmm/(grupos|familias)/(\d+)", p)
            if r:
                u = self._modulo("rmm", "editar")
                (CAT.atualizar_grupo if r.group(1) == "grupos" else CAT.atualizar_familia)(c, u, int(r.group(2)), d)
                return self._json({"ok": True})
            r = re.fullmatch(r"/api/rmm/calibracoes/(\d+)", p)
            if r:
                u = self._modulo("rmm", "editar")
                with c:
                    guardar_cal(c, u, d, int(r.group(1)))
                return self._json(carregar_cal(c, int(r.group(1))))
            if p == "/api/rmm/config":
                u = self._modulo("rmmadm", "editar")
                av, ur, rv = inteiro(d.get("avisoDias"), "aviso", 1, 365), inteiro(d.get("urgenteDias"), "urgente", 0, 90), inteiro(d.get("reverMeses"), "revisão de critérios", 1, 60)
                if av is None or ur is None or rv is None or ur >= av:
                    raise ErroHTTP(400, "Valores inválidos: o prazo «urgente» tem de ser menor que o de aviso.")
                with c:
                    _meta(c, "rmm_aviso_dias", str(av))
                    _meta(c, "rmm_urgente_dias", str(ur))
                    _meta(c, "rmm_rever_meses", str(rv))
                    _meta(c, "rmm_alertas", "1" if d.get("alertasAtivos", True) else "0")
                    aud(c, u, "alterar", "rmm_config", None, "alertas", {"aviso": av, "urgente": ur, "reverCriterios": rv, "alertas": bool(d.get("alertasAtivos", True))})
                return self._json(config(c, True))
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ POST
    def _rotas_post_rmm(self, p, url, u):
        if not p.startswith("/api/rmm"):
            return NAO_TRATADO
        c = ligar()
        try:
            r = re.fullmatch(r"/api/rmm/foto/(\d+)", p)
            if r:  # corpo = a imagem em bruto
                u = self._modulo("rmm", "editar")
                dados = self._corpo(5 * 1024 * 1024)
                with c:
                    gravar_foto(c, u, int(r.group(1)), dados)
                return self._json({"ok": True})
            if p == "/api/rmm/ficheiros":  # corpo = o ficheiro em bruto; nome e destino vão no endereço
                return self._rmm_anexar(c, self._modulo("rmm", "editar"), _q(url))
            if p == "/api/rmm/excel/ler":  # passo «Colunas»: folhas, títulos e sugestão de associação
                q = _q(url)
                ent = q.get("entidade", "")
                if ent not in excel.PERMISSAO:
                    raise ErroHTTP(400, "Tabela desconhecida.")
                self._modulo(excel.PERMISSAO[ent], "editar")
                try:
                    return self._json(excel.previa(ent, self._corpo(30 * 1024 * 1024)))
                except ValueError as x:
                    raise ErroHTTP(400, str(x))
            if p == "/api/rmm/excel":  # corpo = o .xlsx em bruto; ?entidade=…&gravar=1 grava, sem isso só valida (nada é gravado)
                q = _q(url)
                ent = q.get("entidade", "")
                if ent not in excel.PERMISSAO:
                    raise ErroHTTP(400, "Tabela desconhecida.")
                u = self._modulo(excel.PERMISSAO[ent], "editar")
                dados, ex = self._corpo(30 * 1024 * 1024), ("ignorar" if q.get("existentes") == "ignorar" else "atualizar")
                escolha = None
                if q.get("mapa"):
                    try:
                        escolha = {"folha": q.get("folha", "0"), "cab": q.get("cab", "0"), "mapa": json.loads(q["mapa"])}
                    except ValueError:
                        raise ErroHTTP(400, "Associação de colunas inválida.")
                tipos_ok = nivel_modulo(u, "rmmcr") == "editar" or u["papel"] == "admin"
                try:
                    if q.get("gravar") == "1":
                        with c:
                            res = excel.processar(c, u, ent, dados, ex, tipos_ok, escolha)
                    else:
                        try:
                            with c:
                                res = excel.processar(c, u, ent, dados, ex, tipos_ok, escolha)
                                raise _SoPrever()
                        except _SoPrever:
                            pass
                except ValueError as x:
                    raise ErroHTTP(400, str(x))
                res["gravado"] = q.get("gravar") == "1"
                return self._json(res)
            d = self._json_corpo()
            if p in ("/api/rmm/grupos", "/api/rmm/familias"):
                u = self._modulo("rmm", "editar")
                return self._json({"id": (CAT.criar_grupo if p.endswith("grupos") else CAT.criar_familia)(c, u, d)}, 201)
            if p == "/api/rmm/equipamentos/lote":
                u = self._modulo("rmm", "editar")
                return self._json(editar_lote(c, u, d.get("ids"), d.get("campos")))
            if p == "/api/rmm/equipamentos":
                u = self._modulo("rmm", "editar")
                if u["papel"] != "admin" and not (u.get("permissoes") or {}).get("rmmCriar"):
                    raise ErroHTTP(403, "Não tem permissão para criar RMMs. Peça ao administrador para ativar «RMM: criar RMMs novos» no seu perfil (Configurações › Utilizadores).")
                with c:
                    eid = guardar_equipamento(c, u, d)
                return self._json(detalhe_equipamento(c, eid), 201)
            if p == "/api/rmm/tipos":
                u = self._modulo("rmm", "editar")
                with c:
                    tid = guardar_tipo(c, u, d)
                return self._json({"id": tid}, 201)
            if p == "/api/rmm/movimentos":
                u = self._modulo("rmm", "editar")
                with c:
                    registar_movimento(c, u, d)
                return self._json({"ok": True}, 201)
            if p == "/api/rmm/criterios":
                u = self._modulo("rmmcr", "editar")
                with c:
                    nid = novo_criterio(c, u, d)
                return self._json({"id": nid}, 201)
            r = re.fullmatch(r"/api/rmm/criterios/(\d+)/restaurar-versao", p)
            if r:
                u = self._modulo("rmmcr", "editar")
                with c:
                    resp = restaurar_versao_criterio(c, u, int(r.group(1)))
                return self._json(resp)
            r = re.fullmatch(r"/api/rmm/criterios/(\d+)/(nova-versao|rever|aplicar-tipo)", p)
            if r:
                u = self._modulo("rmmcr", "editar")
                with c:
                    resp = acao_criterio(c, u, int(r.group(1)), r.group(2), d)
                return self._json(resp)
            if p == "/api/rmm/calibracoes":
                u = self._modulo("rmm", "editar")
                with c:
                    cid = guardar_cal(c, u, d)
                return self._json(carregar_cal(c, cid), 201)
            r = re.fullmatch(r"/api/rmm/calibracoes/(\d+)/(concluir|anular)", p)
            if r:
                u = self._modulo("rmm", "editar")
                cid = int(r.group(1))
                if r.group(2) == "anular":
                    if not pode_anular_rmm(u):
                        raise ErroHTTP(403, "Não tem permissão para anular verificações concluídas.")
                    with c:
                        anular_cal(c, u, cid, d.get("motivo"))
                    return self._json(carregar_cal(c, cid))
                with c:
                    res = concluir_cal(c, u, cid, d, pode_anular_rmm(u))
                cal = carregar_cal(c, cid)
                cal["aviso"] = "Resultado NÃO APROVADO: o RMM passou a «Fora de serviço»." if res == "Não aprovado" else ""
                return self._json(cal)
            if p == "/api/rmm/config/ics-token":
                u = self._modulo("rmmadm", "editar")
                with c:
                    _meta(c, "rmm_ics_token", secrets.token_urlsafe(24))
                    aud(c, u, "alterar", "rmm_config", None, "chave do calendário")
                return self._json({"icsToken": meta_get(c, "rmm_ics_token")})
            if p == "/api/rmm/alertas/enviar":
                u = self._modulo("rmmadm", "editar")
                with c:
                    n = gerar_alertas(c, True)
                    aud(c, u, "alerta", "rmm_config", None, "envio manual", "%d notificações criadas" % n)
                return self._json({"ok": True, "criadas": n})
            if p == "/api/rmm/ligar-pessoas":
                u = self._modulo("rmmadm", "editar")
                with c:
                    res = ligar_pessoas(c, u, d.get("mapa"))
                return self._json(res)
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ DELETE
    def _rotas_delete_rmm(self, p, url):
        if not p.startswith("/api/rmm"):
            return NAO_TRATADO
        c = ligar()
        try:
            r = re.fullmatch(r"/api/rmm/foto/(\d+)", p)
            if r:
                u = self._modulo("rmm", "editar")
                with c:
                    apagar_foto(c, u, int(r.group(1)))
                return self._json({"ok": True})
            r = re.fullmatch(r"/api/rmm/criterios/(\d+)", p)
            if r:
                u = self._modulo("rmmcr", "editar")
                with c:
                    resp = eliminar_criterio(c, u, int(r.group(1)))
                return self._json(dict(resp, ok=True))
            r = re.fullmatch(r"/api/rmm/(equipamentos|tipos|calibracoes|ficheiros|grupos|familias)/(\d+)", p)
            if not r:
                return NAO_TRATADO
            qual, n = r.group(1), int(r.group(2))
            u = self._modulo("rmm", "editar")
            if qual in ("equipamentos", "ficheiros") and not pode_anular_rmm(u):
                raise ErroHTTP(403, "Não tem permissão para apagar %s." % ("equipamentos" if qual == "equipamentos" else "ficheiros"))
            if qual in ("grupos", "familias"):
                (CAT.apagar_grupo if qual == "grupos" else CAT.apagar_familia)(c, u, n)
                return self._json({"ok": True})
            with c:
                if qual == "equipamentos":
                    eliminar_equipamento(c, u, n)
                elif qual == "tipos":
                    eliminar_tipo(c, u, n)
                elif qual == "calibracoes":
                    eliminar_rascunho(c, u, n)
                else:
                    f = c.execute("SELECT * FROM rmm_ficheiros WHERE id=?", (n,)).fetchone()
                    if f:
                        guardar_ficheiro_rec(c, f, u["username"])  # fica na Reciclagem
                    c.execute("DELETE FROM rmm_ficheiros WHERE id=?", (n,))
                    if f:
                        aud(c, u, "remover", "rmm_ficheiro", n, f["nome"])
            return self._json({"ok": True})
        finally:
            c.close()

    # ------------------------------------------------------------ auxiliares
    def _rmm_anexar(self, c, u, q):
        eq_id, cal_id = q.get("equipamento", ""), q.get("calibracao", "")
        if bool(eq_id) == bool(cal_id):
            raise ErroHTTP(400, "Indique o RMM OU a verificação.")
        nome = (q.get("nome") or "ficheiro").replace("\\", "/").split("/")[-1][:200] or "ficheiro"
        dados = self._corpo()
        if not dados:
            raise ErroHTTP(400, "O ficheiro está vazio.")
        with c:
            if cal_id:
                cur = c.execute("SELECT c.estado, e.codigo FROM rmm_calibracoes c JOIN rmm_equipamentos e ON e.id=c.equipamento_id WHERE c.id=?", (int(cal_id),)).fetchone()
                if not cur or cur["estado"] == "Anulada":
                    raise ErroHTTP(404, "Verificação não encontrada ou anulada.")
                ref = "%s (verificação %s)" % (cur["codigo"], cal_id)
            else:
                cur = c.execute("SELECT codigo FROM rmm_equipamentos WHERE id=?", (int(eq_id),)).fetchone()
                if not cur:
                    raise ErroHTTP(404, "RMM não encontrado.")
                ref = cur["codigo"]
            fid = c.execute("INSERT INTO rmm_ficheiros(equipamento_id,calibracao_id,nome,mime,tamanho,conteudo,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?)",
                            (int(eq_id) if eq_id else None, int(cal_id) if cal_id else None, nome, q.get("tipo", "")[:100], len(dados), dados, u["username"], agora())).lastrowid
            aud(c, u, "anexar", "rmm_ficheiro", fid, ref, nome)
        return self._json({"id": fid}, 201)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
import secrets
from sgq.comum.acesso.permissoes import nivel_modulo
from sgq.nucleo.bd_acesso import _meta, ligar
from sgq.nucleo.erros import NAO_TRATADO, ErroHTTP
from sgq.nucleo.util import agora
from sgq.rmm.calculo import hoje
from sgq.rmm.reciclagem import guardar_ficheiro as guardar_ficheiro_rec
from sgq.rmm.dados import (CAT, anular_cal, acao_criterio, aud, carregar_cal, concluir_cal, config, detalhe_equipamento, editar_criterio, editar_lote, eliminar_criterio, eliminar_equipamento, eliminar_rascunho,
                           eliminar_tipo, restaurar_versao_criterio, guardar_cal, guardar_equipamento, gravar_foto, apagar_foto, guardar_tipo, inteiro, listar_calibracoes, meta_get,
                           novo_criterio, registar_movimento, tudo, txt)
from sgq.comum.entrada_dados import importar
from sgq.rmm import excel
from sgq.rmm.ficha_pdf import gerar as gerar_ficha
from sgq.rmm.legado import ligar_pessoas, por_ligar
from sgq.rmm.permissoes import pode_anular_rmm
from sgq.rmm.saidas import destinatarios, digest, gerar_alertas, gerar_csv, gerar_ics, texto_digest
