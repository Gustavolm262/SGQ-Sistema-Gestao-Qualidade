"""Soldadura › registo de validações (interna e externa): registar, anular, histórico inicial e limpeza de repetidas."""

import datetime
import json

from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora
from sgq.soldadura import calculo
from sgq.soldadura.base import _data, aud, hist, meta_get, txt


# ---------------------------------------------------------------- registo de validações (interna e externa)
TIPOS_VAL = {"int": "interna", "ext": "externa"}


def _val_dict(r):
    return {"id": r["id"], "grupo": r["grupo"], "certId": r["cert_id"], "tipo": r["tipo"], "data": r["data"] or "", "ate": r["ate"] or "", "por": r["por"] or "",
            "entidade": r["entidade"] or "", "obs": r["obs"] or "", "origem": r["origem"] or "", "anulada": bool(r["anulada"]), "motivo": r["anulada_motivo"] or "",
            "anuladaPor": r["anulada_por"] or "", "anuladaEm": (r["anulada_em"] or "")[:10], "criadoPor": r["criado_por"] or "", "criadoEm": (r["criado_em"] or "")[:10],
            "nome": r["soldador_nome"] or "", "num": r["soldador_num"] or "", "codigo": r["codigo"] or "", "prevista": bool(r["prevista"])}


def validacoes(c, grupo=None):
    """Todas as validações (ou as de um certificado), da mais recente para a mais antiga, com o soldador e o número do certificado em vigor."""
    sql = ("SELECT v.*, k.id AS cert_id, k.soldador_nome, k.soldador_num, k.codigo FROM sol_validacoes v "
           "LEFT JOIN sol_certificados k ON k.grupo=v.grupo AND k.atual=1 %s ORDER BY v.data DESC, v.id DESC")
    L = [_val_dict(r) for r in (c.execute(sql % "WHERE v.grupo=?", (grupo,)) if grupo else c.execute(sql % ""))]
    anx = {}  # anexos de cada validação (ficheiros ligados à validação, que também aparecem na ficha do certificado)
    for f in c.execute("SELECT id, val_id, nome, mime, tamanho FROM sol_ficheiros WHERE val_id IS NOT NULL ORDER BY id"):
        anx.setdefault(f["val_id"], []).append({"id": f["id"], "nome": f["nome"], "mime": f["mime"] or "", "tamanho": f["tamanho"] or 0})
    for v in L:
        v["anx"] = anx.get(v["id"], [])
    return L


def _prox_interna(c, grupo, por_omissao):
    """A próxima validação interna do certificado: a data da primeira PREVISTA ainda por confirmar (se já passou, o certificado mostra-se em atraso até a
    confirmarem); sem previstas, «por_omissao» (data da última + 6 meses)."""
    r = c.execute("SELECT MIN(data) FROM sol_validacoes WHERE grupo=? AND tipo='int' AND prevista=1 AND anulada=0", (grupo,)).fetchone()
    return r[0] if r and r[0] else por_omissao


