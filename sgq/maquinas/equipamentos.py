"""Equipamentos: listar, criar, editar, apagar e planos de intervenção preventiva."""

import json
from sgq.nucleo import bd


def _json_lista(txt):
    try:
        v = json.loads(txt or "[]")
        return v if isinstance(v, list) else []
    except ValueError:
        return []


def _lista_materiais(c):
    conv = {}
    for r in c.execute("SELECT material_id, unidade_id, fator FROM eq_mat_conv ORDER BY id"):
        conv.setdefault(r["material_id"], []).append({"unId": r["unidade_id"], "fator": r["fator"]})
    return [{"id": r["id"], "nome": r["nome"], "unId": r["unidade_id"], "qtd": r["quantidade"], "ativo": bool(r["ativo"]), "obs": r["obs"] or "",
             "codigo": r["codigo"] or "", "fornecedor": r["fornecedor"] or "", "fornecedorId": r["fornecedor_id"], "local": r["localizacao"] or "", "grupo": r["grupo"] or "", "familia": r["familia"] or "",
             "custo": r["custo"] or 0,
             "conv": conv.get(r["id"], []), "criadoPor": r["criado_por"] or "", "criadoEm": r["criado_em"] or "", "altPor": r["alterado_por"] or "", "altEm": r["alterado_em"] or ""}
            for r in c.execute("SELECT * FROM eq_materiais ORDER BY lower(nome)")]


def _lista_habituais(c):
    return [{"id": r["id"], "eq": r["equipamento_id"], "tp": r["tipo_id"], "mid": r["material_id"], "q": r["qtd"], "uid": r["unidade_id"]}
            for r in c.execute("SELECT * FROM eq_mat_hab ORDER BY id")]


