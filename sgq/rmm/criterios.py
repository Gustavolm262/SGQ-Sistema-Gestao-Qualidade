"""RMM › tipos de RMM e critérios de aceitação (cada alteração a um critério cria uma versão nova)."""

import datetime

from sgq.nucleo.bd import ErroIntegridade
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora
from sgq.rmm.calculo import hoje
from sgq.rmm.reciclagem import guardar_criterio as guardar_criterio_rec, guardar_tipo as guardar_tipo_rec
from sgq.rmm.base import CATEGORIAS_TIPO, aud, data_iso, inteiro, num, txt


# ---------------------------------------------------------------- tipos
def guardar_tipo(c, u, d, tid=None):
    nome = txt(d.get("nome"))
    if not nome:
        raise ErroHTTP(400, "Indique o nome do tipo.")
    per = inteiro(d.get("periodicidade"), "periodicidade", 1, 240)  # campo já não está no ecrã; continua a ser aceite (importação de Excel)
    pad = inteiro(d.get("padrao_id"), "RMM padrão")
    if pad and not c.execute("SELECT 1 FROM rmm_equipamentos WHERE id=? AND e_padrao=1", (pad,)).fetchone():
        raise ErroHTTP(400, "O RMM escolhido não está marcado como padrão de referência.")
    cat = txt(d.get("categoria")) or "verificacao"
    if cat not in CATEGORIAS_TIPO:
        raise ErroHTTP(400, "Grupo de tipo inválido.")
    try:
        if tid:
            if not c.execute("SELECT 1 FROM rmm_tipos WHERE id=?", (tid,)).fetchone():
                raise ErroHTTP(404, "Tipo não encontrado.")
            antigo = c.execute("SELECT * FROM rmm_tipos WHERE id=?", (tid,)).fetchone()
            ins = txt(d.get("instrucao")) if "instrucao" in d else antigo["instrucao"]
            per = per if "periodicidade" in d else antigo["periodicidade"]
            pad = pad if "padrao_id" in d else antigo["padrao_id"]
            c.execute("UPDATE rmm_tipos SET nome=?, periodicidade=?, instrucao=?, categoria=?, padrao_id=? WHERE id=?", (nome, per, ins, cat, pad, tid))
            if pad != antigo["padrao_id"]:  # os RMM deste tipo que estavam sem padrão (ou com o padrão antigo do tipo) passam para o novo
                if pad:
                    c.execute("UPDATE rmm_equipamentos SET padrao_id=?, alterado_por=?, alterado_em=? WHERE tipo_id=? AND id<>? AND (padrao_id IS NULL OR padrao_id=?)",
                              (pad, u["username"], agora(), tid, pad, antigo["padrao_id"] or 0))
                elif antigo["padrao_id"]:
                    c.execute("UPDATE rmm_equipamentos SET padrao_id=NULL, alterado_por=?, alterado_em=? WHERE tipo_id=? AND padrao_id=?", (u["username"], agora(), tid, antigo["padrao_id"]))
            aud(c, u, "alterar", "rmm_tipo", tid, nome, {"padrao_id": [antigo["padrao_id"], pad]} if pad != antigo["padrao_id"] else None)
            return tid
        tid = c.execute("INSERT INTO rmm_tipos(nome,periodicidade,instrucao,categoria,padrao_id) VALUES(?,?,?,?,?)", (nome, per, txt(d.get("instrucao")), cat, pad)).lastrowid
        if pad:
            c.execute("UPDATE rmm_equipamentos SET padrao_id=?, alterado_por=?, alterado_em=? WHERE tipo_id=? AND id<>? AND padrao_id IS NULL", (pad, u["username"], agora(), tid, pad))
        aud(c, u, "criar", "rmm_tipo", tid, nome)
        return tid
    except ErroIntegridade:
        raise ErroHTTP(409, "Já existe um tipo com o nome «%s»." % nome)