def gerar_internas(c, u, cid, refazer=False):
    """Ao criar um certificado (ou uma nova versão) com data de execução do ensaio e vencimento, e sem «última validação» indicada:
    · a 1.ª validação interna é a da própria execução do ensaio (fica REGISTADA, «Execução do ensaio»);
    · as seguintes ficam PREVISTAS, de 6 em 6 meses contadas a partir da execução, enquanto não passarem o vencimento do certificado
      (ex.: execução 22/10/2025 e vencimento 21/10/2028 → 22/10/2025, 22/04/2026, 22/10/2026, 22/04/2027, 22/10/2027 e 22/04/2028);
    · quando a data chega, alguém confirma («Confirmado por») ao registar a validação interna: a previsão mais antiga passa a registada.
    O certificado fica com a última validação = execução e a próxima = a 1.ª prevista. Devolve quantas criou.
    «refazer» (ao editar um certificado cuja execução mudou): também sai a validação automática «Execução do ensaio» da data antiga (se não tiver anexos)."""
    k = c.execute("SELECT * FROM sol_certificados WHERE id=?", (cid,)).fetchone()
    exe, venc = calculo.pd(k["execucao"]), calculo.pd(k["vencimento"])
    if not exe or not venc or calculo.pd(k["ult_validacao"]):
        return 0
    c.execute("DELETE FROM sol_validacoes WHERE grupo=? AND tipo='int' AND prevista=1 AND anulada=0", (k["grupo"],))  # nova versão: as previstas do período anterior deixam de valer
    if refazer:
        c.execute("DELETE FROM sol_validacoes WHERE grupo=? AND tipo='int' AND origem='automatica' AND prevista=0 AND anulada=0 AND por='Execução do ensaio' "
                  "AND id NOT IN (SELECT val_id FROM sol_ficheiros WHERE val_id IS NOT NULL)", (k["grupo"],))
    ag, hoje, datas, i = agora(), datetime.date.today(), [exe], 1
    while calculo.add_m(exe, 6 * i) <= venc:
        datas.append(calculo.add_m(exe, 6 * i))
        i += 1
    for n, d in enumerate(datas):
        ate = min(calculo.add_m(d, 6), venc)
        feita = n == 0 and d <= hoje
        c.execute("INSERT INTO sol_validacoes(grupo,tipo,data,ate,por,entidade,obs,origem,prevista,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                  (k["grupo"], "int", d.isoformat(), ate.isoformat(), "Execução do ensaio" if feita else "", "",
                   "Validação feita com a execução do ensaio." if feita else "Prevista: gerada ao criar o certificado (de 6 em 6 meses a partir da execução do ensaio).",
                   "automatica", 0 if feita else 1, u["username"], ag))
    ult = datas[0].isoformat() if datas[0] <= hoje else ""
    prox = datas[1].isoformat() if (ult and len(datas) > 1) else (calculo.add_m(datas[0], 6).isoformat() if ult else datas[0].isoformat())
    c.execute("UPDATE sol_certificados SET ult_validacao=?, prox_validacao=? WHERE id=?", (ult, prox, cid))
    aud(c, u, "criar", "sol_validacao", cid, "%s – %s" % (k["soldador_nome"], k["codigo"]), {"validações internas geradas": len(datas), "primeira": datas[0].isoformat(), "última": datas[-1].isoformat()})
    return len(datas)


