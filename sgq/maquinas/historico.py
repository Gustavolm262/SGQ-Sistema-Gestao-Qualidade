"""Linha do tempo (histórico) de materiais e equipamentos."""

import json


def _difs_json(txt):
    """O detalhe da auditoria: {campo: [antes, depois]} (alterações) ou texto livre. Devolve (lista de [campo, antes, depois], texto)."""
    try:
        d = json.loads(txt or "")
        if isinstance(d, dict) and d and all(isinstance(v, list) and len(v) == 2 for v in d.values()):
            return [[str(k), "" if v[0] is None else str(v[0]), "" if v[1] is None else str(v[1])] for k, v in d.items()], ""
    except ValueError:
        pass
    return [], (txt or "")[:400]


_AC_HIST = {"criar": "Criou o registo", "alterar": "Alterou", "eliminar": "Apagou", "remover": "Removeu ficheiro", "anexar": "Anexou ficheiro",
            "restaurar": "Restaurou", "versao": "Nova versão de ficheiro"}


def historico_eq(c, u, tipo, rid, limite=300):
    """Linha do tempo de um material ou de um equipamento: alterações do cadastro (auditoria) + movimentos de stock / intervenções."""
    ev = []
    ent = "eq_material" if tipo == "material" else "equipamento"
    for r in c.execute("SELECT * FROM auditoria WHERE entidade=? AND entidade_id=? ORDER BY id DESC LIMIT ?", (ent, str(rid), limite)):
        difs, txt = _difs_json(r["detalhe"])
        ev.append({"q": r["quando"], "k": "alt", "t": _AC_HIST.get(r["acao"], r["acao"]), "por": r["utilizador"] or "", "difs": difs, "txt": txt})
    if tipo == "material":
        for r in c.execute("SELECT * FROM eq_mov WHERE material_id=? ORDER BY id DESC LIMIT ?", (rid, limite)):
            nome = {"entrada": "Entrada", "compra": "Compra", "ajuste": "Ajuste", "saida": "Saída", "saida_man": "Saída", "estorno": "Estorno", "estorno_man": "Estorno"}.get(r["tipo"], r["tipo"])
            txt = " · ".join(x for x in ((r["motivo"] or ""), ("em " + r["equipamento"]) if r["equipamento"] else "", r["fornecedor"] or "", ("doc. " + r["documento"]) if r["documento"] else "") if x)
            ev.append({"q": r["quando"], "k": "mov", "t": "%s %+g %s" % (nome, r["qtd"], r["unidade"] or ""), "por": r["utilizador"] or "", "difs": [],
                       "txt": txt + ((" · stock: %g" % r["saldo"]) if r["saldo"] is not None else "")})
    else:
        for r in c.execute("SELECT * FROM eq_intervencoes WHERE equipamento_id=? ORDER BY id DESC LIMIT ?", (rid, limite)):
            nome = r["tipo_extra"] if r["extra"] else "Intervenção preventiva"
            seg = int(r["segundos"] or 0)
            dur = (" · %dh%02d" % (seg // 3600, seg % 3600 // 60)) if seg else ""
            txt = " · ".join(x for x in ((r["descricao"] or ""), (r["obs"] or "")) if x)
            ev.append({"q": r["fim"] or r["inicio"] or r["dia"], "k": "int", "t": "%s%s%s" % (nome or "Intervenção", "" if r["fim"] else " (em curso)", dur),
                       "por": r["concluido_por"] or r["utilizador"] or r["quem"] or "", "difs": [], "txt": txt[:400]})
    ev.sort(key=lambda x: x["q"] or "", reverse=True)
    return ev[:limite]