def listar_equip(c, u):
    uso = {r[0]: r[1] for r in c.execute("SELECT tipo_id, COUNT(*) FROM eq_plano GROUP BY tipo_id")}
    tipos = [{"id": r["id"], "t": r["texto"], "ativo": bool(r["ativo"]), "uso": uso.get(r["id"], 0)}
             for r in c.execute("SELECT * FROM eq_tipos ORDER BY lower(texto)")]
    planos = {}
    for r in c.execute("SELECT * FROM eq_plano ORDER BY id"):
        planos.setdefault(r["equipamento_id"], []).append({"id": r["id"], "tipoId": r["tipo_id"], "n": r["n"], "u": r["u"], "d": r["ultima"] or ""})
    hists = {}
    for h in c.execute("SELECT * FROM eq_verif_hist ORDER BY id DESC"):
        hists.setdefault(h["equipamento_id"], []).append({"id": h["id"], "tipoId": h["tipo_id"], "t": h["texto"], "d": h["data"] or "", "nova": h["nova"] or "",
                                                           "o": h["origem"] or "", "por": h["por"] or "", "em": h["em"] or ""})
    fotos = {r[0]: r[1] or "x" for r in c.execute("SELECT equipamento_id, atualizado_em FROM eq_fotos")}
    ficheiros = {}
    for f in c.execute("SELECT id, equipamento_id, nome, tamanho, criado_por, criado_em FROM eq_ficheiros ORDER BY id"):
        ficheiros.setdefault(f["equipamento_id"], []).append(
            {"id": f["id"], "name": f["nome"], "size": f["tamanho"], "url": "/api/equip/ficheiros/%d" % f["id"],
             "por": f["criado_por"] or "", "em": f["criado_em"] or ""})
    equips = [{"id": r["id"], "cod": r["cod"], "desc": r["descricao"], "marca": r["marca"], "serie": r["serie"], "local": r["localizacao"],
               "obs": r["obs"], "areaId": r["setor_id"], "area": r["anome"] or "", "grupo": r["grupo"] or "", "familia": r["familia"] or "", "respId": r["responsavel_id"], "resp": r["pnome"] or "",
               "ativo": bool(r["ativo"]), "foto": fotos.get(r["id"], ""), "plano": planos.get(r["id"], []), "hist": hists.get(r["id"], []), "files": ficheiros.get(r["id"], []),
               "criadoPor": r["criado_por"] or "", "criadoEm": r["criado_em"] or "", "altPor": r["alterado_por"] or "", "altEm": r["alterado_em"] or ""}
              for r in c.execute("SELECT e.*, a.nome AS anome, p.nome AS pnome FROM equipamentos e "
                                 "LEFT JOIN setores a ON a.id=e.setor_id LEFT JOIN pessoas p ON p.id=e.responsavel_id ORDER BY lower(e.cod)")]
    eds = {}
    for r in c.execute("SELECT interv_id, por, em, mudancas FROM eq_interv_edicoes ORDER BY id"):
        eds.setdefault(r["interv_id"], []).append({"por": r["por"], "em": r["em"], "m": _json_lista(r["mudancas"])})
    fts = {}
    for r in c.execute("SELECT id, interv_id, nome, por, em FROM eq_interv_fotos ORDER BY id"):
        fts.setdefault(r["interv_id"], []).append({"id": r["id"], "nome": r["nome"], "por": r["por"] or "", "em": r["em"] or ""})
    ints = [{"id": r["id"], "eq": r["equipamento_id"], "x": bool(r["extra"]), "tp": r["tipo_extra"] or "", "desc": r["descricao"] or "",
             "quem": r["quem"], "util": r["utilizador"] or "", "t0": r["inicio"], "t1": r["fim"] or "", "dia": r["dia"], "ed": r["data_exec"] or r["dia"],
             "secs": r["segundos"] or 0, "pz": r["pausado_desde"] or "", "ps": r["pausa_seg"] or 0, "obs": r["obs"] or "", "nm": bool(r["sem_materiais"]), "mt": _json_lista(r["materiais"]),
             "it": _json_lista(r["itens"]), "por": r["concluido_por"] or "", "eds": eds.get(r["id"], []), "fotos": fts.get(r["id"], [])}
            for r in c.execute("SELECT * FROM eq_intervencoes ORDER BY id")
            if r["fim"] or _ve_interv_aberta(u, r)]  # uma intervenção em aberto só é vista por quem a iniciou e pelos administradores
    return {"versao": _eq_versao(c), "agora": agora(), "tipos": tipos, "equipamentos": equips, "intervencoes": ints, "cfg": ler_equip_cfg(c), "executantes": _executantes(c),
            "unidades": [{"id": r["id"], "nome": r["nome"], "sigla": r["sigla"], "ativo": bool(r["ativo"]), "uso": r["uso"]} for r in c.execute(
                "SELECT x.*, (SELECT COUNT(*) FROM eq_materiais m WHERE m.unidade_id=x.id) + (SELECT COUNT(*) FROM eq_mat_conv v WHERE v.unidade_id=x.id) AS uso "
                "FROM eq_unidades x ORDER BY lower(x.nome)")],
            "fornecedores": lista_fornecedores(c), "materiais": _lista_materiais(c), "grupos": lista_grupos(c), "habituais": _lista_habituais(c),
            "gerir": pode_gerir_equip(u), "perm": {k: pode_eq(u, k) for k in ("equip", "tipos", "mat", "un", "int")}, "vcad": {k: nivel_modulo(u, m) != "nada" for k, m in EQ_CAD_MODS.items()}, "editar": nivel_modulo(u, "equ") == "editar", "nome": u.get("nome") or u["username"],
            "limiteFicheiro": MAX_FICHEIRO}


def _eq_ref(r):
    return ("%s · %s" % (r["cod"], r["descricao"])) if r["descricao"] else r["cod"]


