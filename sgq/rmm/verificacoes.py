"""RMM › verificações (calibrações): rascunho, conclusão com cálculo, anulação."""

from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora
from sgq.rmm.calculo import calcular_linha, hoje, proxima_data, resultado_global
from sgq.rmm.reciclagem import guardar_calibracao as guardar_calibracao_rec
from sgq.rmm.base import TIPOS_CAL, aud, data_iso, inteiro, nome_utilizador, num, pessoa, txt


# ---------------------------------------------------------------- verificações
def _padrao_valido(c, padrao_id, data):
    r = c.execute("SELECT * FROM rmm_calibracoes WHERE equipamento_id=? AND estado='Concluída' AND data<=? AND resultado<>'Não aprovado' "
                  "ORDER BY data DESC, id DESC LIMIT 1", (padrao_id, data)).fetchone()
    if not r:
        return False
    eq = c.execute("SELECT periodicidade FROM rmm_equipamentos WHERE id=?", (padrao_id,)).fetchone()
    prox = r["proxima"] or (proxima_data(r["data"], eq["periodicidade"]) if eq and eq["periodicidade"] else None)
    return bool(prox) and prox >= data


def _motivo_padrao(c, padrao_id, data):
    """Explica, em linguagem simples, porque o padrão não é válido numa data (e o que fazer)."""
    cods = c.execute("SELECT id FROM rmm_calibracoes WHERE equipamento_id=? AND estado='Concluída' AND resultado<>'Não aprovado'", (padrao_id,)).fetchall()
    if not cods:
        return "o padrão ainda não tem nenhuma verificação concluída (um rascunho não conta). Conclua primeiro a verificação do padrão."
    antes = c.execute("SELECT * FROM rmm_calibracoes WHERE equipamento_id=? AND estado='Concluída' AND data<=? AND resultado<>'Não aprovado' ORDER BY data DESC, id DESC LIMIT 1", (padrao_id, data)).fetchone()
    if not antes:
        prim = c.execute("SELECT MIN(data) FROM rmm_calibracoes WHERE equipamento_id=? AND estado='Concluída' AND resultado<>'Não aprovado'", (padrao_id,)).fetchone()[0]
        return "a primeira verificação concluída do padrão é de %s, depois da data desta verificação. Corrija a data ou registe a verificação do padrão com data anterior." % prim
    eq = c.execute("SELECT periodicidade FROM rmm_equipamentos WHERE id=?", (padrao_id,)).fetchone()
    prox = antes["proxima"] or (proxima_data(antes["data"], eq["periodicidade"]) if eq and eq["periodicidade"] else None)
    if not prox:
        return "o padrão não tem validade definida (falta a periodicidade). Defina-a na ficha do padrão."
    return "a última verificação do padrão (%s) valia até %s, antes da data desta verificação. Faça uma nova verificação do padrão." % (antes["data"], prox)


def _criterio_snapshot(c, crit_id):
    k = c.execute("SELECT * FROM rmm_criterios WHERE id=?", (crit_id,)).fetchone()
    if not k:
        raise ErroHTTP(400, "Critério inexistente.")
    return dict(criterio_id=k["id"], crit_nome=k["nome"], crit_valor=k["valor"], crit_unidade=k["unidade"], crit_relativo=k["relativo"],
                crit_regra=k["regra"], crit_fonte=k["fonte"], crit_versao=k["versao"])


def _calcular(cal, linhas):
    return [calcular_linha(l, bool(cal["crit_relativo"]), cal["crit_regra"] or "conservadora", cal["crit_valor"], cal["erro_padrao"], cal["incerteza_padrao"]) for l in linhas]