def registar_validacao(c, u, d):
    """Regista uma validação do certificado em vigor e põe as datas do certificado em dia.
    · interna: data, quem confirmou e observação; a próxima é a data + 6 meses (a última validação do certificado passa a ser esta);
    · externa: data, entidade/examinador e a NOVA validade (vencimento); o vencimento do certificado passa a ser esse.
    Uma validação mais antiga que a que o certificado já mostra fica só no registo (não faz recuar as datas do certificado)."""
    tipo = txt(d.get("tipo"))
    if tipo not in TIPOS_VAL:
        raise ErroHTTP(400, "Indique se a validação é interna ou externa.")
    try:
        cid = int(d.get("certId"))
    except (TypeError, ValueError):
        raise ErroHTTP(400, "Escolha o certificado.")
    cert = c.execute("SELECT * FROM sol_certificados WHERE id=? AND atual=1", (cid,)).fetchone()
    if not cert:
        raise ErroHTTP(404, "Certificado não encontrado (só se registam validações no certificado em vigor).")
    data = _data(d.get("data"), "A data da validação", True)
    if calculo.pd(data) > datetime.date.today():
        raise ErroHTTP(400, "A data da validação não pode ser no futuro.")
    if cert["execucao"] and data < cert["execucao"]:
        raise ErroHTTP(400, "A data da validação não pode ser anterior à execução do ensaio (%s)." % cert["execucao"])
    por, entidade, obs = txt(d.get("por"))[:120], txt(d.get("entidade"))[:160], txt(d.get("obs"))[:1000]
    if tipo == "int":
        if not por:
            raise ErroHTTP(400, "Indique quem confirmou a revalidação interna.")
        ate = calculo.add_m(calculo.pd(data), 6).isoformat()
    else:
        if not entidade:
            raise ErroHTTP(400, "Indique a entidade ou o examinador que fez a validação externa.")
        ate = _data(d.get("ate"), "A nova validade (vencimento)", True)
        if calculo.pd(ate) <= calculo.pd(data):
            raise ErroHTTP(400, "A nova validade tem de ser depois da data da validação.")
    if c.execute("SELECT 1 FROM sol_validacoes WHERE grupo=? AND tipo=? AND data=? AND anulada=0 AND prevista=0", (cert["grupo"], tipo, data)).fetchone():
        raise ErroHTTP(409, "Já existe uma validação %s deste certificado nessa data. Se está errada, anule-a primeiro." % TIPOS_VAL[tipo])
    ag = agora()
    prev = c.execute("SELECT id FROM sol_validacoes WHERE grupo=? AND tipo='int' AND prevista=1 AND anulada=0 ORDER BY data, id LIMIT 1", (cert["grupo"],)).fetchone() if tipo == "int" else None
    if prev:  # há uma validação interna PREVISTA por confirmar: é essa que fica registada (não se criam duplicadas)
        vid = prev["id"]
        c.execute("UPDATE sol_validacoes SET data=?, ate=?, por=?, obs=?, origem='registo', prevista=0, criado_por=?, criado_em=? WHERE id=?", (data, ate, por, obs, u["username"], ag, vid))
    else:
        vid = c.execute("INSERT INTO sol_validacoes(grupo,tipo,data,ate,por,entidade,obs,origem,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?)",
                        (cert["grupo"], tipo, data, ate, por, entidade, obs, "registo", u["username"], ag)).lastrowid
    mudou = {}
    antes = ""
    if tipo == "int":
        ult = calculo.pd(cert["ult_validacao"])
        if not ult or calculo.pd(data) >= ult:
            mudou = {"ult_validacao": data, "prox_validacao": _prox_interna(c, cert["grupo"], ate)}
            antes = json.dumps({"ult": cert["ult_validacao"] or "", "prox": cert["prox_validacao"] or ""})
    else:
        venc = calculo.pd(cert["vencimento"])
        if not venc or calculo.pd(ate) > venc:
            mudou = {"vencimento": ate}
            antes = json.dumps({"venc": cert["vencimento"] or ""})
    if antes:  # guarda o que o certificado mostrava antes: se esta validação for anulada e não houver outra, as datas voltam a isto
        c.execute("UPDATE sol_validacoes SET antes=? WHERE id=?", (antes, vid))
    for k_, v_ in mudou.items():
        hist(c, u, cert["grupo"], "Validação %s registada" % TIPOS_VAL[tipo], {"ult_validacao": "Última validação", "prox_validacao": "Próxima validação", "vencimento": "Vencimento"}[k_], cert[k_] or "", v_, por or entidade)
    if not mudou:
        hist(c, u, cert["grupo"], "Validação %s registada" % TIPOS_VAL[tipo], "Data", "", data, por or entidade)
    if mudou:
        c.execute("UPDATE sol_certificados SET %s, alterado_por=?, alterado_em=? WHERE id=?" % ", ".join(k + "=?" for k in mudou), (*mudou.values(), u["username"], ag, cid))
    aud(c, u, "criar", "sol_validacao", vid, "%s – %s" % (cert["soldador_nome"], cert["codigo"]),
        {"tipo": TIPOS_VAL[tipo], "data": data, "até": ate, "por": por or entidade, "certificado atualizado": bool(mudou)})
    return next(x for x in validacoes(c, cert["grupo"]) if x["id"] == vid)