def _eq_pessoa(c, v, nome="O responsável"):
    if v in (None, "", 0):
        return None
    try:
        pid = int(v)
    except (TypeError, ValueError):
        raise ValueError("%s: pessoa inválida." % nome)
    r = c.execute("SELECT id FROM pessoas WHERE id=?", (pid,)).fetchone()
    if not r:
        raise ValueError("%s: pessoa não encontrada." % nome)
    return pid


def _eq_area(c, v):
    if v in (None, "", 0):
        return None
    try:
        aid = int(v)
    except (TypeError, ValueError):
        raise ValueError("Setor inválido.")
    if not c.execute("SELECT id FROM setores WHERE id=?", (aid,)).fetchone():
        raise ValueError("Setor não encontrado.")
    return aid


def _dados_equip(c, d):
    def tx(k, n, nome):
        v = " ".join(_txt(d.get(k)).split())
        if len(v) > n:
            raise ValueError("%s: no máximo %d caracteres." % (nome, n))
        return v
    cod = tx("cod", 40, "Código")
    if not cod:
        raise ValueError("Indique o código do equipamento.")
    obs = _txt(d.get("obs")).strip()
    if len(obs) > 1000:
        raise ValueError("Observações: no máximo 1000 caracteres.")
    desc = tx("desc", 150, "Nome")
    if not desc:
        raise ValueError("Indique o nome do equipamento.")
    return {"cod": cod, "descricao": desc, "marca": tx("marca", 80, "Marca"), "serie": tx("serie", 80, "N.º de série"),
            "localizacao": tx("local", 100, "Localização"), "obs": obs, "setor_id": _eq_area(c, d.get("areaId")),
            "responsavel_id": _eq_pessoa(c, d.get("respId")), "ativo": 1 if d.get("ativo", True) else 0,
            "grupo": "", "familia": ""}


def _eq_mostrar(c, dd):
    """Valores legíveis (rótulo → texto) de um equipamento, para a Auditoria."""
    area = c.execute("SELECT nome FROM setores WHERE id=?", (dd["setor_id"],)).fetchone() if dd["setor_id"] else None
    resp = c.execute("SELECT nome FROM pessoas WHERE id=?", (dd["responsavel_id"],)).fetchone() if dd["responsavel_id"] else None
    return {"cod": dd["cod"], "descricao": dd["descricao"], "marca": dd["marca"], "serie": dd["serie"], "localizacao": dd["localizacao"],
            "obs": dd["obs"], "area": area[0] if area else "", "responsavel": resp[0] if resp else "", "ativo": "Ativo" if dd["ativo"] else "Inativo",
            "grupo": dd.get("grupo", ""), "familia": dd.get("familia", "")}


def criar_equip(c, u, d):
    dd = _dados_equip(c, d)
    dd["grupo"], dd["familia"] = "", ""  # a família/grupo dos equipamentos deixou de existir
    try:
        with c:
            eid = c.execute("INSERT INTO equipamentos(cod,descricao,marca,serie,localizacao,obs,setor_id,responsavel_id,ativo,grupo,familia,criado_por,criado_em) "
                            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", (dd["cod"], dd["descricao"], dd["marca"], dd["serie"], dd["localizacao"], dd["obs"],
                                                                  dd["setor_id"], dd["responsavel_id"], dd["ativo"], dd["grupo"], dd["familia"], u["username"], agora())).lastrowid
            m = _eq_mostrar(c, dd)
            auditar(c, u["username"], "criar", "equipamento", eid, _eq_ref(dd),
                    _campos_txt(*[(EQ_ROT[k], m[k]) for k in ("cod", "descricao", "marca", "serie", "localizacao", "area", "responsavel", "grupo", "familia")]))
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe um equipamento com esse código.")
    return eid


