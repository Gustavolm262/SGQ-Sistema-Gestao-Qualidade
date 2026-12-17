"""Rotas HTTP de equipamentos e materiais (/api/equip/…) e métodos auxiliares do Pedido."""

from urllib.parse import parse_qs
from urllib.parse import quote
from urllib.parse import urlparse
import mimetypes
import os


class MaquinasRotas:
    """Rotas HTTP e auxiliares da área «maquinas» (misturadas na classe Pedido)."""


    # --- equipamentos (todas as rotas /api/equip...)
    @staticmethod
    def _exigir_gerir(u, k="equip"):
        if not pode_eq(u, k):
            raise ErroHTTP(403, {"equip": "Não tem permissão para gerir os equipamentos (cadastro, planos, fotos e anexos).",
                                 "tipos": "Não tem permissão para gerir os tipos de intervenção preventiva.",
                                 "mat": "Não tem permissão para gerir os materiais.",
                                 "un": "Não tem permissão para gerir as unidades de medida.",
                                 "int": "Não tem permissão para apagar intervenções concluídas."}[k])

    def _equip(self, m, url):
        partes = url.path.strip("/").split("/")[2:]  # o que vem depois de «api/equip»
        sub = partes[0] if partes else ""
        try:
            num = int(partes[1]) if len(partes) > 1 else None
        except ValueError:
            raise ErroHTTP(404, "Nao encontrado")
        acao = partes[2] if len(partes) > 2 else ""
        if m == "GET":
            u = self._modulo("equ")
            c = ligar()
            try:
                if sub == "":
                    return self._json(listar_equip(c, u))
                if sub == "versao":
                    return self._json({"versao": _eq_versao(c)})
                if sub in ("movimentos", "consumo", "compras", "movfich") or (sub == "materiais" and acao == "precos"):
                    if nivel_modulo(u, "eqmt") == "nada":
                        raise ErroHTTP(403, "Não tem permissão para aceder aos materiais.")
                    q = parse_qs(url.query)
                    if sub == "movfich" and num:
                        f = ficheiro_mov(c, num)
                        if not f:
                            return self._resp(404, b"Ficheiro nao encontrado")
                        mime = f["mime"] or mimetypes.guess_type(f["nome"])[0] or "application/octet-stream"
                        ver = mime == "application/pdf" or mime.startswith("image/") and "svg" not in mime
                        disp = "%s; filename*=UTF-8''%s" % ("inline" if ver else "attachment", quote(f["nome"]))
                        return self._resp(200, bytes(f["conteudo"]), mime, {"Content-Disposition": disp})
                    if sub == "materiais":
                        return self._json(precos_material(c, u, num))
                    if sub == "movimentos" and num:
                        return self._json({"ficheiros": listar_mov_ficheiros(c, num)})
                    if sub == "compras":
                        return self._json(relatorio_compras(c, u, q))
                    return self._json(listar_movimentos(c, u, q) if sub == "movimentos" else relatorio_consumo(c, u, q))
                if sub == "historico":
                    q = parse_qs(url.query)
                    tp = (q.get("t") or [""])[0]
                    try:
                        rid = int((q.get("id") or [""])[0])
                    except ValueError:
                        raise ErroHTTP(400, "Pedido inválido.")
                    if tp not in ("material", "equipamento"):
                        raise ErroHTTP(400, "Pedido inválido.")
                    if nivel_modulo(u, "eqmt" if tp == "material" else "eqeq") == "nada":
                        raise ErroHTTP(403, "Não tem permissão para ver este histórico.")
                    return self._json({"eventos": historico_eq(c, u, tp, rid)})
                if sub in ("relpipes", "relatorios", "reldados") and not rel_pode_ver(u, "maq"):
                    raise ErroHTTP(403, "Não tem permissão para aceder aos relatórios.")
                if sub == "relpipes":
                    return self._json({"pipelines": rel_pipelines(u)})
                if sub == "relatorios":
                    return self._json(rel_obter(c, num) if num else {"lista": rel_listar(c), "gerir": rel_pode_gerir(u, "maq")})
                if sub == "codigo":
                    return self._json(resolver_codigo(c, u, (parse_qs(url.query).get("c") or [""])[0]))
                if sub == "foto" and num:
                    r = c.execute("SELECT mime, conteudo FROM eq_fotos WHERE equipamento_id=?", (num,)).fetchone()
                    if not r:
                        return self._resp(404, b"Sem foto")
                    return self._resp(200, bytes(r["conteudo"]), r["mime"], {"Content-Security-Policy": "sandbox", "Cache-Control": "private, max-age=3600"})
                if sub == "intfoto" and num:
                    r = c.execute("SELECT mime, conteudo FROM eq_interv_fotos WHERE id=?", (num,)).fetchone()
                    if not r:
                        return self._resp(404, b"Sem foto")
                    return self._resp(200, bytes(r["conteudo"]), r["mime"], {"Content-Security-Policy": "sandbox", "Cache-Control": "private, max-age=86400"})
                if sub == "ficheiros" and num:
                    f = c.execute("SELECT nome, mime, conteudo FROM eq_ficheiros WHERE id=?", (num,)).fetchone()
                    if not f:
                        return self._resp(404, b"Ficheiro nao encontrado")
                    mime = f["mime"] or mimetypes.guess_type(f["nome"])[0] or "application/octet-stream"
                    ver = mime == "application/pdf" or mime.startswith("image/") and "svg" not in mime
                    disp = "%s; filename*=UTF-8''%s" % ("inline" if ver else "attachment", quote(f["nome"]))
                    return self._resp(200, bytes(f["conteudo"]), mime, {"Content-Disposition": disp})
            finally:
                c.close()
            raise ErroHTTP(404, "Nao encontrado")
        if m == "PUT" and sub == "cfg":   # os avisos: quem gere os equipamentos ou quem edita Administração › Alertas (basta ver o módulo)
            u = self._modulo("equ")
            if not pode_gerir_equip(u) and nivel_cfg(u, "alertas") != "editar":
                raise ErroHTTP(403, "Não tem permissão para alterar os avisos dos equipamentos.")
            c = ligar()
            try:
                return self._json(gravar_equip_cfg(c, u, self._json_corpo()))
            finally:
                c.close()
        # registar intervenções e anexar ficheiros exigem «Pode editar» em Execuções; os cadastros têm cada um o seu nível (ver pode_eq)
        u = self._modulo("equ", "editar" if (sub == "intervencoes" or (m == "POST" and sub == "ficheiros")) else "ver")
        c = ligar()
        try:
            if m == "POST":
                if sub == "intervencoes" and num and acao == "fotos":  # corpo = a imagem
                    q = parse_qs(url.query)
                    return self._json({"id": anexar_foto_interv(c, u, num, self._corpo(10 * 1024 * 1024), q.get("nome", [""])[0])})
                if sub == "intervencoes" and num is None:
                    return self._json({"id": iniciar_intervencao(c, u, self._json_corpo())})
                if sub == "movimentos" and num is None:
                    self._exigir_gerir(u, "mat")
                    return self._json(novo_movimento(c, u, self._json_corpo()))
                if sub == "movimentos" and num and acao == "estornar":
                    self._exigir_gerir(u, "mat")
                    return self._json(estornar_movimento(c, u, num, self._json_corpo()))
                if sub == "movimentos" and num and acao == "apagar":
                    self._exigir_gerir(u, "mat")
                    return self._json(apagar_movimento(c, u, num, self._json_corpo()))
                if sub == "contagem" and num is None:
                    self._exigir_gerir(u, "mat")
                    return self._json(contagem_inventario(c, u, self._json_corpo()))
                if sub == "movfich" and num is None:  # anexar a fatura/guia a um movimento (corpo = o ficheiro)
                    self._exigir_gerir(u, "mat")
                    q = parse_qs(url.query)
                    try:
                        mov = int(q["mov"][0])
                    except (KeyError, ValueError, IndexError):
                        raise ValueError("Movimento em falta.")
                    return self._json({"id": anexar_mov_ficheiro(c, u, mov, q.get("nome", ["ficheiro"])[0], q.get("tipo", [""])[0], self._corpo())})
                if sub == "materiais" and num and acao == "movimento":
                    self._exigir_gerir(u, "mat")
                    return self._json(mov_material(c, u, num, self._json_corpo()))
                if sub == "ficheiros" and num is None:  # anexar manual, certificado… (corpo = o ficheiro)
                    q = parse_qs(url.query)
                    try:
                        eid = int(q["equipamento"][0])
                    except (KeyError, ValueError, IndexError):
                        raise ValueError("Equipamento em falta.")
                    nome = os.path.basename(q.get("nome", ["ficheiro"])[0]) or "ficheiro"
                    dados = self._corpo()
                    with c:
                        eq = c.execute("SELECT * FROM equipamentos WHERE id=?", (eid,)).fetchone()
                        if not eq:
                            raise ErroHTTP(404, "Equipamento não encontrado.")
                        fid = c.execute("INSERT INTO eq_ficheiros(equipamento_id,nome,mime,tamanho,conteudo,criado_por) VALUES(?,?,?,?,?,?)",
                                        (eid, nome, q.get("tipo", [""])[0][:100], len(dados), dados, u["username"])).lastrowid
                        auditar(c, u["username"], "anexar", "equipamento", eid, _eq_ref(eq), nome)
                        _bump_equip(c)
                    return self._json({"id": fid})
                if sub == "reldados":
                    if not rel_pode_ver(u, "maq"):
                        raise ErroHTTP(403, "Não tem permissão para aceder aos relatórios.")
                    return self._json({"linhas": rel_dados(c, u, _txt(self._json_corpo().get("pipe")))})
                if sub == "relatorios" and num is None:
                    self._exigir_gerir_rel(u)
                    return self._json({"id": rel_gravar(c, u, None, self._json_corpo())})
                self._exigir_gerir(u, {"tipos": "tipos", "unidades": "un", "materiais": "mat", "grupos": "mat", "familias": "mat", "fornecedores": "mat"}.get(sub, "equip"))
                if sub == "equipamentos" and num is None:
                    return self._json({"id": criar_equip(c, u, self._json_corpo())})
                if sub == "tipos" and num is None:
                    return self._json({"id": criar_eq_tipo(c, u, self._json_corpo())})
                if sub == "unidades" and num is None:
                    return self._json({"id": criar_eq_unidade(c, u, self._json_corpo())})
                if sub == "fornecedores" and num is None:
                    return self._json({"id": criar_eq_fornecedor(c, u, self._json_corpo())})
                if sub == "grupos" and num is None:
                    return self._json({"id": criar_grupo(c, u, self._json_corpo())})
                if sub == "familias" and num is None:
                    return self._json({"id": criar_familia(c, u, self._json_corpo())})
                if sub == "materiais" and num is None:
                    d = self._json_corpo()
                    if d.get("lote"):  # edição em lote: {lote: true, ids: […], campos: {…}}
                        return self._json(editar_lote_materiais(c, u, d.get("ids"), d.get("campos")))
                    return self._json({"id": criar_eq_material(c, u, d)})
                if sub == "semear":
                    self._exigir_gerir(u, "tipos")
                    e, t, l = semear_equip(c, u)
                    return self._json({"equipamentos": e, "tipos": t, "linhas": l})
                if sub == "foto" and num:
                    gravar_foto_equip(c, u, num, self._corpo(5 * 1024 * 1024))
                    return self._json({"ok": True})
            elif m == "PUT":
                if sub == "intervencoes" and num and acao in ("pausar", "retomar"):
                    (pausar_intervencao if acao == "pausar" else retomar_intervencao)(c, u, num)
                    return self._json({"ok": True})
                if sub == "intervencoes" and num and acao == "concluir":
                    concluir_intervencao(c, u, num, self._json_corpo())
                    return self._json({"ok": True})
                if sub == "intervencoes" and num and not acao:
                    editar_intervencao(c, u, num, self._json_corpo())
                    return self._json({"ok": True})
                if sub == "habituais":
                    corpo = self._json_corpo()
                    self._exigir_gerir(u, "tipos" if corpo.get("tipoId") not in (None, "") else "equip")
                    gravar_habituais(c, u, corpo)
                    return self._json({"ok": True})
                if sub == "relatorios" and num:
                    self._exigir_gerir_rel(u)
                    rel_gravar(c, u, num, self._json_corpo())
                    return self._json({"ok": True})
                self._exigir_gerir(u, {"tipos": "tipos", "unidades": "un", "materiais": "mat", "grupos": "mat", "familias": "mat", "fornecedores": "mat"}.get(sub, "equip"))
                if sub == "equipamentos" and num and acao == "plano":
                    gravar_plano_equip(c, u, num, self._json_corpo().get("linhas"))
                    return self._json({"ok": True})
                if sub == "equipamentos" and num and not acao:
                    atualizar_equip(c, u, num, self._json_corpo())
                    return self._json({"ok": True})
                if sub == "tipos" and num:
                    atualizar_eq_tipo(c, u, num, self._json_corpo())
                    return self._json({"ok": True})
                if sub == "fornecedores" and num:
                    atualizar_eq_fornecedor(c, u, num, self._json_corpo())
                    return self._json({"ok": True})
                if sub == "unidades" and num:
                    atualizar_eq_unidade(c, u, num, self._json_corpo())
                    return self._json({"ok": True})
                if sub == "grupos" and num:
                    atualizar_grupo(c, u, num, self._json_corpo())
                    return self._json({"ok": True})
                if sub == "familias" and num:
                    atualizar_familia(c, u, num, self._json_corpo())
                    return self._json({"ok": True})
                if sub == "materiais" and num:
                    atualizar_eq_material(c, u, num, self._json_corpo())
                    return self._json({"ok": True})
            elif m == "DELETE":
                if sub == "intervencoes" and num and acao == "fotos":
                    try:
                        fid = int((parse_qs(url.query).get("f") or [""])[0])
                    except ValueError:
                        raise ErroHTTP(400, "Pedido inválido.")
                    apagar_foto_interv(c, u, num, fid)
                    return self._json({"ok": True})
                if sub == "intervencoes" and num:
                    apagar_intervencao(c, u, num)
                    return self._json({"ok": True})
                if sub == "relatorios" and num:
                    self._exigir_gerir_rel(u)
                    rel_apagar(c, u, num)
                    return self._json({"ok": True})
                if sub == "movfich" and num:
                    self._exigir_gerir(u, "mat")
                    apagar_mov_ficheiro(c, u, num)
                    return self._json({"ok": True})
                self._exigir_gerir(u, {"tipos": "tipos", "unidades": "un", "materiais": "mat", "grupos": "mat", "familias": "mat", "fornecedores": "mat"}.get(sub, "equip"))
                if sub == "equipamentos" and num:
                    apagar_equip(c, u, num)
                    return self._json({"ok": True})
                if sub == "tipos" and num:
                    apagar_eq_tipo(c, u, num)
                    return self._json({"ok": True})
                if sub == "fornecedores" and num:
                    apagar_eq_fornecedor(c, u, num)
                    return self._json({"ok": True})
                if sub == "unidades" and num:
                    apagar_eq_unidade(c, u, num)
                    return self._json({"ok": True})
                if sub == "grupos" and num:
                    apagar_grupo(c, u, num)
                    return self._json({"ok": True})
                if sub == "familias" and num:
                    apagar_familia(c, u, num)
                    return self._json({"ok": True})
                if sub == "materiais" and num:
                    apagar_eq_material(c, u, num)
                    return self._json({"ok": True})
                if sub == "foto" and num:
                    apagar_foto_equip(c, u, num)
                    return self._json({"ok": True})
                if sub == "ficheiros" and num:
                    with c:
                        f = c.execute("SELECT f.nome, f.equipamento_id, e.cod, e.descricao FROM eq_ficheiros f JOIN equipamentos e ON e.id=f.equipamento_id WHERE f.id=?", (num,)).fetchone()
                        if not f:
                            raise ErroHTTP(404, "Ficheiro não encontrado.")
                        _lixo_registo(c, "eq_ficheiro", c.execute("SELECT * FROM eq_ficheiros WHERE id=?", (num,)).fetchone(), "%s · %s" % (_eq_ref(f), f["nome"]), u["username"], {"pai": _eq_ref(f)})
                        c.execute("DELETE FROM eq_ficheiros WHERE id=?", (num,))
                        auditar(c, u["username"], "remover", "equipamento", f["equipamento_id"], _eq_ref(f), f["nome"])
                        _bump_equip(c)
                    return self._json({"ok": True})
        finally:
            c.close()
        raise ErroHTTP(404, "Nao encontrado")

    def _rotas_get_maquinas(self, p, url):
        if p == "/api/equip" or p.startswith("/api/equip/"):
            return self._equip("GET", url)
        return NAO_TRATADO

    def _rotas_put_maquinas(self, p, url):
        if p.startswith("/api/equip/"):
            return self._equip("PUT", urlparse(self.path))
        return NAO_TRATADO

    def _rotas_post_maquinas(self, p, url, u):
        if p.startswith("/api/equip/"):
            return self._equip("POST", url)
        return NAO_TRATADO

    def _rotas_delete_maquinas(self, p, url):
        if p.startswith("/api/equip/"):
            return self._equip("DELETE", urlparse(self.path))
        return NAO_TRATADO


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import nivel_cfg, nivel_modulo
from sgq.comum.saidas.relatorios import (rel_apagar,
    rel_dados,
    rel_gravar,
    rel_listar,
    rel_obter,
    rel_pipelines,
    rel_pode_gerir,
    rel_pode_ver,
    resolver_codigo)
