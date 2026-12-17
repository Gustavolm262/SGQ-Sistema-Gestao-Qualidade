"""Rotas HTTP da área comum (/api/pessoas, /api/utilizadores, /api/perfis, /api/lixeira, /api/backup, /api/rel, …) e métodos auxiliares do Pedido."""

from urllib.parse import parse_qs
from urllib.parse import quote
from urllib.parse import urlparse
import datetime
import hashlib
import re
from sgq.comum.entrada_dados import importar
from sgq.comum.rotas_escrita import ComumRotasEscrita


class ComumRotas(ComumRotasEscrita):
    """Rotas HTTP e auxiliares da área «comum» (misturadas na classe Pedido)."""

    def _imp_exigir(self, u, entidade):
        if entidade not in IMP_PERM:
            raise ErroHTTP(400, "Tipo de importação desconhecido.")
        tipo, chave = IMP_PERM[entidade]
        nivel = nivel_modulo(u, chave) if tipo == "modulo" else nivel_cfg(u, chave)
        if entidade == "materiais" and pode_eq(u, "mat"):
            nivel = "editar"
        if _RANK[nivel] < _RANK["editar"]:
            raise ErroHTTP(403, "Não tem permissão para importar %s." % importar.TITULOS[entidade].lower())

    def _rel(self, m, url):
        """Relatórios personalizados de qualquer módulo (hoje: gestão documental). /api/rel/{relpipes|relatorios[/id]|reldados|codigo}?modulo=doc"""
        partes = url.path.strip("/").split("/")[2:]
        sub = partes[0] if partes else ""
        try:
            num = int(partes[1]) if len(partes) > 1 else None
        except ValueError:
            raise ErroHTTP(404, "Nao encontrado")
        u = self._auth()
        q = parse_qs(url.query)
        corpo = self._json_corpo() if m in ("POST", "PUT") else {}
        modulo = _txt((q.get("modulo") or [corpo.get("modulo") or ""])[0])
        if sub == "codigo":
            c = ligar()
            try:
                return self._json(resolver_codigo(c, u, (q.get("c") or [""])[0]))
            finally:
                c.close()
        if modulo not in ("doc", "rmm", "sol", "ge", "aut") or not rel_pode_ver(u, modulo):
            raise ErroHTTP(403, "Não tem permissão para aceder aos relatórios.")
        c = ligar()
        try:
            if m == "GET":
                if sub == "relpipes":
                    return self._json({"pipelines": rel_pipelines(u, modulo)})
                if sub == "relatorios":
                    return self._json(rel_obter(c, num, modulo) if num else {"lista": rel_listar(c, modulo), "gerir": rel_pode_gerir(u, modulo)})
            elif m == "POST" and sub == "reldados":
                if _txt(corpo.get("pipe")) not in REL_MOD_PIPES[modulo]:
                    raise ErroHTTP(400, "Pipeline inválido.")
                return self._json({"linhas": rel_dados(c, u, _txt(corpo.get("pipe")))})
            elif sub == "relatorios":
                if not rel_pode_gerir(u, modulo):
                    raise ErroHTTP(403, "Não tem permissão para criar, editar ou apagar relatórios (é preciso «Pode editar» em Relatórios).")
                if m == "POST" and num is None:
                    return self._json({"id": rel_gravar(c, u, None, corpo, modulo)})
                if m == "PUT" and num:
                    rel_gravar(c, u, num, corpo, modulo)
                    return self._json({"ok": True})
                if m == "DELETE" and num:
                    rel_apagar(c, u, num, modulo)
                    return self._json({"ok": True})
        finally:
            c.close()
        raise ErroHTTP(404, "Nao encontrado")

    @staticmethod
    def _exigir_gerir_rel(u):
        if not rel_pode_gerir(u, "maq"):
            raise ErroHTTP(403, "Não tem permissão para criar, editar ou apagar relatórios (é preciso «Pode editar» em Relatórios).")

    def _rotas_get_comum(self, p, url):
        if p == "/api/imagens" or p.startswith("/api/imagens/"):
            u = self._auth()
            c = ligar()
            try:
                if p == "/api/imagens":
                    return self._json(listar_imagens(c, u))
                mime, dados = obter_imagem(c, u, int(p.rsplit("/", 1)[1]) if p.rsplit("/", 1)[1].isdigit() else 0)
                return self._resp(200, dados, mime, {"Content-Security-Policy": "sandbox", "Cache-Control": "private, max-age=3600"})
            finally:
                c.close()
        if p == "/api/cenarios":
            self._auth()
            c = ligar()
            try:
                return self._json({"cenarios": listar_cenarios(c, (parse_qs(url.query).get("lista") or [""])[0])})
            finally:
                c.close()
        if p == "/api/relatorio/revisao":
            u = self._admin()
            q = parse_qs(url.query)
            c = ligar()
            try:
                try:
                    rel = relatorio_revisao(c, u, (q.get("de") or [""])[0], (q.get("ate") or [""])[0])
                    with c:
                        auditar(c, u["username"], "gerar", "relatorio", None, "Revisão pela gestão", "período %s a %s" % (rel["de"], rel["ate"]))
                    return self._json(rel)
                except ValueError as x:
                    raise ErroHTTP(400, str(x))
            finally:
                c.close()
        if p == "/api/importar/modelo":
            u = self._auth()
            ent = (parse_qs(url.query).get("entidade") or [""])[0]
            self._imp_exigir(u, ent)
            c = ligar()
            try:
                dados = importar.escrever_modelo(ent, _imp_listas_modelo(c, ent))
            finally:
                c.close()
            nome = "Modelo_importacao_%s.xlsx" % importar.TITULOS[ent]
            return self._resp(200, dados, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                              {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote(nome)})
        if p == "/api/aparencia":  # pública: o ecrã de entrada também mostra o nome e o logótipo
            c = ligar()
            try:
                ap = ler_aparencia(c)
                ap["versao"] = versao_exibida()
                ap["versaoSite"] = VERSAO
                return self._json(ap)
            finally:
                c.close()
        if p == "/api/logo":
            c = ligar()
            try:
                r = c.execute("SELECT mime, conteudo FROM logotipo WHERE id=1").fetchone()
            finally:
                c.close()
            if not r:
                return self._resp(404, b"Sem logotipo")
            return self._resp(200, bytes(r["conteudo"]), r["mime"], {"Content-Security-Policy": "sandbox"})
        if p == "/api/fundo":
            c = ligar()
            try:
                f = ler_fundo(c)
            finally:
                c.close()
            if not f:
                return self._resp(404, b"Sem foto de fundo")
            return self._resp(200, f[1], f[0], {"Content-Security-Policy": "sandbox"})
        if p.startswith("/api/rel/"):
            return self._rel("GET", url)
        if p == "/api/notificacoes":
            u = self._auth()
            c = ligar()
            try:
                q = parse_qs(urlparse(self.path).query)
                try:
                    tam = int((q.get("tam", ["100"])[0]) or 100)
                except ValueError:
                    tam = 100
                return self._json(listar_notificacoes(c, u, tam))
            finally:
                c.close()
        if p == "/api/pessoas":
            self._auth()
            c = ligar()
            try:
                return self._json(listar_pessoas(c))
            finally:
                c.close()
        if p == "/api/utilizadores":
            self._cfg("utilizadores")
            c = ligar()
            try:
                return self._json(listar_utilizadores(c))
            finally:
                c.close()
        if p == "/api/perfis":
            self._cfg_perfis_ver()
            c = ligar()
            try:
                return self._json(listar_perfis(c))
            finally:
                c.close()
        if p == "/api/servidor":
            self._cfg("copias")
            return self._json(info_servidor())
        if p == "/api/servidor/saude":
            self._admin()
            c = ligar()
            try:
                return self._json(estado_saude(c))
            finally:
                c.close()
        if p == "/api/servidor/verificar":  # a mesma verificação que se faz depois de uma atualização, a pedido do administrador
            self._admin()
            from sgq.nucleo.autoverificacao import verificar_instalacao
            return self._json(verificar_instalacao(int(CFG.get("porta") or 8080)))
        if p == "/api/servidor/geral":
            self._admin()
            c = ligar()
            try:
                return self._json(ler_retencao(c))
            finally:
                c.close()
        if p == "/api/servidor/atualizacoes":
            self._admin()
            return self._json({"lista": listar_atualizacoes(), "ultima": estado_atualizacao()})
        if p == "/api/diagnostico/log":
            self._admin()
            q = parse_qs(urlparse(self.path).query)
            g = lambda k: (q.get(k, [""])[0] or "").strip()
            try:
                lim = int(g("limite") or 200)
            except ValueError:
                lim = 200
            r = ler_log(g("nivel"), g("de"), g("ate"), g("texto"), lim, g("semana"), g("cat"))
            r["resumo"] = resumo_erros()
            return self._json(r)
        if p == "/api/diagnostico/log/descarregar":
            self._admin()
            return self._resp(200, log_completo(), "text/plain; charset=utf-8", {"Content-Disposition": "attachment; filename=\"servidor-%s.log\"" % datetime.date.today().isoformat()})
        if p == "/api/diagnostico/suporte":
            self._admin()
            return self._resp(200, pacote_suporte(), "application/zip", {"Content-Disposition": "attachment; filename=\"suporte-sgq-%s.zip\"" % datetime.date.today().isoformat()})
        if p == "/api/geracao":
            self._auth()
            from sgq.nucleo.http import geracao
            return self._json({"g": geracao()})
        if p == "/api/novidades":
            u = self._auth()
            q = parse_qs(urlparse(self.path).query)
            todas = novidades()
            return self._json({"versao": versao_exibida(), "ultimaEntrada": todas[0]["versao"] if todas else "", "lista": novidades((q.get("desde", [""])[0] or "").strip()),
                               "ultima": estado_atualizacao() if u["papel"] == "admin" else None})
        if p == "/api/backup":
            self._cfg("copias")
            c = ligar()
            try:
                return self._json(info_backup(c))
            finally:
                c.close()
        if p.startswith("/api/backup/") and p.endswith("/config"):  # o config.ini guardado com a cópia (tem a palavra-passe da base de dados: só administradores)
            self._admin()
            nome = p.split("/")[3]
            with open(caminho_config_copia(nome), "rb") as f:
                dados = f.read()
            return self._resp(200, dados, "text/plain; charset=utf-8", {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote(nome + ".config.ini")})
        if p.startswith("/api/backup/"):
            self._cfg("copias")
            nome = self._sid(p)
            with open(_caminho_copia(nome), "rb") as f:
                dados = f.read()
            return self._resp(200, dados, "application/octet-stream", {"Content-Disposition": "attachment; filename*=UTF-8''%s" % quote(nome)})
        if p == "/api/basedados":
            self._admin()
            c = ligar()
            try:
                return self._json(listar_tabelas(c))
            finally:
                c.close()
        if p == "/api/basedados/guia.pdf":
            self._admin()
            c = ligar()
            try:
                return self._resp(200, guia_pdf(c), "application/pdf", {"Content-Disposition": "attachment; filename=\"guia-base-de-dados-%s.pdf\"" % datetime.date.today().isoformat()})
            finally:
                c.close()
        if p == "/api/suporte/integridade":
            self._admin()
            c = ligar()
            try:
                return self._json(verificar_integridade(c))
            finally:
                c.close()
        if p == "/api/suporte/historico":
            self._admin()
            c = ligar()
            try:
                return self._json(historico_registo(c, parse_qs(url.query).get("q", [""])[0]))
            finally:
                c.close()
        if p == "/api/suporte/ver-como":
            u = self._admin()
            c = ligar()
            try:
                return self._json({"utilizadores": utilizadores_ver_como(c, u["username"])})
            finally:
                c.close()
        if p == "/api/suporte/banco":
            return self._json(info_banco(self._admin()))
        if p == "/api/sessoes":
            self._admin()
            t = self._token()
            c = ligar()
            try:
                return self._json(listar_sessoes(c, hashlib.sha256(t.encode()).hexdigest() if t else ""))
            finally:
                c.close()
        if p == "/api/listas":
            self._cfg("listas")
            c = ligar()
            try:
                return self._json({"listas": ler_listas(c), "usos": usos_listas(c), "fixas": LISTAS_FIXAS})
            finally:
                c.close()
        if p == "/api/lixeira":
            self._cfg("lixeira")
            c = ligar()
            try:
                q = parse_qs(urlparse(self.path).query)
                try:
                    tam = int((q.get("tam", ["300"])[0]) or 300)
                except ValueError:
                    tam = 300
                return self._json(listar_lixeira(c, (q.get("secao", [""])[0] or "").strip(), tam))
            finally:
                c.close()
        if p.startswith("/api/lixeira/") and re.match(r"^/api/lixeira/\d+(/ficheiro/\d+)?$", p):
            self._cfg("lixeira")
            partes = p.split("/")
            c = ligar()
            try:
                if len(partes) == 4:
                    return self._json(detalhe_lixeira(c, int(partes[3])))
                nome, mime, dados = ficheiro_lixeira(c, int(partes[3]), int(partes[5]))
            finally:
                c.close()
            ver = mime == "application/pdf" or mime.startswith("image/") and "svg" not in mime
            return self._resp(200, dados, mime if ver else "application/octet-stream",
                              {"Content-Disposition": "%s; filename*=UTF-8''%s" % ("inline" if ver else "attachment", quote(nome))})
        if p == "/api/email/destinos":
            u = self._auth()
            modulo = (parse_qs(url.query).get("modulo") or [""])[0]
            if modulo not in PERMISSAO_DO_MODULO or nivel_modulo(u, PERMISSAO_DO_MODULO[modulo]) == "nada":
                raise ErroHTTP(403, "Não tem permissão para aceder a este módulo.")
            c = ligar()
            try:
                return self._json(destinos_email(c, modulo))
            finally:
                c.close()
        if p == "/api/email":
            self._cfg("email")
            c = ligar()
            try:
                return self._json(estado_email(c))
            finally:
                c.close()
        if p == "/api/auditoria" and "pagina" in parse_qs(url.query):
            self._cfg("auditoria")
            c = ligar()
            try:
                return self._json(listar_auditoria(c, parse_qs(url.query)))
            finally:
                c.close()
        if p == "/api/auditoria":
            self._cfg("auditoria")
            lim = min(int(parse_qs(url.query).get("limite", ["500"])[0]), 2000)
            c = ligar()
            try:
                return self._json([{"id": r["id"], "quando": r["quando"], "utilizador": r["utilizador"], "acao": r["acao"],
                                    "entidade": r["entidade"], "ref": r["referencia"] or "", "detalhe": r["detalhe"] or ""}
                                   for r in c.execute("SELECT * FROM auditoria ORDER BY id DESC LIMIT ?", (lim,))])
            finally:
                c.close()
        return NAO_TRATADO

# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.personalizacao.aparencia import ler_aparencia
from sgq.comum.personalizacao.aparencia import ler_fundo
from sgq.comum.registos.auditoria import listar_auditoria
from sgq.comum.acesso.retencao import ler_retencao
from sgq.comum.acesso.saude import estado_saude
from sgq.comum.avisos.correio import EMAIL_DISPONIVEL
from sgq.comum.avisos.correio import PERMISSAO_DO_MODULO
from sgq.comum.avisos.correio import destinos_email
from sgq.comum.avisos.correio import estado_email
from sgq.comum.entrada_dados.importacao import IMP_PERM
from sgq.comum.entrada_dados.importacao import _imp_listas_modelo
from sgq.comum.cadastros.listas import LISTAS_FIXAS
from sgq.comum.cadastros.listas import ler_listas
from sgq.comum.cadastros.listas import usos_listas
from sgq.comum.registos.lixeira import detalhe_lixeira
from sgq.comum.registos.lixeira import ficheiro_lixeira
from sgq.comum.registos.lixeira import listar_lixeira
from sgq.comum.avisos.notificacoes import listar_notificacoes
from sgq.comum.acesso.perfis import listar_perfis
from sgq.comum.acesso.permissoes import _RANK
from sgq.comum.acesso.permissoes import nivel_cfg
from sgq.comum.acesso.permissoes import nivel_modulo
from sgq.comum.cadastros.pessoas import listar_pessoas
from sgq.comum.saidas.imagens import listar as listar_imagens
from sgq.comum.saidas.imagens import obter as obter_imagem
from sgq.comum.personalizacao.cenarios import listar_cenarios
from sgq.comum.saidas.relatorios import REL_MOD_PIPES
from sgq.comum.saidas.relatorios import rel_apagar
from sgq.comum.saidas.relatorios import rel_dados
from sgq.comum.saidas.relatorios import rel_gravar
from sgq.comum.saidas.relatorios import rel_listar
from sgq.comum.saidas.relatorios import rel_obter
from sgq.comum.saidas.relatorios import rel_pipelines
from sgq.comum.saidas.relatorios import rel_pode_gerir
from sgq.comum.saidas.relatorios import rel_pode_ver
from sgq.comum.saidas.relatorios import resolver_codigo
from sgq.comum.registos.revisao import relatorio_revisao
from sgq.comum.acesso.sessoes import listar_sessoes
from sgq.comum.acesso.utilizadores import listar_utilizadores
from sgq.maquinas.permissoes import pode_eq
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.copias import _caminho_copia
from sgq.nucleo.copias import caminho_config_copia
from sgq.nucleo.copias import info_backup
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.erros import NAO_TRATADO
from sgq.nucleo.guia_bd import guia_pdf, listar_tabelas
from sgq.comum.acesso.manutencao import info_banco
from sgq.comum.acesso.suporte import historico_registo, utilizadores_ver_como, verificar_integridade
from sgq.nucleo.util import _txt
from sgq.nucleo.atualizar import estado_atualizacao
from sgq.nucleo.atualizar import listar as listar_atualizacoes
from sgq.nucleo.constantes import CFG
from sgq.nucleo.versao import VERSAO
from sgq.nucleo.versao import info_servidor
from sgq.nucleo.diagnostico import ler_log
from sgq.nucleo.diagnostico import log_completo
from sgq.nucleo.diagnostico import pacote_suporte
from sgq.nucleo.diagnostico import resumo_erros
from sgq.nucleo.novidades import novidades
from sgq.nucleo.novidades import versao_exibida
