"""Soldadura › juntar certificados: um certificado substituído por outro passa a ser versão anterior desse outro."""

from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora
from sgq.soldadura.base import aud, txt


def certificados_atuais(c):  # importação tardia: evita o ciclo com dados.py
    from sgq.soldadura import dados
    return dados.certificados_atuais(c)


# ---------------------------------------------------------------- juntar certificados (substituições)
def candidatos_juntar(c, cid):
    """Certificados em vigor, do mesmo soldador, a que o certificado «cid» pode ser juntado (como versão anterior)."""
    r = c.execute("SELECT * FROM sol_certificados WHERE id=?", (cid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Certificado não encontrado.")
    return [x for x in certificados_atuais(c) if x["grupo"] != r["grupo"] and x["num"] == r["soldador_num"]]


def juntar_certificado(c, u, origem, destino, motivo=""):
    """Junta o certificado «origem» (e todas as suas versões) ao certificado em vigor «destino», como versões anteriores deste.
    Serve quando um certificado foi substituído por outro que já existe (ou quando vários foram substituídos pelo mesmo): o número de
    cada um fica guardado na sua versão. Os ficheiros (cada PDF fica na sua versão) e as validações vão juntos. As versões do conjunto
    são renumeradas por ordem de execução, ficando a em vigor sempre como a última."""
    o = c.execute("SELECT * FROM sol_certificados WHERE id=?", (origem,)).fetchone()
    d = c.execute("SELECT * FROM sol_certificados WHERE id=?", (destino,)).fetchone()
    if not o or not d:
        raise ErroHTTP(404, "Certificado não encontrado.")
    if not o["atual"] or not d["atual"]:
        raise ErroHTTP(409, "Só se juntam certificados em vigor (abra a versão em vigor).")
    if o["grupo"] == d["grupo"]:
        raise ErroHTTP(409, "Estes dois certificados já são versões do mesmo certificado.")
    if (o["soldador_num"] or "") != (d["soldador_num"] or ""):
        raise ErroHTTP(400, "Só se juntam certificados do mesmo soldador (nº %s ≠ nº %s)." % (o["soldador_num"], d["soldador_num"]))
    motivo = txt(motivo)[:300]
    ag = agora()
    nota = "Juntado ao certificado %s em %s por %s%s." % (d["codigo"], ag[:10], u["username"], (": " + motivo) if motivo else "")
    c.execute("UPDATE sol_certificados SET atual=0, notas_versao=? WHERE grupo=?",
              ((((o["notas_versao"] or "") + " · " if o["notas_versao"] else "") + nota), o["grupo"]))
    for ri in c.execute("SELECT imagem_id FROM sol_cert_imagens WHERE grupo=?", (o["grupo"],)).fetchall():  # as imagens dos dois ficam todas
        if not c.execute("SELECT 1 FROM sol_cert_imagens WHERE grupo=? AND imagem_id=?", (d["grupo"], ri[0])).fetchone():
            c.execute("INSERT INTO sol_cert_imagens(grupo,imagem_id) VALUES(?,?)", (d["grupo"], ri[0]))
    c.execute("DELETE FROM sol_cert_imagens WHERE grupo=?", (o["grupo"],))
    c.execute("UPDATE sol_certificados SET grupo=? WHERE grupo=?", (d["grupo"], o["grupo"]))
    c.execute("UPDATE sol_ficheiros SET grupo=? WHERE grupo=?", (d["grupo"], o["grupo"]))
    c.execute("UPDATE sol_validacoes SET grupo=? WHERE grupo=?", (d["grupo"], o["grupo"]))
    c.execute("UPDATE sol_historico SET grupo=? WHERE grupo=?", (d["grupo"], o["grupo"]))
    vs = c.execute("SELECT id, execucao, criado_em FROM sol_certificados WHERE grupo=? AND id<>? ORDER BY execucao, criado_em, id", (d["grupo"], destino)).fetchall()
    for i, v in enumerate(vs, 1):
        c.execute("UPDATE sol_certificados SET versao=? WHERE id=?", (i, v["id"]))
    c.execute("UPDATE sol_certificados SET versao=? WHERE id=?", (len(vs) + 1, destino))
    aud(c, u, "juntar", "sol_certificado", destino, "%s – %s" % (d["soldador_nome"], d["codigo"]),
        {"juntado": o["codigo"], "ao certificado": d["codigo"], "versões no conjunto": len(vs) + 1, "motivo": motivo})
    return destino


def separar_versao(c, u, vid):
    """Desfaz um «Juntar»: a versão anterior «vid» volta a ser um certificado próprio, em vigor, com o seu PDF, as suas imagens e a sua numeração.
    Só se separa uma versão anterior cujo número de certificado é diferente do que está em vigor (uma «Nova versão» do mesmo certificado não se separa).
    As validações registadas ficam no certificado de origem (não há como saber a que certificado cada uma pertencia); o separado recebe o seu histórico
    inicial a partir das datas que traz (última validação interna; execução e vencimento)."""
    v = c.execute("SELECT * FROM sol_certificados WHERE id=?", (vid,)).fetchone()
    if not v:
        raise ErroHTTP(404, "Versão não encontrada.")
    if v["atual"]:
        raise ErroHTTP(409, "Esta é a versão em vigor: só se separa uma versão anterior.")
    at = c.execute("SELECT * FROM sol_certificados WHERE grupo=? AND atual=1", (v["grupo"],)).fetchone()
    if not at or (at["chave"] or "") == (v["chave"] or ""):
        raise ErroHTTP(409, "Esta versão tem o mesmo número do certificado em vigor: é uma renovação dele e não se separa.")
    dup = c.execute("SELECT soldador_nome FROM sol_certificados WHERE chave=? AND atual=1", (v["chave"],)).fetchone()
    if dup:
        raise ErroHTTP(409, "Já existe um certificado em vigor com o número «%s»." % v["codigo"])
    ag = agora()
    nota = "Separado do certificado %s em %s por %s." % (at["codigo"], ag[:10], u["username"])
    antigo = v["grupo"]
    c.execute("UPDATE sol_certificados SET grupo=?, versao=1, atual=1, notas_versao=? WHERE id=?",
              (vid, ((v["notas_versao"] + " · ") if v["notas_versao"] else "") + nota, vid))
    c.execute("UPDATE sol_ficheiros SET grupo=? WHERE cert_id=?", (vid, vid))
    for ri in c.execute("SELECT imagem_id FROM sol_cert_imagens WHERE grupo=?", (antigo,)).fetchall():  # as imagens são as mesmas dos dois
        c.execute("INSERT INTO sol_cert_imagens(grupo,imagem_id) VALUES(?,?)", (vid, ri[0]))
    for i, r in enumerate(c.execute("SELECT id FROM sol_certificados WHERE grupo=? ORDER BY versao, id", (antigo,)).fetchall(), 1):
        c.execute("UPDATE sol_certificados SET versao=? WHERE id=?", (i, r["id"]))
    from sgq.soldadura import calculo
    nv = c.execute("SELECT * FROM sol_certificados WHERE id=?", (vid,)).fetchone()
    for tipo, d, ate, obs in (("int", nv["ult_validacao"], nv["prox_validacao"] or (calculo.add_m(calculo.pd(nv["ult_validacao"]), 6).isoformat() if calculo.pd(nv["ult_validacao"]) else ""),
                               "Última validação interna registada no certificado."),
                              ("ext", nv["execucao"], nv["vencimento"], "Execução do ensaio e vencimento registados no certificado.")):
        if calculo.pd(d) and calculo.pd(ate):
            c.execute("INSERT INTO sol_validacoes(grupo,tipo,data,ate,por,entidade,obs,origem,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?)",
                      (vid, tipo, d, ate, "", "", obs, "inicial", u["username"], ag))
    aud(c, u, "separar", "sol_certificado", vid, "%s – %s" % (v["soldador_nome"], v["codigo"]), {"separado de": at["codigo"]})
    return vid