def atualizar_equip(c, u, eid, d):
    dd = _dados_equip(c, d)
    try:
        with c:
            old = c.execute("SELECT * FROM equipamentos WHERE id=?", (eid,)).fetchone()
            if not old:
                raise ErroHTTP(404, "Equipamento não encontrado.")
            dd["grupo"], dd["familia"] = old["grupo"] or "", old["familia"] or ""  # já não se edita: o que estava fica guardado, sem uso
            antes = _eq_mostrar(c, {"cod": old["cod"], "descricao": old["descricao"], "marca": old["marca"], "serie": old["serie"], "localizacao": old["localizacao"],
                                    "obs": old["obs"], "setor_id": old["setor_id"], "responsavel_id": old["responsavel_id"], "ativo": old["ativo"],
                                    "grupo": old["grupo"] or "", "familia": old["familia"] or ""})
            depois = _eq_mostrar(c, dd)
            difs = {EQ_ROT[k]: [antes[k], depois[k]] for k in EQ_ROT if antes[k] != depois[k]}
            if not difs:
                return
            c.execute("UPDATE equipamentos SET cod=?,descricao=?,marca=?,serie=?,localizacao=?,obs=?,setor_id=?,responsavel_id=?,ativo=?,grupo=?,familia=?,alterado_por=?,alterado_em=? WHERE id=?",
                      (dd["cod"], dd["descricao"], dd["marca"], dd["serie"], dd["localizacao"], dd["obs"], dd["setor_id"], dd["responsavel_id"], dd["ativo"],
                       dd["grupo"], dd["familia"], u["username"], agora(), eid))
            auditar(c, u["username"], "alterar", "equipamento", eid, _eq_ref(dd), json.dumps(difs, ensure_ascii=False))
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe um equipamento com esse código.")


def _hist_verif(c, eid, tid, texto, antiga, nova, origem, quem):
    """Guarda no histórico a data da última intervenção preventiva que vai ser substituída."""
    if antiga and antiga != nova:
        c.execute("INSERT INTO eq_verif_hist(equipamento_id,tipo_id,texto,data,nova,origem,por,em) VALUES(?,?,?,?,?,?,?,?)",
                  (eid, tid, texto, antiga, nova or None, origem, quem, agora()))