def eliminar_tipo(c, u, tid):
    t = c.execute("SELECT id, nome FROM rmm_tipos WHERE id=?", (tid,)).fetchone()
    if not t:
        raise ErroHTTP(404, "Tipo não encontrado.")
    if c.execute("SELECT 1 FROM rmm_equipamentos WHERE tipo_id=?", (tid,)).fetchone():
        raise ErroHTTP(409, "Há RMMs deste tipo: mude-os de tipo antes de o apagar.")
    guardar_tipo_rec(c, t, u["username"])  # fica na Reciclagem
    c.execute("UPDATE rmm_criterios SET tipo_id=NULL WHERE tipo_id=?", (tid,))
    c.execute("DELETE FROM rmm_tipos WHERE id=?", (tid,))
    aud(c, u, "eliminar", "rmm_tipo", tid, t["nome"])


# ---------------------------------------------------------------- critérios (cada alteração cria uma versão nova)
def nova_versao_criterio(c, u, d, antigo):
    valor = num(d.get("valor"), "valor")
    if valor is None or valor <= 0:
        raise ErroHTTP(400, "Indique o valor do critério (maior que zero).")
    fonte = txt(d.get("fonte"))
    if not fonte:
        raise ErroHTTP(400, "Indique a fonte do critério (norma, cláusula ou procedimento).")
    regra = txt(d.get("regra")) or "conservadora"
    if regra not in ("conservadora", "simples"):
        raise ErroHTTP(400, "Regra de decisão inválida.")
    desde = data_iso(d.get("valido_desde") or hoje().isoformat(), "vigência", True)
    nome_novo = txt(d.get("nome"))
    if not nome_novo or nome_novo == antigo["nome"]:
        nome_novo = antigo["nome"]
        vel = ("±%g %s" % (antigo["valor"] or 0, antigo["unidade"] or "")).strip()
        if antigo["id"] and vel in nome_novo:  # só numa nova versão: acompanha o valor no nome (critério novo mantém o nome escrito)
            nome_novo = nome_novo.replace(vel, ("±%g %s" % (valor, txt(d.get("unidade")))).strip())
    campos = dict(nome=nome_novo, tipo_id=inteiro(d.get("tipo_id"), "tipo") or antigo["tipo_id"], valor=valor, unidade=txt(d.get("unidade")),
                  relativo=1 if d.get("relativo") in (1, True, "1") else 0, regra=regra, fonte=fonte, notas=txt(d.get("notas")), valido_desde=desde)
    if antigo["id"]:
        c.execute("UPDATE rmm_criterios SET ativo=0, valido_ate=? WHERE id=?", ((datetime.date.fromisoformat(desde) - datetime.timedelta(days=1)).isoformat(), antigo["id"]))
    nid = c.execute("""INSERT INTO rmm_criterios(grupo,versao,nome,tipo_id,valor,unidade,relativo,regra,fonte,notas,valido_desde,revisto_em,revisto_por,ativo,criado_por,criado_em)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,1,?,?)""",
                    (antigo["grupo"], antigo["versao"] + 1, campos["nome"], campos["tipo_id"], valor, campos["unidade"], campos["relativo"], regra, fonte,
                     campos["notas"], desde, hoje().isoformat(), u["username"], u["username"], agora())).lastrowid
    n = c.execute("UPDATE rmm_equipamentos SET criterio_id=? WHERE criterio_id=?", (nid, antigo["id"])).rowcount if antigo["id"] else 0
    aud(c, u, "nova versão" if antigo["id"] else "criar", "rmm_criterio", nid, campos["nome"],
        {"de": {"versao": antigo["versao"], "valor": antigo["valor"], "unidade": antigo["unidade"]},
         "para": {"versao": antigo["versao"] + 1, "valor": valor, "unidade": campos["unidade"]}, "fonte": fonte, "equipamentos_atualizados": n})
    return nid


def novo_criterio(c, u, d):
    nome = txt(d.get("nome"))
    if not nome:
        raise ErroHTTP(400, "Indique o nome do critério.")
    g = "C%03d" % (c.execute("SELECT COUNT(DISTINCT grupo) FROM rmm_criterios").fetchone()[0] + 1)
    while c.execute("SELECT 1 FROM rmm_criterios WHERE grupo=?", (g,)).fetchone():
        g = "C%03d" % (int(g[1:]) + 1)
    base = dict(id=0, grupo=g, versao=0, nome=nome, tipo_id=inteiro(d.get("tipo_id"), "tipo"), valor=0, unidade="")
    return nova_versao_criterio(c, u, d, base)


