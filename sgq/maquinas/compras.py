"""Máquinas › Materiais: relatório de compras (por fornecedor, material ou linha), histórico de preços de um material e contagem de inventário em lote."""
import json


def _q(q, k):
    return (q.get(k) or [""])[0]


def relatorio_compras(c, u, q):
    """Compras de materiais no período (as estornadas não contam), agrupadas por fornecedor, material ou uma linha por compra.
    O valor de cada compra é quantidade × custo unitário que ficou registado no movimento (compras sem valor contam à parte)."""
    ag = _q(q, "agrupar") if _q(q, "agrupar") in ("fornecedor", "material", "linha") else "fornecedor"
    onde, par = ["tipo='compra'", "id NOT IN (SELECT estorno_de FROM eq_mov WHERE estorno_de IS NOT NULL)"], []
    if _q(q, "de"):
        onde.append("quando>=?"); par.append(_data_valida(_q(q, "de"), "0000-00-00") + " 00:00:00")
    if _q(q, "ate"):
        onde.append("quando<=?"); par.append(_data_valida(_q(q, "ate"), "9999-12-31") + " 23:59:59")
    if _q(q, "forn").isdigit():
        onde.append("fornecedor_id=?"); par.append(int(_q(q, "forn")))
    if _q(q, "mat").isdigit():
        onde.append("material_id=?"); par.append(int(_q(q, "mat")))
    rows = c.execute("SELECT * FROM eq_mov WHERE " + " AND ".join(onde) + " ORDER BY quando, id", par).fetchall()
    grupos, total, semvalor = {}, 0.0, 0
    linhas = []
    for r in rows:
        valor = round(float(r["qtd"]) * float(r["custo"] or 0), 2)
        total += valor
        semvalor += 0 if valor > 0 else 1
        if ag == "linha":
            linhas.append({"id": r["id"], "nome": r["material"], "forn": r["fornecedor"] or "", "doc": r["documento"] or "", "quando": r["quando"], "q": r["qtd"], "un": r["unidade"],
                           "custo": r["custo"] or 0, "valor": valor, "n": 1})
            continue
        chave = (r["fornecedor"] or "(sem fornecedor)") if ag == "fornecedor" else r["material"]
        g = grupos.setdefault(chave, {"nome": chave, "n": 0, "valor": 0.0, "q": 0.0, "qv": 0.0, "un": r["unidade"], "ult": "", "ultimo": 0, "semvalor": 0, "mats": set(), "forns": set()})
        g["n"] += 1
        g["valor"] += valor
        g["q"] += float(r["qtd"])
        if valor > 0:
            g["qv"] += float(r["qtd"])
            g["ultimo"] = r["custo"]
        else:
            g["semvalor"] += 1
        g["ult"] = r["quando"]
        g["mats"].add(r["material"])
        g["forns"].add(r["fornecedor"] or "")
    if ag != "linha":
        for g in grupos.values():
            g["valor"] = round(g["valor"], 2)
            g["medio"] = round(g["valor"] / g["qv"], 4) if g["qv"] else 0
            g["nmat"], g["nforn"] = len(g.pop("mats")), len(g.pop("forns"))
            g["q"] = round(g["q"], 3)
        linhas = sorted(grupos.values(), key=lambda g: -g["valor"])
    return {"agrupar": ag, "linhas": linhas, "valorTotal": round(total, 2), "n": len(rows), "semValor": semvalor}


def precos_material(c, u, mid):
    """Evolução do preço de um material: cada compra/entrada com valor (as estornadas não contam), com a variação face à anterior."""
    m = c.execute("SELECT nome, custo, unidade_id FROM eq_materiais WHERE id=?", (mid,)).fetchone()
    if not m:
        raise ErroHTTP(404, "Material não encontrado.")
    out, ant = [], None
    for r in c.execute("SELECT * FROM eq_mov WHERE material_id=? AND tipo IN ('compra','entrada') AND custo>0 AND id NOT IN (SELECT estorno_de FROM eq_mov WHERE estorno_de IS NOT NULL) "
                       "ORDER BY quando, id", (mid,)):
        out.append({"id": r["id"], "quando": r["quando"], "tipo": r["tipo"], "forn": r["fornecedor"] or "", "doc": r["documento"] or "", "custo": r["custo"], "q": r["qtd"], "un": r["unidade"],
                    "var": round((r["custo"] - ant) / ant * 100, 1) if ant else None})
        ant = r["custo"]
    precos = [x["custo"] for x in out]
    return {"material": m["nome"], "atual": m["custo"] or 0, "linhas": out,
            "min": min(precos) if precos else 0, "max": max(precos) if precos else 0, "medio": round(sum(precos) / len(precos), 4) if precos else 0}


def contagem_inventario(c, u, d):
    """Aplica uma contagem de inventário: para cada material, a quantidade contada (na unidade-base) vira um ajuste (movimento «Contagem de inventário»)
    se for diferente do stock. Tudo ou nada: se algum item for inválido, nada é alterado."""
    if not pode_ajustar_stock(u):
        raise ErroHTTP(403, "Não tem permissão para ajustar o stock (peça a opção «ajustar o stock dos materiais»).")
    itens = d.get("itens")
    if not isinstance(itens, list) or not itens:
        raise ValueError("Não há quantidades contadas para aplicar.")
    if len(itens) > 3000:
        raise ValueError("Demasiados materiais de uma vez (máximo 3000).")
    obs = " ".join(_txt(d.get("obs")).split())[:200]
    motivo = "Contagem de inventário" + (" — " + obs if obs else "")
    plano, vistos = [], set()
    with c:
        for it in itens:
            try:
                mid, qc = int(it.get("mid")), round(float(it.get("q")), 3)
            except (TypeError, ValueError, AttributeError):
                raise ValueError("Há uma linha de contagem inválida.")
            if mid in vistos:
                raise ValueError("Material repetido na contagem.")
            vistos.add(mid)
            m = c.execute("SELECT id, nome, quantidade, ativo FROM eq_materiais WHERE id=?", (mid,)).fetchone()
            if not m:
                raise ValueError("Um dos materiais já não existe.")
            if not m["ativo"]:
                raise ValueError("O material «%s» está inativo." % m["nome"])
            if not 0 <= qc < 1e9:
                raise ValueError("Quantidade inválida em «%s» (tem de ser zero ou mais)." % m["nome"])
            dif = round(qc - float(m["quantidade"] or 0), 3)
            plano.append((m, dif))
        n = 0
        for m, dif in plano:
            if abs(dif) < 0.0005:
                continue
            _mov(c, m["id"], "ajuste", dif, motivo, u["username"])
            c.execute("UPDATE eq_materiais SET alterado_por=?, alterado_em=? WHERE id=?", (u["username"], agora(), m["id"]))
            n += 1
        auditar(c, u["username"], "alterar", "eq_material", None, "Contagem de inventário", json.dumps({"materiais": len(plano), "ajustados": n, "obs": obs}, ensure_ascii=False))
        _bump_equip(c)
    return {"ajustados": n, "semDiferenca": len(plano) - n}


from sgq.comum.registos.revisao import _data_valida
from sgq.maquinas.materiais import _mov
from sgq.maquinas.permissoes import pode_ajustar_stock
from sgq.maquinas.util import _bump_equip
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