def carregar_cal(c, cid):
    r = c.execute("SELECT c.*, e.codigo AS eq_codigo, e.designacao AS eq_designacao FROM rmm_calibracoes c JOIN rmm_equipamentos e ON e.id=c.equipamento_id WHERE c.id=?", (cid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Verificação não encontrada.")
    cal = dict(r)
    linhas = [dict(l) for l in c.execute("SELECT * FROM rmm_leituras WHERE calibracao_id=? ORDER BY ordem, id", (cid,))]
    if cal["estado"] == "Rascunho":
        linhas = _calcular(cal, linhas)
        cal["resultado_calc"] = resultado_global(linhas)
    cal["leituras"] = linhas
    cal["ficheiros"] = [dict(f) for f in c.execute("SELECT id, nome, tamanho, criado_por, criado_em FROM rmm_ficheiros WHERE calibracao_id=? ORDER BY id", (cid,))]
    return cal


def _ultrapassadas(c, eq_ids=None):
    """Ids das verificações concluídas que são a ÚLTIMA do seu RMM e cuja validade já passou (as anteriores foram substituídas por uma mais recente)."""
    ultima = {}
    for r in c.execute("SELECT id, equipamento_id, data, proxima FROM rmm_calibracoes WHERE estado='Concluída' ORDER BY data, id"):
        if eq_ids is None or r["equipamento_id"] in eq_ids:
            ultima[r["equipamento_id"]] = r
    hj = hoje().isoformat()
    return {r["id"] for r in ultima.values() if r["proxima"] and r["proxima"] < hj}


def listar_calibracoes(c, q):
    """Sem `tam`: lista (até 2000). Com `tam` (50 a 5000): {itens, total, temMais} com as `tam` mais recentes, para o ecrã ir pedindo mais."""
    cond, par = ["1=1"], []
    if q.get("equipamento"):
        cond.append("c.equipamento_id=?")
        par.append(int(q["equipamento"]))
    if q.get("estado"):
        cond.append("c.estado=?")
        par.append(q["estado"])
    if q.get("desde"):
        cond.append("c.data>=?")
        par.append(q["desde"])
    venc = _ultrapassadas(c)
    try:
        tam = max(50, min(5000, int(q.get("tam") or 0))) if q.get("tam") else 0
    except ValueError:
        tam = 0
    itens = [dict(x, ultrapassada=x["id"] in venc) for x in c.execute(
        "SELECT c.categoria,c.id,c.tipo,c.data,c.estado,c.resultado,c.proxima,c.entidade,c.certificado,c.executante,c.padrao_cod,c.crit_nome,c.origem,c.equipamento_id,(SELECT COUNT(*) FROM rmm_ficheiros f WHERE f.calibracao_id=c.id) AS n_fich,e.codigo,e.designacao,e.grupo,e.familia,e.marca,e.modelo,e.n_serie,e.localizacao "
        "FROM rmm_calibracoes c JOIN rmm_equipamentos e ON e.id=c.equipamento_id WHERE %s ORDER BY c.data DESC, c.id DESC LIMIT %d" % (" AND ".join(cond), (tam + 1) if tam else 2000), par)]
    if not tam:
        return itens
    total = c.execute("SELECT COUNT(*) FROM rmm_calibracoes c WHERE %s" % " AND ".join(cond), par).fetchone()[0]
    return {"itens": itens[:tam], "total": total, "temMais": len(itens) > tam}


def guardar_cal(c, u, d, cid=None):
    if cid:
        cur = c.execute("SELECT * FROM rmm_calibracoes WHERE id=?", (cid,)).fetchone()
        if not cur:
            raise ErroHTTP(404, "Verificação não encontrada.")
        if cur["estado"] != "Rascunho":
            raise ErroHTTP(409, "Só é possível alterar rascunhos. Um registo concluído é definitivo.")
        eq_id = cur["equipamento_id"]
    else:
        eq_id = inteiro(d.get("equipamento_id"), "equipamento")
    eq = c.execute("SELECT * FROM rmm_equipamentos WHERE id=?", (eq_id,)).fetchone()
    if not eq:
        raise ErroHTTP(404, "RMM não encontrado.")
    if cid:
        cat = cur["categoria"] or "verificacao"
    else:
        t = c.execute("SELECT categoria FROM rmm_tipos WHERE id=?", (eq["tipo_id"],)).fetchone() if eq["tipo_id"] else None
        cat = (t["categoria"] if t else None) or "verificacao"
    insp = cat == "inspecao"
    tipo = txt(d.get("tipo")) or eq["modo"] or "Interna"
    if tipo not in TIPOS_CAL:
        raise ErroHTTP(400, "Tipo de verificação inválido.")
    data = data_iso(d.get("data") or hoje().isoformat(), "data", True)
    if data > hoje().isoformat():
        raise ErroHTTP(400, "A data da verificação não pode ser futura.")
    crit_id = None if insp else inteiro(d.get("criterio_id") if "criterio_id" in d else eq["criterio_id"], "critério")
    snap = _criterio_snapshot(c, crit_id) if crit_id else dict(criterio_id=None, crit_nome=None, crit_valor=None, crit_unidade=None, crit_relativo=0,
                                                              crit_regra="conservadora", crit_fonte=None, crit_versao=None)
    pad_id = inteiro(d.get("padrao_id") if "padrao_id" in d else eq["padrao_id"], "padrão") if tipo == "Interna" and not insp else None
    pad = c.execute("SELECT * FROM rmm_equipamentos WHERE id=?", (pad_id,)).fetchone() if pad_id else None
    if pad_id and not pad:
        raise ErroHTTP(400, "Padrão inexistente.")
    ep = num(d.get("erro_padrao"), "erro do padrão") if "erro_padrao" in d else (pad["erro_padrao"] if pad else None)
    ic = num(d.get("incerteza_padrao"), "incerteza do padrão") if "incerteza_padrao" in d else (pad["incerteza_padrao"] if pad else eq["incerteza_padrao"])
    ex = pessoa(c, d.get("executante_id"), "executante")
    campos = dict(tipo=tipo, data=data, padrao_id=pad_id, padrao_cod=(pad["codigo"] if pad else None), erro_padrao=ep, incerteza_padrao=ic,
                  entidade=txt(d.get("entidade")), certificado=txt(d.get("certificado")),
                  executante_id=ex["id"] if ex else None, executante=(ex["nome"] if ex else (txt(d.get("executante")) or nome_utilizador(c, u))),
                  obs=txt(d.get("obs")), **snap)
    if insp:
        campos.update(entidade=None, certificado=None, erro_padrao=None, incerteza_padrao=None, proxima=data_iso(d.get("proxima"), "próxima intervenção"))
    if cid:
        c.execute("UPDATE rmm_calibracoes SET %s WHERE id=?" % ",".join("%s=?" % k for k in campos), list(campos.values()) + [cid])
        c.execute("DELETE FROM rmm_leituras WHERE calibracao_id=?", (cid,))
    else:
        campos.update(equipamento_id=eq_id, criado_por=u["username"], criado_em=agora(), estado="Rascunho", categoria=cat)
        cid = c.execute("INSERT INTO rmm_calibracoes(%s) VALUES(%s)" % (",".join(campos), ",".join("?" * len(campos))), list(campos.values())).lastrowid
    linhas = []
    for l in ([] if insp else (d.get("leituras") or [])[:500]):
        ln = dict(descricao=txt(l.get("descricao")), v_padrao=num(l.get("v_padrao"), "leitura do padrão"), v_eq=num(l.get("v_eq"), "leitura do RMM"),
                  unidade=txt(l.get("unidade")), erro_padrao=num(l.get("erro_padrao"), "erro do padrão"), incerteza=num(l.get("incerteza"), "incerteza"),
                  limite=num(l.get("limite"), "limite"))
        if ln["v_eq"] is None and ln["v_padrao"] is None and not ln["descricao"]:
            continue
        linhas.append(ln)
    for n, l in enumerate(_calcular(campos, linhas)):
        c.execute("INSERT INTO rmm_leituras(calibracao_id,ordem,descricao,v_padrao,v_eq,unidade,erro_padrao,incerteza,limite,erro,erro_total,resultado) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                  (cid, n, l["descricao"], l["v_padrao"], l["v_eq"], l["unidade"], l["erro_padrao"], l["incerteza"], l["limite"], l["erro"], l["erro_total"], l["resultado"]))
    return cid


def concluir_cal(c, u, cid, d, pode_forcar=False):
    cal = carregar_cal(c, cid)
    if cal["estado"] != "Rascunho":
        raise ErroHTTP(409, "Esta verificação já está concluída.")
    eq = c.execute("SELECT * FROM rmm_equipamentos WHERE id=?", (cal["equipamento_id"],)).fetchone()
    tipo, data = cal["tipo"], cal["data"]
    if cal.get("categoria") == "inspecao":  # inspeção visual: só data, próxima intervenção, tipo e executante
        prox = data_iso(d.get("proxima") or cal["proxima"] or (proxima_data(data, eq["periodicidade"]) if eq["periodicidade"] else ""), "próxima intervenção")
        if not prox:
            raise ErroHTTP(400, "Indique a data da próxima intervenção.")
        if prox <= data:
            raise ErroHTTP(400, "A próxima intervenção tem de ser posterior à data da inspeção.")
        c.execute("UPDATE rmm_calibracoes SET estado='Concluída', resultado='Aprovado', proxima=?, concluido_por=?, concluido_em=? WHERE id=?", (prox, u["username"], agora(), cid))
        aud(c, u, "concluir", "rmm_calibracao", cid, eq["codigo"], "Inspeção visual (%s) concluída (próxima %s)" % (tipo, prox))
        return "Aprovado"
    linhas = cal["leituras"]
    medidas = [l for l in linhas if l["v_eq"] is not None]
    if tipo == "Externa" and (not cal["entidade"] or not cal["certificado"]):
        raise ErroHTTP(400, "Verificação externa: indique a entidade e o número do certificado.")
    if tipo == "Interna":
        if not cal["padrao_id"]:
            raise ErroHTTP(400, "Verificação interna: escolha o RMM padrão.")
        if not medidas:
            raise ErroHTTP(400, "Registe pelo menos uma leitura.")
        if not cal["criterio_id"]:
            raise ErroHTTP(400, "Falta o critério de aceitação: defina-o antes de concluir.")
        if not _padrao_valido(c, cal["padrao_id"], data):
            motivo = txt(d.get("forcar_padrao"))
            if not (motivo and pode_forcar):
                raise ErroHTTP(400, "O padrão %s não pode ser usado em %s: %s (Só quem tem a permissão «anular e forçar» pode forçar, com justificação.)" % (cal["padrao_cod"], data, _motivo_padrao(c, cal["padrao_id"], data)))
            aud(c, u, "forçar", "rmm_calibracao", cid, eq["codigo"], "Padrão sem verificação válida: " + motivo)
    if cal["criterio_id"]:
        k = c.execute("SELECT valido_desde, valido_ate FROM rmm_criterios WHERE id=?", (cal["criterio_id"],)).fetchone()
        if (k["valido_desde"] and data < k["valido_desde"]) or (k["valido_ate"] and data > k["valido_ate"]):
            raise ErroHTTP(400, "O critério escolhido não estava em vigor em %s." % data)
    if medidas:
        falta = [i + 1 for i, l in enumerate(linhas) if l["v_eq"] is not None and l["resultado"] == "Sem limite"]
        if falta:
            raise ErroHTTP(400, "Faltam critérios/limites nas linhas %s: defina o critério ou o limite de cada linha." % ", ".join(map(str, falta)))
        resultado = resultado_global(linhas)
    else:
        resultado = txt(d.get("resultado"))
        if resultado not in ("Aprovado", "Não aprovado") or not txt(d.get("avaliacao")):
            raise ErroHTTP(400, "Sem leituras: indique o resultado (Aprovado/Não aprovado) e a avaliação feita ao certificado.")
        c.execute("UPDATE rmm_calibracoes SET obs=? WHERE id=?", (((cal["obs"] or "") + "\nAvaliação: " + txt(d.get("avaliacao"))).strip(), cid))
    acao, impacto = txt(d.get("acao")), txt(d.get("impacto"))
    if resultado == "Não aprovado" and not (acao and impacto):
        raise ErroHTTP(400, "Resultado não aprovado: registe a ação tomada e a análise de impacto nas medições anteriores.")
    prox = data_iso(d.get("proxima"), "próxima data")
    calc = proxima_data(data, eq["periodicidade"]) if eq["periodicidade"] else ""
    prox = prox or calc
    if not prox:
        raise ErroHTTP(400, "RMM sem periodicidade: indique a data da próxima verificação.")
    if prox <= data:
        raise ErroHTTP(400, "A próxima data tem de ser posterior à data da verificação.")
    just = txt(d.get("justificacao_prox"))
    if calc and prox != calc and not just:
        raise ErroHTTP(400, "A próxima data difere da calculada (%s): indique a justificação." % "/".join(reversed(calc.split("-"))))
    c.execute("UPDATE rmm_calibracoes SET estado='Concluída', resultado=?, proxima=?, acao=?, impacto=?, justificacao_prox=?, concluido_por=?, concluido_em=? WHERE id=?",
              (resultado, prox, acao, impacto, just, u["username"], agora(), cid))
    if resultado == "Não aprovado" and eq["estado"] == "Ativo":
        c.execute("UPDATE rmm_equipamentos SET estado='Fora de serviço', alterado_por=?, alterado_em=? WHERE id=?", (u["username"], agora(), eq["id"]))
        aud(c, u, "alterar", "rmm_equipamento", eq["id"], eq["codigo"], {"estado": ["Ativo", "Fora de serviço"], "motivo": "verificação não aprovada"})
    aud(c, u, "concluir", "rmm_calibracao", cid, eq["codigo"], "%s: %s (próxima %s)" % (tipo, resultado, prox))
    return resultado


def anular_cal(c, u, cid, motivo):
    motivo = txt(motivo)
    if not motivo:
        raise ErroHTTP(400, "Indique o motivo da anulação.")
    cur = c.execute("SELECT c.estado, e.codigo FROM rmm_calibracoes c JOIN rmm_equipamentos e ON e.id=c.equipamento_id WHERE c.id=?", (cid,)).fetchone()
    if not cur or cur["estado"] != "Concluída":
        raise ErroHTTP(409, "Só se anulam verificações concluídas.")
    c.execute("UPDATE rmm_calibracoes SET estado='Anulada', anulado_por=?, anulado_em=?, anulado_motivo=? WHERE id=?", (u["username"], agora(), motivo, cid))
    aud(c, u, "anular", "rmm_calibracao", cid, cur["codigo"], motivo)


def eliminar_rascunho(c, u, cid):
    cur = c.execute("SELECT c.estado, e.codigo FROM rmm_calibracoes c JOIN rmm_equipamentos e ON e.id=c.equipamento_id WHERE c.id=?", (cid,)).fetchone()
    if not cur or cur["estado"] != "Rascunho":
        raise ErroHTTP(409, "Só se apagam rascunhos.")
    guardar_calibracao_rec(c, c.execute("SELECT * FROM rmm_calibracoes WHERE id=?", (cid,)).fetchone(), cur["codigo"], u["username"])  # fica na Reciclagem
    c.execute("DELETE FROM rmm_ficheiros WHERE calibracao_id=?", (cid,))
    c.execute("DELETE FROM rmm_calibracoes WHERE id=?", (cid,))
    aud(c, u, "eliminar", "rmm_calibracao", cid, cur["codigo"], "rascunho")