def apagar_equip(c, u, eid):
    with c:
        old = c.execute("SELECT * FROM equipamentos WHERE id=?", (eid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Equipamento não encontrado.")
        n = c.execute("SELECT COUNT(*) FROM eq_intervencoes WHERE equipamento_id=?", (eid,)).fetchone()[0]
        proteger(c, "O equipamento «%s» já foi usado: tem %d intervenção(ões) registada(s)." % (old["cod"], n), n)  # com a proteção levantada, as intervenções saem com ele
        linhas = c.execute("SELECT COUNT(*) FROM eq_plano WHERE equipamento_id=?", (eid,)).fetchone()[0]
        nf = c.execute("SELECT COUNT(*) FROM eq_ficheiros WHERE equipamento_id=?", (eid,)).fetchone()[0]
        _lixo_equip(c, eid, old, u["username"])  # fica na Reciclagem: dá para restaurar com plano, foto e ficheiros
        for t in ("eq_plano", "eq_verif_hist", "eq_fotos", "eq_ficheiros", "eq_mat_hab"):
            c.execute("DELETE FROM %s WHERE equipamento_id=?" % t, (eid,))
        c.execute("DELETE FROM equipamentos WHERE id=?", (eid,))
        auditar(c, u["username"], "eliminar", "equipamento", eid, _eq_ref(old),
                _campos_txt(("Código", old["cod"]), ("Descrição", old["descricao"]), ("Marca", old["marca"]), ("N.º de série", old["serie"]),
                            ("Intervenções preventivas no plano", linhas or ""), ("Ficheiros", nf or ""),
                            ("Intervenções apagadas junto (proteção levantada pelo suporte)", n or "")))
        _bump_equip(c)


def gravar_plano_equip(c, u, eid, linhas):
    if not isinstance(linhas, list) or len(linhas) > 300:
        raise ValueError("Plano inválido.")
    novas = {}
    for l in linhas:
        if not isinstance(l, dict):
            raise ValueError("Plano inválido.")
        try:
            tid, n = int(l.get("tipoId")), int(l.get("n"))
        except (TypeError, ValueError):
            raise ValueError("Cada intervenção preventiva precisa de uma periodicidade (número inteiro).")
        if tid in novas:
            raise ValueError("A mesma intervenção preventiva aparece duas vezes no plano.")
        if not 1 <= n <= 999:
            raise ValueError("A periodicidade tem de estar entre 1 e 999.")
        un = _txt(l.get("u"))
        if un not in EQ_UNID:
            raise ValueError("Unidade de periodicidade inválida.")
        novas[tid] = (n, un, _eq_data(l.get("d"), "Data da última intervenção"))
    with c:
        eq = c.execute("SELECT * FROM equipamentos WHERE id=?", (eid,)).fetchone()
        if not eq:
            raise ErroHTTP(404, "Equipamento não encontrado.")
        tipos = {r["id"]: r for r in c.execute("SELECT id, texto, ativo FROM eq_tipos")}
        antigas = {r["tipo_id"]: r for r in c.execute("SELECT * FROM eq_plano WHERE equipamento_id=?", (eid,))}
        for tid in novas:
            if tid not in tipos:
                raise ValueError("Há uma intervenção preventiva que já não existe no catálogo.")
            if tid not in antigas and not tipos[tid]["ativo"]:
                raise ValueError("A intervenção preventiva «%s» está inativa e não pode ser acrescentada." % tipos[tid]["texto"])
        txt = lambda n, un, dd: "%d %s%s" % (n, EQ_UNID[un], (", última " + _fmt_data(dd)) if dd else "")
        difs = {}
        for tid, r in antigas.items():
            if tid not in novas:
                c.execute("DELETE FROM eq_plano WHERE id=?", (r["id"],))
                difs["Plano · " + tipos[tid]["texto"]] = [txt(r["n"], r["u"], r["ultima"]), "(retirada do plano)"]
        for tid, (n, un, dd) in novas.items():
            r = antigas.get(tid)
            if not r:
                c.execute("INSERT INTO eq_plano(equipamento_id,tipo_id,n,u,ultima) VALUES(?,?,?,?,?)", (eid, tid, n, un, dd))
                difs["Plano · " + tipos[tid]["texto"]] = ["(não estava no plano)", txt(n, un, dd)]
            elif (r["n"], r["u"], r["ultima"] or None) != (n, un, dd):
                _hist_verif(c, eid, tid, tipos[tid]["texto"], r["ultima"], dd, "manual", u["username"])
                c.execute("UPDATE eq_plano SET n=?, u=?, ultima=? WHERE id=?", (n, un, dd, r["id"]))
                difs["Plano · " + tipos[tid]["texto"]] = [txt(r["n"], r["u"], r["ultima"]), txt(n, un, dd)]
        if not difs:
            return
        c.execute("UPDATE equipamentos SET alterado_por=?, alterado_em=? WHERE id=?", (u["username"], agora(), eid))
        auditar(c, u["username"], "alterar", "equipamento", eid, _eq_ref(eq), json.dumps(difs, ensure_ascii=False))
        _bump_equip(c)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.registos.lixeira import _lixo_equip
from sgq.comum.acesso.permissoes import EQ_CAD_MODS, nivel_modulo
from sgq.documental.estado import _campos_txt
from sgq.maquinas.configuracao import _executantes, ler_equip_cfg
from sgq.maquinas.constantes import EQ_ROT, EQ_UNID
from sgq.maquinas.intervencoes import _ve_interv_aberta
from sgq.maquinas.permissoes import pode_eq, pode_gerir_equip
from sgq.maquinas.fornecedores import lista_fornecedores
from sgq.maquinas.uso import proteger
from sgq.maquinas.util import _bump_equip, _eq_data, _eq_versao, _fmt_data
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.constantes import MAX_FICHEIRO
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
from sgq.maquinas.grupos import lista_grupos
