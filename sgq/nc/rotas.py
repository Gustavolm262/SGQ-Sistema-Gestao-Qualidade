"""Rotas HTTP de Não Conformidades e Ações (/api/nc/…). Misturadas na classe Pedido (nucleo/http.py).

Permissões: ver = módulo «nc» (ver); criar/editar/concluir ações = «nc» (editar); eficácia, fecho e arquivo = «ncfec» (editar);
configuração = «nccfg» (editar); importar = opção extra «ncImportar» (com «nc» em editar)."""

import re
from urllib.parse import parse_qs

_REF = r"(\d{2}_\d{1,6})"


def _q(url):
    return {k: v[0] for k, v in parse_qs(url.query).items()}


class NcRotas:
    """Rotas e auxiliares da área «nc»."""

    # ------------------------------------------------------------ GET
    def _rotas_get_nc(self, p, url):
        if not p.startswith("/api/nc/"):
            return NAO_TRATADO
        u = self._modulo("nc")
        q = _q(url)
        c = ligar()
        try:
            if p == "/api/nc/dados":
                cfg = configuracao.ler(c)
                sig = registos.assinatura(c, cfg, u)
                if q.get("sig") == sig:  # nada mudou desde o último pedido deste ecrã: não se reenvia tudo
                    return self._json({"igual": True, "sig": sig})
                return self._json({"config": cfg, "registos": registos.listar(c, u), "hoje": hoje(), "proximaRef": registos.proxima_ref(c), "sig": sig})
            if p == "/api/nc/proxima-ref":
                return self._json({"ref": registos.proxima_ref(c), "hoje": hoje()})
            if p == "/api/nc/resumo":
                return self._json(registos.resumo(c, u))
            r = re.fullmatch(r"/api/nc/registos/" + _REF + "/impacto", p)
            if r:
                return self._json(reciclagem.impacto(c, r.group(1)))
            if p == "/api/nc/historico":
                ref = q.get("ref") or None
                if ref and not re.fullmatch(_REF, ref):
                    raise ErroHTTP(400, "Referência inválida.")
                return self._json({"historico": registos.historico(c, ref, 300 if ref else 100, u)})
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ PUT
    def _rotas_put_nc(self, p, url):
        if not p.startswith("/api/nc/"):
            return NAO_TRATADO
        d = self._json_corpo()
        c = ligar()
        try:
            r = re.fullmatch(r"/api/nc/registos/" + _REF, p)
            if r:
                u = self._modulo("nc", "editar")
                with c:
                    n = registos.guardar(c, u, d, r.group(1), pode_fecho(u))
                return self._json(n)
            if p == "/api/nc/config":
                u = self._modulo("nccfg", "editar")
                with c:
                    notas = configuracao.gravar(c, u, d)
                return self._json({"config": configuracao.ler(c), "alteracoes": notas})
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ POST
    def _rotas_post_nc(self, p, url, u):
        if not p.startswith("/api/nc/"):
            return NAO_TRATADO
        c = ligar()
        try:
            if p == "/api/nc/registos":
                u = self._modulo("nc", "editar")
                if u["papel"] != "admin" and not (u.get("permissoes") or {}).get("ncCriar"):
                    raise ErroHTTP(403, "Não tem permissão para abrir registos novos. Peça ao administrador para ativar «NC e Ações: abrir registos novos» no seu perfil (Configurações › Utilizadores).")
                with c:
                    n = registos.guardar(c, u, self._json_corpo(), None, pode_fecho(u))
                return self._json(n, 201)
            r = re.fullmatch(r"/api/nc/registos/" + _REF + r"/acoes/(\d{1,3})/concluir", p)
            if r:
                u = self._modulo("nc", "editar")
                with c:
                    n = registos.concluir_acao(c, u, r.group(1), int(r.group(2)))
                return self._json(n)
            r = re.fullmatch(r"/api/nc/registos/" + _REF + r"/(fechar|arquivar)", p)
            if r:
                u = self._modulo("ncfec", "editar")
                d = self._json_corpo()
                with c:
                    if r.group(2) == "fechar":
                        n = registos.fechar(c, u, r.group(1))
                    else:
                        n = registos.arquivar(c, u, r.group(1), bool(d.get("arquivada", True)))
                return self._json(n)
            if p in ("/api/nc/importar/previa", "/api/nc/importar"):
                u = self._modulo("nc", "editar")
                if not pode_importar(u):
                    raise ErroHTTP(403, "Não tem permissão para importar registos.")
                dados = self._corpo(30 * 1024 * 1024)
                try:
                    if p.endswith("/previa"):
                        return self._json(importar.previa(c, dados))
                    modo = _q(url).get("modo", "novos")
                    with c:
                        res = importar.importar(c, u, dados, modo == "todos")
                    return self._json(res)
                except ValueError as x:
                    raise ErroHTTP(400, str(x))
        finally:
            c.close()
        return NAO_TRATADO

    # ------------------------------------------------------------ DELETE (vai para a Reciclagem; ver sgq/nc/reciclagem.py)
    def _rotas_delete_nc(self, p, url):
        r = re.fullmatch(r"/api/nc/registos/" + _REF, p)
        if not r:
            return NAO_TRATADO
        u = self._modulo("nc", "editar")
        if u["papel"] != "admin" and not (u.get("permissoes") or {}).get("ncApagar"):
            raise ErroHTTP(403, "Não tem permissão para apagar registos de NC. Peça ao administrador para ativar «NC e Ações: apagar registos» no seu perfil (Configurações › Utilizadores).")
        c = ligar()
        try:
            with c:
                reciclagem.apagar(c, u, r.group(1), _q(url).get("confirmar", ""), pode_fecho(u))
        finally:
            c.close()
        return self._json({"ok": True})


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nc import configuracao, importar, reciclagem, registos
from sgq.nc.calculo import hoje
from sgq.nc.permissoes import pode_fecho, pode_importar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.erros import NAO_TRATADO, ErroHTTP

