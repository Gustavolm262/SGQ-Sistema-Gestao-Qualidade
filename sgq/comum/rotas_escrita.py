"""Rotas HTTP de escrita da área comum (PUT, POST e DELETE de /api/pessoas, /api/utilizadores, /api/perfis, /api/lixeira, …). Parte de rotas.py (ComumRotas herda desta classe)."""

from urllib.parse import parse_qs
from urllib.parse import urlparse
import hashlib


class ComumRotasEscrita:
    """Rotas de escrita (PUT, POST, DELETE) da área «comum» (misturadas em ComumRotas, que as herda)."""

    def _rotas_put_comum(self, p, url):
        if p.startswith("/api/rel/"):
            return self._rel("PUT", urlparse(self.path))
        if p == "/api/preferencias":
            u = self._auth()
            c = ligar()
            try:
                return self._json(gravar_pref(c, u, self._json_corpo()))
            finally:
                c.close()
        if p == "/api/listas":
            u = self._cfg("listas", "editar")
            c = ligar()
            try:
                r = gravar_listas(c, u, self._json_corpo())
                r["fixas"] = LISTAS_FIXAS
                return self._json(r)
            finally:
                c.close()
        if p == "/api/lixeira":
            u = self._cfg("lixeira", "editar")
            c = ligar()
            try:
                return self._json(gravar_lixeira_dias(c, u, self._json_corpo()))
            finally:
                c.close()
        if p == "/api/email/modulos":
            u = self._cfg("email", "editar")
            c = ligar()
            try:
                return self._json(gravar_atribuicao(c, u, self._json_corpo()))
            finally:
                c.close()
        if p.startswith("/api/email/contas/"):
            u = self._cfg("email", "editar")
            c = ligar()
            try:
                return self._json(gravar_conta(c, u, self._id(p), self._json_corpo()))
            finally:
                c.close()
        if p == "/api/backup":
            u = self._cfg("copias", "editar")
            c = ligar()
            try:
                gravar_backup_cfg(c, u, self._json_corpo())
                return self._json(info_backup(c))
            finally:
                c.close()
        if p.startswith("/api/perfis/"):
            u = self._cfg("perfis", "editar")
            c = ligar()
            try:
                _guardar_perfil(c, u, self._id(p), self._json_corpo())
                return self._json(listar_perfis(c))
            finally:
                c.close()
        if p == "/api/aparencia":
            u = self._cfg("aparencia", "editar")
            c = ligar()
            try:
                gravar_aparencia(c, u, self._json_corpo())
                return self._json(ler_aparencia(c))
            finally:
                c.close()
        if p.startswith("/api/setores/"):
            u = self._cfg("pessoas", "editar")
            c = ligar()
            try:
                atualizar_setor(c, u, self._id(p), self._json_corpo())
            finally:
                c.close()
            return self._json({"ok": True})
        if p.startswith("/api/pessoas/"):
            u = self._cfg("pessoas", "editar")
            c = ligar()
            try:
                atualizar_pessoa(c, u, self._id(p), self._json_corpo())
            finally:
                c.close()
            return self._json({"ok": True})
        if p.startswith("/api/utilizadores/"):
            adm = self._cfg("utilizadores", "editar")
            c = ligar()
            try:
                atualizar_utilizador(c, adm, self._id(p), self._json_corpo())
            finally:
                c.close()
            return self._json({"ok": True})
        return NAO_TRATADO

    def _rotas_post_comum(self, p, url, u):
        if p == "/api/suporte/integridade/corrigir":
            if u["papel"] != "admin":
                raise ErroHTTP(403, "Apenas administradores podem fazer isto.")
            c = ligar()
            try:
                feito = corrigir_integridade(c, u, self._json_corpo().get("ids") or [])
                return self._json({"corrigidos": feito, "estado": verificar_integridade(c)})
            finally:
                c.close()
        if p == "/api/suporte/ver-como":
            if u["papel"] != "admin":
                raise ErroHTTP(403, "Apenas administradores podem fazer isto.")
            c = ligar()
            try:
                try:
                    alvo = int(self._json_corpo().get("id") or 0)
                except (TypeError, ValueError):
                    alvo = 0
                nome = iniciar_ver_como(c, self._token(), alvo, u["username"])
                with c:
                    auditar(c, u["username"], "ver como", "suporte", alvo, nome, "Início do modo «ver como» (só leitura)")
                return self._json({"ok": True, "utilizador": nome})
            finally:
                c.close()
        if p == "/api/suporte/banco/testar":
            return self._json(testar_banco(u, self._json_corpo()))
        if p == "/api/suporte/banco":
            return self._json(gravar_banco(u, self._json_corpo()))
        if p == "/api/imagens":
            c = ligar()
            try:
                return self._json(guardar_imagem(c, u, self._json_corpo()))
            finally:
                c.close()
        if p == "/api/cenarios":
            c = ligar()
            try:
                return self._json(gravar_cenario(c, u, self._json_corpo()))
            finally:
                c.close()
        if p.startswith("/api/rel/"):
            return self._rel("POST", url)
        if p == "/api/notificacoes/lidas":
            c = ligar()
            try:
                marcar_lidas(c, u, self._json_corpo())
            finally:
                c.close()
            return self._json({"ok": True})
        if p == "/api/importar/ultima":
            ent = _txt(self._json_corpo().get("entidade"))
            self._imp_exigir(u, ent)
            c = ligar()
            try:
                return self._json({"ultima": importacao_ultima(c, u, ent)})
            finally:
                c.close()
        if p == "/api/importar/desfazer":
            d = self._json_corpo()
            self._imp_exigir(u, _txt(d.get("entidade")))
            c = ligar()
            try:
                try:
                    return self._json(importacao_desfazer(c, u, int(d.get("id") or 0)))
                except ValueError as x:
                    raise ErroHTTP(400, str(x))
            finally:
                c.close()
        if p in ("/api/importar/ler", "/api/importar/validar", "/api/importar/executar"):
            if p == "/api/importar/ler":
                ent = (parse_qs(url.query).get("entidade") or [""])[0]
                self._imp_exigir(u, ent)
                corpo = self._corpo(30 * 1024 * 1024)
                c = ligar()
                try:
                    try:
                        return self._json(importar_ler(c, u, ent, corpo))
                    except ValueError as x:
                        raise ErroHTTP(400, str(x))
                finally:
                    c.close()
            d = self._json_corpo()
            self._imp_exigir(u, _txt(d.get("entidade")))
            c = ligar()
            try:
                try:
                    return self._json(_imp_processar(c, u, d, p.endswith("executar")))
                except ValueError as x:
                    raise ErroHTTP(400, str(x))
            finally:
                c.close()
        if p == "/api/setores":
            self._cfg("pessoas", "editar")
            c = ligar()
            try:
                return self._json({"id": criar_setor(c, u, self._json_corpo())})
            finally:
                c.close()
        if p == "/api/pessoas/lote":
            u = self._cfg("pessoas", "editar")
            c = ligar()
            try:
                d = self._json_corpo()
                return self._json(editar_lote_pessoas(c, u, d.get("ids"), d.get("campos")))
            finally:
                c.close()
        if p == "/api/pessoas":
            self._cfg("pessoas", "editar")
            c = ligar()
            try:
                return self._json({"id": criar_pessoa(c, u, self._json_corpo())})
            finally:
                c.close()
        if p == "/api/email/contas":
            u = self._cfg("email", "editar")
            c = ligar()
            try:
                return self._json(gravar_conta(c, u, None, self._json_corpo()))
            finally:
                c.close()
        if p == "/api/email/enviar":
            u = self._auth()
            c = ligar()
            try:
                return self._json(enviar_ficha(c, u, self._json_corpo()))
            finally:
                c.close()
        if p == "/api/email/teste":
            u = self._cfg("email", "editar")
            c = ligar()
            try:
                enviar_teste(c, u, self._json_corpo())
            finally:
                c.close()
            return self._json({"ok": True})
        if p == "/api/lixeira/restaurar":
            u = self._cfg("lixeira", "editar")
            ids = [int(i) for i in (self._json_corpo().get("ids") or []) if str(i).isdigit()]
            if not ids:
                raise ValueError("Escolha pelo menos um item.")
            c = ligar()
            try:
                return self._json(restaurar_lixeira_lote(c, u, ids))
            finally:
                c.close()
        if p.startswith("/api/lixeira/") and p.endswith("/restaurar"):
            u = self._cfg("lixeira", "editar")
            c = ligar()
            try:
                restaurar_lixeira(c, u, int(p.split("/")[3]))
            finally:
                c.close()
            return self._json({"ok": True})
        if p == "/api/servidor/atualizar/previsao":
            self._admin()
            try:
                return self._json(previsao_atualizacao(self._corpo(100 * 1024 * 1024)))
            except ValueError as x:
                raise ErroHTTP(400, str(x))
        if p in ("/api/servidor/atualizar/aplicar", "/api/servidor/atualizar/reverter"):
            u = self._admin()
            d = self._json_corpo()
            if d.get("confirmar") != p.rsplit("/", 1)[1].upper():
                raise ErroHTTP(400, "Falta a confirmação do pedido.")
            try:
                if p.endswith("/aplicar"):
                    return self._json(aplicar_atualizacao(u, _txt(d.get("token")), d.get("copiaAntes") is not False, d.get("reiniciar") is True,
                                                                   _txt(d.get("versaoNome")), _txt(d.get("titulo")), d.get("itens") if isinstance(d.get("itens"), list) else None))
                return self._json(reverter_atualizacao(u, _txt(d.get("nome"))))
            except ValueError as x:
                raise ErroHTTP(400, str(x))
        if p == "/api/manutencao/desbloquear":
            return self._json(desbloquear_manutencao(u, self._token(), self._json_corpo().get("senha"), self._ip()))
        if p == "/api/diagnostico/log/limpar":
            c = ligar()
            try:
                with c:
                    auditar(c, u["username"], "limpar", "servidor", None, "Registo do servidor", None)
            finally:
                c.close()
            return self._json({"ok": True, "ficheiros": limpar_log()})
        if p == "/api/manutencao/aviso":
            d = self._json_corpo()
            return self._json(definir_aviso(u, d.get("minutos"), d.get("mensagem")))
        if p == "/api/manutencao/aviso/cancelar":
            return self._json(cancelar_aviso(u))
        if p == "/api/manutencao/bloquear":
            return self._json(bloquear_manutencao(self._token()))
        if p == "/api/manutencao/senha":
            return self._json(mudar_senha_manutencao(u, self._json_corpo().get("nova")))
        if p == "/api/servidor/atualizacoes/lido":
            self._admin()
            limpar_aviso()
            return self._json({"ok": True})
        if p == "/api/servidor/geral":
            u = self._admin()
            c = ligar()
            try:
                return self._json(gravar_retencao(c, u, self._json_corpo()))
            finally:
                c.close()
        if p == "/api/servidor/reiniciar":
            u = self._admin()
            if self._json_corpo().get("confirmar") != "REINICIAR":
                raise ErroHTTP(400, "Falta a confirmação do reinício.")
            return self._json(pedir_reinicio(u))
        if p == "/api/backup/agora":
            u = self._cfg("copias", "editar")
            try:
                nome = copia_agora(u)
            except ValueError as x:
                raise ErroHTTP(500, str(x))
            return self._json({"ok": True, "nome": nome})
        if p == "/api/backup/restaurar":
            u = self._cfg("copias", "editar")
            if u["papel"] != "admin" and not u["permissoes"].get("restaurarCopias"):
                raise ErroHTTP(403, "Não tem permissão para restaurar cópias de segurança.")
            d = self._json_corpo()
            if d.get("confirmar") != "RESTAURAR":
                raise ErroHTTP(400, "Para restaurar escreva RESTAURAR na confirmação.")
            t = self._token()
            return self._json(restaurar_copia(u, _txt(d.get("nome")), hashlib.sha256(t.encode()).hexdigest() if t else None, d.get("restaurarConfig") is True))
        if p == "/api/perfis":
            self._cfg("perfis", "editar")
            c = ligar()
            try:
                return self._json({"id": _guardar_perfil(c, u, None, self._json_corpo())})
            finally:
                c.close()
        if p == "/api/utilizadores":
            self._cfg("utilizadores", "editar")
            c = ligar()
            try:
                return self._json({"id": criar_utilizador(c, u, self._json_corpo())})
            finally:
                c.close()
        if p == "/api/fundo":
            u = self._cfg("aparencia", "editar")
            dados = self._corpo(3145728)
            mime = _tipo_imagem(dados)
            if mime not in ("image/png", "image/jpeg", "image/webp"):
                raise ErroHTTP(400, "A foto de fundo tem de ser uma imagem PNG, JPG ou WEBP (até 3 MB).")
            c = ligar()
            try:
                gravar_fundo(c, u, mime, dados)
                return self._json(ler_aparencia(c))
            finally:
                c.close()
        if p == "/api/logo":
            u = self._cfg("aparencia", "editar")
            dados = self._corpo(1048576)
            mime = _tipo_imagem(dados)
            if not mime:
                raise ErroHTTP(400, "O logótipo tem de ser uma imagem PNG, JPG, GIF ou WEBP (até 1 MB).")
            c = ligar()
            try:
                with c:
                    c.execute("DELETE FROM logotipo WHERE id=1")
                    c.execute("INSERT INTO logotipo(id,mime,conteudo,atualizado_em) VALUES(1,?,?,?)", (mime, dados, agora()))
                    auditar(c, u["username"], "alterar", "aparencia", None, "Aparência", "logótipo substituído")
                return self._json(ler_aparencia(c))
            finally:
                c.close()
        return NAO_TRATADO

    def _rotas_delete_comum(self, p, url):
        if p.startswith("/api/imagens/"):
            u = self._auth()
            c = ligar()
            try:
                apagar_imagem(c, u, int(p.rsplit("/", 1)[1]) if p.rsplit("/", 1)[1].isdigit() else 0)
                return self._json({"ok": True})
            finally:
                c.close()
        if p.startswith("/api/cenarios/"):
            u = self._auth()
            c = ligar()
            try:
                apagar_cenario(c, u, int(p.rsplit("/", 1)[1]) if p.rsplit("/", 1)[1].isdigit() else 0)
                return self._json({"ok": True})
            finally:
                c.close()
        if p.startswith("/api/rel/"):
            return self._rel("DELETE", urlparse(self.path))
        if p == "/api/fundo":
            u = self._cfg("aparencia", "editar")
            c = ligar()
            try:
                apagar_fundo(c, u)
                return self._json(ler_aparencia(c))
            finally:
                c.close()
        if p == "/api/logo":
            u = self._cfg("aparencia", "editar")
            c = ligar()
            try:
                with c:
                    c.execute("DELETE FROM logotipo WHERE id=1")
                    auditar(c, u["username"], "alterar", "aparencia", None, "Aparência", "logótipo removido")
                return self._json(ler_aparencia(c))
            finally:
                c.close()
        if p == "/api/sessoes" or p.startswith("/api/sessoes/"):
            u = self._admin()
            t = self._token()
            th = hashlib.sha256(t.encode()).hexdigest() if t else ""
            c = ligar()
            try:
                if p == "/api/sessoes" and parse_qs(urlparse(self.path).query).get("inativas"):
                    n = limpar_sessoes_inativas(c, u, th)
                elif p == "/api/sessoes":
                    n = encerrar_sessoes(c, u, th, uid=int(parse_qs(urlparse(self.path).query).get("utilizador", ["0"])[0]))
                else:
                    n = encerrar_sessoes(c, u, th, sid=p.rsplit("/", 1)[1])
            finally:
                c.close()
            return self._json({"ok": True, "encerradas": n})
        if p == "/api/lixeira" or p.startswith("/api/lixeira/"):
            u = self._cfg("lixeira", "editar")
            c = ligar()
            try:
                apagar_da_lixeira(c, u, None if p == "/api/lixeira" else self._id(p),
                                  (parse_qs(urlparse(self.path).query).get("secao", [""])[0] or "").strip())
            finally:
                c.close()
            return self._json({"ok": True})
        if p.startswith("/api/backup/"):
            u = self._cfg("copias", "editar")
            c = ligar()
            try:
                apagar_copia(c, u, self._sid(p))
            finally:
                c.close()
            return self._json({"ok": True})
        if p.startswith("/api/perfis/"):
            u = self._cfg("perfis", "editar")
            c = ligar()
            try:
                apagar_perfil(c, u, self._id(p))
                return self._json(listar_perfis(c))
            finally:
                c.close()
        if p.startswith("/api/email/contas/"):
            u = self._cfg("email", "editar")
            c = ligar()
            try:
                return self._json(apagar_conta(c, u, self._id(p)))
            finally:
                c.close()
        if p.startswith("/api/setores/"):
            u = self._cfg("pessoas", "editar")
            c = ligar()
            try:
                apagar_setor(c, u, self._id(p))
            finally:
                c.close()
            return self._json({"ok": True})
        if p.startswith("/api/pessoas/"):
            u = self._cfg("pessoas", "editar")
            c = ligar()
            try:
                apagar_pessoa(c, u, self._id(p))
            finally:
                c.close()
            return self._json({"ok": True})
        return NAO_TRATADO

# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.personalizacao.aparencia import _tipo_imagem
from sgq.comum.personalizacao.aparencia import apagar_fundo
from sgq.comum.personalizacao.aparencia import gravar_aparencia
from sgq.comum.personalizacao.aparencia import gravar_fundo
from sgq.comum.personalizacao.aparencia import ler_aparencia
from sgq.comum.acesso.retencao import gravar_retencao
from sgq.comum.avisos.correio import apagar_conta
from sgq.comum.avisos.correio import gravar_atribuicao
from sgq.comum.avisos.correio import gravar_conta
from sgq.comum.avisos.correio import enviar_ficha
from sgq.comum.avisos.correio import enviar_teste
from sgq.comum.entrada_dados.importacao import _imp_processar
from sgq.comum.entrada_dados.importacao import importacao_desfazer
from sgq.comum.entrada_dados.importacao import importacao_ultima
from sgq.comum.entrada_dados.importacao import importar_ler
from sgq.comum.cadastros.listas import LISTAS_FIXAS
from sgq.comum.cadastros.listas import gravar_listas
from sgq.comum.registos.lixeira import apagar_da_lixeira
from sgq.comum.registos.lixeira import gravar_lixeira_dias
from sgq.comum.registos.lixeira import restaurar_lixeira
from sgq.comum.registos.lixeira import restaurar_lixeira_lote
from sgq.comum.avisos.notificacoes import marcar_lidas
from sgq.comum.acesso.perfis import _guardar_perfil
from sgq.comum.acesso.perfis import apagar_perfil
from sgq.comum.acesso.perfis import listar_perfis
from sgq.comum.cadastros.pessoas import apagar_pessoa
from sgq.comum.cadastros.pessoas import atualizar_pessoa
from sgq.comum.cadastros.pessoas import criar_pessoa
from sgq.comum.cadastros.pessoas import editar_lote_pessoas
from sgq.comum.saidas.imagens import apagar as apagar_imagem
from sgq.comum.saidas.imagens import guardar as guardar_imagem
from sgq.comum.personalizacao.cenarios import apagar_cenario
from sgq.comum.personalizacao.cenarios import gravar_cenario
from sgq.comum.personalizacao.preferencias import gravar_pref
from sgq.comum.acesso.sessoes import encerrar_sessoes, iniciar_ver_como
from sgq.comum.acesso.suporte import corrigir_integridade, verificar_integridade
from sgq.comum.acesso.sessoes import limpar_sessoes_inativas
from sgq.comum.cadastros.setores import apagar_setor
from sgq.comum.cadastros.setores import atualizar_setor
from sgq.comum.cadastros.setores import criar_setor
from sgq.comum.acesso.utilizadores import atualizar_utilizador
from sgq.comum.acesso.utilizadores import criar_utilizador
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.copias import apagar_copia
from sgq.nucleo.copias import copia_agora
from sgq.nucleo.copias import gravar_backup_cfg
from sgq.nucleo.copias import info_backup
from sgq.nucleo.copias import restaurar_copia
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.erros import NAO_TRATADO
from sgq.nucleo.util import _txt
from sgq.nucleo.util import agora
from sgq.nucleo.atualizar import limpar_aviso
from sgq.nucleo.atualizar import aplicar as aplicar_atualizacao
from sgq.nucleo.atualizar import previsao as previsao_atualizacao
from sgq.nucleo.atualizar import reverter as reverter_atualizacao
from sgq.nucleo.versao import pedir_reinicio
from sgq.nucleo.diagnostico import limpar_log
from sgq.comum.acesso.manutencao import cancelar_aviso
from sgq.comum.acesso.manutencao import definir_aviso
from sgq.comum.acesso.manutencao import bloquear as bloquear_manutencao
from sgq.comum.acesso.manutencao import desbloquear as desbloquear_manutencao
from sgq.comum.acesso.manutencao import mudar_senha as mudar_senha_manutencao
from sgq.comum.acesso.manutencao import testar_banco
from sgq.comum.acesso.manutencao import gravar_banco
