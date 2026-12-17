"""Rotas HTTP da Orçamentação (/api/orc/…). Misturadas na classe Pedido (nucleo/http.py).

Permissões: ver orçamentos = módulo «orc» (ver); escrever = «orc» (editar; criar/apagar = opções «orcCriar»/«orcApagar»); custos, margens e parâmetros = «orccus»
(ver para consultar, editar para alterar); avisos e Reciclagem = «orcadm»; imprimir/exportar = opção «orcExportar»."""

import re


class OrcRotas:
    """Rotas e auxiliares da área «orcamentacao»."""

    # ------------------------------------------------------------ GET
    def _rotas_get_orc(self, p, url):
        if not p.startswith("/api/orc/"):
            return NAO_TRATADO
        u = self._modulo("orc")
        c = ligar()
        try:
            if p == "/api/orc/dados":
                with c:
                    R.fotografar_pendentes(c)
                return self._json(D.tudo(c, u))
            if p == "/api/orc/estrutura":
                return self._json(D.estrutura())
            r = re.fullmatch(r"/api/orc/orcamentos/(\d+)", p)
            if r:
                o = D.ficha(c, u, int(r.group(1)))
                if not o:
                    raise ErroHTTP(404, "Orçamento não encontrado.")
                return self._json(o)
            if p == "/api/orc/parametros":
                self._modulo("orccus")
                return self._json(D.parametros_completos(c))
            if p in ("/api/orc/config", "/api/orc/alertas/previsao"):
                self._modulo("orcadm")
                if p == "/api/orc/config":
                    return self._json(D.config(c))
                n, corpo = S.texto(S.digest(c))
                return self._json({"n": n, "texto": corpo, "destinatarios": [x["nome"] for x in S.destinatarios(c)]})
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ PUT
    def _rotas_put_orc(self, p, url):
        if not p.startswith("/api/orc/"):
            return NAO_TRATADO
        d = self._json_corpo()
        c = ligar()
        try:
            r = re.fullmatch(r"/api/orc/orcamentos/(\d+)", p)
            if r:
                u = self._modulo("orc", "editar")
                with c:
                    return self._json(R.guardar(c, u, d, int(r.group(1))))
            if p == "/api/orc/parametros":
                u = self._modulo("orccus", "editar")
                with c:
                    return self._json(R.guardar_parametros(c, u, d))
            if p == "/api/orc/config":
                u = self._modulo("orcadm", "editar")
                with c:
                    R.guardar_config(c, u, d)
                return self._json(D.config(c))
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ POST
    def _rotas_post_orc(self, p, url, u):
        if not p.startswith("/api/orc/"):
            return NAO_TRATADO
        c = ligar()
        try:
            if p == "/api/orc/orcamentos":
                u = self._modulo("orc", "editar")
                if not pode_criar(u):
                    raise ErroHTTP(403, "Não tem permissão para criar orçamentos. Peça ao administrador para ativar «Orçamentação: criar orçamentos e revisões» no seu perfil (Configurações › Utilizadores).")
                d = self._json_corpo()
                with c:
                    if d.get("duplicarDe"):
                        return self._json(R.duplicar(c, u, int(d["duplicarDe"]), d.get("num")), 201)
                    if d.get("copiarDe"):
                        return self._json(R.nova_revisao(c, u, int(d["copiarDe"])), 201)
                    return self._json(R.guardar(c, u, d), 201)
            if p == "/api/orc/parametros/repor":
                u = self._modulo("orccus", "editar")
                with c:
                    return self._json(R.repor_parametros(c, u))
            if p == "/api/orc/alertas/enviar":
                u = self._modulo("orcadm", "editar")
                with c:
                    n = S.gerar_alertas(c, True)
                return self._json({"criadas": n})
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ DELETE (vai para a Reciclagem)
    def _rotas_delete_orc(self, p, url):
        r = re.fullmatch(r"/api/orc/orcamentos/(\d+)", p)
        if not r:
            return NAO_TRATADO
        c = ligar()
        try:
            u = self._modulo("orc", "editar")
            if not pode_apagar(u):
                raise ErroHTTP(403, "Não tem permissão para apagar orçamentos. Peça ao administrador para ativar «Orçamentação: apagar orçamentos» no seu perfil (Configurações › Utilizadores).")
            with c:
                R.apagar(c, u, int(r.group(1)))
        finally:
            c.close()
        return self._json({"ok": True})


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.erros import NAO_TRATADO, ErroHTTP
from sgq.orcamentacao import dados as D
from sgq.orcamentacao import registos as R
from sgq.orcamentacao import saidas as S
from sgq.orcamentacao.permissoes import pode_apagar, pode_criar