def acao_criterio(c, u, cid, acao, d):
    k = c.execute("SELECT * FROM rmm_criterios WHERE id=?", (cid,)).fetchone()
    if not k or not k["ativo"]:
        raise ErroHTTP(404, "Critério ativo não encontrado.")
    if acao == "nova-versao":
        return {"id": nova_versao_criterio(c, u, d, k)}
    if acao == "rever":
        c.execute("UPDATE rmm_criterios SET revisto_em=?, revisto_por=? WHERE id=?", (hoje().isoformat(), u["username"], k["id"]))
        aud(c, u, "rever", "rmm_criterio", k["id"], k["nome"], "versão %s confirmada" % k["versao"])
        return {"ok": True}
    if not k["tipo_id"]:
        raise ErroHTTP(400, "O critério não tem tipo de RMM associado.")
    n = c.execute("UPDATE rmm_equipamentos SET criterio_id=? WHERE tipo_id=? AND sujeito=1 AND modo='Interna' AND criterio_id IS NULL", (k["id"], k["tipo_id"])).rowcount
    aud(c, u, "aplicar", "rmm_criterio", k["id"], k["nome"], "%d RMMs sem critério" % n)
    return {"aplicados": n}


def editar_criterio(c, u, cid, d):
    """Corrige um critério ativo SEM criar versão nova. Nome, tipo, fonte e notas mudam sempre; o limite, a unidade, o tipo de limite e a regra
    só mudam enquanto nenhuma verificação usou o critério (depois disso é uma «nova versão», para o histórico não mudar)."""
    k = c.execute("SELECT * FROM rmm_criterios WHERE id=?", (cid,)).fetchone()
    if not k or not k["ativo"]:
        raise ErroHTTP(404, "Critério ativo não encontrado.")
    usos = c.execute("SELECT COUNT(*) FROM rmm_calibracoes WHERE criterio_id=?", (cid,)).fetchone()[0]
    nome = txt(d.get("nome"))
    if not nome:
        raise ErroHTTP(400, "Indique o nome do critério.")
    fonte = txt(d.get("fonte"))
    if not fonte:
        raise ErroHTTP(400, "Indique a fonte do critério (norma, cláusula ou procedimento).")
    novo = dict(nome=nome, tipo_id=inteiro(d.get("tipo_id"), "tipo"), fonte=fonte, notas=txt(d.get("notas")))
    if novo["tipo_id"] and not c.execute("SELECT 1 FROM rmm_tipos WHERE id=?", (novo["tipo_id"],)).fetchone():
        raise ErroHTTP(400, "Tipo de RMM inexistente.")
    valor = num(d.get("valor"), "valor")
    regra = txt(d.get("regra")) or k["regra"]
    if regra not in ("conservadora", "simples"):
        raise ErroHTTP(400, "Regra de decisão inválida.")
    medida = dict(valor=valor if valor is not None else k["valor"], unidade=txt(d.get("unidade")) if "unidade" in d else k["unidade"] or "",
                  relativo=(1 if d.get("relativo") in (1, True, "1") else 0) if "relativo" in d else k["relativo"], regra=regra)
    if medida["valor"] is None or medida["valor"] <= 0:
        raise ErroHTTP(400, "Indique o valor do critério (maior que zero).")
    mudou_medida = (medida["valor"], medida["unidade"] or "", int(medida["relativo"] or 0), medida["regra"]) != (k["valor"], k["unidade"] or "", int(k["relativo"] or 0), k["regra"])
    if mudou_medida and usos:
        raise ErroHTTP(409, "Este critério já foi usado em %d verificaç%s: o limite, a unidade e a regra não se alteram (o histórico tem de continuar a valer). Use «Nova versão»." % (usos, "ão" if usos == 1 else "ões"))
    novo.update(medida)
    difs = {col: [k[col], novo[col]] for col in novo if (k[col] or "") != (novo[col] or "")}
    if not difs:
        return {"ok": True, "alterado": False}
    c.execute("UPDATE rmm_criterios SET nome=?, tipo_id=?, fonte=?, notas=?, valor=?, unidade=?, relativo=?, regra=? WHERE id=?",
              (novo["nome"], novo["tipo_id"], novo["fonte"], novo["notas"], novo["valor"], novo["unidade"], novo["relativo"], novo["regra"], cid))
    aud(c, u, "editar", "rmm_criterio", cid, novo["nome"], difs)
    return {"ok": True, "alterado": True}