def anular_validacao(c, u, vid, motivo):
    """Anula uma validação (fica no registo, riscada, com o motivo, e deixa de contar). Se era ela que o certificado mostrava, as datas voltam à validação anterior."""
    r = c.execute("SELECT v.*, k.id AS cert_id, k.soldador_nome, k.soldador_num, k.codigo, k.ult_validacao, k.vencimento FROM sol_validacoes v "
                  "LEFT JOIN sol_certificados k ON k.grupo=v.grupo AND k.atual=1 WHERE v.id=?", (vid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Validação não encontrada.")
    if r["anulada"]:
        raise ErroHTTP(409, "Esta validação já está anulada.")
    motivo = txt(motivo)
    if len(motivo) < 3:
        raise ErroHTTP(400, "Indique o motivo da anulação.")
    c.execute("UPDATE sol_validacoes SET anulada=1, anulada_motivo=?, anulada_por=?, anulada_em=? WHERE id=?", (motivo[:300], u["username"], agora(), vid))
    voltou = False
    try:
        antes = json.loads(r["antes"]) if r["antes"] else {}
    except ValueError:
        antes = {}
    if r["cert_id"]:
        resto = c.execute("SELECT data, ate FROM sol_validacoes WHERE grupo=? AND tipo=? AND anulada=0 AND prevista=0 ORDER BY %s DESC, id DESC LIMIT 1" %
                          ("data" if r["tipo"] == "int" else "ate"), (r["grupo"], r["tipo"])).fetchone()
        if resto and r["tipo"] == "int" and r["ult_validacao"] == r["data"]:
            c.execute("UPDATE sol_certificados SET ult_validacao=?, prox_validacao=?, alterado_por=?, alterado_em=? WHERE id=?",
                      (resto["data"], _prox_interna(c, r["grupo"], resto["ate"]), u["username"], agora(), r["cert_id"]))
            voltou = True
        elif resto and r["tipo"] == "ext" and r["vencimento"] == r["ate"]:
            c.execute("UPDATE sol_certificados SET vencimento=?, alterado_por=?, alterado_em=? WHERE id=?", (resto["ate"], u["username"], agora(), r["cert_id"]))
            voltou = True
        elif not resto and r["tipo"] == "int" and r["ult_validacao"] == r["data"] and "ult" in antes:  # era a única: volta ao que o certificado mostrava antes
            c.execute("UPDATE sol_certificados SET ult_validacao=?, prox_validacao=?, alterado_por=?, alterado_em=? WHERE id=?",
                      (antes["ult"], antes.get("prox", ""), u["username"], agora(), r["cert_id"]))
            voltou = True
        elif not resto and r["tipo"] == "ext" and r["vencimento"] == r["ate"] and "venc" in antes and antes["venc"]:
            c.execute("UPDATE sol_certificados SET vencimento=?, alterado_por=?, alterado_em=? WHERE id=?", (antes["venc"], u["username"], agora(), r["cert_id"]))
            voltou = True
    hist(c, u, r["grupo"], "Validação %s anulada" % TIPOS_VAL[r["tipo"]], "Data", r["data"], "(anulada)", motivo[:300])
    aud(c, u, "anular", "sol_validacao", vid, "%s – %s" % (r["soldador_nome"] or "", r["codigo"] or ""),
        {"tipo": TIPOS_VAL[r["tipo"]], "data": r["data"], "motivo": motivo[:300], "datas do certificado repostas": voltou})
    return next(x for x in validacoes(c) if x["id"] == vid)


def limpar_validacoes_duplicadas(c):
    """Uma só vez (marca «sol_val_dedup»): remove os registos INICIAIS repetidos (mesmo certificado, tipo, data e validade) que um arranque duplo
    do servidor criou. Fica sempre o mais antigo; nunca se tocam as validações registadas à mão nem as anuladas. Devolve quantos removeu."""
    if meta_get(c, "sol_val_dedup"):
        return 0
    antes = c.execute("SELECT COUNT(*) FROM sol_validacoes").fetchone()[0]
    for g in c.execute("SELECT grupo, tipo, data, ate, MIN(id) AS fica FROM sol_validacoes WHERE origem=? AND anulada=0 GROUP BY grupo, tipo, data, ate HAVING COUNT(*) > 1", ("inicial",)).fetchall():
        c.execute("DELETE FROM sol_validacoes WHERE origem=? AND anulada=0 AND grupo=? AND tipo=? AND data=? AND ate=? AND id<>?", ("inicial", g["grupo"], g["tipo"], g["data"], g["ate"], g["fica"]))
    n = antes - c.execute("SELECT COUNT(*) FROM sol_validacoes").fetchone()[0]
    if n:
        auditar(c, "sistema", "limpar", "sol_validacao", None, "Validações iniciais repetidas", json.dumps({"removidas": n}, ensure_ascii=False))
    _meta(c, "sol_val_dedup", "1")
    return n


def validacoes_iniciais(c):
    """Uma só vez (marca «sol_validacoes_ini»): cria o registo a partir do que os certificados já têm: a última validação interna e,
    para a externa, a execução do ensaio e o vencimento (origem «inicial»). Assim o registo não começa vazio e nada se perde."""
    if meta_get(c, "sol_validacoes_ini"):
        return 0
    c.execute("SELECT pg_advisory_xact_lock(727403)")  # dois servidores a arrancar juntos: só um cria o histórico (o outro espera e vê a marca)
    if meta_get(c, "sol_validacoes_ini"):
        return 0
    n, ag = 0, agora()
    ja = {(r["grupo"], r["tipo"], r["data"]) for r in c.execute("SELECT grupo, tipo, data FROM sol_validacoes WHERE origem=?", ("inicial",))}

    def _ini(grupo, tipo, data, ate, obs):  # nunca repete um registo inicial que já exista
        nonlocal n
        if (grupo, tipo, data) in ja:
            return
        ja.add((grupo, tipo, data))
        c.execute("INSERT INTO sol_validacoes(grupo,tipo,data,ate,por,entidade,obs,origem,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (grupo, tipo, data, ate, "", "", obs, "inicial", "importação inicial", ag))
        n += 1
    for k in c.execute("SELECT * FROM sol_certificados WHERE atual=1 ORDER BY id").fetchall():
        if calculo.pd(k["ult_validacao"]):
            ate = k["prox_validacao"] if calculo.pd(k["prox_validacao"]) else calculo.add_m(calculo.pd(k["ult_validacao"]), 6).isoformat()
            _ini(k["grupo"], "int", k["ult_validacao"], ate, "Última validação interna registada no certificado.")
        if calculo.pd(k["execucao"]) and calculo.pd(k["vencimento"]):
            _ini(k["grupo"], "ext", k["execucao"], k["vencimento"], "Execução do ensaio e vencimento registados no certificado.")
    _meta(c, "sol_validacoes_ini", "1")
    return n


def situacao_validacoes(lista, ref):
    """Situação de cada validação (iguais às do ecrã Validações): em cada certificado e tipo só a mais recente conta — «Válida» (ou «Vencida» se a validade já passou);
    as anteriores ficam «Substituída» e as anuladas «Anulada». «ref» = data (aaaa-mm-dd). Devolve {id da validação: texto}."""
    out, vistos = {}, set()
    for v in sorted(lista, key=lambda v: (v["data"], v["id"]), reverse=True):
        if v["anulada"]:
            out[v["id"]] = "Anulada"
            continue
        if v.get("prevista"):  # ainda por confirmar: não conta como «a mais recente»
            out[v["id"]] = "Em atraso" if v["data"] < ref else "Prevista"
            continue
        k = (v["grupo"], v["tipo"])
        if k in vistos:
            out[v["id"]] = "Substituída"
        else:
            vistos.add(k)
            out[v["id"]] = "Vencida" if v["ate"] and v["ate"] < ref else "Válida"
    return out
