"""Relatório de consumo e materiais habituais por tipo/equipamento."""

import json


def relatorio_consumo(c, u, q):
    """Consumo de materiais (saídas das intervenções menos os estornos) no período, agrupado por material, equipamento, grupo ou família."""
    g = lambda k: (q.get(k) or [""])[0]
    de, ate = _data_valida(g("de"), "0000-00-00"), _data_valida(g("ate"), "9999-12-31")
    agrupar = g("agrupar") if g("agrupar") in ("material", "equipamento", "grupo", "familia") else "material"
    mats = {r["id"]: r for r in c.execute("SELECT id, codigo, grupo, familia FROM eq_materiais")}
    acum = {}
    tot_q = tot_c = 0.0
    for r in c.execute("SELECT * FROM eq_mov WHERE tipo IN ('saida','estorno') AND quando>=? AND quando<=? ORDER BY id", (de + " 00:00:00", ate + " 23:59:59")):
        m = mats.get(r["material_id"])
        grupo, fam = (m["grupo"] if m else "") or "", (m["familia"] if m else "") or ""
        if g("grupo") and grupo != g("grupo"):
            continue
        if g("familia") and fam != g("familia"):
            continue
        if g("mat").isdigit() and r["material_id"] != int(g("mat")):
            continue
        if g("eq").isdigit() and r["equipamento_id"] != int(g("eq")):
            continue
        qb, cu = -float(r["qtd"]), -float(r["qtd"]) * float(r["custo"] or 0)
        chave = {"material": (r["material_id"] or 0, r["material"]), "equipamento": (r["equipamento_id"] or 0, r["equipamento"] or "(sem equipamento)"),
                 "grupo": (0, grupo or "(sem família)"), "familia": (0, ((grupo + " › " + fam) if fam else (grupo or "(sem família)")))}[agrupar]
        a = acum.setdefault(chave, {"q": 0.0, "custo": 0.0, "un": r["unidade"], "mov": 0, "grupo": grupo, "familia": fam, "codigo": (m["codigo"] if m else "") or ""})
        a["q"] += qb
        a["custo"] += cu
        a["mov"] += 1
        tot_q += qb
        tot_c += cu
    linhas = [{"id": k[0], "nome": k[1], "q": round(a["q"], 3), "custo": round(a["custo"], 2), "un": a["un"] if agrupar == "material" else "", "mov": a["mov"],
               "grupo": a["grupo"] if agrupar == "material" else "", "familia": a["familia"] if agrupar == "material" else "", "codigo": a["codigo"] if agrupar == "material" else ""}
              for k, a in acum.items() if abs(a["q"]) > 1e-9 or abs(a["custo"]) > 1e-9]
    linhas.sort(key=lambda x: (-x["custo"], -x["q"], x["nome"].lower()))
    return {"agrupar": agrupar, "de": g("de"), "ate": g("ate"), "linhas": linhas, "custoTotal": round(tot_c, 2)}


def gravar_habituais(c, u, d):
    """Materiais habituais de uma intervenção preventiva (tipoId) ou de um equipamento (equipamentoId): substitui a lista."""
    tid, eid = d.get("tipoId"), d.get("equipamentoId")
    if (tid in (None, "")) == (eid in (None, "")):
        raise ValueError("Indique a intervenção preventiva ou o equipamento.")
    col, alvo = ("tipo_id", int(tid)) if tid not in (None, "") else ("equipamento_id", int(eid))
    linhas = d.get("linhas") if isinstance(d.get("linhas"), list) else []
    if len(linhas) > 40:
        raise ValueError("No máximo 40 materiais habituais.")
    novas, vistos = [], set()
    with c:
        if col == "tipo_id":
            r = c.execute("SELECT texto FROM eq_tipos WHERE id=?", (alvo,)).fetchone()
            ref = ("Intervenção preventiva", r["texto"]) if r else None
        else:
            r = c.execute("SELECT * FROM equipamentos WHERE id=?", (alvo,)).fetchone()
            ref = ("Equipamento", _eq_ref(r)) if r else None
        if not ref:
            raise ErroHTTP(404, "Não encontrado.")
        for x in linhas:
            try:
                mid, uid, q = int(x.get("mid")), int(x.get("uid")), _num_pos(x.get("q"))
            except (TypeError, ValueError, AttributeError):
                raise ValueError("Material habitual inválido.")
            m = c.execute("SELECT nome, unidade_id FROM eq_materiais WHERE id=?", (mid,)).fetchone()
            if not m or not 0 < q < 1e9:
                raise ValueError("Material habitual inválido: escolha o material e uma quantidade maior que zero.")
            if uid != m["unidade_id"] and not c.execute("SELECT 1 FROM eq_mat_conv WHERE material_id=? AND unidade_id=?", (mid, uid)).fetchone():
                raise ValueError("A unidade escolhida não existe para «%s»." % m["nome"])
            if (mid, uid) in vistos:
                raise ValueError("O material «%s» está repetido." % m["nome"])
            vistos.add((mid, uid))
            novas.append((mid, round(q, 3), uid, m["nome"]))
        antes = [r_["nome"] for r_ in c.execute("SELECT m.nome FROM eq_mat_hab h JOIN eq_materiais m ON m.id=h.material_id WHERE h.%s=? ORDER BY h.id" % col, (alvo,))]
        c.execute("DELETE FROM eq_mat_hab WHERE %s=?" % col, (alvo,))
        for mid, q, uid, _n in novas:
            c.execute("INSERT INTO eq_mat_hab(%s,material_id,qtd,unidade_id) VALUES(?,?,?,?)" % col, (alvo, mid, q, uid))
        depois = [n for *_a, n in novas]
        if antes != depois:
            auditar(c, u["username"], "alterar", "equipamento" if col == "equipamento_id" else "eq_tipo", alvo, ref[1],
                    json.dumps({"Materiais habituais": ["; ".join(antes), "; ".join(depois)]}, ensure_ascii=False))
        _bump_equip(c)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.registos.revisao import _data_valida
from sgq.maquinas.equipamentos import _eq_ref
from sgq.maquinas.intervencoes import _num_pos
from sgq.maquinas.util import _bump_equip
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