def restaurar_versao_criterio(c, u, cid):
    """Volta à versão anterior do critério: só se pode restaurar a versão IMEDIATAMENTE anterior à atual (as mais antigas ficam só como histórico).
    A versão atual é apagada (vai para a Reciclagem, de onde se pode recuperar) e a anterior volta a ser a atual, com os RMMs a passarem para ela."""
    old = c.execute("SELECT * FROM rmm_criterios WHERE id=?", (cid,)).fetchone()
    if not old:
        raise ErroHTTP(404, "Versão do critério não encontrada.")
    if old["ativo"]:
        raise ErroHTTP(400, "Esta já é a versão atual.")
    atual = c.execute("SELECT * FROM rmm_criterios WHERE grupo=? AND ativo=1", (old["grupo"],)).fetchone()
    if not atual:
        raise ErroHTTP(409, "Este critério não tem versão atual (foi apagado). Restaure-o primeiro na Reciclagem.")
    if old["versao"] != atual["versao"] - 1:
        raise ErroHTTP(409, "Só se pode restaurar a versão imediatamente anterior (v%d). A v%d fica apenas como histórico." % (atual["versao"] - 1, old["versao"]))
    r = eliminar_criterio(c, u, atual["id"])
    aud(c, u, "restaurar versão", "rmm_criterio", old["id"], old["nome"], {"restaurada": old["versao"], "apagada": atual["versao"], "rmms": r["rmms"]})
    return {"id": old["id"], "versao": old["versao"], "apagada": atual["versao"], "rmms": r["rmms"]}


def eliminar_criterio(c, u, cid):
    """Apaga um critério (fica na Reciclagem). As verificações já feitas guardam a sua própria cópia do critério, por isso não mudam.
    Se era a versão atual e existe uma versão anterior, esta volta a ser a atual e os RMMs que usavam o critério passam para ela."""
    k = c.execute("SELECT * FROM rmm_criterios WHERE id=?", (cid,)).fetchone()
    if not k:
        raise ErroHTTP(404, "Critério não encontrado.")
    equips = [r["id"] for r in c.execute("SELECT id FROM rmm_equipamentos WHERE criterio_id=?", (cid,))]
    usos = c.execute("SELECT COUNT(*) FROM rmm_calibracoes WHERE criterio_id=?", (cid,)).fetchone()[0]
    ant = c.execute("SELECT * FROM rmm_criterios WHERE grupo=? AND versao<? ORDER BY versao DESC LIMIT 1", (k["grupo"], k["versao"])).fetchone() if k["ativo"] else None
    prev = {"id": ant["id"], "valido_ate": ant["valido_ate"], "ativo": ant["ativo"]} if ant else None
    guardar_criterio_rec(c, k, u["username"], {"equips": equips, "prev": prev, "usos": usos})
    if ant:
        c.execute("UPDATE rmm_criterios SET ativo=1, valido_ate=NULL WHERE id=?", (ant["id"],))
        c.execute("UPDATE rmm_equipamentos SET criterio_id=? WHERE criterio_id=?", (ant["id"], cid))
    else:
        c.execute("UPDATE rmm_equipamentos SET criterio_id=NULL WHERE criterio_id=?", (cid,))
    c.execute("DELETE FROM rmm_criterios WHERE id=?", (cid,))
    aud(c, u, "eliminar", "rmm_criterio", cid, k["nome"], {"versao": k["versao"], "rmms": len(equips), "verificacoes": usos, "voltou_a_versao": ant["versao"] if ant else None})
    return {"rmms": len(equips), "voltouVersao": ant["versao"] if ant else None}
