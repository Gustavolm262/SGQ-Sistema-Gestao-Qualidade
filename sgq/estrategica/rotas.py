"""Rotas HTTP da Gestão Estratégica (/api/ge/…). Misturadas na classe Pedido (nucleo/http.py).

Permissões: ver tudo = módulo «ge» (ver); resultados, dados de base e riscos = «ge» (editar; criar/apagar riscos = opções «geCriar»/«geApagar»;
dados de base de outras pessoas = «geDadosTodos»); revisão pela gestão = «gerev»; metas, cadastros, avisos, ligação às Pessoas e Reciclagem = «geadm»;
PDF e Excel = opção «geExportar»."""

import re
from urllib.parse import parse_qs, quote


def _q(url):
    return {k: v[0] for k, v in parse_qs(url.query).items()}


def _int(v, padrao=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return padrao


_CHAVE = r"([a-z0-9_]{1,40})"


class GeRotas:
    """Rotas e auxiliares da área «estrategica»."""

    # ------------------------------------------------------------ GET
    def _rotas_get_ge(self, p, url):
        if not p.startswith("/api/ge/"):
            return NAO_TRATADO
        u = self._modulo("ge")
        q = _q(url)
        c = ligar()
        try:
            if p == "/api/ge/dados":
                ano = _int(q.get("ano"), None)
                if ano is not None and ano not in anos():
                    raise ErroHTTP(400, "Ano inválido.")
                return self._json(D.tudo(c, u, ano))
            if p == "/api/ge/revisao.pdf":
                self._modulo("gerev")
                self._exportar("geExportar", "ge", "Gestão Estratégica: exportar (Excel, PDF da revisão pela gestão)")
                ano = _int(q.get("ano"), ano_padrao())
                if ano not in anos():
                    raise ErroHTTP(400, "Ano inválido.")
                return self._resp(200, S.revisao_pdf(c, u, ano), "application/pdf", {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote("revisao-pela-gestao-%d.pdf" % ano)})
            if p == "/api/ge/painel.pdf":
                self._exportar("geExportar", "ge", "Gestão Estratégica: exportar (Excel, PDF do painel e da revisão pela gestão)")
                ano = _int(q.get("ano"), None)
                if ano is not None and ano not in anos():
                    raise ErroHTTP(400, "Ano inválido.")
                return self._resp(200, S.painel_pdf(c, u, ano), "application/pdf", {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote("painel-gestao-estrategica-%s.pdf" % (ano or "atual"))})
            if p == "/api/ge/anexos":
                return self._json({"anexos": R.listar_anexos(c, _int(q.get("ind"), 0))})
            r = re.fullmatch(r"/api/ge/anexos/(\d+)", p)
            if r:
                f = c.execute("SELECT nome, mime, conteudo FROM ge_anexos WHERE id=?", (int(r.group(1)),)).fetchone()
                if not f:
                    raise ErroHTTP(404, "Anexo não encontrado.")
                mime = f["mime"] or "application/octet-stream"
                abre = mime == "application/pdf" or mime.startswith("image/")
                disp = "%s; filename*=UTF-8''%s" % ("inline" if abre else "attachment", quote(f["nome"]))
                return self._resp(200, bytes(f["conteudo"]), mime, {"Content-Disposition": disp, "Content-Security-Policy": "sandbox"})
            if p == "/api/ge/historico":
                ind = _int(q.get("ind"), None)
                return self._json({"linhas": H.listar(c, ind)})
            if p in ("/api/ge/config", "/api/ge/por-ligar", "/api/ge/alertas/previsao"):
                self._modulo("geadm")
                if p == "/api/ge/config":
                    return self._json(D.config(c))
                if p == "/api/ge/por-ligar":
                    return self._json(D.por_ligar(c))
                n, corpo = S.texto(S.digest(c))
                return self._json({"n": n, "texto": corpo, "destinatarios": [x["nome"] for x in S.destinatarios(c)]})
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ PUT
    def _rotas_put_ge(self, p, url):
        if not p.startswith("/api/ge/"):
            return NAO_TRATADO
        d = self._json_corpo()
        c = ligar()
        try:
            if p in ("/api/ge/resultados", "/api/ge/dados", "/api/ge/vn-ref"):
                u = self._modulo("ge", "editar")
                with c:
                    if p == "/api/ge/resultados":
                        n = R.gravar_resultados(c, u, d)
                    elif p == "/api/ge/dados":
                        n = R.gravar_dados(c, u, d)
                    else:
                        R.gravar_vn_ref(c, u, d)
                        n = 1
                return self._json({"alterados": n})
            r = re.fullmatch(r"/api/ge/itens/(\d+)", p)
            if r:
                u = self._modulo("ge", "editar")
                with c:
                    return self._json(R.guardar_item(c, u, d, int(r.group(1))))
            if p == "/api/ge/revisao":
                u = self._modulo("gerev", "editar")
                with c:
                    return self._json({"alterados": R.guardar_revisao(c, u, d)})
            u = self._modulo("geadm", "editar")
            if p == "/api/ge/config":
                with c:
                    D.guardar_config(c, u, d)
                return self._json(D.config(c))
            for rota, fn in ((r"/api/ge/indicadores/(\d+)", R.guardar_indicador), (r"/api/ge/processos/(\d+)", R.guardar_processo), (r"/api/ge/objetivos/(\d+)", R.guardar_objetivo)):
                r = re.fullmatch(rota, p)
                if r:
                    with c:
                        return self._json({"id": fn(c, u, d, int(r.group(1)))})
            r = re.fullmatch(r"/api/ge/dados-def/" + _CHAVE, p)
            if r:
                with c:
                    return self._json({"chave": R.guardar_dado_def(c, u, d, r.group(1))})
            if p == "/api/ge/ligar":
                with c:
                    return self._json({"ligados": R.ligar(c, u, d)})
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ POST
    def _rotas_post_ge(self, p, url, u):
        if not p.startswith("/api/ge/"):
            return NAO_TRATADO
        c = ligar()
        try:
            if p == "/api/ge/itens":
                u = self._modulo("ge", "editar")
                if not pode_criar(u):
                    raise ErroHTTP(403, "Não tem permissão para criar riscos e oportunidades. Peça ao administrador para ativar «Gestão Estratégica: criar riscos e oportunidades novos» no seu perfil (Configurações › Utilizadores).")
                with c:
                    return self._json(R.guardar_item(c, u, self._json_corpo()), 201)
            if p == "/api/ge/resultados/verificar":  # valores fora do normal (não grava)
                self._modulo("ge", "editar")
                return self._json({"suspeitos": R.verificar_resultados(c, self._json_corpo())})
            if p == "/api/ge/anexos":  # corpo = o ficheiro em bruto
                u = self._modulo("ge", "editar")
                q = _q(url)
                dados = self._corpo()
                with c:
                    fid = R.anexar(c, u, _int(q.get("ind"), 0), q.get("nome", ""), q.get("nota", ""), dados)
                return self._json({"id": fid}, 201)
            u = self._modulo("geadm", "editar")
            if p in ("/api/ge/fecho", "/api/ge/reabrir"):
                with c:
                    ano = (R.fechar_ano if p.endswith("fecho") else R.reabrir_ano)(c, u, self._json_corpo())
                return self._json({"ano": ano})
            if p in ("/api/ge/indicadores", "/api/ge/processos", "/api/ge/objetivos", "/api/ge/dados-def"):
                fn = {"/api/ge/indicadores": R.guardar_indicador, "/api/ge/processos": R.guardar_processo, "/api/ge/objetivos": R.guardar_objetivo, "/api/ge/dados-def": R.guardar_dado_def}[p]
                with c:
                    novo = fn(c, u, self._json_corpo())
                return self._json({"chave" if p.endswith("dados-def") else "id": novo}, 201)
            if p == "/api/ge/ligar-auto":
                with c:
                    return self._json({"ligados": D.ligar_automatico(c, u)})
            if p == "/api/ge/alertas/enviar":
                with c:
                    n = S.gerar_alertas(c, True)
                return self._json({"criadas": n})
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ DELETE (vai para a Reciclagem)
    def _rotas_delete_ge(self, p, url):
        r = re.fullmatch(r"/api/ge/(itens|objetivos|anexos)/(\d+)", p)
        if not r:
            return NAO_TRATADO
        c = ligar()
        try:
            if r.group(1) == "itens":
                u = self._modulo("ge", "editar")
                if not pode_apagar(u):
                    raise ErroHTTP(403, "Não tem permissão para apagar riscos e oportunidades. Peça ao administrador para ativar «Gestão Estratégica: apagar riscos e oportunidades» no seu perfil (Configurações › Utilizadores).")
                with c:
                    R.apagar_item(c, u, int(r.group(2)))
            elif r.group(1) == "anexos":
                u = self._modulo("ge", "editar")
                if not pode_apagar(u):
                    raise ErroHTTP(403, "Não tem permissão para apagar. Peça ao administrador para ativar «Gestão Estratégica: apagar riscos e oportunidades» no seu perfil (Configurações › Utilizadores).")
                with c:
                    R.remover_anexo(c, u, int(r.group(2)))
            else:
                u = self._modulo("geadm", "editar")
                with c:
                    R.apagar_objetivo(c, u, int(r.group(2)))
        finally:
            c.close()
        return self._json({"ok": True})


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.estrategica import dados as D
from sgq.estrategica import historico as H
from sgq.estrategica import registos as R
from sgq.estrategica import saidas as S
from sgq.estrategica.base import ano_padrao, anos
from sgq.estrategica.permissoes import pode_apagar, pode_criar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.erros import NAO_TRATADO, ErroHTTP