from sgq.maquinas.configuracao import gravar_equip_cfg
from sgq.maquinas.consumo import gravar_habituais, relatorio_consumo
from sgq.maquinas.equipamentos import _eq_ref, apagar_equip, atualizar_equip, criar_equip, gravar_plano_equip, listar_equip
from sgq.maquinas.fornecedores import apagar_eq_fornecedor, atualizar_eq_fornecedor, criar_eq_fornecedor
from sgq.maquinas.grupos import apagar_familia, apagar_grupo, atualizar_familia, atualizar_grupo, criar_familia, criar_grupo
from sgq.maquinas.historico import historico_eq
from sgq.maquinas.intervencoes import (anexar_foto_interv,
    pausar_intervencao,
    retomar_intervencao,
    apagar_foto_equip,
    apagar_foto_interv,
    apagar_intervencao,
    concluir_intervencao,
    editar_intervencao,
    gravar_foto_equip,
    iniciar_intervencao)
from sgq.maquinas.compras import contagem_inventario, precos_material, relatorio_compras
from sgq.maquinas.movimentos import anexar_mov_ficheiro, apagar_mov_ficheiro, apagar_movimento, estornar_movimento, ficheiro_mov, listar_mov_ficheiros, novo_movimento
from sgq.maquinas.materiais import (apagar_eq_material,
    atualizar_eq_material,
    criar_eq_material,
    editar_lote_materiais,
    listar_movimentos,

    mov_material)
from sgq.maquinas.migracoes import semear_equip
from sgq.maquinas.permissoes import pode_eq, pode_gerir_equip
from sgq.maquinas.tipos_unidades import (apagar_eq_tipo,
    apagar_eq_unidade,
    atualizar_eq_tipo,
    atualizar_eq_unidade,
    criar_eq_tipo,
    criar_eq_unidade)
from sgq.maquinas.util import _bump_equip, _eq_versao
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.erros import ErroHTTP, NAO_TRATADO
from sgq.nucleo.util import _txt
from sgq.comum.registos.lixeira import _lixo_registo
